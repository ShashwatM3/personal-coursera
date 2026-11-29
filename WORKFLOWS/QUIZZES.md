# Creating meaningful practice questions

## The learning purpose

A practice assignment checks whether the learner can recover and use the module's important ideas. The agent writes questions from the reviewed lesson and source coverage map, with model answers that state the essential meaning. Useful questions ask for explanations, comparisons, applications, or interpretation of a worked example rather than only isolated vocabulary. An end-to-end course includes practice for every important concept where a question meaningfully checks understanding.

## The manifest format

Each quiz is a module item with a stable ID and a nonempty `quiz` list. Every list entry has a `q` question and an `a` model answer, and the written lesson in that same module provides the evidence for AI checks. Multiple quiz items can coexist because the player passes the exact quiz item ID when asking for feedback. The agent validates questions and answers against the sources before publishing them in the course.

```json
{
  "id":"M1-quiz","type":"quiz","title":"Check yourself","mins":8,
  "quiz":[
    {"q":"Explain the concept and give a new example.","a":"The essential explanation and a valid example, grounded in the lesson."}
  ]
}
```

## The feedback and grades

The learner writes an answer before revealing the model answer or requesting AI feedback. Self-checking works without a subscription, and optional AI feedback accepts correct paraphrases while identifying missing or incorrect essential ideas. The server sends the exact question, model answer, submitted answer, and module readings to the configured provider; the browser cannot replace the server's reference answer through the assessment request. A displayed passing score is practice progress rather than an official exam grade, and the default threshold is 80 percent.

## The authoring review

The agent checks that each question has enough context, one clear learning objective, and an answer supported by the lesson. It ensures that model answers do not require hidden knowledge or demand details beyond what the question asks. Source disagreements remain explicit rather than being graded as a single certain answer. Restricted assessment material is treated according to the user's stated scope, and an agent should teach relevant concepts rather than quietly importing excluded answer keys.
