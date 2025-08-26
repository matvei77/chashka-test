#!/usr/bin/env python3
"""
Test and Record - Async LLM Testing with Batch Processing
Tests multiple LLMs concurrently and records results to data folder
"""

import asyncio
import json
import os
import time
from datetime import datetime
from typing import Dict, List, Any, Optional
from dataclasses import dataclass, asdict
import aiohttp
from openai import AsyncOpenAI
import backoff
from pathlib import Path

# LLM configurations
LLM_CONFIGS = [
    # OpenAI models
    {"provider": "openai", "model": "gpt-4-turbo-preview", "name": "GPT-4 Turbo"},
    {"provider": "openai", "model": "gpt-3.5-turbo", "name": "GPT-3.5 Turbo"},
    
    # Anthropic models via OpenRouter
    {"provider": "openrouter", "model": "anthropic/claude-3-opus", "name": "Claude 3 Opus"},
    {"provider": "openrouter", "model": "anthropic/claude-3-sonnet", "name": "Claude 3 Sonnet"},
    {"provider": "openrouter", "model": "anthropic/claude-3-haiku", "name": "Claude 3 Haiku"},
    
    # Google models via OpenRouter
    {"provider": "openrouter", "model": "google/gemini-pro", "name": "Gemini Pro"},
    {"provider": "openrouter", "model": "google/gemini-pro-vision", "name": "Gemini Pro Vision"},
    
    # Meta models via OpenRouter
    {"provider": "openrouter", "model": "meta-llama/llama-3-70b-instruct", "name": "Llama 3 70B"},
    {"provider": "openrouter", "model": "meta-llama/llama-3-8b-instruct", "name": "Llama 3 8B"},
    
    # Mistral models via OpenRouter
    {"provider": "openrouter", "model": "mistralai/mistral-large", "name": "Mistral Large"},
    {"provider": "openrouter", "model": "mistralai/mixtral-8x7b-instruct", "name": "Mixtral 8x7B"},
]

@dataclass
class TestResult:
    """Single test result"""
    test_id: str
    model: str
    provider: str
    question: str
    expected_answer: str
    model_response: str
    response_time: float
    tokens_used: Optional[int]
    success: bool
    error: Optional[str]
    timestamp: str

