import Link from "next/link";
import { buttonVariants } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { cn } from "@/lib/utils";

export default function NotFound() {
  return (
    <div className="flex min-h-screen items-center justify-center bg-[#07111F] px-4">
      <Card className="max-w-md text-center">
        <p className="font-[family-name:var(--font-display)] text-5xl font-bold text-[#36C5F0]">
          404
        </p>
        <h1 className="mt-2 font-[family-name:var(--font-display)] text-xl font-bold text-[#F4F7FC]">
          Page not found
        </h1>
        <p className="mt-2 text-sm text-[#A9B8CC]">
          Return to PRAJAVOICE 360 to continue.
        </p>
        <div className="mt-6 flex justify-center gap-3">
          <Link href="/" className={cn(buttonVariants({ variant: "primary" }))}>
            Overview
          </Link>
          <Link href="/citizen/home" className={cn(buttonVariants({ variant: "outline" }))}>
            Citizen Home
          </Link>
        </div>
      </Card>
    </div>
  );
}
