export async function probe(endpoint: "live" | "ready") {
  const origin = process.env.API_ORIGIN ?? "http://127.0.0.1:8000";
  try {
    const response = await fetch(new URL("/health/" + endpoint, origin), {
      cache: "no-store", signal: AbortSignal.timeout(4500),
    });
    return response.ok && (await response.json()).status === endpoint;
  } catch {
    return false;
  }
}
