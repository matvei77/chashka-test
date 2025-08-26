#!/usr/bin/env python3
"""
Results Analyzer Module - Analyzes and aggregates test results
"""

import json
import statistics
from collections import defaultdict, Counter
from dataclasses import dataclass, asdict
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Tuple, Any
import numpy as np
from scipy import stats as scipy_stats


@dataclass
class TestResult:
    """Individual test result"""
    model: str
    test_id: str
    test_category: str
    response: str
    correct: bool
    confidence: float
    response_time: float
    tokens_used: int
    timestamp: str
    error: Optional[str] = None
    
    def to_dict(self) -> Dict:
        """Convert to dictionary"""
        return asdict(self)


class ResultsAnalyzer:
    """Analyzes test results and generates insights"""
    
    def __init__(self):
        self.results_by_model: Dict[str, List[TestResult]] = defaultdict(list)
        self.results_by_category: Dict[str, List[TestResult]] = defaultdict(list)
        self.results_by_test: Dict[str, List[TestResult]] = defaultdict(list)
    
    def add_result(self, result: TestResult) -> None:
        """Add a test result for analysis"""
        self.results_by_model[result.model].append(result)
        self.results_by_category[result.test_category].append(result)
        self.results_by_test[result.test_id].append(result)
    
    def analyze_model_results(self, model: str, results: List[TestResult]) -> Dict:
        """Analyze results for a specific model"""
        if not results:
            return {
                "model": model,
                "total_tests": 0,
                "accuracy": 0.0,
                "error": "No results available"
            }
        
        # Basic metrics
        total_tests = len(results)
        correct_answers = sum(1 for r in results if r.correct)
        failed_tests = sum(1 for r in results if r.error is not None)
        
        # Response times (excluding errors)
        valid_times = [r.response_time for r in results if r.error is None]
        response_times = valid_times if valid_times else [0]
        
        # Confidence scores
        confidence_scores = [r.confidence for r in results if r.error is None]
        confidence_scores = confidence_scores if confidence_scores else [0]
        
        # Category performance
        category_scores = {}
        categories = set(r.test_category for r in results)
        
        for category in categories:
            cat_results = [r for r in results if r.test_category == category]
            cat_correct = sum(1 for r in cat_results if r.correct)
            category_scores[category] = cat_correct / len(cat_results) if cat_results else 0
        
        # Token usage
        total_tokens = sum(r.tokens_used for r in results if r.error is None)
        
        # Error analysis
        errors = [r.error for r in results if r.error is not None]
        error_types = Counter(errors) if errors else {}
        
        # Difficulty analysis (if we can infer from test_id)
        difficulty_performance = self._analyze_difficulty(results)
        
        return {
            "model": model,
            "total_tests": total_tests,
            "correct_answers": correct_answers,
            "accuracy": correct_answers / total_tests if total_tests > 0 else 0,
            "failed_tests": failed_tests,
            "failure_rate": failed_tests / total_tests if total_tests > 0 else 0,
            "avg_response_time": statistics.mean(response_times),
            "median_response_time": statistics.median(response_times),
            "std_response_time": statistics.stdev(response_times) if len(response_times) > 1 else 0,
            "min_response_time": min(response_times),
            "max_response_time": max(response_times),
            "avg_confidence": statistics.mean(confidence_scores),
            "median_confidence": statistics.median(confidence_scores),
            "std_confidence": statistics.stdev(confidence_scores) if len(confidence_scores) > 1 else 0,
            "category_scores": category_scores,
            "total_tokens_used": total_tokens,
            "avg_tokens_per_test": total_tokens / (total_tests - failed_tests) if (total_tests - failed_tests) > 0 else 0,
            "error_types": dict(error_types),
            "difficulty_performance": difficulty_performance
        }
    
    def _analyze_difficulty(self, results: List[TestResult]) -> Dict[str, float]:
        """Analyze performance by difficulty level"""
        difficulty_map = {
            "easy": [],
            "medium": [],
            "hard": []
        }
        
        for result in results:
            # Infer difficulty from test_id patterns
            if "easy" in result.test_id.lower() or result.test_id.endswith("001"):
                difficulty_map["easy"].append(result.correct)
            elif "hard" in result.test_id.lower() or "complex" in result.test_id:
                difficulty_map["hard"].append(result.correct)
            else:
                difficulty_map["medium"].append(result.correct)
        
        return {
            level: sum(correct) / len(correct) if correct else 0
            for level, correct in difficulty_map.items()
        }
    
    def compare_models(self, models: List[str]) -> Dict:
        """Compare performance across multiple models"""
        comparison = {
            "models": models,
            "metrics": {},
            "rankings": {},
            "statistical_tests": {}
        }
        
        # Collect metrics for each model
        model_metrics = {}
        for model in models:
            if model in self.results_by_model:
                model_metrics[model] = self.analyze_model_results(
                    model, 
                    self.results_by_model[model]
                )
        
        if not model_metrics:
            return comparison
        
        # Compare key metrics
        metrics_to_compare = [
            "accuracy", "avg_response_time", "avg_confidence",
            "failure_rate", "avg_tokens_per_test"
        ]
        
        for metric in metrics_to_compare:
            comparison["metrics"][metric] = {
                model: metrics.get(metric, 0)
                for model, metrics in model_metrics.items()
            }
        
        # Generate rankings
        for metric in metrics_to_compare:
            values = [
                (model, metrics.get(metric, 0))
                for model, metrics in model_metrics.items()
            ]
            
            # Sort (reverse for accuracy and confidence, normal for time and failure)
            reverse = metric in ["accuracy", "avg_confidence"]
            sorted_values = sorted(values, key=lambda x: x[1], reverse=reverse)
            
            comparison["rankings"][metric] = [model for model, _ in sorted_values]
        
        # Statistical significance tests
        if len(models) >= 2:
            comparison["statistical_tests"] = self._perform_statistical_tests(models)
        
        return comparison
    
    def _perform_statistical_tests(self, models: List[str]) -> Dict:
        """Perform statistical tests between models"""
        tests = {}
        
        if len(models) < 2:
            return tests
        
        # Pairwise t-tests for accuracy
        for i, model1 in enumerate(models):
            for model2 in models[i+1:]:
                results1 = self.results_by_model.get(model1, [])
                results2 = self.results_by_model.get(model2, [])
                
                if results1 and results2:
                    scores1 = [float(r.correct) for r in results1]
                    scores2 = [float(r.correct) for r in results2]
                    
                    if len(scores1) > 1 and len(scores2) > 1:
                        try:
                            t_stat, p_value = scipy_stats.ttest_ind(scores1, scores2)
                            
                            tests[f"{model1}_vs_{model2}"] = {
                                "t_statistic": float(t_stat),
                                "p_value": float(p_value),
                                "significant": p_value < 0.05,
                                "interpretation": self._interpret_test(
                                    model1, model2, 
                                    np.mean(scores1), np.mean(scores2), 
                                    p_value
                                )
                            }
                        except Exception as e:
                            tests[f"{model1}_vs_{model2}"] = {
                                "error": str(e)
                            }
        
        return tests
    
    def _interpret_test(
        self, 
        model1: str, 
        model2: str, 
        mean1: float, 
        mean2: float, 
        p_value: float
    ) -> str:
        """Interpret statistical test results"""
        if p_value >= 0.05:
            return f"No significant difference between {model1} and {model2}"
        
        better_model = model1 if mean1 > mean2 else model2
        worse_model = model2 if mean1 > mean2 else model1
        diff = abs(mean1 - mean2) * 100
        
        return f"{better_model} significantly outperforms {worse_model} by {diff:.1f}%"
    
    def analyze_test_difficulty(self) -> Dict:
        """Analyze which tests are hardest across all models"""
        test_difficulty = {}
        
        for test_id, results in self.results_by_test.items():
            if results:
                accuracy = sum(r.correct for r in results) / len(results)
                avg_confidence = statistics.mean(r.confidence for r in results)
                avg_time = statistics.mean(r.response_time for r in results if not r.error)
                
                test_difficulty[test_id] = {
                    "accuracy": accuracy,
                    "avg_confidence": avg_confidence,
                    "avg_response_time": avg_time,
                    "num_models_tested": len(set(r.model for r in results)),
                    "difficulty_score": 1 - accuracy  # Higher score = harder
                }
        
        # Sort by difficulty
        sorted_tests = sorted(
            test_difficulty.items(),
            key=lambda x: x[1]["difficulty_score"],
            reverse=True
        )
        
        return {
            "hardest_tests": dict(sorted_tests[:10]),
            "easiest_tests": dict(sorted_tests[-10:]),
            "all_tests": test_difficulty
        }
    
    def analyze_category_performance(self) -> Dict:
        """Analyze performance by test category"""
        category_analysis = {}
        
        for category, results in self.results_by_category.items():
            if results:
                models_in_category = set(r.model for r in results)
                
                category_analysis[category] = {
                    "total_tests": len(results),
                    "overall_accuracy": sum(r.correct for r in results) / len(results),
                    "avg_confidence": statistics.mean(r.confidence for r in results),
                    "avg_response_time": statistics.mean(
                        r.response_time for r in results if not r.error
                    ),
                    "models_tested": list(models_in_category),
                    "model_accuracies": {}
                }
                
                # Per-model accuracy in this category
                for model in models_in_category:
                    model_results = [r for r in results if r.model == model]
                    if model_results:
                        accuracy = sum(r.correct for r in model_results) / len(model_results)
                        category_analysis[category]["model_accuracies"][model] = accuracy
        
        return category_analysis
    
    def generate_report(self, output_file: Optional[str] = None) -> str:
        """Generate comprehensive analysis report"""
        report = []
        report.append("=" * 60)
        report.append("CHASHKA TEST SUITE - COMPREHENSIVE ANALYSIS REPORT")
        report.append("=" * 60)
        report.append(f"Generated: {datetime.now().isoformat()}")
        report.append("")
        
        # Overall statistics
        all_results = [r for results in self.results_by_model.values() for r in results]
        if all_results:
            report.append("OVERALL STATISTICS")
            report.append("-" * 40)
            report.append(f"Total tests run: {len(all_results)}")
            report.append(f"Total models tested: {len(self.results_by_model)}")
            report.append(f"Total unique tests: {len(self.results_by_test)}")
            report.append(f"Overall accuracy: {sum(r.correct for r in all_results) / len(all_results):.2%}")
            report.append("")
        
        # Model comparison
        if len(self.results_by_model) > 1:
            comparison = self.compare_models(list(self.results_by_model.keys()))
            
            report.append("MODEL COMPARISON")
            report.append("-" * 40)
            
            # Rankings
            for metric, ranking in comparison["rankings"].items():
                report.append(f"\n{metric.replace('_', ' ').title()} Ranking:")
                for i, model in enumerate(ranking, 1):
                    value = comparison["metrics"][metric][model]
                    if metric in ["accuracy", "avg_confidence", "failure_rate"]:
                        report.append(f"  {i}. {model}: {value:.2%}")
                    else:
                        report.append(f"  {i}. {model}: {value:.2f}")
            
            report.append("")
        
        # Category analysis
        category_analysis = self.analyze_category_performance()
        if category_analysis:
            report.append("CATEGORY ANALYSIS")
            report.append("-" * 40)
            
            sorted_categories = sorted(
                category_analysis.items(),
                key=lambda x: x[1]["overall_accuracy"],
                reverse=True
            )
            
            for category, analysis in sorted_categories:
                report.append(f"\n{category}:")
                report.append(f"  Overall accuracy: {analysis['overall_accuracy']:.2%}")
                report.append(f"  Avg confidence: {analysis['avg_confidence']:.2%}")
                report.append(f"  Avg response time: {analysis['avg_response_time']:.2f}s")
            
            report.append("")
        
        # Test difficulty
        difficulty_analysis = self.analyze_test_difficulty()
        if difficulty_analysis["hardest_tests"]:
            report.append("TEST DIFFICULTY ANALYSIS")
            report.append("-" * 40)
            
            report.append("\nHardest Tests (lowest accuracy):")
            for test_id, metrics in list(difficulty_analysis["hardest_tests"].items())[:5]:
                report.append(f"  {test_id}: {metrics['accuracy']:.2%} accuracy")
            
            report.append("\nEasiest Tests (highest accuracy):")
            for test_id, metrics in list(difficulty_analysis["easiest_tests"].items())[:5]:
                report.append(f"  {test_id}: {metrics['accuracy']:.2%} accuracy")
            
            report.append("")
        
        # Individual model details
        report.append("INDIVIDUAL MODEL DETAILS")
        report.append("-" * 40)
        
        for model, results in self.results_by_model.items():
            analysis = self.analyze_model_results(model, results)
            
            report.append(f"\n{model}:")
            report.append(f"  Total tests: {analysis['total_tests']}")
            report.append(f"  Accuracy: {analysis['accuracy']:.2%}")
            report.append(f"  Avg response time: {analysis['avg_response_time']:.2f}s")
            report.append(f"  Avg confidence: {analysis['avg_confidence']:.2%}")
            report.append(f"  Failed tests: {analysis['failed_tests']}")
            
            if analysis.get("category_scores"):
                report.append("  Category scores:")
                for cat, score in analysis["category_scores"].items():
                    report.append(f"    {cat}: {score:.2%}")
        
        report.append("")
        report.append("=" * 60)
        report.append("END OF REPORT")
        report.append("=" * 60)
        
        report_text = "\n".join(report)
        
        # Save to file if specified
        if output_file:
            with open(output_file, 'w') as f:
                f.write(report_text)
        
        return report_text
    
    def export_results(self, output_file: str) -> None:
        """Export all results to JSON"""
        export_data = {
            "timestamp": datetime.now().isoformat(),
            "summary": {
                "total_models": len(self.results_by_model),
                "total_tests": len(self.results_by_test),
                "total_results": sum(len(r) for r in self.results_by_model.values())
            },
            "model_results": {
                model: [r.to_dict() for r in results]
                for model, results in self.results_by_model.items()
            },
            "model_analysis": {
                model: self.analyze_model_results(model, results)
                for model, results in self.results_by_model.items()
            },
            "category_analysis": self.analyze_category_performance(),
            "test_difficulty": self.analyze_test_difficulty()
        }
        
        if len(self.results_by_model) > 1:
            export_data["model_comparison"] = self.compare_models(
                list(self.results_by_model.keys())
            )
        
        with open(output_file, 'w') as f:
            json.dump(export_data, f, indent=2, default=str)


if __name__ == "__main__":
    # Test the analyzer
    analyzer = ResultsAnalyzer()
    
    # Create some sample results
    import random
    from datetime import datetime
    
    models = ["gpt-4", "claude-3-haiku", "llama-70b"]
    categories = ["spatial_position", "logical_deduction", "shape_recognition"]
    
    for model in models:
        for i in range(20):
            result = TestResult(
                model=model,
                test_id=f"test_{i:03d}",
                test_category=random.choice(categories),
                response=f"Sample response {i}",
                correct=random.random() > 0.3,  # 70% accuracy
                confidence=random.uniform(0.5, 1.0),
                response_time=random.uniform(0.5, 3.0),
                tokens_used=random.randint(10, 100),
                timestamp=datetime.now().isoformat(),
                error=None if random.random() > 0.1 else "Timeout error"
            )
            analyzer.add_result(result)
    
    # Generate and print report
    print(analyzer.generate_report())
    
    # Export results
    analyzer.export_results("test_analysis.json")
    print("\nResults exported to test_analysis.json")