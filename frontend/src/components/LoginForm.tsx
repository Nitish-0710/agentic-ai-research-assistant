import React, { useEffect, useState } from "react";
import { createFirstAccountApi, setupStatusApi } from "../api/auth";
import { useAuth } from "../auth/useAuth";
import { LoadingSpinner } from "./LoadingSpinner";

export const LoginForm: React.FC = () => {
  const { login, isLoading, error, clearError } = useAuth();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [validationError, setValidationError] = useState<string | null>(null);
  // a fresh installation has no account yet, so the first visitor makes one
  const [needsAccount, setNeedsAccount] = useState(false);

  useEffect(() => {
    setupStatusApi()
      .then((status) => setNeedsAccount(status.needs_account))
      .catch(() => setNeedsAccount(false)); // sign-in will report the problem
  }, []);

  const handleSubmit = async (e: React.FormEvent<HTMLFormElement>) => {
    e.preventDefault();
    setValidationError(null);
    clearError();

    const trimmedEmail = email.trim();
    if (!trimmedEmail) {
      setValidationError("Please enter your email address.");
      return;
    }
    if (!password) {
      setValidationError("Please enter your password.");
      return;
    }

    if (needsAccount) {
      if (password.length < 8) {
        setValidationError("Choose a password of at least 8 characters.");
        return;
      }
      try {
        await createFirstAccountApi({ email: trimmedEmail, password });
        setNeedsAccount(false);
      } catch (err: unknown) {
        setValidationError(err instanceof Error ? err.message : "Could not create the account.");
        return;
      }
    }

    try {
      await login({ email: trimmedEmail, password });
    } catch {
      // Error state is maintained in AuthContext
    }
  };

  const displayedError = validationError || error;

  return (
    <div className="login-card-container">
      <div className="login-card">
        <div className="login-header">
          <div className="brand-logo" aria-hidden="true">
            🔬
          </div>
          <h1 className="login-title">Agentic AI Research Assistant</h1>
          <p className="login-subtitle">
            {needsAccount
              ? "Create your account. It stays on this computer."
              : "Sign in to access your intelligent research writing and publication workspace"}
          </p>
        </div>

        {displayedError && (
          <div className="error-banner" role="alert">
            <span className="error-icon">⚠️</span>
            <span className="error-message">{displayedError}</span>
          </div>
        )}

        <form onSubmit={handleSubmit} className="login-form" noValidate>
          <div className="form-group">
            <label htmlFor="email-input" className="form-label">
              Email Address
            </label>
            <input
              id="email-input"
              type="email"
              className="form-input"
              placeholder="researcher@university.edu"
              value={email}
              onChange={(e) => {
                setEmail(e.target.value);
                if (validationError) setValidationError(null);
              }}
              disabled={isLoading}
              autoComplete="email"
              required
            />
          </div>

          <div className="form-group">
            <label htmlFor="password-input" className="form-label">
              Password
            </label>
            <input
              id="password-input"
              type="password"
              className="form-input"
              placeholder="••••••••"
              value={password}
              onChange={(e) => {
                setPassword(e.target.value);
                if (validationError) setValidationError(null);
              }}
              disabled={isLoading}
              autoComplete="current-password"
              required
            />
          </div>

          <button
            type="submit"
            className="submit-button"
            disabled={isLoading || !email.trim() || !password}
          >
            {isLoading ? (
              <LoadingSpinner size="small" label="Authenticating..." />
            ) : (
              needsAccount ? "Create account" : "Sign In"
            )}
          </button>
        </form>

        <div className="login-footer">
          <span className="secure-badge">🔒 Your account is stored on this computer</span>
        </div>
      </div>
    </div>
  );
};
