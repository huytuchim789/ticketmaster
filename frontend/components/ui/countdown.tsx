"use client";

import { useEffect, useState } from "react";

import { cn } from "@/lib/utils";

function format(ms: number) {
  const totalSeconds = Math.max(0, Math.ceil(ms / 1000));
  const minutes = Math.floor(totalSeconds / 60);
  const seconds = totalSeconds % 60;
  return `${String(minutes).padStart(2, "0")}:${String(seconds).padStart(2, "0")}`;
}

export function Countdown({
  expiresAt,
  onExpire,
}: {
  expiresAt: string;
  onExpire?: () => void;
}) {
  const [remaining, setRemaining] = useState(
    () => new Date(expiresAt).getTime() - Date.now(),
  );

  useEffect(() => {
    const tick = () => {
      const next = new Date(expiresAt).getTime() - Date.now();
      setRemaining(next);
      if (next <= 0) onExpire?.();
    };
    tick();
    const interval = setInterval(tick, 1000);
    return () => clearInterval(interval);
  }, [expiresAt, onExpire]);

  const urgent = remaining < 60 * 1000;

  return (
    <span
      className={cn(
        "rounded-lg px-2.5 py-1 font-mono text-sm font-semibold tabular-nums",
        urgent ? "bg-red-50 text-red-700" : "bg-slate-100 text-slate-700",
      )}
    >
      {format(remaining)}
    </span>
  );
}
