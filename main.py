#!/usr/bin/env python3
"""
Daily Business Idea Generator for Couples - Main Entry Point
"""
import argparse
from datetime import datetime
from pathlib import Path

from database import init_db, add_feedback
from collectors import collect_all_trends  # Changed: use centralized collector
from generators import build_prompt, call_gpt
from storage import save_output

PROFILE_PATH = Path("profile.json")

def load_profile():
    """Load user profile from JSON file."""
    if not PROFILE_PATH.exists():
        raise FileNotFoundError(f"Missing {PROFILE_PATH}")
    import json
    with open(PROFILE_PATH, "r") as f:
        return json.load(f)

def generate():
    """Generate daily business ideas."""
    # Collect trends using config.yaml (all sources handled automatically)
    trends = collect_all_trends()

    if not trends:
        print("⚠️ Warning: No trends collected. Using fallback mode.")
        trends = ["No fresh data today. Use general knowledge about emerging technologies."]

    print("📋 Loading your joint profile...")
    profile = load_profile()

    print("🧠 Building prompt with feedback memory...")
    prompt = build_prompt(trends, profile)

    print("🤖 Calling GPT-4o API – may take 20-40 seconds...")
    raw_output = call_gpt(prompt)

    today = datetime.now().strftime("%Y-%m-%d")
    print(f"💾 Saving ideas for {today}...")
    save_output(raw_output, today)

    print("\n🎉 Generation complete! Use the following command to rate ideas:")
    print(f"   python main.py rate --date {today} --idea 1 --vote up --user YourName")
    print("   (replace 1 with idea number, up/down, and your name)\n")

def rate_command(args):
    """Handle rating: python main.py rate --date YYYY-MM-DD --idea N --vote up --user Name"""
    vote = 1 if args.vote.lower() == "up" else 0
    add_feedback(args.date, args.idea, args.user, vote)

def main():
    parser = argparse.ArgumentParser(description="Business Idea Generator for Couples")
    subparsers = parser.add_subparsers(dest="command", help="Subcommands")

    # Generate command (default)
    gen_parser = subparsers.add_parser("generate", help="Generate daily ideas")
    gen_parser.set_defaults(func=lambda args: generate())

    # Rate command
    rate_parser = subparsers.add_parser("rate", help="Rate an idea")
    rate_parser.add_argument("--date", required=True, help="Date in YYYY-MM-DD format")
    rate_parser.add_argument("--idea", type=int, required=True, help="Idea number (1-5)")
    rate_parser.add_argument("--vote", required=True, choices=["up", "down"], help="up or down")
    rate_parser.add_argument("--user", required=True, help="Your name (e.g., Alex or Jamie)")
    rate_parser.set_defaults(func=rate_command)

    args = parser.parse_args()

    # Initialize database on first run
    init_db()

    if hasattr(args, "func"):
        args.func(args)
    else:
        # Default to generate if no subcommand
        generate()

if __name__ == "__main__":
    main()