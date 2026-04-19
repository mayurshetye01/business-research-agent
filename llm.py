# llm.py
# Builds the prompt and calls the selected LLM.
# Model is selected based on the LLM_MODEL_TYPE environment variable.
# Supported values: "gemini", "openai", "claude"

import os
from google import genai
from openai import OpenAI
import anthropic
from config import (
    GEMINI_API_KEY,
    GEMINI_MODEL,
    OPENAI_API_KEY,
    OPENAI_MODEL,
    ANTHROPIC_API_KEY,
    ANTHROPIC_MODEL,
    SYSTEM_PROMPT,
    USER_PROMPT_TEMPLATE,
)

LLM_MODEL_TYPE = os.getenv("LLM_MODEL_TYPE", "gemini").lower()


def build_prompt(signals: list[str], past_ideas: list[str]) -> str:
    research_signals = "\n".join(f"- {s}" for s in signals) if signals else "No signals collected today."
    past_ideas_text = "\n".join(f"- {t}" for t in past_ideas) if past_ideas else "None yet — this is the first run."
    return USER_PROMPT_TEMPLATE.format(
        research_signals=research_signals,
        past_ideas=past_ideas_text,
    )


def call_gemini(prompt: str) -> str:
    client = genai.Client(api_key=GEMINI_API_KEY)
    response = client.models.generate_content(
        model=GEMINI_MODEL,
        contents=prompt,
        config={
            "system_instruction": SYSTEM_PROMPT,
        },
    )
    return response.text.strip()


def call_openai(prompt: str) -> str:
    client = OpenAI(api_key=OPENAI_API_KEY)
    response = client.chat.completions.create(
        model=OPENAI_MODEL,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": prompt},
        ],
    )
    return response.choices[0].message.content.strip()


def call_claude(prompt: str) -> str:
    client = anthropic.Anthropic(api_key=ANTHROPIC_API_KEY)
    response = client.messages.create(
        model=ANTHROPIC_MODEL,
        max_tokens=4096,
        system=SYSTEM_PROMPT,
        messages=[
            {"role": "user", "content": prompt},
        ],
    )
    return response.content[0].text.strip()


def call_llm(prompt: str) -> str:
    if LLM_MODEL_TYPE == "gemini":
        return call_gemini(prompt)
    elif LLM_MODEL_TYPE == "openai":
        return call_openai(prompt)
    elif LLM_MODEL_TYPE == "claude":
        return call_claude(prompt)
    else:
        raise ValueError(f"Unsupported LLM_MODEL_TYPE: '{LLM_MODEL_TYPE}'. Must be one of: gemini, openai, claude.")


def extract_idea_titles(llm_output: str) -> list[str]:
    titles = []
    paragraphs = [p.strip() for p in llm_output.split("\n\n") if p.strip()]
    for paragraph in paragraphs:
        first_sentence = paragraph.split(".")[0].strip()
        if first_sentence and len(first_sentence) > 10:
            titles.append(first_sentence)
    return titles


def generate_ideas(signals: list[str], past_ideas: list[str]) -> tuple[str, list[str]]:
    prompt = build_prompt(signals, past_ideas)
    print("*" * 40)
    print(prompt)
    print("*" * 40)

    output = call_llm(prompt)
    titles = extract_idea_titles(output)
    return output, titles