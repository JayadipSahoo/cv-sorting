import type { MatchSummaryItem } from "../types/api";

export function filterCandidates(
  results: MatchSummaryItem[],
  {
    minScore = 0,
    skillQuery = "",
    skillIndex,
  }: {
    minScore?: number;
    skillQuery?: string;
    skillIndex?: Record<string, string[]>;
  },
): MatchSummaryItem[] {
  const needle = skillQuery.trim().toLowerCase();
  return results.filter((item) => {
    if (item.overall_score < minScore) return false;
    if (!needle) return true;
    const skills = skillIndex?.[item.candidate_id] ?? [];
    const haystack = [item.name ?? "", item.candidate_id, ...skills]
      .join(" ")
      .toLowerCase();
    return haystack.includes(needle);
  });
}
