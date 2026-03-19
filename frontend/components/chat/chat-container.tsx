"use client";

import { useAGUIStream } from "@/hooks/use-agui-stream";
import { ChatHeader } from "./chat-header";
import { ChatInput } from "./chat-input";
import { MessageList } from "./message-list";
import { StatusBar } from "./status-bar";
import { AlertCircle, X } from "lucide-react";

const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8005";

export function ChatContainer() {
  const {
    messages,
    isRunning,
    thinking,
    status,
    error,
    sendMessage,
    cancelRun,
    clearMessages,
  } = useAGUIStream({ url: `${API_URL}/api/chat` });

  return (
    <div className="flex h-screen flex-col bg-[#0a0a0b]">
      <ChatHeader onClear={clearMessages} />

      <MessageList
        messages={messages}
        thinking={thinking}
        onSuggestionClick={(text) => sendMessage(text)}
      />

      {status && <StatusBar status={status} />}

      {error && (
        <div className="mx-auto max-w-3xl w-full px-4 pb-2 animate-in fade-in slide-in-from-bottom-2 duration-200">
          <div className="flex items-center gap-2 rounded-xl border border-red-500/20 bg-red-500/10 px-4 py-2.5">
            <AlertCircle className="h-4 w-4 text-red-400 shrink-0" />
            <span className="text-sm text-red-300 flex-1">{error}</span>
            <button
              onClick={clearMessages}
              className="text-red-400 hover:text-red-300"
            >
              <X className="h-3.5 w-3.5" />
            </button>
          </div>
        </div>
      )}

      <ChatInput
        onSend={sendMessage}
        isRunning={isRunning}
        onCancel={cancelRun}
      />
    </div>
  );
}
