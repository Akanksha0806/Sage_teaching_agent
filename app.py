"""
Web Visualization Dashboard & REST API Server for Strategy & Curriculum Planning Agent.
Provides an interactive interface to configure learner profiles, visualize concept DAGs,
generate adaptive learning paths, simulate student performance feedback, and export JSON contracts.
"""

import json
from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import parse_qs, urlparse
from typing import Dict, Any

from .agent import StrategyCurriculumAgent
from .models import LearnerProfile, DiagnosticResult, LearningStyle, PacePreference
from .test_scenarios import TestCurriculumPlanningAgent

AGENT = StrategyCurriculumAgent()

HTML_TEMPLATE = """<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Strategy & Curriculum Planning Agent — Jetin</title>
    <link href="https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&family=JetBrains+Mono:wght@400;500;600&display=swap" rel="stylesheet">
    <style>
        :root {
            --bg-dark: #0b0f19;
            --bg-card: #131b2e;
            --bg-card-hover: #1a243d;
            --border-color: #23314d;
            --primary: #6366f1;
            --primary-gradient: linear-gradient(135deg, #6366f1 0%, #a855f7 100%);
            --accent-teal: #14b8a6;
            --accent-amber: #f59e0b;
            --accent-rose: #f43f5e;
            --accent-blue: #3b82f6;
            --text-main: #f8fafc;
            --text-muted: #94a3b8;
            --text-dim: #64748b;
        }

        * {
            box-sizing: border-box;
            margin: 0;
            padding: 0;
            font-family: 'Plus Jakarta Sans', sans-serif;
        }

        body {
            background-color: var(--bg-dark);
            color: var(--text-main);
            line-height: 1.5;
            min-height: 100vh;
            display: flex;
            flex-direction: column;
        }

        header {
            background: rgba(19, 27, 46, 0.8);
            backdrop-filter: blur(12px);
            border-bottom: 1px solid var(--border-color);
            padding: 1rem 2rem;
            position: sticky;
            top: 0;
            z-index: 100;
            display: flex;
            justify-content: space-between;
            align-items: center;
        }

        .logo-group {
            display: flex;
            align-items: center;
            gap: 0.75rem;
        }

        .logo-icon {
            width: 38px;
            height: 38px;
            background: var(--primary-gradient);
            border-radius: 10px;
            display: flex;
            align-items: center;
            justify-content: center;
            font-size: 1.25rem;
            box-shadow: 0 4px 12px rgba(99, 102, 241, 0.3);
        }

        .logo-text h1 {
            font-size: 1.15rem;
            font-weight: 700;
            letter-spacing: -0.02em;
        }

        .logo-text p {
            font-size: 0.75rem;
            color: var(--text-muted);
        }

        .badge {
            background: rgba(99, 102, 241, 0.15);
            color: #818cf8;
            border: 1px solid rgba(99, 102, 241, 0.3);
            padding: 0.35rem 0.75rem;
            border-radius: 20px;
            font-size: 0.75rem;
            font-weight: 600;
            display: inline-flex;
            align-items: center;
            gap: 0.4rem;
        }

        .badge-dot {
            width: 6px;
            height: 6px;
            background-color: #34d399;
            border-radius: 50%;
            box-shadow: 0 0 8px #34d399;
        }

        main {
            flex: 1;
            padding: 2rem;
            max-width: 1600px;
            margin: 0 auto;
            width: 100%;
            display: grid;
            grid-template-columns: 400px 1fr;
            gap: 2rem;
        }

        @media (max-width: 1200px) {
            main {
                grid-template-columns: 1fr;
            }
        }

        .panel {
            background: var(--bg-card);
            border: 1px solid var(--border-color);
            border-radius: 16px;
            padding: 1.5rem;
            display: flex;
            flex-direction: column;
            gap: 1.25rem;
            box-shadow: 0 10px 30px rgba(0, 0, 0, 0.2);
        }

        .panel-header {
            display: flex;
            justify-content: space-between;
            align-items: center;
            padding-bottom: 0.75rem;
            border-bottom: 1px solid var(--border-color);
        }

        .panel-title {
            font-size: 1rem;
            font-weight: 700;
            display: flex;
            align-items: center;
            gap: 0.5rem;
            color: var(--text-main);
        }

        .form-group {
            display: flex;
            flex-direction: column;
            gap: 0.5rem;
        }

        label {
            font-size: 0.8rem;
            font-weight: 600;
            color: var(--text-muted);
            text-transform: uppercase;
            letter-spacing: 0.05em;
        }

        input, select, textarea {
            background: #0b0f19;
            border: 1px solid var(--border-color);
            border-radius: 8px;
            padding: 0.75rem 1rem;
            color: var(--text-main);
            font-size: 0.9rem;
            outline: none;
            transition: border-color 0.2s;
        }

        input:focus, select:focus, textarea:focus {
            border-color: var(--primary);
        }

        .btn {
            background: var(--primary-gradient);
            color: white;
            border: none;
            border-radius: 10px;
            padding: 0.85rem 1.25rem;
            font-weight: 600;
            font-size: 0.9rem;
            cursor: pointer;
            transition: all 0.2s;
            display: flex;
            align-items: center;
            justify-content: center;
            gap: 0.5rem;
            box-shadow: 0 4px 14px rgba(99, 102, 241, 0.3);
        }

        .btn:hover {
            transform: translateY(-2px);
            box-shadow: 0 6px 20px rgba(99, 102, 241, 0.4);
        }

        .btn-secondary {
            background: rgba(255, 255, 255, 0.05);
            border: 1px solid var(--border-color);
            box-shadow: none;
            color: var(--text-main);
        }

        .btn-secondary:hover {
            background: rgba(255, 255, 255, 0.1);
            box-shadow: none;
        }

        .persona-presets {
            display: grid;
            grid-template-columns: 1fr 1fr;
            gap: 0.5rem;
        }

        .preset-chip {
            background: #0b0f19;
            border: 1px solid var(--border-color);
            padding: 0.5rem 0.75rem;
            border-radius: 8px;
            font-size: 0.75rem;
            font-weight: 600;
            color: var(--text-muted);
            cursor: pointer;
            transition: all 0.2s;
            text-align: center;
        }

        .preset-chip:hover, .preset-chip.active {
            border-color: var(--primary);
            color: var(--text-main);
            background: rgba(99, 102, 241, 0.1);
        }

        .dag-container {
            background: #080b13;
            border: 1px solid var(--border-color);
            border-radius: 12px;
            padding: 1.25rem;
            display: flex;
            flex-direction: column;
            gap: 1rem;
        }

        .dag-grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
            gap: 1rem;
        }

        .dag-card {
            background: var(--bg-card);
            border: 1px solid var(--border-color);
            border-radius: 10px;
            padding: 1rem;
            position: relative;
            transition: all 0.2s;
        }

        .dag-card.core {
            border-left: 4px solid var(--accent-amber);
        }

        .dag-card-header {
            display: flex;
            justify-content: space-between;
            align-items: flex-start;
            margin-bottom: 0.5rem;
        }

        .dag-card-title {
            font-size: 0.85rem;
            font-weight: 700;
            color: var(--text-main);
        }

        .dag-prereqs {
            font-size: 0.7rem;
            color: var(--text-dim);
            margin-top: 0.5rem;
        }

        .timeline {
            display: flex;
            flex-direction: column;
            gap: 1rem;
            margin-top: 0.5rem;
        }

        .step-card {
            background: var(--bg-card);
            border: 1px solid var(--border-color);
            border-radius: 12px;
            padding: 1.25rem;
            display: grid;
            grid-template-columns: 50px 1fr auto;
            gap: 1.25rem;
            align-items: center;
            transition: all 0.2s;
            position: relative;
        }

        .step-card.active {
            border-color: var(--primary);
            box-shadow: 0 0 20px rgba(99, 102, 241, 0.2);
            background: linear-gradient(135deg, rgba(19, 27, 46, 1) 0%, rgba(30, 41, 69, 1) 100%);
        }

        .step-card.mastered {
            border-color: rgba(20, 184, 166, 0.4);
            opacity: 0.85;
        }

        .step-card.remediate {
            border-color: rgba(245, 158, 11, 0.5);
            background: rgba(245, 158, 11, 0.05);
        }

        .step-card.review {
            border-color: rgba(244, 63, 94, 0.5);
            background: rgba(244, 63, 94, 0.05);
        }

        .step-number {
            width: 42px;
            height: 42px;
            background: #0b0f19;
            border: 1px solid var(--border-color);
            border-radius: 50%;
            display: flex;
            align-items: center;
            justify-content: center;
            font-weight: 700;
            font-size: 0.9rem;
            color: var(--text-muted);
        }

        .step-card.active .step-number {
            background: var(--primary-gradient);
            color: white;
            border: none;
        }

        .step-content {
            display: flex;
            flex-direction: column;
            gap: 0.35rem;
        }

        .step-title {
            font-size: 0.95rem;
            font-weight: 700;
            display: flex;
            align-items: center;
            gap: 0.6rem;
        }

        .step-strategy {
            font-size: 0.8rem;
            color: var(--text-muted);
        }

        .step-meta {
            display: flex;
            gap: 1rem;
            font-size: 0.75rem;
            color: var(--text-dim);
            margin-top: 0.25rem;
        }

        .status-tag {
            padding: 0.25rem 0.6rem;
            border-radius: 6px;
            font-size: 0.7rem;
            font-weight: 700;
            text-transform: uppercase;
        }

        .status-ready { background: rgba(59, 130, 246, 0.15); color: #60a5fa; }
        .status-mastered { background: rgba(20, 184, 166, 0.15); color: #2dd4bf; }
        .status-locked { background: rgba(100, 116, 139, 0.15); color: #94a3b8; }
        .status-remediate { background: rgba(245, 158, 11, 0.15); color: #fbbf24; }
        .status-review { background: rgba(244, 63, 94, 0.15); color: #f87171; }

        .feedback-box {
            background: #080b13;
            border: 1px solid var(--border-color);
            border-radius: 12px;
            padding: 1.25rem;
            display: flex;
            flex-direction: column;
            gap: 1rem;
        }

        .slider-group {
            display: flex;
            flex-direction: column;
            gap: 0.4rem;
        }

        .slider-header {
            display: flex;
            justify-content: space-between;
            font-size: 0.8rem;
            color: var(--text-muted);
        }

        .json-preview {
            background: #07090e;
            border: 1px solid var(--border-color);
            border-radius: 8px;
            padding: 1rem;
            font-family: 'JetBrains Mono', monospace;
            font-size: 0.75rem;
            color: #a5b4fc;
            max-height: 250px;
            overflow-y: auto;
        }
    </style>
</head>
<body>
    <header>
        <div class="logo-group">
            <div class="logo-icon">🗺️</div>
            <div class="logo-text">
                <h1>Strategy & Curriculum Planning Agent</h1>
                <p>Adaptive Learning Path Engine — Assignee: Jetin</p>
            </div>
        </div>
        <div class="badge">
            <div class="badge-dot"></div>
            DAG Engine Active
        </div>
    </header>

    <main>
        <!-- Left Column: Learner Profile & Diagnostics Form -->
        <div class="panel">
            <div class="panel-header">
                <div class="panel-title">👤 Learner Profile & Gaps</div>
            </div>

            <div class="form-group">
                <label>Presets</label>
                <div class="persona-presets">
                    <div class="preset-chip active" onclick="loadPersona('beginner')">Alice (Novice)</div>
                    <div class="preset-chip" onclick="loadPersona('pro')">Bob (Pro Engineer)</div>
                    <div class="preset-chip" onclick="loadPersona('struggling')">Charlie (Gaps)</div>
                    <div class="preset-chip" onclick="loadPersona('fasttrack')">Diana (Fast Track)</div>
                </div>
            </div>

            <div class="form-group">
                <label>Learner ID & Name</label>
                <input type="text" id="learnerName" value="Alice Beginner">
            </div>

            <div class="form-group">
                <label>Target Mastery Goal</label>
                <input type="text" id="targetGoal" value="Transformers & Large Language Models (LLMs)">
            </div>

            <div class="form-group">
                <label>Target Concept Node</label>
                <select id="targetConcept">
                    <option value="transformers_llms" selected>Transformers & LLMs (GenAI)</option>
                    <option value="deep_learning_neural_nets">Deep Learning & Neural Nets</option>
                    <option value="classification_eval_metrics">Classification Models & Metrics</option>
                    <option value="supervised_learning_foundations">Supervised Learning Foundations</option>
                </select>
            </div>

            <div class="form-group">
                <label>Learning Style</label>
                <select id="learningStyle">
                    <option value="HANDS_ON">Hands-On (Interactive Notebooks)</option>
                    <option value="VISUAL">Visual (Diagrams & Flowcharts)</option>
                    <option value="SOCRATIC">Socratic (Guided Discovery)</option>
                    <option value="DIRECT">Direct (Structured Reading)</option>
                </select>
            </div>

            <div class="form-group">
                <label>Pace Preference</label>
                <select id="pacePref">
                    <option value="STANDARD">Standard Pace</option>
                    <option value="FAST_TRACK">Fast-Track (Accelerated)</option>
                    <option value="RELAXED">Relaxed / Thorough</option>
                </select>
            </div>

            <button class="btn" onclick="generatePlan()">
                ⚡ Generate Personalized Path
            </button>

            <div class="feedback-box">
                <div class="panel-title" style="font-size:0.9rem;">🎯 Real-Time Feedback Simulator</div>
                
                <div class="slider-group">
                    <div class="slider-header">
                        <span>Assessment Score</span>
                        <span id="scoreVal">45%</span>
                    </div>
                    <input type="range" id="scoreRange" min="0" max="100" value="45" oninput="document.getElementById('scoreVal').innerText = this.value + '%'">
                </div>

                <div class="slider-group">
                    <div class="slider-header">
                        <span>Hints Used</span>
                        <span id="hintVal">3</span>
                    </div>
                    <input type="range" id="hintRange" min="0" max="5" value="3" oninput="document.getElementById('hintVal').innerText = this.value">
                </div>

                <button class="btn btn-secondary" onclick="submitFeedback()">
                    🔄 Simulate Feedback & Adapt Path
                </button>
            </div>
        </div>

        <!-- Right Column: Interactive Path & DAG Visualizer -->
        <div style="display:flex; flex-direction:column; gap:2rem;">
            <!-- Knowledge DAG Section -->
            <div class="panel">
                <div class="panel-header">
                    <div class="panel-title">🕸️ Concept Dependency Graph (Prerequisite DAG)</div>
                </div>
                <div class="dag-grid" id="dagGrid">
                    <!-- Populated via JS -->
                </div>
            </div>

            <!-- Learning Path Timeline -->
            <div class="panel">
                <div class="panel-header">
                    <div class="panel-title">📍 Step-by-Step Structured Learning Path</div>
                    <button class="btn btn-secondary" style="padding:0.4rem 0.8rem; font-size:0.75rem;" onclick="exportJSON()">
                        📄 View Downstream JSON
                    </button>
                </div>
                <div class="timeline" id="planTimeline">
                    <!-- Steps populated via JS -->
                </div>
            </div>

            <!-- Downstream Export JSON Panel -->
            <div class="panel" id="exportPanel" style="display:none;">
                <div class="panel-header">
                    <div class="panel-title">📦 Downstream Delivery Agent Contract (JSON)</div>
                </div>
                <pre class="json-preview" id="jsonBox"></pre>
            </div>
        </div>
    </main>

    <script>
        let currentPlan = null;
        let conceptsList = [];

        async function fetchConcepts() {
            const res = await fetch('/api/concepts');
            conceptsList = await res.json();
            renderDAG();
        }

        function renderDAG() {
            const grid = document.getElementById('dagGrid');
            grid.innerHTML = conceptsList.map(c => `
                <div class="dag-card ${c.is_core_foundation ? 'core' : ''}">
                    <div class="dag-card-header">
                        <span class="dag-card-title">${c.title}</span>
                        <span class="status-tag status-ready">L${c.difficulty_level}</span>
                    </div>
                    <div style="font-size:0.75rem; color:var(--text-muted);">${c.description}</div>
                    <div class="dag-prereqs">Prereqs: ${c.prerequisites.length > 0 ? c.prerequisites.join(', ') : 'None (Foundation)'}</div>
                </div>
            `).join('');
        }

        async function generatePlan() {
            const profile = {
                learner_id: 'user_demo',
                name: document.getElementById('learnerName').value,
                target_goal: document.getElementById('targetGoal').value,
                learning_style: document.getElementById('learningStyle').value,
                pace_preference: document.getElementById('pacePref').value,
                prior_knowledge: window.currentPriorK || {}
            };

            const targetConcept = document.getElementById('targetConcept').value;

            const res = await fetch('/api/generate', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ learner_profile: profile, target_concept_ids: [targetConcept] })
            });

            currentPlan = await res.json();
            renderPlan();
        }

        function renderPlan() {
            if (!currentPlan || !currentPlan.steps) return;
            const container = document.getElementById('planTimeline');

            container.innerHTML = currentPlan.steps.map((step, idx) => {
                const isActive = idx === currentPlan.current_step_index;
                let statusClass = 'status-ready';
                let cardClass = '';

                if (step.status === 'MASTERED') { statusClass = 'status-mastered'; cardClass = 'mastered'; }
                else if (step.status === 'LOCKED') { statusClass = 'status-locked'; }
                else if (step.action === 'REMEDIATE') { statusClass = 'status-remediate'; cardClass = 'remediate'; }
                else if (step.action === 'REVIEW') { statusClass = 'status-review'; cardClass = 'review'; }

                if (isActive) cardClass += ' active';

                return `
                    <div class="step-card ${cardClass}">
                        <div class="step-number">${idx + 1}</div>
                        <div class="step-content">
                            <div class="step-title">
                                <span>${step.concept_title}</span>
                                <span class="status-tag ${statusClass}">${step.action}</span>
                            </div>
                            <div class="step-strategy">${step.teaching_strategy}</div>
                            <div class="step-meta">
                                <span>🎯 Target Mastery: ${Math.round(step.target_mastery * 100)}%</span>
                                <span>⏱️ ${step.estimated_minutes} min</span>
                                <span>🧩 Scaffolding: ${step.scaffolding}</span>
                            </div>
                        </div>
                        <div>
                            <span class="status-tag ${statusClass}">${step.status}</span>
                        </div>
                    </div>
                `;
            }).join('');
        }

        async function submitFeedback() {
            if (!currentPlan) return alert("Please generate a plan first!");
            const score = parseFloat(document.getElementById('scoreRange').value) / 100.0;
            const hints = parseInt(document.getElementById('hintRange').value);

            const activeStep = currentPlan.steps[currentPlan.current_step_index];
            if (!activeStep) return alert("All steps mastered!");

            const feedback = {
                learner_id: currentPlan.learner_id,
                step_id: activeStep.step_id,
                concept_id: activeStep.concept_id,
                score: score,
                confidence_self_rating: score,
                hints_used: hints,
                error_tags: score < 0.6 ? ["conceptual_gap"] : []
            };

            const res = await fetch('/api/adapt', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ current_plan: currentPlan, feedback: feedback })
            });

            currentPlan = await res.json();
            renderPlan();
        }

        async function exportJSON() {
            if (!currentPlan) return alert("Generate a plan first!");
            const res = await fetch('/api/export', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(currentPlan)
            });
            const data = await res.json();
            document.getElementById('exportPanel').style.display = 'flex';
            document.getElementById('jsonBox').innerText = JSON.stringify(data, null, 2);
        }

        function loadPersona(type) {
            document.querySelectorAll('.preset-chip').forEach(c => c.classList.remove('active'));
            event.target.classList.add('active');

            if (type === 'beginner') {
                document.getElementById('learnerName').value = "Alice Beginner";
                window.currentPriorK = {};
            } else if (type === 'pro') {
                document.getElementById('learnerName').value = "Bob (Senior Dev)";
                window.currentPriorK = { "python_basics": 1.0, "math_linear_algebra": 0.9 };
            } else if (type === 'struggling') {
                document.getElementById('learnerName').value = "Charlie (Needs Remediation)";
                window.currentPriorK = {};
            } else if (type === 'fasttrack') {
                document.getElementById('learnerName').value = "Diana (Fast-Track)";
                document.getElementById('pacePref').value = "FAST_TRACK";
                window.currentPriorK = { "python_basics": 0.85 };
            }
            generatePlan();
        }

        window.onload = async () => {
            await fetchConcepts();
            await generatePlan();
        };
    </script>
</body>
</html>
"""

