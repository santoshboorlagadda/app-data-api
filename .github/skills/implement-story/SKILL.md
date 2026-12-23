---
name: implement-story
description: Implement a user story in the current project using its knowledge files. Use when given a user story number and its details.
argument-hint: "story number and details"
---

# Implement a user story

1. Take the story number and details from the message. If either is missing, ask.
2. Read `.github/copilot-instructions.md` and the `docs/knowledge` files that relate to the story, including the table files under `docs/knowledge/database` for any data it touches.
3. Check them against the code.
4. Reply with a plan: affected endpoints or components, files, queries, tests and open questions. Wait for approval.
5. Make the smallest change that meets the story.
6. Add or update unit tests and run them.
7. Update `docs/knowledge` if behaviour changed.
8. Summarise the changes under the story number, including anything you could not verify.
