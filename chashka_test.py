#!/usr/bin/env python3
"""
Chashka Test Suite - Comprehensive LLM Testing for Spatial and Logical Reasoning
Tests various LLMs using OpenRouter API with beautiful visualization support
"""

import argparse
import asyncio
import json
import os
import sys
import time
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Tuple
from rich.console import Console
from rich.progress import Progress, SpinnerColumn, TextColumn, BarColumn
from rich.table import Table
from rich.panel import Panel
from rich import print as rprint
import yaml
from dotenv import load_dotenv

load_dotenv()

# Import our modules
from llm_handler import LLMHandler, ModelConfig
from test_cases import TestCase, TestSuite, TestCategory
from results_analyzer import ResultsAnalyzer, TestResult
from visualizer import ChartGenerator
from storage import ResultStorage, create_permanent_storage

console = Console()

class ChashkaTestRunner:
    """Main test runner for Chashka LLM Test Suite"""
    
    def __init__(
        self,
        api_key: str,
        models: List[str],
        retries: int = 3,
        timeout: int = 30,
        generate_charts: bool = True,
        output_dir: str = "results",
        verbose: bool = False
    ):
        self.api_key = api_key
        self.models = models
        self.retries = retries
        self.timeout = timeout
        self.generate_charts = generate_charts
        self.output_dir = Path(output_dir)
        self.verbose = verbose
        
        # Create output directory
        self.output_dir.mkdir(parents=True, exist_ok=True)
        
        # Initialize components
        self.llm_handler = LLMHandler(api_key, max_retries=retries, timeout=timeout)
        self.test_suite = TestSuite()
        self.analyzer = ResultsAnalyzer()
        self.results: Dict[str, List[TestResult]] = {}
        
        # Session info
        self.session_id = datetime.now().strftime("%Y%m%d_%H%M%S")
        self.session_dir = self.output_dir / f"session_{self.session_id}"
        self.session_dir.mkdir(parents=True, exist_ok=True)
        
        # Initialize storage
        self.storage = ResultStorage(self.session_dir)
        
        # Save session metadata
        self.storage.save_session_metadata(
            session_id=self.session_id,
            models=self.models,
            config={
                "retries": retries,
                "timeout": timeout,
                "generate_charts": generate_charts,
                "output_dir": str(output_dir),
                "verbose": verbose
            },
            total_tests=len(self.test_suite.get_all_tests())
        )
    
    def load_custom_tests(self, test_file: str) -> None:
        """Load custom test cases from YAML file"""
        if not test_file:
            return
        
        with open(test_file, 'r') as f:
            custom_tests = yaml.safe_load(f)
        
        for test in custom_tests.get('tests', []):
            self.test_suite.add_custom_test(TestCase(**test))
        
        console.print(f"[green]✓ Loaded {len(custom_tests.get('tests', []))} custom tests[/green]")
    
    async def run_single_test(
        self,
        model: str,
        test_case: TestCase,
        progress: Optional[Progress] = None,
        task_id: Optional[int] = None
    ) -> TestResult:
        """Run a single test case for a model"""
        start_time = time.time()
        
        try:
            # Get LLM response
            response = await self.llm_handler.get_completion(
                model=model,
                prompt=test_case.get_prompt(),
                max_tokens=test_case.max_tokens
            )
            
            # Evaluate response
            is_correct = test_case.evaluate_response(response)
            confidence = test_case.get_confidence_score(response)
            response_time = time.time() - start_time
            tokens_used = len(response.split())  # Rough estimate
            
            # Save to persistent storage
            self.storage.save_raw_response(
                session_id=self.session_id,
                model=model,
                test_id=test_case.id,
                test_category=test_case.category.value,
                question=test_case.question,
                expected_answer=test_case.answer,
                raw_response=response,
                processed_response=response.strip(),
                correct=is_correct,
                confidence=confidence,
                response_time=response_time,
                tokens_used=tokens_used
            )
            
            result = TestResult(
                model=model,
                test_id=test_case.id,
                test_category=test_case.category.value,
                response=response,
                correct=is_correct,
                confidence=confidence,
                response_time=response_time,
                tokens_used=tokens_used,
                timestamp=datetime.now().isoformat()
            )
            
            if progress and task_id is not None:
                progress.advance(task_id)
            
            return result
            
        except Exception as e:
            if self.verbose:
                console.print(f"[red]Error testing {model} on {test_case.id}: {str(e)}[/red]")
            
            response_time = time.time() - start_time
            error_str = str(e)
            
            # Save error to persistent storage
            self.storage.save_raw_response(
                session_id=self.session_id,
                model=model,
                test_id=test_case.id,
                test_category=test_case.category.value,
                question=test_case.question,
                expected_answer=test_case.answer,
                raw_response="",
                processed_response="",
                correct=False,
                confidence=0.0,
                response_time=response_time,
                tokens_used=0,
                error=error_str
            )
            
            return TestResult(
                model=model,
                test_id=test_case.id,
                test_category=test_case.category.value,
                response="",
                correct=False,
                confidence=0.0,
                response_time=response_time,
                tokens_used=0,
                error=error_str,
                timestamp=datetime.now().isoformat()
            )
    
    async def run_model_tests(self, model: str, progress: Progress, task_id: int) -> List[TestResult]:
        """Run all tests for a single model"""
        model_results = []
        test_cases = self.test_suite.get_all_tests()
        
        for test_case in test_cases:
            result = await self.run_single_test(model, test_case, progress, task_id)
            model_results.append(result)
            
            if self.verbose:
                status = "✓" if result.correct else "✗"
                console.print(f"  [{status}] {test_case.id}: {result.correct}")
        
        return model_results
    
    async def run_all_tests(self) -> None:
        """Run all tests for all models"""
        console.print(Panel.fit("🚀 Starting Chashka Test Suite", style="bold blue"))
        
        # Display test configuration
        config_table = Table(title="Test Configuration")
        config_table.add_column("Parameter", style="cyan")
        config_table.add_column("Value", style="green")
        
        config_table.add_row("Models", ", ".join(self.models))
        config_table.add_row("Total Tests", str(len(self.test_suite.get_all_tests())))
        config_table.add_row("Max Retries", str(self.retries))
        config_table.add_row("Timeout", f"{self.timeout}s")
        config_table.add_row("Generate Charts", "Yes" if self.generate_charts else "No")
        config_table.add_row("Session ID", self.session_id)
        
        console.print(config_table)
        console.print()
        
        # Run tests with progress bar
        total_tests = len(self.models) * len(self.test_suite.get_all_tests())
        
        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            BarColumn(),
            TextColumn("[progress.percentage]{task.percentage:>3.0f}%"),
            console=console
        ) as progress:
            
            tasks = []
            for model in self.models:
                task_id = progress.add_task(
                    f"Testing {model}",
                    total=len(self.test_suite.get_all_tests())
                )
                tasks.append((model, task_id))
            
            # Run tests concurrently for all models
            results_tasks = []
            for model, task_id in tasks:
                results_tasks.append(self.run_model_tests(model, progress, task_id))
            
            all_results = await asyncio.gather(*results_tasks)
            
            # Store results
            for (model, _), model_results in zip(tasks, all_results):
                self.results[model] = model_results
    
    def analyze_results(self) -> Dict:
        """Analyze test results"""
        console.print("\n[bold cyan]📊 Analyzing Results...[/bold cyan]")
        
        analysis = {}
        
        for model, results in self.results.items():
            model_analysis = self.analyzer.analyze_model_results(model, results)
            analysis[model] = model_analysis
            
            # Display summary
            console.print(f"\n[bold]{model}[/bold]")
            console.print(f"  Accuracy: {model_analysis['accuracy']:.2%}")
            console.print(f"  Avg Response Time: {model_analysis['avg_response_time']:.2f}s")
            console.print(f"  Avg Confidence: {model_analysis['avg_confidence']:.2%}")
            
            # Category breakdown
            if model_analysis.get('category_scores'):
                console.print("  Category Performance:")
                for category, score in model_analysis['category_scores'].items():
                    console.print(f"    {category}: {score:.2%}")
        
        return analysis
    
    def save_results(self, analysis: Dict) -> None:
        """Save results to JSON file"""
        results_file = self.session_dir / "results.json"
        
        output_data = {
            "session_id": self.session_id,
            "timestamp": datetime.now().isoformat(),
            "configuration": {
                "models": self.models,
                "retries": self.retries,
                "timeout": self.timeout,
                "total_tests": len(self.test_suite.get_all_tests())
            },
            "raw_results": {
                model: [result.__dict__ for result in results]
                for model, results in self.results.items()
            },
            "analysis": analysis
        }
        
        with open(results_file, 'w') as f:
            json.dump(output_data, f, indent=2, default=str)
        
        console.print(f"\n[green]✓ Results saved to {results_file}[/green]")
    
    def generate_visualizations(self, analysis: Dict) -> None:
        """Generate visualization charts"""
        if not self.generate_charts:
            return
        
        console.print("\n[bold cyan]📈 Generating Visualizations...[/bold cyan]")
        
        visualizer = ChartGenerator(self.session_dir)
        
        # Generate various charts
        charts_generated = []
        
        # Overall accuracy comparison
        if visualizer.create_accuracy_comparison(analysis):
            charts_generated.append("accuracy_comparison.html")
        
        # Response time comparison
        if visualizer.create_response_time_chart(self.results):
            charts_generated.append("response_times.html")
        
        # Category performance heatmap
        if visualizer.create_category_heatmap(analysis):
            charts_generated.append("category_heatmap.html")
        
        # Confidence distribution
        if visualizer.create_confidence_distribution(self.results):
            charts_generated.append("confidence_distribution.html")
        
        # Generate combined dashboard
        if visualizer.create_dashboard(analysis, self.results):
            charts_generated.append("dashboard.html")
        
        if charts_generated:
            console.print(f"[green]✓ Generated {len(charts_generated)} visualizations[/green]")
            for chart in charts_generated:
                console.print(f"  - {self.session_dir / chart}")
        else:
            console.print("[yellow]⚠ No visualizations generated[/yellow]")
    
    async def run(self) -> None:
        """Main execution method"""
        try:
            # Run tests
            await self.run_all_tests()
            
            # Analyze results
            analysis = self.analyze_results()
            
            # Save results
            self.save_results(analysis)
            
            # Generate visualizations
            if self.generate_charts:
                self.generate_visualizations(analysis)
            
            # Display final summary
            self.display_summary(analysis)
            
        except KeyboardInterrupt:
            console.print("\n[yellow]Test suite interrupted by user[/yellow]")
            sys.exit(1)
        except Exception as e:
            console.print(f"\n[red]Error: {str(e)}[/red]")
            if self.verbose:
                import traceback
                console.print(traceback.format_exc())
            sys.exit(1)
    
    def display_summary(self, analysis: Dict) -> None:
        """Display final summary table"""
        console.print("\n" + "="*60)
        console.print(Panel.fit("🏆 Final Results Summary", style="bold green"))
        
        # Create summary table
        summary_table = Table(title="Model Performance Comparison")
        summary_table.add_column("Model", style="cyan")
        summary_table.add_column("Accuracy", style="green")
        summary_table.add_column("Avg Time", style="yellow")
        summary_table.add_column("Confidence", style="blue")
        summary_table.add_column("Grade", style="magenta")
        
        # Sort models by accuracy
        sorted_models = sorted(
            analysis.items(),
            key=lambda x: x[1]['accuracy'],
            reverse=True
        )
        
        for rank, (model, stats) in enumerate(sorted_models, 1):
            # Determine grade
            accuracy = stats['accuracy']
            if accuracy >= 0.9:
                grade = "A+"
            elif accuracy >= 0.8:
                grade = "A"
            elif accuracy >= 0.7:
                grade = "B"
            elif accuracy >= 0.6:
                grade = "C"
            else:
                grade = "F"
            
            # Add rank emoji for top 3
            rank_emoji = ""
            if rank == 1:
                rank_emoji = "🥇 "
            elif rank == 2:
                rank_emoji = "🥈 "
            elif rank == 3:
                rank_emoji = "🥉 "
            
            summary_table.add_row(
                f"{rank_emoji}{model}",
                f"{stats['accuracy']:.1%}",
                f"{stats['avg_response_time']:.2f}s",
                f"{stats['avg_confidence']:.1%}",
                grade
            )
        
        console.print(summary_table)
        console.print(f"\n[bold green]✨ Test suite completed successfully![/bold green]")
        console.print(f"[dim]Results saved in: {self.session_dir}[/dim]")


