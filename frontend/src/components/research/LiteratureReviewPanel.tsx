import React from "react";
import { LiteratureReviewResult } from "../../types/research";

interface LiteratureReviewPanelProps {
  reviewData?: LiteratureReviewResult | null;
}

export const LiteratureReviewPanel: React.FC<LiteratureReviewPanelProps> = ({
  reviewData,
}) => {
  if (!reviewData) {
    return (
      <div className="research-panel-empty">
        <div className="panel-empty-icon">📖</div>
        <h3>No Literature Review Synthesis Available</h3>
        <p>
          Synthesized literature review findings produced by the LiteratureReviewAgent will appear here for researcher inspection.
        </p>
      </div>
    );
  }

  return (
    <div className="literature-review-container">
      <div className="panel-header-banner">
        <h2>{reviewData.title || "Synthesized Literature Review"}</h2>
        <span className="review-tag">LiteratureReviewAgent Synthesis</span>
      </div>

      <div className="review-content-card">
        <h3 className="section-subtitle">Executive Synthesis</h3>
        <div className="synthesis-text">{reviewData.synthesis}</div>
      </div>

      {reviewData.themes && reviewData.themes.length > 0 && (
        <div className="review-themes-container">
          <h3 className="section-subtitle">Thematic Categorization</h3>
          <div className="themes-grid">
            {reviewData.themes.map((theme, idx) => (
              <div key={idx} className="theme-card">
                <div className="theme-header">
                  <span className="theme-num">Theme {idx + 1}</span>
                  <h4 className="theme-name">{theme.theme}</h4>
                </div>
                <p className="theme-desc">{theme.description}</p>
                {theme.supporting_sources && theme.supporting_sources.length > 0 && (
                  <div className="theme-sources">
                    <strong>Supporting Sources:</strong>{" "}
                    {theme.supporting_sources.join(", ")}
                  </div>
                )}
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
};
