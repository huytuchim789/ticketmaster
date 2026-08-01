import { setupServer } from "msw/node";
import { handlers } from "./handlers";

let server: ReturnType<typeof setupServer> | null = null;

export function getServer() {
  if (!server) {
    server = setupServer(...handlers);
    server.listen({ onUnhandledRequest: "bypass" });
  }
  return server;
}
