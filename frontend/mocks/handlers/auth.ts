import { HttpResponse } from "msw";
import { getUserByToken, loginUser, registerUser } from "../db";
import { http } from "./http";
import { HTTP_STATUS } from "@/lib/constants";

function extractBearerToken(request: Request): string | undefined {
  const header = request.headers.get("authorization");
  if (!header?.startsWith("Bearer ")) return undefined;
  return header.slice("Bearer ".length);
}

export const authHandlers = [
  http.post("/auth/register", async ({ request }) => {
    const body = await request.json();
    const { name, email, password } = body ?? {};
    if (!name || !email || !password) {
      return HttpResponse.json(
        { detail: "Name, email and password are required." },
        { status: HTTP_STATUS.BAD_REQUEST },
      );
    }
    const result = registerUser(name, email, password);
    if (!result.ok) {
      return HttpResponse.json({ detail: result.error }, { status: HTTP_STATUS.CONFLICT });
    }
    return HttpResponse.json(
      { token: result.token, user: result.user },
      { status: HTTP_STATUS.CREATED },
    );
  }),

  http.post("/auth/login", async ({ request }) => {
    const body = await request.json();
    const { email, password } = body ?? {};
    const result = loginUser(email ?? "", password ?? "");
    if (!result.ok) {
      return HttpResponse.json({ detail: result.error }, { status: HTTP_STATUS.UNAUTHORIZED });
    }
    return HttpResponse.json({ token: result.token, user: result.user });
  }),

  http.get("/auth/me", ({ request }) => {
    const token = extractBearerToken(request);
    const user = token ? getUserByToken(token) : undefined;
    if (!user) {
      return HttpResponse.json({ detail: "Not authenticated." }, { status: HTTP_STATUS.UNAUTHORIZED });
    }
    return HttpResponse.json(user);
  }),
];
