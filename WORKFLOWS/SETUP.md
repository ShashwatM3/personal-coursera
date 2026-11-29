# Setting up your own learning library

## The outcome

Setup leaves a working local dashboard, a required launch command on the user's PATH, and explicit account preferences. The application can launch before any AI or NotebookLM account is connected, so missing subscriptions do not block the example lesson or self-checked quiz. The agent should complete every step it can perform and collect missing preferences together. Account sign-in is the only expected human interruption when the required authentication is not already available.

## The machine and existing installations

The repository root is the directory that contains this file's parent `WORKFLOWS/` folder. The agent first checks Python 3.10 or newer and runs the discovery command below from that root. Discovery checks Codex, Claude Code, Devin, executable command variants such as `codex-nuron`, and optional NotebookLM, ffmpeg, and Orca tools without starting a model run. Existing launch commands, services, and account profiles must be preserved, and an installed command must not be described as an active subscription without evidence.

```bash
python3 scripts/setup.py --init
```

The discovery output includes command arrays that can be placed into local configuration. Ordinary `codex` and `claude` expose login-status checks, while custom wrappers and Devin need the agent to inspect their version-matched help before attempting a status command. The agent asks which exact command and account should be primary, which should be secondary, and whether an optional third provider is wanted. A shell alias or function is not an executable available to Python, so its intended executable and argument prefix must be established explicitly without copying credentials into the repository.

## The required launch command

A terminal launch command is a required setup deliverable. The agent installs `coursera-dashboard` with the command below and makes `~/.local/bin` available on the user's PATH using the appropriate shell or Windows user environment setting. The installer creates a Unix executable or Windows `.cmd` launcher that uses this checkout and the current Python executable. An existing unrelated `coursera-dashboard` command is preserved, so the agent must install `personal-coursera` instead and clearly identify that as the user's launch command.

```bash
python3 scripts/setup.py --install-command
# Required alternative if coursera-dashboard already belongs to another application:
python3 scripts/setup.py --install-command --name personal-coursera
```

The agent verifies that the installed command resolves in a fresh terminal session, including a directory outside the repository. Running that command must keep the terminal occupied, print `Dashboard launched on` with the actual localhost URL, and print `CTRL + C to stop.` on the next line. The server tries the requested port and the next 19 ports before asking the operating system for a free port, so an occupied default port does not end the launch. A Ctrl+C check must confirm that the owned server stops and its port is released without stopping another service.

```bash
coursera-dashboard
# Or personal-coursera if setup installed the alternative name.
# Agent verification can suppress browser opening while keeping foreground operation:
coursera-dashboard --no-open
```

The default command opens the catalog in Orca, while `--no-open` suppresses only the browser action. An unavailable Orca command leaves the foreground server running and its printed URL available. The optional `--port` argument chooses the first port to try, and `--course` opens a particular course without changing the server lifecycle. Setup remains incomplete until the actual installed command works from a fresh terminal and its foreground launch and stop behavior have been verified.

## The AI preferences

The agent records Codex and Claude Code preferences in `config.local.json` as ordered objects with `name`, `type`, and `command`. A command is an argument array rather than shell text, so quoted paths and executable wrappers work without shell interpolation. Login status must show subscription authentication rather than an unintended API billing method, and the tutor repeats that subscription check before every call. The agent can use `codex login status` and `claude auth status --json` when their installed help confirms these commands, and it uses each harness's normal login flow only if sign-in is needed.

```json
{
  "ai": [
    {"name": "Primary subscription", "type": "codex", "command": ["codex"]},
    {"name": "Backup subscription", "type": "claude", "command": ["claude"]}
  ]
}
```

This JSON fragment updates only the `ai` section of the existing local file, preserving the NotebookLM section. The Codex adapter requires `exec` support for `--ignore-user-config`, `--ephemeral`, `--output-last-message`, and the supplied tool-disable switches; the agent checks `codex exec --help` before marking it ready. Ignoring user configuration prevents inherited MCP servers and hooks from entering a tutoring run, while the wrapper's authentication home and explicit command arguments still select its intended login. Claude Code similarly requires print mode, JSON output, an empty tool set, strict empty MCP configuration, and disabled session persistence; Devin remains an authoring agent rather than an inline tutor.

## The NotebookLM profiles

