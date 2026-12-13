"""Compare saved predictions with the majority rule on the same flights."""
import json
import sys
from pathlib import Path
from math import isclose


def compare(section):
    y, flights = section["actual"], section["test_flights"]
    n = section["test"]
    if len(y) != n or len(flights) != n or len(set(flights)) != n or set(y) != {0, 1}:
        raise ValueError("Expected distinct test flights and both binary classes")
    baseline = section["baseline"]
    if len(set(baseline["pred"])) != 1:
        raise ValueError("Expected a constant majority prediction")
    for model in [baseline, *section["models"]]:
        pred = model["pred"]
        if len(pred) != n or not set(pred) <= {0, 1}:
            raise ValueError("Invalid prediction vector")
        cm = [[0, 0], [0, 0]]
        gains, losses = [], []
        for flight, truth, guess, ref in zip(flights, y, pred, baseline["pred"], strict=True):
            cm[truth][guess] += 1
            if guess != ref:
                (gains if guess == truth else losses).append(flight)
        correct = cm[0][0] + cm[1][1]
        balanced = sum(row[i] / sum(row) for i, row in enumerate(cm)) / 2
        if (cm != model["cm"] or not isclose(correct / n, model["test"])
                or not isclose(balanced, model["balanced"])):
            raise ValueError(f"Inconsistent metrics for {model['model']}")
        yield dict(model=model["model"], correct=correct, total=n, balanced=balanced,
                   class_zero_hits=cm[0][0], class_zero_total=sum(cm[0]),
                   gains=gains, losses=losses)


if __name__ == "__main__":
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("results/published_results.json")
    data = json.loads(path.read_text(encoding="utf-8"))
    for name, fresh in [("classification", "ml"), ("chronological_sensitivity", "prospective")]:
        print(name)
        for row in compare(data[name] if name in data else data[fresh]):
            print(json.dumps(row))
