"""Where things are. Files that this repository shares are in data/ and results/. Everything that a run collects goes to
data/collected/, which git ignores (data/README.md says why). Set HUNCH_DATA to keep the collected data somewhere else."""
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
QUESTIONS = ROOT / "data" / "questions.jsonl"
FIRST_TURNS = ROOT / "data" / "first_turns.jsonl"
RESULTS = ROOT / "results"
NUMBERS = RESULTS / "numbers.json"

COLLECTED = Path(os.environ.get("HUNCH_DATA", ROOT / "data" / "collected"))
SEARCHES = COLLECTED / "searches"            # one file per distinct query: the raw response of the search service
GOLD = COLLECTED / "gold"                    # one gold answer per question
SESSIONS = COLLECTED / "sessions"            # one recorded session per question, model and form
GRADES = {"sol": COLLECTED / "grades_sol", "astra": COLLECTED / "grades_astra"}
THIRD_JUDGE = COLLECTED / "third_judge"
LABELS = COLLECTED / "labels"
SIDE = COLLECTED / "side_experiment"
ENV_FILE = Path(os.environ.get("HUNCH_ENV", ROOT / ".env"))
