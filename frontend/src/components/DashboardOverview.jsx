import React from 'react';
import {
  Target,
  Award,
  AlertCircle,
  CheckCircle,
  Play,
  Lock,
  BookOpen,
  ShieldCheck,
} from 'lucide-react';

// Concepts belonging to each track — used to filter the roadmap steps
const TRACK_CONCEPTS = {
  dsa: ['arrays_and_complexity', 'binary_search', 'binary_search_trees', 'bst_deletion', 'avl_balanced_trees'],
  ml: ['python_basics', 'math_linear_algebra', 'data_manipulation_numpy_pandas', 'supervised_learning_foundations', 'classification_eval_metrics', 'deep_learning_neural_nets', 'transformers_llms'],
};

export default function DashboardOverview({ dashboard, track, onPractice }) {
  const {
    profile,
    plan,
    active_step: activeStep,
    overall_mastery: mastery,
    goal_completed: goalCompleted,
    study_brief: studyBrief,
    analytics,
  } = dashboard;

  const allowedConcepts = TRACK_CONCEPTS[track] || [];

  // Filter plan steps to only show concepts belonging to the selected track
  // Also deduplicate any duplicate "Prerequisite Review" steps that may have been inserted
  const allSteps = plan?.steps || [];
  const seenStepKeys = new Set();
  const steps = allSteps.filter((s) => {
    // Filter by track
    if (allowedConcepts.length > 0 && !allowedConcepts.includes(s.concept_id)) {
      return false;
    }
    // Deduplicate by concept_id + action combination (e.g., only one "REVIEW" per concept)
    const key = `${s.concept_id}_${s.action}`;
    if (seenStepKeys.has(key)) {
      return false;
    }
    seenStepKeys.add(key);
    return true;
  });

  const gaps = profile?.weak_concepts || [];
  const studentReport = analytics?.student_report || {};
  const hintDep = studentReport.average_hint_dependency;

  const trackLabel = track === 'dsa' ? 'DSA — Binary Search & Trees' : 'Python & Machine Learning';

  return (
    <div className="max-w-6xl mx-auto space-y-8">
      {/* Header */}
      <header className="flex flex-col md:flex-row md:justify-between md:items-center gap-6">
        <div>
          <p className="text-xs font-bold uppercase tracking-widest text-emerald-600 mb-1">
            {trackLabel} · {profile.learning_style}
          </p>
          <h1 className="text-3xl lg:text-4xl font-black text-slate-800 tracking-tight">
            {profile.name}&apos;s Learning Progress
          </h1>
          <p className="text-slate-500 mt-2">
            Active Goal:{' '}
            <span className="font-bold text-emerald-600">
              {plan?.target_goal || profile.learning_goals?.[0] || 'Concept Mastery'}
            </span>
          </p>
        </div>

        <div className="flex items-center gap-4 shrink-0">
          <div className="bg-white px-6 py-4 rounded-3xl shadow-sm border border-slate-200 flex flex-col items-center">
            <span className="text-3xl font-black text-slate-800">{mastery}%</span>
            <span className="text-[10px] font-bold uppercase tracking-widest text-slate-400">
              Mastery Index
            </span>
          </div>
          <div className="bg-white px-6 py-4 rounded-3xl shadow-sm border border-slate-200 flex flex-col items-center">
            <span className="text-3xl font-black text-emerald-600">
              {hintDep !== null && hintDep !== undefined
                ? `${Math.round(hintDep * 100)}%`
                : '—'}
            </span>
            <span className="text-[10px] font-bold uppercase tracking-widest text-slate-400">
              Hint Reliance
            </span>
          </div>
        </div>
      </header>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
        {/* Learning Roadmap */}
        <section className="lg:col-span-2 bg-white p-8 rounded-[2rem] shadow-sm border border-slate-200">
          <div className="flex items-center justify-between mb-6">
            <h2 className="text-xl font-extrabold flex items-center gap-3 text-slate-800">
              <Target className="text-emerald-500" /> Adaptive Learning Roadmap
            </h2>
            <span className="text-xs font-semibold text-slate-400">
              Est. {plan?.total_estimated_hours || 0}h total
            </span>
          </div>

          {steps.length === 0 ? (
            <p className="text-sm text-slate-400 py-4">
              No steps found for your current track. Start a session to generate your learning path.
            </p>
          ) : (
            <div className="space-y-4">
              {steps.map((step, idx) => {
                const status = step.status;
                const isMastered = status === 'MASTERED';
                const isActive = activeStep && step.step_id === activeStep.step_id;
                const isLocked = status === 'LOCKED';
                const isRemediation = step.action === 'REMEDIATE' || step.action === 'REVIEW';

                return (
                  <div
                    key={step.step_id}
                    className={`flex items-center gap-5 p-4 rounded-2xl border transition ${
                      isActive
                        ? 'border-emerald-300 bg-emerald-50/40'
                        : 'border-slate-100 hover:bg-slate-50'
                    }`}
                  >
                    <div
                      className={`w-10 h-10 shrink-0 rounded-full flex items-center justify-center font-bold text-sm ${
                        isMastered
                          ? 'bg-emerald-100 text-emerald-700'
                          : isActive
                          ? 'bg-emerald-600 text-white'
                          : 'bg-slate-100 text-slate-400'
                      }`}
                    >
                      {isMastered ? (
                        <CheckCircle size={20} />
                      ) : isLocked ? (
                        <Lock size={16} />
                      ) : (
                        idx + 1
                      )}
                    </div>

                    <div className="flex-1 min-w-0">
                      <div className="flex flex-wrap items-center gap-2">
                        <h3
                          className={`font-bold truncate ${
                            isLocked ? 'text-slate-400' : 'text-slate-800'
                          }`}
                        >
                          {step.concept_title}
                        </h3>
                        {isRemediation && (
                          <span className="px-2 py-0.5 rounded-full text-[10px] font-bold bg-amber-100 text-amber-800 uppercase">
                            {step.action}
                          </span>
                        )}
                      </div>
                      <p className="text-xs text-slate-500 mt-1 line-clamp-2">
                        {step.teaching_strategy}
                      </p>
                      <div className="flex items-center gap-3 mt-1.5 text-[11px] font-semibold text-slate-400 uppercase tracking-wide">
                        <span>{status}</span>
                        <span>·</span>
                        <span>Scaffolding: {step.scaffolding}</span>
                        <span>·</span>
                        <span>
                          Mastery: {Math.round((step.current_mastery || 0) * 100)}% /{' '}
                          {Math.round((step.target_mastery || 0.85) * 100)}%
                        </span>
                      </div>
                    </div>

                    {isActive && (
                      <button
                        onClick={onPractice}
                        className="bg-slate-900 text-white px-5 py-2.5 rounded-full text-xs font-bold flex items-center gap-2 hover:bg-emerald-600 transition shrink-0"
                      >
                        PRACTICE <Play size={12} />
                      </button>
                    )}
                  </div>
                );
              })}
            </div>
          )}
        </section>

        {/* Right column */}
        <section className="space-y-6">
          {/* Diagnostic Gaps */}
          <div className="bg-red-50 p-6 rounded-[2rem] border border-red-100">
            <h3 className="text-red-800 font-black mb-4 flex items-center gap-2 tracking-tight">
              <AlertCircle size={20} /> Diagnostic Gaps
            </h3>
            {gaps.length === 0 ? (
              <p className="text-sm text-emerald-700 bg-white p-4 rounded-2xl font-semibold border border-emerald-100">
                No unresolved gaps detected yet.
              </p>
            ) : (
              <div className="space-y-2.5">
                {gaps.map((gap, i) => (
                  <div
                    key={i}
                    className="bg-white p-3.5 rounded-2xl text-red-700 text-sm font-semibold shadow-sm border border-red-200/50"
                  >
                    {gap}
                  </div>
                ))}
              </div>
            )}
          </div>

          {/* RAG concept brief */}
          {studyBrief && studyBrief.length > 0 && (
            <div className="bg-white p-6 rounded-[2rem] border border-slate-200">
              <h3 className="text-slate-800 font-black mb-3 flex items-center gap-2 text-sm uppercase tracking-wider">
                <BookOpen size={18} className="text-emerald-600" /> Grounded Concept Brief
              </h3>
              <p className="text-xs text-slate-600 whitespace-pre-line leading-relaxed max-h-48 overflow-y-auto">
                {studyBrief[0].content}
              </p>
              <p className="text-[11px] text-slate-400 mt-2 font-medium">
                Source: {studyBrief[0].source}
              </p>
            </div>
          )}

          {/* Next milestone / goal achieved */}
          <div className="bg-slate-900 p-7 rounded-[2rem] text-white">
            {goalCompleted ? (
              <>
                <ShieldCheck className="text-emerald-400 mb-3" size={36} />
                <h3 className="text-xl font-bold mb-2">Goal Achieved Independently</h3>
                <p className="text-slate-300 text-sm">
                  You&apos;ve reached mastery across your target path. Step away from AI assistance
                  and try solving fresh problems on your own!
                </p>
              </>
            ) : (
              <>
                <Award className="text-emerald-400 mb-3" size={36} />
                <h3 className="text-xl font-bold mb-2">Next Milestone</h3>
                <p className="text-slate-300 text-sm">
                  {activeStep
                    ? `Master "${activeStep.concept_title}" (${Math.round(
                        (activeStep.target_mastery || 0.85) * 100
                      )}% target) with minimal hints to unlock the next node.`
                    : 'Start a practice session to generate your adaptive learning path.'}
                </p>
              </>
            )}
          </div>
        </section>
      </div>
    </div>
  );
}
