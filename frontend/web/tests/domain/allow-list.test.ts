import { describe, expect, it } from "vitest";
import { isAllowedAccount, isAllowedEmail } from "@/lib/domain/allow-list";

describe("isAllowedEmail", () => {
  it.each([
    ["user@example.com", "example.com"],
    ["a@example.com", "example.com"],
    ["user@example.com", "@example.com"],
    ["user@example.com", "example.org, example.com"],
    ["User@Example.COM", "example.com"],
    ["user@example.com", " Example.Com "],
  ])("allows %s when the domains are %j", (email, domains) => {
    expect(isAllowedEmail(email, domains, undefined)).toBe(true);
  });

  it.each([
    ["user@notexample.com", "example.com"],
    ["user@sub.example.com", "example.com"],
    ["user@example.com.example.org", "example.com"],
    ["user@example.com@example.org", "example.com"],
    ["example.com", "example.com"],
    ["@example.com", "example.com"],
    ["user@example.org", "example.com,"],
    ["user@example.org", ""],
    ["user@example.org", " , "],
    ["user@", "@"],
    ["user@example.org", undefined],
  ])("refuses %s when the domains are %j", (email, domains) => {
    expect(isAllowedEmail(email, domains, undefined)).toBe(false);
  });

  it.each([
    ["user@example.org", "user@example.org"],
    ["User@Example.org", "other@example.org, user@example.org"],
    ["user@example.org", " USER@example.org ,"],
  ])("allows %s when the addresses are %j", (email, emails) => {
    expect(isAllowedEmail(email, "example.com", emails)).toBe(true);
  });

  it.each([
    ["another.user@example.org", "user@example.org"],
    ["user@example.org", "example.org"],
    ["user@example.org", "@user@example.org"],
    ["user@example.org", ","],
    ["", ","],
  ])("refuses %s when the addresses are %j", (email, emails) => {
    expect(isAllowedEmail(email, undefined, emails)).toBe(false);
  });
});

describe("isAllowedAccount", () => {
  const listed = { provider: "google.com", email: "user@example.com", emailVerified: true };

  it("allows a Google account whose address is on the list", () => {
    expect(isAllowedAccount(listed, "example.com", undefined)).toBe(true);
    expect(isAllowedAccount(listed, undefined, "user@example.com")).toBe(true);
  });

  it.each(["password", "github.com", "phone", "anonymous", "custom", "Google.com", ""])(
    "refuses an account that signed in with %j",
    (provider) => {
      expect(isAllowedAccount({ ...listed, provider }, "example.com", undefined)).toBe(false);
    },
  );

  it.each([
    ["is on neither list", { ...listed, email: "user@example.org" }],
    ["is missing", { ...listed, email: undefined }],
    ["is not verified", { ...listed, emailVerified: false }],
    ["has no verification state", { ...listed, emailVerified: undefined }],
  ])("refuses a Google account whose address %s", (_, account) => {
    expect(isAllowedAccount(account, "example.com", "other@example.com")).toBe(false);
  });
});
