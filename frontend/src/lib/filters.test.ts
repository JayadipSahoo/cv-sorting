import { describe, expect, it } from "vitest";
import { filterCandidates } from "../lib/filters";
import type { MatchSummaryItem } from "../types/api";

const results: MatchSummaryItem[] = [
  {
    candidate_id: "C001",
    name: "Jane Doe",
    overall_score: 91,
    recommendation: "Strong Match",
    rank: 1,
  },
  {
    candidate_id: "C002",
    name: "John Smith",
    overall_score: 42,
    recommendation: "Weak Match",
    rank: 2,
  },
];

describe("filterCandidates", () => {
  it("filters by minimum score", () => {
    const filtered = filterCandidates(results, { minScore: 50 });
    expect(filtered).toHaveLength(1);
    expect(filtered[0].candidate_id).toBe("C001");
  });

  it("filters by skill using skill index", () => {
    const filtered = filterCandidates(results, {
      skillQuery: "kafka",
      skillIndex: {
        C001: ["Java", "Kafka"],
        C002: ["SEO"],
      },
    });
    expect(filtered.map((item) => item.candidate_id)).toEqual(["C001"]);
  });

  it("matches candidate name", () => {
    const filtered = filterCandidates(results, { skillQuery: "john" });
    expect(filtered).toHaveLength(1);
    expect(filtered[0].name).toBe("John Smith");
  });
});
