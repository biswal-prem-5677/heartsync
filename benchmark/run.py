"""Score the companion against fixed cases. Usage: python -m benchmark.run"""
import json
import time
from collections import defaultdict
from datetime import datetime
from pathlib import Path

from backend import memory, services

from .cases import CASES, NOISE
from .store import Store

PAUSE = 5  # seconds between model calls, to stay under free-tier limits


def with_retry(call, pause):
    for attempt in range(3):
        time.sleep(pause)
        try:
            return call()
        except Exception as error:
            if attempt == 2:
                raise
            print(f"  retrying after: {type(error).__name__}")
            time.sleep(pause * 6)


def run_case(facts, question, pause, noisy=False):
    store = Store()
    services.db = lambda: store
    if noisy:  # unrelated facts, stored directly to save model calls
        for fact in NOISE:
            store.table("memories").insert({"user_id": "bench", "content": fact, "active": True}).execute()
    for fact in facts:
        message_id = services.save("bench", "user", fact)
        with_retry(lambda: services.remember("bench", fact, message_id), pause)
    time.sleep(pause)
    learned = with_retry(lambda: memory.recall("bench", question), 0)
    start = time.monotonic()

    def ask():
        first, parts = None, []
        for part in services.reply_stream([], question, learned):
            first = first or time.monotonic()
            parts.append(part)
        return "".join(parts), first

    time.sleep(pause)
    start = time.monotonic()
    reply, first = with_retry(ask, 0)
    return reply, [m["content"] for m in learned], (first or time.monotonic()) - start


def main(pause=PAUSE, out=Path("benchmark/results")):
    results, totals = [], defaultdict(lambda: [0, 0])
    for number, (category, facts, question, check) in enumerate(CASES, 1):
        try:
            reply, learned, delay = run_case(facts, question, pause, category == "needle")
            passed, error = bool(check(reply)), None
        except Exception as exc:
            reply, learned, delay, passed, error = "", [], None, None, f"{type(exc).__name__}: {exc}"[:200]
        results.append(dict(category=category, question=question, reply=reply, learned=learned,
                            passed=passed, first_text_seconds=delay, error=error))
        if passed is not None:
            totals[category][0] += passed
            totals[category][1] += 1
        print(f"{number:>2}/{len(CASES)} {'ERROR' if passed is None else 'pass' if passed else 'FAIL'} {category}: {question}")

    scored = [r for r in results if r["passed"] is not None]
    delays = sorted(r["first_text_seconds"] for r in scored)
    print("\nScore by area")
    for category, (good, total) in totals.items():
        print(f"  {category:<10} {good}/{total}")
    print(f"  TOTAL      {sum(r['passed'] for r in scored)}/{len(scored)}  ({len(results) - len(scored)} errors)")
    if delays:
        print(f"  median time to first text: {delays[len(delays) // 2]:.1f}s")
    out.mkdir(parents=True, exist_ok=True)
    path = out / f"{datetime.now():%Y%m%d-%H%M%S}.json"
    path.write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Saved {path}")
    return results


if __name__ == "__main__":
    main()
