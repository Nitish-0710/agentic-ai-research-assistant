import React, { useState } from "react";
import { PaperMetadata } from "../../types/research";
import { EvidencePanel } from "./EvidencePanel";

interface LiteratureSearchPanelProps {
  query?: string;
  papers: PaperMetadata[];
  isLoading?: boolean;
}

export const LiteratureSearchPanel: React.FC<LiteratureSearchPanelProps> = ({
  query = "Academic Research Query",
  papers,
  isLoading = false,
}) => {
  const [selectedPaper, setSelectedPaper] = useState<PaperMetadata | null>(null);

  if (isLoading) {
    return (
      <div className="research-panel-loading">
        <div className="spinner-circle" />
        <p>Retrieving academic papers and literature search results...</p>
      </div>
    );
  }

  if (!papers || papers.length === 0) {
    return (
      <div className="research-panel-empty">
        <div className="panel-empty-icon">📚</div>
        <h3>No Literature Search Results</h3>
        <p>
          Run a research workflow to execute literature search agents across ArXiv and academic paper repositories.
        </p>
      </div>
    );
  }

  return (
    <div className="literature-search-container">
      <div className="panel-header-banner">
        <div className="banner-info">
          <h2>Literature Search Results</h2>
          <p className="query-text">
            Search query: <code>"{query}"</code> — Found {papers.length} academic papers
          </p>
        </div>
      </div>

      <div className="papers-grid">
        {papers.map((paper) => {
          const isSelected = selectedPaper?.id === paper.id;

          return (
            <div
              key={paper.id}
              className={`paper-card ${isSelected ? "active" : ""}`}
            >
              <div className="paper-card-header">
                <span className="paper-icon">📄</span>
                <h3 className="paper-title">{paper.title}</h3>
              </div>

              <div className="paper-meta-row">
                <span className="paper-authors">
                  ✍️ {paper.authors ? paper.authors.join(", ") : "Unknown Authors"}
                </span>
                {paper.year && <span className="paper-year">🗓️ {paper.year}</span>}
                {paper.venue && <span className="paper-venue">🏛️ {paper.venue}</span>}
              </div>

              {paper.abstract && (
                <p className="paper-abstract-preview">
                  {paper.abstract.length > 220
                    ? `${paper.abstract.slice(0, 220)}...`
                    : paper.abstract}
                </p>
              )}

              <div className="paper-card-actions">
                <button
                  className="button-secondary"
                  onClick={() => setSelectedPaper(paper)}
                  type="button"
                >
                  Inspect Paper Details
                </button>
                {paper.url && (
                  <a
                    href={paper.url}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="paper-external-link"
                  >
                    Source PDF ↗
                  </a>
                )}
              </div>
            </div>
          );
        })}
      </div>

      {/* Selected Paper Details Modal / View */}
      {selectedPaper && (
        <div className="modal-backdrop" role="dialog" aria-modal="true">
          <div className="modal-card modal-card-large">
            <div className="modal-header">
              <h2 className="modal-title">Paper Details & Metadata</h2>
              <button
                className="modal-close-btn"
                onClick={() => setSelectedPaper(null)}
                type="button"
              >
                ✕
              </button>
            </div>

            <div className="paper-detail-body">
              <h3 className="detail-paper-title">{selectedPaper.title}</h3>
              <div className="detail-meta-list">
                <div>
                  <strong>Authors:</strong>{" "}
                  {selectedPaper.authors ? selectedPaper.authors.join(", ") : "N/A"}
                </div>
                {selectedPaper.year && (
                  <div>
                    <strong>Publication Year:</strong> {selectedPaper.year}
                  </div>
                )}
                {selectedPaper.venue && (
                  <div>
                    <strong>Venue / Journal:</strong> {selectedPaper.venue}
                  </div>
                )}
              </div>

              {selectedPaper.abstract && (
                <div className="detail-abstract-box">
                  <h4>Abstract</h4>
                  <p>{selectedPaper.abstract}</p>
                </div>
              )}

              <EvidencePanel
                evidenceList={[
                  {
                    id: selectedPaper.id,
                    snippet: selectedPaper.abstract || selectedPaper.title,
                    source_title: selectedPaper.title,
                    source_url: selectedPaper.url,
                    confidence: selectedPaper.relevance_score || 0.9,
                  },
                ]}
              />
            </div>

            <div className="modal-actions">
              <button
                className="button-primary"
                onClick={() => setSelectedPaper(null)}
                type="button"
              >
                Close Details
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
