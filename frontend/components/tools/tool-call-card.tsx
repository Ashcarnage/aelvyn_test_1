"use client";

import {
  Search,
  Globe,
  Code,
  Calculator,
  Clock,
  Wrench,
  CheckCircle2,
  XCircle,
  Loader2,
} from "lucide-react";
import type { ToolCallState } from "@/lib/agui-types";
import { cn } from "@/lib/utils";

const toolIcons: Record<string, React.ComponentType<{ className?: string }>> = {
  web_search: Search,
  fetch_url: Globe,
  execute_python: Code,
  calculate: Calculator,
  get_current_datetime: Clock,
};

const toolLabels: Record<string, string> = {
  web_search: "Web Search",
  fetch_url: "Fetch URL",
  execute_python: "Python",
  calculate: "Calculate",
  get_current_datetime: "Date & Time",
};

function tryParseToolResult(result: string): {
  success: boolean;
  data: string;
  displayType: string;
} {
  try {
    const parsed = JSON.parse(result);
    return {
      success: parsed.success ?? true,
      data:
        typeof parsed.data === "string"
          ? parsed.data
          : JSON.stringify(parsed.data, null, 2),
      displayType: parsed.display_type ?? "text",
    };
  } catch {
    return { success: true, data: result, displayType: "text" };
  }
}

export function ToolCallCard({ tool }: { tool: ToolCallState }) {
  const Icon = toolIcons[tool.name] ?? Wrench;
  const label = toolLabels[tool.name] ?? tool.name;

  const borderColor = {
    streaming_args: "border-blue-500/30",
    executing: "border-amber-500/30",
    completed: "border-emerald-500/30",
    error: "border-red-500/30",
  }[tool.status];

  const bgGlow = {
    streaming_args: "shadow-blue-500/5",
    executing: "shadow-amber-500/5",
    completed: "shadow-emerald-500/5",
    error: "shadow-red-500/5",
  }[tool.status];

  const StatusIcon = {
    streaming_args: Loader2,
    executing: Loader2,
    completed: CheckCircle2,
    error: XCircle,
  }[tool.status];

  const statusColor = {
    streaming_args: "text-blue-400",
    executing: "text-amber-400",
    completed: "text-emerald-400",
    error: "text-red-400",
  }[tool.status];

  const statusLabel = {
    streaming_args: "Preparing...",
    executing: "Running...",
    completed: "Completed",
    error: "Failed",
  }[tool.status];

  const result =
    tool.status === "completed" && tool.result
      ? tryParseToolResult(tool.result)
      : null;

  return (
    <div
      className={cn(
        "my-2 rounded-xl border backdrop-blur-xl bg-white/[0.03] overflow-hidden transition-all duration-500 shadow-lg",
        borderColor,
        bgGlow,
        "animate-in fade-in slide-in-from-left-4 duration-300",
      )}
    >
      {/* Header */}
      <div className="flex items-center justify-between px-3 py-2 border-b border-white/[0.05]">
        <div className="flex items-center gap-2">
          <Icon className={cn("h-3.5 w-3.5", statusColor)} />
          <span className="text-xs font-medium text-zinc-300">{label}</span>
        </div>
        <div className="flex items-center gap-1.5">
          <StatusIcon
            className={cn(
              "h-3 w-3",
              statusColor,
              (tool.status === "streaming_args" ||
                tool.status === "executing") &&
                "animate-spin",
            )}
          />
          <span className={cn("text-[10px]", statusColor)}>
            {statusLabel}
          </span>
        </div>
      </div>

      {/* Progress bar */}
      {(tool.status === "streaming_args" || tool.status === "executing") && (
        <div className="h-0.5 bg-white/[0.03]">
          <div
            className={cn(
              "h-full transition-all duration-700 ease-out rounded-full",
              tool.status === "streaming_args"
                ? "bg-blue-500/50"
                : "bg-amber-500/50",
            )}
            style={{ width: `${tool.progress}%` }}
          />
        </div>
      )}

      {/* Args (show while streaming or completed) */}
      {tool.args && (
        <div className="px-3 py-2 border-b border-white/[0.03]">
          <p className="text-[10px] text-zinc-600 mb-1">Arguments</p>
          <pre className="text-[11px] text-zinc-400 font-mono whitespace-pre-wrap break-all">
            {tool.args}
          </pre>
        </div>
      )}

      {/* Result */}
      {result && (
        <div className="px-3 py-2">
          <p className="text-[10px] text-zinc-600 mb-1">Result</p>
          {result.displayType === "code" ? (
            <pre className="text-[11px] text-zinc-300 font-mono whitespace-pre-wrap break-all max-h-40 overflow-y-auto">
              {result.data}
            </pre>
          ) : (
            <p className="text-[11px] text-zinc-300 whitespace-pre-wrap max-h-40 overflow-y-auto">
              {result.data}
            </p>
          )}
        </div>
      )}
    </div>
  );
}
