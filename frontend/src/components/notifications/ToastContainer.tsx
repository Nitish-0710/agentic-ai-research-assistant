import React from "react";
import { useWorkspace } from "../../context/useWorkspace";
import { IconCheck, IconWarning, IconInfo, IconClose } from "../icons/SvgIcons";

export const ToastContainer: React.FC = () => {
  const { toasts, removeToast } = useWorkspace();

  if (toasts.length === 0) return null;

  return (
    <div className="toast-container" aria-live="polite" aria-label="Notifications">
      {toasts.map((toast) => (
        <div key={toast.id} className={`toast-card toast-${toast.type}`}>
          <div className="toast-icon-wrap">
            {toast.type === "success" && <IconCheck size={16} className="toast-icon success" />}
            {toast.type === "error" && <IconWarning size={16} className="toast-icon error" />}
            {toast.type === "info" && <IconInfo size={16} className="toast-icon info" />}
          </div>

          <div className="toast-message-text">{toast.message}</div>

          <button
            className="toast-close-btn"
            onClick={() => removeToast(toast.id)}
            type="button"
            aria-label="Dismiss notification"
          >
            <IconClose size={12} />
          </button>
        </div>
      ))}
    </div>
  );
};
