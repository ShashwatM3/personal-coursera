#!/usr/bin/env python3
"""Import an agent-verified Orca Google session from stdin into a new private profile."""
import argparse
import json
import os
from pathlib import Path
import re
import sys


def storage(cookies, email, authuser):
    allowed = ('google.com', 'notebooklm.google.com')
    result = []
    for c in cookies:
        domain = c.get('domain', '').lstrip('.')
        if not any(domain == host or domain.endswith('.' + host) for host in allowed):
            continue
        if not isinstance(c.get('name'), str) or not isinstance(c.get('value'), str):
            raise ValueError('Malformed cookie data.')
        item = {k: c[k] for k in ('name', 'value', 'domain', 'path', 'expires', 'httpOnly', 'secure', 'sameSite') if k in c}
        item.setdefault('path', '/'); item.setdefault('expires', -1)
        item.setdefault('httpOnly', False); item.setdefault('secure', True)
        if item.get('sameSite') not in ('Strict', 'Lax', 'None'):
            item['sameSite'] = 'None'
        result.append(item)
    names = {c['name'] for c in result}
    if not {'SID', '__Secure-1PSIDTS'} <= names:
        raise ValueError('The exported session lacks required Google sign-in cookies.')
    return {'cookies': result, 'origins': [], 'notebooklm': {'account': {'email': email, 'authuser': authuser}}}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--profile', required=True); p.add_argument('--email', required=True); p.add_argument('--authuser', type=int, required=True)
    args = p.parse_args()
    try:
        if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_-]{0,79}', args.profile) or '@' not in args.email or args.authuser < 0:
            raise ValueError('Provide the verified profile, email, and Google account index.')
        data = json.load(sys.stdin)
        cookies = data.get('result', data).get('cookies')
        if not isinstance(cookies, list):
            raise ValueError('Expected Orca cookie JSON on stdin.')
        result = storage(cookies, args.email, args.authuser)
        base = Path(os.environ.get('NOTEBOOKLM_HOME', str(Path.home() / '.notebooklm')))
        folder = base / 'profiles' / args.profile
        folder.mkdir(parents=True, exist_ok=True, mode=0o700)
        target = folder / 'storage_state.json'
        if target.exists() or target.is_symlink():
            raise ValueError('This profile already has auth storage and was preserved. Use a new profile or the supported refresh flow.')
        fd = os.open(target, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(fd, 'w') as f:
            json.dump(result, f)
        print('Private session imported. A live auth check and verified browser account are still required.')
    except (OSError, ValueError, TypeError, AttributeError) as e:
        sys.exit(str(e))


if __name__ == '__main__':
    main()
