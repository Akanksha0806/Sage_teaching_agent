import React, { useState } from 'react';
import { ArrowLeft, Send, Sparkles, AlertCircle } from 'lucide-react';

export default function PracticeInterface({ onBack }) {
  const [answer, setAnswer] = useState('');
  const [feedback, setFeedback] = useState(null);

  const handleEvaluate = () => {
    // SAGE Evaluation Loop Mock (Vikhyath + Aniketh)
    setFeedback({
      message: "Great start! You identified the simple leaf-node case.",
      hint: "But wait—what happens to the parent node's pointer if the child has its own left subtree?",
      nudge: "SAGE Hint: Think about 'Successor Re-linking'."
    });
  };

  return (
    <div className="max-w-4xl mx-auto animate-in slide-in-from-right duration-500">
      <button onClick={onBack} className="flex items-center gap-2 text-slate-400 hover:text-slate-800 font-bold mb-8 transition">
        <ArrowLeft size={18}/> BACK TO JOURNEY
      </button>

      <div className="bg-white rounded-[3rem] shadow-2xl overflow-hidden border border-slate-100">
        <div className="bg-slate-900 p-12 text-white relative">
          <Sparkles className="absolute top-8 right-8 text-emerald-500 opacity-20" size={80}/>
          <h2 className="text-xs font-black uppercase tracking-[0.4em] text-emerald-400 mb-4">Practice Session</h2>
          <h3 className="text-3xl font-black leading-tight">In Binary Search Tree deletion, how do you handle a node with two children?</h3>
        </div>

        <div className="p-12 space-y-8">
          <textarea 
            value={answer}
            onChange={(e) => setAnswer(e.target.value)}
            className="w-full h-48 p-8 bg-slate-50 border-none rounded-3xl text-xl text-slate-700 outline-none focus:ring-4 focus:ring-emerald-500/10 placeholder:text-slate-300"
            placeholder="Type your explanation here..."
          />
          <button onClick={handleEvaluate} className="w-full bg-emerald-600 hover:bg-emerald-700 text-white font-black py-5 rounded-2xl flex items-center justify-center gap-4 transition shadow-lg shadow-emerald-200">
            SUBMIT FOR EVALUATION <Send size={20}/>
          </button>

          {feedback && (
            <div className="bg-blue-50 border-2 border-blue-100 p-8 rounded-[2rem] space-y-4 animate-in zoom-in duration-300">
              <div className="flex items-center gap-3 text-blue-600 font-black tracking-tight uppercase text-sm">
                <AlertCircle size={20}/> SAGE Feedback
              </div>
              <p className="text-slate-800 text-lg font-medium italic">"{feedback.message}"</p>
              <div className="bg-white p-4 rounded-xl border border-blue-200 text-blue-500 font-bold text-sm italic">
                {feedback.nudge}
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}