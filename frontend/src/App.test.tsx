import { cleanup, render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import App from "./App";

const api = vi.hoisted(() => ({
  createJob: vi.fn(),
  uploadResumes: vi.fn(),
  startMatch: vi.fn(),
  pollMatchUntilComplete: vi.fn(),
  getCandidateDetail: vi.fn(),
  getMatch: vi.fn(),
  getMatchExplanation: vi.fn(),
}));

vi.mock("./api/client", () => api);

describe("recruiter critical flow", () => {
  afterEach(() => {
    cleanup();
  });

  beforeEach(() => {
    vi.clearAllMocks();
    api.createJob.mockResolvedValue({
      job_id: "JOB001",
      title: "Backend Engineer",
      status: "created",
    });
    api.uploadResumes.mockResolvedValue([
      {
        candidate_id: "C001",
        filename: "jane.pdf",
        status: "uploaded",
      },
    ]);
    api.startMatch.mockResolvedValue({
      match_id: "M001",
      status: "completed",
      job_id: "JOB001",
      candidate_count: 1,
    });
    api.pollMatchUntilComplete.mockResolvedValue({
      match_id: "M001",
      job_id: "JOB001",
      status: "completed",
      results: [
        {
          candidate_id: "C001",
          name: "Jane Doe",
          overall_score: 88,
          recommendation: "Strong Match",
          rank: 1,
        },
      ],
    });
    api.getCandidateDetail.mockImplementation(async (candidateId: string, matchId?: string) => ({
      candidate_id: candidateId,
      name: "Jane Doe",
      contact: {},
      skills: ["Java", "Kafka"],
      experience: [],
      education: [],
      projects: [],
      certifications: [],
      match_result: matchId
        ? {
            match_id: matchId,
            candidate_id: candidateId,
            job_id: "JOB001",
            overall_score: 88,
            component_scores: [
              {
                component: "required_skills",
                raw_score: 100,
                weight: 0.5,
                weighted_score: 50,
                included: true,
              },
            ],
            requirement_scores: [
              {
                requirement: "Java",
                score: 100,
                evidence: "Java used as Backend Engineer at Acme Corp",
                source: "rule",
                missing_data: false,
              },
            ],
            strengths: ["Java used as Backend Engineer at Acme Corp"],
            gaps: [],
            recommendation: "Strong Match",
            rank: 1,
            quality_notes: [],
          }
        : null,
    }));
  });

  it("saves a job, uploads resumes, matches, and opens candidate detail", async () => {
    const user = userEvent.setup();
    render(<App />);

    expect(screen.getByText("CV Sorting")).toBeInTheDocument();

    await user.click(screen.getByRole("button", { name: "Save job" }));
    await waitFor(() => expect(api.createJob).toHaveBeenCalled());
    expect(await screen.findByText(/Job saved: JOB001/)).toBeInTheDocument();

    const fileInput = document.querySelector(
      'input[type="file"][multiple]',
    ) as HTMLInputElement;
    const file = new File(["resume"], "jane.pdf", { type: "application/pdf" });
    await user.upload(fileInput, file);
    await waitFor(() => expect(api.uploadResumes).toHaveBeenCalled());
    expect(await screen.findByText("jane.pdf")).toBeInTheDocument();

    await user.click(screen.getByRole("button", { name: "Start matching" }));
    await waitFor(() => expect(api.startMatch).toHaveBeenCalled());
    expect(await screen.findByText("Jane Doe")).toBeInTheDocument();
    expect(screen.getByText("88")).toBeInTheDocument();

    await user.click(screen.getByText("Jane Doe"));
    expect(await screen.findByText("Score breakdown")).toBeInTheDocument();
    expect(screen.getByText("Requirements & evidence")).toBeInTheDocument();
    expect(screen.getAllByText(/Java used as Backend Engineer/).length).toBeGreaterThan(0);
  });

  it("filters ranked results by minimum score", async () => {
    const user = userEvent.setup();
    api.pollMatchUntilComplete.mockResolvedValue({
      match_id: "M001",
      job_id: "JOB001",
      status: "completed",
      results: [
        {
          candidate_id: "C001",
          name: "Jane Doe",
          overall_score: 88,
          recommendation: "Strong Match",
          rank: 1,
        },
        {
          candidate_id: "C002",
          name: "Low Fit",
          overall_score: 30,
          recommendation: "Poor Match",
          rank: 2,
        },
      ],
    });

    render(<App />);
    await user.click(screen.getByRole("button", { name: "Save job" }));
    await waitFor(() => expect(api.createJob).toHaveBeenCalled());

    const fileInput = document.querySelector(
      'input[type="file"][multiple]',
    ) as HTMLInputElement;
    await user.upload(fileInput, new File(["x"], "a.pdf", { type: "application/pdf" }));
    await waitFor(() => expect(api.uploadResumes).toHaveBeenCalled());

    await user.click(screen.getByRole("button", { name: "Start matching" }));
    expect(await screen.findByText("Low Fit")).toBeInTheDocument();

    const minScore = screen.getByLabelText("Min score");
    await user.clear(minScore);
    await user.type(minScore, "50");
    expect(screen.queryByText("Low Fit")).not.toBeInTheDocument();
    expect(screen.getByText("Jane Doe")).toBeInTheDocument();
  });
});
