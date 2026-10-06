import React from "react";
import { CitationItem } from "../../types/research";

interface CitationPanelProps {
  citations: CitationItem[];
}

export const CitationPanel: React.FC<CitationPanelProps> = ({ citations }) => {
  if (!citations || citations.length === 0) {
    return (
      <div className="research-panel-empty">
        <div className="panel-empty-icon">🔗</div>
        <h3>No Citation References Formatted</h3>
        <p>
          Citations validated by the CitationValidationAgent will be compiled and displayed here for reference management.
        </p>
      </div>
    );
  }

  return (
    <div className="citation-panel-container">
      <div className="panel-header-banner">
        <h2>Citation Index & Reference Verification ({citations.length})</h2>
        <p>Traceable academic citations linked to verified paper sources.</p>
      </div>

      <div className="citations-list">
        {citations.map((item, idx) => (
          <div key={item.id || idx} className="citation-card">
            <div className="citation-header">
              <span className="cite-key-pill">{item.citation_key}</span>
              <h4 className="cite-title">
                {item.paper_title || `Reference #${idx + 1}`}
              </h4>
            </div>

            <p className="cite-raw-text">{item.raw_text}</p>

            {item.evidence_snippet && (
              <blockquote className="cite-evidence">
                "{item.evidence_snippet}"
              </blockquote>
            )}

            {item.source_url && (
              <div className="cite-footer">
                <a
                  href={item.source_url}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="source-link"
                >
                  Verify Paper Source ↗
                </a>
              </div>
            )}
          </div>
        ))}
      </div>
    </div>
  );
};
