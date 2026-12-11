import React, { useEffect, useState } from "react";
import { API_BASE_URL } from "../api/config";
import { LoadingSpinner } from "../components/LoadingSpinner";

/**
 * The desktop app starts its backend with the window, and the backend takes a
 * while to answer. Nothing is loaded until it does.
 */
export const BackendGate: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [ready, setReady] = useState(false);
  const [slow, setSlow] = useState(false);

  useEffect(() => {
    let stopped = false;
    let timer: number | undefined;
    const started = Date.now();
    const check = async () => {
      try {
        const response = await fetch(`${API_BASE_URL}/api/v1/health`);
        if (response.ok) {
          if (!stopped) setReady(true);
          return;
        }
      } catch {
        // not listening yet
      }
      if (stopped) return;
      setSlow(Date.now() - started > 60_000);
      timer = window.setTimeout(() => void check(), 1000);
    };
    void check();
    return () => {
      stopped = true;
      window.clearTimeout(timer);
    };
  }, []);

  if (ready) return <>{children}</>;

  return (
    <div className="backend-gate">
      <LoadingSpinner size="small" label="Starting the research engine..." />
      {slow && <p>This is taking longer than usual. Check that nothing else is using port 8000.</p>}
    </div>
  );
};
