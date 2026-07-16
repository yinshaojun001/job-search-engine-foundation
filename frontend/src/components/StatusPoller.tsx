import { useEffect, useState } from "react";
import { getTaskStatus, getReport } from "../api";

interface Props {
  taskId: string;
  onComplete: (report: unknown) => void;
  onError: (msg: string) => void;
}

const STEPS = [
  { key: "pending", label: "排队中", icon: "clock" },
  { key: "parsing_resume", label: "解析简历", icon: "doc" },
  { key: "crawling", label: "爬取市场数据", icon: "globe" },
  { key: "analyzing", label: "分析差距", icon: "chart" },
  { key: "completed", label: "完成", icon: "check" },
];

function StepIcon({ icon, active, done }: { icon: string; active: boolean; done: boolean }) {
  const base = done
    ? "bg-green-500 text-white"
    : active
    ? "bg-indigo-500 text-white animate-pulse"
    : "bg-gray-100 text-gray-400";

  const iconPath: Record<string, string> = {
    clock: "M12 8v4l3 3m6-3a9 9 0 11-18 0 9 9 0 0118 0z",
    doc: "M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z",
    globe: "M21 12a9 9 0 01-9 9m9-9a9 9 0 00-9-9m9 9H3m9 9a9 9 0 01-9-9m9 9c1.657 0 3-4.03 3-9s-1.343-9-3-9m0 18c-1.657 0-3-4.03-3-9s1.343-9 3-9m-9 9a9 9 0 019-9",
    chart: "M9 19v-6a2 2 0 00-2-2H5a2 2 0 00-2 2v6a2 2 0 002 2h2a2 2 0 002-2zm0 0V9a2 2 0 012-2h2a2 2 0 012 2v10m-6 0a2 2 0 002 2h2a2 2 0 002-2m0 0V5a2 2 0 012-2h2a2 2 0 012 2v14a2 2 0 01-2 2h-2a2 2 0 01-2-2z",
    check: "M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z",
  };

  return (
    <div className={`w-10 h-10 rounded-full flex items-center justify-center transition-all duration-500 ${base}`}>
      {done ? (
        <svg className="w-5 h-5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2.5} d="M5 13l4 4L19 7" />
        </svg>
      ) : (
        <svg className="w-5 h-5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d={iconPath[icon]} />
        </svg>
      )}
    </div>
  );
}

export function StatusPoller({ taskId, onComplete, onError }: Props) {
  const [status, setStatus] = useState("pending");

  useEffect(() => {
    const interval = setInterval(async () => {
      try {
        const data = await getTaskStatus(taskId);
        setStatus(data.status);
        if (data.status === "completed") {
          clearInterval(interval);
          const report = await getReport(taskId);
          onComplete(report);
        } else if (data.status === "failed") {
          clearInterval(interval);
          onError(data.error_message || "Unknown error");
        }
      } catch (err: unknown) {
        clearInterval(interval);
        onError(err instanceof Error ? err.message : "轮询失败");
      }
    }, 2000);

    return () => clearInterval(interval);
  }, [taskId, onComplete, onError]);

  const currentIdx = STEPS.findIndex((s) => s.key === status);

  return (
    <div className="glass-card p-8 animate-slide-up">
      <div className="text-center mb-8">
        <div className="relative inline-block">
          <div className="w-16 h-16 rounded-full bg-indigo-100 flex items-center justify-center">
            <svg className="w-8 h-8 text-indigo-600 animate-spin" fill="none" viewBox="0 0 24 24">
              <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
              <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z" />
            </svg>
          </div>
          <div className="absolute inset-0 w-16 h-16 rounded-full border-2 border-indigo-400/50 animate-pulse-ring" />
        </div>
        <h2 className="text-xl font-semibold text-gray-900 mt-4">正在分析中</h2>
        <p className="text-gray-500 mt-1">请稍候，通常需要 1-3 分钟</p>
      </div>

      {/* Progress Steps */}
      <div className="space-y-3">
        {STEPS.map((step, idx) => {
          const done = idx < currentIdx;
          const active = idx === currentIdx;
          return (
            <div
              key={step.key}
              className={`flex items-center gap-4 p-3 rounded-xl transition-all duration-300 ${
                active ? "bg-indigo-50/80" : ""
              }`}
            >
              <StepIcon icon={step.icon} active={active} done={done} />
              <span className={`font-medium ${done ? "text-green-600" : active ? "text-indigo-700" : "text-gray-400"}`}>
                {step.label}
              </span>
              {active && (
                <span className="ml-auto text-xs text-indigo-500 font-medium">进行中...</span>
              )}
              {done && (
                <span className="ml-auto text-xs text-green-500 font-medium">完成</span>
              )}
            </div>
          );
        })}
      </div>
    </div>
  );
}
