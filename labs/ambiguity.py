"""A sequential model: outbound work, effect, and reply are separate events."""
import argparse


def run(failure, dedup):
    effects = []
    key = ("inventory", "2026-01-01T12:00Z")
    lines = []
    for attempt in (1, 2):
        if attempt == 1 and failure == "before":
            lines.append("attempt=1 timeout")
            continue
        if not dedup or key not in effects:
            effects.append(key)
        if attempt == 1 and failure == "after":
            lines.append("attempt=1 timeout")
        else:
            lines.append(f"attempt={attempt} accepted")
            break
    return lines + [f"independent effects={len(effects)}"]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("failure", choices=("before", "after", "none"))
    parser.add_argument("--dedup", action="store_true")
    args = parser.parse_args()
    print(*run(args.failure, args.dedup), sep="\n")
