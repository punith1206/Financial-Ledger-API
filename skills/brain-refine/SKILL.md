---
name: brain-refine
description: Organize the project Second Brain using its existing PARA folders, merge duplicate notes carefully, and repair wikilinks.
---

# Brain Refine

## Purpose
Maintain the repository's `brain/` knowledge base using the PARA structure defined by the project workflow.

## Instructions
1. Read `AGENTS.md`, `brain/index.md`, `brain/log.md` and relevant existing notes before making changes.
2. Use the existing folders: `brain/inbox/`, `brain/projects/`, `brain/areas/`, `brain/resources/` and `brain/archive/`. Do not create new PARA categories.
3. Move each note to the folder that best matches its current purpose.
4. Before merging notes, compare their content. Preserve unique facts and useful links; do not discard information silently.
5. Repair broken `[[wikilinks]]` using actual repository filenames. Do not invent note names.
6. Update `brain/index.md` when note locations or important links change.
7. Record the work in `brain/log.md` using the repository's existing format.
8. Limit changes to notes involved in the requested refinement. Do not rewrite the entire brain.
9. If a note conflicts with the SRS or another authoritative project document, report the conflict instead of choosing a new requirement.
10. Submit brain changes through a pull request.

## Output
Report notes moved, notes merged, links fixed, index/log updates and unresolved conflicts.

## Reference
Use existing distilled notes such as [[Ledger-Design]] and [[SQLite-Transactions]] where relevant.
