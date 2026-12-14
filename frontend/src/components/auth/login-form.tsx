"use client";

import { useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { Lock } from "lucide-react";
import { toast } from "sonner";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { loginSchema } from "@/lib/validators";
import type { z } from "zod";

type FormValues = z.infer<typeof loginSchema>;

export function LoginForm({ pendingNotice = false }: { pendingNotice?: boolean }) {
  const router = useRouter();
  const [serverError, setServerError] = useState("");
  const {
    register,
    handleSubmit,
    formState: { errors, isSubmitting },
  } = useForm<FormValues>({ resolver: zodResolver(loginSchema) });

  async function onSubmit(values: FormValues) {
    setServerError("");
    try {
      const res = await fetch("/api/auth/login", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(values),
      });
      const data = (await res.json()) as { redirectTo?: string; error?: string };
      if (!res.ok) {
        setServerError(data.error || "Sign in failed.");
        return;
      }
      toast.success("Signed in to Furniture360");
      router.push(data.redirectTo || "/customer/dashboard");
      router.refresh();
    } catch {
      setServerError("Network error while signing in.");
    }
  }

  return (
    <Card className="mx-auto w-full max-w-md border-charcoal/15 bg-white">
      <CardHeader>
        <div className="flex items-center gap-2 text-forest">
          <Lock className="h-5 w-5" />
          <CardTitle className="font-editorial text-2xl text-forest">Portal Sign In</CardTitle>
        </div>
        <p className="text-xs text-charcoal/70">
          One sign-in for Retail Customers, Wholesale Dealers, and Furniture360 Staff.
        </p>
      </CardHeader>
      <CardContent>
        {pendingNotice ? (
          <div className="mb-4 rounded-lg border border-amber-300 bg-amber-50 p-3 text-xs text-amber-900">
            Your account is awaiting staff verification or approval before portal access is enabled.
          </div>
        ) : null}

        {serverError ? (
          <div className="mb-4 rounded-lg border border-red-300 bg-red-50 p-3 text-xs text-red-800">
            {serverError}
          </div>
        ) : null}

        <form onSubmit={handleSubmit(onSubmit)} className="space-y-4">
          <div>
            <label htmlFor="email" className="mb-1.5 block text-xs font-semibold text-charcoal">
              Email or Username
            </label>
            <Input
              id="email"
              type="text"
              autoComplete="username"
              placeholder="you@company.com"
              {...register("email")}
            />
            {errors.email ? (
              <p className="mt-1 text-xs text-red-700">{errors.email.message}</p>
            ) : null}
          </div>

          <div>
            <div className="mb-1.5 flex items-center justify-between">
              <label htmlFor="password" className="text-xs font-semibold text-charcoal">
                Password
              </label>
              <Link href="/forgot-password" className="text-xs font-medium text-forest hover:underline">
                Forgot password?
              </Link>
            </div>
            <Input
              id="password"
              type="password"
              autoComplete="current-password"
              placeholder="Enter password"
              {...register("password")}
            />
            {errors.password ? (
              <p className="mt-1 text-xs text-red-700">{errors.password.message}</p>
            ) : null}
          </div>

          <Button type="submit" className="w-full" disabled={isSubmitting}>
            {isSubmitting ? "Signing in..." : "Sign In"}
          </Button>
        </form>

        <div className="mt-6 border-t border-charcoal/10 pt-4 text-center text-xs text-charcoal/70">
          New to Furniture360?{" "}
          <Link href="/register" className="font-semibold text-forest hover:underline">
            Register as Customer
          </Link>{" "}
          or{" "}
          <Link href="/register?type=dealer" className="font-semibold text-wood hover:underline">
            Request Dealer Access
          </Link>
        </div>
      </CardContent>
    </Card>
  );
}
