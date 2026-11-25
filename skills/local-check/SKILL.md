---
name: local-check
description: Check whether the project can be built, tested and run locally, including its read-only health endpoint, and report each result.
---

# Local Check

## Purpose
Verify the project on a team member's machine using the actual setup and commands documented in the repository.

## Instructions
1. Read `AGENTS.md`, `README.md`, `pyproject.toml` and current project files before running commands.
2. Identify the documented environment setup and build/validation command. Do not invent a command if the repository does not define one.
3. Run the documented build or project validation step. Record PASS, FAIL or BLOCKED.
4. Run the automated test suite using the repository's documented command. Record the result.
5. Start the local server using the documented command. Record whether it starts.
6. Call the read-only `GET /health` endpoint using the documented local address and port. Do not call write endpoints.
7. Record PASS, FAIL or BLOCKED for each step, with the command used and a short result.
8. If a step cannot run because implementation or required files do not exist yet, mark it BLOCKED / NOT IMPLEMENTED and explain why. Do not claim success or invent substitute commands.
9. Do not change application files while performing this check. Report failures for the project owner.
10. Do not print or expose secrets, including the admin token.

## Output
A concise checklist for build/project validation, automated tests, server startup, `GET /health`, and the overall result.

## Reference
Use [[SQLite-Transactions]] as a project reference where relevant.
