"use client";

import { Search, X } from "lucide-react";
import { useEffect, useState } from "react";

import { Input } from "@/components/ui/input";
import { useDebounce } from "@/hooks/useDebounce";
import { useSearchStore } from "@/stores/search-store";

const GENRES = ["All", "V-Pop", "Hip-Hop", "Rock", "Classical"];

export function SearchBar() {
  const { search, genre, setSearch, setGenre } = useSearchStore();
  const [draft, setDraft] = useState(search);
  const debounced = useDebounce(draft, 300);

  // Sync the debounced value back into the global store.
  useEffect(() => {
    if (debounced !== search) {
      setSearch(debounced);
    }
  }, [debounced, search, setSearch]);

  return (
    <div className="flex flex-col gap-3 sm:flex-row sm:items-center">
      <div className="relative flex-1">
        <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400" />
        <Input
          value={draft}
          onChange={(e) => setDraft(e.target.value)}
          onKeyDown={(e) => {
            if (e.key === "Escape") {
              setDraft("");
              setSearch("");
            }
          }}
          placeholder="Search events, artists, venues…"
          aria-label="Search events"
          className="pl-9 pr-8"
        />
        {draft && (
          <button
            type="button"
            onClick={() => {
              setDraft("");
              setSearch("");
            }}
            aria-label="Clear search"
            className="absolute right-2 top-1/2 -translate-y-1/2 rounded-full p-1 text-slate-400 hover:text-slate-600"
          >
            <X className="h-4 w-4" />
          </button>
        )}
      </div>

      <div className="flex flex-wrap gap-2">
        {GENRES.map((g) => {
          const active = genre === g || (g === "All" && genre === "");
          return (
            <button
              key={g}
              type="button"
              onClick={() => setGenre(g === "All" ? "" : g)}
              aria-pressed={active}
              className={
                active
                  ? "rounded-full bg-indigo-600 px-4 py-1.5 text-sm font-medium text-white"
                  : "rounded-full bg-white px-4 py-1.5 text-sm font-medium text-slate-600 ring-1 ring-slate-200 hover:bg-slate-50"
              }
            >
              {g}
            </button>
          );
        })}
      </div>
    </div>
  );
}

