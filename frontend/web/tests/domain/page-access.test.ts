import { describe, expect, it } from "vitest";
import { canOpenPage } from "@/lib/domain/page-access";

describe("canOpenPage", () => {
  it.each(["/", "/terms"])("サインインしていない人に %s を見せる", (pathname) => {
    expect(canOpenPage(pathname, false)).toBe(true);
  });

  it.each(["/status", "/login", "/terms/draft", "/termsofuse", "/Terms", "//", ""])(
    "サインインしていない人に %s を見せない",
    (pathname) => {
      expect(canOpenPage(pathname, false)).toBe(false);
    },
  );

  it.each(["/", "/terms", "/status"])("サインインした人に %s を見せる", (pathname) => {
    expect(canOpenPage(pathname, true)).toBe(true);
  });
});
