import { describe, expect, it } from "vitest";
import { isNoItemsDay, listedStatuses } from "@/lib/domain/show-list";

describe("listedStatuses", () => {
  it("公開済みの番組と、新刊が無かった日だけを一覧に出す", () => {
    expect(listedStatuses()).toEqual(["created", "skipped"]);
  });
});

describe("isNoItemsDay", () => {
  it("skipped は、新刊が無かった日", () => {
    expect(isNoItemsDay("skipped")).toBe(true);
  });

  it.each(["creating", "producing", "created", "failed"])(
    "%s は、新刊が無かった日ではない",
    (status) => {
      expect(isNoItemsDay(status)).toBe(false);
    },
  );
});
