import { describe, expect, it } from "vitest";
import {
  formatDuration,
  getStepDuration,
  getStepState,
  isInProgress,
  parseGitHubUrl,
  readmeStats,
  toRepoPath,
  toRepoUrl,
} from "..";

describe("parseGitHubUrl", () => {
  it.each([
    ["https://github.com/vercel/next.js", { owner: "vercel", repo: "next.js" }],
    ["https://github.com/owner/repo.git", { owner: "owner", repo: "repo" }],
    ["github.com/owner/repo/", { owner: "owner", repo: "repo" }],
    ["https://github.com/owner/repo/tree/main/src", { owner: "owner", repo: "repo" }],
    ["  https://github.com/owner/repo?tab=readme  ", { owner: "owner", repo: "repo" }],
  ])("parses %s", (url, expected) => {
    expect(parseGitHubUrl(url)).toEqual(expected);
  });

  it.each(["", "https://gitlab.com/owner/repo", "https://github.com/owner"])("rejects %j", (url) => {
    expect(parseGitHubUrl(url)).toBeNull();
  });
});

describe("isInProgress", () => {
  it("is true only for active pipeline steps", () => {
    expect(isInProgress("writing")).toBe(true);
    expect(isInProgress("fetching")).toBe(true);
    for (const s of ["idle", "done", "error", "cancelled"] as const) expect(isInProgress(s)).toBe(false);
  });
});

describe("getStepState", () => {
  it("marks earlier steps done and the current one active", () => {
    expect(getStepState("analyzing", "planning", null)).toBe("done");
    expect(getStepState("planning", "planning", null)).toBe("active");
    expect(getStepState("writing", "planning", null)).toBe("pending");
  });

  it("marks the step that was running as failed or cancelled", () => {
    expect(getStepState("fetching", "error", "planning")).toBe("done");
    expect(getStepState("planning", "error", "planning")).toBe("failed");
    expect(getStepState("writing", "error", "planning")).toBe("pending");
    expect(getStepState("writing", "cancelled", "writing")).toBe("cancelled");
  });

  it("marks everything done when finished", () => {
    expect(getStepState("refining", "done", null)).toBe("done");
  });
});

describe("getStepDuration", () => {
  const started = { fetching: 0, analyzing: 500, planning: 600 };

  it("measures until the next step started", () => {
    expect(getStepDuration("fetching", started, null, 9999)).toBe(500);
  });

  it("uses now for the running step and finishedAt once stopped", () => {
    expect(getStepDuration("planning", started, null, 2600)).toBe(2000);
    expect(getStepDuration("planning", started, 1600, 9999)).toBe(1000);
  });

  it("returns null for steps that never started", () => {
    expect(getStepDuration("writing", started, null, 1000)).toBeNull();
  });
});

describe("formatting and stats", () => {
  it("formats durations", () => {
    expect(formatDuration(420)).toBe("420ms");
    expect(formatDuration(12_345)).toBe("12.3s");
  });

  it("counts words outside code blocks, sections and code blocks", () => {
    const md = "# Title\n\nHello wörld\n\n## Install\n\n```bash\nnpm install lots of words\n```\n\n## Usage\n";
    expect(readmeStats(md)).toEqual({ words: 5, sections: 2, codeBlocks: 1 });
  });
});

describe("toRepoUrl / toRepoPath", () => {
  it.each([
    ["pallets/flask", "https://github.com/pallets/flask"],
    ["  /pallets/flask ", "https://github.com/pallets/flask"],
    ["https://github.com/pallets/flask", "https://github.com/pallets/flask"],
    ["github.com/pallets/flask", "github.com/pallets/flask"],
  ])("normalizes %j", (input, expected) => {
    expect(toRepoUrl(input)).toBe(expected);
  });

  it("extracts owner/repo", () => {
    expect(toRepoPath("https://github.com/pallets/flask/tree/main")).toBe("pallets/flask");
    expect(toRepoPath("nope")).toBe("");
  });
});
