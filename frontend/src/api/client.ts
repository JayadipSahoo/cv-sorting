import type {
  CandidateDetail,
  JobCreateResponse,
  MatchCreateResponse,
  MatchDetail,
  MatchExplanation,
  UploadCandidate,
} from "../types/api";

async function parseError(response: Response): Promise<never> {
  let message = `Request failed (${response.status})`;
  try {
    const body = await response.json();
    if (typeof body.detail === "string") message = body.detail;
    else if (body.detail?.detail) message = body.detail.detail;
    else if (body.detail?.code) message = body.detail.code;
  } catch {
    // ignore
  }
  throw new Error(message);
}

export async function uploadResumes(files: File[]): Promise<UploadCandidate[]> {
  const form = new FormData();
  files.forEach((file) => form.append("files", file));
  const response = await fetch("/api/v1/resumes/upload", {
    method: "POST",
    body: form,
  });
  if (!response.ok) await parseError(response);
  const payload = await response.json();
  return payload.candidates;
}

export async function createJob(input: {
  title?: string;
  text?: string;
  file?: File | null;
}): Promise<JobCreateResponse> {
  const hasFile = Boolean(input.file);
  const response = hasFile
    ? await (() => {
        const form = new FormData();
        if (input.title?.trim()) form.append("title", input.title.trim());
        if (input.text?.trim()) form.append("text", input.text);
        form.append("file", input.file as File);
        return fetch("/api/v1/jobs", { method: "POST", body: form });
      })()
    : await fetch("/api/v1/jobs", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          title: input.title,
          text: input.text ?? "",
        }),
      });
  if (!response.ok) await parseError(response);
  return response.json();
}

export async function deleteCandidate(candidateId: string): Promise<void> {
  const response = await fetch(`/api/v1/candidates/${candidateId}`, {
    method: "DELETE",
  });
  if (!response.ok) await parseError(response);
}

export async function startMatch(input: {
  job_id: string;
  candidate_ids: string[];
}): Promise<MatchCreateResponse> {
  const response = await fetch("/api/v1/matches", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(input),
  });
  if (!response.ok) await parseError(response);
  return response.json();
}

export async function getMatch(matchId: string): Promise<MatchDetail> {
  const response = await fetch(`/api/v1/matches/${matchId}`);
  if (!response.ok) await parseError(response);
  return response.json();
}

export async function getCandidateDetail(
  candidateId: string,
  matchId?: string,
): Promise<CandidateDetail> {
  const query = matchId ? `?match_id=${encodeURIComponent(matchId)}` : "";
  const response = await fetch(`/api/v1/candidates/${candidateId}${query}`);
  if (!response.ok) await parseError(response);
  return response.json();
}

export async function getMatchExplanation(
  matchId: string,
  candidateId: string,
): Promise<MatchExplanation> {
  const response = await fetch(
    `/api/v1/matches/${matchId}/candidates/${candidateId}`,
  );
  if (!response.ok) await parseError(response);
  return response.json();
}

export async function pollMatchUntilComplete(
  matchId: string,
  {
    intervalMs = 400,
    timeoutMs = 30000,
  }: { intervalMs?: number; timeoutMs?: number } = {},
): Promise<MatchDetail> {
  const started = Date.now();
  while (Date.now() - started < timeoutMs) {
    const detail = await getMatch(matchId);
    if (detail.status === "completed" || detail.status === "failed") {
      return detail;
    }
    await new Promise((resolve) => setTimeout(resolve, intervalMs));
  }
  throw new Error("Matching timed out");
}
