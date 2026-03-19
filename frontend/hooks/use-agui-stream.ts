"use client";

import { useState, useCallback, useRef } from "react";
import {
  EventType,
  CustomEventName,
  type ChatMessage,
  type ToolCallState,
  type ThinkingState,
  type StatusState,
  type AGUIEvent,
} from "@/lib/agui-types";

interface UseAGUIStreamOptions {
  url: string;
}

interface UseAGUIStreamReturn {
  messages: ChatMessage[];
  isRunning: boolean;
  thinking: ThinkingState;
  status: StatusState | null;
  error: string | null;
  sendMessage: (content: string) => Promise<void>;
  cancelRun: () => void;
  clearMessages: () => void;
}

function generateId(): string {
  return crypto.randomUUID?.() ?? Math.random().toString(36).slice(2);
}

function parseSSEBuffer(buffer: string): {
  parsed: AGUIEvent[];
  remaining: string;
} {
  const parsed: AGUIEvent[] = [];
  const lines = buffer.split("\n");
  let remaining = "";
  let dataBuffer = "";

  for (let i = 0; i < lines.length; i++) {
    const line = lines[i];

    if (line.startsWith("data: ")) {
      dataBuffer += line.slice(6);
    } else if (line === "" && dataBuffer) {
      try {
        parsed.push(JSON.parse(dataBuffer) as AGUIEvent);
      } catch {
        // Partial JSON, keep it
      }
      dataBuffer = "";
    }
  }

  // If there's unparsed data, keep it as remaining
  if (dataBuffer) {
    remaining = `data: ${dataBuffer}\n`;
  }

  return { parsed, remaining };
}

