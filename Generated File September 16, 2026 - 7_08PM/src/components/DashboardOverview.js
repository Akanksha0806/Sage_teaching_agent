import React from 'react';
import { Target, Award, AlertCircle, CheckCircle, Play } from 'lucide-react';

export default function DashboardOverview({ data, onPractice }) {
  return (
    <div className="max-w-6xl mx-auto space-y-10 animate-in fade-in duration-500">
      <header className="flex justify-between items-center">
        <div>
          <h1 className="text-4xl font-black text-slate-800 tracking-tight">Your Progress</h1>
          <p className="text-slate-500 mt-2">Currently learning: <span className="font-bold text-emerald-600">{data.goal}</span></p>
        </div>
        <div className="bg-white p-6 rounded-3xl shadow-xl border border-slate-100 flex flex-col items-center">
          <span className="text-3xl font-black text-slate-800">{data.mastery}%</span>
          <span className="text-[10px] font-bold uppercase tracking-widest text-slate-400">Mastery Index</span>
        </div>
      </header>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
        <section className="lg:col-span-2 bg-white p-10 rounded-[3rem] shadow-sm border border-slate-100">
          <h2 className="text-xl font-extrabold mb-8 flex items-center gap-3 text-slate-800 italic">
            <Target className="text-emerald-500" /> Learning Roadmap
          </h2>
          <div className="space-y-6">
            {data.path.map((step) => (
              <div key={step.id} className="flex items-center gap-6 p-4 rounded-2xl transition hover:bg-slate-50">
                <div className={`w-10 h-10 rounded-full flex items-center justify-center font-bold ${
                  step.status === 'completed' ? 'bg-emerald-100 text-emerald-600' : step.status === 'current' ? 'bg-emerald-600 text-white animate-pulse' : 'bg-slate-100 text-slate-400'
                }`}>
                  {step.status === 'completed' ? <CheckCircle size={20}/> : step.id}
                </div>
                <div className="flex-1">
                  <h3 className={`font-bold ${step.status === 'locked' ? 'text-slate-300' : 'text-slate-700 font-black'}`}>{step.name}</h3>
                  <p className="text-xs text-slate-400 font-medium uppercase tracking-tighter">{step.status}</p>
                </div>
                {step.status === 'current' && (
                  <button onClick={onPractice} className="bg-slate-900 text-white px-6 py-2 rounded-full text-xs font-bold flex items-center gap-2 hover:bg-emerald-600 transition">
                    RESUME <Play size={12}/>
                  </button>
                )}
              </div>
            ))}
          </div>
        </section>

        <section className="space-y-8">
          <div className="bg-red-50 p-8 rounded-[2.5rem] border border-red-100">
            <h3 className="text-red-800 font-black mb-4 flex items-center gap-2 tracking-tight">
              <AlertCircle size={20}/> Diagnostic Gaps
            </h3>
            <div className="space-y-3">
              {data.gaps.map((gap, i) => (
                <div key={i} className="bg-white p-4 rounded-2xl text-red-700 text-sm font-bold shadow-sm border border-red-200/50">
                  {gap}
                </div>
              ))}
            </div>
          </div>
          <div className="bg-slate-900 p-8 rounded-[2.5rem] text-white">
            <Award className="text-emerald-400 mb-4" size={40}/>
            <h3 className="text-xl font-bold mb-2">Next Milestone</h3>
            <p className="text-slate-400 text-sm italic">"Complete the 3rd practice session to unlock AVL Tree concepts."</p>
          </div>
        </section>
      </div>
    </div>
  );
}