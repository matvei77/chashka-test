#!/usr/bin/env python3
"""
Simplified Visualization Script - Generate charts and dashboard from test results
"""

import json
import argparse
from pathlib import Path
from datetime import datetime
import matplotlib.pyplot as plt
import seaborn as sns
import pandas as pd
import numpy as np
from typing import Dict, Optional

# Set style
plt.style.use('seaborn-v0_8-darkgrid')
sns.set_palette("husl")

class Visualizer:
    def __init__(self, session_id: Optional[str] = None):
        self.data_dir = Path("data")
        
        # Find latest session if not specified
        if not session_id:
            cleaned_dir = self.data_dir / "cleaned"
            sessions = sorted([d.name for d in cleaned_dir.iterdir() if d.is_dir()])
            if sessions:
                session_id = sessions[-1].replace("session_", "")
                print(f"📊 Using latest session: {session_id}")
            else:
                raise ValueError("No sessions found")
        
        self.session_id = session_id
        self.session_dir = self.data_dir / "cleaned" / f"session_{session_id}"
        self.viz_dir = self.data_dir / "visualizations" / f"session_{session_id}"
        self.viz_dir.mkdir(parents=True, exist_ok=True)
        
        # Load data
        self.load_data()
    
    def load_data(self):
        """Load results from session"""
        results_file = self.session_dir / "results.json"
        if not results_file.exists():
            raise FileNotFoundError(f"Results not found: {results_file}")
        
        with open(results_file, "r", encoding="utf-8") as f:
            self.data = json.load(f)
        
        self.df = pd.DataFrame(self.data["results"])
        self.metrics = self.data["metrics"]
        self.summary = self.data["summary"]
        self.params = self.data.get("parameters", {})
        
        print(f"✓ Loaded {len(self.df)} test results")
        print(f"  Temperature: {self.params.get('temperature', 'N/A')}")
        print(f"  Max tokens: {self.params.get('max_tokens', 'N/A')}")
    
    def create_success_chart(self):
        """Success rate comparison chart"""
        fig, ax = plt.subplots(figsize=(12, 8))
        
        # Prepare data
        models = []
        success_rates = []
        colors = []
        
        for model, data in sorted(self.metrics["by_model"].items(), 
                                  key=lambda x: x[1]["success_rate"], reverse=True):
            models.append(model)
            rate = data["success_rate"] * 100
            success_rates.append(rate)
            
            # Color by performance
            if rate >= 70:
                colors.append('#2ecc71')
            elif rate >= 40:
                colors.append('#f39c12')
            elif rate >= 20:
                colors.append('#e67e22')
            else:
                colors.append('#e74c3c')
        
        # Create bars
        bars = ax.bar(range(len(models)), success_rates, color=colors, edgecolor='black', linewidth=1.5)
        
        # Customize
        ax.set_xlabel('Model', fontsize=14, fontweight='bold')
        ax.set_ylabel('Success Rate (%)', fontsize=14, fontweight='bold')
        ax.set_title(f'Model Performance - Session {self.session_id}', fontsize=16, fontweight='bold', pad=20)
        ax.set_xticks(range(len(models)))
        ax.set_xticklabels(models, rotation=45, ha='right')
        ax.set_ylim(0, max(success_rates) + 10 if success_rates else 100)
        
        # Add value labels
        for bar, rate in zip(bars, success_rates):
            height = bar.get_height()
            ax.text(bar.get_x() + bar.get_width()/2., height + 1,
                   f'{rate:.1f}%', ha='center', va='bottom', fontweight='bold')
        
        # Add match type breakdown
        y_offset = -15
        for i, model in enumerate(models):
            match_types = self.metrics["by_model"][model]["match_types"]
            if match_types:
                text = " | ".join([f"{k}: {v}" for k, v in match_types.items() if v > 0 and k != "no_match"])
                if text:
                    ax.text(i, y_offset, text, ha='center', va='top', fontsize=8, alpha=0.7)
        
        ax.grid(True, alpha=0.3, axis='y')
        plt.tight_layout()
        plt.savefig(self.viz_dir / 'success_rates.png', dpi=150, bbox_inches='tight')
        plt.close()
    
    def create_response_time_chart(self):
        """Response time distribution"""
        fig, ax = plt.subplots(figsize=(12, 8))
        
        # Filter out errors
        df_clean = self.df[self.df['error'].isna()].copy()
        
        if len(df_clean) == 0:
            ax.text(0.5, 0.5, 'No successful responses', ha='center', va='center', fontsize=16)
        else:
            # Box plot
            models = df_clean['model'].unique()
            data_to_plot = [df_clean[df_clean['model'] == m]['response_time'].values for m in models]
            
            bp = ax.boxplot(data_to_plot, labels=models, patch_artist=True, showmeans=True)
            
            # Color boxes
            colors = plt.cm.viridis(np.linspace(0, 1, len(models)))
            for patch, color in zip(bp['boxes'], colors):
                patch.set_facecolor(color)
                patch.set_alpha(0.7)
            
            # Customize
            ax.set_xlabel('Model', fontsize=14, fontweight='bold')
            ax.set_ylabel('Response Time (seconds)', fontsize=14, fontweight='bold')
            ax.set_title(f'Response Time Distribution - Session {self.session_id}', 
                        fontsize=16, fontweight='bold', pad=20)
            plt.xticks(rotation=45, ha='right')
            
            # Add mean values
            for i, model in enumerate(models):
                mean_time = df_clean[df_clean['model'] == model]['response_time'].mean()
                ax.text(i + 1, ax.get_ylim()[1] * 0.95, f'μ={mean_time:.2f}s',
                       ha='center', va='top', fontsize=9, fontweight='bold')
        
        ax.grid(True, alpha=0.3, axis='y')
        plt.tight_layout()
        plt.savefig(self.viz_dir / 'response_times.png', dpi=150, bbox_inches='tight')
        plt.close()
    
    def create_cost_analysis(self):
        """Cost and efficiency analysis"""
        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(16, 8))
        
        # Chart 1: Total cost per model
        models = []
        costs = []
        
        for model, data in sorted(self.metrics["by_model"].items(), 
                                  key=lambda x: x[1].get("total_cost", 0), reverse=True):
            models.append(model)
            costs.append(data.get("total_cost", 0))
        
        colors = ['#e74c3c' if c > 0.001 else '#f39c12' if c > 0.0001 else '#2ecc71' for c in costs]
        bars = ax1.barh(range(len(models)), costs, color=colors, edgecolor='black', linewidth=1.5)
        
        ax1.set_yticks(range(len(models)))
        ax1.set_yticklabels(models)
        ax1.set_xlabel('Total Cost ($)', fontsize=12, fontweight='bold')
        ax1.set_title('Total Cost by Model', fontsize=14, fontweight='bold')
        
        # Add value labels
        for bar, cost in zip(bars, costs):
            width = bar.get_width()
            label = f'${cost:.6f}' if cost > 0 else 'FREE'
            ax1.text(width + max(costs) * 0.01 if costs else 0.0001, 
                    bar.get_y() + bar.get_height()/2,
                    label, ha='left', va='center', fontweight='bold')
        
        ax1.grid(True, alpha=0.3, axis='x')
        
        # Chart 2: Cost vs Success Rate scatter
        success_rates = []
        costs = []
        models = []
        sizes = []
        
        for model, data in self.metrics["by_model"].items():
            success_rates.append(data["success_rate"] * 100)
            costs.append(data.get("total_cost", 0))
            models.append(model)
            sizes.append(data["total_tests"] * 50)
        
        scatter = ax2.scatter(costs, success_rates, s=sizes, alpha=0.7, 
                            c=success_rates, cmap='RdYlGn', edgecolors='black', linewidth=1)
        
        # Add model labels
        for i, model in enumerate(models):
            ax2.annotate(model, (costs[i], success_rates[i]), 
                        xytext=(5, 5), textcoords='offset points', fontsize=9)
        
        ax2.set_xlabel('Total Cost ($)', fontsize=12, fontweight='bold')
        ax2.set_ylabel('Success Rate (%)', fontsize=12, fontweight='bold')
        ax2.set_title('Cost vs Performance', fontsize=14, fontweight='bold')
        ax2.grid(True, alpha=0.3)
        
        # Add ideal zone
        if costs and success_rates:
            ax2.axhspan(60, 100, xmax=0.3, alpha=0.1, color='green', label='Ideal Zone')
        
        plt.suptitle(f'Cost Analysis - Session {self.session_id}', fontsize=16, fontweight='bold', y=1.02)
        plt.tight_layout()
        plt.savefig(self.viz_dir / 'cost_analysis.png', dpi=150, bbox_inches='tight')
        plt.close()
    
    def create_summary_report(self):
        """Create a comprehensive summary chart"""
        fig = plt.figure(figsize=(16, 10))
        gs = fig.add_gridspec(3, 3, height_ratios=[1, 2, 2], hspace=0.3, wspace=0.3)
        
        # Title
        ax_title = fig.add_subplot(gs[0, :])
        ax_title.axis('off')
        ax_title.text(0.5, 0.5, f'LLM Test Results - Session {self.session_id}',
                     ha='center', va='center', fontsize=20, fontweight='bold')
        
        # Key metrics
        ax_metrics = fig.add_subplot(gs[1, :])
        ax_metrics.axis('off')
        
        metrics_text = f"""
🏆 Best Model: {self.metrics.get('best_performer', {}).get('model', 'N/A')} ({self.metrics.get('best_performer', {}).get('success_rate', 0):.1%})
⚡ Fastest: {self.metrics.get('fastest_model', {}).get('model', 'N/A')} ({self.metrics.get('fastest_model', {}).get('avg_time', 0):.2f}s)
📊 Overall Success: {self.metrics.get('overall_success_rate', 0):.1%} | Total Tests: {self.summary['total_tests']}
💰 Total Cost: ${self.metrics.get('total_cost', 0):.4f} | Tokens: {self.metrics.get('total_tokens', 0):,}
🌡️ Temperature: {self.params.get('temperature', 'N/A')} | Max Tokens: {self.params.get('max_tokens', 'N/A')}
"""
        
        ax_metrics.text(0.5, 0.5, metrics_text, ha='center', va='center', fontsize=14,
                       bbox=dict(boxstyle='round,pad=1', facecolor='lightblue', alpha=0.3))
        
        # Model comparison table
        ax_table = fig.add_subplot(gs[2, :])
        ax_table.axis('tight')
        ax_table.axis('off')
        
        # Prepare table data
        table_data = [['Model', 'Success Rate', 'Avg Time', 'Tests', 'Cost', 'Errors']]
        for model, data in sorted(self.metrics['by_model'].items(), 
                                 key=lambda x: x[1]['success_rate'], reverse=True):
            table_data.append([
                model[:25],
                f"{data['success_rate']:.1%}",
                f"{data['avg_response_time']:.2f}s",
                str(data['total_tests']),
                f"${data.get('total_cost', 0):.6f}",
                str(data['error_count'])
            ])
        
        table = ax_table.table(cellText=table_data, cellLoc='center', loc='center',
                              colWidths=[0.3, 0.15, 0.15, 0.1, 0.2, 0.1])
        table.auto_set_font_size(False)
        table.set_fontsize(11)
        table.scale(1, 2)
        
        # Style header
        for i in range(6):
            table[(0, i)].set_facecolor('#4CAF50')
            table[(0, i)].set_text_props(weight='bold', color='white')
        
        # Color rows by performance
        for i in range(1, len(table_data)):
            success_rate = float(table_data[i][1].strip('%')) / 100
            if success_rate >= 0.6:
                color = '#c8e6c9'
            elif success_rate >= 0.3:
                color = '#fff9c4'
            else:
                color = '#ffcdd2'
            for j in range(6):
                table[(i, j)].set_facecolor(color)
        
        plt.suptitle(f'Generated: {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}',
                    fontsize=10, y=0.02)
        
        plt.savefig(self.viz_dir / 'summary_report.png', dpi=150, bbox_inches='tight')
        plt.close()
    
    def create_html_dashboard(self):
        """Create simple HTML dashboard"""
        html_content = f"""
<!DOCTYPE html>
<html>
<head>
    <title>Chashka Results - {self.session_id}</title>
    <style>
        body {{
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
            margin: 0;
            padding: 20px;
            background: #f5f5f5;
        }}
        .container {{
            max-width: 1200px;
            margin: 0 auto;
            background: white;
            border-radius: 10px;
            padding: 30px;
            box-shadow: 0 2px 10px rgba(0,0,0,0.1);
        }}
        h1 {{
            color: #333;
            text-align: center;
            margin-bottom: 10px;
        }}
        .subtitle {{
            text-align: center;
            color: #666;
            margin-bottom: 30px;
        }}
        .metrics {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
            gap: 20px;
            margin: 30px 0;
        }}
        .metric {{
            background: #f8f9fa;
            padding: 20px;
            border-radius: 8px;
            text-align: center;
            border: 1px solid #e9ecef;
        }}
        .metric-value {{
            font-size: 24px;
            font-weight: bold;
            color: #007bff;
            margin: 5px 0;
        }}
        .metric-label {{
            color: #666;
            font-size: 14px;
        }}
        .chart {{
            margin: 30px 0;
            text-align: center;
        }}
        .chart img {{
            max-width: 100%;
            border-radius: 8px;
            box-shadow: 0 2px 8px rgba(0,0,0,0.1);
        }}
        .footer {{
            text-align: center;
            margin-top: 40px;
            color: #666;
            font-size: 14px;
        }}
    </style>
</head>
<body>
    <div class="container">
        <h1>🧪 Chashka Test Results</h1>
        <div class="subtitle">Session: {self.session_id} | {datetime.now().strftime("%Y-%m-%d %H:%M")}</div>
        
        <div class="metrics">
            <div class="metric">
                <div class="metric-label">Best Model</div>
                <div class="metric-value">{self.metrics.get('best_performer', {}).get('model', 'N/A')}</div>
                <div class="metric-label">{self.metrics.get('best_performer', {}).get('success_rate', 0):.1%} success</div>
            </div>
            <div class="metric">
                <div class="metric-label">Overall Success</div>
                <div class="metric-value">{self.metrics.get('overall_success_rate', 0):.1%}</div>
                <div class="metric-label">{self.summary['total_tests']} tests</div>
            </div>
            <div class="metric">
                <div class="metric-label">Total Cost</div>
                <div class="metric-value">${self.metrics.get('total_cost', 0):.4f}</div>
                <div class="metric-label">{self.metrics.get('total_tokens', 0):,} tokens</div>
            </div>
            <div class="metric">
                <div class="metric-label">Temperature</div>
                <div class="metric-value">{self.params.get('temperature', 'N/A')}</div>
                <div class="metric-label">Max {self.params.get('max_tokens', 'N/A')} tokens</div>
            </div>
        </div>
        
        <div class="chart">
            <h2>📊 Performance Comparison</h2>
            <img src="success_rates.png" alt="Success Rates">
        </div>
        
        <div class="chart">
            <h2>⏱️ Response Times</h2>
            <img src="response_times.png" alt="Response Times">
        </div>
        
        <div class="chart">
            <h2>💰 Cost Analysis</h2>
            <img src="cost_analysis.png" alt="Cost Analysis">
        </div>
        
        <div class="chart">
            <h2>📋 Summary Report</h2>
            <img src="summary_report.png" alt="Summary Report">
        </div>
        
        <div class="footer">
            <p>Generated by Chashka Test Suite | <a href="../../../cleaned/session_{self.session_id}/results.json">View Raw Data</a></p>
        </div>
    </div>
</body>
</html>
        """
        
        with open(self.viz_dir / 'dashboard.html', 'w') as f:
            f.write(html_content)
    
    def generate_all(self):
        """Generate all visualizations"""
        print("\n🎨 Generating visualizations...")
        
        self.create_success_chart()
        print("✓ Success rates chart")
        
        self.create_response_time_chart()
        print("✓ Response times chart")
        
        self.create_cost_analysis()
        print("✓ Cost analysis charts")
        
        self.create_summary_report()
        print("✓ Summary report")
        
        self.create_html_dashboard()
        print("✓ HTML dashboard")
        
        # Save text summary
        summary_path = self.viz_dir / 'summary.txt'
        with open(summary_path, 'w') as f:
            f.write(f"Chashka Test Results - Session {self.session_id}\n")
            f.write("=" * 50 + "\n\n")
            f.write(f"Date: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
            f.write(f"Temperature: {self.params.get('temperature', 'N/A')}\n")
            f.write(f"Max Tokens: {self.params.get('max_tokens', 'N/A')}\n\n")
            f.write(f"Best Model: {self.metrics.get('best_performer', {}).get('model', 'N/A')} ")
            f.write(f"({self.metrics.get('best_performer', {}).get('success_rate', 0):.1%})\n")
            f.write(f"Overall Success Rate: {self.metrics.get('overall_success_rate', 0):.1%}\n")
            f.write(f"Total Tests: {self.summary['total_tests']}\n")
            f.write(f"Total Cost: ${self.metrics.get('total_cost', 0):.4f}\n\n")
            
            f.write("Model Performance:\n")
            f.write("-" * 50 + "\n")
            for model, data in sorted(self.metrics['by_model'].items(), 
                                     key=lambda x: x[1]['success_rate'], reverse=True):
                f.write(f"{model:30s} | Success: {data['success_rate']:6.1%} | ")
                f.write(f"Time: {data['avg_response_time']:5.2f}s | ")
                f.write(f"Cost: ${data.get('total_cost', 0):.6f}\n")
        
        print(f"\n✨ All visualizations saved to: {self.viz_dir}")
        print(f"🌐 Open {self.viz_dir / 'dashboard.html'} in your browser")

def main():
    parser = argparse.ArgumentParser(description="Visualize test results")
    parser.add_argument("--session", type=str, help="Session ID (uses latest if not specified)")
    
    args = parser.parse_args()
    
    try:
        viz = Visualizer(session_id=args.session)
        viz.generate_all()
    except Exception as e:
        print(f"❌ Error: {e}")
        return 1
    
    return 0

if __name__ == "__main__":
    exit(main())