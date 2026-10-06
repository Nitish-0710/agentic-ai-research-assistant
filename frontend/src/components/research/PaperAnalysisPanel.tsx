import React from "react";
import { PaperAnalysisResult } from "../../types/research";
import { EvidencePanel } from "./EvidencePanel";

interface PaperAnalysisPanelProps {
  analyses: PaperAnalysisResult[];
}

export const PaperAnalysisPanel: React.FC<PaperAnalysisPanelProps> = ({
  analyses,
}) => {
  if (!analyses || analyses.length === 0) {
    return (
      <div className="research-panel-empty">
        <div className="panel-empty-icon">📊</div>
        <h3>No Paper Analysis Findings Available</h3>
        <p>
          Paper analysis results produced by the PaperAnalysisAgent will be displayed here once workflow tasks complete.
        </p>
      </div>
    );
  }

  return (
    <div className="paper-analysis-container">
      <div className="panel-header-banner">
        <h2>Paper Analysis & Deep Ingestion ({analyses.length})</h2>
        <p>Comprehensive methodology evaluation, key findings, and evidence extraction.</p>
      </div>

      <div className="analysis-list">
        {analyses.map((item, idx) => (
          <div key={item.paper_id || idx} className="analysis-card">
            <div className="analysis-card-header">
              <span className="analysis-badge">Paper #{idx + 1}</span>
              <h3 className="analysis-title">{item.title}</h3>
            </div>

            <div className="analysis-summary-box">
              <h4>Summary</h4>
              <p>{item.summary}</p>
            </div>

            {item.key_findings && item.key_findings.length > 0 && (
              <div className="findings-section">
                <h4>Key Findings</h4>
                <ul className="findings-list">
                  {item.key_findings.map((finding, fIdx) => (
                    <li key={fIdx}>{finding}</li>
                  ))}
                </ul>
              </div>
            )}

            {item.methodology && (
              <div className="methodology-box">
                <strong>Methodology:</strong> {item.methodology}
              </div>
            )}

            {item.evidence_snippets && item.evidence_snippets.length > 0 && (
              <EvidencePanel
                evidenceList={item.evidence_snippets.map((snip, sIdx) => ({
                  id: `snip_${idx}_${sIdx}`,
                  snippet: snip,
                  source_title: item.title,
                }))}
              />
            )}
          </div>
        ))}
      </div>
    </div>
  );
};
