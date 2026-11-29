# The course file format

## The manifest and file paths

A course lives in `courses/<slug>/`, and its `course.json` manifest provides the catalog and learner pages. The slug uses lowercase letters, numbers, underscores, and hyphens, while module and item IDs can also use uppercase letters. File paths are relative to that course folder, and paths or symlinks that escape it are rejected. The dashboard reads the manifest on each request, so no build or per-course frontend copy is needed.

## The structure

The course requires a `title` and a nonempty `parts` array. Each part has a `title` and a nonempty `modules` array, and each module has an `id`, `title`, and ordered `items` list. A module's optional `goals` field is Markdown, while optional course fields include `description`, `provider`, `perspective`, and `language`. Module IDs must be unique within the course, and item IDs must be unique across all of its modules.

```json
{
  "title":"My course","description":"What this course teaches",
  "provider":"My learning library","perspective":"End-to-end teaching","language":"en",
  "parts":[{"title":"Foundations","modules":[{
    "id":"M1","title":"First concepts","goals":"1. Explain the first concept.",
    "items":[
      {"id":"M1-video","type":"video","title":"Explainer","file":"media/M1-video.mp4","mins":8},
      {"id":"M1-audio","type":"audio","title":"Deep dive","file":"media/M1-audio.m4a","mins":12},
      {"id":"M1-reading","type":"reading","title":"Written lesson","file":"lessons/M1.md","mins":6},
      {"id":"M1-quiz","type":"quiz","title":"Check yourself","mins":6,
       "quiz":[{"q":"What does the concept explain?","a":"The essential source-grounded answer."}]}
    ]
  }]}]
}
```

## The item fields

A supported item type is `video`, `audio`, `reading`, or `quiz`. Every item has a stable `id`, a `title`, and positive estimated `mins`; a media import replaces the estimate with a rounded measured duration. Readings name an existing `.md` or `.txt` file, quizzes contain nonempty question/model-answer pairs, and recordings name a supported file inside `media/`. A missing planned recording is displayed as pending, while a missing reading prevents validation because it would leave a study item without its content.

A reviewed recording can add `transcript_file` pointing to measured speech JSON inside the course folder. The same transcript supplies the player, captions, and timestamp-aware tutor, while optional `source` identifies the recording and optional `notice` records factual corrections or caveats. The only downloadable course files are those named by an item's `file` or `transcript_file`, so inventories, private prompts, and generation receipts remain outside the download surface. `scripts/course.py validate <slug>` checks the manifest and lists missing planned recordings before publication.

## The personal data boundary

A fresh clone includes only the original example course, and new course folders are ignored by Git. Progress is stored separately in `.state/<slug>.json`, and changing a lesson's content does not require moving or clearing that state. A changed item ID creates a different lesson identity, which is why existing IDs remain stable when media arrives. Sharing a personal course requires a deliberate separate copy of its folder and the necessary source permissions, while authentication profiles and configuration remain machine-local.
