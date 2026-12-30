import { beforeEach, describe, expect, it, vi } from "vitest";

const rpc = vi.fn();
const createClient = vi.fn();
vi.mock("./supabase/server", () => ({
  createServerSupabase: () => createClient(),
}));

import { getRadarStats } from "./stats";

const sample = {
  open: 273,
  paid: 33,
  jobs: 196,
  events: 77,
  points: [{ country: "FR", city: "Paris", count: 27 }],
};

describe("getRadarStats", () => {
  beforeEach(() => {
    rpc.mockReset();
    createClient.mockReset();
    createClient.mockReturnValue(Promise.resolve({ rpc }));
  });

  it("calls radar_stats and returns its data", async () => {
    rpc.mockResolvedValue({ data: sample, error: null });
    await expect(getRadarStats()).resolves.toEqual(sample);
    expect(rpc).toHaveBeenCalledWith("radar_stats");
  });
  it("returns null when the rpc reports an error", async () => {
    rpc.mockResolvedValue({ data: null, error: { message: "boom" } });
    expect(await getRadarStats()).toBeNull();
  });
  it("returns null when the client cannot be created (e.g. missing env)", async () => {
    createClient.mockImplementation(() => {
      throw new Error("Variável de ambiente ausente");
    });
    await expect(getRadarStats()).resolves.toBeNull();
  });
  it("returns null when the payload is not stats-shaped", async () => {
    rpc.mockResolvedValue({ data: null, error: null });
    expect(await getRadarStats()).toBeNull();
  });
});
