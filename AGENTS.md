# Agent guide

This repository is a reusable local course library, and `README.md` explains its layout and boundaries. Setup work follows `WORKFLOWS/SETUP.md`, and course authoring follows `WORKFLOWS/CREATE_COURSE.md`. A course belongs in `courses/<slug>/`, with stable item IDs in `course.json`; personal courses and configuration are ignored by Git. Application changes belong in the shared files rather than copies of a player per course.

## Required setup behavior

Setup must install a terminal command that resolves from a fresh terminal outside the repository. Its default name is `coursera-dashboard`, while an existing unrelated command requires the installed alternative `personal-coursera`. The command owns a foreground server, prints its actual localhost address and `CTRL + C to stop.`, and keeps running until interrupted. Occupied ports are skipped automatically, and setup is incomplete until launch, port fallback, and Ctrl+C cleanup have been verified.

## Authoring standards

The complete source inventory is the authority for scope, and a source counts as accessible only after its content has actually been read. End-to-end teaching means a learner can study this course alone, so every important concept needs an explanation, prerequisites, examples where useful, and appropriate practice. Generated recordings need inspection of actual spoken content and video frames before they are described as complete or accurate. A lesson script is not a speech transcript, and pending or blocked media must remain visibly pending.

## Accounts and autonomy

Local configuration declares the exact ordered AI commands and expected NotebookLM profile identities. Credentials stay outside course folders and Git, and sign-in challenges that require a person are returned to that person. A request to create specified course media authorizes its ordinary generation, waits, downloads, transcription, and import, while unrelated spending or account changes need a separate request. Automatic NotebookLM failover is bounded to three distinct configured accounts and only follows a confirmed rate limit; uncertain writes are reconciled before retrying.

## Browser and validation

A CLI or API is preferable when it can perform the action. Agent browser work uses Orca's embedded browser, and agent-created tabs are closed when they are no longer needed. Every YouTube tab must be muted at the tab level before it is loaded or played. A frontend change needs an Orca visual check, while backend changes need the relevant local tests and an honest note about any untested live services.
