import { create } from "zustand";

interface SearchState {
  search: string;
  genre: string;
  setSearch: (value: string) => void;
  setGenre: (value: string) => void;
  reset: () => void;
}

export const useSearchStore = create<SearchState>((set) => ({
  search: "",
  genre: "",
  setSearch: (search) => set({ search }),
  setGenre: (genre) => set({ genre }),
  reset: () => set({ search: "", genre: "" }),
}));
