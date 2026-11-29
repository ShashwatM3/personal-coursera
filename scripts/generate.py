#!/usr/bin/env python3
"""Generate one planned item with verified profile failover and resumable ID receipts."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import sys
import subprocess
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import library
from providers import config, run


class CommandError(RuntimeError):
    def __init__(self, data):
        self.data = data
        super().__init__('NotebookLM command failed: ' + str(data.get('code', data.get('status', 'UNKNOWN'))) + '. Inspect the run receipt before retrying.')


def call(command, profile, args, timeout=90):
    env = dict(os.environ)
    # Inline auth overrides would defeat explicit profile/account selection.
    for k in ('NOTEBOOKLM_AUTH_JSON', 'NOTEBOOKLM_PROFILE', 'NOTEBOOKLM_STORAGE_PATH', 'NOTEBOOKLM_NOTEBOOK'):
        env.pop(k, None)
    code, out, err = run(command + ['--profile', profile] + args + ['--json'], timeout=timeout, env=env)
    try:
        data = json.loads(out)
    except ValueError:
        raise CommandError({'code': 'UNREADABLE_RESPONSE'}) from None
    if code or not isinstance(data, dict):
        raise CommandError(data if isinstance(data, dict) else {'code': 'UNREADABLE_RESPONSE'})
    return data


def verified(command, profile):
    result = call(command, profile['name'], ['auth', 'check', '--test', '--passive'])
    if result.get('status') != 'ok' or result.get('checks', {}).get('token_fetch') is not True:
        raise CommandError({'code': 'AUTH_NOT_READY'})
    identity = result.get('details', {}).get('account', {}).get('email')
    if not identity or identity.casefold() != profile['email'].casefold():
        raise CommandError({'code': 'ACCOUNT_MISMATCH'})


def generate(slug, item_id, sources, prompt_path):
    course = library.get_course(slug)
    item = next((i for p in course.data['parts'] for m in p['modules'] for i in m['items'] if i['id'] == item_id), None)
    if not item or item['type'] not in ('audio', 'video'):
        raise ValueError('Choose a planned media item ID.')
    if library.safe_file(course.C, item['file']).exists():
        raise ValueError('This item already has media; no generation was started.')
    sources = [Path(p).resolve() for p in sources]
    prompt_path = Path(prompt_path).resolve()
    if not sources or any(not p.is_file() for p in sources) or not prompt_path.is_file():
        raise ValueError('Every source and the prompt must be an accessible local file.')
    nlm = config().get('notebooklm', {})
    command = nlm.get('command', ['notebooklm'])
    profiles = nlm.get('profiles', [])
    if not profiles or len(profiles) > 3 or any(not isinstance(p, dict) or not p.get('name') or not p.get('email') for p in profiles):
        raise ValueError('Configure one to three NotebookLM profiles with expected email identities.')
    if len({p['name'].casefold() for p in profiles}) != len(profiles) or len({p['email'].casefold() for p in profiles}) != len(profiles):
        raise ValueError('Backup profiles must identify distinct accounts.')
    key = hashlib.sha256(prompt_path.read_bytes() + b'\0' + b'\0'.join(p.read_bytes() for p in sources) + item['type'].encode()).hexdigest()
    run_dir = ROOT / '.runs' / slug / item_id
    run_dir.mkdir(parents=True, exist_ok=True)
    receipt = run_dir / 'receipt.json'
    lock = run_dir / 'generation.lock'
    try:
        with lock.open('x') as f:
            f.write(str(os.getpid()))
    except FileExistsError:
        raise ValueError('Another run owns this item, or a stopped run left a lock. Verify its PID before removing this item\'s lock.') from None
    state = {}
    def save():
        library.atomic_json(receipt, state)
    try:
        state = json.loads(receipt.read_text()) if receipt.exists() else {'fingerprint': key, 'profiles': {}}
        if state['fingerprint'] != key:
            raise ValueError('Sources or prompt changed. Preserve this receipt and use a new item ID.')
        for profile in profiles:
            name = profile['name']
            slot = state['profiles'].setdefault(name, {'email': profile['email'], 'sources': []})
            if slot['email'] != profile['email']:
                raise ValueError('A receipt profile was rebound to another account.')
            if slot.get('pending_write'):
                raise ValueError('A previous remote write is unconfirmed. Reconcile its notebook/source/artifact ID in receipt.json before resuming; no duplicate was created.')
            if slot.get('quota_until', 0) > time.time():
                continue
            try:
                verified(command, profile)
            except CommandError as exc:
                slot['preflight'] = exc.data.get('code', 'AUTH_NOT_READY'); save()
                if slot['preflight'] == 'ACCOUNT_MISMATCH':
                    raise
                continue
            if not slot.get('notebook'):
                slot['pending_write'] = 'create'; save()
                data = call(command, name, ['create', course.data['title'] + ': ' + item['title']])
                slot['notebook'] = data['notebook']['id']; slot.pop('pending_write'); save()
            nb = slot['notebook']
            for index, source in enumerate(sources):
                if index >= len(slot['sources']):
                    slot['pending_write'] = 'source ' + str(index); save()
                    data = call(command, name, ['source', 'add', str(source), '-n', nb], timeout=300)
                    slot['sources'].append(data['source']['id']); slot.pop('pending_write'); save()
                data = call(command, name, ['source', 'wait', slot['sources'][index], '-n', nb, '--timeout', '600'], timeout=630)
                if data.get('status') != 'ready':
                    raise CommandError({'code': 'SOURCE_NOT_READY'})
            if not slot.get('artifact'):
                args = ['generate', item['type'], '--prompt-file', str(prompt_path), '-n', nb, '--language', course.data.get('language', 'en'), '--no-wait', '--retry', '0']
                if item['type'] == 'video':
                    args += ['--format', 'explainer', '--style', 'whiteboard']
                else:
                    args += ['--format', 'deep-dive']
                for sid in slot['sources']:
                    args += ['-s', sid]
                slot['pending_write'] = 'generate'; save()
                try:
                    data = call(command, name, args, timeout=300)
                except CommandError as exc:
                    if exc.data.get('code') == 'RATE_LIMITED':
                        slot.pop('pending_write'); slot['quota_until'] = time.time() + 3600; save()
                        continue
                    raise
                slot['artifact'] = data['task_id']; slot.pop('pending_write'); save()
            artifact = slot['artifact']
            data = call(command, name, ['artifact', 'wait', artifact, '-n', nb, '--timeout', '1800'], timeout=1830)
            if data.get('status') != 'completed':
                raise CommandError({'code': 'ARTIFACT_NOT_COMPLETED'})
            output = run_dir / (item_id + ('.mp4' if item['type'] == 'video' else '.m4a'))
            if not output.exists():
                partial = output.with_name('download.part' + output.suffix)
                if partial.exists():
                    raise ValueError('An interrupted partial download needs inspection before retrying.')
                call(command, name, ['download', item['type'], str(partial), '-n', nb, '-a', artifact, '--no-clobber'], timeout=300)
                if not partial.is_file() or partial.stat().st_size == 0:
                    raise ValueError('The completed download is empty or missing.')
                partial.replace(output)
            if not output.is_file() or output.stat().st_size == 0:
                raise ValueError('The download is empty or missing.')
            state['download'] = str(output); state['account_profile'] = name; save()
            return output
        raise ValueError('All configured accounts are unavailable or quota limited. Receipts were saved; retry after their cooldown or repair authentication.')
    finally:
        lock.unlink(missing_ok=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('slug'); parser.add_argument('item'); parser.add_argument('--source', action='append', required=True); parser.add_argument('--prompt', required=True)
    args = parser.parse_args()
    try:
        print(generate(args.slug, args.item, args.source, args.prompt))
    except (OSError, ValueError, KeyError, RuntimeError, subprocess.SubprocessError) as e:
        sys.exit(str(e))


if __name__ == '__main__':
    main()
