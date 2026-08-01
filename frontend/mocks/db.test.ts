import { beforeEach, describe, expect, it } from "vitest";
import { getUserByToken, loginUser, registerUser, resetDb } from "./db";

describe("mock db auth", () => {
  beforeEach(() => {
    resetDb();
  });

  it("registers a new user and returns a session token", () => {
    const result = registerUser("Tuan", "tuan@example.com", "password123");
    expect(result.ok).toBe(true);
    if (!result.ok) return;

    expect(result.token).toBeTruthy();
    expect(result.user.email).toBe("tuan@example.com");
    expect(getUserByToken(result.token)?.name).toBe("Tuan");
  });

  it("rejects a duplicate email on register", () => {
    registerUser("Tuan", "tuan@example.com", "password123");
    const second = registerUser("Other", "tuan@example.com", "password123");
    expect(second.ok).toBe(false);
  });

  it("normalizes the email to lowercase", () => {
    const result = registerUser("Tuan", "Tuan@Example.com", "password123");
    expect(result.ok).toBe(true);
    if (!result.ok) return;
    expect(result.user.email).toBe("tuan@example.com");
  });

  it("logs in with correct credentials", () => {
    registerUser("Tuan", "tuan@example.com", "password123");
    const result = loginUser("tuan@example.com", "password123");
    expect(result.ok).toBe(true);
    if (!result.ok) return;
    expect(result.user.email).toBe("tuan@example.com");
  });

  it("rejects login with wrong password", () => {
    registerUser("Tuan", "tuan@example.com", "password123");
    const result = loginUser("tuan@example.com", "wrongpass");
    expect(result.ok).toBe(false);
  });

  it("rejects login for an unknown email", () => {
    const result = loginUser("nobody@example.com", "password123");
    expect(result.ok).toBe(false);
  });

  it("returns undefined for an invalid token", () => {
    expect(getUserByToken("not-a-real-token")).toBeUndefined();
  });
});
