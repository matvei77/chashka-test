#!/usr/bin/env python3
"""
Visualization Module - Creates beautiful interactive charts using Plotly
"""

import json
from pathlib import Path
from typing import Dict, List, Optional, Any
import plotly.graph_objects as go
import plotly.express as px
from plotly.subplots import make_subplots
import pandas as pd
import numpy as np


class ChartGenerator:
    """Generates interactive visualizations for test results"""
    
    def __init__(self, output_dir: Path):
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        
        # Define beautiful color schemes
        self.colors = {
            'primary': ['#FF6B6B', '#4ECDC4', '#45B7D1', '#96CEB4', '#FFEAA7', '#DDA0DD', '#98D8C8', '#F7DC6F'],
            'gradient': ['#667eea', '#764ba2', '#f093fb', '#fda085', '#a8e6cf', '#ffd3b6'],
            'success': '#4CAF50',
            'warning': '#FF9800',
            'error': '#F44336',
            'info': '#2196F3'
        }
        
        # Chart template for consistent styling
        self.template = {
            'layout': {
                'font': {'family': 'Inter, system-ui, sans-serif', 'size': 14},
                'plot_bgcolor': '#F8F9FA',
                'paper_bgcolor': 'white',
                'margin': {'l': 60, 'r': 30, 't': 80, 'b': 60},
                'hoverlabel': {
                    'bgcolor': 'white',
                    'font_size': 13,
                    'font_family': 'Inter, system-ui, sans-serif'
                }
            }
        }
    
    def create_accuracy_comparison(self, analysis: Dict) -> bool:
        """Create interactive accuracy comparison bar chart"""
        try:
            models = []
            accuracies = []
            colors = []
            
            for model, stats in analysis.items():
                models.append(model)
                accuracy = stats.get('accuracy', 0) * 100
                accuracies.append(accuracy)
                
                # Color based on performance
                if accuracy >= 80:
                    colors.append(self.colors['success'])
                elif accuracy >= 60:
                    colors.append(self.colors['warning'])
                else:
                    colors.append(self.colors['error'])
            
            # Create figure
            fig = go.Figure()
            
            # Add bar chart
            fig.add_trace(go.Bar(
                x=models,
                y=accuracies,
                marker_color=colors,
                marker_line_color='rgba(0,0,0,0.1)',
                marker_line_width=1.5,
                text=[f'{acc:.1f}%' for acc in accuracies],
                textposition='outside',
                hovertemplate='<b>%{x}</b><br>Accuracy: %{y:.1f}%<extra></extra>'
            ))
            
            # Update layout
            fig.update_layout(
                title={
                    'text': '🎯 Model Accuracy Comparison',
                    'font': {'size': 24, 'color': '#2C3E50'}
                },
                xaxis_title='Model',
                yaxis_title='Accuracy (%)',
                yaxis_range=[0, max(accuracies) * 1.1 if accuracies else 100],
                showlegend=False,
                **self.template['layout']
            )
            
            # Add average line
            if accuracies:
                avg_accuracy = sum(accuracies) / len(accuracies)
                fig.add_hline(
                    y=avg_accuracy,
                    line_dash="dash",
                    line_color="gray",
                    annotation_text=f"Average: {avg_accuracy:.1f}%",
                    annotation_position="right"
                )
            
            # Save
            output_file = self.output_dir / "accuracy_comparison.html"
            fig.write_html(str(output_file))
            
            return True
            
        except Exception as e:
            print(f"Error creating accuracy comparison: {e}")
            return False
    
    def create_response_time_chart(self, results: Dict[str, List]) -> bool:
        """Create response time distribution chart"""
        try:
            fig = go.Figure()
            
            for i, (model, model_results) in enumerate(results.items()):
                # Extract response times
                times = [r.response_time for r in model_results if not r.error]
                
                if times:
                    # Add violin plot for distribution
                    fig.add_trace(go.Violin(
                        y=times,
                        name=model,
                        box_visible=True,
                        meanline_visible=True,
                        fillcolor=self.colors['primary'][i % len(self.colors['primary'])],
                        opacity=0.7,
                        x0=model
                    ))
            
            fig.update_layout(
                title={
                    'text': '⏱️ Response Time Distribution',
                    'font': {'size': 24, 'color': '#2C3E50'}
                },
                yaxis_title='Response Time (seconds)',
                xaxis_title='Model',
                showlegend=False,
                violinmode='group',
                **self.template['layout']
            )
            
            # Save
            output_file = self.output_dir / "response_times.html"
            fig.write_html(str(output_file))
            
            return True
            
        except Exception as e:
            print(f"Error creating response time chart: {e}")
            return False
    
    def create_category_heatmap(self, analysis: Dict) -> bool:
        """Create category performance heatmap"""
        try:
            # Prepare data for heatmap
            categories = set()
            models = list(analysis.keys())
            
            for model_stats in analysis.values():
                if 'category_scores' in model_stats:
                    categories.update(model_stats['category_scores'].keys())
            
            categories = sorted(list(categories))
            
            if not categories or not models:
                return False
            
            # Create matrix
            z_values = []
            for category in categories:
                row = []
                for model in models:
                    score = analysis[model].get('category_scores', {}).get(category, 0)
                    row.append(score * 100)
                z_values.append(row)
            
            # Create heatmap
            fig = go.Figure(data=go.Heatmap(
                z=z_values,
                x=models,
                y=categories,
                colorscale='RdYlGn',
                text=[[f'{val:.1f}%' for val in row] for row in z_values],
                texttemplate='%{text}',
                textfont={"size": 12},
                colorbar=dict(
                    title="Accuracy (%)",
                    titleside="right",
                    tickmode="linear",
                    tick0=0,
                    dtick=20
                ),
                hovertemplate='Model: %{x}<br>Category: %{y}<br>Accuracy: %{z:.1f}%<extra></extra>'
            ))
            
            fig.update_layout(
                title={
                    'text': '🗂️ Category Performance Heatmap',
                    'font': {'size': 24, 'color': '#2C3E50'}
                },
                xaxis_title='Model',
                yaxis_title='Test Category',
                **self.template['layout']
            )
            
            # Save
            output_file = self.output_dir / "category_heatmap.html"
            fig.write_html(str(output_file))
            
            return True
            
        except Exception as e:
            print(f"Error creating category heatmap: {e}")
            return False
    
    def create_confidence_distribution(self, results: Dict[str, List]) -> bool:
        """Create confidence score distribution"""
        try:
            fig = go.Figure()
            
            for i, (model, model_results) in enumerate(results.items()):
                # Extract confidence scores
                confidences = [r.confidence * 100 for r in model_results if not r.error]
                
                if confidences:
                    # Add histogram
                    fig.add_trace(go.Histogram(
                        x=confidences,
                        name=model,
                        opacity=0.7,
                        marker_color=self.colors['primary'][i % len(self.colors['primary'])],
                        nbinsx=20,
                        histnorm='probability density'
                    ))
            
            fig.update_layout(
                title={
                    'text': '📊 Confidence Score Distribution',
                    'font': {'size': 24, 'color': '#2C3E50'}
                },
                xaxis_title='Confidence Score (%)',
                yaxis_title='Density',
                barmode='overlay',
                showlegend=True,
                legend=dict(
                    yanchor="top",
                    y=0.99,
                    xanchor="left",
                    x=0.01
                ),
                **self.template['layout']
            )
            
            # Save
            output_file = self.output_dir / "confidence_distribution.html"
            fig.write_html(str(output_file))
            
            return True
            
        except Exception as e:
            print(f"Error creating confidence distribution: {e}")
            return False
    
    def create_dashboard(self, analysis: Dict, results: Dict[str, List]) -> bool:
        """Create comprehensive dashboard with multiple charts"""
        try:
            # Create subplots
            fig = make_subplots(
                rows=3, cols=2,
                subplot_titles=(
                    '🎯 Accuracy Comparison',
                    '⏱️ Average Response Time',
                    '📊 Success Rate by Category',
                    '💡 Confidence vs Accuracy',
                    '📈 Performance Radar',
                    '🔍 Error Analysis'
                ),
                specs=[
                    [{'type': 'bar'}, {'type': 'bar'}],
                    [{'type': 'bar'}, {'type': 'scatter'}],
                    [{'type': 'scatterpolar'}, {'type': 'pie'}]
                ],
                vertical_spacing=0.12,
                horizontal_spacing=0.15
            )
            
            models = list(analysis.keys())
            colors_map = {model: self.colors['primary'][i % len(self.colors['primary'])] 
                         for i, model in enumerate(models)}
            
            # 1. Accuracy Comparison
            accuracies = [analysis[m].get('accuracy', 0) * 100 for m in models]
            fig.add_trace(
                go.Bar(
                    x=models,
                    y=accuracies,
                    marker_color=[colors_map[m] for m in models],
                    text=[f'{a:.1f}%' for a in accuracies],
                    textposition='outside',
                    showlegend=False
                ),
                row=1, col=1
            )
            
            # 2. Response Time
            response_times = [analysis[m].get('avg_response_time', 0) for m in models]
            fig.add_trace(
                go.Bar(
                    x=models,
                    y=response_times,
                    marker_color=[colors_map[m] for m in models],
                    text=[f'{t:.2f}s' for t in response_times],
                    textposition='outside',
                    showlegend=False
                ),
                row=1, col=2
            )
            
            # 3. Category Performance (stacked bar)
            categories = set()
            for model_stats in analysis.values():
                if 'category_scores' in model_stats:
                    categories.update(model_stats['category_scores'].keys())
            
            for category in sorted(categories):
                scores = [analysis[m].get('category_scores', {}).get(category, 0) * 100 
                         for m in models]
                fig.add_trace(
                    go.Bar(
                        x=models,
                        y=scores,
                        name=category,
                        showlegend=True
                    ),
                    row=2, col=1
                )
            
            # 4. Confidence vs Accuracy scatter
            for model in models:
                model_results = results.get(model, [])
                if model_results:
                    confidences = [r.confidence * 100 for r in model_results if not r.error]
                    correct = [r.correct * 100 for r in model_results if not r.error]
                    
                    fig.add_trace(
                        go.Scatter(
                            x=confidences,
                            y=correct,
                            mode='markers',
                            name=model,
                            marker=dict(
                                color=colors_map[model],
                                size=8,
                                opacity=0.6
                            )
                        ),
                        row=2, col=2
                    )
            
            # 5. Performance Radar
            metrics = ['Accuracy', 'Speed', 'Confidence', 'Reliability']
            
            for model in models[:3]:  # Limit to top 3 for clarity
                stats = analysis[model]
                
                # Normalize metrics to 0-100 scale
                accuracy = stats.get('accuracy', 0) * 100
                speed = (1 - min(stats.get('avg_response_time', 1) / 5, 1)) * 100
                confidence = stats.get('avg_confidence', 0) * 100
                reliability = (1 - stats.get('failure_rate', 0)) * 100
                
                fig.add_trace(
                    go.Scatterpolar(
                        r=[accuracy, speed, confidence, reliability],
                        theta=metrics,
                        fill='toself',
                        name=model,
                        marker=dict(color=colors_map[model])
                    ),
                    row=3, col=1
                )
            
            # 6. Error Analysis Pie Chart
            total_errors = sum(analysis[m].get('failed_tests', 0) for m in models)
            total_success = sum(analysis[m].get('correct_answers', 0) for m in models)
            
            fig.add_trace(
                go.Pie(
                    labels=['Successful', 'Failed'],
                    values=[total_success, total_errors],
                    marker=dict(colors=[self.colors['success'], self.colors['error']]),
                    hole=0.3,
                    textinfo='label+percent',
                    showlegend=False
                ),
                row=3, col=2
            )
            
            # Update layout
            fig.update_layout(
                title={
                    'text': '🚀 Chashka Test Suite - Performance Dashboard',
                    'font': {'size': 28, 'color': '#2C3E50'},
                    'x': 0.5,
                    'xanchor': 'center'
                },
                height=1200,
                showlegend=True,
                legend=dict(
                    orientation="h",
                    yanchor="bottom",
                    y=-0.15,
                    xanchor="center",
                    x=0.5
                ),
                **self.template['layout']
            )
            
            # Update axes labels
            fig.update_xaxes(title_text="Model", row=1, col=1)
            fig.update_yaxes(title_text="Accuracy (%)", row=1, col=1)
            fig.update_xaxes(title_text="Model", row=1, col=2)
            fig.update_yaxes(title_text="Time (s)", row=1, col=2)
            fig.update_xaxes(title_text="Model", row=2, col=1)
            fig.update_yaxes(title_text="Score (%)", row=2, col=1)
            fig.update_xaxes(title_text="Confidence (%)", row=2, col=2)
            fig.update_yaxes(title_text="Correct (%)", row=2, col=2)
            
            # Save
            output_file = self.output_dir / "dashboard.html"
            fig.write_html(str(output_file))
            
            return True
            
        except Exception as e:
            print(f"Error creating dashboard: {e}")
            return False
    
    def create_test_difficulty_chart(self, test_analysis: Dict) -> bool:
        """Create test difficulty visualization"""
        try:
            hardest = test_analysis.get('hardest_tests', {})
            easiest = test_analysis.get('easiest_tests', {})
            
            if not hardest and not easiest:
                return False
            
            # Combine and sort
            all_tests = []
            for test_id, metrics in hardest.items():
                all_tests.append({
                    'test_id': test_id,
                    'accuracy': metrics['accuracy'] * 100,
                    'category': 'Hard'
                })
            
            for test_id, metrics in easiest.items():
                all_tests.append({
                    'test_id': test_id,
                    'accuracy': metrics['accuracy'] * 100,
                    'category': 'Easy'
                })
            
            df = pd.DataFrame(all_tests)
            
            # Create figure
            fig = px.bar(
                df,
                x='test_id',
                y='accuracy',
                color='category',
                color_discrete_map={'Hard': self.colors['error'], 'Easy': self.colors['success']},
                title='🎯 Test Difficulty Analysis',
                labels={'accuracy': 'Accuracy (%)', 'test_id': 'Test ID'}
            )
            
            fig.update_layout(
                **self.template['layout'],
                xaxis_tickangle=-45,
                height=500
            )
            
            # Save
            output_file = self.output_dir / "test_difficulty.html"
            fig.write_html(str(output_file))
            
            return True
            
        except Exception as e:
            print(f"Error creating test difficulty chart: {e}")
            return False
    
    def create_cost_analysis(self, usage_stats: Dict[str, Dict]) -> bool:
        """Create cost analysis chart"""
        try:
            models = []
            costs = []
            tokens = []
            
            for model, stats in usage_stats.items():
                models.append(model)
                costs.append(stats.get('total_cost_usd', 0))
                tokens.append(stats.get('total_tokens', 0))
            
            # Create subplot with cost and tokens
            fig = make_subplots(
                rows=1, cols=2,
                subplot_titles=('💰 Cost per Model', '📝 Tokens Used'),
                specs=[[{'type': 'bar'}, {'type': 'bar'}]]
            )
            
            # Cost chart
            fig.add_trace(
                go.Bar(
                    x=models,
                    y=costs,
                    marker_color=self.colors['gradient'][:len(models)],
                    text=[f'${c:.3f}' for c in costs],
                    textposition='outside'
                ),
                row=1, col=1
            )
            
            # Tokens chart
            fig.add_trace(
                go.Bar(
                    x=models,
                    y=tokens,
                    marker_color=self.colors['primary'][:len(models)],
                    text=[f'{t:,}' for t in tokens],
                    textposition='outside'
                ),
                row=1, col=2
            )
            
            fig.update_layout(
                title={
                    'text': '💵 Cost and Usage Analysis',
                    'font': {'size': 24, 'color': '#2C3E50'}
                },
                showlegend=False,
                height=400,
                **self.template['layout']
            )
            
            fig.update_xaxes(title_text="Model", row=1, col=1)
            fig.update_yaxes(title_text="Cost (USD)", row=1, col=1)
            fig.update_xaxes(title_text="Model", row=1, col=2)
            fig.update_yaxes(title_text="Tokens", row=1, col=2)
            
            # Save
            output_file = self.output_dir / "cost_analysis.html"
            fig.write_html(str(output_file))
            
            return True
            
        except Exception as e:
            print(f"Error creating cost analysis: {e}")
            return False
    
    def create_summary_report_html(self, analysis: Dict, results: Dict) -> bool:
        """Create a beautiful HTML summary report"""
        try:
            # Calculate key metrics
            best_model = max(analysis.items(), key=lambda x: x[1].get('accuracy', 0))[0]
            fastest_model = min(analysis.items(), key=lambda x: x[1].get('avg_response_time', float('inf')))[0]
            
            html_content = f"""
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Chashka Test Suite - Results Summary</title>
    <style>
        * {{
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }}
        
        body {{
            font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            min-height: 100vh;
            padding: 2rem;
        }}
        
        .container {{
            max-width: 1200px;
            margin: 0 auto;
            background: white;
            border-radius: 20px;
            box-shadow: 0 20px 60px rgba(0,0,0,0.3);
            overflow: hidden;
        }}
        
        .header {{
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            padding: 3rem;
            text-align: center;
        }}
        
        .header h1 {{
            font-size: 2.5rem;
            margin-bottom: 1rem;
        }}
        
        .header p {{
            font-size: 1.2rem;
            opacity: 0.9;
        }}
        
        .metrics {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(250px, 1fr));
            gap: 2rem;
            padding: 3rem;
            background: #f8f9fa;
        }}
        
        .metric-card {{
            background: white;
            padding: 2rem;
            border-radius: 15px;
            box-shadow: 0 5px 15px rgba(0,0,0,0.08);
            transition: transform 0.3s ease;
        }}
        
        .metric-card:hover {{
            transform: translateY(-5px);
            box-shadow: 0 10px 25px rgba(0,0,0,0.15);
        }}
        
        .metric-label {{
            color: #6c757d;
            font-size: 0.9rem;
            margin-bottom: 0.5rem;
            text-transform: uppercase;
            letter-spacing: 1px;
        }}
        
        .metric-value {{
            font-size: 2rem;
            font-weight: bold;
            color: #2c3e50;
        }}
        
        .metric-icon {{
            font-size: 2rem;
            margin-bottom: 1rem;
        }}
        
        .winners {{
            padding: 3rem;
            background: white;
        }}
        
        .winner-card {{
            background: linear-gradient(135deg, #f093fb 0%, #f5576c 100%);
            color: white;
            padding: 2rem;
            border-radius: 15px;
            margin-bottom: 2rem;
            display: flex;
            align-items: center;
            justify-content: space-between;
        }}
        
        .winner-card.gold {{
            background: linear-gradient(135deg, #f7971e 0%, #ffd200 100%);
        }}
        
        .winner-card.silver {{
            background: linear-gradient(135deg, #bdc3c7 0%, #2c3e50 100%);
        }}
        
        .charts-nav {{
            padding: 2rem 3rem;
            background: #f8f9fa;
            text-align: center;
        }}
        
        .charts-nav h2 {{
            margin-bottom: 2rem;
            color: #2c3e50;
        }}
        
        .chart-links {{
            display: flex;
            gap: 1rem;
            justify-content: center;
            flex-wrap: wrap;
        }}
        
        .chart-link {{
            background: white;
            color: #667eea;
            padding: 1rem 2rem;
            border-radius: 10px;
            text-decoration: none;
            font-weight: 500;
            transition: all 0.3s ease;
            box-shadow: 0 3px 10px rgba(0,0,0,0.1);
        }}
        
        .chart-link:hover {{
            background: #667eea;
            color: white;
            transform: translateY(-2px);
            box-shadow: 0 5px 20px rgba(102, 126, 234, 0.4);
        }}
        
        .footer {{
            background: #2c3e50;
            color: white;
            padding: 2rem;
            text-align: center;
        }}
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>🚀 Chashka Test Suite Results</h1>
            <p>Comprehensive LLM Performance Analysis</p>
        </div>
        
        <div class="metrics">
            <div class="metric-card">
                <div class="metric-icon">📊</div>
                <div class="metric-label">Models Tested</div>
                <div class="metric-value">{len(analysis)}</div>
            </div>
            
            <div class="metric-card">
                <div class="metric-icon">🧪</div>
                <div class="metric-label">Total Tests</div>
                <div class="metric-value">{sum(a.get('total_tests', 0) for a in analysis.values())}</div>
            </div>
            
            <div class="metric-card">
                <div class="metric-icon">🎯</div>
                <div class="metric-label">Best Accuracy</div>
                <div class="metric-value">{analysis[best_model].get('accuracy', 0)*100:.1f}%</div>
            </div>
            
            <div class="metric-card">
                <div class="metric-icon">⚡</div>
                <div class="metric-label">Fastest Response</div>
                <div class="metric-value">{analysis[fastest_model].get('avg_response_time', 0):.2f}s</div>
            </div>
        </div>
        
        <div class="winners">
            <h2 style="margin-bottom: 2rem; color: #2c3e50;">🏆 Top Performers</h2>
            
            <div class="winner-card gold">
                <div>
                    <h3>🥇 Best Overall: {best_model}</h3>
                    <p>Accuracy: {analysis[best_model].get('accuracy', 0)*100:.1f}%</p>
                </div>
            </div>
            
            <div class="winner-card silver">
                <div>
                    <h3>🥈 Fastest: {fastest_model}</h3>
                    <p>Avg Response: {analysis[fastest_model].get('avg_response_time', 0):.2f}s</p>
                </div>
            </div>
        </div>
        
        <div class="charts-nav">
            <h2>📈 Interactive Visualizations</h2>
            <div class="chart-links">
                <a href="accuracy_comparison.html" class="chart-link">Accuracy Comparison</a>
                <a href="response_times.html" class="chart-link">Response Times</a>
                <a href="category_heatmap.html" class="chart-link">Category Heatmap</a>
                <a href="confidence_distribution.html" class="chart-link">Confidence Distribution</a>
                <a href="dashboard.html" class="chart-link">Full Dashboard</a>
            </div>
        </div>
        
        <div class="footer">
            <p>Generated by Chashka Test Suite | {pd.Timestamp.now().strftime('%Y-%m-%d %H:%M:%S')}</p>
        </div>
    </div>
</body>
</html>
            """
            
            # Save HTML
            output_file = self.output_dir / "summary.html"
            with open(output_file, 'w') as f:
                f.write(html_content)
            
            return True
            
        except Exception as e:
            print(f"Error creating HTML summary: {e}")
            return False


