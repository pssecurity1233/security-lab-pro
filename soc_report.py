"""Local SSH activity report. Counts only, one row per equal time window."""
import argparse
import csv
import random
from pathlib import Path

from modules.ml.ssh_anomaly import SSHAnomalyDetector

FIELDS = ["failed_logins", "successful_logins", "distinct_sources"]


def read_counts(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        rows = csv.reader(stream)
        if next(rows, None) != FIELDS:
            raise ValueError("Expected CSV header " + ",".join(FIELDS))
        result = []
        for i, row in enumerate(rows, 2):
            if i > 10001:
                raise ValueError("Limit each CSV to 10,000 windows")
            if len(row) != 3 or any(not x.isdecimal() or len(x) > 9 for x in row):
                raise ValueError(f"Invalid counts at row {i}")
            failed, passed, sources = map(int, row)
            if sources > failed + passed or bool(sources) != bool(failed + passed):
                raise ValueError(f"Inconsistent source count at row {i}")
            result.append([failed, passed, sources])
        if not result:
            raise ValueError("CSV contains no windows")
        return result


def demo():
    rng = random.Random(42)
    history = [[rng.randrange(5), rng.randrange(6, 17), rng.randrange(1, 6)]
               for _ in range(240)]
    return history, [[2, 10, 3], [1, 12, 4], [80, 0, 35], [2, 11, 3]]


def report(history, current, synthetic):
    if len(history) < 30 or len({tuple(row) for row in history}) < 2:
        raise ValueError("Supply at least 30 varied baseline windows")
    detector = SSHAnomalyDetector()
    detector.train(history)
    labels = detector.predict(current)
    count = int((labels == -1).sum())
    source = "Synthetic demonstration" if synthetic else "User-supplied counts"
    lines = ["# SSH activity review", "", source, "",
             f"**{count} of {len(current)} windows flagged** against {len(history)} baseline windows.",
             "", "| Window | Failed | Successful | Sources | Model result |",
             "|---:|---:|---:|---:|---|"]
    for i, ((failed, passed, sources), label) in enumerate(zip(current, labels), 1):
        verdict = "Review" if label == -1 else "Typical"
        lines.append(f"| {i} | {failed} | {passed} | {sources} | {verdict} |")
    lines.extend(["", "## Analyst follow-up", "",
                  "Compare flagged windows with maintenance schedules and approved access records."
                  if count else "Continue routine review and check that logging is complete.",
                  "", "Isolation Forest uses a 10% baseline contamination setting. "
                  "An unusual window alone cannot establish compromise. Typical windows may still contain incidents."])
    return "\n".join(lines) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--baseline", type=Path)
    parser.add_argument("--current", type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    if bool(args.baseline) != bool(args.current):
        parser.error("Provide both --baseline and --current or neither")
    try:
        history, current = (read_counts(args.baseline), read_counts(args.current)) if args.baseline else demo()
        result = report(history, current, args.baseline is None)
        if args.output:
            with args.output.open("x", encoding="utf-8") as out:
                out.write(result)
        else:
            print(result, end="")
    except (OSError, ValueError, csv.Error) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
