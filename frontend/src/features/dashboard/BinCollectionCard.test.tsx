import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { beforeEach, describe, expect, it, vi } from "vitest";
import BinCollectionCard from "./BinCollectionCard";
import { fetchBinSchedule, toggleBinPutOut } from "../../api/bins";
import type { Bin, BinScheduleResponse, BinSummary } from "../../types";

vi.mock("../../api/bins", () => ({
  fetchBinSchedule: vi.fn(),
  toggleBinPutOut: vi.fn(),
}));

const recycling: BinSummary = {
  id: 1,
  name: "Recycling",
  colour: "#2563eb",
  icon: "recycling",
  schedule: "weekly",
  put_out: false,
};
const garden: BinSummary = {
  id: 2,
  name: "Garden",
  colour: "#16a34a",
  icon: "garden",
  schedule: "weekly",
  put_out: false,
};

function schedule(bins: BinSummary[]): BinScheduleResponse {
  return {
    alternating: false,
    collections: [
      { date: "2026-12-22", days_until: 3, week_label: "A", bins },
      { date: "2026-12-29", days_until: 10, week_label: "A", bins: [recycling, garden] },
    ],
  };
}

function renderCard() {
  const queryClient = new QueryClient({
    defaultOptions: { queries: { retry: false }, mutations: { retry: false } },
  });
  return render(
    <QueryClientProvider client={queryClient}>
      <BinCollectionCard />
    </QueryClientProvider>,
  );
}

describe("BinCollectionCard", () => {
  beforeEach(() => {
    vi.mocked(fetchBinSchedule).mockReset();
    vi.mocked(toggleBinPutOut).mockReset();
  });

  it("marks a bin as put out and greys it out once the schedule reloads", async () => {
    const user = userEvent.setup();
    vi.mocked(fetchBinSchedule)
      .mockResolvedValueOnce(schedule([recycling, garden]))
      .mockResolvedValue(schedule([{ ...recycling, put_out: true }, garden]));
    vi.mocked(toggleBinPutOut).mockResolvedValue({ id: 1 } as Bin);

    renderCard();

    const recyclingTile = await screen.findByRole("button", { name: "Recycling" });
    expect(recyclingTile).toHaveAttribute("aria-pressed", "false");
    expect(fetchBinSchedule).toHaveBeenCalledWith(6);

    await user.click(recyclingTile);

    expect(toggleBinPutOut).toHaveBeenCalledWith(1);
    await waitFor(() => expect(recyclingTile).toHaveAttribute("aria-pressed", "true"));
    expect(screen.getByRole("button", { name: "Garden" })).toHaveAttribute("aria-pressed", "false");
  });

  it("renders nothing when there is no upcoming collection", async () => {
    vi.mocked(fetchBinSchedule).mockResolvedValue({ alternating: false, collections: [] });

    const { container } = renderCard();

    await waitFor(() => expect(fetchBinSchedule).toHaveBeenCalled());
    expect(container).toBeEmptyDOMElement();
  });
});
