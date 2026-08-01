import type { User } from "@/types";

function randomUUID(): string {
  return crypto.randomUUID();
}

interface DbState {
  users: Map<string, { password: string; user: User }>;
  sessions: Map<string, string>;
}

const state: DbState = {
  users: new Map(),
  sessions: new Map(),
};

export function resetDb() {
  state.users.clear();
  state.sessions.clear();
}

export function registerUser(name: string, email: string, password: string):
  | { ok: true; token: string; user: User }
  | { ok: false; error: string } {
  const normalized = email.trim().toLowerCase();
  for (const record of state.users.values()) {
    if (record.user.email === normalized) {
      return { ok: false, error: "An account with this email already exists." };
    }
  }
  const user: User = {
    id: randomUUID(),
    name: name.trim(),
    email: normalized,
  };
  state.users.set(user.id, { password, user });
  const token = randomUUID();
  state.sessions.set(token, user.id);
  return { ok: true, token, user };
}

export function loginUser(email: string, password: string):
  | { ok: true; token: string; user: User }
  | { ok: false; error: string } {
  const normalized = email.trim().toLowerCase();
  const record = [...state.users.values()].find(
    (r) => r.user.email === normalized && r.password === password,
  );
  if (!record) {
    return { ok: false, error: "Invalid email or password." };
  }
  const token = randomUUID();
  state.sessions.set(token, record.user.id);
  return { ok: true, token, user: record.user };
}

export function getUserByToken(token: string): User | undefined {
  const userId = state.sessions.get(token);
  if (!userId) return undefined;
  return state.users.get(userId)?.user;
}
