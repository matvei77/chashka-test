#!/usr/bin/env python3
"""
Create comprehensive dashboards for LLM comparison and individual analysis
"""

import json
from pathlib import Path
from collections import defaultdict

def create_multi_llm_comparison(session_dir: Path = None):
    """Create a dashboard comparing multiple LLMs"""
    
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
    
    # Group results by model
    models_data = defaultdict(list)
    for r in results:
        models_data[r['model']].append(r)
    
    # Calculate statistics for each model
    model_stats = {}
    for model, model_results in models_data.items():
        total = len(model_results)
        correct = sum(1 for r in model_results if r['correct'])
        accuracy = (correct / total * 100) if total > 0 else 0
        avg_time = sum(r['response_time'] for r in model_results) / total if total > 0 else 0
        avg_confidence = sum(r['confidence'] for r in model_results) / total * 100 if total > 0 else 0
        
        # Category breakdown
        categories = defaultdict(lambda: {'total': 0, 'correct': 0})
        for r in model_results:
            cat = r['test_category']
            categories[cat]['total'] += 1
            if r['correct']:
                categories[cat]['correct'] += 1
        
        model_stats[model] = {
            'total': total,
            'correct': correct,
            'accuracy': accuracy,
            'avg_time': avg_time,
            'avg_confidence': avg_confidence,
            'categories': dict(categories),
            'results': model_results
        }
    
    # Create comparison HTML
    html_content = '''<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Multi-LLM Comparison Dashboard</title>
    <style>
        * { margin: 0; padding: 0; box-sizing: border-box; }
        body {
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            min-height: 100vh;
            padding: 20px;
        }
        .container {
            max-width: 1400px;
            margin: 0 auto;
            background: white;
            border-radius: 20px;
            padding: 40px;
            box-shadow: 0 20px 60px rgba(0,0,0,0.3);
        }
        h1 {
            text-align: center;
            color: #333;
            margin-bottom: 40px;
            font-size: 2.5em;
        }
        .model-selector {
            display: flex;
            justify-content: center;
            margin-bottom: 30px;
            gap: 10px;
            flex-wrap: wrap;
        }
        .model-btn {
            padding: 10px 20px;
            background: #667eea;
            color: white;
            border: none;
            border-radius: 8px;
            cursor: pointer;
            font-size: 16px;
            transition: all 0.3s;
        }
        .model-btn:hover {
            background: #764ba2;
            transform: translateY(-2px);
        }
        .model-btn.active {
            background: #764ba2;
        }
        .comparison-grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(300px, 1fr));
            gap: 20px;
            margin-bottom: 40px;
        }
        .model-card {
            background: linear-gradient(135deg, #f5f5f5, #e8e8e8);
            border-radius: 15px;
            padding: 20px;
            position: relative;
            overflow: hidden;
        }
        .model-card::before {
            content: '';
            position: absolute;
            top: 0;
            left: 0;
            right: 0;
            height: 5px;
            background: linear-gradient(90deg, #667eea, #764ba2);
        }
        .model-name {
            font-size: 1.2em;
            font-weight: bold;
            margin-bottom: 15px;
            color: #333;
        }
        .metric {
            display: flex;
            justify-content: space-between;
            margin: 10px 0;
            padding: 8px;
            background: white;
            border-radius: 8px;
        }
        .metric-label {
            color: #666;
        }
        .metric-value {
            font-weight: bold;
            color: #333;
        }
        .accuracy-high { color: #4caf50; }
        .accuracy-medium { color: #ff9800; }
        .accuracy-low { color: #f44336; }
        .category-comparison {
            margin-top: 40px;
        }
        .category-chart {
            margin: 20px 0;
        }
        .category-name {
            font-weight: bold;
            margin-bottom: 10px;
            color: #333;
        }
        .comparison-bars {
            display: flex;
            gap: 10px;
            align-items: center;
            flex-wrap: wrap;
        }
        .bar-container {
            flex: 1;
            min-width: 200px;
        }
        .model-label {
            font-size: 0.9em;
            color: #666;
            margin-bottom: 5px;
        }
        .progress-bar {
            background: #f0f0f0;
            border-radius: 10px;
            height: 30px;
            overflow: hidden;
        }
        .progress-fill {
            height: 100%;
            display: flex;
            align-items: center;
            padding: 0 10px;
            color: white;
            font-weight: bold;
            font-size: 0.9em;
        }
        .winner-badge {
            display: inline-block;
            padding: 2px 8px;
            background: gold;
            color: #333;
            border-radius: 4px;
            font-size: 0.8em;
            margin-left: 5px;
        }
        .single-model-view {
            display: none;
        }
        .single-model-view.active {
            display: block;
        }
        table {
            width: 100%;
            border-collapse: collapse;
            margin-top: 20px;
        }
        th {
            background: #f5f5f5;
            padding: 10px;
            text-align: left;
            font-weight: 600;
            color: #666;
        }
        td {
            padding: 10px;
            border-bottom: 1px solid #eee;
        }
        .correct { color: #4caf50; font-weight: bold; }
        .incorrect { color: #f44336; font-weight: bold; }
    </style>
</head>
<body>
    <div class="container">
        <h1>🤖 Multi-LLM Performance Comparison</h1>
        
        <!-- Model Selector Buttons -->
        <div class="model-selector">
            <button class="model-btn active" onclick="showView('comparison')">📊 Comparison View</button>
'''
    
    # Add buttons for each model
    for i, model in enumerate(models_data.keys()):
        model_short = model.split('/')[-1] if '/' in model else model
        html_content += f'''
            <button class="model-btn" onclick="showView('model_{i}')">{model_short}</button>
'''
    
    html_content += '''
        </div>
        
        <!-- Comparison View -->
        <div id="comparison-view">
            <h2 style="text-align: center; margin-bottom: 30px;">Overall Performance Comparison</h2>
            <div class="comparison-grid">
'''
    
    # Add model cards
    for model, stats in model_stats.items():
        model_short = model.split('/')[-1] if '/' in model else model
        acc_class = 'accuracy-high' if stats['accuracy'] >= 70 else 'accuracy-medium' if stats['accuracy'] >= 50 else 'accuracy-low'
        
        html_content += f'''
                <div class="model-card">
                    <div class="model-name">{model_short}</div>
                    <div class="metric">
                        <span class="metric-label">Total Tests:</span>
                        <span class="metric-value">{stats['total']}</span>
                    </div>
                    <div class="metric">
                        <span class="metric-label">Accuracy:</span>
                        <span class="metric-value {acc_class}">{stats['accuracy']:.1f}%</span>
                    </div>
                    <div class="metric">
                        <span class="metric-label">Correct:</span>
                        <span class="metric-value">{stats['correct']}/{stats['total']}</span>
                    </div>
                    <div class="metric">
                        <span class="metric-label">Avg Response Time:</span>
                        <span class="metric-value">{stats['avg_time']:.2f}s</span>
                    </div>
                    <div class="metric">
                        <span class="metric-label">Avg Confidence:</span>
                        <span class="metric-value">{stats['avg_confidence']:.1f}%</span>
                    </div>
                </div>
'''
    
    # Add category comparison
    all_categories = set()
    for stats in model_stats.values():
        all_categories.update(stats['categories'].keys())
    
    html_content += '''
            </div>
            
            <div class="category-comparison">
                <h2 style="text-align: center; margin-bottom: 30px;">Performance by Category</h2>
'''
    
    for category in sorted(all_categories):
        html_content += f'''
                <div class="category-chart">
                    <div class="category-name">{category.replace('_', ' ').title()}</div>
                    <div class="comparison-bars">
'''
        
        # Find best performer for this category
        best_accuracy = 0
        best_model = ""
        for model, stats in model_stats.items():
            if category in stats['categories']:
                cat_data = stats['categories'][category]
                cat_accuracy = (cat_data['correct'] / cat_data['total'] * 100) if cat_data['total'] > 0 else 0
                if cat_accuracy > best_accuracy:
                    best_accuracy = cat_accuracy
                    best_model = model
        
        # Add bars for each model
        for model, stats in model_stats.items():
            model_short = model.split('/')[-1] if '/' in model else model
            if category in stats['categories']:
                cat_data = stats['categories'][category]
                cat_accuracy = (cat_data['correct'] / cat_data['total'] * 100) if cat_data['total'] > 0 else 0
                
                # Choose color based on performance
                if cat_accuracy >= 70:
                    color = '#4caf50'
                elif cat_accuracy >= 50:
                    color = '#ff9800'
                else:
                    color = '#f44336'
                
                is_winner = model == best_model and len(model_stats) > 1
                
                html_content += f'''
                        <div class="bar-container">
                            <div class="model-label">
                                {model_short}
                                {f'<span class="winner-badge">BEST</span>' if is_winner else ''}
                            </div>
                            <div class="progress-bar">
                                <div class="progress-fill" style="width: {cat_accuracy:.1f}%; background: {color};">
                                    {cat_data['correct']}/{cat_data['total']} ({cat_accuracy:.1f}%)
                                </div>
                            </div>
                        </div>
'''
        
        html_content += '''
                    </div>
                </div>
'''
    
    html_content += '''
            </div>
        </div>
'''
    
    # Add individual model views
    for i, (model, stats) in enumerate(model_stats.items()):
        model_short = model.split('/')[-1] if '/' in model else model
        
        html_content += f'''
        <!-- Individual Model View: {model_short} -->
        <div id="model_{i}" class="single-model-view">
            <h2 style="text-align: center; margin-bottom: 30px;">📊 {model_short} - Detailed Analysis</h2>
            
            <div class="comparison-grid">
                <div class="model-card">
                    <div class="model-name">Overall Statistics</div>
                    <div class="metric">
                        <span class="metric-label">Total Tests:</span>
                        <span class="metric-value">{stats['total']}</span>
                    </div>
                    <div class="metric">
                        <span class="metric-label">Accuracy:</span>
                        <span class="metric-value">{stats['accuracy']:.1f}%</span>
                    </div>
                    <div class="metric">
                        <span class="metric-label">Correct Answers:</span>
                        <span class="metric-value">{stats['correct']}</span>
                    </div>
                    <div class="metric">
                        <span class="metric-label">Avg Response Time:</span>
                        <span class="metric-value">{stats['avg_time']:.2f}s</span>
                    </div>
                    <div class="metric">
                        <span class="metric-label">Avg Confidence:</span>
                        <span class="metric-value">{stats['avg_confidence']:.1f}%</span>
                    </div>
                </div>
            </div>
            
            <h3 style="margin: 30px 0 20px;">Category Performance</h3>
'''
        
        # Add category bars for this model
        for category, cat_data in stats['categories'].items():
            cat_accuracy = (cat_data['correct'] / cat_data['total'] * 100) if cat_data['total'] > 0 else 0
            color = '#4caf50' if cat_accuracy >= 70 else '#ff9800' if cat_accuracy >= 50 else '#f44336'
            
            html_content += f'''
            <div class="category-chart">
                <div class="category-name">{category.replace('_', ' ').title()}</div>
                <div class="progress-bar">
                    <div class="progress-fill" style="width: {cat_accuracy:.1f}%; background: {color};">
                        {cat_data['correct']}/{cat_data['total']} correct ({cat_accuracy:.1f}%)
                    </div>
                </div>
            </div>
'''
        
        # Add results table
        html_content += f'''
            <h3 style="margin: 30px 0 20px;">Detailed Results</h3>
            <table>
                <thead>
                    <tr>
                        <th>Test ID</th>
                        <th>Category</th>
                        <th>Result</th>
                        <th>Confidence</th>
                        <th>Response Time</th>
                    </tr>
                </thead>
                <tbody>
'''
        
        for r in stats['results']:
            status_class = 'correct' if r['correct'] else 'incorrect'
            status_text = '✓ Correct' if r['correct'] else '✗ Incorrect'
            
            html_content += f'''
                    <tr>
                        <td>{r['test_id']}</td>
                        <td>{r['test_category'].replace('_', ' ').title()}</td>
                        <td class="{status_class}">{status_text}</td>
                        <td>{r['confidence'] * 100:.1f}%</td>
                        <td>{r['response_time']:.2f}s</td>
                    </tr>
'''
        
        html_content += '''
                </tbody>
            </table>
        </div>
'''
    
    # Add JavaScript for switching views
    html_content += '''
    </div>
    
    <script>
        function showView(viewId) {
            // Hide all views
            document.getElementById('comparison-view').style.display = 'none';
            const modelViews = document.querySelectorAll('.single-model-view');
            modelViews.forEach(view => view.style.display = 'none');
            
            // Remove active class from all buttons
            const buttons = document.querySelectorAll('.model-btn');
            buttons.forEach(btn => btn.classList.remove('active'));
            
            // Show selected view
            if (viewId === 'comparison') {
                document.getElementById('comparison-view').style.display = 'block';
                buttons[0].classList.add('active');
            } else {
                document.getElementById(viewId).style.display = 'block';
                // Find and activate the corresponding button
                buttons.forEach((btn, index) => {
                    if (btn.onclick && btn.onclick.toString().includes(viewId)) {
                        btn.classList.add('active');
                    }
                });
            }
        }
    </script>
</body>
</html>'''
    
    # Save the dashboard
    dashboard_path = session_dir / "multi_llm_dashboard.html"
    with open(dashboard_path, 'w') as f:
        f.write(html_content)
    
    return dashboard_path

if __name__ == "__main__":
    dashboard_path = create_multi_llm_comparison()
    if dashboard_path:
        print(f"✅ Multi-LLM comparison dashboard created: {dashboard_path}")
        print(f"📊 Open {dashboard_path} in your browser to:")
        print("   - Compare multiple LLMs side-by-side")
        print("   - View individual LLM performance")
        print("   - See category-wise comparisons with winners")