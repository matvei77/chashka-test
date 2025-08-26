#!/usr/bin/env python3
"""
Create a working modern dashboard from existing data
"""

import json
from pathlib import Path
from datetime import datetime

def create_working_dashboard(session_dir: Path):
    """Create a fully functional modern dashboard"""
    
    # Read the raw responses data
    raw_json_path = session_dir / "raw_responses.json"
    if not raw_json_path.exists():
        print(f"Error: {raw_json_path} not found")
        return None
        
    with open(raw_json_path, 'r') as f:
        raw_data = json.load(f)
    
    results = raw_data.get('responses', [])
    
    if not results:
        print("No results found in data")
        return None
    
    # Create the dashboard HTML with inline data
    html_content = '''<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Chashka Test Results - Modern Dashboard</title>
    <script src="https://cdn.jsdelivr.net/npm/chart.js@4.4.0/dist/chart.min.js"></script>
    <link href="https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap" rel="stylesheet">
    <style>
        :root {
            --primary: #0969da;
            --success: #1a7f37;
            --warning: #fb8500;
            --danger: #d1242f;
            --muted: #656d76;
            --accent: #8250df;
            --bg: #ffffff;
            --surface: #f6f8fa;
            --border: #d1d9e0;
        }
        
        * {
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }
        
        body {
            font-family: 'Inter', -apple-system, sans-serif;
            background: linear-gradient(135deg, var(--bg) 0%, var(--surface) 100%);
            color: #24292f;
            min-height: 100vh;
        }
        
        .container {
            max-width: 1400px;
            margin: 0 auto;
            padding: 2rem;
        }
        
        .header {
            text-align: center;
            margin-bottom: 3rem;
            padding: 2rem;
            background: var(--bg);
            border-radius: 12px;
            box-shadow: 0 1px 3px rgba(0,0,0,0.1);
        }
        
        h1 {
            font-size: 2.5rem;
            background: linear-gradient(135deg, var(--primary), var(--accent));
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
            margin-bottom: 0.5rem;
        }
        
        .subtitle {
            color: var(--muted);
            font-size: 1.1rem;
        }
        
        .stats-grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(250px, 1fr));
            gap: 1.5rem;
            margin-bottom: 3rem;
        }
        
        .stat-card {
            background: var(--bg);
            padding: 1.5rem;
            border-radius: 8px;
            box-shadow: 0 1px 3px rgba(0,0,0,0.1);
            border-top: 3px solid var(--primary);
        }
        
        .stat-value {
            font-size: 2.5rem;
            font-weight: bold;
            color: var(--primary);
        }
        
        .stat-label {
            font-size: 0.875rem;
            color: var(--muted);
            text-transform: uppercase;
            letter-spacing: 0.05em;
        }
        
        .charts-grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(500px, 1fr));
            gap: 2rem;
            margin-bottom: 3rem;
        }
        
        .chart-container {
            background: var(--bg);
            padding: 2rem;
            border-radius: 8px;
            box-shadow: 0 1px 3px rgba(0,0,0,0.1);
        }
        
        .chart-title {
            font-size: 1.25rem;
            font-weight: 600;
            margin-bottom: 1.5rem;
        }
        
        .chart-wrapper {
            position: relative;
            height: 400px;
        }
        
        .table-container {
            background: var(--bg);
            border-radius: 8px;
            box-shadow: 0 1px 3px rgba(0,0,0,0.1);
            overflow: hidden;
        }
        
        .table-header {
            padding: 1.5rem;
            background: var(--surface);
            border-bottom: 1px solid var(--border);
        }
        
        table {
            width: 100%;
            border-collapse: collapse;
        }
        
        th, td {
            padding: 1rem;
            text-align: left;
            border-bottom: 1px solid var(--border);
        }
        
        th {
            background: var(--surface);
            font-weight: 600;
            color: var(--muted);
            font-size: 0.875rem;
            text-transform: uppercase;
            letter-spacing: 0.05em;
        }
        
        .status-correct {
            color: var(--success);
            font-weight: 500;
        }
        
        .status-incorrect {
            color: var(--danger);
            font-weight: 500;
        }
        
        @media (max-width: 768px) {
            .charts-grid {
                grid-template-columns: 1fr;
            }
        }
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>Chashka Test Results</h1>
            <p class="subtitle">LLM Spatial & Logical Reasoning Analytics</p>
        </div>
        
        <div class="stats-grid" id="stats"></div>
        
        <div class="charts-grid">
            <div class="chart-container">
                <h2 class="chart-title">📊 Accuracy by Category</h2>
                <div class="chart-wrapper">
                    <canvas id="accuracyChart"></canvas>
                </div>
            </div>
            
            <div class="chart-container">
                <h2 class="chart-title">⏱️ Response Time Distribution</h2>
                <div class="chart-wrapper">
                    <canvas id="responseTimeChart"></canvas>
                </div>
            </div>
            
            <div class="chart-container">
                <h2 class="chart-title">🎯 Confidence vs Accuracy</h2>
                <div class="chart-wrapper">
                    <canvas id="confidenceChart"></canvas>
                </div>
            </div>
            
            <div class="chart-container">
                <h2 class="chart-title">📈 Performance Timeline</h2>
                <div class="chart-wrapper">
                    <canvas id="timelineChart"></canvas>
                </div>
            </div>
        </div>
        
        <div class="table-container">
            <div class="table-header">
                <h2 class="chart-title">📋 Detailed Results</h2>
            </div>
            <div style="overflow-x: auto;">
                <table id="resultsTable">
                    <thead>
                        <tr>
                            <th>Test ID</th>
                            <th>Category</th>
                            <th>Model</th>
                            <th>Status</th>
                            <th>Confidence</th>
                            <th>Time (s)</th>
                        </tr>
                    </thead>
                    <tbody id="resultsBody"></tbody>
                </table>
            </div>
        </div>
    </div>
    
    <script>
        // Embed the data directly
        const testData = ''' + json.dumps(results) + ''';
        
        // Process and display data
        function initDashboard() {
            displayStats();
            createAccuracyChart();
            createResponseTimeChart();
            createConfidenceChart();
            createTimelineChart();
            populateTable();
        }
        
        function displayStats() {
            const total = testData.length;
            const correct = testData.filter(d => d.correct).length;
            const accuracy = ((correct / total) * 100).toFixed(1);
            const avgTime = (testData.reduce((sum, d) => sum + d.response_time, 0) / total).toFixed(2);
            const avgConfidence = (testData.reduce((sum, d) => sum + d.confidence, 0) / total * 100).toFixed(1);
            
            document.getElementById('stats').innerHTML = `
                <div class="stat-card">
                    <div class="stat-value">${total}</div>
                    <div class="stat-label">Total Tests</div>
                </div>
                <div class="stat-card">
                    <div class="stat-value">${accuracy}%</div>
                    <div class="stat-label">Accuracy</div>
                </div>
                <div class="stat-card">
                    <div class="stat-value">${avgTime}s</div>
                    <div class="stat-label">Avg Response Time</div>
                </div>
                <div class="stat-card">
                    <div class="stat-value">${avgConfidence}%</div>
                    <div class="stat-label">Avg Confidence</div>
                </div>
            `;
        }
        
        function createAccuracyChart() {
            const ctx = document.getElementById('accuracyChart').getContext('2d');
            
            // Group by category
            const categories = {};
            testData.forEach(d => {
                if (!categories[d.test_category]) {
                    categories[d.test_category] = { total: 0, correct: 0 };
                }
                categories[d.test_category].total++;
                if (d.correct) categories[d.test_category].correct++;
            });
            
            const labels = Object.keys(categories);
            const data = labels.map(cat => 
                (categories[cat].correct / categories[cat].total * 100).toFixed(1)
            );
            
            new Chart(ctx, {
                type: 'bar',
                data: {
                    labels: labels.map(l => l.replace(/_/g, ' ').toUpperCase()),
                    datasets: [{
                        label: 'Accuracy (%)',
                        data: data,
                        backgroundColor: ['#0969da', '#8250df', '#1a7f37', '#fb8500'],
                        borderRadius: 6
                    }]
                },
                options: {
                    responsive: true,
                    maintainAspectRatio: false,
                    plugins: {
                        legend: { display: false }
                    },
                    scales: {
                        y: {
                            beginAtZero: true,
                            max: 100
                        }
                    }
                }
            });
        }
        
        function createResponseTimeChart() {
            const ctx = document.getElementById('responseTimeChart').getContext('2d');
            
            const times = testData.map(d => d.response_time);
            const labels = testData.map((d, i) => `Test ${i + 1}`);
            
            new Chart(ctx, {
                type: 'line',
                data: {
                    labels: labels,
                    datasets: [{
                        label: 'Response Time (s)',
                        data: times,
                        borderColor: '#0969da',
                        backgroundColor: 'rgba(9, 105, 218, 0.1)',
                        borderWidth: 2,
                        fill: true,
                        tension: 0.4,
                        pointRadius: 3
                    }]
                },
                options: {
                    responsive: true,
                    maintainAspectRatio: false,
                    plugins: {
                        legend: { display: false }
                    },
                    scales: {
                        y: { beginAtZero: true }
                    }
                }
            });
        }
        
        function createConfidenceChart() {
            const ctx = document.getElementById('confidenceChart').getContext('2d');
            
            const correctData = testData
                .filter(d => d.correct)
                .map(d => ({ x: d.confidence * 100, y: 1 }));
            
            const incorrectData = testData
                .filter(d => !d.correct)
                .map(d => ({ x: d.confidence * 100, y: 0 }));
            
            new Chart(ctx, {
                type: 'scatter',
                data: {
                    datasets: [{
                        label: 'Correct',
                        data: correctData,
                        backgroundColor: '#1a7f37',
                        pointRadius: 6
                    }, {
                        label: 'Incorrect',
                        data: incorrectData,
                        backgroundColor: '#d1242f',
                        pointRadius: 6
                    }]
                },
                options: {
                    responsive: true,
                    maintainAspectRatio: false,
                    scales: {
                        x: {
                            title: { display: true, text: 'Confidence (%)' },
                            min: 0,
                            max: 100
                        },
                        y: {
                            title: { display: true, text: 'Correctness' },
                            min: -0.1,
                            max: 1.1,
                            ticks: {
                                callback: function(value) {
                                    return value === 1 ? 'Correct' : value === 0 ? 'Incorrect' : '';
                                }
                            }
                        }
                    }
                }
            });
        }
        
        function createTimelineChart() {
            const ctx = document.getElementById('timelineChart').getContext('2d');
            
            const cumulativeAccuracy = [];
            let correctCount = 0;
            
            testData.forEach((d, i) => {
                if (d.correct) correctCount++;
                cumulativeAccuracy.push((correctCount / (i + 1)) * 100);
            });
            
            new Chart(ctx, {
                type: 'line',
                data: {
                    labels: testData.map((d, i) => `Test ${i + 1}`),
                    datasets: [{
                        label: 'Cumulative Accuracy (%)',
                        data: cumulativeAccuracy,
                        borderColor: '#8250df',
                        backgroundColor: 'rgba(130, 80, 223, 0.1)',
                        borderWidth: 3,
                        fill: true,
                        tension: 0.4,
                        pointRadius: 4
                    }]
                },
                options: {
                    responsive: true,
                    maintainAspectRatio: false,
                    plugins: {
                        legend: { display: false }
                    },
                    scales: {
                        y: {
                            beginAtZero: true,
                            max: 100
                        }
                    }
                }
            });
        }
        
        function populateTable() {
            const tbody = document.getElementById('resultsBody');
            
            tbody.innerHTML = testData.map(d => `
                <tr>
                    <td>${d.test_id}</td>
                    <td>${d.test_category.replace(/_/g, ' ')}</td>
                    <td>${d.model}</td>
                    <td class="${d.correct ? 'status-correct' : 'status-incorrect'}">
                        ${d.correct ? '✓ Correct' : '✗ Incorrect'}
                    </td>
                    <td>${(d.confidence * 100).toFixed(1)}%</td>
                    <td>${d.response_time.toFixed(2)}</td>
                </tr>
            `).join('');
        }
        
        // Initialize dashboard when page loads
        document.addEventListener('DOMContentLoaded', initDashboard);
    </script>
</body>
</html>'''
    
    # Save the dashboard
    dashboard_path = session_dir / "fixed_modern_dashboard.html"
    with open(dashboard_path, 'w') as f:
        f.write(html_content)
    
    return dashboard_path


if __name__ == "__main__":
    # Fix the existing session
    session_dir = Path("quick_results/session_20250825_231041")
    
    if session_dir.exists():
        dashboard_path = create_working_dashboard(session_dir)
        if dashboard_path:
            print(f"✅ Fixed modern dashboard created: {dashboard_path}")
            print(f"📊 Open the dashboard in your browser to view the results")
    else:
        print(f"❌ Session directory not found: {session_dir}")