class AsyncLLMTester:
    def __init__(self, batch_size: int = 5):
        self.batch_size = batch_size
        self.session_id = datetime.now().strftime("%Y%m%d_%H%M%S")
        self.data_dir = Path("data")
        self.setup_directories()
        
        # Load API keys from environment
        self.openai_key = os.getenv("OPENAI_API_KEY")
        self.openrouter_key = os.getenv("OPENROUTER_API_KEY")
        
        if not self.openai_key:
            print("Warning: OPENAI_API_KEY not found")
        if not self.openrouter_key:
            print("Warning: OPENROUTER_API_KEY not found")
            
        self.openai_client = AsyncOpenAI(api_key=self.openai_key) if self.openai_key else None
        self.results = []
        
    def setup_directories(self):
        """Create data directory structure"""
        dirs = [
            self.data_dir / "raw" / f"session_{self.session_id}",
            self.data_dir / "cleaned" / f"session_{self.session_id}",
            self.data_dir / "visualizations" / f"session_{self.session_id}"
        ]
        for dir_path in dirs:
            dir_path.mkdir(parents=True, exist_ok=True)
    
    @backoff.on_exception(backoff.expo, Exception, max_tries=3)
    async def call_openai(self, model: str, prompt: str) -> Dict[str, Any]:
        """Call OpenAI API with retry logic"""
        if not self.openai_client:
            return {"error": "OpenAI API key not configured", "response": None}
            
        try:
            response = await self.openai_client.chat.completions.create(
                model=model,
                messages=[{"role": "user", "content": prompt}],
                max_tokens=100,
                temperature=0.3
            )
            return {
                "response": response.choices[0].message.content,
                "tokens": response.usage.total_tokens if response.usage else None,
                "error": None
            }
        except Exception as e:
            return {"error": str(e), "response": None}
    
    @backoff.on_exception(backoff.expo, Exception, max_tries=3)
    async def call_openrouter(self, session: aiohttp.ClientSession, model: str, prompt: str) -> Dict[str, Any]:
        """Call OpenRouter API with retry logic"""
        if not self.openrouter_key:
            return {"error": "OpenRouter API key not configured", "response": None}
            
        headers = {
            "Authorization": f"Bearer {self.openrouter_key}",
            "Content-Type": "application/json",
            "HTTP-Referer": "https://github.com/chashka-test",
            "X-Title": "Chashka Test Suite"
        }
        
        data = {
            "model": model,
            "messages": [{"role": "user", "content": prompt}],
            "max_tokens": 100,
            "temperature": 0.3
        }
        
        try:
            async with session.post(
                "https://openrouter.ai/api/v1/chat/completions",
                headers=headers,
                json=data,
                timeout=30
            ) as response:
                if response.status == 200:
                    result = await response.json()
                    return {
                        "response": result["choices"][0]["message"]["content"],
                        "tokens": result.get("usage", {}).get("total_tokens"),
                        "error": None
                    }
                else:
                    error_text = await response.text()
                    return {"error": f"API error {response.status}: {error_text}", "response": None}
        except asyncio.TimeoutError:
            return {"error": "Request timeout", "response": None}
        except Exception as e:
            return {"error": str(e), "response": None}
    
    async def test_single_llm(self, session: aiohttp.ClientSession, llm_config: Dict, test_case: Dict) -> TestResult:
        """Test a single LLM with a single test case"""
        start_time = time.time()
        prompt = test_case["question"]
        
        # Call appropriate API
        if llm_config["provider"] == "openai":
            result = await self.call_openai(llm_config["model"], prompt)
        elif llm_config["provider"] == "openrouter":
            result = await self.call_openrouter(session, llm_config["model"], prompt)
        else:
            result = {"error": f"Unknown provider: {llm_config['provider']}", "response": None}
        
        response_time = time.time() - start_time
        
        # Check if response matches expected answer
        success = False
        if result.get("response"):
            response_lower = result["response"].lower().strip()
            for variant in test_case.get("answer_variants", [test_case["answer"]]):
                if variant.lower() in response_lower:
                    success = True
                    break
        
        return TestResult(
            test_id=test_case["id"],
            model=llm_config["name"],
            provider=llm_config["provider"],
            question=test_case["question"],
            expected_answer=test_case["answer"],
            model_response=result.get("response", ""),
            response_time=response_time,
            tokens_used=result.get("tokens"),
            success=success,
            error=result.get("error"),
            timestamp=datetime.now().isoformat()
        )
    
    async def run_batch(self, session: aiohttp.ClientSession, batch: List[tuple], test_case: Dict) -> List[TestResult]:
        """Run a batch of LLM tests concurrently"""
        tasks = [self.test_single_llm(session, llm_config, test_case) for llm_config in batch]
        return await asyncio.gather(*tasks)
    
    async def test_all_llms(self, test_cases: List[Dict], limit_tests: int = 5):
        """Test all LLMs with given test cases"""
        print(f"\n🚀 Starting async testing session: {self.session_id}")
        print(f"📊 Testing {len(LLM_CONFIGS)} LLMs with {min(limit_tests, len(test_cases))} test cases")
        print(f"⚡ Batch size: {self.batch_size} concurrent requests\n")
        
        # Limit test cases for cost savings
        selected_tests = test_cases[:limit_tests]
        
        async with aiohttp.ClientSession() as session:
            for test_idx, test_case in enumerate(selected_tests, 1):
                print(f"\n📝 Test {test_idx}/{len(selected_tests)}: {test_case['id']}")
                print(f"   Question: {test_case['question'][:80]}...")
                
                # Process LLMs in batches
                for i in range(0, len(LLM_CONFIGS), self.batch_size):
                    batch = LLM_CONFIGS[i:i + self.batch_size]
                    batch_results = await self.run_batch(session, batch, test_case)
                    self.results.extend(batch_results)
                    
                    # Progress indicator
                    completed = min(i + self.batch_size, len(LLM_CONFIGS))
                    print(f"   ✓ Completed {completed}/{len(LLM_CONFIGS)} LLMs")
        
        print(f"\n✅ Testing complete! Total results: {len(self.results)}")
        self.save_results()
    
    def save_results(self):
        """Save results to data folder"""
        raw_dir = self.data_dir / "raw" / f"session_{self.session_id}"
        cleaned_dir = self.data_dir / "cleaned" / f"session_{self.session_id}"
        
        # Save raw responses
        raw_data = [asdict(r) for r in self.results]
        with open(raw_dir / "responses.json", "w") as f:
            json.dump(raw_data, f, indent=2)
        
        # Calculate metrics
        metrics = self.calculate_metrics()
        
        # Save cleaned data
        cleaned_data = {
            "session_id": self.session_id,
            "timestamp": datetime.now().isoformat(),
            "total_tests": len(self.results),
            "llms_tested": len(set(r.model for r in self.results)),
            "test_cases": len(set(r.test_id for r in self.results)),
            "results": raw_data,
            "metrics": metrics
        }
        
        with open(cleaned_dir / "results.json", "w") as f:
            json.dump(cleaned_data, f, indent=2)
        
        # Save metrics as CSV for easy viewing
        with open(cleaned_dir / "metrics.csv", "w") as f:
            f.write("Model,Success Rate,Avg Response Time,Total Tests,Errors\n")
            for model, data in metrics["by_model"].items():
                f.write(f"{model},{data['success_rate']:.2%},{data['avg_response_time']:.2f}s,"
                       f"{data['total_tests']},{data['error_count']}\n")
        
        # Save summary
        summary = {
            "session_id": self.session_id,
            "best_performer": metrics["best_performer"],
            "fastest_model": metrics["fastest_model"],
            "overall_success_rate": metrics["overall_success_rate"],
            "total_time": sum(r.response_time for r in self.results)
        }
        
        with open(cleaned_dir / "summary.json", "w") as f:
            json.dump(summary, f, indent=2)
        
        print(f"\n💾 Results saved to: {cleaned_dir}")
        print(f"📊 Best performer: {metrics['best_performer']['model']} "
              f"({metrics['best_performer']['success_rate']:.1%} success rate)")
        print(f"⚡ Fastest model: {metrics['fastest_model']['model']} "
              f"({metrics['fastest_model']['avg_time']:.2f}s avg)")
    
    def calculate_metrics(self) -> Dict[str, Any]:
        """Calculate performance metrics"""
        metrics = {"by_model": {}}
        
        # Group by model
        from collections import defaultdict
        model_results = defaultdict(list)
        for result in self.results:
            model_results[result.model].append(result)
        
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
                "avg_response_time": sum(response_times) / len(response_times) if response_times else 0,
                "min_response_time": min(response_times) if response_times else 0,
                "max_response_time": max(response_times) if response_times else 0
            }
        
        # Find best performer and fastest
        if metrics["by_model"]:
            best = max(metrics["by_model"].items(), key=lambda x: x[1]["success_rate"])
            fastest = min(metrics["by_model"].items(), key=lambda x: x[1]["avg_response_time"])
            
            metrics["best_performer"] = {"model": best[0], "success_rate": best[1]["success_rate"]}
            metrics["fastest_model"] = {"model": fastest[0], "avg_time": fastest[1]["avg_response_time"]}
            metrics["overall_success_rate"] = (
                sum(m["success_count"] for m in metrics["by_model"].values()) /
                sum(m["total_tests"] for m in metrics["by_model"].values())
            )
        
        return metrics


async def main():
    """Main entry point"""
    # Load test cases
    with open("test_cases.json", "r", encoding="utf-8") as f:
        test_data = json.load(f)
    
    test_cases = test_data["test_cases"]
    
    # Create tester and run
    tester = AsyncLLMTester(batch_size=5)
    
    # Run with limited test cases to save costs
    await tester.test_all_llms(test_cases, limit_tests=3)  # Only 3 tests for now
    
    return tester.session_id


if __name__ == "__main__":
    session_id = asyncio.run(main())
    print(f"\n🎉 Session complete: {session_id}")
    print(f"📈 Run 'python visualize_and_save.py --session {session_id}' to generate visualizations")