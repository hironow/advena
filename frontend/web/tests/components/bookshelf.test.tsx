import { cleanup, render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it } from "vitest";

import { Bookshelf } from "@/components/shelf/Bookshelf";

const savedShow = {
  id: "show",
  version: 1,
  created_at: "2025-02-11T00:00:00Z",
  status: "created" as const,
  masterdata_blob_path: "private/masterdata/m.json",
  books: [
    {
      title: "はじめてのシールえほん",
      url: "https://ndlsearch.ndl.go.jp/books/R100000137-I9784065386859",
      thumbnail_url: "https://ndlsearch.ndl.go.jp/thumbnail/9784065386859.jpg",
      isbn: "9784065386859",
      jp_e_code: "",
    },
  ],
};

describe("Bookshelf", () => {
  afterEach(cleanup);

  it("lists the title of each book without a cover image", () => {
    render(<Bookshelf radioShow={savedShow} />);

    expect(screen.getByText("はじめてのシールえほん")).toBeTruthy();
    expect(screen.queryByRole("img")).toBeNull();
  });
});
