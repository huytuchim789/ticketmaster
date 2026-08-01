import { HttpResponse } from "msw";
import { createOpenApiHttp } from "openapi-msw";
import type { paths } from "@/types";
import { getUserByToken, loginUser, registerUser } from "../db";

const http = createOpenApiHttp<paths>({ baseUrl: "*/api/v1" });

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
        { status: 400 },
      );
    }
    const result = registerUser(name, email, password);
    if (!result.ok) {
      return HttpResponse.json({ detail: result.error }, { status: 409 });
    }
    return HttpResponse.json(
      { token: result.token, user: result.user },
      { status: 201 },
    );
  }),

  http.post("/auth/login", async ({ request }) => {
    const body = await request.json();
    const { email, password } = body ?? {};
    const result = loginUser(email ?? "", password ?? "");
    if (!result.ok) {
      return HttpResponse.json({ detail: result.error }, { status: 401 });
    }
    return HttpResponse.json({ token: result.token, user: result.user });
  }),

  http.get("/auth/me", ({ request }) => {
    const token = extractBearerToken(request);
    const user = token ? getUserByToken(token) : undefined;
    if (!user) {
      return HttpResponse.json({ detail: "Not authenticated." }, { status: 401 });
    }
    return HttpResponse.json(user);
  }),
];
