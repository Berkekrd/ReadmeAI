export interface SSEEvent {
  event: string;
  data: unknown;
}

export async function* readSSE(
  reader: ReadableStreamDefaultReader<Uint8Array>,
): AsyncGenerator<SSEEvent> {
  const decoder = new TextDecoder();
  let buffer = "";

  while (true) {
    const { done, value } = await reader.read();
    if (done) break;

    buffer += decoder.decode(value, { stream: true });
    const blocks = buffer.split("\n\n");
    buffer = blocks.pop() ?? "";

    for (const block of blocks) {
      const parsed = parseBlock(block.trim());
      if (parsed) yield parsed;
    }
  }

  if (buffer.trim()) {
    const parsed = parseBlock(buffer.trim());
    if (parsed) yield parsed;
  }
}

function parseBlock(block: string): SSEEvent | null {
  if (!block) return null;

  let event = "message";
  let dataStr = "";

  for (const line of block.split("\n")) {
    if (line.startsWith("event: ")) event = line.slice(7).trim();
    else if (line.startsWith("data: ")) dataStr = line.slice(6).trim();
  }

  if (!dataStr) return null;

  try {
    return { event, data: JSON.parse(dataStr) };
  } catch {
    return null;
  }
}
