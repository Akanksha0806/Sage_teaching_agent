import React, { useEffect, useRef, useState } from 'react';
import {
  ArrowLeft,
  Send,
  Sparkles,
  AlertCircle,
  Lightbulb,
  BookOpen,
  CheckCircle2,
  ArrowRight,
  ChevronDown,
  ChevronUp,
  FileText,
  MessageCircle,
  Info,
} from 'lucide-react';
import { sageApi } from '../api';

// Confidence below this threshold triggers an extra automatic hint after submission
const LOW_CONFIDENCE_THRESHOLD = 0.5;

export default function PracticeInterface({ studentId, activeStep, onBack, onStateUpdated, onNavigateToChat }) {
  const [question, setQuestion] = useState(null);
  const [answer, setAnswer] = useState('');
  const [confidence, setConfidence] = useState(0.8);
  const [questionType, setQuestionType] = useState('');
  const [loadingQuestion, setLoadingQuestion] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [hintLoading, setHintLoading] = useState(false);
  const [nudge, setNudge] = useState(null);
  const [extraHint, setExtraHint] = useState(null); // auto-hint when confidence < 50 %
  const [submissionResult, setSubmissionResult] = useState(null);
  const [showStudyBrief, setShowStudyBrief] = useState(false);
  const [showNotes, setShowNotes] = useState(true);
  const [showTopicNotes, setShowTopicNotes] = useState(true); // Show topic notes before questions
  const [hasStartedQuestions, setHasStartedQuestions] = useState(false); // Track if user started questions
  const [hintsExhausted, setHintsExhausted] = useState(false); // Track when all hints used
  const [error, setError] = useState('');
  const questionStartRef = useRef(Date.now());

  // ── Fetch a new question ───────────────────────────────────────────────────
  // Bug fix: we always pass the current activeStep concept_id explicitly so that
  // selecting a different question type generates a *new* question for that type
  // rather than reusing the previously cached active_question from the store.
  const loadNextQuestion = async (overrideType = questionType, conceptId = activeStep?.concept_id) => {
    setLoadingQuestion(true);
    setError('');
    setSubmissionResult(null);
    setNudge(null);
    setExtraHint(null);
    setAnswer('');
    setShowNotes(true);
    setHintsExhausted(false);
    try {
      const q = await sageApi.nextQuestion(
        studentId,
        conceptId || null,
        overrideType || null
      );
      setQuestion(q);
      questionStartRef.current = Date.now();
    } catch (err) {
      setError(err.message);
    } finally {
      setLoadingQuestion(false);
    }
  };

  // Load first question on mount or whenever the active concept changes
  useEffect(() => {
    loadNextQuestion('', activeStep?.concept_id);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [studentId, activeStep?.concept_id]);

  // ── Start questions after viewing topic notes ───────────────────────────────
  const handleStartQuestions = () => {
    setHasStartedQuestions(true);
  };

  // ── Navigate to chat with current question context ─────────────────────────
  const handleNavigateToChat = () => {
    if (onNavigateToChat && question) {
      onNavigateToChat(`I'm stuck on this question: "${question.prompt}"\n\nCan you help me understand this concept better?`);
    }
  };

  // ── Hint request ───────────────────────────────────────────────────────────
  const handleRequestHint = async () => {
    if (!question) return;
    setHintLoading(true);
    setError('');
    try {
      const res = await sageApi.requestHint(studentId, question.problem_id);
      setNudge(res);
      // Check if hints are exhausted (no more hints available)
      if (res.hints_exhausted || res.message?.includes('no more hints')) {
        setHintsExhausted(true);
      }
    } catch (err) {
      setError(err.message);
    } finally {
      setHintLoading(false);
    }
  };

  // ── Submit answer ──────────────────────────────────────────────────────────
  const handleEvaluate = async (e) => {
    e.preventDefault();
    if (!question || !answer.trim()) return;
    setSubmitting(true);
    setError('');
    const elapsedSeconds = Math.max(5, Math.round((Date.now() - questionStartRef.current) / 1000));
    try {
      const res = await sageApi.submitAnswer(
        studentId,
        question.problem_id,
        answer,
        confidence,
        elapsedSeconds
      );
      setSubmissionResult(res);

      // If confidence was below threshold, automatically fetch an extra hint/nudge
      if (confidence < LOW_CONFIDENCE_THRESHOLD) {
        try {
          const hint = await sageApi.requestHint(studentId, question.problem_id);
          setExtraHint(hint);
        } catch {
          // non-critical — ignore if the problem is already completed
        }
      }

      if (onStateUpdated) await onStateUpdated();
    } catch (err) {
      setError(err.message);
    } finally {
      setSubmitting(false);
    }
  };

  const isCorrect = submissionResult?.evaluation?.is_correct;
  const conceptNotes = submissionResult?.evaluation?.concept_notes;
  const topicNotes = question?.concept_notes;

  return (
    <div className="max-w-4xl mx-auto space-y-6">
      {/* Top bar */}
      <div className="flex flex-wrap items-center justify-between gap-4">
        <button
          onClick={onBack}
          className="flex items-center gap-2 text-slate-500 hover:text-slate-900 font-bold transition"
        >
          <ArrowLeft size={18} /> BACK TO JOURNEY
        </button>

        <div className="flex items-center gap-2">
          <select
            value={questionType}
            onChange={(e) => {
              const newType = e.target.value;
              setQuestionType(newType);
              // Force a fresh question with the new type — pass concept_id explicitly
              loadNextQuestion(newType, activeStep?.concept_id);
            }}
            className="bg-white border border-slate-200 rounded-xl px-3 py-2 text-xs font-bold text-slate-700"
          >
            <option value="">Adaptive Format</option>
            <option value="open_ended">Open-Ended Recall</option>
            <option value="multiple_choice">Multiple Choice</option>
          </select>
          <button
            onClick={() => loadNextQuestion(questionType, activeStep?.concept_id)}
            disabled={loadingQuestion}
            className="bg-white border border-slate-200 hover:border-emerald-500 text-slate-700 px-4 py-2 rounded-xl text-xs font-bold transition disabled:opacity-50"
          >
            {loadingQuestion ? 'Generating…' : 'New Question'}
          </button>
        </div>
      </div>

      {error && (
        <div className="bg-red-50 border border-red-200 text-red-700 p-4 rounded-2xl text-sm font-semibold">
          {error}
        </div>
      )}

      {/* ── TOPIC NOTES: Show BEFORE questions ───────────────────────────────── */}
      {topicNotes && !hasStartedQuestions && (
        <div className="bg-gradient-to-br from-emerald-50 to-teal-50 rounded-[2rem] border-2 border-emerald-200 shadow-lg overflow-hidden">
          <div className="p-8 lg:p-10">
            <div className="flex items-center gap-3 mb-4">
              <div className="w-12 h-12 rounded-2xl bg-emerald-600 flex items-center justify-center">
                <BookOpen size={24} className="text-white" />
              </div>
              <div>
                <h2 className="text-xl font-black text-slate-800">
                  {question?.concept_title || activeStep?.concept_title || 'Topic'} Overview
                </h2>
                <p className="text-xs text-slate-500 font-medium">Read these notes before starting practice</p>
              </div>
            </div>
            
            <div className="bg-white/80 rounded-2xl p-6 border border-emerald-100 mb-6">
              <div className="text-sm text-slate-700 leading-relaxed whitespace-pre-line">
                {topicNotes}
              </div>
            </div>

            <div className="flex items-center justify-between">
              <div className="text-xs text-slate-500 font-medium">
                <span className="text-emerald-600 font-bold">{question?.questions_remaining + 1 || 5} questions</span> available for this topic
              </div>
              <button
                onClick={handleStartQuestions}
                className="bg-emerald-600 hover:bg-emerald-700 text-white px-6 py-3 rounded-2xl font-black text-sm flex items-center gap-2 transition shadow-lg"
              >
                START PRACTICE QUESTIONS <ArrowRight size={18} />
              </button>
            </div>
          </div>
        </div>
      )}

      {/* ── QUESTIONS SECTION: Show after topic notes ─────────────────────────── */}
      {(hasStartedQuestions || !topicNotes) && (
        <>
          {/* Low-confidence notice */}
          {confidence < LOW_CONFIDENCE_THRESHOLD && !submissionResult && (
            <div className="bg-amber-50 border border-amber-200 px-5 py-3 rounded-2xl text-xs font-semibold text-amber-800 flex items-center gap-2">
              <Lightbulb size={14} />
              Confidence below 50% — additional information will be shown after you submit.
            </div>
          )}

          {/* Collapsible RAG Reference */}
          {question?.study_context?.length > 0 && (
            <div className="bg-white rounded-2xl border border-slate-200 overflow-hidden">
              <button
                onClick={() => setShowStudyBrief(!showStudyBrief)}
                className="w-full px-6 py-4 flex items-center justify-between text-sm font-bold text-slate-700 hover:bg-slate-50"
              >
                <span className="flex items-center gap-2">
                  <BookOpen size={16} className="text-emerald-600" />
                  Optional Concept Reference (Try active recall before opening!)
                </span>
                {showStudyBrief ? <ChevronUp size={16} /> : <ChevronDown size={16} />}
              </button>
              {showStudyBrief && (
                <div className="px-6 pb-5 pt-2 border-t border-slate-100 space-y-3">
                  {question.study_context.map((chunk, i) => (
                    <div key={i} className="text-xs text-slate-600 bg-slate-50 p-3.5 rounded-xl whitespace-pre-line">
                      <div className="font-bold text-slate-400 mb-1">{chunk.source}</div>
                      {chunk.content}
                    </div>
                  ))}
                </div>
              )}
            </div>
          )}

          {/* Question Card */}
          <div className="bg-white rounded-[2rem] shadow-lg overflow-hidden border border-slate-200">
            <div className="bg-slate-900 p-8 lg:p-10 text-white relative">
              <Sparkles className="absolute top-6 right-6 text-emerald-500 opacity-20" size={64} />
              <div className="flex flex-wrap items-center gap-3 mb-3">
                <span className="text-xs font-black uppercase tracking-[0.25em] text-emerald-400">
                  Active Recall · {question?.concept_title || activeStep?.concept_title || 'Practice'}
                </span>
                {question && (
                  <span className="px-2.5 py-0.5 rounded-full text-[11px] font-bold bg-slate-800 text-slate-200 uppercase">
                    {question.difficulty} · {question.question_type.replace(/_/g, ' ')}
                  </span>
                )}
              </div>
              <h3 className="text-xl lg:text-2xl font-bold leading-snug">
                {loadingQuestion
                  ? 'Generating targeted active-recall prompt…'
                  : question?.prompt || 'Click New Question to begin.'}
              </h3>
              {question?.targeted_gap && (
                <p className="text-xs text-slate-400 mt-3">Targeted Focus: {question.targeted_gap}</p>
              )}
            </div>

            <form onSubmit={handleEvaluate} className="p-8 lg:p-10 space-y-6">
              {/* Answer input */}
              {question?.options && question.options.length > 0 ? (
                <div className="space-y-3">
                  {question.options.map((opt, idx) => (
                    <label
                      key={idx}
                      className={`flex items-start gap-3 p-4 rounded-2xl border-2 cursor-pointer transition ${
                        answer === opt
                          ? 'border-emerald-500 bg-emerald-50/50'
                          : 'border-slate-100 hover:border-slate-200 bg-slate-50/50'
                      }`}
                    >
                      <input
                        type="radio"
                        name="mcq_option"
                        value={opt}
                        checked={answer === opt}
                        onChange={(e) => setAnswer(e.target.value)}
                        className="mt-1 accent-emerald-600"
                      />
                      <span className="text-sm font-medium text-slate-800">{opt}</span>
                    </label>
                  ))}
                </div>
              ) : (
                <textarea
                  value={answer}
                  onChange={(e) => setAnswer(e.target.value)}
                  className="w-full h-40 p-6 bg-slate-50 border border-slate-200 rounded-2xl text-base text-slate-800 outline-none focus:ring-4 focus:ring-emerald-500/10 focus:border-emerald-500 placeholder:text-slate-400"
                  placeholder="Recall and explain in your own words…"
                />
              )}

              {/* Confidence slider + hint button */}
              <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 pt-2">
                <div className="flex items-center gap-3">
                  <label className="text-xs font-bold uppercase tracking-wider text-slate-500 whitespace-nowrap">
                    Confidence: {Math.round(confidence * 100)}%
                  </label>
                  <input
                    type="range"
                    min="0.1"
                    max="1.0"
                    step="0.1"
                    value={confidence}
                    onChange={(e) => setConfidence(parseFloat(e.target.value))}
                    className={`accent-emerald-600 ${confidence < LOW_CONFIDENCE_THRESHOLD ? 'accent-amber-500' : ''}`}
                  />
                </div>

                <button
                  type="button"
                  onClick={handleRequestHint}
                  disabled={hintLoading || !question || Boolean(isCorrect)}
                  className="px-4 py-2.5 rounded-xl bg-amber-50 border border-amber-200 text-amber-800 text-xs font-bold flex items-center gap-2 hover:bg-amber-100 transition disabled:opacity-50"
                >
                  <Lightbulb size={15} />
                  {hintLoading ? 'Checking…' : 'Request Nudge / Hint'}
                </button>
              </div>

              {/* Manual nudge output */}
              {nudge && (
                <div className="bg-amber-50 border border-amber-200 p-5 rounded-2xl space-y-2">
                  <div className="flex items-center justify-between text-xs font-black uppercase tracking-wider text-amber-800">
                    <span>SAGE Nudge (Level {nudge.hint_level})</span>
                    {nudge.trigger && (
                      <span className="px-2 py-0.5 rounded-full bg-amber-200/70">
                        {nudge.trigger.replace(/_/g, ' ')}
                      </span>
                    )}
                  </div>
                  <p className="text-sm font-semibold text-slate-800">{nudge.hint || nudge.message}</p>
                  {nudge.hint && (
                    <p className="text-xs text-amber-700">{nudge.message}</p>
                  )}
                </div>
              )}

              {/* ── STUCK MESSAGE: Link to chat when hints exhausted ───────────── */}
              {hintsExhausted && !isCorrect && (
                <div className="bg-blue-50 border border-blue-300 p-5 rounded-2xl space-y-3">
                  <div className="flex items-center gap-2 text-blue-800">
                    <MessageCircle size={18} />
                    <span className="font-black text-sm">Still stuck? Ask the Tutor!</span>
                  </div>
                  <p className="text-xs text-blue-700">
                    You've used all available hints. Our AI tutor can help you understand this concept better.
                  </p>
                  <button
                    type="button"
                    onClick={handleNavigateToChat}
                    className="w-full bg-blue-600 hover:bg-blue-700 text-white px-4 py-3 rounded-xl text-xs font-bold flex items-center justify-center gap-2 transition"
                  >
                    <MessageCircle size={16} />
                    CHAT WITH TUTOR ABOUT THIS QUESTION
                  </button>
                </div>
              )}

              {/* Submit button */}
              <button
                type="submit"
                disabled={submitting || !question || !answer.trim()}
                className="w-full bg-emerald-600 hover:bg-emerald-700 text-white font-black py-4 rounded-2xl flex items-center justify-center gap-3 transition shadow-md disabled:opacity-50"
              >
                {submitting ? 'EVALUATING…' : 'SUBMIT FOR EVALUATION'} <Send size={18} />
              </button>

              {/* ── Evaluation result ───────────────────────────────────────────── */}
              {submissionResult && (
                <div
                  className={`p-6 rounded-2xl border-2 space-y-4 ${
                    isCorrect ? 'bg-emerald-50 border-emerald-200' : 'bg-blue-50 border-blue-200'
                  }`}
                >
                  {/* Score row */}
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <div className="flex items-center gap-2 font-black uppercase text-sm text-slate-800">
                      {isCorrect ? (
                        <CheckCircle2 className="text-emerald-600" size={20} />
                      ) : (
                        <AlertCircle className="text-blue-600" size={20} />
                      )}
                      SAGE Evaluation · Score {submissionResult.evaluation.score_percent}%
                    </div>
                    <div className="text-xs font-bold text-slate-600">
                      Effective Mastery: {Math.round(submissionResult.evaluation.effective_mastery * 100)}%
                      {' '}(Target {Math.round(submissionResult.evaluation.target_mastery * 100)}%)
                    </div>
                  </div>

                  {/* Feedback */}
                  <p className="text-slate-800 text-sm font-medium">
                    {submissionResult.evaluation.feedback}
                  </p>

                  {/* Diagnostic block — wrong answers only */}
                  {!isCorrect && (
                    <div className="bg-white p-4 rounded-xl border border-blue-200 text-xs space-y-1">
                      <div className="font-bold text-blue-700 uppercase">
                        Diagnostic: {submissionResult.evaluation.error_type} ({submissionResult.evaluation.severity})
                      </div>
                      <div className="text-slate-600">Gap: {submissionResult.evaluation.knowledge_gap}</div>
                    </div>
                  )}

                  {/* Reference answer + adaptation */}
                  <div className="bg-white/90 p-4 rounded-xl border border-slate-200 text-xs text-slate-700 space-y-1">
                    <div>
                      <span className="font-bold">Reference Answer:</span>{' '}
                      {submissionResult.correct_answer}
                    </div>
                    <div>
                      <span className="font-bold">Adaptation:</span>{' '}
                      {submissionResult.independence_message}
                    </div>
                  </div>

                  {/* ── Concept Notes (always shown, collapsible) ───────────────── */}
                  {conceptNotes && (
                    <div className="bg-white rounded-xl border border-slate-200 overflow-hidden">
                      <button
                        type="button"
                        onClick={() => setShowNotes(!showNotes)}
                        className={`w-full px-4 py-3 flex items-center justify-between text-xs font-black uppercase tracking-wider transition ${
                          isCorrect
                            ? 'text-emerald-700 bg-emerald-50 hover:bg-emerald-100'
                            : 'text-blue-700 bg-blue-50 hover:bg-blue-100'
                        }`}
                      >
                        <span className="flex items-center gap-2">
                          <FileText size={13} />
                          {isCorrect ? 'Concept Reinforcement Notes' : 'Remediation Notes'}
                        </span>
                        {showNotes ? <ChevronUp size={14} /> : <ChevronDown size={14} />}
                      </button>
                      {showNotes && (
                        <div className="px-5 py-4 text-sm text-slate-700 leading-relaxed whitespace-pre-line border-t border-slate-100">
                          {conceptNotes}
                        </div>
                      )}
                    </div>
                  )}

                  {/* ── MORE INFORMATION: For low-confidence answers ─────────────── */}
                  {extraHint && confidence < LOW_CONFIDENCE_THRESHOLD && (
                    <div className="bg-indigo-50 border border-indigo-300 p-5 rounded-2xl space-y-2">
                      <div className="text-xs font-black uppercase tracking-wider text-indigo-800 flex items-center gap-2">
                        <Info size={14} /> More Information
                      </div>
                      <p className="text-sm text-slate-700 leading-relaxed">
                        {extraHint.hint || extraHint.message}
                      </p>
                      <p className="text-xs text-indigo-600 italic">
                        Since you indicated lower confidence, here's additional context to help strengthen your understanding.
                      </p>
                    </div>
                  )}

                  {/* Next question button */}
                  <div className="flex justify-end">
                    <button
                      type="button"
                      onClick={() => {
                        setHasStartedQuestions(true);
                        loadNextQuestion(questionType, activeStep?.concept_id);
                      }}
                      className="bg-slate-900 text-white px-5 py-2.5 rounded-xl text-xs font-bold flex items-center gap-2 hover:bg-emerald-600 transition"
                    >
                      {submissionResult.goal_completed ? 'Practice Retention Check' : 'Next Practice Question'}{' '}
                      <ArrowRight size={14} />
                    </button>
                  </div>
                </div>
              )}
            </form>
          </div>
        </>
      )}
    </div>
  );
}
