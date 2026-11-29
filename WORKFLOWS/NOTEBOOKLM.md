# Producing NotebookLM recordings

## The source-to-recording contract

The NotebookLM CLI receives approved source files and a prompt describing one planned course item. Every source must finish processing before generation begins, and a completed artifact is downloaded by its exact ID. Each configured profile represents a distinct verified account with its own notebook and source IDs. The helper implements this sequence with persistent receipts, while the installed CLI help remains authoritative when the service interface changes.

## The prepared input

The agent adds a planned audio or video item to the course manifest before generating it. Its prompt lives inside the private course folder, and its source files contain the complete relevant material, including the reviewed written lesson where appropriate. The helper accepts local files because access checks and source normalization have already occurred during course planning. A web page or recording can be used after its approved contents have been acquired into a suitable local source file.

```json
{"id":"M1-video","type":"video","title":"Module 1 explainer","file":"media/M1-video.mp4","mins":8}
```

```bash
python3 scripts/generate.py my-course M1-video \
  --source courses/my-course/lessons/M1.md \
  --source courses/my-course/sources/relevant-reading.md \
  --prompt courses/my-course/prompts/M1-video.txt
```

## The generation prompt

A teaching prompt names the learner's prior knowledge and the agreed perspective. It asks the recording to define each required term before using it, follow the prerequisite sequence, explain the important mechanisms, and demonstrate the agreed examples. End-to-end teaching explicitly says that this recording is part of the learner's sole study path, while a recap explicitly states the knowledge it assumes. The prompt also distinguishes source claims, unresolved disagreements, and explanatory examples rather than inviting unsupported additions.

A video prompt describes the diagrams or visible relationships needed to explain the lesson, using whiteboard-style explainers by default. An audio prompt asks for a deep dive whose dialogue teaches the same objectives with useful examples and transitions. Prompts for a custom perspective specify the user's requested voice and emphasis without changing factual scope. The media ratio is implemented by the actual planned item list rather than by asking one generator to approximate a percentage.

## The account checks and failover

Before using an account, the helper runs a passive live auth check and compares its reported email with the configured identity. The helper creates and saves a notebook ID, adds and saves source IDs, and requires each source wait to return `ready`. A generation failure with the exact `RATE_LIMITED` code allows it to continue to the next configured account, with at most three accounts considered. The exhausted profile receives a one-hour minimum cooldown in that item's receipt; this is a retry delay, not a promise that Google's quota resets in one hour.

A source error, protocol error, account mismatch, or unknown write result does not trigger automatic regeneration elsewhere. The helper marks a remote write before sending it and clears that marker only after receiving the resulting ID or a confirmed rate-limit rejection. A timeout after an artifact ID has been returned leaves that ID in the receipt, so rerunning the same command resumes the wait instead of creating a new recording. Each generation is sequential within its item, and an exclusive item lock prevents two processes from submitting it at the same time.

## The receipts and recovery

The receipt lives at `.runs/<course>/<item>/receipt.json` and records the source/prompt fingerprint, account profiles, notebook IDs, source IDs, artifact ID, and completed download. A changed source or prompt requires a new item ID, which preserves the earlier production record rather than reusing a mismatched artifact. An unconfirmed write needs manual reconciliation through exact-profile notebook or artifact listings before the receipt is updated with its known ID. A leftover lock can be removed only after the recorded PID is confirmed stopped, and `TROUBLESHOOTING.md` explains that recovery.

The helper downloads only after the artifact wait returns `completed`, using the saved artifact ID and notebook ID. The downloaded file remains in `.runs/` until the agent has inspected its actual content and created a measured transcript. A verified download is then imported into the planned manifest path using `scripts/course.py import-media`. Import refuses to replace existing media, so an updated recording receives deliberate handling instead of silently overwriting a learner's lesson.

## The direct CLI sequence

The sequence below is available when the helper's pinned contract differs from the installed CLI. The agent captures the full IDs from JSON output and substitutes them into every dependent command. A profile is passed on every call, so another workflow cannot change which account or notebook is used through global context. The last command downloads the specific completed artifact rather than whichever recording happens to be newest.

```bash
notebooklm --profile coursera-primary create "Course: module title" --json
notebooklm --profile coursera-primary source add lesson.md -n NOTEBOOK_ID --json
notebooklm --profile coursera-primary source wait SOURCE_ID -n NOTEBOOK_ID --timeout 600 --json
notebooklm --profile coursera-primary generate video --prompt-file prompt.txt \
  -n NOTEBOOK_ID -s SOURCE_ID --format explainer --style whiteboard --no-wait --retry 0 --json
notebooklm --profile coursera-primary artifact wait ARTIFACT_ID -n NOTEBOOK_ID --timeout 1800 --json
notebooklm --profile coursera-primary download video output.mp4 \
  -n NOTEBOOK_ID -a ARTIFACT_ID --no-clobber --json
```
