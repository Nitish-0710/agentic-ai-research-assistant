import { useState } from "react";

interface OutlineApprovalProps {
  outline: string;
  onApprove: (outline: string) => void;
  onCancel: () => void;
}

/** The owner reads and edits the plan before any section is written. */
export function OutlineApproval({ outline, onApprove, onCancel }: OutlineApprovalProps) {
  const [text, setText] = useState(outline);

  return (
    <div>
      <div style={{ marginBottom: 6 }}>
        Check the outline. Edit it if you like: <code>##</code> is a section,{" "}
        <code>-</code> is a point to cover.
      </div>
      <textarea
        className="outline-editor"
        aria-label="Paper outline"
        value={text}
        onChange={(e) => setText(e.target.value)}
        rows={14}
        spellCheck
      />
      <div className="assistant-card-actions">
        <button
          type="button"
          className="button-primary-compact"
          onClick={() => onApprove(text)}
          disabled={!/^## /m.test(text)}
        >
          Approve & Write
        </button>
        <button type="button" className="button-secondary-compact" onClick={onCancel}>
          Stop here
        </button>
      </div>
    </div>
  );
}
