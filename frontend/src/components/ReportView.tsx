/* eslint-disable @typescript-eslint/no-explicit-any */
interface Props {
  report: any;
  onReset: () => void;
}

function ScoreRing({ score }: { score: number }) {
  const radius = 54;
  const circumference = 2 * Math.PI * radius;
  const offset = circumference - (score / 100) * circumference;
  const color =
    score >= 80 ? "text-green-500" : score >= 60 ? "text-indigo-500" : score >= 40 ? "text-amber-500" : "text-red-500";

  return (
    <div className="score-ring w-36 h-36">
      <svg className="w-36 h-36 -rotate-90" viewBox="0 0 120 120">
        <circle cx="60" cy="60" r={radius} fill="none" stroke="currentColor" strokeWidth="8" className="text-gray-100" />
        <circle
          cx="60" cy="60" r={radius} fill="none" stroke="currentColor" strokeWidth="8"
          strokeDasharray={circumference} strokeDashoffset={offset}
          strokeLinecap="round" className={`${color} transition-all duration-1000 ease-out`}
        />
      </svg>
      <div className="absolute inset-0 flex flex-col items-center justify-center">
        <span className="text-3xl font-bold text-gray-900">{score}</span>
        <span className="text-xs text-gray-500 font-medium">综合评分</span>
      </div>
    </div>
  );
}

function SectionCard({ title, icon, children, className = "" }: {
  title: string; icon: string; children: React.ReactNode; className?: string;
}) {
  const icons: Record<string, string> = {
    skill: "M9.663 17h4.673M12 3v1m6.364 1.636l-.707.707M21 12h-1M4 12H3m3.343-5.657l-.707-.707m2.828 9.9a5 5 0 117.072 0l-.548.547A3.374 3.374 0 0014 18.469V19a2 2 0 11-4 0v-.531c0-.895-.356-1.754-.988-2.386l-.548-.547z",
    exp: "M21 13.255A23.931 23.931 0 0112 15c-3.183 0-6.22-.62-9-1.745M16 6V4a2 2 0 00-2-2h-4a2 2 0 00-2 2v2m4 6h.01M5 20h14a2 2 0 002-2V8a2 2 0 00-2-2H5a2 2 0 00-2 2v10a2 2 0 002 2z",
    salary: "M12 8c-1.657 0-3 .895-3 2s1.343 2 3 2 3 .895 3 2-1.343 2-3 2m0-8c1.11 0 2.08.402 2.599 1M12 8V7m0 1v8m0 0v1m0-1c-1.11 0-2.08-.402-2.599-1M21 12a9 9 0 11-18 0 9 9 0 0118 0z",
    market: "M3.055 11H5a2 2 0 012 2v1a2 2 0 002 2 2 2 0 012 2v2.945M8 3.935V5.5A2.5 2.5 0 0010.5 8h.5a2 2 0 012 2 2 2 0 104 0 2 2 0 012-2h1.064M15 20.488V18a2 2 0 012-2h3.064M21 12a9 9 0 11-18 0 9 9 0 0118 0z",
    action: "M13 7h8m0 0v8m0-8l-8 8-4-4-6 6",
    report: "M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z",
  };

  return (
    <div className={`glass-card p-6 animate-slide-up ${className}`}>
      <div className="flex items-center gap-3 mb-4">
        <div className="w-9 h-9 rounded-lg bg-indigo-50 flex items-center justify-center">
          <svg className="w-5 h-5 text-indigo-600" fill="none" viewBox="0 0 24 24" stroke="currentColor">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d={icons[icon] || icons.skill} />
          </svg>
        </div>
        <h2 className="text-lg font-semibold text-gray-900">{title}</h2>
      </div>
      {children}
    </div>
  );
}

