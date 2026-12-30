import { describe, expect, it } from "vitest";
import { tidyDescription } from "./text";

describe("tidyDescription", () => {
  it("keeps a single blank line between paragraphs", () => {
    expect(tidyDescription("a\n\nb")).toBe("a\n\nb");
  });
  it("collapses runs of 3+ newlines, even with whitespace-only lines", () => {
    expect(tidyDescription("a\n\n\n\nb")).toBe("a\n\nb");
    expect(tidyDescription("a\n \n\t\n  \nb")).toBe("a\n\nb");
  });
  it("trims the ends", () => {
    expect(tidyDescription("\n\n a\n")).toBe("a");
  });
});
