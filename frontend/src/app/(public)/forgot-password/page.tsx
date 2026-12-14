"use client";

import { useState } from "react";
import Link from "next/link";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";

export default function ForgotPasswordPage() {
  const [email, setEmail] = useState("");
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  async function onSubmit(e: React.FormEvent) {
    e.preventDefault();
    setError("");
    setMessage("");
    setLoading(true);
    try {
      const res = await fetch("/api/auth/password", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ mode: "forgot", email }),
      });
      const data = (await res.json()) as { data?: { message?: string }; error?: string };
      if (!res.ok) {
        setError(data.error || "Unable to send reset request.");
      } else {
        setMessage(data.data?.message || "Check your email for reset instructions.");
      }
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="mx-auto flex max-w-7xl justify-center px-4 py-14 sm:px-6 lg:px-8">
      <Card className="w-full max-w-md bg-white">
        <CardHeader>
          <CardTitle className="font-editorial text-2xl text-forest">Forgot Password</CardTitle>
          <p className="text-xs text-charcoal/70">
            Enter your registered email address to request a password reset link.
          </p>
        </CardHeader>
        <CardContent>
          {message ? (
            <div className="space-y-3 rounded-lg border border-forest/25 bg-emerald-50 p-4 text-sm text-forest">
              <p>{message}</p>
              <Link href="/login" className="inline-block font-semibold underline">
                Back to Sign In
              </Link>
            </div>
          ) : (
            <form onSubmit={onSubmit} className="space-y-4">
              {error ? <p className="text-xs text-red-700">{error}</p> : null}
              <Input
                type="email"
                required
                placeholder="you@example.com"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
              />
              <Button type="submit" className="w-full" disabled={loading}>
                {loading ? "Sending..." : "Send Reset Instructions"}
              </Button>
              <div className="text-center text-xs">
                <Link href="/login" className="text-forest hover:underline">
                  Return to Sign In
                </Link>
              </div>
            </form>
          )}
        </CardContent>
      </Card>
    </div>
  );
}
