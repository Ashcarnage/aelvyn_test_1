"use client";

import { Sparkles } from "lucide-react";

const suggestions = [
  "Search the web for latest AI news",
  "Write a Python function to sort a list",
  "What is 234 * 567 + 89?",
  "What time is it right now?",
];

export function EmptyState({
  onSuggestionClick,
}: {
  onSuggestionClick: (text: string) => void;
}) {
  return (
    <div className="flex flex-1 flex-col items-center justify-center gap-8 px-4">
      <div className="flex flex-col items-center gap-3">
        <div className="flex h-16 w-16 items-center justify-center rounded-2xl bg-gradient-to-br from-violet-500/20 to-blue-500/20 border border-white/[0.08] backdrop-blur-xl">
          <Sparkles className="h-8 w-8 text-violet-400" />
        </div>
        <h1 className="text-2xl font-semibold text-zinc-100">
          Aelvyn Chat
        </h1>
        <p className="text-sm text-zinc-500 text-center max-w-md">
          Powered by Gemini 2.0 Flash with web search, code execution, and math tools
        </p>
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-2 gap-2 w-full max-w-lg">
        {suggestions.map((s) => (
          <button
            key={s}
            onClick={() => onSuggestionClick(s)}
            className="rounded-xl border border-white/[0.06] bg-white/[0.03] px-4 py-3 text-left text-sm text-zinc-400 transition-all hover:bg-white/[0.06] hover:border-white/[0.12] hover:text-zinc-300"
          >
            {s}
          </button>
        ))}
      </div>
    </div>
  );
}
