#!/usr/bin/env python3
"""
Visualize and Save - Generate beautiful charts and reports from test results
Creates static PNG charts with matplotlib and HTML dashboards
"""

import json
import argparse
from pathlib import Path
from datetime import datetime
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import seaborn as sns
import pandas as pd
import numpy as np
from typing import Dict, List, Any, Optional

# Set style for prettier charts
plt.style.use('seaborn-v0_8-darkgrid')
sns.set_palette("husl")

class ResultVisualizer:
    def __init__(self, session_id: Optional[str] = None):
        self.data_dir = Path("data")
        
        # Find latest session if not specified
        if not session_id:
            cleaned_dir = self.data_dir / "cleaned"
            if cleaned_dir.exists():
                sessions = sorted([d.name for d in cleaned_dir.iterdir() if d.is_dir()])
                if sessions:
                    session_id = sessions[-1].replace("session_", "")
                    print(f"Using latest session: {session_id}")
        
        if not session_id:
            raise ValueError("No session found. Run test_and_record.py first.")
        
        self.session_id = session_id
        self.session_dir = self.data_dir / "cleaned" / f"session_{session_id}"
        self.viz_dir = self.data_dir / "visualizations" / f"session_{session_id}"
        self.viz_dir.mkdir(parents=True, exist_ok=True)
        
        # Load data
        self.load_data()
    
    def load_data(self):
        """Load results from cleaned data folder"""
        results_file = self.session_dir / "results.json"
        if not results_file.exists():
            raise FileNotFoundError(f"Results not found: {results_file}")
        
        with open(results_file, "r") as f:
            self.data = json.load(f)
        
        # Convert to DataFrame for easier manipulation
        self.df = pd.DataFrame(self.data["results"])
        self.metrics = self.data["metrics"]
        
        print(f"📊 Loaded {len(self.df)} test results from session {self.session_id}")
    
    def create_success_rate_chart(self):
        """Create a beautiful bar chart of success rates"""
        fig, ax = plt.subplots(figsize=(14, 8))
        
        # Prepare data
        models = []
        success_rates = []
        colors = []
        
        for model, data in self.metrics["by_model"].items():
            models.append(model)
            rate = data["success_rate"] * 100
            success_rates.append(rate)
            
            # Color based on performance
            if rate >= 80:
                colors.append('#2ecc71')  # Green for excellent
            elif rate >= 60:
                colors.append('#f39c12')  # Orange for good
            elif rate >= 40:
                colors.append('#e67e22')  # Dark orange for moderate
            else:
                colors.append('#e74c3c')  # Red for poor
        
        # Sort by success rate
        sorted_data = sorted(zip(models, success_rates, colors), key=lambda x: x[1], reverse=True)
        models, success_rates, colors = zip(*sorted_data)
        
        # Create bars
        bars = ax.bar(range(len(models)), success_rates, color=colors, edgecolor='black', linewidth=1.5)
        
        # Customize chart
        ax.set_xlabel('Language Model', fontsize=14, fontweight='bold')
        ax.set_ylabel('Success Rate (%)', fontsize=14, fontweight='bold')
        ax.set_title(f'🎯 Model Performance Comparison - Session {self.session_id}', 
                    fontsize=16, fontweight='bold', pad=20)
        
        # Set x-axis labels
        ax.set_xticks(range(len(models)))
        ax.set_xticklabels(models, rotation=45, ha='right', fontsize=11)
        
        # Add value labels on bars
        for bar, rate in zip(bars, success_rates):
            height = bar.get_height()
            ax.text(bar.get_x() + bar.get_width()/2., height + 1,
                   f'{rate:.1f}%', ha='center', va='bottom', fontsize=10, fontweight='bold')
        
        # Add grid
        ax.grid(True, alpha=0.3, axis='y')
        ax.set_ylim(0, max(success_rates) + 10)
        
        # Add legend
        legend_elements = [
            mpatches.Patch(color='#2ecc71', label='Excellent (≥80%)'),
            mpatches.Patch(color='#f39c12', label='Good (60-79%)'),
            mpatches.Patch(color='#e67e22', label='Moderate (40-59%)'),
            mpatches.Patch(color='#e74c3c', label='Poor (<40%)')
        ]
        ax.legend(handles=legend_elements, loc='upper right', fontsize=10)
        
        plt.tight_layout()
        plt.savefig(self.viz_dir / 'success_rates.png', dpi=300, bbox_inches='tight')
        plt.close()
        print("✅ Created success rate chart")
    
    def create_response_time_chart(self):
        """Create a violin plot of response times"""
        fig, ax = plt.subplots(figsize=(14, 8))
        
        # Filter out errors and prepare data
        df_clean = self.df[self.df['error'].isna()].copy()
        
        # Create violin plot
        models = df_clean['model'].unique()
        positions = range(len(models))
        
        violin_parts = ax.violinplot(
            [df_clean[df_clean['model'] == m]['response_time'].values for m in models],
            positions=positions,
            showmeans=True,
            showextrema=True,
            widths=0.7
        )
        
        # Customize violin colors
        colors = plt.cm.Set3(np.linspace(0, 1, len(models)))
        for i, pc in enumerate(violin_parts['bodies']):
            pc.set_facecolor(colors[i])
            pc.set_alpha(0.7)
            pc.set_edgecolor('black')
            pc.set_linewidth(1.5)
        
        # Customize other elements
        for partname in ('cbars', 'cmins', 'cmaxes', 'cmeans'):
            if partname in violin_parts:
                vp = violin_parts[partname]
                vp.set_edgecolor('black')
                vp.set_linewidth(1.5)
        
        # Add boxplot overlay for quartiles
        box_parts = ax.boxplot(
            [df_clean[df_clean['model'] == m]['response_time'].values for m in models],
            positions=positions,
            widths=0.15,
            patch_artist=False,
            showfliers=False
        )
        
        # Customize chart
        ax.set_xlabel('Language Model', fontsize=14, fontweight='bold')
        ax.set_ylabel('Response Time (seconds)', fontsize=14, fontweight='bold')
        ax.set_title(f'⏱️ Response Time Distribution - Session {self.session_id}', 
                    fontsize=16, fontweight='bold', pad=20)
        
        ax.set_xticks(positions)
        ax.set_xticklabels(models, rotation=45, ha='right', fontsize=11)
        
        # Add grid
        ax.grid(True, alpha=0.3, axis='y')
        
        # Add statistics annotations
        for i, model in enumerate(models):
            model_data = df_clean[df_clean['model'] == model]['response_time']
            mean_time = model_data.mean()
            ax.text(i, ax.get_ylim()[1] * 0.95, f'μ={mean_time:.2f}s',
                   ha='center', va='top', fontsize=9, fontweight='bold')
        
        plt.tight_layout()
        plt.savefig(self.viz_dir / 'response_times.png', dpi=300, bbox_inches='tight')
        plt.close()
        print("✅ Created response time chart")
    
    def create_error_analysis_chart(self):
        """Create a pie chart of error distribution"""
        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(16, 8))
        
        # Chart 1: Error rate by model
        error_data = []
        for model, data in self.metrics["by_model"].items():
            error_rate = (data["error_count"] / data["total_tests"]) * 100
            if error_rate > 0:
                error_data.append((model, error_rate))
        
        if error_data:
            error_data.sort(key=lambda x: x[1], reverse=True)
            models, rates = zip(*error_data[:10])  # Top 10 error-prone models
            
            colors = plt.cm.Reds(np.linspace(0.3, 0.9, len(models)))
            bars = ax1.barh(range(len(models)), rates, color=colors, edgecolor='black', linewidth=1.5)
            
            ax1.set_yticks(range(len(models)))
            ax1.set_yticklabels(models, fontsize=11)
            ax1.set_xlabel('Error Rate (%)', fontsize=12, fontweight='bold')
            ax1.set_title('❌ Models with Highest Error Rates', fontsize=14, fontweight='bold')
            
            # Add value labels
            for bar, rate in zip(bars, rates):
                width = bar.get_width()
                ax1.text(width + 0.5, bar.get_y() + bar.get_height()/2,
                        f'{rate:.1f}%', ha='left', va='center', fontsize=10)
            
            ax1.grid(True, alpha=0.3, axis='x')
        else:
            ax1.text(0.5, 0.5, 'No errors found! 🎉', 
                    transform=ax1.transAxes, ha='center', va='center',
                    fontsize=20, fontweight='bold', color='green')
            ax1.set_title('❌ Error Analysis', fontsize=14, fontweight='bold')
        
        # Chart 2: Overall statistics pie
        total_tests = sum(m["total_tests"] for m in self.metrics["by_model"].values())
        successful = sum(m["success_count"] for m in self.metrics["by_model"].values())
        errors = sum(m["error_count"] for m in self.metrics["by_model"].values())
        failed = total_tests - successful - errors
        
        sizes = [successful, failed, errors]
        labels = [f'Successful\n({successful})', f'Wrong Answer\n({failed})', f'Errors\n({errors})']
        colors = ['#2ecc71', '#f39c12', '#e74c3c']
        explode = (0.05, 0.05, 0.1)
        
        wedges, texts, autotexts = ax2.pie(sizes, explode=explode, labels=labels, colors=colors,
                                            autopct='%1.1f%%', shadow=True, startangle=90,
                                            textprops={'fontsize': 11, 'fontweight': 'bold'})
        
        # Enhance pie chart
        for w in wedges:
            w.set_edgecolor('black')
            w.set_linewidth(1.5)
        
        ax2.set_title('📊 Overall Test Results Distribution', fontsize=14, fontweight='bold')
        
        plt.suptitle(f'Error Analysis - Session {self.session_id}', 
                    fontsize=16, fontweight='bold', y=1.02)
        plt.tight_layout()
        plt.savefig(self.viz_dir / 'error_analysis.png', dpi=300, bbox_inches='tight')
        plt.close()
        print("✅ Created error analysis chart")
    
    def create_performance_heatmap(self):
        """Create a heatmap of model performance across different test categories"""
        fig, ax = plt.subplots(figsize=(14, 10))
        
        # Group by model and test_id to create a matrix
        pivot_data = self.df.pivot_table(
            index='model',
            columns='test_id',
            values='success',
            aggfunc='mean'
        ) * 100  # Convert to percentage
        
        # Create heatmap
        sns.heatmap(pivot_data, annot=True, fmt='.0f', cmap='RdYlGn',
                   vmin=0, vmax=100, center=50,
                   cbar_kws={'label': 'Success Rate (%)'},
                   linewidths=1, linecolor='black',
                   square=False, ax=ax)
        
        ax.set_xlabel('Test Case ID', fontsize=12, fontweight='bold')
        ax.set_ylabel('Language Model', fontsize=12, fontweight='bold')
        ax.set_title(f'🔥 Performance Heatmap - Session {self.session_id}',
                    fontsize=16, fontweight='bold', pad=20)
        
        # Rotate labels
        plt.setp(ax.get_xticklabels(), rotation=45, ha='right', fontsize=10)
        plt.setp(ax.get_yticklabels(), rotation=0, fontsize=10)
        
        plt.tight_layout()
        plt.savefig(self.viz_dir / 'performance_heatmap.png', dpi=300, bbox_inches='tight')
        plt.close()
        print("✅ Created performance heatmap")
    
    def create_summary_report(self):
        """Create a comprehensive summary image"""
        fig = plt.figure(figsize=(16, 20))
        gs = fig.add_gridspec(5, 2, height_ratios=[1, 2, 2, 2, 2], hspace=0.3, wspace=0.3)
        
        # Title section
        ax_title = fig.add_subplot(gs[0, :])
        ax_title.axis('off')
        ax_title.text(0.5, 0.5, f'📊 LLM Performance Report - Session {self.session_id}',
                     transform=ax_title.transAxes, ha='center', va='center',
                     fontsize=24, fontweight='bold')
        
        # Summary statistics
        ax_stats = fig.add_subplot(gs[1, :])
        ax_stats.axis('off')
        
        stats_text = f"""
        🎯 Best Performer: {self.metrics['best_performer']['model']} ({self.metrics['best_performer']['success_rate']:.1%})
        ⚡ Fastest Model: {self.metrics['fastest_model']['model']} ({self.metrics['fastest_model']['avg_time']:.2f}s)
        📈 Overall Success Rate: {self.metrics['overall_success_rate']:.1%}
        🔬 Total Tests Conducted: {len(self.df)}
        🤖 Models Tested: {len(self.metrics['by_model'])}
        📝 Test Cases Used: {len(self.df['test_id'].unique())}
        """
        
        ax_stats.text(0.5, 0.5, stats_text, transform=ax_stats.transAxes,
                     ha='center', va='center', fontsize=14,
                     bbox=dict(boxstyle='round,pad=1', facecolor='lightblue', alpha=0.3))
        
        # Top 5 performers table
        ax_top = fig.add_subplot(gs[2, 0])
        ax_top.axis('tight')
        ax_top.axis('off')
        
        top_models = sorted(self.metrics['by_model'].items(), 
                          key=lambda x: x[1]['success_rate'], reverse=True)[:5]
        
        table_data = [['Rank', 'Model', 'Success Rate', 'Avg Time']]
        for i, (model, data) in enumerate(top_models, 1):
            table_data.append([
                f'#{i}',
                model[:20],  # Truncate long names
                f"{data['success_rate']:.1%}",
                f"{data['avg_response_time']:.2f}s"
            ])
        
        table = ax_top.table(cellText=table_data, cellLoc='center', loc='center',
                           colWidths=[0.15, 0.45, 0.2, 0.2])
        table.auto_set_font_size(False)
        table.set_fontsize(11)
        table.scale(1, 2)
        
        # Style header row
        for i in range(4):
            table[(0, i)].set_facecolor('#4CAF50')
            table[(0, i)].set_text_props(weight='bold', color='white')
        
        ax_top.set_title('🏆 Top 5 Performers', fontsize=14, fontweight='bold', pad=10)
        
        # Bottom 5 performers table
        ax_bottom = fig.add_subplot(gs[2, 1])
        ax_bottom.axis('tight')
        ax_bottom.axis('off')
        
        bottom_models = sorted(self.metrics['by_model'].items(), 
                             key=lambda x: x[1]['success_rate'])[:5]
        
        table_data = [['Rank', 'Model', 'Success Rate', 'Avg Time']]
        for i, (model, data) in enumerate(bottom_models, 1):
            table_data.append([
                f'#{len(self.metrics["by_model"]) - 4 + i}',
                model[:20],
                f"{data['success_rate']:.1%}",
                f"{data['avg_response_time']:.2f}s"
            ])
        
        table = ax_bottom.table(cellText=table_data, cellLoc='center', loc='center',
                              colWidths=[0.15, 0.45, 0.2, 0.2])
        table.auto_set_font_size(False)
        table.set_fontsize(11)
        table.scale(1, 2)
        
        # Style header row
        for i in range(4):
            table[(0, i)].set_facecolor('#f44336')
            table[(0, i)].set_text_props(weight='bold', color='white')
        
        ax_bottom.set_title('📉 Bottom 5 Performers', fontsize=14, fontweight='bold', pad=10)
        
        # Mini success rate chart
        ax_mini1 = fig.add_subplot(gs[3, :])
        models = []
        rates = []
        for model, data in sorted(self.metrics['by_model'].items(), 
                                 key=lambda x: x[1]['success_rate'], reverse=True):
            models.append(model)
            rates.append(data['success_rate'] * 100)
        
        colors = ['#2ecc71' if r >= 70 else '#f39c12' if r >= 40 else '#e74c3c' for r in rates]
        ax_mini1.bar(range(len(models)), rates, color=colors, edgecolor='black', linewidth=0.5)
        ax_mini1.set_xticks(range(len(models)))
        ax_mini1.set_xticklabels(models, rotation=45, ha='right', fontsize=9)
        ax_mini1.set_ylabel('Success Rate (%)', fontsize=11, fontweight='bold')
        ax_mini1.set_title('Success Rates Across All Models', fontsize=12, fontweight='bold')
        ax_mini1.grid(True, alpha=0.3, axis='y')
        
        # Mini response time chart
        ax_mini2 = fig.add_subplot(gs[4, :])
        times = []
        for model in models:
            times.append(self.metrics['by_model'][model]['avg_response_time'])
        
        colors = ['#2ecc71' if t <= 2 else '#f39c12' if t <= 5 else '#e74c3c' for t in times]
        ax_mini2.bar(range(len(models)), times, color=colors, edgecolor='black', linewidth=0.5)
        ax_mini2.set_xticks(range(len(models)))
        ax_mini2.set_xticklabels(models, rotation=45, ha='right', fontsize=9)
        ax_mini2.set_ylabel('Avg Response Time (s)', fontsize=11, fontweight='bold')
        ax_mini2.set_title('Response Times Across All Models', fontsize=12, fontweight='bold')
        ax_mini2.grid(True, alpha=0.3, axis='y')
        
        plt.suptitle(f'Generated: {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}',
                    fontsize=10, y=0.02)
        
        plt.savefig(self.viz_dir / 'summary_report.png', dpi=300, bbox_inches='tight')
        plt.close()
        print("✅ Created summary report")
    
    def create_html_dashboard(self):
        """Create a simple HTML dashboard"""
        html_content = f"""
<!DOCTYPE html>
<html>
<head>
    <title>LLM Test Results - Session {self.session_id}</title>
    <style>
        body {{
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
            margin: 0;
            padding: 20px;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            min-height: 100vh;
        }}
        .container {{
            max-width: 1400px;
            margin: 0 auto;
            background: white;
            border-radius: 20px;
            padding: 30px;
            box-shadow: 0 20px 60px rgba(0,0,0,0.3);
        }}
        h1 {{
            color: #333;
            text-align: center;
            font-size: 2.5em;
            margin-bottom: 10px;
        }}
        .subtitle {{
            text-align: center;
            color: #666;
            font-size: 1.2em;
            margin-bottom: 30px;
        }}
        .stats {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(250px, 1fr));
            gap: 20px;
            margin: 30px 0;
        }}
        .stat-card {{
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            padding: 20px;
            border-radius: 15px;
            text-align: center;
            box-shadow: 0 5px 15px rgba(0,0,0,0.1);
        }}
        .stat-value {{
            font-size: 2em;
            font-weight: bold;
            margin: 10px 0;
        }}
        .stat-label {{
            font-size: 0.9em;
            opacity: 0.9;
        }}
        .chart-container {{
            margin: 30px 0;
            text-align: center;
        }}
        .chart-container img {{
            max-width: 100%;
            border-radius: 10px;
            box-shadow: 0 5px 15px rgba(0,0,0,0.1);
            margin: 10px 0;
        }}
        h2 {{
            color: #333;
            margin-top: 40px;
            border-bottom: 3px solid #667eea;
            padding-bottom: 10px;
        }}
        .footer {{
            text-align: center;
            margin-top: 40px;
            color: #666;
            font-size: 0.9em;
        }}
    </style>
</head>
<body>
    <div class="container">
        <h1>🚀 LLM Performance Dashboard</h1>
        <div class="subtitle">Session: {self.session_id} | Generated: {datetime.now().strftime("%Y-%m-%d %H:%M")}</div>
        
        <div class="stats">
            <div class="stat-card">
                <div class="stat-label">🏆 Best Performer</div>
                <div class="stat-value">{self.metrics['best_performer']['model']}</div>
                <div class="stat-label">{self.metrics['best_performer']['success_rate']:.1%} Success Rate</div>
            </div>
            <div class="stat-card">
                <div class="stat-label">⚡ Fastest Model</div>
                <div class="stat-value">{self.metrics['fastest_model']['model']}</div>
                <div class="stat-label">{self.metrics['fastest_model']['avg_time']:.2f}s Average</div>
            </div>
            <div class="stat-card">
                <div class="stat-label">📊 Overall Success</div>
                <div class="stat-value">{self.metrics['overall_success_rate']:.1%}</div>
                <div class="stat-label">Across All Models</div>
            </div>
            <div class="stat-card">
                <div class="stat-label">🔬 Total Tests</div>
                <div class="stat-value">{len(self.df)}</div>
                <div class="stat-label">{len(self.metrics['by_model'])} Models × {len(self.df['test_id'].unique())} Cases</div>
            </div>
        </div>
        
        <h2>📈 Performance Visualizations</h2>
        
        <div class="chart-container">
            <h3>Success Rates Comparison</h3>
            <img src="success_rates.png" alt="Success Rates">
        </div>
        
        <div class="chart-container">
            <h3>Response Time Distribution</h3>
            <img src="response_times.png" alt="Response Times">
        </div>
        
        <div class="chart-container">
            <h3>Error Analysis</h3>
            <img src="error_analysis.png" alt="Error Analysis">
        </div>
        
        <div class="chart-container">
            <h3>Performance Heatmap</h3>
            <img src="performance_heatmap.png" alt="Performance Heatmap">
        </div>
        
        <div class="chart-container">
            <h3>Comprehensive Summary</h3>
            <img src="summary_report.png" alt="Summary Report">
        </div>
        
        <div class="footer">
            <p>Generated by Chashka Test Suite | View raw data in: data/cleaned/session_{self.session_id}/</p>
        </div>
    </div>
</body>
</html>
        """
        
        html_path = self.viz_dir / 'dashboard.html'
        with open(html_path, 'w') as f:
            f.write(html_content)
        
        print(f"✅ Created HTML dashboard: {html_path}")
    
    def generate_all_visualizations(self):
        """Generate all visualizations"""
        print("\n🎨 Generating visualizations...")
        
        self.create_success_rate_chart()
        self.create_response_time_chart()
        self.create_error_analysis_chart()
        self.create_performance_heatmap()
        self.create_summary_report()
        self.create_html_dashboard()
        
        print(f"\n✨ All visualizations saved to: {self.viz_dir}")
        print(f"📂 Open {self.viz_dir / 'dashboard.html'} in your browser to view the dashboard")
        
        # Also save a quick summary text file
        summary_path = self.viz_dir / 'summary.txt'
        with open(summary_path, 'w') as f:
            f.write(f"LLM Test Results Summary - Session {self.session_id}\n")
            f.write("=" * 60 + "\n\n")
            f.write(f"Best Performer: {self.metrics['best_performer']['model']} ")
            f.write(f"({self.metrics['best_performer']['success_rate']:.1%})\n")
            f.write(f"Fastest Model: {self.metrics['fastest_model']['model']} ")
            f.write(f"({self.metrics['fastest_model']['avg_time']:.2f}s)\n")
            f.write(f"Overall Success Rate: {self.metrics['overall_success_rate']:.1%}\n")
            f.write(f"Total Tests: {len(self.df)}\n")
            f.write(f"Models Tested: {len(self.metrics['by_model'])}\n")
            f.write(f"Test Cases: {len(self.df['test_id'].unique())}\n\n")
            
            f.write("Model Performance Details:\n")
            f.write("-" * 40 + "\n")
            for model, data in sorted(self.metrics['by_model'].items(), 
                                     key=lambda x: x[1]['success_rate'], reverse=True):
                f.write(f"{model:30s} | Success: {data['success_rate']:6.1%} | ")
                f.write(f"Avg Time: {data['avg_response_time']:5.2f}s | ")
                f.write(f"Tests: {data['total_tests']:3d}\n")
        
        print(f"📄 Summary text saved to: {summary_path}")


def main():
    """Main entry point"""
    parser = argparse.ArgumentParser(description='Generate visualizations from test results')
    parser.add_argument('--session', type=str, help='Session ID to visualize (uses latest if not specified)')
    args = parser.parse_args()
    
    try:
        visualizer = ResultVisualizer(session_id=args.session)
        visualizer.generate_all_visualizations()
        
        print("\n🎉 Visualization complete!")
        print(f"🌐 To view the dashboard, run:")
        print(f"   python -m http.server 8000 --directory {visualizer.viz_dir}")
        print(f"   Then open: http://localhost:8000/dashboard.html")
        
    except Exception as e:
        print(f"❌ Error: {e}")
        return 1
    
    return 0


if __name__ == "__main__":
    exit(main())