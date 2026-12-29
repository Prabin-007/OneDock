"""Load test: send 50 questions to /ask and record status codes, speed and memory.

WARNING: every question calls the Claude API and spends your Anthropic credit.
So the script does nothing unless you pass --confirm.

Run it from the project folder in PowerShell:
    .\\.venv\\Scripts\\python.exe scripts\\ask_50.py --confirm

The questions come from eval/questions.json. If there are fewer than 50, they
are repeated in order until 50 requests have been sent.
The summary is written to results/ask_50.txt (git-ignored, so your raw numbers
stay on your machine).
"""

import argparse
import json
import statistics
import subprocess
import time
import urllib.error
import urllib.request
from collections import Counter
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
QUESTIONS = ROOT / "eval" / "questions.json"
OUTPUT = ROOT / "results" / "ask_50.txt"
ASK_URL = "http://localhost:8000/ask"


def ask_once(question: str) -> tuple[int | str, float]:
    """Send one question. Return (HTTP status or error name, seconds taken)."""
    body = json.dumps({"question": question}).encode("utf-8")
    request = urllib.request.Request(
        ASK_URL, data=body, headers={"Content-Type": "application/json"}
    )
    start = time.time()
    try:
        with urllib.request.urlopen(request, timeout=120) as response:
            status: int | str = response.status
    except urllib.error.HTTPError as exc:
        status = exc.code  # the app answered with an error status, such as 503 or 502
    except Exception as exc:  # no answer at all, such as the stack being down
        status = type(exc).__name__
    return status, time.time() - start


def memory_report() -> str:
    """Ask Docker for each container's memory use right now."""
    try:
        result = subprocess.run(
            ["docker", "stats", "--no-stream", "--format", "{{.Name}} {{.MemUsage}}"],
            capture_output=True, text=True, timeout=60,
        )
        return result.stdout.strip() or "no output from docker stats"
    except (OSError, subprocess.SubprocessError) as exc:
        return f"could not run docker stats: {exc}"


def main() -> None:
    parser = argparse.ArgumentParser(description="Send 50 questions to /ask.")
    parser.add_argument("--confirm", action="store_true", help="required: confirms you accept the Claude API cost")
    parser.add_argument("--count", type=int, default=50, help="how many questions to send (default 50)")
    args = parser.parse_args()

    if not args.confirm:
        print("This script calls Claude for every question and spends credit.")
        print("Nothing was sent. To run it, add --confirm.")
        return

    questions = [item["question"] for item in json.loads(QUESTIONS.read_text(encoding="utf-8"))]
    codes: list = []
    times: list[float] = []
    for i in range(args.count):
        status, seconds = ask_once(questions[i % len(questions)])
        codes.append(status)
        times.append(seconds)
        print(f"[{i + 1:2}/{args.count}] {status} in {seconds:.1f} s")

    lines = [
        f"Run: {datetime.now().isoformat(timespec='seconds')}",
        f"Questions sent: {len(codes)} (from {len(questions)} questions in eval/questions.json)",
        f"Status codes: {dict(Counter(codes))}",
        f"Latency in seconds: median {statistics.median(times):.1f}, "
        f"min {min(times):.1f}, max {max(times):.1f}",
        f"Total time: {sum(times):.0f} s",
        "Memory per container after the run:",
        memory_report(),
    ]
    OUTPUT.parent.mkdir(exist_ok=True)
    OUTPUT.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))
    print(f"Saved to {OUTPUT}")


if __name__ == "__main__":
    main()
