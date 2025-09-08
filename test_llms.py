#!/usr/bin/env python3
"""
Simplified LLM Testing Script - Test multiple models on Russian riddles
"""

import asyncio
import json
import os
import time
import re
import argparse
from datetime import datetime
from typing import Dict, List, Any, Optional, Tuple
from dataclasses import dataclass, asdict
import aiohttp
import backoff
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Russian text normalization
def normalize_russian(text: str) -> str:
    """Normalize Russian text for comparison"""
    if not text:
        return ""
    
    # Convert to lowercase
    text = text.lower().strip()
    
    # Remove punctuation and extra spaces
    text = re.sub(r'[^\w\s]', ' ', text)
    text = re.sub(r'\s+', ' ', text).strip()
    
    return text

def check_answer(model_response: str, expected_answer: str, variants: List[str]) -> Tuple[bool, str]:
    """
    Check if model response matches expected answer
    Returns (success, match_type)
    """
    if not model_response:
        return False, "empty_response"
    
    # Try to extract JSON if model returned structured output
    try:
        if "{" in model_response and "}" in model_response:
            json_match = re.search(r'\{[^}]+\}', model_response)
            if json_match:
                response_json = json.loads(json_match.group())
                if "answer" in response_json:
                    model_response = response_json["answer"]
    except:
        pass  # Use raw response if JSON parsing fails
    
    # Normalize responses
    response_norm = normalize_russian(model_response)
    answer_norm = normalize_russian(expected_answer)
    
    # Check exact match first
    if answer_norm in response_norm:
        return True, "exact_match"
    
    # Check all variants
    for variant in variants:
        variant_norm = normalize_russian(variant)
        if variant_norm and variant_norm in response_norm:
            return True, f"variant_match:{variant}"
    
    # Check if response is just the answer (no explanation)
    words = response_norm.split()
    if len(words) <= 3:  # Short response, likely just the answer
        for variant in [expected_answer] + variants:
            if normalize_russian(variant) == response_norm:
                return True, "exact_word_match"
    
    return False, "no_match"

@dataclass
class TestResult:
    """Single test result with all metadata"""
    test_id: str
    model: str
    provider: str
    question: str
    expected_answer: str
    model_response: str
    response_time: float
    input_tokens: Optional[int]
    output_tokens: Optional[int]
    total_tokens: Optional[int]
    cost: Optional[float]
    success: bool
    match_type: str
    error: Optional[str]
    timestamp: str
    temperature: float
    max_tokens: int

