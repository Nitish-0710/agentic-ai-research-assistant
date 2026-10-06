import React from "react";
import { ResearchGapItem } from "../../types/research";

interface ResearchGapsPanelProps {
  gaps: ResearchGapItem[];
}

export const ResearchGapsPanel: React.FC<ResearchGapsPanelProps> = ({ gaps }) => {
  if (!gaps || gaps.length === 0) {
    return (
      <div className="research-panel-empty">
        <div className="panel-empty-icon">💡</div>
        <h3>No Identified Research Gaps Available</h3>
        <p>
          Research gaps identified by the ResearchGapAgent will be presented here to help highlight novel publication opportunities.
        </p>
      </div>
    );
  }

  return (
    <div className="research-gaps-container">
      <div className="panel-header-banner">
        <h2>Identified Research Gaps & Novel Opportunities ({gaps.length})</h2>
        <p>Gaps in existing literature identified for novel research contributions.</p>
      </div>

      <div className="gaps-grid">
        {gaps.map((gap, idx) => (
          <div key={gap.gap_id || idx} className="gap-card">
            <div className="gap-card-header">
              <span className="gap-icon">🎯</span>
              <h3 className="gap-title">{gap.title}</h3>
              {gap.impact_level && (
                <span className={`impact-badge impact-${gap.impact_level.toLowerCase()}`}>
                  {gap.impact_level} Impact
                </span>
              )}
            </div>

            <p className="gap-description">{gap.description}</p>

            {gap.reasoning && (
              <div className="gap-reasoning">
                <strong>Reasoning:</strong> {gap.reasoning}
              </div>
            )}

            {gap.suggested_approaches && gap.suggested_approaches.length > 0 && (
              <div className="suggested-approaches">
                <strong>Suggested Research Directions:</strong>
                <ul>
                  {gap.suggested_approaches.map((app, aIdx) => (
                    <li key={aIdx}>{app}</li>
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
