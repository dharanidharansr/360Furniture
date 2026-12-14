"use client";

import { Suspense, useState } from "react";
import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";

function ResetForm() {
  const sp = useSearchParams();
  const [key, setKey] = useState(sp.get("key") || "");
  const [password, setPassword] = useState("");
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  async function onSubmit(e: React.FormEvent) {
    e.preventDefault();
    setError("");
    setLoading(true);
    try {
      const res = await fetch("/api/auth/password", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ mode: "reset", key, new_password: password }),
      });
      const data = (await res.json()) as { data?: { message?: string }; error?: string };
      if (!res.ok) {
        setError(data.error || "Unable to reset password.");
      } else {
        setMessage(data.data?.message || "Password updated.");
      }
    } finally {
      setLoading(false);
    }
  }

  return (
    <Card className="w-full max-w-md bg-white">
      <CardHeader>
        <CardTitle className="font-editorial text-2xl text-forest">Reset Password</CardTitle>
      </CardHeader>
      <CardContent>
        {message ? (
          <div className="space-y-3 rounded-lg border border-forest/25 bg-emerald-50 p-4 text-sm text-forest">
            <p>{message}</p>
            <Link href="/login">
              <Button size="sm">Sign In</Button>
            </Link>
          </div>
        ) : (
          <form onSubmit={onSubmit} className="space-y-4">
            {error ? <p className="text-xs text-red-700">{error}</p> : null}
            <div>
              <label className="mb-1 block text-xs font-semibold">Reset Key</label>
              <Input required value={key} onChange={(e) => setKey(e.target.value)} placeholder="Paste reset key" />
            </div>
            <div>
              <label className="mb-1 block text-xs font-semibold">New Password</label>
              <Input
                type="password"
                required
                minLength={8}
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                placeholder="Min 8 characters"
              />
            </div>
            <Button type="submit" className="w-full" disabled={loading}>
              {loading ? "Updating..." : "Update Password"}
            </Button>
          </form>
        )}
      </CardContent>
    </Card>
  );
}

export default function ResetPasswordPage() {
  return (
    <div className="mx-auto flex max-w-7xl justify-center px-4 py-14 sm:px-6 lg:px-8">
      <Suspense fallback={<div className="text-sm text-charcoal/60">Loading...</div>}>
        <ResetForm />
      </Suspense>
    </div>
  );
}
