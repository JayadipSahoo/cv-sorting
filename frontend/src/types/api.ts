export type Recommendation =
  | "Strong Match"
  | "Moderate Match"
  | "Weak Match"
  | "Poor Match";

export interface UploadCandidate {
  candidate_id: string;
  filename: string;
  status: string;
  extraction_status?: string | null;
  structured_status?: string | null;
}

export interface JobCreateResponse {
  job_id: string;
  title: string;
  status: string;
}

export interface MatchCreateResponse {
  match_id: string;
  status: string;
  job_id: string;
  candidate_count: number;
}

export interface MatchSummaryItem {
  candidate_id: string;
  name?: string | null;
  overall_score: number;
  recommendation: Recommendation;
  rank?: number | null;
}

export interface MatchDetail {
  match_id: string;
  job_id: string;
  status: string;
  progress?: { completed: number; total: number } | null;
  results: MatchSummaryItem[];
}

export interface ComponentScore {
  component: string;
  raw_score: number | null;
  weight: number;
  weighted_score: number;
  included: boolean;
  missing_reason?: string | null;
}

export interface RequirementScore {
  requirement: string;
  score: number | null;
  evidence: string | null;
  source: string;
  missing_data: boolean;
  missing_reason?: string | null;
}

export interface MatchExplanation {
  match_id: string;
  candidate_id: string;
  job_id: string;
  overall_score: number;
  component_scores: ComponentScore[];
  requirement_scores: RequirementScore[];
  strengths: string[];
  gaps: string[];
  recommendation: Recommendation;
  rank?: number | null;
  quality_notes: string[];
}

export interface CandidateDetail {
  candidate_id: string;
  name: string;
  contact: { email?: string | null; phone?: string | null };
  skills: string[];
  experience: Array<{
    company: string;
    role: string;
    years?: number | null;
    skills: string[];
    responsibilities: string[];
  }>;
  education: Array<{
    degree: string;
    field?: string | null;
    institution?: string | null;
  }>;
  projects: Array<{
    name: string;
    description?: string | null;
    technologies: string[];
  }>;
  certifications: Array<{ name: string; issuer?: string | null; year?: number | null }>;
  match_result?: MatchExplanation | null;
}
