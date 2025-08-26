#!/usr/bin/env python3
"""
Quick test script to test DeepSeek with a few selected test cases
"""

import asyncio
import os
from dotenv import load_dotenv
from chashka_test import ChashkaTestRunner

load_dotenv()

async def main():
    # Create a test runner
    api_key = os.getenv('OPENROUTER_API_KEY')
    if not api_key:
        print("Error: OPENROUTER_API_KEY not found in environment")
        return
        
    runner = ChashkaTestRunner(
        api_key=api_key,
        models=["deepseek/deepseek-chat-v3.1"],
        retries=2,
        timeout=30,
        generate_charts=True,
        output_dir="quick_results",
        verbose=True
    )
    
    # Select only first 10 test cases for quick testing
    all_tests = runner.test_suite.get_all_tests()
    quick_tests = all_tests[:10]
    runner.test_suite.test_cases = quick_tests
    
    print(f"Running quick test with {len(quick_tests)} test cases...")
    
    # Run the tests
    await runner.run()

if __name__ == "__main__":
    asyncio.run(main())