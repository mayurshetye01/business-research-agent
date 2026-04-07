import os
import requests
from dotenv import load_dotenv

load_dotenv()

OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY")
if not OPENROUTER_API_KEY:
    raise ValueError("Please set OPENROUTER_API_KEY in .env file")

OPENROUTER_API_URL = "https://openrouter.ai/api/v1/chat/completions"

# CORRECT model names for DeepSeek on OpenRouter:
# - deepseek/deepseek-chat (latest, pay-per-use but cheap)
# - deepseek/deepseek-r1 (reasoning model)
# - deepseek/deepseek-r1-distill-qwen-32b (distilled version)
# For free tier, try: "google/gemini-2.0-flash-exp:free" or "meta-llama/llama-3.2-3b-instruct:free"

DEFAULT_MODEL = "deepseek/deepseek-chat"  # Remove ":free" suffix - it doesn't work

def call_deepseek(prompt: str, model: str = DEFAULT_MODEL) -> str:
    headers = {
        "Authorization": f"Bearer {OPENROUTER_API_KEY}",
        "Content-Type": "application/json",
        # REQUIRED headers for OpenRouter (without these, some requests fail)
        "HTTP-Referer": "http://localhost:8000",  # Your app's URL
        "X-Title": "Business Ideas Generator",
    }

    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": "You are a creative business idea generator. Always output valid JSON."},
            {"role": "user", "content": prompt}
        ],
        "temperature": 0.85,
        "max_tokens": 2048,
    }

    try:
        response = requests.post(OPENROUTER_API_URL, headers=headers, json=payload, timeout=90)

        # Better error handling
        if response.status_code == 404:
            print(f"Error response: {response.text}")
            raise RuntimeError(f"Model '{model}' not found. Check available models at https://openrouter.ai/models")

        response.raise_for_status()
        data = response.json()
        return data["choices"][0]["message"]["content"]
    except requests.exceptions.RequestException as e:
        raise RuntimeError(f"OpenRouter API call failed: {e}")

# This module is deprecated. Use gpt_client.py for GPT-4o support.
