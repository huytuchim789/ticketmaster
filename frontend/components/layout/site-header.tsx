"use client";

import { Ticket } from "lucide-react";
import Link from "next/link";
import { useRouter } from "next/navigation";

import { Button } from "@/components/ui/button";
import { useLogout } from "@/hooks/useLogout";
import { useAuthStore } from "@/stores/auth-store";
export function SiteHeader() {
  const router = useRouter();
  const user = useAuthStore((s) => s.user);
  const logout = useLogout();

  return (
    <header className="border-b border-slate-200 bg-white">
      <div className="mx-auto flex max-w-6xl items-center justify-between px-4 py-5">
        <Link href="/" className="flex items-center gap-2">
          <Ticket className="h-7 w-7 text-indigo-600" />
          <span className="text-xl font-bold text-slate-900">Ticketmaster</span>
        </Link>

        <div className="flex items-center gap-3">
          {user ? (
            <>
              <span className="text-sm text-slate-600">{user.name}</span>
              <Link
                href="/bookings"
                className="text-sm font-medium text-indigo-600 hover:text-indigo-700"
              >
                My bookings
              </Link>
              <Button variant="secondary" size="sm" onClick={logout}>
                Log out
              </Button>
            </>
          ) : (
            <>
              <Button variant="ghost" size="sm" onClick={() => router.push("/login")}>
                Log in
              </Button>
              <Button size="sm" onClick={() => router.push("/register")}>
                Sign up
              </Button>
            </>
          )}
        </div>
      </div>
    </header>
  );
}
