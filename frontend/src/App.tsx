import { useState } from "react";
import { UploadForm } from "./components/UploadForm";
import { StatusPoller } from "./components/StatusPoller";
import { ReportView } from "./components/ReportView";

type AppState = "upload" | "processing" | "report";

export default function App() {
  const [state, setState] = useState<AppState>("upload");
  const [taskId, setTaskId] = useState<string | null>(null);
  // eslint-disable-next-line @typescript-eslint/no-explicit-any
  const [report, setReport] = useState<any>(null);

  return (
    <div className="min-h-screen bg-gradient-to-br from-slate-50 via-indigo-50/30 to-violet-50/40 relative overflow-hidden">
      {/* Background decoration */}
      <div className="absolute inset-0 overflow-hidden pointer-events-none">
        <div className="absolute -top-40 -right-40 w-80 h-80 bg-indigo-200/30 rounded-full blur-3xl" />
        <div className="absolute top-1/3 -left-20 w-60 h-60 bg-violet-200/20 rounded-full blur-3xl" />
        <div className="absolute bottom-0 right-1/4 w-96 h-96 bg-blue-100/20 rounded-full blur-3xl" />
      </div>

      <div className="relative z-10 py-12 px-4">
        <div className="max-w-4xl mx-auto">
          {/* Header */}
          <header className="text-center mb-12">
            <div className="inline-flex items-center gap-2 px-4 py-1.5 rounded-full bg-indigo-50 border border-indigo-100 text-indigo-600 text-sm font-medium mb-4">
              <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M13 10V3L4 14h7v7l9-11h-7z" />
              </svg>
              AI 驱动的职业分析
            </div>
            <h1 className="text-4xl font-bold tracking-tight">
              <span className="gradient-text">简历-市场差距分析</span>
            </h1>
            <p className="mt-3 text-gray-500 text-lg">
              上传简历，洞察市场需求，精准定位提升方向
            </p>
          </header>

          {/* Content */}
          {state === "upload" && (
            <UploadForm
              onSubmit={(id) => {
                setTaskId(id);
                setState("processing");
              }}
            />
          )}

          {state === "processing" && taskId && (
            <StatusPoller
              taskId={taskId}
              onComplete={(reportData) => {
                setReport(reportData);
                setState("report");
              }}
              onError={(msg) => {
                alert(msg);
                setState("upload");
              }}
            />
          )}

          {state === "report" && report && (
            <ReportView report={report} onReset={() => setState("upload")} />
          )}
        </div>
      </div>
    </div>
  );
}
