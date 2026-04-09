"use client";

import { useCallback, useEffect, useState } from "react";

import { KanbanBoard } from "@/components/KanbanBoard";

const AUTH_KEY = "pm-authenticated";
const VALID_USERNAME = "user";
const VALID_PASSWORD = "password";

type LoginFormProps = {
  onSubmit: (username: string, password: string) => void;
  error: string | null;
  loading: boolean;
};

const LoginForm = ({ onSubmit, error, loading }: LoginFormProps) => {
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");

  const handleSubmit = (event: React.FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    onSubmit(username, password);
  };

  return (
    <div className="flex min-h-screen items-center justify-center bg-gradient-to-bl from-[#032147] to-[#0d2044] px-4 py-12 text-white">
      <form
        onSubmit={handleSubmit}
        className="w-full max-w-sm rounded-3xl border border-white/20 bg-white/5 p-8 shadow-[0_20px_50px_rgba(0,0,0,0.25)] backdrop-blur"
      >
        <h2 className="mb-6 text-2xl font-semibold">Sign in to Kanban Studio</h2>
        <label className="mb-4 block text-xs uppercase tracking-[0.3em] text-white/70">
          Username
          <input
            value={username}
            onChange={(event) => setUsername(event.target.value)}
            className="mt-2 w-full rounded-2xl border border-white/40 bg-white/5 px-4 py-3 text-sm text-white outline-none transition focus:border-[#209dd7]"
            placeholder="user"
            autoComplete="username"
            required
          />
        </label>
        <label className="mb-6 block text-xs uppercase tracking-[0.3em] text-white/70">
          Password
          <input
            type="password"
            value={password}
            onChange={(event) => setPassword(event.target.value)}
            className="mt-2 w-full rounded-2xl border border-white/40 bg-white/5 px-4 py-3 text-sm text-white outline-none transition focus:border-[#209dd7]"
            placeholder="password"
            autoComplete="current-password"
            required
          />
        </label>
        {error && (
          <p className="mb-4 text-sm font-semibold uppercase tracking-[0.3em] text-red-300">
            {error}
          </p>
        )}
        <button
          type="submit"
          className="w-full rounded-2xl bg-[#209dd7] px-4 py-3 text-sm font-semibold uppercase tracking-[0.3em] text-white transition hover:bg-[#187bb5]"
          disabled={loading}
        >
          {loading ? "Signing in..." : "Sign in"}
        </button>
      </form>
    </div>
  );
};

export default function Home() {
  const [isAuthenticated, setIsAuthenticated] = useState(false);
  const [authError, setAuthError] = useState<string | null>(null);
  const [isSubmitting, setIsSubmitting] = useState(false);

  useEffect(() => {
    const stored = localStorage.getItem(AUTH_KEY);
    setIsAuthenticated(stored === "true");
  }, []);

  const handleLogin = useCallback((username: string, password: string) => {
    setIsSubmitting(true);
    if (
      username.trim().toLowerCase() === VALID_USERNAME &&
      password === VALID_PASSWORD
    ) {
      localStorage.setItem(AUTH_KEY, "true");
      setAuthError(null);
      setIsAuthenticated(true);
    } else {
      setAuthError("Invalid credentials.");
    }
    setIsSubmitting(false);
  }, []);

  const handleLogout = useCallback(() => {
    localStorage.removeItem(AUTH_KEY);
    setIsAuthenticated(false);
  }, []);

  if (!isAuthenticated) {
    return (
      <LoginForm
        onSubmit={handleLogin}
        error={authError}
        loading={isSubmitting}
      />
    );
  }

  return (
    <div className="min-h-screen bg-[var(--surface)]">
      <div className="flex justify-end px-6 pt-6">
        <button
          onClick={handleLogout}
          className="rounded-full border border-[var(--stroke)] bg-white/70 px-4 py-2 text-xs font-semibold uppercase tracking-[0.3em] text-[var(--navy-dark)] transition hover:border-[var(--navy-dark)]"
        >
          Logout
        </button>
      </div>
      <KanbanBoard />
    </div>
  );
}
