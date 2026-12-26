// @vitest-environment node
import NextAuth from "next-auth";
import { NextRequest } from "next/server";
import { afterEach, expect, test, vi } from "vitest";
import { authConfig } from "@/auth.config";

afterEach(() => vi.restoreAllMocks());

test("Auth.js の開発用のログを出さずに応答する", async () => {
  const log = vi.spyOn(console, "log").mockImplementation(() => {});
  const warn = vi.spyOn(console, "warn").mockImplementation(() => {});
  const { handlers } = NextAuth({ ...authConfig, secret: "test-secret", trustHost: true });

  const response = await handlers.GET(new NextRequest("http://localhost/api/auth/session"));

  expect(response.status).toBe(200);
  expect(log).not.toHaveBeenCalled();
  expect(warn).not.toHaveBeenCalled();
});
