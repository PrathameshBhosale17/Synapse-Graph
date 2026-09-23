"""Compare spelling suggestion thresholds without changing production matches."""

from synapse.matching.entity_linker import suggest

CASES = {
    "Pythno": "Python", "Kubernets": "Kubernetes", "Javascrpt": "JavaScript",
    "Postgresq": "PostgreSQL", "TensrFlow": "TensorFlow", "Dockr": "Docker",
    "coffee": None, "rocker": None, "planning": None, "kitchen": None,
    "flow": None, "public speaking": None,
}


def evaluate(threshold):
    results = [(suggest(word, threshold)[0], answer) for word, answer in CASES.items()]
    correct = sum(x == y and y is not None for x,y in results)
    predicted = sum(x is not None for x,_ in results)
    relevant = sum(y is not None for _,y in results)
    return correct / max(predicted, 1), correct / relevant


if __name__ == "__main__":
    print("Threshold  Precision  Recall")
    for cutoff in (.7, .75, .8, .85, .9, .95):
        precision, recall = evaluate(cutoff)
        print(f"{cutoff:9.2f}  {precision:9.2f}  {recall:6.2f}")
