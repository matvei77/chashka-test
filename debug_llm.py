#!/usr/bin/env python3
"""
Debug script to test LLM handler directly
"""

import asyncio
import os
import sys
from pathlib import Path

# Try to load dotenv if available
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

sys.path.insert(0, str(Path(__file__).parent))

from llm_handler import LLMHandler

async def test_llm():
    api_key = os.getenv('OPENROUTER_API_KEY')
    if not api_key:
        print("❌ Error: OPENROUTER_API_KEY not found")
        return
    
    handler = LLMHandler(api_key)
    
    # Test with a simple prompt
    model = "openai/gpt-3.5-turbo"  # Use a known working model first
    prompt = "Say hello in one word"
    
    print(f"Testing {model}...")
    print(f"Prompt: {prompt}")
    
    try:
        response = await handler.get_completion(
            model=model,
            prompt=prompt,
            temperature=0.7,
            max_tokens=10
        )
        
        print(f"Response type: {type(response)}")
        print(f"Response: {response}")
        
        # If it's a dict, show keys
        if isinstance(response, dict):
            print(f"Response keys: {response.keys()}")
            
    except Exception as e:
        print(f"Error: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(test_llm())