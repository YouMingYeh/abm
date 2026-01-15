"""
Unified LLM Client Wrapper.
Provides consistent interface for Gemini and OpenAI models.
"""

from typing import Optional
import os


class LLMClient:
    """
    Unified LLM client that abstracts Gemini and OpenAI APIs.

    Usage:
        client = LLMClient(provider="openai", api_key="...")
        response = client.generate(prompt, temperature=0.0, max_tokens=50)
    """

    def __init__(self, provider: str = "gemini", api_key: str = None, model_name: str = None):
        """
        Initialize LLM client.

        Args:
            provider: "gemini" or "openai"
            api_key: API key (or set via environment variable)
            model_name: Model name override (uses default if None)
        """
        self.provider = provider.lower()
        self.model_name = model_name

        if self.provider == "gemini":
            self._init_gemini(api_key)
        elif self.provider == "openai":
            self._init_openai(api_key)
        else:
            raise ValueError(f"Unknown provider: {provider}. Use 'gemini' or 'openai'")

    def _init_gemini(self, api_key: str):
        """Initialize Google Gemini client."""
        import google.genai as genai

        key = api_key or os.environ.get("GOOGLE_API_KEY")
        if not key:
            raise ValueError("GOOGLE_API_KEY not set")

        self._client = genai.Client(api_key=key)
        self.model_name = self.model_name or "gemini-flash-lite-latest"
        print(f"   LLM Provider: Gemini ({self.model_name})")

    def _init_openai(self, api_key: str):
        """Initialize OpenAI client."""
        from openai import OpenAI

        key = api_key or os.environ.get("OPENAI_API_KEY")
        if not key:
            raise ValueError("OPENAI_API_KEY not set")

        self._client = OpenAI(api_key=key)
        self.model_name = self.model_name or "gpt-5-nano"
        print(f"   LLM Provider: OpenAI ({self.model_name})")

    def generate(self, prompt: str, temperature: float = 0.0,
                 max_tokens: int = 50) -> str:
        """
        Generate text from prompt.

        Args:
            prompt: Input prompt
            temperature: Sampling temperature (0.0 = deterministic)
            max_tokens: Maximum output tokens

        Returns:
            Generated text string
        """
        if self.provider == "gemini":
            return self._generate_gemini(prompt, temperature, max_tokens)
        else:
            return self._generate_openai(prompt, temperature, max_tokens)

    def _generate_gemini(self, prompt: str, temperature: float, max_tokens: int) -> str:
        """Generate using Gemini API."""
        response = self._client.models.generate_content(
            model=self.model_name,
            contents=prompt,
            config={
                "temperature": temperature,
                "max_output_tokens": max_tokens,
            }
        )
        return response.text

    def _generate_openai(self, prompt: str, temperature: float, max_tokens: int) -> str:
        """Generate using OpenAI API."""
        params = {
            "model": self.model_name,
            "messages": [{"role": "user", "content": prompt}],
        }

        # gpt-5-nano: no token limit, no temperature (uses defaults)
        if self.model_name == "gpt-5-nano":
            pass  # Don't set max_completion_tokens or temperature
        else:
            params["max_completion_tokens"] = max_tokens
            params["temperature"] = temperature

        response = self._client.chat.completions.create(**params)
        return response.choices[0].message.content or ""


def create_llm_client(api_key: str = None, provider: str = None, model_name: str = None) -> LLMClient:
    """
    Factory function to create LLM client.

    Auto-detects provider from environment if not specified:
    - If OPENAI_API_KEY is set, uses OpenAI
    - If GOOGLE_API_KEY is set, uses Gemini

    Args:
        api_key: API key (optional, uses env var if not provided)
        provider: "gemini" or "openai" (optional, auto-detects if not provided)
        model_name: Model name override (optional)

    Returns:
        Configured LLMClient instance
    """
    if provider:
        return LLMClient(provider=provider, api_key=api_key, model_name=model_name)

    # Auto-detect from environment
    if os.environ.get("OPENAI_API_KEY"):
        return LLMClient(provider="openai", api_key=api_key, model_name=model_name)
    elif os.environ.get("GOOGLE_API_KEY"):
        return LLMClient(provider="gemini", api_key=api_key, model_name=model_name)
    else:
        raise ValueError("No API key found. Set OPENAI_API_KEY or GOOGLE_API_KEY")
