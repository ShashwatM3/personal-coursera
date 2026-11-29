# Adding measured transcripts and captions

## What counts as a transcript

A speech transcript records what a finished recording actually says. Its segment timestamps measure when those words occur, which makes transcript seeking, captions, and timestamp-aware tutoring possible. A lesson script or generation prompt describes intended speech and must not be presented as an actual recording transcript. The agent transcribes the downloaded media or uses a verified transcript supplied with that exact recording.

## The local transcription path

The optional `openai-whisper` package and ffmpeg provide a portable local transcription path. The agent installs them into the user's existing environment or uses a temporary `uv run` environment, without modifying a protected system Python. The first run downloads the selected speech model, and CPU transcription may take time depending on recording length and hardware. The script refuses to overwrite an existing transcript and writes the measured speech segments needed by the dashboard.

```bash
# ffmpeg supplies both ffmpeg and ffprobe; install it with the platform package manager.
uv run --with openai-whisper python scripts/transcribe.py \
  .runs/my-course/M1-video/M1-video.mp4 \
  .runs/my-course/M1-video/transcript.json --model base --language en
```

## The transcript format and review

A transcript is a JSON object with a nonempty `segments` array. Each segment has finite `start` and `end` seconds and a `text` string, and optional measured `words` improve caption splitting. The agent checks technical names, formulas, and representative passages against the actual audio rather than assuming speech recognition is accurate. The recording's corrections can be attached through an item's `notice` field, which the tutor considers alongside the transcript.

```json
{"source":"Measured speech timestamps","segments":[
  {"start":0.0,"end":4.8,"text":"A real passage from the recording."},
  {"start":4.8,"end":9.2,"text":"The next measured passage."}
]}
```

## The import and playback

The media importer validates the transcript, copies it into `transcripts/<item-id>.json`, and records that path in the planned item. The shared player displays measured timestamp links, and its CC control obtains WebVTT captions from the same segments. Word timestamps produce finer captions; segment-only transcripts divide text within the measured passage and are less precise. A recording with no measured transcript still plays, while its transcript, captions, and tutor clearly report the missing prerequisite.

```bash
python3 scripts/course.py import-media my-course M1-video \
  .runs/my-course/M1-video/M1-video.mp4 \
  --transcript .runs/my-course/M1-video/transcript.json
```
