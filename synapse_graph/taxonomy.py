"""Prepare the software vocabulary from two O*NET 30.3 tables."""

import csv
import hashlib
import io
import json
import urllib.request
from collections import Counter, defaultdict
from pathlib import Path

BASE = "https://www.onetcenter.org/dl_files/database/db_30_3_text/"
TABLES = {
    "Occupation Data": "63e6029d3d30ff5c7cf39b5304a733b77a409e01c65ae7095fe92f6d18d74a66",
    "Software Skills": "3fd63fb00251af89bf55eb1d24986e654ff61d0e5214fc238fbb56da7b4c4f4c",
}

# Exclude general office tools and broad product categories from the taxonomy.
EXCLUDE = {
    "Microsoft " + product
    for product in ("Word", "Outlook", "Office software", "Project", "PowerPoint", "Visio")
} | {
    "Chatbot software", "Content management systems CMS", "Firewall software",
    "Geographic information system GIS software", "Geographic information system GIS systems",
    "JavaScript framework software", "Operational Data Store ODS software",
    "Relational database management system software", "Software development tools",
    "Statistical software", "Vector database software", "Version control software",
    "Web application framework software", "Web application software", "Web server software",
}

# Extra examples and narrower categories for the embedding model.
LABELS = {
    "Deep Learning Framework": ["Keras", "TensorFlow", "PyTorch"],
    "Gradient Boosting Library": ["XGBoost", "CatBoost", "LightGBM"],
    "Hyperparameter Optimization": ["Optuna"],
    "Large Language Model": ["Llama", "Mistral"],
    "Transformer Model": ["BERT", "DistilBERT"],
    "Web Framework": ["FastAPI"],
    "Mobile Development": ["React Native"],
    "LLM Orchestration": ["LangChain"],
    "AI Ecosystem": ["Hugging Face"],
}


def table(name, cache):
    file = cache / (name + ".txt")
    if not file.exists():
        with urllib.request.urlopen(BASE + name.replace(" ", "%20") + ".txt", timeout=90) as src:
            content = src.read()
    else:
        content = file.read_bytes()
    if hashlib.sha256(content).hexdigest() != TABLES[name]:
        raise ValueError(f"Unexpected O*NET 30.3 file: {name}")
    if not file.exists():
        cache.mkdir(parents=True, exist_ok=True)
        file.write_bytes(content)
    return csv.DictReader(io.StringIO(content.decode("utf-8-sig")), delimiter="\t")


def taxonomy(cache=Path(".cache/onet")):
    roles = {row["O*NET-SOC Code"]: {"name": row["Title"], "skills": set()}
             for row in table("Occupation Data", cache)
             if row["O*NET-SOC Code"].startswith("15-")}
    votes = defaultdict(Counter)
    for row in table("Software Skills", cache):
        code, name = row["O*NET-SOC Code"], row["Workplace Example"]
        if code not in roles or name in EXCLUDE:
            continue
        if "Y" not in (row["Hot Technology"], row["In Demand"]):
            continue
        roles[code]["skills"].add(name)
        votes[name][row["Element Name"]] += 1
    for role in roles.values():
        role["skills"] = sorted(role["skills"])
    skills = {name: counter.most_common(1)[0][0] for name, counter in votes.items()}
    for label, names in LABELS.items():
        skills.update(dict.fromkeys(names, label))
    return {"source": "O*NET 30.3, modified", "roles": roles, "skills": skills}


if __name__ == "__main__":
    data = taxonomy()
    Path(".cache/taxonomy.json").write_text(json.dumps(data, indent=2), encoding="utf-8")
    print(len(data["roles"]), "roles,", len(data["skills"]), "skills,",
          sum(len(r["skills"]) for r in data["roles"].values()), "requirements")
