import React, { useState } from 'react';
import { Layout, BookOpen, Target, Award, LogOut, Settings } from 'lucide-react';
import DashboardOverview from './components/DashboardOverview';
import PracticeInterface from './components/PracticeInterface';

export default function App() {
  const [view, setView] = useState('dashboard');
  
  // Data structure integrated from SAGE Agents (Samhitha, Jetin, Vikhyath, etc.)
  const studentData = {
    name: "Tanushree",
    goal: "Master Binary Search Tree Deletion",
    mastery: 72,
    path: [
      { id: 1, name: "BST Concepts", status: "completed" },
      { id: 2, name: "Traversal Logic", status: "completed" },
      { id: 3, name: "Deletion Cases", status: "current" },
      { id: 4, name: "AVL Trees", status: "locked" }
    ],
    gaps: ["In-order Successor Identification", "Leaf node pointers"]
  };

  return (
    <div className="flex h-screen bg-slate-50 overflow-hidden">
      <aside className="w-64 bg-slate-900 text-white flex flex-col p-6 shadow-2xl">
        <div className="text-2xl font-bold text-emerald-400 mb-10 flex items-center gap-2 italic underline decoration-emerald-500/30">SAGE</div>
        <nav className="flex-1 space-y-4">
          <button onClick={() => setView('dashboard')} className={`w-full flex items-center gap-3 p-3 rounded-xl transition ${view === 'dashboard' ? 'bg-emerald-600 shadow-lg' : 'hover:bg-slate-800'}`}>
            <Layout size={20}/> Dashboard
          </button>
          <button onClick={() => setView('practice')} className={`w-full flex items-center gap-3 p-3 rounded-xl transition ${view === 'practice' ? 'bg-emerald-600 shadow-lg' : 'hover:bg-slate-800'}`}>
            <BookOpen size={20}/> Practice
          </button>
        </nav>
      </aside>
      
      <main className="flex-1 overflow-y-auto p-8 lg:p-12">
        {view === 'dashboard' ? <DashboardOverview data={studentData} onPractice={() => setView('practice')} /> : <PracticeInterface onBack={() => setView('dashboard')} />}
      </main>
    </div>
  );
}