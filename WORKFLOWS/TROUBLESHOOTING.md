# Recovering a local course workflow

## An occupied port or existing command

An occupied port means another dashboard or service may already be running. The launcher checks the application identity and checkout path before reusing a server, so another checkout remains protected. A free `--port` resolves the collision without stopping the existing service. An existing `coursera-dashboard` command likewise remains untouched, and `--name personal-coursera` installs a separate launcher.

## An unavailable tutor

A tutor error can mean that no provider is configured, a command is missing, a subscription is signed out, or its usage limit has been reached. The agent checks `config.local.json`, installed help, and the chosen harness's login-status command before making another model call. Claude Code and Codex must expose the flags listed in `SETUP.md`, and a custom wrapper must accept the same argument suffix as its declared type. A provider configured through API authentication must not be described as a verified subscription, and Devin is not a supported inline tutor.

## An unavailable NotebookLM account

The agent uses `auth check --test --passive --json` for the exact profile before any recovery. A failed token check calls for the user's normal authentication recovery, while an email mismatch requires correcting the intended profile binding. A confirmed quota limit can use the next configured account, but the next account has its own notebook and source IDs. The helper considers no more than three profiles and preserves failed or unfinished production state in the item's receipt.

## An interrupted remote write

A receipt's `pending_write` field means the CLI did not return a confirmed notebook, source, or generation ID. The agent inspects the exact-profile notebook list, source list, or artifact list and matches the intended item before editing the receipt. A confirmed ID is recorded in the appropriate `notebook`, `sources`, or `artifact` field, and the marker is then cleared. An absent or ambiguous result stays blocked rather than being blindly retried, because a duplicate recording could consume more quota.

An artifact timeout after a saved ID is safer to resume by rerunning the same generation command. Its existing artifact is waited on again, and the same completed file is downloaded rather than regenerating the recording. A changed prompt or source fingerprint requires a new item ID or a deliberate reconciliation of the old run. A crashed process may leave `generation.lock`; the agent checks that file's PID against the actual process before removing only that item's stale lock.

## A missing or broken course item

The course validator reports missing planned media separately from malformed course data. A pending recording appears in its module until the planned local media path exists, while a missing reading or invalid transcript prevents that manifest from passing validation. The agent checks the file extension, measured duration, transcript format, and exact item ID before importing. Existing media is never replaced by the importer, so updates are made deliberately with a new stable item or an explicit manual replacement after preserving required material.

```bash
python3 scripts/course.py validate my-course
```

## Progress and process cleanup

Progress, notes, quiz answers, and playback positions live in `.state/<course>.json`, while chat conversations live in the studying browser's local storage. A malformed progress file must be preserved and repaired rather than silently reset. Background servers record their own PID in `.runs/server-<port>.pid`, and stopping one requires checking that PID still belongs to this checkout's `server.py`. Browser tabs opened for agent verification are closed after the check, while pre-existing and unrelated tabs remain open.
