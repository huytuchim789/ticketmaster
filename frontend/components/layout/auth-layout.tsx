import { Ticket } from "lucide-react";
import Link from "next/link";
import type { ReactNode } from "react";

export function AuthLayout({
  title,
  subtitle,
  children,
}: {
  title: string;
  subtitle: string;
  children: ReactNode;
}) {
  return (
    <div className="min-h-screen">
      <header className="border-b border-slate-200 bg-white">
        <div className="mx-auto flex max-w-6xl items-center gap-2 px-4 py-5">
          <Link href="/" className="flex items-center gap-2">
            <Ticket className="h-7 w-7 text-indigo-600" />
            <span className="text-xl font-bold text-slate-900">Ticketmaster</span>
          </Link>
        </div>
      </header>

      <main className="mx-auto flex max-w-md flex-col px-4 py-12">
        <h1 className="text-2xl font-bold text-slate-900">{title}</h1>
        <p className="mt-1 text-sm text-slate-600">{subtitle}</p>
        <div className="mt-8">{children}</div>
      </main>
    </div>
  );
}
