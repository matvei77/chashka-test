#!/usr/bin/env python3
"""
LLM Handler Module - Manages OpenRouter API interactions
"""

import asyncio
import json
import os
import time
from dataclasses import dataclass
from typing import Dict, List, Optional, Any
import aiohttp
import requests
from openai import AsyncOpenAI, OpenAI
import backoff


@dataclass
class ModelConfig:
    """Configuration for a specific model"""
    model_id: str
    display_name: str
    provider: str
    context_length: int = 4096
    max_output_tokens: int = 1000
    cost_per_1k_input: float = 0.0
    cost_per_1k_output: float = 0.0
    supports_vision: bool = False
    supports_functions: bool = False


# Popular models available on OpenRouter
AVAILABLE_MODELS = {
    # OpenAI Models
    "gpt-4": ModelConfig(
        model_id="openai/gpt-4",
        display_name="GPT-4",
        provider="OpenAI",
        context_length=8192,
        cost_per_1k_input=0.03,
        cost_per_1k_output=0.06
    ),
    "gpt-4-turbo": ModelConfig(
        model_id="openai/gpt-4-turbo",
        display_name="GPT-4 Turbo",
        provider="OpenAI",
        context_length=128000,
        cost_per_1k_input=0.01,
        cost_per_1k_output=0.03
    ),
    "gpt-3.5-turbo": ModelConfig(
        model_id="openai/gpt-3.5-turbo",
        display_name="GPT-3.5 Turbo",
        provider="OpenAI",
        context_length=16385,
        cost_per_1k_input=0.0005,
        cost_per_1k_output=0.0015
    ),
    
    # Anthropic Models
    "claude-3-opus": ModelConfig(
        model_id="anthropic/claude-3-opus",
        display_name="Claude 3 Opus",
        provider="Anthropic",
        context_length=200000,
        cost_per_1k_input=0.015,
        cost_per_1k_output=0.075
    ),
    "claude-3-sonnet": ModelConfig(
        model_id="anthropic/claude-3-sonnet",
        display_name="Claude 3 Sonnet",
        provider="Anthropic",
        context_length=200000,
        cost_per_1k_input=0.003,
        cost_per_1k_output=0.015
    ),
    "claude-3-haiku": ModelConfig(
        model_id="anthropic/claude-3-haiku",
        display_name="Claude 3 Haiku",
        provider="Anthropic",
        context_length=200000,
        cost_per_1k_input=0.00025,
        cost_per_1k_output=0.00125
    ),
    "claude-3.5-sonnet": ModelConfig(
        model_id="anthropic/claude-3.5-sonnet",
        display_name="Claude 3.5 Sonnet",
        provider="Anthropic",
        context_length=200000,
        cost_per_1k_input=0.003,
        cost_per_1k_output=0.015
    ),
    
    # Google Models
    "gemini-pro": ModelConfig(
        model_id="google/gemini-pro",
        display_name="Gemini Pro",
        provider="Google",
        context_length=32760,
        cost_per_1k_input=0.000125,
        cost_per_1k_output=0.000375
    ),
    "gemini-flash": ModelConfig(
        model_id="google/gemini-flash-1.5",
        display_name="Gemini 1.5 Flash",
        provider="Google",
        context_length=1000000,
        cost_per_1k_input=0.00025,
        cost_per_1k_output=0.00075
    ),
    
    # Meta Models
    "llama-3.1-70b": ModelConfig(
        model_id="meta-llama/llama-3.1-70b-instruct",
        display_name="Llama 3.1 70B",
        provider="Meta",
        context_length=131072,
        cost_per_1k_input=0.00059,
        cost_per_1k_output=0.00079
    ),
    "llama-3.2-90b": ModelConfig(
        model_id="meta-llama/llama-3.2-90b-instruct",
        display_name="Llama 3.2 90B",
        provider="Meta",
        context_length=131072,
        cost_per_1k_input=0.00090,
        cost_per_1k_output=0.00090
    ),
    
    # Mistral Models
    "mixtral-8x7b": ModelConfig(
        model_id="mistralai/mixtral-8x7b-instruct",
        display_name="Mixtral 8x7B",
        provider="Mistral",
        context_length=32768,
        cost_per_1k_input=0.00024,
        cost_per_1k_output=0.00024
    ),
    "mistral-large": ModelConfig(
        model_id="mistralai/mistral-large",
        display_name="Mistral Large",
        provider="Mistral",
        context_length=32768,
        cost_per_1k_input=0.002,
        cost_per_1k_output=0.006
    ),
    
    # Other Models
    "qwen-72b": ModelConfig(
        model_id="qwen/qwen-2.5-72b-instruct",
        display_name="Qwen 2.5 72B",
        provider="Alibaba",
        context_length=32768,
        cost_per_1k_input=0.00035,
        cost_per_1k_output=0.00040
    ),
    "deepseek-chat": ModelConfig(
        model_id="deepseek/deepseek-chat",
        display_name="DeepSeek Chat",
        provider="DeepSeek",
        context_length=32768,
        cost_per_1k_input=0.00014,
        cost_per_1k_output=0.00028
    )
}


