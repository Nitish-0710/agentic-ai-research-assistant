import React from "react";
import { useAuth } from "../auth/useAuth";
import { LoginForm } from "../components/LoginForm";
import { AppShell } from "../components/AppShell";

const AppContent: React.FC = () => {
  const { isAuthenticated } = useAuth();

  return isAuthenticated ? <AppShell /> : <LoginForm />;
};

export const App: React.FC = () => {
  return <AppContent />;
};
