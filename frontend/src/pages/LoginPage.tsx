import React, { useState } from "react";
import { useNavigate } from "react-router-dom";
import { Button } from "../components/Button";
import { ErrorNote, Field } from "../components/ui";
import { Wordmark } from "../components/Wordmark";
import { api, useChange } from "../lib/api";

export const LoginPage: React.FC = () => {
  const navigate = useNavigate();
  const [form, setForm] = useState({ email: "", password: "" });
  const login = useChange(() => api("/auth/login", "POST", form));

  return (
    <main className="flex min-h-screen items-center justify-center px-5">
      <div className="w-full max-w-sm">
        <div className="rounded-t-2xl bg-chrome px-6 py-5">
          <Wordmark />
        </div>
        <form
          className="space-y-4 rounded-b-2xl border border-t-0 border-line bg-card p-6 shadow-card"
          onSubmit={(e) => {
            e.preventDefault();
            login.mutate(undefined, { onSuccess: () => navigate("/") });
          }}
        >
          <h1 className="font-display text-2xl font-semibold text-ink">Sign in</h1>
          <ErrorNote error={login.error} />
          <Field label="Email">
            <input type="email" required autoFocus autoComplete="username" className="field-input" value={form.email}
              onChange={(e) => setForm({ ...form, email: e.target.value })} />
          </Field>
          <Field label="Password">
            <input type="password" required autoComplete="current-password" className="field-input" value={form.password}
              onChange={(e) => setForm({ ...form, password: e.target.value })} />
          </Field>
          <Button type="submit" disabled={login.isPending} className="w-full">
            {login.isPending ? "Signing in…" : "Sign in"}
          </Button>
          <p className="text-xs text-haze">
            No account yet? Run <code>python setup_database.py</code> in the backend folder.
          </p>
        </form>
      </div>
    </main>
  );
};
