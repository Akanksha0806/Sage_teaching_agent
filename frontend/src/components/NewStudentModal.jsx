import React, { useState } from 'react';
import { X, UserPlus } from 'lucide-react';

export default function NewStudentModal({ onClose, onCreate }) {
  const [name, setName] = useState('');
  const [track, setTrack] = useState('dsa');
  const [learningStyle, setLearningStyle] = useState('VISUAL');
  const [background, setBackground] = useState('Beginner');
  const [saving, setSaving] = useState(false);

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!name.trim()) return;
    setSaving(true);
    const isDsa = track === 'dsa';
    try {
      await onCreate({
        name: name.trim(),
        background_experience: background,
        learning_style: learningStyle,
        learning_goals: [
          isDsa ? 'Master Binary Search Tree Deletion' : 'Master Python & Supervised Machine Learning',
        ],
        target_concepts: isDsa
          ? ['arrays_and_complexity', 'binary_search', 'binary_search_trees', 'bst_deletion', 'avl_balanced_trees']
          : ['python_basics', 'math_linear_algebra', 'data_manipulation_numpy_pandas', 'supervised_learning_foundations'],
      });
      onClose();
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 bg-slate-900/50 flex items-center justify-center p-4">
      <div className="bg-white rounded-3xl max-w-md w-full p-7 shadow-2xl space-y-5">
        <div className="flex items-center justify-between">
          <h3 className="text-lg font-black text-slate-800 flex items-center gap-2">
            <UserPlus size={20} className="text-emerald-600" /> Create Learner Profile
          </h3>
          <button onClick={onClose} className="text-slate-400 hover:text-slate-700">
            <X size={20} />
          </button>
        </div>

        <form onSubmit={handleSubmit} className="space-y-4">
          <div>
            <label className="block text-xs font-bold uppercase text-slate-500 mb-1">Student Name</label>
            <input
              required
              value={name}
              onChange={(e) => setName(e.target.value)}
              placeholder="e.g. Ananya"
              className="w-full px-4 py-2.5 rounded-xl border border-slate-200 text-sm outline-none focus:border-emerald-500"
            />
          </div>

          <div>
            <label className="block text-xs font-bold uppercase text-slate-500 mb-1">Starting Track</label>
            <select
              value={track}
              onChange={(e) => setTrack(e.target.value)}
              className="w-full px-4 py-2.5 rounded-xl border border-slate-200 text-sm"
            >
              <option value="dsa">DSA: Binary Search &amp; Trees</option>
              <option value="ml">Python &amp; Machine Learning</option>
            </select>
          </div>

          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="block text-xs font-bold uppercase text-slate-500 mb-1">Background</label>
              <select
                value={background}
                onChange={(e) => setBackground(e.target.value)}
                className="w-full px-3 py-2.5 rounded-xl border border-slate-200 text-sm"
              >
                <option value="Beginner">Beginner</option>
                <option value="Intermediate">Intermediate</option>
                <option value="Advanced">Advanced</option>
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

          <button
            type="submit"
            disabled={saving}
            className="w-full bg-emerald-600 hover:bg-emerald-700 text-white font-bold py-3 rounded-xl text-sm transition disabled:opacity-50"
          >
            {saving ? 'Creating...' : 'Create & Generate Learning Plan'}
          </button>
        </form>
      </div>
    </div>
  );
}

