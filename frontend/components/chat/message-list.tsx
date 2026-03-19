"use client";

import { useRef, useEffect } from "react";
import type { ChatMessage, ThinkingState } from "@/lib/agui-types";
import { UserMessage } from "./user-message";
import { AssistantMessage } from "./assistant-message";
import { ThinkingIndicator } from "./thinking-indicator";
import { EmptyState } from "./empty-state";

interface MessageListProps {
  messages: ChatMessage[];
  thinking: ThinkingState;
  onSuggestionClick: (text: string) => void;
}

export function MessageList({
  messages,
  thinking,
  onSuggestionClick,
}: MessageListProps) {
  const bottomRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, thinking.active]);

  if (messages.length === 0) {
    return <EmptyState onSuggestionClick={onSuggestionClick} />;
  }

  return (
    <div className="flex-1 overflow-y-auto scrollbar-thin scrollbar-thumb-white/10">
      <div className="mx-auto max-w-3xl py-4">
        {messages.map((msg) =>
          msg.role === "user" ? (
            <UserMessage key={msg.id} message={msg} />
          ) : (
            <AssistantMessage key={msg.id} message={msg} />
          ),
        )}
        <ThinkingIndicator thinking={thinking} />
        <div ref={bottomRef} />
      </div>
    </div>
  );
}
