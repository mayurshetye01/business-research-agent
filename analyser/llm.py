"""
LLM Analyser — Sends collected items to an LLM for deep analysis.
Supports two providers, switchable via config.yaml:
  - "gemini"  → Google Gemini 1.5 Flash (free tier)
  - "claude"  → Anthropic Claude Opus   (paid, higher accuracy)

See AGENT_CONTEXT.md section 4 for full provider details.
"""

import json
import logging
import uuid
from typing import List, Dict

log = logging.getLogger(__name__)

MAX_CONTENT_CHARS = 80_000


class LLMAnalyser:

    def __init__(self, cfg: dict):
        self.cfg = cfg
        self.llm_cfg = cfg.get("llm", {})
        self.provider = self.llm_cfg.get("provider", "gemini").lower()
        self.max_tokens = self.llm_cfg.get("max_tokens", 4000)
        self.temperature = self.llm_cfg.get("temperature", 0.3)
        self.business_context = cfg.get("business_context", "")
        self._client = None

    def _get_claude_client(self):
        if self._client is None:
            import anthropic
            self._client = anthropic.Anthropic(
                api_key=self.cfg["api_keys"]["anthropic"]
            )
        return self._client

    def _get_gemini_client(self):
        if self._client is None:
            from google import genai
            self._client = genai.Client(api_key=self.cfg["api_keys"]["gemini"])
        return self._client

    # ── Public entry point ─────────────────────────────────────────────────────

    def analyse(self, items: List[Dict], feedback_context: Dict) -> List[Dict]:
        """
        Send all new items to the configured LLM in one call.
        Returns a list of structured finding dicts.
        See AGENT_CONTEXT.md section 3.1 for why this is a single call.
        """
        if not items:
            return []

        system_prompt = self._build_system_prompt(feedback_context)
        user_prompt = self._build_user_prompt(items)

        log.info(f"  Sending {len(items)} items to [{self.provider}]...")

        if self.provider == "claude":
            raw = self._call_claude(system_prompt, user_prompt)
        elif self.provider == "gemini":
            raw = self._call_gemini(system_prompt, user_prompt)
        else:
            log.error(f"  Unknown LLM provider: '{self.provider}'. "
                      f"Valid options are 'claude' or 'gemini'.")
            return []

        if not raw:
            return []

        findings = self._parse_response(raw)
        log.info(f"  LLM returned {len(findings)} findings")
        return findings

    # ── Provider implementations ───────────────────────────────────────────────

    def _call_claude(self, system_prompt: str, user_prompt: str) -> str:
        """Call Anthropic Claude API."""
        try:
            client = self._get_claude_client()
            model = self.llm_cfg.get("claude_model", "claude-opus-4-6")
            response = client.messages.create(
                model=model,
                max_tokens=self.max_tokens,
                temperature=self.temperature,
                system=system_prompt,
                messages=[{"role": "user", "content": user_prompt}]
            )
            return response.content[0].text
        except Exception as e:
            log.error(f"  Claude API error: {e}")
            return ""

    def _call_gemini(self, system_prompt: str, user_prompt: str) -> str:
        """
        Call Google Gemini API using the new google-genai SDK.
        System prompt is passed natively via the config parameter.
        See AGENT_CONTEXT.md section 4 for details.
        """
        try:
            from google.genai import types
            client = self._get_gemini_client()
            model_name = self.llm_cfg.get("gemini_model", "gemini-2.0-flash")
            response = client.models.generate_content(
                model=model_name,
                contents=user_prompt,
                config=types.GenerateContentConfig(
                    system_instruction=system_prompt,
                    max_output_tokens=self.max_tokens,
                    temperature=self.temperature,
                )
            )
            return response.text
        except Exception as e:
            log.error(f"  Gemini API error: {e}")
            return ""

    # ── Prompt builders ────────────────────────────────────────────────────────

    def _build_system_prompt(self, feedback_context: Dict) -> str:
        liked_titles = "\n".join(
            f"  - {item['title']}" for item in feedback_context.get("liked", [])
        ) or "  (none yet — this is an early run)"

        disliked_titles = "\n".join(
            f"  - {item['title']}" for item in feedback_context.get("disliked", [])
        ) or "  (none yet)"

        return f"""You are a sharp business intelligence analyst working exclusively for one person.
Your job is to read through raw collected data (Reddit posts, news articles, web search results)
and identify genuinely useful findings — new business opportunities, unmet needs, market gaps,
and interesting signals that the user has NOT yet considered.

== USER'S BUSINESS CONTEXT ==
{self.business_context}

== WHAT THE USER HAS FOUND USEFUL IN THE PAST ==
{liked_titles}

== WHAT THE USER HAS FOUND NOT RELEVANT ==
{disliked_titles}

== YOUR TASK ==
Analyse all the raw data provided. Extract 3 to 8 of the most interesting and relevant findings.
For each finding, produce a structured JSON object.

STRICT RULES:
- Prioritise DISCOVERY: surface ideas and opportunities the user has NOT thought of yet.
- Connect dots: if two separate items together suggest something interesting, combine them into one finding.
- Be direct and specific — avoid vague generalities like "this is a growing market".
- Do NOT repeat findings similar to what the user has disliked before.
- Weight findings that match what the user has liked before as higher relevance.
- If nothing genuinely useful was found, return an empty array — do not pad with weak findings.

== OUTPUT FORMAT ==
Return ONLY a valid JSON array. No preamble, no explanation, no markdown code fences.
Each element must have exactly these fields:

[
  {{
    "title": "Short compelling title (max 10 words)",
    "summary": "2-3 sentence plain-English summary. Written like a smart friend explaining it over coffee.",
    "deep_analysis": "4-6 sentences. Explain the opportunity or insight in depth. Connect to the user's specific situation — budget of 15 lakh INR, IT background, Goa location, 6-month timeline, small team of 2. Mention if this has been solved globally but not in India yet.",
    "so_what": "2-3 sentences. What concrete action could the user take with this information? Be specific.",
    "relevance_tag": "one of: HIGH, MEDIUM, TANGENTIAL",
    "relevance_score": <integer 1-10>,
    "topics": ["topic1", "topic2"],
    "sources": ["url1", "url2"],
    "memory_note": "If this connects to a pattern or previous theme, note it here. Otherwise empty string."
  }}
]

Return ONLY the JSON array. Nothing else."""

    def _build_user_prompt(self, items: List[Dict]) -> str:
        lines = [
            f"Here are {len(items)} raw items collected today. Analyse them and return findings.\n",
            "=" * 60,
            ]

        total_chars = 0
        included = 0
        for i, item in enumerate(items, 1):
            block = (
                f"\n[ITEM {i}]\n"
                f"Source:  {item.get('source', 'unknown')}\n"
                f"Title:   {item.get('title', '')}\n"
                f"URL:     {item.get('url', '')}\n"
                f"Content:\n{item.get('content', '')[:800]}\n"
                f"{'-' * 40}"
            )
            if total_chars + len(block) > MAX_CONTENT_CHARS:
                lines.append(
                    f"\n[... {len(items) - i + 1} more items omitted — "
                    f"token limit reached. {included} items sent.]"
                )
                break
            lines.append(block)
            total_chars += len(block)
            included += 1

        return "\n".join(lines)

    # ── Response parser (shared by all providers) ──────────────────────────────

    @staticmethod
    def _parse_response(raw: str) -> List[Dict]:
        """
        Parse the JSON array returned by the LLM.
        Handles markdown code fence wrapping defensively (Gemini often adds these).
        See AGENT_CONTEXT.md section 3.2.
        """
        raw = raw.strip()

        # Strip markdown code fences if present
        if raw.startswith("```"):
            lines = raw.split("\n")
            inner = lines[1:] if len(lines) > 1 else lines
            if inner and inner[-1].strip() == "```":
                inner = inner[:-1]
            raw = "\n".join(inner).strip()

        try:
            findings = json.loads(raw)
            if not isinstance(findings, list):
                log.warning("  LLM response was not a JSON array — got: "
                            + type(findings).__name__)
                return []

            processed = []
            for f in findings:
                if not isinstance(f, dict):
                    continue

                f["id"] = str(uuid.uuid4())[:8]

                tag = str(f.get("relevance_tag", "MEDIUM")).upper()
                f["relevance_tag"] = {
                    "HIGH":       "🟢 High",
                    "MEDIUM":     "🟡 Medium",
                    "TANGENTIAL": "🔴 Tangential",
                }.get(tag, "🟡 Medium")

                f.setdefault("title", "Untitled finding")
                f.setdefault("summary", "")
                f.setdefault("deep_analysis", "")
                f.setdefault("so_what", "")
                f.setdefault("relevance_score", 5)
                f.setdefault("topics", [])
                f.setdefault("sources", [])
                f.setdefault("memory_note", "")

                processed.append(f)

            processed.sort(key=lambda x: x.get("relevance_score", 0), reverse=True)
            return processed

        except json.JSONDecodeError as e:
            log.error(f"  Failed to parse LLM JSON response: {e}")
            log.debug(f"  Raw response (first 500 chars):\n{raw[:500]}")
            return []
