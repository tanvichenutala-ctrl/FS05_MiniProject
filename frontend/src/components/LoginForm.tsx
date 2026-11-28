import { useState, type FormEvent } from "react";
import { login, getCurrentUser } from "../api/client";
import type { User } from "../types";

interface Props { onAuthenticated: (token: string, user: User) => void; }

export function LoginForm({ onAuthenticated }: Props) {
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [submitting, setSubmitting] = useState(false);

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault(); setError(""); setSubmitting(true);
    try {
      const token = await login(email.trim(), password);
      const user = await getCurrentUser(token);
      onAuthenticated(token, user);
    } catch (err) { setError(err instanceof Error ? err.message : "Sign in failed. Check the API and try again."); }
    finally { setSubmitting(false); setPassword(""); }
  }

  return <main className="login-wrap"><section className="panel login-panel" aria-labelledby="login-title">
    <p className="eyebrow">FS05 · SLA tracking</p><h1 id="login-title">Sign in to Service Desk</h1>
    <p className="muted">Use an account already registered in the ticket API.</p>
    <form onSubmit={submit}>
      <label htmlFor="login-email">Email</label><input id="login-email" type="email" autoComplete="username" required value={email} onChange={(event) => setEmail(event.target.value)} />
      <label htmlFor="login-password">Password</label><input id="login-password" type="password" autoComplete="current-password" required value={password} onChange={(event) => setPassword(event.target.value)} />
      {error && <p className="form-error" role="alert">{error}</p>}
      <button className="button button--primary" type="submit" disabled={submitting}>{submitting ? "Signing in…" : "Sign in"}</button>
    </form>
  </section></main>;
}
