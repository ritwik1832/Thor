"use client";

import { AlertTriangle } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";

export default function GlobalError({
  error,
  reset,
}: {
  error: Error & { digest?: string };
  reset: () => void;
}) {
  return (
    <div className="flex min-h-screen items-center justify-center bg-[#07111F] px-4">
      <Card className="max-w-lg text-center thor-gold-border">
        <AlertTriangle className="mx-auto mb-3 h-10 w-10 text-[#E6B85C]" aria-hidden="true" />
        <h2 className="font-[family-name:var(--font-display)] text-2xl font-bold text-[#F4F7FC]">
          Something went wrong
        </h2>
        <p className="mt-2 text-sm text-[#A9B8CC]">{error.message || "Unexpected application error."}</p>
        <div className="mt-6 flex justify-center">
          <Button type="button" variant="gold" onClick={reset}>
            Try Again
          </Button>
        </div>
      </Card>
    </div>
  );
}
