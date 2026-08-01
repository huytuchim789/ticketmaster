import { createOpenApiHttp } from "openapi-msw";
import type { paths } from "@/types";

export const http = createOpenApiHttp<paths>({ baseUrl: "*/api/v1" });
