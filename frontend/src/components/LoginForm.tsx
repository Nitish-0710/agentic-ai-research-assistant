import React, { useState } from "react";
import { useAuth } from "../auth/useAuth";
import { LoadingSpinner } from "./LoadingSpinner";

export const LoginForm: React.FC = () => {
  const { login, isLoading, error, clearError } = useAuth();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [validationError, setValidationError] = useState<string | null>(null);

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
            Sign in to access your intelligent research writing and publication workspace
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
              "Sign In"
            )}
          </button>
        </form>

        <div className="login-footer">
          <span className="secure-badge">🔒 Authenticated Session</span>
        </div>
      </div>
    </div>
  );
};
