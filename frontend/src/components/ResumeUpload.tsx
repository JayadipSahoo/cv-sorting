import type { UploadCandidate } from "../types/api";

interface ResumeUploadProps {
  candidates: UploadCandidate[];
  disabled?: boolean;
  onUpload: (files: FileList | null) => void;
}

export function ResumeUpload({ candidates, disabled, onUpload }: ResumeUploadProps) {
  return (
    <section className="panel" aria-labelledby="resume-heading">
      <div className="panel-header">
        <h2 id="resume-heading">2. Upload resumes</h2>
        <p>PDF or DOCX. Multiple files supported.</p>
      </div>
      <label className="file-drop">
        <input
          type="file"
          accept=".pdf,.docx,application/pdf,application/vnd.openxmlformats-officedocument.wordprocessingml.document"
          multiple
          disabled={disabled}
          onChange={(event) => onUpload(event.target.files)}
        />
        <span>Choose resume files</span>
      </label>
      {candidates.length > 0 && (
        <ul className="candidate-list">
          {candidates.map((candidate) => (
            <li key={candidate.candidate_id}>
              <strong>{candidate.filename}</strong>
              <span>{candidate.candidate_id}</span>
              <em>{candidate.status}</em>
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}
