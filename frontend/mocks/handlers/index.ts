import { authHandlers } from "./auth";
import { eventsHandlers } from "./events";

export const handlers = [...authHandlers, ...eventsHandlers];
