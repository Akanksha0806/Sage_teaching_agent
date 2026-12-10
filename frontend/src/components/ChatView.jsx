import React, { useEffect, useState } from 'react';
import { Send, MessageSquare, Sparkles } from 'lucide-react';
import { sageApi } from '../api';

export default function ChatView({ studentId, initialPrompt = '' }) {
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState(initialPrompt);
  const [sending, setSending] = useState(false);

  // Handle initial prompt when navigating from practice
  useEffect(() => {
    if (initialPrompt) {
      setInput(initialPrompt);
    }
  }, [initialPrompt]);

  useEffect(() => {
    sageApi
      .getChatHistory(studentId)
      .then((res) => setMessages(res.history || []))
      .catch(() => setMessages([]));
  }, [studentId]);

  const handleSend = async (e) => {
    e.preventDefault();
    if (!input.trim() || sending) return;
    const text = input.trim();
    setInput('');
    setSending(true);
    try {
      const res = await sageApi.chat(studentId, text);
      setMessages(res.history || []);
    } finally {
      setSending(false);
    }
  };

  return (
    <div className="max-w-4xl mx-auto bg-white rounded-[2rem] border border-slate-200 shadow-sm flex flex-col h-[78vh] overflow-hidden">
      <div className="bg-slate-900 text-white px-8 py-5 flex items-center justify-between">
        <div className="flex items-center gap-3">
          <MessageSquare className="text-emerald-400" size={22} />
          <div>
            <h2 className="font-black text-lg">SAGE Guided Tutor Chat</h2>
            <p className="text-xs text-slate-400">
              Routes across Context, Diagnostic, RAG, Nudge &amp; Analytics agents without spoon-feeding.
            </p>
          </div>
        </div>
        <Sparkles className="text-emerald-400 opacity-50" size={20} />
      </div>

      <div className="flex-1 overflow-y-auto p-6 space-y-4 bg-slate-50">
        {messages.length === 0 && (
          <div className="text-center text-slate-400 text-sm py-12">
            Ask SAGE to explain a concept, diagnose a mistake, give you a nudge, or review your analytics.
          </div>
        )}
        {messages.map((msg, i) => (
          <div
            key={i}
            className={`flex flex-col ${msg.role === 'user' ? 'items-end' : 'items-start'}`}
          >
            <div
              className={`max-w-xl px-5 py-3.5 rounded-2xl text-sm whitespace-pre-line ${
                msg.role === 'user'
                  ? 'bg-emerald-600 text-white'
                  : 'bg-white border border-slate-200 text-slate-800 shadow-sm'
              }`}
            >
              {msg.route && (
                <div className="text-[10px] font-black uppercase tracking-wider text-emerald-600 mb-1">
                  Routed → {msg.route}
                </div>
              )}
              {msg.message}
              {msg.sources && msg.sources.length > 0 && (
                <div className="text-[11px] text-slate-400 mt-2">
                  Sources: {msg.sources.join(', ')}
                </div>
              )}
            </div>
          </div>
        ))}
      </div>

      <form onSubmit={handleSend} className="p-4 bg-white border-t border-slate-200 flex gap-3">
        <input
          type="text"
          value={input}
          onChange={(e) => setInput(e.target.value)}
          placeholder="Ask about your current concept, request notes, or check mastery..."
          className="flex-1 px-4 py-3 rounded-xl bg-slate-50 border border-slate-200 text-sm outline-none focus:border-emerald-500"
        />
        <button
          type="submit"
          disabled={sending || !input.trim()}
          className="bg-slate-900 hover:bg-emerald-600 text-white px-6 py-3 rounded-xl font-bold text-sm flex items-center gap-2 transition disabled:opacity-50"
        >
          {sending ? '...' : 'Send'} <Send size={15} />
        </button>
      </form>
    </div>
  );
}

