interface JobFormProps {
  title: string;
  text: string;
  file: File | null;
  disabled?: boolean;
  onTitleChange: (value: string) => void;
  onTextChange: (value: string) => void;
  onFileChange: (file: File | null) => void;
  onSubmit: () => void;
}

export function JobForm({
  title,
  text,
  file,
  disabled,
  onTitleChange,
  onTextChange,
  onFileChange,
  onSubmit,
}: JobFormProps) {
  const canSubmit = Boolean(text.trim() || file);

  return (
    <section className="panel" aria-labelledby="job-heading">
      <div className="panel-header">
        <h2 id="job-heading">1. Job description</h2>
        <p>Paste the role requirements or upload a PDF/DOCX. Required and preferred skills stay separate in scoring.</p>
      </div>
      <label className="field">
        <span>Title</span>
        <input
          value={title}
          onChange={(event) => onTitleChange(event.target.value)}
          placeholder="Backend Engineer"
          disabled={disabled}
        />
      </label>
      <label className="field">
        <span>Description</span>
        <textarea
          value={text}
          onChange={(event) => onTextChange(event.target.value)}
          rows={8}
          placeholder="Required skills: Java, Spring Boot, Kafka&#10;Preferred: Docker, AWS&#10;Minimum 3 years experience..."
          disabled={disabled}
        />
      </label>
      <label className="field">
        <span>Or upload file (PDF/DOCX)</span>
        <input
          type="file"
          accept=".pdf,.docx,application/pdf,application/vnd.openxmlformats-officedocument.wordprocessingml.document"
          disabled={disabled}
          onChange={(event) => onFileChange(event.target.files?.[0] ?? null)}
        />
        {file && <span className="inline-meta">Selected: {file.name}</span>}
      </label>
      <button type="button" className="button primary" onClick={onSubmit} disabled={disabled || !canSubmit}>
        Save job
      </button>
    </section>
  );
}
