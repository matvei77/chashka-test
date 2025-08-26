#!/usr/bin/env python3
"""
Create a simple single-page dashboard for test results
"""

import json
from pathlib import Path

def create_simple_dashboard(session_dir: Path = None):
    """Create a simple, single HTML dashboard with all results"""
    
    if session_dir is None:
        session_dir = Path("quick_results/session_20250825_231041")
    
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
    
    # Calculate statistics
    total = len(results)
    correct = sum(1 for r in results if r['correct'])
    accuracy = (correct / total * 100) if total > 0 else 0
    avg_time = sum(r['response_time'] for r in results) / total if total > 0 else 0
    avg_confidence = sum(r['confidence'] for r in results) / total * 100 if total > 0 else 0
    
    # Group by category
    categories = {}
    for r in results:
        cat = r['test_category']
        if cat not in categories:
            categories[cat] = {'total': 0, 'correct': 0}
        categories[cat]['total'] += 1
        if r['correct']:
            categories[cat]['correct'] += 1
    
    # Create simple HTML dashboard
    html_content = f'''<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Chashka Test Results</title>
    <style>
        body {{
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
            margin: 0;
            padding: 20px;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            min-height: 100vh;
        }}
        .container {{
            max-width: 1200px;
            margin: 0 auto;
            background: white;
            border-radius: 20px;
            padding: 40px;
            box-shadow: 0 20px 60px rgba(0,0,0,0.3);
        }}
        h1 {{
            text-align: center;
            color: #333;
            margin-bottom: 10px;
        }}
        .subtitle {{
            text-align: center;
            color: #666;
            margin-bottom: 40px;
        }}
        .stats {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
            gap: 20px;
            margin-bottom: 40px;
        }}
        .stat-card {{
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            padding: 20px;
            border-radius: 15px;
            text-align: center;
        }}
        .stat-value {{
            font-size: 36px;
            font-weight: bold;
            margin-bottom: 5px;
        }}
        .stat-label {{
            font-size: 14px;
            opacity: 0.9;
        }}
        .category-results {{
            margin-bottom: 30px;
        }}
        .category-title {{
            font-size: 20px;
            margin-bottom: 10px;
            color: #333;
        }}
        .progress-bar {{
            background: #f0f0f0;
            border-radius: 10px;
            height: 30px;
            overflow: hidden;
            position: relative;
        }}
        .progress-fill {{
            background: linear-gradient(90deg, #667eea, #764ba2);
            height: 100%;
            display: flex;
            align-items: center;
            padding: 0 10px;
            color: white;
            font-weight: bold;
            transition: width 0.5s ease;
        }}
        .results-table {{
            width: 100%;
            border-collapse: collapse;
            margin-top: 30px;
        }}
        .results-table th {{
            background: #f5f5f5;
            padding: 10px;
            text-align: left;
            font-weight: 600;
            color: #666;
        }}
        .results-table td {{
            padding: 10px;
            border-bottom: 1px solid #eee;
        }}
        .correct {{
            color: #4caf50;
            font-weight: bold;
        }}
        .incorrect {{
            color: #f44336;
            font-weight: bold;
        }}
        .confidence-high {{
            color: #4caf50;
        }}
        .confidence-medium {{
            color: #ff9800;
        }}
        .confidence-low {{
            color: #f44336;
        }}
    </style>
</head>
<body>
    <div class="container">
        <h1>🧪 Chashka Test Results Dashboard</h1>
        <p class="subtitle">LLM Spatial & Logical Reasoning Performance Analysis</p>
        
        <div class="stats">
            <div class="stat-card">
                <div class="stat-value">{total}</div>
                <div class="stat-label">TOTAL TESTS</div>
            </div>
            <div class="stat-card">
                <div class="stat-value">{accuracy:.1f}%</div>
                <div class="stat-label">ACCURACY</div>
            </div>
            <div class="stat-card">
                <div class="stat-value">{avg_time:.2f}s</div>
                <div class="stat-label">AVG RESPONSE TIME</div>
            </div>
            <div class="stat-card">
                <div class="stat-value">{avg_confidence:.1f}%</div>
                <div class="stat-label">AVG CONFIDENCE</div>
            </div>
        </div>
        
        <h2 style="margin-bottom: 20px;">Performance by Category</h2>
'''
    
    # Add category progress bars
    for cat, data in categories.items():
        cat_accuracy = (data['correct'] / data['total'] * 100) if data['total'] > 0 else 0
        html_content += f'''
        <div class="category-results">
            <div class="category-title">{cat.replace('_', ' ').title()}</div>
            <div class="progress-bar">
                <div class="progress-fill" style="width: {cat_accuracy:.1f}%">
                    {data['correct']}/{data['total']} correct ({cat_accuracy:.1f}%)
                </div>
            </div>
        </div>
'''
    
    # Add results table
    html_content += '''
        <h2 style="margin-top: 40px;">Detailed Results</h2>
        <table class="results-table">
            <thead>
                <tr>
                    <th>Test ID</th>
                    <th>Category</th>
                    <th>Model</th>
                    <th>Result</th>
                    <th>Confidence</th>
                    <th>Response Time</th>
                </tr>
            </thead>
            <tbody>
'''
    
    for r in results:
        status = 'correct' if r['correct'] else 'incorrect'
        status_text = '✓ Correct' if r['correct'] else '✗ Incorrect'
        conf = r['confidence'] * 100
        conf_class = 'confidence-high' if conf >= 80 else 'confidence-medium' if conf >= 50 else 'confidence-low'
        
        html_content += f'''
                <tr>
                    <td>{r['test_id']}</td>
                    <td>{r['test_category'].replace('_', ' ').title()}</td>
                    <td>{r['model']}</td>
                    <td class="{status}">{status_text}</td>
                    <td class="{conf_class}">{conf:.1f}%</td>
                    <td>{r['response_time']:.2f}s</td>
                </tr>
'''
    
    html_content += '''
            </tbody>
        </table>
    </div>
</body>
</html>'''
    
    # Save the dashboard
    dashboard_path = session_dir / "simple_dashboard.html"
    with open(dashboard_path, 'w') as f:
        f.write(html_content)
    
    return dashboard_path

if __name__ == "__main__":
    dashboard_path = create_simple_dashboard()
    if dashboard_path:
        print(f"✅ Simple dashboard created: {dashboard_path}")
        print(f"📊 Open {dashboard_path} in your browser to view the results")