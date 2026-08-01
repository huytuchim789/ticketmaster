import { create } from "zustand";
import { persist } from "zustand/middleware";

import { setAuthToken } from "@/lib/api";
import type { User } from "@/types";

interface AuthState {
  token: string | null;
  user: User | null;
  setSession: (token: string, user: User) => void;
  clearSession: () => void;
}

export const useAuthStore = create<AuthState>()(
  persist(
    (set) => ({
      token: null,
      user: null,

      setSession: (token, user) => {
        setAuthToken(token);
        set({ token, user });
      },

      clearSession: () => {
        setAuthToken(null);
        set({ token: null, user: null });
      },
    }),
    {
      name: "ticketmaster-auth",
      onRehydrateStorage: () => (state) => {
        if (state?.token) setAuthToken(state.token);
      },
    },
  ),
);
