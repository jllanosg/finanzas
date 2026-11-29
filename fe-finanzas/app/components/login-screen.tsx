"use client";

import { useState, type FormEvent } from "react";
import type { AuthUser } from "../lib/api";
import { ApiError, login, register } from "../lib/api";
import { Icon } from "./icons";

type Mode = "login" | "register";

interface LoginScreenProps {
  onAuthenticated: (user: AuthUser) => void;
}

export function LoginScreen({ onAuthenticated }: LoginScreenProps) {
  const [mode, setMode] = useState<Mode>("login");
  const [fullName, setFullName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  function switchMode(nextMode: Mode) {
    setMode(nextMode);
    setError(null);
    setPassword("");
  }

  function fillDemo() {
    setMode("login");
    setEmail("jamie@quesito.app");
    setPassword("quesito123");
    setError(null);
  }

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setSubmitting(true);
    setError(null);
    try {
      const user =
        mode === "login"
          ? await login({ email: email.trim(), password })
          : await register({
              email: email.trim(),
              full_name: fullName.trim(),
              password,
            });
      onAuthenticated(user);
    } catch (submitError) {
      setError(
        submitError instanceof ApiError
          ? submitError.message
          : "Could not reach the API. Check that the backend is running.",
      );
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div className="auth-shell">
      <aside className="auth-brand-panel">
        <div className="auth-brand-top">
          <span className="brand-mark large">
            <span />
            <span />
            <span />
            <span />
          </span>
          <span className="auth-brand-name">
            Quesito<span>.</span>
          </span>
        </div>

        <div className="auth-brand-copy">
          <p className="eyebrow">PERSONAL FINANCE, IN FOCUS</p>
          <h1>
            Your money,
            <br />
            with a little more <em>meaning.</em>
          </h1>
          <p>
            Accounts, transactions, budgets, and your next chapter—all in one calm,
            private workspace.
          </p>
        </div>

        <div className="auth-brand-footer">
          <span>Private by default</span>
          <span>USD &amp; CLP</span>
          <span>Made for your next chapter</span>
        </div>
        <div className="auth-orbit auth-orbit-one" />
        <div className="auth-orbit auth-orbit-two" />
      </aside>

      <main className="auth-form-panel">
        <div className="auth-form-card">
          <div className="auth-mobile-brand">
            <span className="brand-mark">
              <span />
              <span />
              <span />
              <span />
            </span>
            <span>Quesito.</span>
          </div>

          <p className="eyebrow">
            {mode === "login" ? "WELCOME BACK" : "START YOUR WORKSPACE"}
          </p>
          <h2>{mode === "login" ? "Sign in to your money." : "Create your account."}</h2>
          <p className="auth-subtitle">
            {mode === "login"
              ? "Pick up where you left off."
              : "A fresh, private space for your financial picture."}
          </p>

          <div className="auth-tabs" role="tablist" aria-label="Authentication mode">
            <button
              type="button"
              className={mode === "login" ? "selected" : ""}
              onClick={() => switchMode("login")}
              role="tab"
              aria-selected={mode === "login"}
            >
              Sign in
            </button>
            <button
              type="button"
              className={mode === "register" ? "selected" : ""}
              onClick={() => switchMode("register")}
              role="tab"
              aria-selected={mode === "register"}
            >
              Create account
            </button>
          </div>

          <form onSubmit={handleSubmit} className="auth-form">
            {mode === "register" && (
              <label className="form-label">
                Full name
                <input
                  name="full_name"
                  value={fullName}
                  onChange={(event) => setFullName(event.target.value)}
                  placeholder="Jamie Davis"
                  autoComplete="name"
                  required
                />
              </label>
            )}
            <label className="form-label">
              Email
              <input
                name="email"
                value={email}
                onChange={(event) => setEmail(event.target.value)}
                type="email"
                placeholder="you@example.com"
                autoComplete="email"
                required
                autoFocus
              />
            </label>
            <label className="form-label">
              Password
              <input
                name="password"
                value={password}
                onChange={(event) => setPassword(event.target.value)}
                type="password"
                placeholder={mode === "register" ? "At least 8 characters" : "Your password"}
                autoComplete={mode === "login" ? "current-password" : "new-password"}
                minLength={mode === "register" ? 8 : 1}
                required
              />
            </label>

            {error && (
              <p className="form-error auth-error">
                <Icon name="alert" size={15} />
                {error}
              </p>
            )}

            <button type="submit" className="button button-dark auth-submit" disabled={submitting}>
              {submitting
                ? "Please wait…"
                : mode === "login"
                  ? "Sign in"
                  : "Create account"}
              {!submitting && <Icon name="arrow-right" size={16} />}
            </button>
          </form>

          {mode === "login" && process.env.NODE_ENV !== "production" && (
            <div className="auth-demo">
              <div>
                <strong>Local demo account</strong>
                <span>jamie@quesito.app · quesito123</span>
              </div>
              <button type="button" onClick={fillDemo}>
                Use demo
              </button>
            </div>
          )}

          <p className="auth-legal">
            {mode === "login"
              ? "Your session is kept in a secure HttpOnly cookie."
              : "New accounts start with default categories and an empty workspace."}
          </p>
        </div>
      </main>
    </div>
  );
}
