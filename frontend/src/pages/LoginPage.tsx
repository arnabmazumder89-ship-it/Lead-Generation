import React, { useState } from "react";
import { useNavigate } from "react-router-dom";
import { useLogin } from "../hooks/useAuthQuery";
import { Button } from "../components/Button";

export const LoginPage: React.FC = () => {
  const navigate = useNavigate();
  const loginMutation = useLogin();
  const [credentials, setCredentials] = useState({ email: "", password: "" });

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();

    try {
      await loginMutation.mutateAsync(credentials);
      navigate("/dashboard");
    } catch (err) {
      // Error is handled by the mutation
    }
  };

  return (
    <div className="min-h-screen bg-gradient-to-br from-brand-softer via-surface to-white flex items-center justify-center px-4">
      <div className="bg-white/85 backdrop-blur rounded-2xl shadow-card border border-brand/15 p-10 w-full max-w-md">
        <h2 className="text-3xl font-semibold text-center text-ink mb-8">
          Welcome Back
        </h2>

        {loginMutation.isError && (
          <div className="bg-red-50 border border-red-200 text-red-700 px-4 py-3 rounded-xl shadow-sm mb-4">
            {(loginMutation.error as any)?.response?.data?.detail ||
              "Login failed"}
          </div>
        )}

        <form onSubmit={handleSubmit} className="space-y-6">
          <div>
            <label className="block text-sm font-medium text-ink/70 mb-1">
              Email
            </label>
            <input
              type="email"
              value={credentials.email}
              onChange={(e) =>
                setCredentials({ ...credentials, email: e.target.value })
              }
              required
              className="w-full px-4 py-3 border border-brand/25 rounded-xl bg-white/80 focus:outline-none focus:ring-2 focus:ring-accent"
            />
          </div>

          <div>
            <label className="block text-sm font-medium text-ink/70 mb-1">
              Password
            </label>
            <input
              type="password"
              value={credentials.password}
              onChange={(e) =>
                setCredentials({ ...credentials, password: e.target.value })
              }
              required
              className="w-full px-4 py-3 border border-brand/25 rounded-xl bg-white/80 focus:outline-none focus:ring-2 focus:ring-accent"
            />
          </div>

          <Button
            type="submit"
            disabled={loginMutation.isPending}
            className="w-full"
          >
            {loginMutation.isPending ? "Logging in..." : "Login"}
          </Button>
        </form>

        <div className="mt-6 text-center text-sm text-ink/60">
          <p className="font-medium">Demo credentials</p>
          <p>Admin: admin@example.com / admin123</p>
          <p>Sales: sales@example.com / sales123</p>
        </div>
      </div>
    </div>
  );
};
