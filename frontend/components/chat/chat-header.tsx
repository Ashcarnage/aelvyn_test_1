"use client";

import { Sparkles, Sun, Moon, Trash2 } from "lucide-react";
import { useTheme } from "next-themes";

export function ChatHeader({ onClear }: { onClear: () => void }) {
  const { theme, setTheme } = useTheme();

  return (
    <header className="flex items-center justify-between px-6 py-4 border-b border-white/[0.06] backdrop-blur-xl bg-black/20">
      <div className="flex items-center gap-3">
        <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-gradient-to-br from-violet-500/20 to-blue-500/20 border border-white/[0.1]">
          <Sparkles className="h-4 w-4 text-violet-400" />
        </div>
        <span className="font-semibold text-zinc-100">Aelvyn Chat</span>
        <span className="rounded-full bg-emerald-500/10 border border-emerald-500/20 px-2.5 py-0.5 text-[10px] font-medium text-emerald-400">
          Gemini 2.0 Flash
        </span>
      </div>

      <div className="flex items-center gap-2">
        <button
          onClick={onClear}
          className="rounded-lg p-2 text-zinc-500 transition-colors hover:bg-white/[0.05] hover:text-zinc-300"
          title="Clear chat"
        >
          <Trash2 className="h-4 w-4" />
        </button>
        <button
          onClick={() => setTheme(theme === "dark" ? "light" : "dark")}
          className="rounded-lg p-2 text-zinc-500 transition-colors hover:bg-white/[0.05] hover:text-zinc-300"
          title="Toggle theme"
        >
          {theme === "dark" ? (
            <Sun className="h-4 w-4" />
          ) : (
            <Moon className="h-4 w-4" />
          )}
        </button>
      </div>
    </header>
  );
}
