# llm.py
# Builds the prompt and calls the Gemini API.
# To switch to Claude Sonnet 4.6, replace the contents of call_llm() only.

from google import genai
from config import (
    GEMINI_API_KEY,
    GEMINI_MODEL,
    SYSTEM_PROMPT,
    USER_PROMPT_TEMPLATE,
)


def build_prompt(signals: list[str], past_ideas: list[str]) -> str:
    research_signals = "\n".join(f"- {s}" for s in signals) if signals else "No signals collected today."
    past_ideas_text = "\n".join(f"- {t}" for t in past_ideas) if past_ideas else "None yet — this is the first run."
    return USER_PROMPT_TEMPLATE.format(
        research_signals=research_signals,
        past_ideas=past_ideas_text,
    )


def call_llm(prompt: str) -> str:
    client = genai.Client(api_key=GEMINI_API_KEY)
    response = client.models.generate_content(
        model=GEMINI_MODEL,
        contents=prompt,
        config={
            "system_instruction": SYSTEM_PROMPT,
        },
    )
    return response.text.strip()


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
    output = call_llm(prompt)
    titles = extract_idea_titles(output)
    return output, titles