export function useAGUIStream({
  url,
}: UseAGUIStreamOptions): UseAGUIStreamReturn {
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [isRunning, setIsRunning] = useState(false);
  const [thinking, setThinking] = useState<ThinkingState>({ active: false });
  const [status, setStatus] = useState<StatusState | null>(null);
  const [error, setError] = useState<string | null>(null);
  const abortRef = useRef<AbortController | null>(null);
  const toolCallsRef = useRef<Map<string, ToolCallState>>(new Map());
  const threadIdRef = useRef<string>(generateId());

  const clearMessages = useCallback(() => {
    setMessages([]);
    setError(null);
    threadIdRef.current = generateId(); // New thread on clear
  }, []);

  const sendMessage = useCallback(
    async (content: string) => {
      const userMsg: ChatMessage = {
        id: generateId(),
        role: "user",
        content,
        toolCalls: [],
        isStreaming: false,
        timestamp: new Date(),
      };

      setMessages((prev) => [...prev, userMsg]);
      setIsRunning(true);
      setError(null);
      setThinking({ active: false });
      setStatus(null);
      toolCallsRef.current = new Map();

      const controller = new AbortController();
      abortRef.current = controller;

      // Build AG-UI RunAgentInput
      const allMessages = [...messages, userMsg];
      const runAgentInput = {
        thread_id: threadIdRef.current,
        run_id: generateId(),
        messages: allMessages.map((m) => ({
          id: m.id,
          role: m.role,
          content: m.content,
        })),
        tools: [],
        context: [],
      };

      let currentMsgId: string | null = null;

      try {
        const response = await fetch(url, {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
            Accept: "text/event-stream",
          },
          body: JSON.stringify(runAgentInput),
          signal: controller.signal,
        });

        if (!response.ok) {
          throw new Error(`HTTP ${response.status}: ${response.statusText}`);
        }
        if (!response.body) {
          throw new Error("No response body");
        }

        const reader = response.body.getReader();
        const decoder = new TextDecoder();
        let buffer = "";

        while (true) {
          const { done, value } = await reader.read();
          if (done) break;

          buffer += decoder.decode(value, { stream: true });
          const { parsed, remaining } = parseSSEBuffer(buffer);
          buffer = remaining;

          for (const event of parsed) {
            switch (event.type) {
              case EventType.RUN_STARTED:
                break;

              case EventType.TEXT_MESSAGE_START: {
                currentMsgId = event.messageId as string;
                const newAssistantMsg: ChatMessage = {
                  id: currentMsgId,
                  role: "assistant",
                  content: "",
                  toolCalls: [],
                  isStreaming: true,
                  timestamp: new Date(),
                };
                setMessages((prev) => [...prev, newAssistantMsg]);
                break;
              }

              case EventType.TEXT_MESSAGE_CONTENT: {
                const delta = event.delta as string;
                const msgId = event.messageId as string;
                setMessages((prev) =>
                  prev.map((m) =>
                    m.id === msgId
                      ? { ...m, content: m.content + delta }
                      : m,
                  ),
                );
                break;
              }

              case EventType.TEXT_MESSAGE_END: {
                const msgId = event.messageId as string;
                setMessages((prev) =>
                  prev.map((m) =>
                    m.id === msgId ? { ...m, isStreaming: false } : m,
                  ),
                );
                break;
              }

              case EventType.TOOL_CALL_START: {
                const tcId = event.toolCallId as string;
                const tcName = event.toolCallName as string;
                const tc: ToolCallState = {
                  id: tcId,
                  name: tcName,
                  args: "",
                  status: "streaming_args",
                  progress: 0,
                };
                toolCallsRef.current.set(tcId, tc);

                if (currentMsgId) {
                  setMessages((prev) =>
                    prev.map((m) =>
                      m.id === currentMsgId
                        ? {
                            ...m,
                            toolCalls: [
                              ...m.toolCalls,
                              { ...tc },
                            ],
                          }
                        : m,
                    ),
                  );
                }
                break;
              }

              case EventType.TOOL_CALL_ARGS: {
                const tcId = event.toolCallId as string;
                const delta = event.delta as string;
                const tc = toolCallsRef.current.get(tcId);
                if (tc) {
                  tc.args += delta;
                  if (currentMsgId) {
                    const updatedTc = { ...tc };
                    setMessages((prev) =>
                      prev.map((m) =>
                        m.id === currentMsgId
                          ? {
                              ...m,
                              toolCalls: m.toolCalls.map((t) =>
                                t.id === tcId ? updatedTc : t,
                              ),
                            }
                          : m,
                      ),
                    );
                  }
                }
                break;
              }

              case EventType.TOOL_CALL_END: {
                const tcId = event.toolCallId as string;
                const tc = toolCallsRef.current.get(tcId);
                if (tc) {
                  tc.status = "executing";
                  if (currentMsgId) {
                    const updatedTc = { ...tc };
                    setMessages((prev) =>
                      prev.map((m) =>
                        m.id === currentMsgId
                          ? {
                              ...m,
                              toolCalls: m.toolCalls.map((t) =>
                                t.id === tcId ? updatedTc : t,
                              ),
                            }
                          : m,
                      ),
                    );
                  }
                }
                break;
              }

              case EventType.TOOL_CALL_RESULT: {
                const tcId = event.toolCallId as string;
                const content = event.content as string;
                const tc = toolCallsRef.current.get(tcId);
                if (tc) {
                  tc.result = content;
                  tc.status = "completed";
                  tc.progress = 100;
                  if (currentMsgId) {
                    const updatedTc = { ...tc };
                    setMessages((prev) =>
                      prev.map((m) =>
                        m.id === currentMsgId
                          ? {
                              ...m,
                              toolCalls: m.toolCalls.map((t) =>
                                t.id === tcId ? updatedTc : t,
                              ),
                            }
                          : m,
                      ),
                    );
                  }
                }
                break;
              }

              case EventType.CUSTOM: {
                const name = event.name as string;
                const value = event.value as Record<string, unknown>;

                switch (name) {
                  case CustomEventName.THINKING_START:
                    setThinking({
                      active: true,
                      type: (value?.thinking_type as ThinkingState["type"]) ?? "reasoning",
                    });
                    break;

                  case CustomEventName.THINKING_END:
                    setThinking({ active: false });
                    break;

                  case CustomEventName.STATUS_UPDATE:
                    setStatus({
                      text: (value?.status as string) ?? "",
                      icon: (value?.icon as string) ?? "loader",
                    });
                    break;

                  case CustomEventName.TOOL_PROGRESS: {
                    const toolName = value?.tool_name as string;
                    const progress = value?.progress as number;
                    // Update progress on matching tool call
                    for (const [tcId, tc] of toolCallsRef.current) {
                      if (tc.name === toolName) {
                        tc.progress = progress;
                        if (currentMsgId) {
                          const updatedTc = { ...tc };
                          setMessages((prev) =>
                            prev.map((m) =>
                              m.id === currentMsgId
                                ? {
                                    ...m,
                                    toolCalls: m.toolCalls.map((t) =>
                                      t.id === tcId ? updatedTc : t,
                                    ),
                                  }
                                : m,
                            ),
                          );
                        }
                      }
                    }
                    break;
                  }
                }
                break;
              }

              case EventType.RUN_FINISHED:
                setIsRunning(false);
                setThinking({ active: false });
                setStatus(null);
                break;

              case EventType.RUN_ERROR:
                setError((event.message as string) ?? "Unknown error");
                setIsRunning(false);
                setThinking({ active: false });
                setStatus(null);
                break;
            }
          }
        }
      } catch (err: unknown) {
        if (err instanceof Error && err.name === "AbortError") {
          // User cancelled
        } else {
          setError(
            err instanceof Error ? err.message : "Connection failed",
          );
        }
        setIsRunning(false);
        setThinking({ active: false });
        setStatus(null);
      }
    },
    [messages, url],
  );

  const cancelRun = useCallback(() => {
    abortRef.current?.abort();
    setIsRunning(false);
    setThinking({ active: false });
    setStatus(null);
  }, []);

  return {
    messages,
    isRunning,
    thinking,
    status,
    error,
    sendMessage,
    cancelRun,
    clearMessages,
  };
}
