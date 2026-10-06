import React from "react";
import { ResearchOutlineNode } from "../../types/research";
import { useWorkflow } from "../../context/useWorkflow";

interface ResearchOutlinePanelProps {
  outline: ResearchOutlineNode[];
}

export const ResearchOutlinePanel: React.FC<ResearchOutlinePanelProps> = ({
  outline,
}) => {
  const { approvedItems, toggleItemApproval } = useWorkflow();

  if (!outline || outline.length === 0) {
    return (
      <div className="research-panel-empty">
        <div className="panel-empty-icon">📝</div>
        <h3>No Research Outline Generated</h3>
        <p>
          Hierarchical manuscript outlines produced by the OutlineAgent will appear here for structure review.
        </p>
      </div>
    );
  }

  const renderOutlineNode = (node: ResearchOutlineNode, level: number = 1) => {
    const isApproved = Boolean(approvedItems[node.id]);

    return (
      <div
        key={node.id}
        className={`outline-node node-level-${level} ${isApproved ? "approved" : ""}`}
      >
        <div className="node-header">
          <span className="node-bullet">{level === 1 ? "📌" : "🔹"}</span>
          <h4 className="node-title">{node.title}</h4>
          <button
            className={`approval-btn ${isApproved ? "is-approved" : ""}`}
            onClick={() => toggleItemApproval(node.id)}
            type="button"
          >
            {isApproved ? "✓ Approved by Researcher" : "Review & Approve"}
          </button>
        </div>

        {node.description && <p className="node-description">{node.description}</p>}

        {node.subsections && node.subsections.length > 0 && (
          <div className="node-children">
            {node.subsections.map((child) => renderOutlineNode(child, level + 1))}
          </div>
        )}
      </div>
    );
  };

  return (
    <div className="research-outline-container">
      <div className="panel-header-banner">
        <h2>Manuscript Structure & Research Outline</h2>
        <p>Review hierarchical paper sections before drafting academic text.</p>
      </div>

      <div className="outline-tree">
        {outline.map((node) => renderOutlineNode(node, 1))}
      </div>
    </div>
  );
};
