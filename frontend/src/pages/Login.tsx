import { useState, type FormEvent } from "react";
import { Link, useNavigate } from "react-router-dom";
import { toast } from "sonner";

import { AppShell } from "@/components/AppShell";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { apiPost, ApiError } from "@/lib/api";
import { beginSession } from "@/lib/session";
import type { LoginRequest, Owner } from "@/lib/types";

export default function Login() {
  const navigate = useNavigate();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [busy, setBusy] = useState(false);

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setBusy(true);
    try {
      await apiPost<Owner>("/auth/login", { email, password } satisfies LoginRequest);
      await beginSession();
      toast.success("You're signed in.");
      navigate("/dashboard");
    } catch (error) {
      if (error instanceof ApiError && error.status === 429) {
        toast.error("Too many login attempts. Wait before trying again.");
      } else {
        toast.error("Email or password is incorrect.");
      }
    } finally {
      setBusy(false);
    }
  }

  return (
    <AppShell>
      <div className="mx-auto max-w-md rounded-2xl border border-[#DDE9E0] bg-white p-6 shadow-sm sm:p-8">
        <p className="text-xs font-bold uppercase tracking-[0.2em] text-emerald-700">Owner access</p>
        <h1 className="mt-2 font-heading text-3xl font-bold text-[#14261C]">Sign in</h1>
        <p className="mt-2 text-sm text-[#64776A]">Sign in to view enquiries and manage follow-ups.</p>
        <form onSubmit={submit} className="mt-6 space-y-4">
          <div className="space-y-2">
            <Label htmlFor="owner-email">Email</Label>
            <Input id="owner-email" type="email" required autoComplete="username" value={email} onChange={(e) => setEmail(e.target.value)} />
          </div>
          <div className="space-y-2">
            <Label htmlFor="owner-password">Password</Label>
            <Input id="owner-password" type="password" required minLength={6} autoComplete="current-password" value={password} onChange={(e) => setPassword(e.target.value)} />
          </div>
          <Button type="submit" className="h-10 w-full bg-[#15803D] hover:bg-[#166534]" disabled={busy}>{busy ? "Signing in..." : "Sign in"}</Button>
        </form>
        <p className="mt-5 text-center text-sm text-[#64776A]"><Link to="/" className="font-semibold text-emerald-700 hover:underline">Back to enquiry form</Link></p>
      </div>
    </AppShell>
  );
}
