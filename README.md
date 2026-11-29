# Personal Coursera

Personal Coursera is an open-source local learning library with a Coursera-style catalog and lesson player. It provides a blue-and-white layout, module navigation, audio and video controls, transcripts, captions, notes, progress, practice assignments, and side chat. This repository contains the reusable application and an original example course, while your own courses and account credentials stay local. It is an independent project and is not affiliated with Coursera.

## Getting started with your agent

Anyone can get started by giving their coding agent the following instruction. The agent will inspect the local computer, launch the dashboard, and guide the user through connecting their own accounts. Python 3.10 or newer is the only requirement for the dashboard itself, and setup must install a terminal command on macOS, Linux, or Windows. An Orca browser is needed only for the automatic browser launch.

```text
Clone https://github.com/ShashwatM3/personal-coursera and follow WORKFLOWS/SETUP.md.
Use my accounts and preferences, and preserve any existing dashboard or commands.
```

## Creating a course

A new course starts with an instruction to follow the course-creation workflow. That workflow collects every relevant source, verifies access, establishes the intended teaching perspective, and plans a logical sequence of modules. It asks about module limits, media types and proportions, and then creates lessons, NotebookLM recordings, measured transcripts, and quizzes. Course creation happens through your coding agent; the dashboard is where you study the result.

```text
Follow WORKFLOWS/CREATE_COURSE.md to create a course about [topic].
I want [a recap / end-to-end teaching / my own perspective].
My sources are [files, links, notebooks, recordings, or other material].
```

## Launching the Dashboard

Once setup is complete, the dashboard launches by running the installed terminal command. Its default name is `coursera-dashboard`, and setup must install it and make it available on the user's PATH. The command stays in the foreground and prints the actual local address followed by `CTRL + C to stop.` The terminal remains occupied until Ctrl+C stops the server and releases its port.

```bash
coursera-dashboard
```

```text
Dashboard launched on http://127.0.0.1:8764/
CTRL + C to stop.
```

An occupied default port makes the launcher try the next localhost ports automatically. If the next 19 ports are also occupied, the operating system chooses a free localhost port, and the launch message shows the address actually selected. An existing unrelated `coursera-dashboard` command is preserved, so setup must install the alternative `personal-coursera` command and tell the user that this is their launch command. The included example reading and self-checked quiz work before account setup, while tutoring and AI feedback become available after accounts are connected.

## What each account provides

NotebookLM produces explainer videos and audio deep dives from your approved sources. Setup configures a primary account and two backups, each with its own authentication profile and expected email identity. Codex or Claude Code provides optional side chat and AI practice feedback through an authenticated subscription-backed CLI, in your chosen order. Devin and other agents can follow the authoring workflows, but Devin is discovered rather than used as a synchronous dashboard tutor.

An installed command does not prove that a paid subscription is active or that a model is available. Discovery reports installation and available login status without making a paid model call, and setup verifies the chosen commands and billing method with you. The built-in tutor removes inherited API-key and cloud-routing overrides, requires a reported ChatGPT or Claude subscription login before each call, keeps execution tools disabled, and never sends account credentials to the browser. Each question still consumes your chosen service's usage allowance, and configured providers receive the relevant course transcript or written lesson and conversation.

## Repository layout

A course manifest is a JSON file that describes its parts, modules, item order, and local file paths. The catalog reads these manifests automatically, so your agent can add a course without editing application code. Personal courses, generation receipts, local configuration, and progress are excluded from Git by default. The original example and reusable frontend assets are the only course and design assets included in the repository.

```text
WORKFLOWS/          setup, course creation, NotebookLM, transcripts, quizzes, recovery
templates/          course brief, source inventory, coverage checklist
web/                shared catalog, course player, chat, captions, vendored assets
courses/example/    original written lesson, quiz, pending audio/video slots
courses/<slug>/     your course.json, lessons/, media/, transcripts/, source inventory
scripts/            discovery, scaffolding, generation, transcription, import
config.local.json   your ordered AI commands and NotebookLM profile identities (ignored)
.state/             progress, notes, quiz answers (ignored)
.runs/              generation receipts and downloaded outputs (ignored)
```

## Local operation and portability

The server listens only on `127.0.0.1` and rejects unrelated hosts and cross-origin requests. Only files named by a course manifest and the shared frontend assets are served, so configuration and source inventories are not downloadable routes. Each launch owns its foreground server and chooses an available port, and a command installer refuses to replace an existing command. This version is a single-user local application; publishing the repository shares the application, while transferring personal courses requires separately copying their course folders.

The application does not bundle your NotebookLM accounts, recordings, AI subscriptions, or private courses. Google sign-in may require a human to complete a password, two-factor prompt, or account-selection step, after which the agent can resume the workflow. NotebookLM automation uses the unofficial `notebooklm-py` CLI, whose service interfaces and quotas can change. The optional Whisper transcription dependency runs locally and downloads a model on first use, while ordinary studying uses the bundled frontend assets without a CDN.

## Verification

The local test suite covers command installation, foreground launch and Ctrl+C cleanup, port fallback, course validation, safe file serving, persistent state, captions, and provider routing. Its provider and NotebookLM tests use fake responses, so they spend no subscription usage. Video keyboard checks preserve Space, two-second seeking, fullscreen, captions, and typing-field exclusions. A fresh clone can run these checks before configuring any accounts.

```bash
python3 -m unittest discover -s tests -v
node tests/test_video_keys.js
```

## License

The application code and original example are available under the MIT license. The vendored Markdown parser, sanitizer, and fonts retain their own notices and licenses in `web/vendor/`. The visual layout is an independently implemented local learning interface, and no Coursera course content or account is included. Any sources and recordings you add remain subject to their own permissions and licenses.
