import React from "react";
import { PublicationRecommendation } from "../../types/research";
import { useWorkflow } from "../../context/useWorkflow";

interface PublicationRecommendationsPanelProps {
  recommendations: PublicationRecommendation[];
}

export const PublicationRecommendationsPanel: React.FC<
  PublicationRecommendationsPanelProps
> = ({ recommendations }) => {
  const { approvedItems, toggleItemApproval } = useWorkflow();

  if (!recommendations || recommendations.length === 0) {
    return (
      <div className="research-panel-empty">
        <div className="panel-empty-icon">🎯</div>
        <h3>No Publication Recommendations Available</h3>
        <p>
          Conference and Journal recommendations produced by publication support agents will appear here for submission targeting.
        </p>
      </div>
    );
  }

  const conferences = recommendations.filter((r) => r.type === "conference");
  const journals = recommendations.filter((r) => r.type === "journal");

  const renderRecommendationCard = (item: PublicationRecommendation) => {
    const isApproved = Boolean(approvedItems[item.id]);

    return (
      <div
        key={item.id}
        className={`recommendation-card ${isApproved ? "rec-approved" : ""}`}
      >
        <div className="rec-card-top">
          <div className="rec-title-group">
            <span className="rec-type-badge">
              {item.type === "conference" ? "🏛️ Conference" : "📖 Journal"}
            </span>
            <h4 className="rec-name">{item.name}</h4>
          </div>

          <button
            className={`approval-btn ${isApproved ? "is-approved" : ""}`}
            onClick={() => toggleItemApproval(item.id)}
            type="button"
          >
            {isApproved ? "✓ Targeted Venue" : "Target Venue"}
          </button>
        </div>

        <div className="rec-metrics-row">
          {item.deadline_or_frequency && (
            <span className="metric-tag">
              🗓️ Deadline / Frequency: {item.deadline_or_frequency}
            </span>
          )}
          {item.impact_factor && (
            <span className="metric-tag">
              📈 Impact Factor / Ranking: {item.impact_factor}
            </span>
          )}
          {item.acceptance_rate && (
            <span className="metric-tag">
              📊 Acceptance Rate: {item.acceptance_rate}
            </span>
          )}
        </div>

        <div className="rec-rationale">
          <strong>Match Rationale:</strong> {item.match_rationale}
        </div>
      </div>
    );
  };

  return (
    <div className="publication-recommendations-container">
      <div className="panel-header-banner">
        <h2>Publication Target Recommendations ({recommendations.length})</h2>
        <p>
          Targeted venue selection based on manuscript focus, scope, and impact goals.
        </p>
      </div>

      {conferences.length > 0 && (
        <div className="rec-section">
          <h3 className="rec-section-title">🏛️ Recommended Conferences</h3>
          <div className="rec-grid">
            {conferences.map(renderRecommendationCard)}
          </div>
        </div>
      )}

      {journals.length > 0 && (
        <div className="rec-section">
          <h3 className="rec-section-title">📖 Recommended Journals</h3>
          <div className="rec-grid">{journals.map(renderRecommendationCard)}</div>
        </div>
      )}
    </div>
  );
};
