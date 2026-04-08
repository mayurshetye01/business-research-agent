from openai import OpenAI
import os
from dotenv import load_dotenv
from openai.types.chat import ChatCompletionMessageParam

load_dotenv()

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
if not OPENAI_API_KEY:
    raise ValueError("Please set OPENAI_API_KEY in .env file")

client = OpenAI(api_key=OPENAI_API_KEY)

DEFAULT_MODEL = "gpt-5-nano"

def call_gpt(prompt: str, model: str = DEFAULT_MODEL) -> str:
    try:
        response = client.responses.create(
            model=model,
            input=prompt
        )
        return response.output_text
    except Exception as e:
        raise RuntimeError(f"OpenAI API call failed: {e}")
