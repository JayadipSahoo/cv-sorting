import type { CandidateDetail } from "../types/api";

interface CandidateDetailProps {
  detail: CandidateDetail | null;
  loading?: boolean;
  onClose: () => void;
}

export function CandidateDetailPanel({ detail, loading, onClose }: CandidateDetailProps) {
  if (!detail && !loading) return null;

  const match = detail?.match_result;

  return (
    <aside className="detail-panel" aria-label="Candidate detail">
      <div className="detail-header">
        <div>
          <h2>{detail?.name ?? "Loading…"}</h2>
          {detail && <p className="muted">{detail.candidate_id}</p>}
        </div>
        <button type="button" className="button" onClick={onClose}>
          Close
        </button>
      </div>

      {loading && <p className="muted">Loading candidate details…</p>}

      {detail && match && (
        <>
          <div className="score-hero">
            <div>
              <span className="label">Overall</span>
              <strong>{match.overall_score}</strong>
            </div>
            <div>
              <span className="label">Recommendation</span>
              <strong>{match.recommendation}</strong>
            </div>
            {match.rank != null && (
              <div>
                <span className="label">Rank</span>
                <strong>#{match.rank}</strong>
              </div>
            )}
          </div>

          <section>
            <h3>Score breakdown</h3>
            <ul className="breakdown">
              {match.component_scores.map((component) => (
                <li key={component.component}>
                  <div>
                    <strong>{component.component.replaceAll("_", " ")}</strong>
                    {!component.included && (
                      <span className="muted"> — excluded ({component.missing_reason})</span>
                    )}
                  </div>
                  <div className="muted">
                    raw {component.raw_score ?? "—"} · weight {(component.weight * 100).toFixed(0)}% ·
                    weighted {component.weighted_score.toFixed(1)}
                  </div>
                </li>
              ))}
            </ul>
          </section>

          <section>
            <h3>Requirements & evidence</h3>
            <ul className="evidence-list">
              {match.requirement_scores.map((item) => (
                <li key={item.requirement}>
                  <div className="evidence-top">
                    <strong>{item.requirement}</strong>
                    <span>{item.missing_data ? "Missing" : item.score}</span>
                  </div>
                  {item.missing_data ? (
                    <p className="gap">{item.missing_reason}</p>
                  ) : (
                    <p>{item.evidence}</p>
                  )}
                </li>
              ))}
            </ul>
          </section>

          <section className="two-col">
            <div>
              <h3>Strengths</h3>
              <ul>
                {match.strengths.map((item) => (
                  <li key={item}>{item}</li>
                ))}
                {match.strengths.length === 0 && <li className="muted">None listed</li>}
              </ul>
            </div>
            <div>
              <h3>Gaps</h3>
              <ul>
                {match.gaps.map((item) => (
                  <li key={item}>{item}</li>
                ))}
                {match.gaps.length === 0 && <li className="muted">None listed</li>}
              </ul>
            </div>
          </section>

          {detail.skills.length > 0 && (
            <section>
              <h3>Skills</h3>
              <p className="skill-chips">
                {detail.skills.map((skill) => (
                  <span key={skill}>{skill}</span>
                ))}
              </p>
            </section>
          )}
        </>
      )}
    </aside>
  );
}