class LLMHandler:
    """Handles all LLM API interactions through OpenRouter"""
    
    def __init__(
        self,
        api_key: str,
        base_url: str = "https://openrouter.ai/api/v1",
        max_retries: int = 3,
        timeout: int = 30,
        rate_limit_delay: float = 1.0
    ):
        self.api_key = api_key
        self.base_url = base_url
        self.max_retries = max_retries
        self.timeout = timeout
        self.rate_limit_delay = rate_limit_delay
        
        # Initialize OpenAI clients for OpenRouter
        self.client = OpenAI(
            api_key=api_key,
            base_url=base_url,
            timeout=timeout,
            default_headers={
                "HTTP-Referer": "https://github.com/chashka-test",
                "X-Title": "Chashka Test Suite"
            }
        )
        
        self.async_client = AsyncOpenAI(
            api_key=api_key,
            base_url=base_url,
            timeout=timeout,
            default_headers={
                "HTTP-Referer": "https://github.com/chashka-test",
                "X-Title": "Chashka Test Suite"
            }
        )
        
        # Track usage
        self.total_tokens_used = 0
        self.total_cost = 0.0
        self.request_count = 0
    
    def get_model_config(self, model: str) -> Optional[ModelConfig]:
        """Get configuration for a model"""
        # Check if it's a short name
        if model in AVAILABLE_MODELS:
            return AVAILABLE_MODELS[model]
        
        # Check if it's a full model ID
        for config in AVAILABLE_MODELS.values():
            if config.model_id == model:
                return config
        
        # Return a default config for unknown models
        return ModelConfig(
            model_id=model,
            display_name=model,
            provider="Unknown"
        )
    
    @backoff.on_exception(
        backoff.expo,
        (requests.exceptions.RequestException, Exception),
        max_tries=3,
        max_time=60
    )
    async def get_completion(
        self,
        model: str,
        prompt: str,
        max_tokens: int = 100,
        temperature: float = 0.7,
        system_prompt: Optional[str] = None
    ) -> str:
        """Get completion from LLM with retry logic"""
        
        # Prepare messages
        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})
        
        # Use full model ID if short name provided
        model_config = self.get_model_config(model)
        model_id = model_config.model_id if model_config else model
        
        try:
            # Add rate limiting
            await asyncio.sleep(self.rate_limit_delay)
            
            # Make API call (disable tools to avoid tool_use errors)
            completion = await self.async_client.chat.completions.create(
                model=model_id,
                messages=messages,
                max_tokens=max_tokens,
                temperature=temperature,
                tools=None,  # Explicitly disable tools
                tool_choice=None  # Ensure no tool choice
            )
            
            # Extract response
            response = completion.choices[0].message.content or ""
            
            # Update usage stats
            if hasattr(completion, 'usage'):
                self.total_tokens_used += completion.usage.total_tokens
                if model_config:
                    input_cost = (completion.usage.prompt_tokens / 1000) * model_config.cost_per_1k_input
                    output_cost = (completion.usage.completion_tokens / 1000) * model_config.cost_per_1k_output
                    self.total_cost += input_cost + output_cost
            
            self.request_count += 1
            
            return response
            
        except Exception as e:
            print(f"Error getting completion from {model_id}: {str(e)}")
            raise
    
    def get_completion_sync(
        self,
        model: str,
        prompt: str,
        max_tokens: int = 100,
        temperature: float = 0.7,
        system_prompt: Optional[str] = None
    ) -> str:
        """Synchronous version of get_completion"""
        
        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})
        
        model_config = self.get_model_config(model)
        model_id = model_config.model_id if model_config else model
        
        try:
            time.sleep(self.rate_limit_delay)
            
            completion = self.client.chat.completions.create(
                model=model_id,
                messages=messages,
                max_tokens=max_tokens,
                temperature=temperature,
                tools=None,  # Explicitly disable tools
                tool_choice=None  # Ensure no tool choice
            )
            
            response = completion.choices[0].message.content or ""
            
            if hasattr(completion, 'usage'):
                self.total_tokens_used += completion.usage.total_tokens
                if model_config:
                    input_cost = (completion.usage.prompt_tokens / 1000) * model_config.cost_per_1k_input
                    output_cost = (completion.usage.completion_tokens / 1000) * model_config.cost_per_1k_output
                    self.total_cost += input_cost + output_cost
            
            self.request_count += 1
            
            return response
            
        except Exception as e:
            print(f"Error getting completion from {model_id}: {str(e)}")
            raise
    
    async def batch_completions(
        self,
        requests: List[Dict[str, Any]],
        max_concurrent: int = 5
    ) -> List[str]:
        """Process multiple completion requests concurrently"""
        
        semaphore = asyncio.Semaphore(max_concurrent)
        
        async def process_request(req: Dict[str, Any]) -> str:
            async with semaphore:
                return await self.get_completion(**req)
        
        tasks = [process_request(req) for req in requests]
        return await asyncio.gather(*tasks, return_exceptions=True)
    
    def get_available_models(self) -> Dict[str, ModelConfig]:
        """Get list of available models"""
        return AVAILABLE_MODELS.copy()
    
    def fetch_live_models(self) -> List[Dict]:
        """Fetch current model list from OpenRouter API"""
        try:
            response = requests.get(
                f"{self.base_url}/models",
                headers={"Authorization": f"Bearer {self.api_key}"}
            )
            response.raise_for_status()
            return response.json().get('data', [])
        except Exception as e:
            print(f"Error fetching live models: {e}")
            return []
    
    def get_usage_stats(self) -> Dict:
        """Get current usage statistics"""
        return {
            "total_tokens": self.total_tokens_used,
            "total_cost_usd": round(self.total_cost, 4),
            "request_count": self.request_count,
            "avg_tokens_per_request": self.total_tokens_used // max(self.request_count, 1)
        }
    
    def reset_usage_stats(self) -> None:
        """Reset usage statistics"""
        self.total_tokens_used = 0
        self.total_cost = 0.0
        self.request_count = 0


