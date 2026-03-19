"use client";

import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import { Sparkles } from "lucide-react";
import type { ChatMessage } from "@/lib/agui-types";
import { ToolCallCard } from "@/components/tools/tool-call-card";
import { cn } from "@/lib/utils";

export function AssistantMessage({ message }: { message: ChatMessage }) {
  return (
    <div className="flex px-4 py-2 animate-in fade-in slide-in-from-bottom-2 duration-300">
      <div className="flex items-start gap-3 max-w-[85%]">
        <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-gradient-to-br from-violet-500/20 to-blue-500/20 border border-white/[0.1]">
          <Sparkles className="h-4 w-4 text-violet-400" />
        </div>
        <div className="min-w-0 flex-1">
          {/* Tool calls render before/between text */}
          {message.toolCalls.length > 0 && (
            <div className="mb-2">
              {message.toolCalls.map((tc) => (
                <ToolCallCard key={tc.id} tool={tc} />
              ))}
            </div>
          )}

          {/* Markdown content */}
          {message.content && (
            <div
              className={cn(
                "rounded-2xl backdrop-blur-xl bg-white/[0.03] border border-white/[0.06] px-4 py-3",
                "prose prose-invert prose-sm max-w-none",
                "prose-p:text-zinc-300 prose-p:leading-relaxed",
                "prose-headings:text-zinc-200",
                "prose-strong:text-zinc-200",
                "prose-code:text-violet-300 prose-code:bg-white/[0.06] prose-code:rounded prose-code:px-1 prose-code:py-0.5 prose-code:text-xs prose-code:before:content-none prose-code:after:content-none",
                "prose-pre:bg-white/[0.04] prose-pre:border prose-pre:border-white/[0.06] prose-pre:rounded-lg",
                "prose-a:text-blue-400 prose-a:no-underline hover:prose-a:underline",
                "prose-li:text-zinc-300",
                "prose-blockquote:border-violet-500/30 prose-blockquote:text-zinc-400",
              )}
            >
              <ReactMarkdown remarkPlugins={[remarkGfm]}>
                {message.content}
              </ReactMarkdown>

              {/* Streaming cursor */}
              {message.isStreaming && (
                <span className="inline-block w-2 h-4 ml-0.5 bg-violet-400 animate-pulse rounded-sm" />
              )}
            </div>
          )}

          {/* Show cursor even when no content yet but streaming */}
          {!message.content && message.isStreaming && (
            <div className="rounded-2xl backdrop-blur-xl bg-white/[0.03] border border-white/[0.06] px-4 py-3">
              <span className="inline-block w-2 h-4 bg-violet-400 animate-pulse rounded-sm" />
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
