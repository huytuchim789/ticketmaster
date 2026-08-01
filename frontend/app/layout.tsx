import "./globals.css";

import type { Metadata } from "next";
import { Toaster } from "sonner";

import MockProvider from "@/providers/mock-provider";
import QueryProvider from "@/providers/query-provider";

export const metadata: Metadata = {
  title: "Ticketmaster",
  description: "Find and explore live events near you.",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body className="min-h-screen bg-slate-50 text-slate-900 antialiased">
        <QueryProvider>
          <MockProvider>
            {children}
            <Toaster richColors position="top-right" />
          </MockProvider>
        </QueryProvider>
      </body>
    </html>
  );
}
