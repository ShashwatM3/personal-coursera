import importlib.util
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import library
spec = importlib.util.spec_from_file_location('generation', ROOT / 'scripts/generate.py')
g = importlib.util.module_from_spec(spec); spec.loader.exec_module(g)


class GenerationTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(); self.root = Path(self.tmp.name); self.addCleanup(self.tmp.cleanup)
        self.source = self.root / 'lesson.md'; self.source.write_text('Approved source')
        self.prompt = self.root / 'prompt.txt'; self.prompt.write_text('Teach it')
        self.course = library.get_course('example')
        self.profiles = [{'name': 'p1', 'email': 'one@example.com'}, {'name': 'p2', 'email': 'two@example.com'}]
        self.settings = {'notebooklm': {'profiles': self.profiles, 'command': ['notebooklm']}}
        self.calls = []

    def call(self, command, profile, args, **kw):
        self.calls.append((profile, args))
        if args[:2] == ['auth', 'check']:
            email = next(p['email'] for p in self.profiles if p['name'] == profile)
            return {'status': 'ok', 'checks': {'token_fetch': True}, 'details': {'account': {'email': email}}}
        if args[0] == 'create': return {'notebook': {'id': 'nb-' + profile}}
        if args[:2] == ['source', 'add']: return {'source': {'id': 'src-' + profile}}
        if args[:2] == ['source', 'wait']: return {'status': 'ready'}
        if args[0] == 'generate':
            if profile == 'p1': raise g.CommandError({'code': 'RATE_LIMITED'})
            return {'task_id': 'artifact-p2'}
        if args[:2] == ['artifact', 'wait']: return {'status': 'completed'}
        if args[0] == 'download': Path(args[2]).write_bytes(b'complete-file'); return {'status': 'success'}
        raise AssertionError(args)

    def generate(self, fake):
        with patch.object(g, 'ROOT', self.root), patch.object(g, 'config', return_value=self.settings), patch.object(library, 'get_course', return_value=self.course), patch.object(g, 'call', side_effect=fake):
            return g.generate('example', 'M1-video', [self.source], self.prompt)

    def test_confirmed_limit_uses_backup_and_receipts_resume(self):
        output = self.generate(self.call)
        self.assertEqual(output.read_bytes(), b'complete-file')
        receipt = json.loads((self.root / '.runs/example/M1-video/receipt.json').read_text())
        self.assertEqual(receipt['profiles']['p2']['artifact'], 'artifact-p2')
        generate_count = sum(args[0] == 'generate' for _, args in self.calls)
        self.generate(self.call)
        self.assertEqual(sum(args[0] == 'generate' for _, args in self.calls), generate_count)
        waits = [args for profile, args in self.calls if profile == 'p2' and args[:2] == ['artifact', 'wait']]
        self.assertTrue(all(args[2] == 'artifact-p2' and 'nb-p2' in args for args in waits))

    def test_uncertain_write_stops_without_backup_and_clears_lock(self):
        def fake(command, profile, args, **kw):
            if args[0] == 'generate': raise g.CommandError({'code': 'UNCONFIRMED_WRITE'})
            return self.call(command, profile, args, **kw)
        with self.assertRaises(g.CommandError): self.generate(fake)
        self.assertFalse(any(profile == 'p2' for profile, args in self.calls))
        self.assertFalse((self.root / '.runs/example/M1-video/generation.lock').exists())
        receipt = json.loads((self.root / '.runs/example/M1-video/receipt.json').read_text())
        self.assertEqual(receipt['profiles']['p1']['pending_write'], 'generate')
        with self.assertRaisesRegex(ValueError, 'unconfirmed'): self.generate(self.call)

    def test_account_mismatch_fails_closed(self):
        def fake(command, profile, args, **kw):
            if args[:2] == ['auth', 'check']:
                return {'status': 'ok', 'checks': {'token_fetch': True}, 'details': {'account': {'email': 'wrong@example.com'}}}
            self.fail('No remote mutation should occur')
        with self.assertRaises(g.CommandError): self.generate(fake)

    def test_changed_prompt_does_not_reuse_artifact(self):
        self.generate(self.call)
        self.prompt.write_text('Different teaching scope')
        with self.assertRaisesRegex(ValueError, 'changed'): self.generate(self.call)


if __name__ == '__main__': unittest.main()
