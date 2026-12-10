import React, { useEffect, useState } from 'react';
import { Layout, BookOpen, BarChart3, MessageSquare, Cpu, LogOut } from 'lucide-react';
import { sageApi } from './api';
import LoginPage from './components/LoginPage';
import DashboardOverview from './components/DashboardOverview';
import PracticeInterface from './components/PracticeInterface';
import AnalyticsView from './components/AnalyticsView';
import ChatView from './components/ChatView';

export default function App() {
  // ── Auth ────────────────────────────────────────────────────────────────────
  const [user, setUser] = useState(() => {
    try {
      const stored = localStorage.getItem('sage_user');
      return stored ? JSON.parse(stored) : null;
    } catch {
      return null;
    }
  });

  const handleAuth = (u) => setUser(u);

  const handleLogout = () => {
    localStorage.removeItem('sage_user');
    setUser(null);
  };

  if (!user) return <LoginPage onAuth={handleAuth} />;

  return <AppShell user={user} onLogout={handleLogout} />;
}

// ── Main shell rendered only after login ──────────────────────────────────────
function AppShell({ user, onLogout }) {
  const { student_id: studentId, track } = user;

  const [view, setView] = useState('dashboard');
  const [dashboard, setDashboard] = useState(null);
  const [health, setHealth] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [chatPrefill, setChatPrefill] = useState(''); // Pre-filled prompt for chat from practice

  const refreshDashboard = async () => {
    setError('');
    try {
      const [dash, h] = await Promise.all([
        sageApi.getDashboard(studentId),
        sageApi.health(),
      ]);
      setDashboard(dash);
      setHealth(h);
    } catch (err) {
      setError(err.message || 'Unable to connect to SAGE backend.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    refreshDashboard();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [studentId]);

  const handleProviderChange = async (provider) => {
    try {
      await sageApi.setLlmProvider(provider);
      await refreshDashboard();
    } catch (err) {
      setError(err.message);
    }
  };

  // Navigate to chat with a pre-filled prompt
  const handleNavigateToChat = (prefill) => {
    setChatPrefill(prefill);
    setView('chat');
  };

  const navItems = [
    { id: 'dashboard', label: 'Dashboard', icon: Layout },
    { id: 'practice', label: 'Practice', icon: BookOpen },
    { id: 'analytics', label: 'Outcomes', icon: BarChart3 },
    { id: 'chat', label: 'Tutor Chat', icon: MessageSquare },
  ];

  return (
    <div className="flex flex-col md:flex-row min-h-screen bg-slate-50">
      {/* Sidebar */}
      <aside className="w-full md:w-72 bg-slate-900 text-white flex flex-col p-6 shadow-2xl shrink-0">
        <div className="flex items-center justify-between mb-2">
          <div className="text-2xl font-black text-emerald-400 tracking-tight italic">SAGE</div>
          <span className="text-[10px] font-bold uppercase tracking-widest bg-slate-800 px-2.5 py-1 rounded-full text-slate-300">
            Mastery AI
          </span>
        </div>

        {/* Logged-in user info */}
        <div className="mb-6 mt-4 bg-slate-800 rounded-2xl px-4 py-3 flex items-center justify-between">
          <div className="min-w-0">
            <p className="text-sm font-bold text-white truncate">{user.name}</p>
            <p className="text-[11px] text-slate-400 truncate">
              {track === 'dsa' ? 'DSA Track' : 'Python & ML Track'}
            </p>
          </div>
          <button
            onClick={onLogout}
            title="Sign out"
            className="text-slate-400 hover:text-red-400 transition shrink-0 ml-2"
          >
            <LogOut size={16} />
          </button>
        </div>

        <nav className="flex-1 space-y-2">
          {navItems.map((item) => {
            const Icon = item.icon;
            const active = view === item.id;
            return (
              <button
                key={item.id}
                onClick={() => setView(item.id)}
                className={`w-full flex items-center gap-3 p-3.5 rounded-xl font-semibold text-sm transition ${
                  active ? 'bg-emerald-600 shadow-lg text-white' : 'text-slate-300 hover:bg-slate-800'
                }`}
              >
                <Icon size={18} /> {item.label}
              </button>
            );
          })}
        </nav>

        {/* LLM provider selector */}
        <div className="mt-6 pt-5 border-t border-slate-800 space-y-2">
          <div className="flex items-center gap-2 text-[11px] font-bold uppercase tracking-wider text-slate-400">
            <Cpu size={13} className="text-emerald-400" /> LLM Backend
          </div>
          <select
            value={health?.llm_provider || 'auto'}
            onChange={(e) => handleProviderChange(e.target.value)}
            className="w-full bg-slate-800 border border-slate-700 rounded-xl px-3 py-2 text-xs font-semibold text-slate-200"
          >
            <option value="auto">Auto</option>
            <option value="gemini">Gemini ({health?.has_gemini_key ? '✓ Key Set' : 'Mock Fallback'})</option>
            <option value="openai">OpenAI ({health?.has_openai_key ? '✓ Key Set' : 'Mock Fallback'})</option>
            <option value="mock">Offline Mock</option>
          </select>
          <p className="text-[11px] text-slate-500">
            RAG: {health?.rag_backend || '—'} · {health?.indexed_chunks || 0} chunks
          </p>
        </div>
      </aside>

      {/* Main content */}
      <main className="flex-1 overflow-y-auto p-6 lg:p-10">
        {error && (
          <div className="max-w-6xl mx-auto mb-6 bg-red-50 border border-red-200 text-red-700 p-4 rounded-2xl text-sm font-semibold">
            {error}
          </div>
        )}

        {loading || !dashboard ? (
          <div className="max-w-6xl mx-auto py-20 text-center text-slate-400 font-semibold">
            Loading your learning environment…
          </div>
        ) : view === 'dashboard' ? (
          <DashboardOverview
            dashboard={dashboard}
            track={track}
            onPractice={() => setView('practice')}
          />
        ) : view === 'practice' ? (
          <PracticeInterface
            studentId={studentId}
            activeStep={dashboard.active_step}
            onBack={() => setView('dashboard')}
            onStateUpdated={refreshDashboard}
            onNavigateToChat={handleNavigateToChat}
          />
        ) : view === 'analytics' ? (
          <AnalyticsView analytics={dashboard.analytics} />
        ) : (
          <ChatView studentId={studentId} initialPrompt={chatPrefill} />
        )}
      </main>
    </div>
  );
}
