import React from 'react';
import { BarChart3, TrendingUp, Shield, Clock } from 'lucide-react';

function fmtPct(value) {
  if (value === null || value === undefined) return '—';
  return `${Math.round(value * 100)}%`;
}

export default function AnalyticsView({ analytics }) {
  const report = analytics?.student_report || {};
  const topics = report.topics || {};
  const nudgeByConcept = analytics?.nudge_metrics_by_concept || {};
  const records = analytics?.recent_records || [];

  const cards = [
    {
      label: 'Average Score',
      value: fmtPct(report.average_score),
      icon: TrendingUp,
      sub: `${report.assessment_count || 0} assessments`,
    },
    {
      label: 'Pre → Post Gain',
      value:
        report.average_improvement !== null && report.average_improvement !== undefined
          ? `${report.average_improvement >= 0 ? '+' : ''}${Math.round(report.average_improvement * 100)}%`
          : '—',
      icon: BarChart3,
      sub: 'Measured outcome gain',
    },
    {
      label: 'Hint Dependency',
      value:
        report.average_hint_dependency !== null && report.average_hint_dependency !== undefined
          ? report.average_hint_dependency.toFixed(2)
          : '—',
      icon: Shield,
      sub: 'Lower = higher independence',
    },
    {
      label: 'Mastery Rate',
      value: fmtPct(report.mastery_rate),
      icon: Clock,
      sub:
        report.average_time_to_mastery_seconds !== null &&
        report.average_time_to_mastery_seconds !== undefined
          ? `Avg ${Math.round(report.average_time_to_mastery_seconds)}s to mastery`
          : 'Practice to record timing',
    },
  ];

  return (
    <div className="max-w-6xl mx-auto space-y-8">
      <div>
        <h1 className="text-3xl font-black text-slate-800 tracking-tight">
          Learning Outcomes &amp; Independence Analytics
        </h1>
        <p className="text-slate-500 mt-1 text-sm">
          SAGE measures real mastery, error reduction, and AI-free problem solving — never streaks or vanity points.
        </p>
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-5">
        {cards.map((c) => {
          const Icon = c.icon;
          return (
            <div key={c.label} className="bg-white p-6 rounded-3xl border border-slate-200 shadow-sm">
              <div className="flex items-center justify-between text-slate-400 mb-3">
                <span className="text-xs font-bold uppercase tracking-wider">{c.label}</span>
                <Icon size={18} className="text-emerald-600" />
              </div>
              <div className="text-3xl font-black text-slate-800">{c.value}</div>
              <div className="text-xs text-slate-400 mt-1">{c.sub}</div>
            </div>
          );
        })}
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-8">
        <section className="bg-white p-7 rounded-[2rem] border border-slate-200">
          <h2 className="text-lg font-black text-slate-800 mb-4">Topic Breakdown</h2>
          {Object.keys(topics).length === 0 ? (
            <p className="text-sm text-slate-400">Complete practice attempts to populate topic metrics.</p>
          ) : (
            <div className="space-y-3">
              {Object.entries(topics).map(([topicName, stats]) => (
                <div key={topicName} className="p-4 rounded-2xl bg-slate-50 border border-slate-100 flex justify-between items-center">
                  <div>
                    <div className="font-bold text-slate-800 text-sm">{topicName}</div>
                    <div className="text-xs text-slate-500">
                      Attempts: {stats.assessment_count} · Accuracy: {fmtPct(stats.average_accuracy)}
                    </div>
                  </div>
                  <div className="text-right">
                    <div className="font-black text-emerald-600">{fmtPct(stats.average_score)}</div>
                    <div className="text-[11px] text-slate-400">Mastery {fmtPct(stats.mastery_rate)}</div>
                  </div>
                </div>
              ))}
            </div>
          )}
        </section>

        <section className="bg-white p-7 rounded-[2rem] border border-slate-200">
          <h2 className="text-lg font-black text-slate-800 mb-4">Nudge &amp; Independence Metrics</h2>
          <div className="space-y-3">
            {Object.entries(nudgeByConcept).map(([cid, m]) => (
              <div key={cid} className="p-4 rounded-2xl bg-slate-50 border border-slate-100 flex justify-between items-center">
                <div>
                  <div className="font-bold text-slate-800 text-sm">{cid.replace(/_/g, ' ')}</div>
                  <div className="text-xs text-slate-500">
                    Completed: {m.completed_problems} · Hints delivered: {m.hints_delivered}
                  </div>
                </div>
                <div className="text-right">
                  <div className="font-black text-slate-800">
                    {m.independent_success_rate !== null && m.independent_success_rate !== undefined
                      ? `${Math.round(m.independent_success_rate * 100)}%`
                      : '—'}
                  </div>
                  <div className="text-[11px] text-slate-400">Independent rate</div>
                </div>
              </div>
            ))}
          </div>
        </section>
      </div>

      {records.length > 0 && (
        <section className="bg-white p-7 rounded-[2rem] border border-slate-200">
          <h2 className="text-lg font-black text-slate-800 mb-4">Recent Practice Events</h2>
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead>
                <tr className="text-slate-400 uppercase border-b border-slate-100">
                  <th className="py-2 pr-4">Concept</th>
                  <th className="py-2 pr-4">Score</th>
                  <th className="py-2 pr-4">Effective Mastery</th>
                  <th className="py-2 pr-4">Hints</th>
                  <th className="py-2">Time (s)</th>
                </tr>
              </thead>
              <tbody>
                {records.slice().reverse().map((r, i) => (
                  <tr key={i} className="border-b border-slate-50 text-slate-700">
                    <td className="py-2.5 pr-4 font-semibold">{r.topic || r.concept_id}</td>
                    <td className="py-2.5 pr-4">{fmtPct(r.score)}</td>
                    <td className="py-2.5 pr-4">{fmtPct(r.mastery)}</td>
                    <td className="py-2.5 pr-4">{r.hints_used ?? 0}</td>
                    <td className="py-2.5">{r.time_spent_seconds ? Math.round(r.time_spent_seconds) : '—'}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </section>
      )}
    </div>
  );
}

