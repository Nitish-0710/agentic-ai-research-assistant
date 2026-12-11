import { DiffEditor } from "@monaco-editor/react";

interface DraftCompareProps {
  before: string;
  after: string;
  onAccept: () => void;
  onDiscard: () => void;
  onClose: () => void;
}

/** The whole draft side by side: as it is now, and with the proposed change. */
export function DraftCompare({ before, after, onAccept, onDiscard, onClose }: DraftCompareProps) {
  return (
    <div className="draft-compare" role="dialog" aria-label="Proposed change, before and after">
      <div className="draft-compare-bar">
        <strong>Before (left) and after (right)</strong>
        <div className="assistant-card-actions">
          <button type="button" className="button-primary-compact" onClick={onAccept}>
            Accept
          </button>
          <button type="button" className="button-secondary-compact" onClick={onDiscard}>
            Discard
          </button>
          <button type="button" className="button-secondary-compact" onClick={onClose}>
            Close
          </button>
        </div>
      </div>
      <DiffEditor
        height="100%"
        theme="vs-dark"
        language="markdown"
        original={before}
        modified={after}
        options={{ readOnly: true, wordWrap: "on", diffWordWrap: "on", automaticLayout: true }}
        // the left side ignores the shared setting and has to be told itself
        onMount={(editor) =>
          editor.getOriginalEditor().updateOptions({ wordWrapOverride2: "on" } as object)
        }
      />
    </div>
  );
}
