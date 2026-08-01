export async function register() {
  if (
    process.env.NEXT_RUNTIME === "nodejs" &&
    process.env.NEXT_PUBLIC_ENABLE_MOCK === "true"
  ) {
    const { getServer } = await import("./mocks/node");
    getServer();
  }
}
