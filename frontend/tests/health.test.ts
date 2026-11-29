import { afterEach, expect, it, vi } from "vitest";
import { probe } from "../lib/health";
afterEach(() => vi.unstubAllGlobals());
it("requires matching readiness evidence even for HTTP 200", async () => {
  vi.stubGlobal("fetch", async () => Response.json({status:"live"}));
  expect(await probe("ready")).toBe(false);
  expect(await probe("live")).toBe(true);
});
it("handles a disconnected API", async () => {
  vi.stubGlobal("fetch", async () => { throw new Error("offline"); });
  expect(await probe("live")).toBe(false);
});
