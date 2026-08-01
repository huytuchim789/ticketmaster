import { describe, expect, it } from "vitest";

import { cn, formatVND } from "./utils";

describe("cn", () => {
  it("joins class names", () => {
    expect(cn("a", "b")).toBe("a b");
  });

  it("filters falsy values", () => {
    expect(cn("a", false, null, undefined, "b")).toBe("a b");
  });

  it("merges conflicting tailwind classes (last wins)", () => {
    expect(cn("px-2", "px-4")).toBe("px-4");
    expect(cn("bg-red-500", "bg-blue-500")).toBe("bg-blue-500");
  });
});

describe("formatVND", () => {
  it("formats integers without decimal", () => {
    expect(formatVND(1500000)).toContain("1.500.000");
    expect(formatVND(1500000)).toContain("₫");
  });

  it("formats zero", () => {
    expect(formatVND(0)).toContain("0");
    expect(formatVND(0)).toContain("₫");
  });

  it("formats a mid-range price", () => {
    expect(formatVND(900000)).toContain("900.000");
  });
});
