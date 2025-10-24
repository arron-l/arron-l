from __future__ import annotations
import argparse
import json
import os
from typing import Optional
from dotenv import load_dotenv
from .models import UserPreferences
from .loader import load_vendors_from_json
from .planner import HeuristicPlanner
try:
    from .gpt_wrapper import GPTPlanner
except Exception:
    GPTPlanner = None  # type: ignore


def run_cli():
    load_dotenv()
    parser = argparse.ArgumentParser(description="Custom GPT Itinerary Planner")
    parser.add_argument("--city", required=False, help="City to plan in")
    parser.add_argument("--date", required=False, help="ISO date")
    parser.add_argument("--start", type=int, default=9, help="Start hour (0-23)")
    parser.add_argument("--end", type=int, default=21, help="End hour (0-23)")
    parser.add_argument("--budget", type=int, default=None, help="Budget level 1-4")
    parser.add_argument("--interests", nargs="*", default=[], help="Categories of interest")
    parser.add_argument("--must", nargs="*", default=[], help="Must-have tags")
    parser.add_argument("--avoid", nargs="*", default=[], help="Avoid tags")
    parser.add_argument("--vendors", default="/workspace/data/vendors.sample.json", help="Path to vendors JSON")
    parser.add_argument("--use-gpt", action="store_true", help="Use GPT planner if API key set")
    parser.add_argument("--non-interactive", action="store_true", help="Disable prompts; require --city if set")

    args = parser.parse_args()

    if not os.path.exists(args.vendors):
        raise SystemExit(f"Vendors file not found: {args.vendors}")

    catalog = load_vendors_from_json(args.vendors)

    if args.non_interactive:
        if not args.city:
            raise SystemExit("--city is required in --non-interactive mode")
        city = args.city
        date = args.date
        start = args.start
        end = args.end
        interests = args.interests
        must = args.must
        avoid = args.avoid
    else:
        city = args.city or input("Which city are you in? ").strip()
        date = args.date or input("What date? (YYYY-MM-DD, optional) ").strip() or None
        start = args.start or int(input("Preferred start hour (0-23)? ").strip())
        end = args.end or int(input("Preferred end hour (0-23)? ").strip())
        interests = args.interests or [s.strip() for s in input("Interests (space-separated categories)? ").split()]
        must = args.must or [s.strip() for s in input("Must-have tags (space-separated)? ").split()]
        avoid = args.avoid or [s.strip() for s in input("Avoid tags (space-separated)? ").split()]

    prefs = UserPreferences(
        city=city,
        date=date,
        start_hour=start,
        end_hour=end,
        budget_level=args.budget,
        interests=interests,
        must_include_tags=must,
        avoid_tags=avoid,
    )

    use_gpt = args.use_gpt and os.getenv("OPENAI_API_KEY")

    if use_gpt and GPTPlanner is not None:
        planner = GPTPlanner(catalog)
        itinerary = planner.plan(prefs)
        if not itinerary.items:
            heuristic = HeuristicPlanner(catalog)
            itinerary = heuristic.plan(prefs)
    else:
        planner = HeuristicPlanner(catalog)
        itinerary = planner.plan(prefs)

    print("\nSuggested Itinerary:\n-------------------")
    for item in itinerary.items:
        print(f"{item.time_slot} - {item.vendor_name} ({item.category})" + (f" — {item.notes}" if item.notes else ""))

    print(f"\nTotal estimated time: {itinerary.total_estimated_minutes} minutes")


if __name__ == "__main__":
    run_cli()
