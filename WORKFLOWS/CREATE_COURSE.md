# Creating a course from your sources

## The purpose and stopping condition

A course is an ordered learning path made from the information the user wants considered. Its manifest controls what the dashboard displays, and its written lessons establish what the course actually teaches. The agent follows this workflow until the planned items are imported, the coverage review passes, and the dashboard can be studied in the intended order. An account limit, missing source, or failed recording is a specific incomplete item rather than a reason to claim that the whole course is complete.

## The intake conversation

The agent collects the topic, intended learner, prior knowledge, purpose, and time constraints in one compact intake. It asks what the course should cover, what information must be included, and what sources should be excluded. It also asks for a maximum or preferred module count, desired items per module, preferred audio/video types, and any proportion such as 50/50 or 75/25. Missing optional preferences can use the defaults below, while missing required source access or scope information stays explicit.

The default perspective is end-to-end teaching, with as many logically necessary modules as the agreed limit allows. The default media plan pairs an explainer video and an audio deep dive per module, plus a complete written lesson and a practice assignment. A requested proportion applies to the number of media items across the course, excluding readings and quizzes, and integer rounding is shown in the plan. A strict module cap that would remove important coverage leads to denser modules or an explicit scope decision rather than silent omission.

## The teaching perspective

A recap selects the important insights and assumes the learner already knows the surrounding material. End-to-end teaching assumes that this course is the learner's only study material, so it explains every important concept, defines terms before using them, and connects prerequisites in a logical order. Exam preparation organizes that teaching around the stated assessment scope, question styles, and practice under the relevant constraints. A practical application perspective teaches the material through worked tasks, decisions, and examples rather than treating every topic as a summary.

A critical comparison perspective places competing explanations or positions side by side and distinguishes their evidence and assumptions. A custom perspective records the user's own instructions about audience, purpose, emphasis, and voice. Perspectives can be combined, such as end-to-end teaching with exam-style practice, as long as the plan states which coverage obligation governs. The agent does not infer exclusions from a short recap request, an exam date, or a lecture title when the source inventory leaves the intended scope uncertain.

## The complete source inventory

The agent asks the user to identify every relevant informational entity, meaning each file, recording, website, document, notebook, reading, slide deck, assignment, rubric, or other source that should influence the course. Each source receives a stable ID, an access point, a role in the course, and an access status in `sources.md`. The agent actually reads or retrieves each entity, including linked attachments or pages that the user says are required. A reachable URL or readable filename alone does not prove that its full information has been acquired.

For a source that cannot be read, the agent asks where its access point is and how access should be obtained. An inaccessible signed-in page might require the user's authenticated browser, a connector, a local download, or an export; the agent uses an available CLI or connector first and Orca for browser work. Important recordings need transcription or their supplied transcripts, while scanned pages may need text extraction and visual inspection. No required source is dropped because it is difficult to retrieve, and a course plan is marked incomplete until the missing information or an explicit exclusion is resolved.

## The coverage map and sequence

A coverage map links each important concept to its source passages, prerequisite concepts, teaching module, planned media, and practice question. This map is especially important for end-to-end teaching because it reveals ideas that a polished overview might omit. The agent creates `brief.md`, `sources.md`, and `coverage.md` inside the new course folder using the repository templates. A suitable sequence introduces foundations first, then explains mechanisms, demonstrates applications, and finishes with synthesis or practice.

The plan states exact module and media counts, rounded proportions, estimated learning time, and how the selected perspective changes depth. The agent presents that plan for review while continuing safe source preparation and writing. A request to create the course already authorizes the normal generation steps matching that request, so the plan is a concrete progress update rather than an automatic extra approval gate. A new cost, unavailable account, or scope change that the request did not cover is raised before that dependent work begins.

## The course folder and written lessons

The scaffold command creates only a course folder and clearly labeled draft readings, and `COURSE_FORMAT.md` defines the manifest fields. The agent replaces those drafts with complete lessons from the verified sources and updates the manifest with the agreed module titles, goals, and item order. Item IDs remain stable after publication so saved notes, quiz answers, and playback positions continue to refer to the same lesson. Planned recordings appear as pending until an actual file exists, which allows the course to be inspected during production.

```bash
python3 scripts/course.py new my-course --title "My course title" --modules 4
python3 scripts/course.py validate my-course
```

Each written lesson defines its concepts plainly, explains their relationships, and provides worked examples where understanding requires one. It preserves qualifications, disagreements, formulas, code explanations, and exclusions that matter to the user's chosen scope. A media prompt is written from that lesson and the relevant source selections, with explicit teaching objectives and boundaries. The agent reviews the lesson against its coverage map before using it as the main NotebookLM teaching source.

## The media and NotebookLM stage

The agent follows `NOTEBOOKLM.md` for each planned recording, using the selected account order and explicit notebook, source, and artifact IDs. An explainer video explains mechanisms and visual relationships, while an audio deep dive adds dialogue, examples, or synthesis appropriate to the perspective. Multiple media items should complement one another rather than repeat identical summaries unless the user wants interchangeable study formats. Only a confirmed rate limit permits automatic account failover, and a timeout preserves the current artifact for inspection and resume.

The generation helper writes downloads and receipts into `.runs/<course>/<item>/` and never imports an unreviewed artifact automatically. The agent checks the actual audio or video, verifies its technical terms and factual coverage against the sources, and records any corrections needed before publication. A missing concept is addressed through an additional explanation, a corrected reading, or an authorized regeneration, and the coverage map records what was fixed. A claim about visual teaching requires checking representative video frames as well as the spoken transcript.

## The transcripts, quizzes, and import

The agent follows `TRANSCRIPTS.md` to obtain measured speech timestamps from the finished recording. It follows `QUIZZES.md` to create source-grounded questions and model answers that test explanation, comparison, and application. The import command copies reviewed media into the planned local path, attaches a timed transcript, and records measured duration without changing the item ID. The dashboard picks up the updated manifest and files without a build step.

```bash
python3 scripts/course.py import-media my-course M1-video \
  .runs/my-course/M1-video/M1-video.mp4 \
  --transcript .runs/my-course/M1-video/transcript.json
```

## The completion review

The agent verifies every required source and important concept against the final coverage map. It confirms the requested perspective, module limit, media proportions, working downloads, actual transcripts, quiz answers, and visible pending items. A local dashboard check covers course navigation, media seeking, captions, transcript timestamp links, notes, practice feedback when configured, and saved progress. The completion message links the course and states any remaining unavailable item or untested live integration, so the learner knows whether the course is ready to be their sole study material.
