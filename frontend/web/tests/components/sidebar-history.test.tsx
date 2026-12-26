import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { createStore, Provider } from "jotai";
import type { User } from "next-auth";
import { afterEach, describe, expect, it, vi } from "vitest";
import { SidebarHistory } from "@/components/sidebar-history";
import { SidebarProvider } from "@/components/ui/sidebar";
import type { RadioShow } from "@/lib/firestore/generated/entity_radio_show";
import { currentRadioShowIdAtom } from "@/lib/state";

vi.mock("next/font/google", () => ({ DotGothic16: () => ({ style: { fontFamily: "" } }) }));
vi.mock("next/navigation", () => ({ usePathname: () => "/", useRouter: () => ({}) }));
vi.mock("@/hooks/use-mobile", () => ({ useIsMobile: () => false }));

const NO_ITEMS = "新刊が見つかりませんでした";

function show(day: number, status: RadioShow["status"]): RadioShow {
  const at = { toDate: () => new Date(Date.UTC(2020, 0, day)) };
  return {
    id: `show-${day}`,
    version: 1,
    created_at: at as unknown as string,
    broadcasted_at: at as unknown as string,
    status,
    masterdata_blob_path: "private/masterdata/m.json",
  };
}

function sidebar(radioShows: RadioShow[], store = createStore()) {
  return (
    <Provider store={store}>
      <SidebarProvider>
        <SidebarHistory user={{ id: "user" } as User} radioShows={radioShows} />
      </SidebarProvider>
    </Provider>
  );
}

describe("SidebarHistory", () => {
  afterEach(cleanup);

  it("新刊が無かった日を、公開済みの番組と同じ並びで見せる", () => {
    render(sidebar([show(3, "created"), show(2, "skipped"), show(1, "created")]));

    const rows = screen.getAllByRole("listitem").map((row) => row.textContent);
    expect(rows).toHaveLength(3);
    expect(rows[0]).toContain("2020/01/03");
    expect(rows[1]).toContain("2020/01/02");
    expect(rows[1]).toContain(NO_ITEMS);
    expect(rows[2]).toContain("2020/01/01");
    expect(screen.getAllByText(NO_ITEMS)).toHaveLength(1);
  });

  it("新刊が無かった日を選んでも、番組は変わらない", () => {
    const store = createStore();
    render(sidebar([show(2, "skipped"), show(1, "created")], store));

    fireEvent.click(screen.getByRole("link"));
    expect(store.get(currentRadioShowIdAtom)).toBe("show-1");

    fireEvent.click(screen.getByText(NO_ITEMS));
    expect(store.get(currentRadioShowIdAtom)).toBe("show-1");
  });

  it("作り直して公開された日は、番組として選べる", () => {
    const { rerender } = render(sidebar([show(1, "skipped")]));
    rerender(sidebar([show(1, "created")]));

    expect(screen.queryByText(NO_ITEMS)).toBeNull();
    expect(screen.getByRole("link").textContent).toContain("2020/01/01");
  });
});
