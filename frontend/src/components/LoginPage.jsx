import React, { useState } from 'react';
import { sageApi } from '../api';
import { BookOpen, Eye, EyeOff } from 'lucide-react';

const TRACKS = [
  {
    id: 'dsa',
    label: 'DSA — Binary Search & Trees',
    description: 'Arrays, Binary Search, BSTs, AVL Trees',
  },
  {
    id: 'ml',
    label: 'Python & Machine Learning',
    description: 'Python, Linear Algebra, NumPy/Pandas, Supervised Learning',
  },
];

export default function LoginPage({ onAuth }) {
  const [mode, setMode] = useState('login'); // 'login' | 'signup'
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [name, setName] = useState('');
  const [track, setTrack] = useState('dsa');
  const [background, setBackground] = useState('Beginner');
  const [learningStyle, setLearningStyle] = useState('VISUAL');
  const [showPw, setShowPw] = useState(false);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');
    if (!email.trim() || !password.trim()) return;
    if (mode === 'signup' && !name.trim()) return;
    setLoading(true);
    try {
      let user;
      if (mode === 'signup') {
        user = await sageApi.register({
          name: name.trim(),
          email: email.trim(),
          password,
          track,
          background_experience: background,
          learning_style: learningStyle,
        });
      } else {
        user = await sageApi.login({ email: email.trim(), password });
      }
      // Persist session in localStorage
      localStorage.setItem('sage_user', JSON.stringify(user));
      onAuth(user);
    } catch (err) {
      setError(err.message || 'Something went wrong.');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen bg-gradient-to-br from-slate-900 via-slate-800 to-emerald-950 flex items-center justify-center p-4">
      <div className="w-full max-w-md">
        {/* Logo */}
        <div className="text-center mb-8">
          <div className="inline-flex items-center gap-3 mb-3">
            <BookOpen className="text-emerald-400" size={32} />
            <span className="text-4xl font-black text-white tracking-tight italic">SAGE</span>
          </div>
          <p className="text-slate-400 text-sm">Adaptive AI Mastery Learning</p>
        </div>

        <div className="bg-white rounded-3xl shadow-2xl overflow-hidden">
          {/* Tab switcher */}
          <div className="flex border-b border-slate-100">
            {['login', 'signup'].map((m) => (
              <button
                key={m}
                onClick={() => { setMode(m); setError(''); }}
                className={`flex-1 py-4 text-sm font-black uppercase tracking-wider transition ${
                  mode === m
                    ? 'text-emerald-600 border-b-2 border-emerald-500 bg-emerald-50/40'
                    : 'text-slate-400 hover:text-slate-600'
                }`}
              >
                {m === 'login' ? 'Sign In' : 'Create Account'}
              </button>
            ))}
          </div>

          <form onSubmit={handleSubmit} className="p-8 space-y-4">
            {mode === 'signup' && (
              <div>
                <label className="block text-xs font-bold uppercase text-slate-500 mb-1">Full Name</label>
                <input
                  required
                  value={name}
                  onChange={(e) => setName(e.target.value)}
                  placeholder="e.g. Ananya Sharma"
                  className="w-full px-4 py-3 rounded-xl border border-slate-200 text-sm outline-none focus:border-emerald-500 focus:ring-2 focus:ring-emerald-100"
                />
              </div>
            )}

            <div>
              <label className="block text-xs font-bold uppercase text-slate-500 mb-1">Email</label>
              <input
                required
                type="email"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="you@example.com"
                className="w-full px-4 py-3 rounded-xl border border-slate-200 text-sm outline-none focus:border-emerald-500 focus:ring-2 focus:ring-emerald-100"
              />
            </div>

            <div>
              <label className="block text-xs font-bold uppercase text-slate-500 mb-1">Password</label>
              <div className="relative">
                <input
                  required
                  type={showPw ? 'text' : 'password'}
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  placeholder="••••••••"
                  className="w-full px-4 py-3 pr-11 rounded-xl border border-slate-200 text-sm outline-none focus:border-emerald-500 focus:ring-2 focus:ring-emerald-100"
                />
                <button
                  type="button"
                  onClick={() => setShowPw(!showPw)}
                  className="absolute right-3 top-1/2 -translate-y-1/2 text-slate-400 hover:text-slate-600"
                >
                  {showPw ? <EyeOff size={16} /> : <Eye size={16} />}
                </button>
              </div>
            </div>

            {mode === 'signup' && (
              <>
                {/* Learning Track */}
                <div>
                  <label className="block text-xs font-bold uppercase text-slate-500 mb-2">Learning Track</label>
                  <div className="grid grid-cols-1 gap-2">
                    {TRACKS.map((t) => (
                      <label
                        key={t.id}
                        className={`flex items-start gap-3 p-3.5 rounded-xl border-2 cursor-pointer transition ${
                          track === t.id
                            ? 'border-emerald-500 bg-emerald-50'
                            : 'border-slate-200 hover:border-slate-300'
                        }`}
                      >
                        <input
                          type="radio"
                          name="track"
                          value={t.id}
                          checked={track === t.id}
                          onChange={() => setTrack(t.id)}
                          className="mt-0.5 accent-emerald-600"
                        />
                        <div>
                          <div className="text-sm font-bold text-slate-800">{t.label}</div>
                          <div className="text-xs text-slate-500 mt-0.5">{t.description}</div>
                        </div>
                      </label>
                    ))}
                  </div>
                </div>

                <div className="grid grid-cols-2 gap-3">
                  <div>
                    <label className="block text-xs font-bold uppercase text-slate-500 mb-1">Background</label>
                    <select
                      value={background}
                      onChange={(e) => setBackground(e.target.value)}
                      className="w-full px-3 py-2.5 rounded-xl border border-slate-200 text-sm"
                    >
                      <option>Beginner</option>
                      <option>Intermediate</option>
                      <option>Advanced</option>
                    </select>
                  </div>
                  <div>
                    <label className="block text-xs font-bold uppercase text-slate-500 mb-1">Learning Style</label>
                    <select
                      value={learningStyle}
                      onChange={(e) => setLearningStyle(e.target.value)}
                      className="w-full px-3 py-2.5 rounded-xl border border-slate-200 text-sm"
                    >
                      <option value="VISUAL">Visual</option>
                      <option value="HANDS_ON">Hands-On</option>
                      <option value="SOCRATIC">Socratic</option>
                      <option value="DIRECT">Direct</option>
                    </select>
                  </div>
                </div>
              </>
            )}

            {error && (
              <div className="bg-red-50 border border-red-200 text-red-700 px-4 py-3 rounded-xl text-sm font-semibold">
                {error}
              </div>
            )}

            <button
              type="submit"
              disabled={loading}
              className="w-full bg-emerald-600 hover:bg-emerald-700 disabled:opacity-50 text-white font-black py-3.5 rounded-xl text-sm transition mt-2"
            >
              {loading
                ? mode === 'signup' ? 'Creating account...' : 'Signing in...'
                : mode === 'signup' ? 'Create Account & Start Learning' : 'Sign In'}
            </button>
          </form>
        </div>

        <p className="text-center text-slate-500 text-xs mt-6">
          SAGE adapts to your pace. No streaks, no vanity metrics — only real mastery.
        </p>
      </div>
    </div>
  );
}