The agent asks for three Google accounts: the primary, first backup, and second backup. These must be distinct accounts belonging to the user, because three profiles of one account share its quota. Existing authenticated profiles can be reused after their identities and live readiness have been checked. A user with fewer accounts can start in a clearly described reduced-redundancy mode, but full setup is reported only when all three are verified.

The agent installs a released `notebooklm-py` version with the user's existing package manager and Python environment. A CLI installation through `uv tool install 'notebooklm-py[browser,cookies]'` or `pipx install 'notebooklm-py[browser,cookies]'` avoids modifying a protected system Python. The installed command help is authoritative, and the tested interface is the 0.8.5 release family. Authentication files live in NotebookLM's private profile storage rather than this project.

```bash
notebooklm --version
notebooklm profile list --json
notebooklm profile create coursera-primary --json
notebooklm profile create coursera-backup-1 --json
notebooklm profile create coursera-backup-2 --json
```

These profile-creation commands apply only to names that do not already exist. The agent authenticates each selected profile and immediately runs the live readiness check below, requiring `status == "ok"`, `checks.token_fetch == true`, and `details.account.email` matching the intended account. A browser launch must honor the user's browser preference: Orca users sign in through Orca and transfer that session through a supported cookie or authentication interface, rather than allowing `notebooklm login` to launch an external browser. A normal NotebookLM browser login can be completed by the user themselves when their environment has no Orca-compatible transfer interface.

```bash
notebooklm --profile coursera-primary auth check --test --passive --json
notebooklm --profile coursera-backup-1 auth check --test --passive --json
notebooklm --profile coursera-backup-2 auth check --test --passive --json
```

An Orca-compatible import is included as `scripts/import_auth.py`, which receives cookie JSON through stdin and writes only a new private NotebookLM profile. The agent first reads the signed-in NotebookLM account menu in Orca and confirms the intended email and Google account index from that actual session. The email argument records that verified observation; it does not independently discover the account and must never be guessed. A live auth check immediately follows import, and an existing storage file is preserved rather than replaced.

```bash
# PAGE_ID is a pinned, signed-in NotebookLM page whose account has been inspected.
# AUTHUSER is the verified Google account index, such as 0 for its first account.
orca cookie get --page PAGE_ID --json | python3 scripts/import_auth.py \
  --profile coursera-primary --email VERIFIED_EMAIL --authuser AUTHUSER
notebooklm --profile coursera-primary auth check --test --passive --json
```

The agent repeats that import for each distinct account using its own verified signed-in session. Cookie values pass directly between processes and never appear in chat, terminal output, logs, or a repository file. The private storage file is created with mode `0600`, and existing profiles use the library's supported refresh flow or a new profile rather than being overwritten. Passwords, cookies, OAuth tokens, and master tokens never belong in local project configuration, source inventories, commits, or issue reports.

## The local account record

The `notebooklm` section contains a command array and ordered profile records with expected email addresses. The agent replaces the placeholder addresses in `config.local.json` with the user's verified identities and protects the file with mode `0600` on Unix. The first profile is primary, and the following profiles are first and second backup. The generation helper verifies the actual account on every run and refuses an account mismatch instead of quietly generating on another identity.

```json
{
  "notebooklm": {
    "command": ["notebooklm"],
    "profiles": [
      {"name": "coursera-primary", "email": "YOUR_PRIMARY_EMAIL"},
      {"name": "coursera-backup-1", "email": "YOUR_FIRST_BACKUP_EMAIL"},
      {"name": "coursera-backup-2", "email": "YOUR_SECOND_BACKUP_EMAIL"}
    ]
  }
}
```

## The final verification

The agent runs the repository's local tests and checks the catalog, example reading, quiz, and saved progress. A live tutor smoke test consumes subscription usage, so it is performed only when the user has requested that verification or sends a first question; account readiness alone is described separately. Full setup means the required launch command works from PATH, stays in the foreground, handles occupied ports, and stops with Ctrl+C; the chosen AI commands are compatible and authenticated as intended, and all three NotebookLM profiles pass identity and token checks. A missing login or backup is reported specifically, with the completed local application left usable and the next human sign-in step clearly identified.

```bash
python3 -m unittest discover -s tests -v
node tests/test_video_keys.js
python3 scripts/course.py validate example
```
