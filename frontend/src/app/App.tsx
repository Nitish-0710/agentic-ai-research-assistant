import React from "react";
import { useAuth } from "../auth/useAuth";
import { LoginForm } from "../components/LoginForm";
import { AppShell } from "../components/AppShell";
import { LoadingSpinner } from "../components/LoadingSpinner";

const AppContent: React.FC = () => {
  const { isAuthenticated, isLoading } = useAuth();

  if (isLoading) {
    return (
      <div className="app-initializing-screen">
        <LoadingSpinner size="large" label="Restoring Session..." />
      </div>
    );
  }

  return isAuthenticated ? <AppShell /> : <LoginForm />;
};

export const App: React.FC = () => {
  return <AppContent />;
};
