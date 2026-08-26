import { useMemo, useState } from "react";
import {
  createJob,
  getCandidateDetail,
  pollMatchUntilComplete,
  startMatch,
  uploadResumes,
} from "./api/client";
import { CandidateDetailPanel } from "./components/CandidateDetailPanel";
import { JobForm } from "./components/JobForm";
import { RankedTable } from "./components/RankedTable";
import { ResumeUpload } from "./components/ResumeUpload";
import { filterCandidates } from "./lib/filters";
import type {
  CandidateDetail,
  JobCreateResponse,
  MatchDetail,
  UploadCandidate,
} from "./types/api";
import "./index.css";

export default function App() {
  const [jobTitle, setJobTitle] = useState("Backend Engineer");
  const [jobText, setJobText] = useState(
    "Required skills: Java, Spring Boot, Kafka\nPreferred skills: Docker, AWS\nMinimum 3 years of backend experience.\nEducation: Computer Science",
  );
  const [jobFile, setJobFile] = useState<File | null>(null);
  const [job, setJob] = useState<JobCreateResponse | null>(null);
  const [candidates, setCandidates] = useState<UploadCandidate[]>([]);
  const [skillIndex, setSkillIndex] = useState<Record<string, string[]>>({});
  const [match, setMatch] = useState<MatchDetail | null>(null);
  const [processing, setProcessing] = useState(false);
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [detail, setDetail] = useState<CandidateDetail | null>(null);
  const [detailLoading, setDetailLoading] = useState(false);
  const [minScore, setMinScore] = useState(0);
  const [skillFilter, setSkillFilter] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  const filtered = useMemo(
    () =>
      filterCandidates(match?.results ?? [], {
        minScore,
        skillQuery: skillFilter,
        skillIndex,
      }),
    [match, minScore, skillFilter, skillIndex],
  );

  const canMatch = Boolean(job?.job_id && candidates.length > 0);

  async function handleSaveJob() {
    setError(null);
    try {
      const created = await createJob({
        title: jobTitle.trim() || undefined,
        text: jobText,
        file: jobFile,
      });
      setJob(created);
      setNotice(`Job saved: ${created.job_id}`);
      setMatch(null);
      setDetail(null);
      setSelectedId(null);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to save job");
    }
  }

  async function handleUpload(files: FileList | null) {
    if (!files || files.length === 0) return;
    setError(null);
    try {
      const uploaded = await uploadResumes(Array.from(files));
      setCandidates((prev) => [...prev, ...uploaded]);
      setNotice(`Uploaded ${uploaded.length} resume(s)`);
      // Prefetch skills for filtering after match; names appear from match results
      for (const item of uploaded) {
        try {
          const candidate = await getCandidateDetail(item.candidate_id);
          setSkillIndex((prev) => ({
            ...prev,
            [item.candidate_id]: candidate.skills,
          }));
        } catch {
          // optional enrichment
        }
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Upload failed");
    }
  }

  async function runMatch() {
    if (!job?.job_id || candidates.length === 0) return;
    setError(null);
    setProcessing(true);
    setDetail(null);
    setSelectedId(null);
    try {
      const started = await startMatch({
        job_id: job.job_id,
        candidate_ids: candidates.map((item) => item.candidate_id),
      });
      const completed = await pollMatchUntilComplete(started.match_id);
      setMatch(completed);
      setNotice(`Match ${completed.match_id} complete`);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Matching failed");
    } finally {
      setProcessing(false);
    }
  }

  async function handleSelect(candidateId: string) {
    if (!match) return;
    setSelectedId(candidateId);
    setDetailLoading(true);
    setError(null);
    try {
      const candidate = await getCandidateDetail(candidateId, match.match_id);
      setDetail(candidate);
      if (candidate.skills.length) {
        setSkillIndex((prev) => ({ ...prev, [candidateId]: candidate.skills }));
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load candidate");
    } finally {
      setDetailLoading(false);
    }
  }

  return (
    <div className="shell">
      <header className="hero">
        <p className="brand">CV Sorting</p>
        <h1>Rank candidates with evidence, not vibes.</h1>
        <p className="lede">
          Upload a job description and resumes. Get hybrid scores with requirement-level
          evidence you can explain to hiring managers.
        </p>
      </header>

      {(error || notice) && (
        <div className={`banner ${error ? "error" : "ok"}`} role="status">
          {error ?? notice}
        </div>
      )}

      <div className="layout">
        <div className="stack">
          <JobForm
            title={jobTitle}
            text={jobText}
            file={jobFile}
            onTitleChange={setJobTitle}
            onTextChange={setJobText}
            onFileChange={setJobFile}
            onSubmit={handleSaveJob}
            disabled={processing}
          />
          {job && (
            <p className="inline-meta">
              Active job: <code>{job.job_id}</code> · {job.title}
            </p>
          )}

          <ResumeUpload
            candidates={candidates}
            onUpload={handleUpload}
            disabled={processing}
          />

          <RankedTable
            match={match}
            processing={processing}
            selectedId={selectedId}
            minScore={minScore}
            skillFilter={skillFilter}
            filtered={filtered}
            onMinScoreChange={setMinScore}
            onSkillFilterChange={setSkillFilter}
            onSelect={handleSelect}
            onStartMatch={runMatch}
            onRerun={runMatch}
            canMatch={canMatch}
          />
        </div>

        <CandidateDetailPanel
          detail={detail}
          loading={detailLoading}
          onClose={() => {
            setDetail(null);
            setSelectedId(null);
          }}
        />
      </div>
    </div>
  );
}
