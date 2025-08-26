#!/usr/bin/env python3
"""Create test data to demonstrate visualization capabilities"""

import json
import random
from pathlib import Path
from datetime import datetime

# Create test session
session_id = datetime.now().strftime("%Y%m%d_%H%M%S")
data_dir = Path("data")

# Create directories
raw_dir = data_dir / "raw" / f"session_{session_id}"
cleaned_dir = data_dir / "cleaned" / f"session_{session_id}"
raw_dir.mkdir(parents=True, exist_ok=True)
cleaned_dir.mkdir(parents=True, exist_ok=True)

# Mock LLM configurations
llms = [
    "GPT-4 Turbo", "GPT-3.5 Turbo", "Claude 3 Opus", 
    "Claude 3 Sonnet", "Claude 3 Haiku", "Gemini Pro",
    "Llama 3 70B", "Llama 3 8B", "Mistral Large", "Mixtral 8x7B"
]

# Test cases
test_cases = ["spatial_001", "spatial_002", "movement_001", "shape_001", "geometry_001"]

# Generate mock results
results = []
for llm in llms:
    for test_id in test_cases:
        # Simulate varying performance
        if "GPT-4" in llm or "Opus" in llm:
            success_rate = 0.8 + random.random() * 0.2  # 80-100%
        elif "Sonnet" in llm or "GPT-3.5" in llm:
            success_rate = 0.6 + random.random() * 0.3  # 60-90%
        elif "Haiku" in llm or "Gemini" in llm:
            success_rate = 0.5 + random.random() * 0.3  # 50-80%
        else:
            success_rate = 0.3 + random.random() * 0.4  # 30-70%
        
        success = random.random() < success_rate
        
        # Simulate response times
        if "Haiku" in llm or "8B" in llm:
            base_time = 0.5 + random.random() * 1.0
        elif "GPT-3.5" in llm:
            base_time = 1.0 + random.random() * 1.5
        else:
            base_time = 2.0 + random.random() * 3.0
        
        results.append({
            "test_id": test_id,
            "model": llm,
            "provider": "openai" if "GPT" in llm else "anthropic" if "Claude" in llm else "other",
            "question": f"Test question {test_id}",
            "expected_answer": f"Answer {test_id}",
            "model_response": f"Answer {test_id}" if success else f"Wrong answer",
            "response_time": base_time,
            "tokens_used": random.randint(50, 200),
            "success": success,
            "error": None if random.random() > 0.05 else "API timeout",
            "timestamp": datetime.now().isoformat()
        })

# Calculate metrics
metrics = {"by_model": {}}
for llm in llms:
    llm_results = [r for r in results if r["model"] == llm]
    success_count = sum(1 for r in llm_results if r["success"])
    error_count = sum(1 for r in llm_results if r["error"])
    response_times = [r["response_time"] for r in llm_results if not r["error"]]
    
    metrics["by_model"][llm] = {
        "total_tests": len(llm_results),
        "success_count": success_count,
        "success_rate": success_count / len(llm_results),
        "error_count": error_count,
        "avg_response_time": sum(response_times) / len(response_times) if response_times else 0,
        "min_response_time": min(response_times) if response_times else 0,
        "max_response_time": max(response_times) if response_times else 0
    }

# Find best performer
best = max(metrics["by_model"].items(), key=lambda x: x[1]["success_rate"])
fastest = min(metrics["by_model"].items(), key=lambda x: x[1]["avg_response_time"])

metrics["best_performer"] = {"model": best[0], "success_rate": best[1]["success_rate"]}
metrics["fastest_model"] = {"model": fastest[0], "avg_time": fastest[1]["avg_response_time"]}
metrics["overall_success_rate"] = (
    sum(m["success_count"] for m in metrics["by_model"].values()) /
    sum(m["total_tests"] for m in metrics["by_model"].values())
)

# Save data
cleaned_data = {
    "session_id": session_id,
    "timestamp": datetime.now().isoformat(),
    "total_tests": len(results),
    "llms_tested": len(llms),
    "test_cases": len(test_cases),
    "results": results,
    "metrics": metrics
}

with open(cleaned_dir / "results.json", "w") as f:
    json.dump(cleaned_data, f, indent=2)

print(f"✅ Created test data for session: {session_id}")
print(f"📊 Run: python visualize_and_save.py --session {session_id}")