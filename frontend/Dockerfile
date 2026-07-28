FROM oven/bun:1 AS base
WORKDIR /app

FROM base AS deps
COPY package.json .
RUN bun install

FROM deps AS dev
COPY . .
CMD ["bun", "run", "dev"]