export function ReportView({ report, onReset }: Props) {
  const {
    overall_match_score,
    skill_gap,
    experience_gap,
    salary_positioning,
    market_summary,
    recommendations,
    narrative_report,
  } = report;

  return (
    <div className="space-y-6">
      {/* Score Header */}
      <div className="glass-card p-8 animate-slide-up">
        <div className="flex flex-col md:flex-row items-center gap-6">
          <ScoreRing score={overall_match_score.score} />
          <div className="text-center md:text-left">
            <h2 className="text-2xl font-bold text-gray-900">
              {overall_match_score.level}
            </h2>
            <p className="text-gray-500 mt-1">
              基于 {market_summary.total_jobs_analyzed} 个岗位、
              {market_summary.unique_companies} 家公司的市场数据分析
            </p>
            <div className="flex flex-wrap gap-2 mt-3 justify-center md:justify-start">
              {market_summary.top_skills?.slice(0, 5).map((s: any) => (
                <span key={s.skill} className="tag bg-indigo-50 text-indigo-700">
                  {s.skill}
                </span>
              ))}
            </div>
          </div>
        </div>
      </div>

      {/* Skill Gap */}
      <SectionCard title="技能差距" icon="skill" className="stagger-1">
        <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
          <div>
            <h3 className="text-sm font-medium text-red-600 mb-3 flex items-center gap-1.5">
              <span className="w-2 h-2 rounded-full bg-red-500" />
              缺失技能
            </h3>
            <div className="space-y-2">
              {skill_gap.missing?.slice(0, 8).map((s: any) => (
                <div key={s.skill} className="flex items-center justify-between p-2.5 rounded-lg bg-red-50/50">
                  <span className="text-sm font-medium text-gray-800">{s.skill}</span>
                  <div className="flex items-center gap-2">
                    <div className="w-16 h-1.5 rounded-full bg-red-100 overflow-hidden">
                      <div className="h-full bg-red-400 rounded-full" style={{ width: `${s.market_demand_pct}%` }} />
                    </div>
                    <span className="text-xs text-red-600 font-medium w-8 text-right">{s.market_demand_pct}%</span>
                  </div>
                </div>
              ))}
            </div>
          </div>
          <div>
            <h3 className="text-sm font-medium text-green-600 mb-3 flex items-center gap-1.5">
              <span className="w-2 h-2 rounded-full bg-green-500" />
              已匹配技能
            </h3>
            <div className="flex flex-wrap gap-2">
              {skill_gap.matched?.slice(0, 12).map((s: any) => (
                <span key={s.skill} className="tag bg-green-50 text-green-700 border border-green-100">
                  {s.skill}
                </span>
              ))}
            </div>
          </div>
        </div>
      </SectionCard>

      {/* Experience & Salary Row */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        <SectionCard title="经验评估" icon="exp" className="stagger-2">
          <div className="space-y-4">
            <div className="flex justify-between items-end">
              <div>
                <p className="text-sm text-gray-500">你的经验</p>
                <p className="text-2xl font-bold text-gray-900">{experience_gap.resume_years} <span className="text-base font-normal text-gray-500">年</span></p>
              </div>
              <div className="text-right">
                <p className="text-sm text-gray-500">市场中位要求</p>
                <p className="text-2xl font-bold text-indigo-600">{experience_gap.market_median_min ?? "N/A"} <span className="text-base font-normal text-gray-500">年</span></p>
              </div>
            </div>
            <div className="p-3 rounded-lg bg-indigo-50/50 border border-indigo-100">
              <p className="text-sm font-medium text-indigo-800">{experience_gap.assessment}</p>
            </div>
          </div>
        </SectionCard>

        {salary_positioning.market_data_available && (
          <SectionCard title="薪资定位" icon="salary" className="stagger-3">
            <div className="space-y-4">
              <div className="grid grid-cols-3 gap-3 text-center">
                <div className="p-3 rounded-lg bg-gray-50">
                  <p className="text-xs text-gray-500">P25</p>
                  <p className="text-lg font-bold text-gray-700">{salary_positioning.market_p25_k}K</p>
                </div>
                <div className="p-3 rounded-lg bg-indigo-50">
                  <p className="text-xs text-indigo-500">中位数</p>
                  <p className="text-lg font-bold text-indigo-700">{salary_positioning.market_median_min_k}K</p>
                </div>
                <div className="p-3 rounded-lg bg-gray-50">
                  <p className="text-xs text-gray-500">P75</p>
                  <p className="text-lg font-bold text-gray-700">{salary_positioning.market_p75_k}K</p>
                </div>
              </div>
              <div className="p-3 rounded-lg bg-amber-50/50 border border-amber-100">
                <p className="text-sm font-medium text-amber-800">{salary_positioning.positioning}</p>
              </div>
            </div>
          </SectionCard>
        )}
      </div>

      {/* Recommendations */}
      <SectionCard title="行动建议" icon="action" className="stagger-4">
        <div className="space-y-3">
          {recommendations?.map((r: any, i: number) => (
            <div key={i} className="flex gap-3 p-3 rounded-xl bg-gray-50/50 hover:bg-gray-50 transition-colors">
              <div className={`shrink-0 w-8 h-8 rounded-lg flex items-center justify-center text-xs font-bold ${
                r.priority === "high"
                  ? "bg-red-100 text-red-700"
                  : "bg-amber-100 text-amber-700"
              }`}>
                {r.priority === "high" ? "!" : "~"}
              </div>
              <div>
                <p className="font-medium text-gray-900 text-sm">{r.action}</p>
                <p className="text-xs text-gray-500 mt-0.5">{r.reason}</p>
              </div>
            </div>
          ))}
        </div>
      </SectionCard>

      {/* Narrative Report */}
      <SectionCard title="详细报告" icon="report" className="stagger-5">
        <div className="prose prose-sm max-w-none text-gray-700 leading-relaxed whitespace-pre-wrap">
          {narrative_report}
        </div>
      </SectionCard>

      {/* Reset Button */}
      <div className="animate-slide-up stagger-6 pt-2 pb-8">
        <button
          onClick={onReset}
          className="w-full py-3 rounded-xl border-2 border-gray-200 text-gray-600 font-medium
                     hover:border-indigo-200 hover:text-indigo-600 hover:bg-indigo-50/30
                     transition-all duration-200"
        >
          重新分析
        </button>
      </div>
    </div>
  );
}
