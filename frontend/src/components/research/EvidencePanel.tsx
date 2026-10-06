import React from "react";
import { EvidenceItem } from "../../types/research";

interface EvidencePanelProps {
  evidenceList: EvidenceItem[];
  title?: string;
}

export const EvidencePanel: React.FC<EvidencePanelProps> = ({
  evidenceList,
  title = "Evidence & Traceable Sources",
}) => {
  if (!evidenceList || evidenceList.length === 0) {
    return (
      <div className="evidence-panel-empty">
        <div className="panel-empty-icon">🔍</div>
        <h4>No Traceable Evidence Found</h4>
        <p>
          Evidence snippets and citation sources produced during literature search, paper analysis, and agent execution will be displayed here for academic verification.
        </p>
      </div>
    );
  }

  return (
    <div className="evidence-panel-container">
      <div className="evidence-panel-header">
        <h3 className="panel-title">
          <span className="title-icon">🔎</span> {title} ({evidenceList.length})
        </h3>
        <span className="traceability-badge">Traceable Academic Context</span>
      </div>

      <div className="evidence-grid">
        {evidenceList.map((item) => (
          <div key={item.id} className="evidence-card">
            <div className="evidence-card-top">
              <span className="source-title">{item.source_title}</span>
              {item.confidence !== undefined && (
                <span className="confidence-pill">
                  Confidence: {Math.round(item.confidence * 100)}%
                </span>
              )}
            </div>

            <blockquote className="evidence-snippet">
              "{item.snippet}"
            </blockquote>

            <div className="evidence-card-footer">
              {item.agent_id && (
                <span className="agent-tag">Agent: {item.agent_id}</span>
              )}
              {item.source_url && (
                <a
                  href={item.source_url}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="source-link"
                >
                  View Source Document ↗
                </a>
              )}
            </div>
          </div>
        ))}
      </div>
    </div>
  );
};
