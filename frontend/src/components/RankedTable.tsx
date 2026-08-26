import type { MatchDetail, MatchSummaryItem } from "../types/api";

interface RankedTableProps {
  match: MatchDetail | null;
  processing: boolean;
  selectedId: string | null;
  minScore: number;
  skillFilter: string;
  filtered: MatchSummaryItem[];
  onMinScoreChange: (value: number) => void;
  onSkillFilterChange: (value: string) => void;
  onSelect: (candidateId: string) => void;
  onStartMatch: () => void;
  onRerun: () => void;
  canMatch: boolean;
}

export function RankedTable({
  match,
  processing,
  selectedId,
  minScore,
  skillFilter,
  filtered,
  onMinScoreChange,
  onSkillFilterChange,
  onSelect,
  onStartMatch,
  onRerun,
  canMatch,
}: RankedTableProps) {
  return (
    <section className="panel" aria-labelledby="results-heading">
      <div className="panel-header row">
        <div>
          <h2 id="results-heading">3. Ranked candidates</h2>
          <p>Hybrid score from skills, experience, projects, education, and semantic fit.</p>
        </div>
        <div className="actions">
          <button type="button" className="button primary" onClick={onStartMatch} disabled={!canMatch || processing}>
            {processing ? "Matching…" : "Start matching"}
          </button>
          <button type="button" className="button" onClick={onRerun} disabled={!canMatch || processing || !match}>
            Re-run
          </button>
        </div>
      </div>

      {processing && (
        <div className="status-banner" role="status">
          Processing match
          {match?.progress
            ? ` (${match.progress.completed}/${match.progress.total})`
            : "…"}
        </div>
      )}

      {match && (
        <>
          <div className="filters">
            <label className="field compact">
              <span>Min score</span>
              <input
                type="number"
                min={0}
                max={100}
                value={minScore}
                onChange={(event) => onMinScoreChange(Number(event.target.value) || 0)}
              />
            </label>
            <label className="field compact grow">
              <span>Filter by skill / name</span>
              <input
                value={skillFilter}
                onChange={(event) => onSkillFilterChange(event.target.value)}
                placeholder="e.g. Java, Kafka"
              />
            </label>
          </div>

          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Rank</th>
                  <th>Candidate</th>
                  <th>Score</th>
                  <th>Recommendation</th>
                </tr>
              </thead>
              <tbody>
                {filtered.map((item) => (
                  <tr
                    key={item.candidate_id}
                    className={selectedId === item.candidate_id ? "selected" : undefined}
                    onClick={() => onSelect(item.candidate_id)}
                  >
                    <td>{item.rank ?? "—"}</td>
                    <td>
                      <strong>{item.name || item.candidate_id}</strong>
                      <div className="muted">{item.candidate_id}</div>
                    </td>
                    <td>
                      <span className="score">{item.overall_score}</span>
                    </td>
                    <td>{item.recommendation}</td>
                  </tr>
                ))}
                {filtered.length === 0 && (
                  <tr>
                    <td colSpan={4} className="empty">
                      No candidates match the current filters.
                    </td>
                  </tr>
                )}
              </tbody>
            </table>
          </div>
        </>
      )}
    </section>
  );
}
