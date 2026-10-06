import React from "react";
import { ReviewerFeedback } from "../../types/research";

interface ReviewerPanelProps {
  reviews: ReviewerFeedback[];
}

export const ReviewerPanel: React.FC<ReviewerPanelProps> = ({ reviews }) => {
  if (!reviews || reviews.length === 0) {
    return (
      <div className="research-panel-empty">
        <div className="panel-empty-icon">👩‍⚖️</div>
        <h3>No Reviewer Simulation Available</h3>
        <p>
          Simulated peer reviews and score evaluations produced by the ReviewerSimulationAgent will appear here for publication pre-screening.
        </p>
      </div>
    );
  }

  const getVerdictClass = (verdict: string) => {
    switch (verdict.toUpperCase()) {
      case "ACCEPT":
        return "verdict-accept";
      case "REVISE":
        return "verdict-revise";
      case "REJECT":
        return "verdict-reject";
      default:
        return "verdict-revise";
    }
  };

  return (
    <div className="reviewer-panel-container">
      <div className="panel-header-banner">
        <h2>Peer Reviewer Simulation & Score Evaluations</h2>
        <p>
          Automated pre-submission peer evaluation simulating journal and conference review committees.
        </p>
      </div>

      <div className="reviews-grid">
        {reviews.map((rev, idx) => (
          <div key={rev.reviewer_id || idx} className="reviewer-card">
            <div className="reviewer-card-header">
              <div className="reviewer-identity">
                <span className="reviewer-avatar">👩‍🔬</span>
                <div>
                  <h3 className="reviewer-name">{rev.reviewer_id}</h3>
                  <span className="reviewer-role">{rev.reviewer_role}</span>
                </div>
              </div>

              <span className={`verdict-badge ${getVerdictClass(rev.overall_verdict)}`}>
                Verdict: {rev.overall_verdict}
              </span>
            </div>

            {rev.scores && rev.scores.length > 0 && (
              <div className="scores-section">
                <h4>Evaluation Category Scores</h4>
                <div className="scores-grid">
                  {rev.scores.map((sc, sIdx) => {
                    const pct = Math.round((sc.score / sc.max_score) * 100);

                    return (
                      <div key={sIdx} className="score-row">
                        <div className="score-label-bar">
                          <span className="cat-name">{sc.category}</span>
                          <span className="cat-score">
                            {sc.score} / {sc.max_score} ({pct}%)
                          </span>
                        </div>
                        <div className="score-bar-bg">
                          <div
                            className="score-bar-fill"
                            style={{ width: `${pct}%` }}
                          />
                        </div>
                      </div>
                    );
                  })}
                </div>
              </div>
            )}

            <div className="feedback-columns">
              {rev.strengths && rev.strengths.length > 0 && (
                <div className="feedback-col strengths-col">
                  <h4>✅ Strengths</h4>
                  <ul>
                    {rev.strengths.map((str, sIdx) => (
                      <li key={sIdx}>{str}</li>
                    ))}
                  </ul>
                </div>
              )}

              {rev.weaknesses && rev.weaknesses.length > 0 && (
                <div className="feedback-col weaknesses-col">
                  <h4>⚠️ Areas for Improvement</h4>
                  <ul>
                    {rev.weaknesses.map((wkn, wIdx) => (
                      <li key={wIdx}>{wkn}</li>
                    ))}
                  </ul>
                </div>
              )}
            </div>

            {rev.suggestions && rev.suggestions.length > 0 && (
              <div className="suggestions-box">
                <h4>💡 Actionable Review Suggestions</h4>
                <ul>
                  {rev.suggestions.map((sug, sgIdx) => (
                    <li key={sgIdx}>{sug}</li>
                  ))}
                </ul>
              </div>
            )}
          </div>
        ))}
      </div>
    </div>
  );
};
