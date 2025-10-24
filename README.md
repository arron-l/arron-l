## Custom GPT Itinerary Planner

A small Python CLI that asks for your preferences and suggests a day itinerary from a list of local vendors. Uses a heuristic planner by default, with an optional OpenAI-powered planner when `OPENAI_API_KEY` is available.

### Quick start

- Ensure Python 3 is available: `python3 --version`
- Install dependencies (user site):
  ```bash
  python3 -m pip install --user pydantic openai python-dotenv
  ```
- Run with sample data (heuristic):
  ```bash
  python3 -m itinerary_gpt.cli --city "San Francisco" --date "2025-10-24" --start 9 --end 21 --budget 2 \
    --interests breakfast museum lunch activity dinner bar \
    --vendors "/workspace/data/vendors.sample.json"
  ```

### Optional: Use GPT planner

- Create a `.env` file or export an environment variable:
  ```bash
  export OPENAI_API_KEY=sk-...
  ```
- Then run with `--use-gpt`:
  ```bash
  python3 -m itinerary_gpt.cli --city "San Francisco" --date "2025-10-24" --start 9 --end 21 \
    --vendors "/workspace/data/vendors.sample.json" --use-gpt
  ```

### Data format

Vendors JSON is a flat array, for example:
```json
[
  {"id":"cafe-roma","name":"Cafe Roma","category":"breakfast","city":"San Francisco","price_level":2,"rating":4.4,"open_hour":7,"close_hour":14,"tags":["coffee"]}
]
```

### Project layout
- `itinerary_gpt/models.py`: Pydantic models
- `itinerary_gpt/loader.py`: JSON loader
- `itinerary_gpt/planner.py`: Heuristic planner
- `itinerary_gpt/gpt_wrapper.py`: OpenAI planner (structured output)
- `itinerary_gpt/cli.py`: Interactive CLI
- `data/vendors.sample.json`: Sample vendor dataset
