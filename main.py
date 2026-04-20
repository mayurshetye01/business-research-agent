# main.py
# Entry point — orchestrates the full pipeline in sequence.
# Handles all errors and triggers failure email if anything goes wrong.

import traceback
from scraper import scrape_all
from filter import prepare_signals
from llm import generate_ideas
from email_sender import send_ideas_email, send_error_email
from storage import initialise_db, fetch_past_idea_titles, save_idea_titles


def run():
    print("Initialising ...")
    initialise_db()

    past_ideas = fetch_past_idea_titles()

    raw_signals = scrape_all()

    filtered_signals = prepare_signals(raw_signals)

    print("Generating ideas...")
    ideas_text, idea_titles = generate_ideas(filtered_signals, past_ideas)

    print("Sending emails...")
    send_ideas_email(ideas_text)

    save_idea_titles(idea_titles)

    print("Run completed successfully.")


if __name__ == "__main__":
    try:
        run()
    except Exception:
        error_details = traceback.format_exc()
        try:
            send_error_email(error_details)
        except Exception as email_error:
            print(f"Failed to send error email: {email_error}")
        raise