def main():
    """Main entry point"""
    parser = argparse.ArgumentParser(
        description="Chashka Test Suite - Comprehensive LLM Testing for Spatial and Logical Reasoning",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  %(prog)s --models claude-3-haiku gpt-3.5-turbo --retries 3
  %(prog)s --models llama-3.1-70b --no-charts --verbose
  %(prog)s --config config.yaml --generate-charts
  %(prog)s --list-models
        """
    )
    
    # Model selection
    parser.add_argument(
        '--models', '-m',
        nargs='+',
        help='List of models to test (e.g., claude-3-haiku gpt-4)'
    )
    
    parser.add_argument(
        '--config', '-c',
        type=str,
        help='Path to configuration YAML file'
    )
    
    # Test configuration
    parser.add_argument(
        '--retries', '-r',
        type=int,
        default=3,
        help='Number of retries for failed requests (default: 3)'
    )
    
    parser.add_argument(
        '--timeout', '-t',
        type=int,
        default=30,
        help='Timeout for each request in seconds (default: 30)'
    )
    
    parser.add_argument(
        '--custom-tests',
        type=str,
        help='Path to custom test cases YAML file'
    )
    
    # Output options
    parser.add_argument(
        '--output-dir', '-o',
        type=str,
        default='results',
        help='Output directory for results (default: results)'
    )
    
    parser.add_argument(
        '--generate-charts',
        action='store_true',
        default=True,
        help='Generate visualization charts (default: True)'
    )
    
    parser.add_argument(
        '--no-charts',
        action='store_true',
        help='Skip chart generation'
    )
    
    # Other options
    parser.add_argument(
        '--verbose', '-v',
        action='store_true',
        help='Enable verbose output'
    )
    
    parser.add_argument(
        '--list-models',
        action='store_true',
        help='List available models and exit'
    )
    
    parser.add_argument(
        '--api-key',
        type=str,
        help='OpenRouter API key (or set OPENROUTER_API_KEY env var)'
    )
    
    args = parser.parse_args()
    
    # Handle list models
    if args.list_models:
        from llm_handler import list_available_models
        list_available_models()
        sys.exit(0)
    
    # Load configuration
    config = {}
    if args.config:
        with open(args.config, 'r') as f:
            config = yaml.safe_load(f)
    
    # Get API key
    api_key = args.api_key or config.get('api_key') or os.getenv('OPENROUTER_API_KEY')
    if not api_key:
        console.print("[red]Error: OpenRouter API key not provided![/red]")
        console.print("Set via --api-key, OPENROUTER_API_KEY env var, or config file")
        sys.exit(1)
    
    # Get models
    models = args.models or config.get('models')
    if not models:
        console.print("[red]Error: No models specified![/red]")
        console.print("Use --models or specify in config file")
        sys.exit(1)
    
    # Determine chart generation
    generate_charts = not args.no_charts and args.generate_charts
    
    # Create and run test suite
    runner = ChashkaTestRunner(
        api_key=api_key,
        models=models,
        retries=args.retries or config.get('retries', 3),
        timeout=args.timeout or config.get('timeout', 30),
        generate_charts=generate_charts,
        output_dir=args.output_dir or config.get('output_dir', 'results'),
        verbose=args.verbose or config.get('verbose', False)
    )
    
    # Load custom tests if provided
    if args.custom_tests:
        runner.load_custom_tests(args.custom_tests)
    
    # Run tests
    asyncio.run(runner.run())


if __name__ == "__main__":
    main()