class LLMTester:
    def __init__(self, temperature: float = 0.3, max_tokens: int = 5000, concurrent_per_model: int = 15):
        self.temperature = temperature
        self.max_tokens = max_tokens
        self.concurrent_per_model = concurrent_per_model
        self.session_id = datetime.now().strftime("%Y%m%d_%H%M%S")
        self.results = []
        
        # Setup directories
        self.data_dir = Path("data")
        self.setup_directories()
        
        # Load configurations
        self.models = self.load_models()
        self.test_cases = self.load_test_cases()
        
        # API key
        self.api_key = os.getenv("OPENROUTER_API_KEY")
        if not self.api_key:
            raise ValueError("OPENROUTER_API_KEY not found in .env file")
        
        print(f"🚀 Session: {self.session_id}")
        print(f"📊 Models: {len(self.models)} | Tests: {len(self.test_cases)}")
        print(f"🌡️  Temperature: {self.temperature} | Max tokens: {self.max_tokens}")
    
    def setup_directories(self):
        """Create data directories"""
        for subdir in ["raw", "cleaned", "visualizations"]:
            (self.data_dir / subdir / f"session_{self.session_id}").mkdir(parents=True, exist_ok=True)
    
    def load_models(self) -> List[Dict]:
        """Load enabled models from config"""
        config_file = Path("model_config.json")
        if not config_file.exists():
            raise FileNotFoundError("model_config.json not found")
        
        with open(config_file) as f:
            data = json.load(f)
        
        models = [m for m in data["models"] if m.get("enabled", True)]
        return models
    
    def load_test_cases(self) -> List[Dict]:
        """Load test cases"""
        test_file = Path("test_cases.json")
        if not test_file.exists():
            raise FileNotFoundError("test_cases.json not found")
        
        with open(test_file) as f:
            data = json.load(f)
        
        return data["test_cases"]
    
    @backoff.on_exception(backoff.expo, Exception, max_tries=3)
    async def call_model(self, session: aiohttp.ClientSession, model_config: Dict, prompt: str) -> Dict:
        """Call OpenRouter API with retry logic"""
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
            "HTTP-Referer": "https://github.com/chashka-test",
            "X-Title": "Chashka Test"
        }
        
        # Create structured prompt asking for JSON response
        system_prompt = (
            "You are solving riddles. Return ONLY a JSON object with your answer. "
            "Format: {\"answer\": \"your answer here\"} "
            "Answer in the same language as the question. Be concise."
        )
        
        data = {
            "model": model_config["model"],
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": prompt}
            ],
            "temperature": self.temperature,
            "max_tokens": self.max_tokens
        }
        
        try:
            async with session.post(
                "https://openrouter.ai/api/v1/chat/completions",
                headers=headers,
                json=data,
                timeout=60
            ) as response:
                if response.status == 200:
                    result = await response.json()
                    usage = result.get("usage", {})
                    return {
                        "response": result["choices"][0]["message"]["content"],
                        "input_tokens": usage.get("prompt_tokens"),
                        "output_tokens": usage.get("completion_tokens"),
                        "total_tokens": usage.get("total_tokens"),
                        "error": None
                    }
                else:
                    error_text = await response.text()
                    return {
                        "response": None,
                        "error": f"API error {response.status}: {error_text}"
                    }
        except asyncio.TimeoutError:
            return {"response": None, "error": "Request timeout"}
        except Exception as e:
            return {"response": None, "error": str(e)}
    
    async def test_single(self, session: aiohttp.ClientSession, model: Dict, test: Dict) -> TestResult:
        """Test a single model-test combination"""
        start_time = time.time()
        
        result = await self.call_model(session, model, test["question"])
        
        response_time = time.time() - start_time
        
        # Check answer
        success = False
        match_type = "error"
        if result.get("response"):
            success, match_type = check_answer(
                result["response"],
                test["answer"],
                test.get("answer_variants", [])
            )
        
        # Calculate cost
        cost = None
        if result.get("input_tokens") and result.get("output_tokens"):
            input_cost = (result["input_tokens"] / 1_000_000) * model.get("cost_per_1m_input", 0)
            output_cost = (result["output_tokens"] / 1_000_000) * model.get("cost_per_1m_output", 0)
            cost = input_cost + output_cost
        
        return TestResult(
            test_id=test["id"],
            model=model["name"],
            provider=model["provider"],
            question=test["question"],
            expected_answer=test["answer"],
            model_response=result.get("response", ""),
            response_time=response_time,
            input_tokens=result.get("input_tokens"),
            output_tokens=result.get("output_tokens"),
            total_tokens=result.get("total_tokens"),
            cost=cost,
            success=success,
            match_type=match_type,
            error=result.get("error"),
            timestamp=datetime.now().isoformat(),
            temperature=self.temperature,
            max_tokens=self.max_tokens
        )
    
    async def test_model_on_all_tests(self, session: aiohttp.ClientSession, model: Dict, tests: List[Dict]) -> List[TestResult]:
        """Test a single model on all test cases with controlled concurrency"""
        semaphore = asyncio.Semaphore(self.concurrent_per_model)  # Limit concurrent requests per model
        
        async def test_with_semaphore(test):
            async with semaphore:
                return await self.test_single(session, model, test)
        
        # Create all tasks for this model
        tasks = [test_with_semaphore(test) for test in tests]
        results = await asyncio.gather(*tasks)
        
        print(f"✓ Completed {model['name']}: {len(results)} tests")
        return results
    
    async def run_tests(self, limit_tests: Optional[int] = None, limit_models: Optional[int] = None):
        """Run all tests with per-model parallelization"""
        # Apply limits if specified
        tests = self.test_cases[:limit_tests] if limit_tests else self.test_cases
        models = self.models[:limit_models] if limit_models else self.models
        
        total_combinations = len(models) * len(tests)
        print(f"\n🎯 Running {total_combinations} test combinations...")
        print(f"🚀 Strategy: {len(models)} models × {len(tests)} tests ({self.concurrent_per_model} concurrent per model)")
        
        # Estimate cost
        est_cost = sum(
            (50 / 1_000_000 * m.get("cost_per_1m_input", 0) + 
             50 / 1_000_000 * m.get("cost_per_1m_output", 0))
            for m in models
        ) * len(tests)
        print(f"💰 Estimated cost: ${est_cost:.4f}\n")
        
        async with aiohttp.ClientSession() as session:
            # Run all models in parallel, each processing all tests
            model_tasks = [
                self.test_model_on_all_tests(session, model, tests) 
                for model in models
            ]
            
            # Wait for all models to complete
            all_results = await asyncio.gather(*model_tasks)
            
            # Flatten results
            for model_results in all_results:
                self.results.extend(model_results)
        
        print("\n✅ Testing complete!")
        self.save_results()
    
    def calculate_metrics(self) -> Dict:
        """Calculate performance metrics"""
        from collections import defaultdict
        
        metrics = {"by_model": {}}
        model_results = defaultdict(list)
        
        # Group by model
        for r in self.results:
            model_results[r.model].append(r)
        
        # Calculate per-model metrics
        for model, results in model_results.items():
            success_count = sum(1 for r in results if r.success)
            error_count = sum(1 for r in results if r.error)
            response_times = [r.response_time for r in results if not r.error]
            
            metrics["by_model"][model] = {
                "total_tests": len(results),
                "success_count": success_count,
                "success_rate": success_count / len(results) if results else 0,
                "error_count": error_count,
                "error_rate": error_count / len(results) if results else 0,
                "avg_response_time": sum(response_times) / len(response_times) if response_times else 0,
                "total_cost": sum(r.cost for r in results if r.cost),
                "match_types": defaultdict(int)
            }
            
            # Count match types
            for r in results:
                metrics["by_model"][model]["match_types"][r.match_type] += 1
        
        # Overall metrics
        if metrics["by_model"]:
            best = max(metrics["by_model"].items(), key=lambda x: x[1]["success_rate"])
            fastest = min(metrics["by_model"].items(), key=lambda x: x[1]["avg_response_time"])
            
            metrics["best_performer"] = {"model": best[0], "success_rate": best[1]["success_rate"]}
            metrics["fastest_model"] = {"model": fastest[0], "avg_time": fastest[1]["avg_response_time"]}
            
            total_tests = sum(m["total_tests"] for m in metrics["by_model"].values())
            total_success = sum(m["success_count"] for m in metrics["by_model"].values())
            metrics["overall_success_rate"] = total_success / total_tests if total_tests else 0
            
            metrics["total_cost"] = sum(r.cost for r in self.results if r.cost)
            metrics["total_tokens"] = sum(r.total_tokens for r in self.results if r.total_tokens)
        
        return metrics
    
    def save_results(self):
        """Save results to files"""
        # Calculate metrics
        metrics = self.calculate_metrics()
        
        # Save raw results
        raw_dir = self.data_dir / "raw" / f"session_{self.session_id}"
        with open(raw_dir / "responses.json", "w") as f:
            json.dump([asdict(r) for r in self.results], f, indent=2, ensure_ascii=False)
        
        # Save cleaned data
        cleaned_dir = self.data_dir / "cleaned" / f"session_{self.session_id}"
        
        cleaned_data = {
            "session_id": self.session_id,
            "timestamp": datetime.now().isoformat(),
            "parameters": {
                "temperature": self.temperature,
                "max_tokens": self.max_tokens,
                "concurrent_per_model": self.concurrent_per_model
            },
            "summary": {
                "total_tests": len(self.results),
                "models_tested": len(set(r.model for r in self.results)),
                "test_cases_used": len(set(r.test_id for r in self.results)),
                "total_time": sum(r.response_time for r in self.results),
                "total_cost": metrics.get("total_cost", 0),
                "total_tokens": metrics.get("total_tokens", 0)
            },
            "results": [asdict(r) for r in self.results],
            "metrics": metrics
        }
        
        with open(cleaned_dir / "results.json", "w") as f:
            json.dump(cleaned_data, f, indent=2, ensure_ascii=False)
        
        # Save summary
        with open(cleaned_dir / "summary.json", "w") as f:
            json.dump({
                "session_id": self.session_id,
                "best_performer": metrics.get("best_performer"),
                "fastest_model": metrics.get("fastest_model"),
                "overall_success_rate": metrics.get("overall_success_rate", 0),
                "total_cost": metrics.get("total_cost", 0),
                "total_tokens": metrics.get("total_tokens", 0),
                "parameters": {
                    "temperature": self.temperature,
                    "max_tokens": self.max_tokens
                }
            }, f, indent=2)
        
        # Save metrics CSV
        with open(cleaned_dir / "metrics.csv", "w") as f:
            f.write("Model,Success Rate,Error Rate,Avg Response Time,Total Tests,Total Cost\n")
            for model, data in metrics["by_model"].items():
                f.write(f"{model},{data['success_rate']:.2%},{data['error_rate']:.2%},"
                       f"{data['avg_response_time']:.2f}s,{data['total_tests']},"
                       f"${data.get('total_cost', 0):.6f}\n")
        
        # Print summary
        print(f"\n📊 Results Summary:")
        print(f"├─ Best: {metrics.get('best_performer', {}).get('model', 'N/A')} "
              f"({metrics.get('best_performer', {}).get('success_rate', 0):.1%})")
        print(f"├─ Fastest: {metrics.get('fastest_model', {}).get('model', 'N/A')} "
              f"({metrics.get('fastest_model', {}).get('avg_time', 0):.2f}s)")
        print(f"├─ Overall Success: {metrics.get('overall_success_rate', 0):.1%}")
        print(f"├─ Total Cost: ${metrics.get('total_cost', 0):.4f}")
        print(f"└─ Session ID: {self.session_id}")
        
        print(f"\n💾 Results saved to: data/cleaned/session_{self.session_id}/")
        print(f"📈 Run 'python visualize.py --session {self.session_id}' to generate charts")

async def main():
    parser = argparse.ArgumentParser(description="Test LLMs on riddles")
    parser.add_argument("--tests", type=int, help="Limit number of tests")
    parser.add_argument("--models", type=int, help="Limit number of models")
    parser.add_argument("--concurrent", type=int, default=15, help="Concurrent requests per model")
    parser.add_argument("--temperature", type=float, default=0.3, help="Model temperature")
    parser.add_argument("--max-tokens", type=int, default=5000, help="Max response tokens")
    
    args = parser.parse_args()
    
    # Create tester
    tester = LLMTester(
        temperature=args.temperature,
        max_tokens=args.max_tokens,
        concurrent_per_model=args.concurrent
    )
    
    # Run tests
    await tester.run_tests(
        limit_tests=args.tests,
        limit_models=args.models
    )

if __name__ == "__main__":
    asyncio.run(main())