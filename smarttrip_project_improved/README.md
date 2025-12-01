# SmartTrip — AI Multi-Agent Trip Planner

This repository contains the SmartTrip capstone project: an AI multi-agent trip planner that produces optimized itineraries given destination, dates, interests, and budget.

**Note:** This repository intentionally does NOT contain any API keys. Use environment variables or Kaggle Secrets to provide `GOOGLE_API_KEY` for full functionality.

## Quickstart (Mock Mode)
1. Install dependencies: `pip install -r requirements.txt`
2. Run the notebook `smarttrip_agent.ipynb` in Jupyter or Kaggle. The notebook defaults to mock mode (no API key) and will demonstrate the pipeline.
3. To enable real API calls, set the environment variable `GOOGLE_API_KEY` (do NOT commit keys).

## Contents
- `smarttrip_agent.ipynb` — demo notebook (mock-mode + real-mode instructions)
- `src/` — modular code for agents and tools
- `docs/` — architecture and evaluation notes
- `demo/` — demo script & video script
- `sample_outputs/` — example output JSON (mock)

## License
MIT
