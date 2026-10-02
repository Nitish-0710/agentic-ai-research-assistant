import React from "react";

interface LoadingSpinnerProps {
  label?: string;
  size?: "small" | "medium" | "large";
}

export const LoadingSpinner: React.FC<LoadingSpinnerProps> = ({
  label = "Loading...",
  size = "medium",
}) => {
  return (
    <div className={`spinner-container spinner-${size}`} role="status">
      <div className="spinner-circle" />
      {label && <span className="spinner-label">{label}</span>}
    </div>
  );
};