def list_available_models():
    """Print available models in a nice format"""
    from rich.console import Console
    from rich.table import Table
    
    console = Console()
    
    table = Table(title="Available Models on OpenRouter")
    table.add_column("Short Name", style="cyan")
    table.add_column("Model ID", style="green")
    table.add_column("Provider", style="yellow")
    table.add_column("Context", style="blue")
    table.add_column("Input $/1K", style="magenta")
    table.add_column("Output $/1K", style="magenta")
    
    for short_name, config in AVAILABLE_MODELS.items():
        table.add_row(
            short_name,
            config.model_id,
            config.provider,
            f"{config.context_length:,}",
            f"${config.cost_per_1k_input:.4f}",
            f"${config.cost_per_1k_output:.4f}"
        )
    
    console.print(table)


def test_model_connection(api_key: str, model: str = "claude-3-haiku") -> bool:
    """Test connection to a model"""
    try:
        handler = LLMHandler(api_key)
        response = handler.get_completion_sync(
            model=model,
            prompt="Say 'Hello, World!' in one word.",
            max_tokens=10
        )
        print(f"✓ Connection successful. Response: {response}")
        return True
    except Exception as e:
        print(f"✗ Connection failed: {e}")
        return False


if __name__ == "__main__":
    # Test the module
    import sys
    
    api_key = os.getenv("OPENROUTER_API_KEY")
    
    if not api_key:
        print("Error: OPENROUTER_API_KEY environment variable not set")
        sys.exit(1)
    
    print("Testing OpenRouter LLM Handler")
    print("=" * 50)
    
    # List available models
    list_available_models()
    
    # Test connection
    print("\n" + "=" * 50)
    print("Testing model connection...")
    print("-" * 50)
    
    if test_model_connection(api_key, "claude-3-haiku"):
        print("\n✓ LLM Handler is working correctly!")
    else:
        print("\n✗ LLM Handler test failed")
        sys.exit(1)
    
    # Test async functionality
    print("\n" + "=" * 50)
    print("Testing async batch processing...")
    print("-" * 50)
    
    async def test_batch():
        handler = LLMHandler(api_key)
        
        requests = [
            {"model": "claude-3-haiku", "prompt": "What is 2+2?", "max_tokens": 10},
            {"model": "gpt-3.5-turbo", "prompt": "What is the capital of France?", "max_tokens": 10}
        ]
        
        results = await handler.batch_completions(requests, max_concurrent=2)
        
        for i, result in enumerate(results):
            if isinstance(result, Exception):
                print(f"Request {i+1} failed: {result}")
            else:
                print(f"Request {i+1} response: {result}")
        
        # Print usage stats
        print("\nUsage Statistics:")
        stats = handler.get_usage_stats()
        for key, value in stats.items():
            print(f"  {key}: {value}")
    
    asyncio.run(test_batch())