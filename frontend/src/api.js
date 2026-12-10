const API_BASE = '/api';

async function request(path, options = {}) {
  const res = await fetch(`${API_BASE}${path}`, {
    headers: { 'Content-Type': 'application/json', ...(options.headers || {}) },
    ...options,
  });
  if (!res.ok) {
    let detail = `Request failed (${res.status})`;
    try {
      const err = await res.json();
      if (err?.detail) detail = err.detail;
    } catch (_) {
      // ignore non-JSON error
    }
    throw new Error(detail);
  }
  return res.json();
}

export const sageApi = {
  health: () => request('/health'),
  setLlmProvider: (provider, model = null) =>
    request('/config/llm', {
      method: 'POST',
      body: JSON.stringify({ provider, model }),
    }),
  register: (payload) =>
    request('/auth/register', {
      method: 'POST',
      body: JSON.stringify(payload),
    }),
  login: (payload) =>
    request('/auth/login', {
      method: 'POST',
      body: JSON.stringify(payload),
    }),
  getConcepts: () => request('/concepts'),
  listStudents: () => request('/students'),
  upsertStudent: (payload) =>
    request('/students', {
      method: 'POST',
      body: JSON.stringify(payload),
    }),
  getDashboard: (studentId) => request(`/students/${encodeURIComponent(studentId)}/dashboard`),
  startSession: (studentId, targetConcepts, goal = null) =>
    request('/session/start', {
      method: 'POST',
      body: JSON.stringify({
        student_id: studentId,
        target_concepts: targetConcepts,
        goal,
        force_regenerate: true,
      }),
    }),
  nextQuestion: (studentId, conceptId = null, questionType = null) =>
    request('/practice/next', {
      method: 'POST',
      body: JSON.stringify({
        student_id: studentId,
        concept_id: conceptId,
        question_type: questionType,
      }),
    }),
  requestHint: (studentId, problemId) =>
    request('/practice/hint', {
      method: 'POST',
      body: JSON.stringify({ student_id: studentId, problem_id: problemId }),
    }),
  submitAnswer: (studentId, problemId, userAnswer, confidenceSelfRating = 0.8, completionTimeSeconds = 60) =>
    request('/practice/submit', {
      method: 'POST',
      body: JSON.stringify({
        student_id: studentId,
        problem_id: problemId,
        user_answer: userAnswer,
        confidence_self_rating: confidenceSelfRating,
        completion_time_seconds: completionTimeSeconds,
      }),
    }),
  chat: (studentId, message) =>
    request('/chat', {
      method: 'POST',
      body: JSON.stringify({ student_id: studentId, message }),
    }),
  getChatHistory: (studentId) => request(`/chat/${encodeURIComponent(studentId)}`),
  getAnalytics: (studentId) => request(`/analytics/${encodeURIComponent(studentId)}`),
};

