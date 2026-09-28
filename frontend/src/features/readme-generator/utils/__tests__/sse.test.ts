import { describe, expect, it } from "vitest";
import { readSSE, type SSEEvent } from "../sse";

function readerFrom(chunks: string[]): ReadableStreamDefaultReader<Uint8Array> {
  const encoder = new TextEncoder();
  return new ReadableStream<Uint8Array>({
    start(controller) {
      for (const chunk of chunks) controller.enqueue(encoder.encode(chunk));
      controller.close();
    },
  }).getReader();
}

async function collect(chunks: string[]): Promise<SSEEvent[]> {
  const events: SSEEvent[] = [];
  for await (const event of readSSE(readerFrom(chunks))) events.push(event);
  return events;
}

const STREAM =
  'event: status\ndata: {"status": "writing"}\n\n' +
  'event: chunk\ndata: {"text": "# Title\\n\\nBody"}\n\n' +
  'event: done\ndata: {"readme": "# Title"}\n\n';

const EXPECTED: SSEEvent[] = [
  { event: "status", data: { status: "writing" } },
  { event: "chunk", data: { text: "# Title\n\nBody" } },
  { event: "done", data: { readme: "# Title" } },
];

describe("readSSE", () => {
  it("parses a complete stream", async () => {
    expect(await collect([STREAM])).toEqual(EXPECTED);
  });

  it("handles events split at arbitrary byte boundaries", async () => {
    for (const size of [1, 3, 7, 20]) {
      const chunks = STREAM.match(new RegExp(`[\\s\\S]{1,${size}}`, "g")) ?? [];
      expect(await collect(chunks)).toEqual(EXPECTED);
    }
  });

  it("parses a final event without a trailing blank line", async () => {
    expect(await collect(['event: done\ndata: {"readme": "x"}'])).toEqual([
      { event: "done", data: { readme: "x" } },
    ]);
  });

  it("skips malformed JSON and data-less blocks", async () => {
    expect(await collect(["event: chunk\ndata: {oops\n\n", ": keep-alive\n\n", STREAM])).toEqual(EXPECTED);
  });
});
