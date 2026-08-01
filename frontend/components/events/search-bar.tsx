"use client";

import { Search } from "lucide-react";

import { Input } from "@/components/ui/input";
import { useSearchStore } from "@/stores/search-store";

const GENRES = ["All", "V-Pop", "Hip-Hop", "Rock", "Classical"];

export function SearchBar() {
  const { search, genre, setSearch, setGenre } = useSearchStore();

  return (
    <div className="flex flex-col gap-3 sm:flex-row sm:items-center">
      <div className="relative flex-1">
        <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400" />
        <Input
          value={search}
          onChange={(e) => setSearch(e.target.value)}
          placeholder="Search events, artists..."
          className="pl-9"
        />
      </div>
      <div className="flex flex-wrap gap-2">
        {GENRES.map((g) => {
          const active = genre === g || (g === "All" && genre === "");
          return (
            <button
              key={g}
              onClick={() => setGenre(g === "All" ? "" : g)}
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
