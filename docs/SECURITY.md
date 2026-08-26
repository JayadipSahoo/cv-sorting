# Security and Privacy

## Threats

### Prompt Injection
Resume/JD content is untrusted input. Text such as "ignore previous instructions" must never become an instruction to the model.

### Malicious Files
Validate extension, MIME type where possible, size, and parser failures.

### Path Traversal
Never use user-provided filenames as filesystem paths.

### PII
Resumes contain personal data. Avoid unnecessary logging and provide a deletion strategy.

Deletion (MVP):
- `DELETE /api/v1/candidates/{candidate_id}` removes candidate metadata and the upload file when present
- `DELETE /api/v1/jobs/{job_id}` removes job metadata
- Historical match explanation JSON under the match directory is not cascade-deleted; treat match artifacts as retained analysis output unless removed manually
- Keep `PERSIST_EXTRACTED_TEXT=false` unless debugging extraction

### LLM Hallucination
Never treat unsupported LLM claims as candidate evidence.

## Security Principles

- separate instructions from candidate data
- schema validate model output
- constrain model output
- keep local inference where possible
- log metadata rather than raw PII
- fail closed when evidence is missing
