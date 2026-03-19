"use client";

import { Brain, Search, BarChart3 } from "lucide-react";
import type { ThinkingState } from "@/lib/agui-types";
import { cn } from "@/lib/utils";

const iconMap = {
  reasoning: Brain,
  planning: Search,
  analyzing: BarChart3,
} as const;

const labelMap = {
  reasoning: "Thinking",
  planning: "Planning",
  analyzing: "Analyzing",
} as const;

export function ThinkingIndicator({ thinking }: { thinking: ThinkingState }) {
  if (!thinking.active) return null;

  const Icon = iconMap[thinking.type ?? "reasoning"];
  const label = labelMap[thinking.type ?? "reasoning"];

  return (
    <div className="flex items-center gap-3 px-4 py-3 animate-in fade-in slide-in-from-bottom-2 duration-300">
      <div className="flex items-center gap-2.5 rounded-2xl backdrop-blur-xl bg-white/[0.05] border border-white/[0.08] px-4 py-2.5 shadow-lg">
        <Icon className="h-4 w-4 text-violet-400 animate-pulse" />
        <span className="text-sm text-zinc-400">{label}</span>
        <div className="flex gap-1">
          {[0, 1, 2].map((i) => (
            <div
              key={i}
              className={cn(
                "h-1.5 w-1.5 rounded-full bg-violet-400",
                "animate-bounce",
              )}
              style={{
                animationDelay: `${i * 0.15}s`,
                animationDuration: "0.6s",
              }}
            />
          ))}
        </div>
      </div>
    </div>
  );
}
