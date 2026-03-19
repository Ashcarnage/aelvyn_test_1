"use client";

import {
  Brain,
  Search,
  Globe,
  Code,
  Calculator,
  Clock,
  Loader2,
} from "lucide-react";
import type { StatusState } from "@/lib/agui-types";

const iconMap: Record<string, React.ComponentType<{ className?: string }>> = {
  brain: Brain,
  search: Search,
  globe: Globe,
  code: Code,
  calculator: Calculator,
  clock: Clock,
  loader: Loader2,
};

export function StatusBar({ status }: { status: StatusState }) {
  const Icon = iconMap[status.icon] ?? Loader2;

  return (
    <div className="flex justify-center px-4 py-2 animate-in fade-in slide-in-from-bottom-4 duration-200">
      <div className="flex items-center gap-2 rounded-full backdrop-blur-xl bg-white/[0.05] border border-white/[0.08] px-4 py-1.5 shadow-md">
        <Icon className="h-3.5 w-3.5 text-blue-400 animate-spin-slow" />
        <span className="text-xs text-zinc-400">{status.text}</span>
      </div>
    </div>
  );
}