class AgentHTTPHandler(BaseHTTPRequestHandler):
    def _send_json(self, data: Any, status: int = 200):
        self.send_response(status)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, POST, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type')
        self.end_headers()
        self.wfile.write(json.dumps(data).encode('utf-8'))

    def _send_html(self, html: str):
        self.send_response(200)
        self.send_header('Content-Type', 'text/html; charset=utf-8')
        self.end_headers()
        self.wfile.write(html.encode('utf-8'))

    def do_OPTIONS(self):
        self._send_json({"status": "ok"})

    def do_GET(self):
        parsed = urlparse(self.path)
        if parsed.path == '/' or parsed.path == '/index.html':
            self._send_html(HTML_TEMPLATE)
        elif parsed.path == '/api/concepts':
            self._send_json(AGENT.get_available_concepts())
        else:
            self._send_json({"error": "Not Found"}, 404)

    def do_POST(self):
        parsed = urlparse(self.path)
        content_length = int(self.headers.get('Content-Length', 0))
        post_data = self.rfile.read(content_length)
        payload = json.loads(post_data.decode('utf-8')) if post_data else {}

        if parsed.path == '/api/generate':
            profile = payload.get('learner_profile', {})
            targets = payload.get('target_concept_ids', ['transformers_llms'])
            diag = payload.get('diagnostic_result')
            plan = AGENT.generate_learning_path(profile, targets, diag)
            self._send_json(plan)

        elif parsed.path == '/api/adapt':
            plan = payload.get('current_plan', {})
            feedback = payload.get('feedback', {})
            adapted = AGENT.adapt_learning_path(plan, feedback)
            self._send_json(adapted)

        elif parsed.path == '/api/export':
            exported = AGENT.export_downstream_payload(payload)
            self._send_json(exported)

        else:
            self._send_json({"error": "Not Found"}, 404)

def run_server(port: int = 8080):
    server_address = ('', port)
    httpd = HTTPServer(server_address, AgentHTTPHandler)
    print(f"🚀 Curriculum Planning Agent Dashboard running at http://localhost:{port}")
    httpd.serve_forever()

if __name__ == "__main__":
    run_server()
