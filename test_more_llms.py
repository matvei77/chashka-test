#!/usr/bin/env python3
"""
Test multiple LLMs and append results to existing session
"""

import asyncio
import os
import sys
from pathlib import Path
from datetime import datetime
import json

# Try to load dotenv if available
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

# Add the parent directory to path to import modules
sys.path.insert(0, str(Path(__file__).parent))

from llm_handler import LLMHandler
from test_cases import TestSuite
from storage import ResultStorage

async def test_single_model(model_name: str, session_dir: Path, api_key: str):
    """Test a single model and append results to existing session"""
    
    print(f"\n🚀 Testing {model_name}...")
    
    # Initialize components
    llm_handler = LLMHandler(api_key, max_retries=2, timeout=30)
    test_suite = TestSuite()
    storage = ResultStorage(session_dir, enable_master_db=True)
    
    # Get session ID from directory name
    session_id = session_dir.name.replace("session_", "")
    
    # Get first 10 tests for quick testing
    all_tests = test_suite.get_all_tests()[:10]
    
    results = []
    correct_count = 0
    
    for i, test in enumerate(all_tests, 1):
        print(f"  Test {i}/{len(all_tests)}: {test.id}", end=" ")
        
        try:
            # Run the test
            start_time = datetime.now()
            raw_response = await llm_handler.get_completion(
                model=model_name,
                prompt=test.question,
                temperature=1.0,  # Full freedom for the model
                max_tokens=2000   # Allow full reasoning
            )
            response_time = (datetime.now() - start_time).total_seconds()
            
            processed_response = raw_response.strip().lower() if raw_response else ""
            expected = test.answer.strip().lower()
            
            # Simple correctness check
            correct = expected in processed_response or processed_response in expected
            confidence = 1.0 if correct else 0.0
            
            if correct:
                correct_count += 1
                print("✓")
            else:
                print("✗")
            
            # Save to storage
            storage.save_raw_response(
                session_id=session_id,
                model=model_name,
                test_id=test.id,
                test_category=test.category.value,
                question=test.question,
                expected_answer=test.answer,
                raw_response=raw_response,
                processed_response=processed_response,
                correct=correct,
                confidence=confidence,
                response_time=response_time,
                tokens_used=0  # We don't have token count from this method
            )
            
        except Exception as e:
            print(f"❌ Error: {type(e).__name__}: {str(e)[:50]}")
            
            # Save error result
            storage.save_raw_response(
                session_id=session_id,
                model=model_name,
                test_id=test.id,
                test_category=test.category.value,
                question=test.question,
                expected_answer=test.answer,
                raw_response="",
                processed_response="",
                correct=False,
                confidence=0.0,
                response_time=0,
                tokens_used=0,
                error=str(e)
            )
    
    accuracy = (correct_count / len(all_tests)) * 100
    print(f"\n✅ {model_name} completed: {correct_count}/{len(all_tests)} correct ({accuracy:.1f}% accuracy)")
    
    return correct_count, len(all_tests)


async def main():
    # Check API key
    api_key = os.getenv('OPENROUTER_API_KEY')
    if not api_key:
        print("❌ Error: OPENROUTER_API_KEY not found in environment")
        return
    
    # Use existing session directory
    session_dir = Path("quick_results/session_20250825_231041")
    
    if not session_dir.exists():
        print(f"❌ Session directory not found: {session_dir}")
        return
    
    print(f"📁 Using existing session: {session_dir}")
    
    # List of models to test
    # Using real OpenRouter model names
    models_to_test = [
        "openai/gpt-5-nano",          # Classic GPT-3.5
        "openai/gpt-5-mini",             # GPT-4 mini version
        "openai/gpt-oss-20b:free",       # Fast Claude
        "openai/gpt-oss-120b"        # Google Gemini
    ]
    
    print(f"\n🧪 Testing {len(models_to_test)} additional models...")
    print("=" * 50)
    
    # Test each model
    total_results = {}
    for model in models_to_test:
        try:
            correct, total = await test_single_model(model, session_dir, api_key)
            total_results[model] = (correct, total)
        except Exception as e:
            print(f"❌ Failed to test {model}: {e}")
            total_results[model] = (0, 0)
    
    # Print summary
    print("\n" + "=" * 50)
    print("📊 TESTING COMPLETE - SUMMARY")
    print("=" * 50)
    
    for model, (correct, total) in total_results.items():
        if total > 0:
            accuracy = (correct / total) * 100
            print(f"{model:40} {correct:2}/{total:2} ({accuracy:.1f}%)")
        else:
            print(f"{model:40} FAILED")
    
    print(f"\n✨ Results saved to: {session_dir}")
    print(f"📊 Regenerate dashboard: python multi_llm_dashboard.py")


if __name__ == "__main__":
    asyncio.run(main())