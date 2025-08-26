#!/usr/bin/env python3
"""
Modern Beautiful Visualizer - Creates stunning, lightweight charts
Uses Observable Plot and Chart.js for beautiful, minimal visualizations
"""

import json
import csv
from pathlib import Path
from typing import Dict, List, Any
import pandas as pd
from datetime import datetime


class ModernChartGenerator:
    """Generates beautiful, modern charts with clean design"""
    
    def __init__(self, output_dir: Path):
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        
        # Modern color palette inspired by GitHub/Linear
        self.colors = {
            'primary': '#0969da',
            'success': '#1a7f37', 
            'warning': '#fb8500',
            'danger': '#d1242f',
            'muted': '#656d76',
            'accent': '#8250df',
            'gradient': ['#0969da', '#8250df', '#1a7f37', '#fb8500', '#d1242f'],
            'background': '#ffffff',
            'surface': '#f6f8fa',
            'border': '#d1d9e0'
        }
    
    def create_base_template(self) -> str:
        """Create the base HTML template with modern styling"""
        return '''<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Chashka Test Results - Beautiful Analytics</title>
    <script src="https://cdn.jsdelivr.net/npm/chart.js@4.4.0/dist/chart.min.js"></script>
    <script src="https://cdn.jsdelivr.net/npm/@observablehq/plot@0.6"></script>
    <script src="https://cdn.jsdelivr.net/npm/d3@7"></script>
    <link href="https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap" rel="stylesheet">
    <style>
        :root {
            --color-primary: #0969da;
            --color-success: #1a7f37;
            --color-warning: #fb8500;
            --color-danger: #d1242f;
            --color-muted: #656d76;
            --color-accent: #8250df;
            --color-background: #ffffff;
            --color-surface: #f6f8fa;
            --color-border: #d1d9e0;
            --shadow-sm: 0 1px 2px 0 rgb(0 0 0 / 0.05);
            --shadow-md: 0 4px 6px -1px rgb(0 0 0 / 0.1);
            --shadow-lg: 0 10px 15px -3px rgb(0 0 0 / 0.1);
            --radius: 8px;
            --radius-lg: 12px;
        }
        
        * {
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }
        
        body {
            font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', system-ui, sans-serif;
            background: linear-gradient(135deg, var(--color-background) 0%, var(--color-surface) 100%);
            color: #24292f;
            line-height: 1.6;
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
            background: var(--color-background);
            border-radius: var(--radius-lg);
            box-shadow: var(--shadow-sm);
            border: 1px solid var(--color-border);
        }
        
        .header h1 {
            font-size: 2.5rem;
            font-weight: 700;
            margin-bottom: 0.5rem;
            background: linear-gradient(135deg, var(--color-primary) 0%, var(--color-accent) 100%);
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
            background-clip: text;
        }
        
        .header p {
            font-size: 1.125rem;
            color: var(--color-muted);
            font-weight: 400;
        }
        
        .stats-grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(280px, 1fr));
            gap: 1.5rem;
            margin-bottom: 3rem;
        }
        
        .stat-card {
            background: var(--color-background);
            padding: 2rem;
            border-radius: var(--radius);
            box-shadow: var(--shadow-sm);
            border: 1px solid var(--color-border);
            transition: all 0.2s ease;
            position: relative;
            overflow: hidden;
        }
        
        .stat-card::before {
            content: '';
            position: absolute;
            top: 0;
            left: 0;
            right: 0;
            height: 3px;
            background: linear-gradient(90deg, var(--color-primary), var(--color-accent));
        }
        
        .stat-card:hover {
            transform: translateY(-2px);
            box-shadow: var(--shadow-md);
        }
        
        .stat-value {
            font-size: 2.5rem;
            font-weight: 700;
            color: var(--color-primary);
            margin-bottom: 0.5rem;
        }
        
        .stat-label {
            font-size: 0.875rem;
            font-weight: 500;
            text-transform: uppercase;
            letter-spacing: 0.05em;
            color: var(--color-muted);
        }
        
        .charts-grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(500px, 1fr));
            gap: 2rem;
            margin-bottom: 3rem;
        }
        
        .chart-container {
            background: var(--color-background);
            padding: 2rem;
            border-radius: var(--radius);
            box-shadow: var(--shadow-sm);
            border: 1px solid var(--color-border);
        }
        
        .chart-title {
            font-size: 1.25rem;
            font-weight: 600;
            margin-bottom: 1.5rem;
            color: #24292f;
        }
        
        .chart-wrapper {
            position: relative;
            height: 400px;
        }
        
        canvas {
            max-width: 100%;
            height: auto;
        }
        
        .data-table {
            background: var(--color-background);
            border-radius: var(--radius);
            box-shadow: var(--shadow-sm);
            border: 1px solid var(--color-border);
            overflow: hidden;
        }
        
        .table-header {
            background: var(--color-surface);
            padding: 1.5rem;
            border-bottom: 1px solid var(--color-border);
        }
        
        .table-title {
            font-size: 1.25rem;
            font-weight: 600;
            color: #24292f;
        }
        
        table {
            width: 100%;
            border-collapse: collapse;
        }
        
        th, td {
            padding: 1rem 1.5rem;
            text-align: left;
            border-bottom: 1px solid var(--color-border);
        }
        
        th {
            font-weight: 600;
            color: var(--color-muted);
            font-size: 0.875rem;
            text-transform: uppercase;
            letter-spacing: 0.05em;
            background: var(--color-surface);
        }
        
        td {
            color: #24292f;
        }
        
        .status-correct {
            color: var(--color-success);
            font-weight: 500;
        }
        
        .status-incorrect {
            color: var(--color-danger);
            font-weight: 500;
        }
        
        .response-preview {
            max-width: 300px;
            overflow: hidden;
            text-overflow: ellipsis;
            white-space: nowrap;
        }
        
        @media (max-width: 768px) {
            .container {
                padding: 1rem;
            }
            
            .header h1 {
                font-size: 2rem;
            }
            
            .charts-grid {
                grid-template-columns: 1fr;
            }
            
            .stats-grid {
                grid-template-columns: 1fr;
            }
        }
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>🚀 Chashka Test Results</h1>
            <p>Beautiful Analytics for LLM Spatial & Logical Reasoning</p>
        </div>
        
        <div class="stats-grid" id="stats">
            <!-- Stats will be populated by JavaScript -->
        </div>
        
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
        
        <div class="data-table">
            <div class="table-header">
                <h2 class="table-title">📋 Detailed Results</h2>
            </div>
            <div style="overflow-x: auto;">
                <table id="resultsTable">
                    <thead>
                        <tr>
                            <th>Test ID</th>
                            <th>Category</th>
                            <th>Question</th>
                            <th>Expected</th>
                            <th>Response</th>
                            <th>Status</th>
                            <th>Confidence</th>
                            <th>Time (s)</th>
                        </tr>
                    </thead>
                    <tbody>
                        <!-- Data will be populated by JavaScript -->
                    </tbody>
                </table>
            </div>
        </div>
    </div>
    
    <script>
        // Load data from CSV and create visualizations
        loadDataAndCreateCharts();
    </script>
</body>
</html>'''
    
    def create_charts_js(self, session_id: str) -> str:
        """Generate the JavaScript for creating beautiful charts"""
        return f'''
async function loadDataAndCreateCharts() {{
    try {{
        // Load data from CSV
        const response = await fetch('chart_data.csv');
        const csvText = await response.text();
        const data = parseCSV(csvText);
        
        // Create visualizations
        createStatsCards(data);
        createAccuracyChart(data);
        createResponseTimeChart(data);
        createConfidenceChart(data);
        createTimelineChart(data);
        createResultsTable(data);
        
    }} catch (error) {{
        console.error('Error loading data:', error);
    }}
}}

function parseCSV(csvText) {{
    const lines = csvText.trim().split('\\n');
    const headers = lines[0].split(',');
    
    return lines.slice(1).map(line => {{
        const values = line.split(',');
        const row = {{}};
        headers.forEach((header, index) => {{
            row[header] = values[index];
        }});
        return row;
    }});
}}

function createStatsCards(data) {{
    const total = data.length;
    const correct = data.filter(d => d.correct === 'True').length;
    const accuracy = ((correct / total) * 100).toFixed(1);
    const avgTime = (data.reduce((sum, d) => sum + parseFloat(d.response_time), 0) / total).toFixed(2);
    
    const statsContainer = document.getElementById('stats');
    statsContainer.innerHTML = `
        <div class="stat-card">
            <div class="stat-value">${{total}}</div>
            <div class="stat-label">Total Tests</div>
        </div>
        <div class="stat-card">
            <div class="stat-value">${{accuracy}}%</div>
            <div class="stat-label">Accuracy</div>
        </div>
        <div class="stat-card">
            <div class="stat-value">${{correct}}</div>
            <div class="stat-label">Correct Answers</div>
        </div>
        <div class="stat-card">
            <div class="stat-value">${{avgTime}}s</div>
            <div class="stat-label">Avg Response Time</div>
        </div>
    `;
}}

function createAccuracyChart(data) {{
    const ctx = document.getElementById('accuracyChart').getContext('2d');
    
    // Group by category
    const categories = {{}};
    data.forEach(d => {{
        if (!categories[d.test_category]) {{
            categories[d.test_category] = {{ total: 0, correct: 0 }};
        }}
        categories[d.test_category].total++;
        if (d.correct === 'True') {{
            categories[d.test_category].correct++;
        }}
    }});
    
    const labels = Object.keys(categories);
    const accuracies = labels.map(cat => 
        (categories[cat].correct / categories[cat].total * 100).toFixed(1)
    );
    
    new Chart(ctx, {{
        type: 'bar',
        data: {{
            labels: labels.map(label => label.replace('_', ' ').toUpperCase()),
            datasets: [{{
                label: 'Accuracy (%)',
                data: accuracies,
                backgroundColor: [
                    '#0969da',
                    '#8250df', 
                    '#1a7f37',
                    '#fb8500',
                    '#d1242f'
                ],
                borderRadius: 6,
                borderSkipped: false,
            }}]
        }},
        options: {{
            responsive: true,
            maintainAspectRatio: false,
            plugins: {{
                legend: {{
                    display: false
                }}
            }},
            scales: {{
                y: {{
                    beginAtZero: true,
                    max: 100,
                    grid: {{
                        color: '#d1d9e0'
                    }},
                    ticks: {{
                        color: '#656d76'
                    }}
                }},
                x: {{
                    grid: {{
                        display: false
                    }},
                    ticks: {{
                        color: '#656d76'
                    }}
                }}
            }}
        }}
    }});
}}

function createResponseTimeChart(data) {{
    const ctx = document.getElementById('responseTimeChart').getContext('2d');
    
    const times = data.map(d => parseFloat(d.response_time));
    const labels = data.map((d, i) => `Test ${{i + 1}}`);
    
    new Chart(ctx, {{
        type: 'line',
        data: {{
            labels: labels,
            datasets: [{{
                label: 'Response Time (seconds)',
                data: times,
                borderColor: '#0969da',
                backgroundColor: 'rgba(9, 105, 218, 0.1)',
                borderWidth: 2,
                fill: true,
                tension: 0.4,
                pointBackgroundColor: '#0969da',
                pointBorderColor: '#ffffff',
                pointBorderWidth: 2,
                pointRadius: 4
            }}]
        }},
        options: {{
            responsive: true,
            maintainAspectRatio: false,
            plugins: {{
                legend: {{
                    display: false
                }}
            }},
            scales: {{
                y: {{
                    beginAtZero: true,
                    grid: {{
                        color: '#d1d9e0'
                    }},
                    ticks: {{
                        color: '#656d76'
                    }}
                }},
                x: {{
                    grid: {{
                        display: false
                    }},
                    ticks: {{
                        color: '#656d76'
                    }}
                }}
            }}
        }}
    }});
}}

function createConfidenceChart(data) {{
    const ctx = document.getElementById('confidenceChart').getContext('2d');
    
    const correctData = data
        .filter(d => d.correct === 'True')
        .map(d => ({{
            x: parseFloat(d.confidence) * 100,
            y: 1
        }}));
    
    const incorrectData = data
        .filter(d => d.correct === 'False')
        .map(d => ({{
            x: parseFloat(d.confidence) * 100,
            y: 0
        }}));
    
    new Chart(ctx, {{
        type: 'scatter',
        data: {{
            datasets: [{{
                label: 'Correct',
                data: correctData,
                backgroundColor: '#1a7f37',
                borderColor: '#1a7f37',
                pointRadius: 6
            }}, {{
                label: 'Incorrect', 
                data: incorrectData,
                backgroundColor: '#d1242f',
                borderColor: '#d1242f',
                pointRadius: 6
            }}]
        }},
        options: {{
            responsive: true,
            maintainAspectRatio: false,
            scales: {{
                x: {{
                    title: {{
                        display: true,
                        text: 'Confidence (%)',
                        color: '#656d76'
                    }},
                    min: 0,
                    max: 100,
                    grid: {{
                        color: '#d1d9e0'
                    }},
                    ticks: {{
                        color: '#656d76'
                    }}
                }},
                y: {{
                    title: {{
                        display: true,
                        text: 'Correctness',
                        color: '#656d76'
                    }},
                    min: -0.1,
                    max: 1.1,
                    ticks: {{
                        stepSize: 1,
                        callback: function(value) {{
                            return value === 1 ? 'Correct' : value === 0 ? 'Incorrect' : '';
                        }},
                        color: '#656d76'
                    }},
                    grid: {{
                        color: '#d1d9e0'
                    }}
                }}
            }}
        }}
    }});
}}

function createTimelineChart(data) {{
    const ctx = document.getElementById('timelineChart').getContext('2d');
    
    const cumulativeAccuracy = [];
    let correctCount = 0;
    
    data.forEach((d, i) => {{
        if (d.correct === 'True') correctCount++;
        cumulativeAccuracy.push(((correctCount / (i + 1)) * 100).toFixed(1));
    }});
    
    new Chart(ctx, {{
        type: 'line',
        data: {{
            labels: data.map((d, i) => `Test ${{i + 1}}`),
            datasets: [{{
                label: 'Cumulative Accuracy (%)',
                data: cumulativeAccuracy,
                borderColor: '#8250df',
                backgroundColor: 'rgba(130, 80, 223, 0.1)',
                borderWidth: 3,
                fill: true,
                tension: 0.4,
                pointBackgroundColor: '#8250df',
                pointBorderColor: '#ffffff',
                pointBorderWidth: 2,
                pointRadius: 5
            }}]
        }},
        options: {{
            responsive: true,
            maintainAspectRatio: false,
            plugins: {{
                legend: {{
                    display: false
                }}
            }},
            scales: {{
                y: {{
                    beginAtZero: true,
                    max: 100,
                    grid: {{
                        color: '#d1d9e0'
                    }},
                    ticks: {{
                        color: '#656d76'
                    }}
                }},
                x: {{
                    grid: {{
                        display: false
                    }},
                    ticks: {{
                        color: '#656d76'
                    }}
                }}
            }}
        }}
    }});
}}

function createResultsTable(data) {{
    const tbody = document.querySelector('#resultsTable tbody');
    
    tbody.innerHTML = data.map(d => `
        <tr>
            <td>${{d.test_id}}</td>
            <td>${{d.test_category.replace('_', ' ')}}</td>
            <td class="response-preview">${{d.test_category.includes('spatial') ? '🇷🇺 Russian Riddle' : 'Logic Puzzle'}}</td>
            <td>Expected Answer</td>
            <td class="response-preview">${{d.model}} Response</td>
            <td class="${{d.correct === 'True' ? 'status-correct' : 'status-incorrect'}}">
                ${{d.correct === 'True' ? '✓ Correct' : '✗ Incorrect'}}
            </td>
            <td>${{(parseFloat(d.confidence) * 100).toFixed(1)}}%</td>
            <td>${{parseFloat(d.response_time).toFixed(2)}}</td>
        </tr>
    `).join('');
}}
'''
    
    def export_data_to_csv(self, session_dir: Path, results_data: List[Dict]) -> Path:
        """Export results data to a clean CSV file"""
        csv_path = session_dir / "chart_data.csv"
        
        # Clean and prepare data for charts
        chart_data = []
        for result in results_data:
            chart_data.append({
                'test_id': result['test_id'],
                'test_category': result['test_category'],
                'model': result['model'],
                'correct': result['correct'],
                'confidence': result['confidence'],
                'response_time': result['response_time'],
                'timestamp': result['timestamp']
            })
        
        # Write to CSV
        if chart_data:
            df = pd.DataFrame(chart_data)
            df.to_csv(csv_path, index=False)
        
        return csv_path
    
    def create_modern_dashboard(self, session_dir: Path) -> Path:
        """Create a modern, beautiful dashboard"""
        # Load raw data
        raw_json_path = session_dir / "raw_responses.json"
        if not raw_json_path.exists():
            raise FileNotFoundError(f"Raw responses file not found: {raw_json_path}")
        
        with open(raw_json_path, 'r') as f:
            raw_data = json.load(f)
        
        results = raw_data.get('responses', [])
        
        # Export clean CSV for charts
        csv_path = self.export_data_to_csv(session_dir, results)
        
        # Create main dashboard HTML
        html_content = self.create_base_template()
        
        # Add the JavaScript
        js_content = self.create_charts_js(session_dir.name)
        html_content = html_content.replace(
            '// Load data from CSV and create visualizations\n        loadDataAndCreateCharts();',
            js_content
        )
        
        # Save dashboard
        dashboard_path = session_dir / "modern_dashboard.html"
        with open(dashboard_path, 'w') as f:
            f.write(html_content)
        
        return dashboard_path


if __name__ == "__main__":
    # Test with existing session
    session_dir = Path("quick_results/session_20250825_231041")
    if session_dir.exists():
        visualizer = ModernChartGenerator(session_dir)
        dashboard_path = visualizer.create_modern_dashboard(session_dir)
        print(f"✨ Modern dashboard created: {dashboard_path}")
        print(f"📊 Chart data exported: {session_dir / 'chart_data.csv'}")
    else:
        print("❌ Session directory not found. Run a test first.")