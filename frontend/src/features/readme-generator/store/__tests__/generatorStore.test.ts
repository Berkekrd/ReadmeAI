import { beforeEach, describe, expect, it } from "vitest";
import { useGeneratorStore } from "../generatorStore";

const store = () => useGeneratorStore.getState();

describe("README editing", () => {
  beforeEach(() => {
    store().reset();
    store().start("https://github.com/o/r", "en");
    store().finish("# Generated", false);
  });

  it("keeps the generated version when the user edits", () => {
    store().editReadme("# Edited");
    expect(store().readme).toBe("# Edited");
    expect(store().generatedReadme).toBe("# Generated");
  });

  it("reverts edits to the generated version", () => {
    store().editReadme("# Edited");
    store().revertEdits();
    expect(store().readme).toBe("# Generated");
  });

  it("treats partial output of a cancelled run as the baseline", () => {
    store().start("https://github.com/o/r", "en");
    store().setStatus("writing");
    store().appendReadme("# Half");
    store().cancel();
    expect(store().generatedReadme).toBe("# Half");
  });
});
