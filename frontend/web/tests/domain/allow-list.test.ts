import { describe, expect, it } from "vitest";
import { isAllowedEmail } from "@/lib/domain/allow-list";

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
