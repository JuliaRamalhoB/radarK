import { describe, expect, it } from "vitest";
import { AREAS, areaLabel, summarizeAreas } from "./areas";

describe("areas", () => {
  it("has 11 areas in spec order", () => {
    expect(AREAS).toHaveLength(11);
    expect(AREAS[0].slug).toBe("tecnologia");
    expect(AREAS[10].slug).toBe("outras");
  });
  it("labels", () => {
    expect(areaLabel("ciencias_vida")).toBe("Ciências da vida e Biotecnologia");
    expect(areaLabel("zzz")).toBe("zzz");
  });
  it("summarizes", () => {
    expect(summarizeAreas([])).toBe("Todas as áreas");
    expect(summarizeAreas(["tecnologia"])).toBe("Tecnologia");
    expect(summarizeAreas(["tecnologia", "design"])).toBe("Tecnologia, Design");
    expect(summarizeAreas(["tecnologia", "design", "direito", "saude"])).toBe("Tecnologia, Design +2");
  });
});
