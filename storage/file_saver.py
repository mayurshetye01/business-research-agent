import json
from pathlib import Path
from typing import Dict, List
from database import save_ideas_to_db

OUTPUT_DIR = Path(__file__).parent.parent / "output"
OUTPUT_DIR.mkdir(exist_ok=True)

def save_output(ideas_json: str, date_str: str):
    """Parse JSON, save markdown for humans, and store in DB."""
    try:
        parsed = json.loads(ideas_json)
        ideas = parsed.get("ideas", [])
        if not ideas:
            raise ValueError("No ideas found in LLM response")
    except Exception as e:
        ideas = [{"name": "Parse Error", "problem": f"LLM returned invalid JSON: {ideas_json[:200]}"}]
        parsed = {"ideas": ideas}

    # Save markdown
    md_path = OUTPUT_DIR / f"{date_str}.md"
    with open(md_path, "w", encoding="utf-8") as f:
        f.write(f"# Business Ideas for {date_str}\n\n")
        for i, idea in enumerate(ideas, 1):
            f.write(f"## {i}. {idea.get('name', 'Unnamed')}\n")
            f.write(f"**Tagline:** {idea.get('tagline', '')}\n\n")
            f.write(f"**Problem:** {idea.get('problem', '')}\n\n")
            f.write(f"**Solution:** {idea.get('solution', '')}\n\n")
            f.write(f"**Why now?** {idea.get('why_now', '')}\n\n")
            f.write(f"**Est. first-month cost:** ${idea.get('estimated_first_month_cost_usd', '?')}\n\n")
            f.write(f"**Time to launch:** {idea.get('time_to_launch_days', '?')} days\n\n")
            f.write(f"**Role split:** {idea.get('role_split', '')}\n\n")
            f.write("---\n\n")

    # Save to database
    save_ideas_to_db(date_str, ideas)

    # Save raw JSON
    json_path = OUTPUT_DIR / f"{date_str}.json"
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(parsed, f, indent=2, ensure_ascii=False)

    print(f"✅ Ideas saved to {md_path} and {json_path}")
    print(f"📊 Database updated with {len(ideas)} ideas for {date_str}")