if __name__ == "__main__":
    # Test the visualizer
    from results_analyzer import TestResult
    import random
    from datetime import datetime
    
    # Create test data
    models = ["gpt-4", "claude-3", "llama-70b"]
    results = {}
    analysis = {}
    
    for model in models:
        model_results = []
        for i in range(50):
            result = TestResult(
                model=model,
                test_id=f"test_{i:03d}",
                test_category=random.choice(["spatial", "logical", "geometric"]),
                response="Test response",
                correct=random.random() > 0.3,
                confidence=random.uniform(0.5, 1.0),
                response_time=random.uniform(0.5, 3.0),
                tokens_used=random.randint(10, 100),
                timestamp=datetime.now().isoformat()
            )
            model_results.append(result)
        
        results[model] = model_results
        
        # Create analysis
        analysis[model] = {
            'accuracy': sum(r.correct for r in model_results) / len(model_results),
            'avg_response_time': sum(r.response_time for r in model_results) / len(model_results),
            'avg_confidence': sum(r.confidence for r in model_results) / len(model_results),
            'category_scores': {
                'spatial': random.uniform(0.6, 0.9),
                'logical': random.uniform(0.6, 0.9),
                'geometric': random.uniform(0.6, 0.9)
            },
            'failure_rate': 0.05,
            'failed_tests': 2,
            'correct_answers': sum(r.correct for r in model_results)
        }
    
    # Test visualization
    output_dir = Path("test_charts")
    visualizer = ChartGenerator(output_dir)
    
    print("Generating visualizations...")
    visualizer.create_accuracy_comparison(analysis)
    visualizer.create_response_time_chart(results)
    visualizer.create_category_heatmap(analysis)
    visualizer.create_confidence_distribution(results)
    visualizer.create_dashboard(analysis, results)
    visualizer.create_summary_report_html(analysis, results)
    
    print(f"✓ Visualizations saved to {output_dir}")