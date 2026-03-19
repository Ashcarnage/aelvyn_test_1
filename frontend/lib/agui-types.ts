/* AG-UI Protocol types for the frontend */

export enum EventType {
  RUN_STARTED = "RUN_STARTED",
  RUN_FINISHED = "RUN_FINISHED",
  RUN_ERROR = "RUN_ERROR",
  TEXT_MESSAGE_START = "TEXT_MESSAGE_START",
  TEXT_MESSAGE_CONTENT = "TEXT_MESSAGE_CONTENT",
  TEXT_MESSAGE_END = "TEXT_MESSAGE_END",
  TOOL_CALL_START = "TOOL_CALL_START",
  TOOL_CALL_ARGS = "TOOL_CALL_ARGS",
  TOOL_CALL_END = "TOOL_CALL_END",
  TOOL_CALL_RESULT = "TOOL_CALL_RESULT",
  STATE_SNAPSHOT = "STATE_SNAPSHOT",
  STATE_DELTA = "STATE_DELTA",
  CUSTOM = "CUSTOM",
}

export enum CustomEventName {
  THINKING_START = "thinking_start",
  THINKING_END = "thinking_end",
  TOOL_PROGRESS = "tool_progress",
  STATUS_UPDATE = "status_update",
  TYPING_INDICATOR = "typing_indicator",
}

export interface ChatMessage {
  id: string;
  role: "user" | "assistant" | "tool";
  content: string;
  toolCalls: ToolCallState[];
  isStreaming: boolean;
  timestamp: Date;
}

export interface ToolCallState {
  id: string;
  name: string;
  args: string;
  result?: string;
  status: "streaming_args" | "executing" | "completed" | "error";
  progress: number;
}

export interface ThinkingState {
  active: boolean;
  type?: "reasoning" | "planning" | "analyzing";
}

export interface StatusState {
  text: string;
  icon: string;
}

export interface AGUIEvent {
  type: EventType;
  timestamp?: string;
  [key: string]: unknown;
}
