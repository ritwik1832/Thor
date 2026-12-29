import { describe, expect, it } from "vitest";
import { en } from "@/lib/i18n/en";
import { te } from "@/lib/i18n/te";

function collectLeafKeys(obj: unknown, prefix = ""): string[] {
  if (typeof obj !== "object" || obj === null || Array.isArray(obj)) {
    return [prefix];
  }
  return Object.entries(obj as Record<string, unknown>).flatMap(([key, value]) =>
    collectLeafKeys(value, prefix ? `${prefix}.${key}` : key),
  );
}

describe("Telugu & English Localization Dictionaries", () => {
  it("keeps identical translation key structure across en and te", () => {
    expect(collectLeafKeys(te).sort()).toEqual(collectLeafKeys(en).sort());
  });

  it("defines all 9 required civic categories in both languages", () => {
    const categories = Object.keys(en.categories);
    expect(categories).toHaveLength(9);
    for (const key of categories) {
      expect(te.categories[key as keyof typeof en.categories].length).toBeGreaterThan(0);
    }
  });
});
