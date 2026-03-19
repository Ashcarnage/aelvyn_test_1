"use client";

import { User } from "lucide-react";
import type { ChatMessage } from "@/lib/agui-types";

export function UserMessage({ message }: { message: ChatMessage }) {
  return (
    <div className="flex justify-end px-4 py-2 animate-in fade-in slide-in-from-bottom-2 duration-300">
      <div className="flex items-start gap-3 max-w-[80%]">
        <div className="rounded-2xl bg-violet-500/15 border border-violet-500/20 px-4 py-2.5">
          <p className="text-sm text-zinc-200 whitespace-pre-wrap">
            {message.content}
          </p>
        </div>
        <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-violet-500/20 border border-violet-500/30">
          <User className="h-4 w-4 text-violet-400" />
        </div>
      </div>
    </div>
  );
}
