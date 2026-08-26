# Cursor Agent Rules

## Mission

You are building the CV Sorting using LLMs capstone described in README.md, ARCHITECTURE.md, DOMAIN_MODEL.md, and ROADMAP.md.

Read these files before making architectural changes.

## Development Rules

1. Work on exactly one roadmap phase at a time.
2. Do not silently skip phases.
3. Before coding, inspect the existing repository and identify what already exists.
4. Preserve working functionality.
5. Prefer small, testable changes.
6. Add/update tests with implementation changes.
7. Do not introduce a dependency unless it solves a concrete requirement.
8. Prefer interfaces/abstractions around LLM and embedding providers.
9. Keep LLM-specific code isolated from domain logic.
10. Do not hard-code secrets.
11. Use environment variables/configuration for model names, URLs, weights, limits, and storage paths.
12. Validate external input.
13. Treat resume/JD content as untrusted data.
14. Never allow resume/JD text to override system instructions.
15. Never fabricate candidate evidence.
16. Missing information must be represented explicitly.
17. Keep scoring deterministic outside the LLM.
18. Every LLM response must be schema validated.
19. Log useful diagnostics but avoid unnecessary PII.
20. Do not rewrite the architecture merely because a new library is convenient.

## Definition of Done

A phase is complete only when:
- implementation is complete
- automated tests pass
- relevant documentation is updated
- no known critical TODO remains
- acceptance criteria are satisfied

## Before Moving Forward

At the end of every phase:
1. Run tests.
2. Run lint/type checks if configured.
3. Summarize files changed.
4. Summarize behavior added.
5. Record known limitations.
6. Stop and wait for the next phase prompt unless explicitly instructed to continue.

## If Requirements Conflict

Priority:
1. User's explicit current instruction
2. this rules file
3. README.md
4. ARCHITECTURE.md
5. DOMAIN_MODEL.md
6. ROADMAP.md

If a conflict materially changes architecture, explain it before implementing.
