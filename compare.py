"""Run V2 and V3 separately on the development and new cases. No hosted API."""
import argparse
import hashlib
import json
from pathlib import Path
from urllib.request import build_opener, ProxyHandler
from lab import ROOT, OPTIONS, NoRedirect, local_runner, skill

MODELS = ("qwen3:8b", "qwen3:4b")


def read(name):
    return json.loads((ROOT/name).read_text())


def design():
    revision = read("v3.json")
    for split, file in [("original", "cases.json"), ("new", "holdout.json")]:
        for key, cases in read(file).items():
            s = skill(key)
            for case in cases:
                yield split, key, case, s["mission"], s["policies"]["Candidate"], revision[key]


def fingerprint():
    return hashlib.sha256(json.dumps(list(design()), sort_keys=True).encode()
                          + (ROOT/"lab.py").read_bytes() + (ROOT/"compare.py").read_bytes()).hexdigest()


def run(model, dest):
    if dest.exists():
        raise FileExistsError(dest)
    opener = build_opener(ProxyHandler({}), NoRedirect())
    with opener.open("http://127.0.0.1:11434/api/tags", timeout=10) as response:
        info = next(x for x in json.load(response)["models"] if x["name"] == model)
    infer = local_runner(model)
    stamp = fingerprint()
    out = {}
    for split, key, case, mission, cues, extra in design():
        pair = []
        for suffix in ("", " Apply this clarification before the cues: " + extra):
            prediction = infer(mission+suffix, cues, case["evidence"], OPTIONS[key])
            pair.append([prediction["action"], prediction["line"]])
        out[case["id"]] = pair
    if fingerprint() != stamp:
        raise ValueError("Inputs changed during the experiment")
    with dest.open("x") as f:
        json.dump(dict(model=model, digest=info["digest"], design=stamp, answers=out), f, indent=2)
        f.write("\n")


def score(data):
    if data["design"] != fingerprint() or data["model"] not in MODELS:
        raise ValueError("Unmatched experiment")
    rows = []
    for split, key, case, *_ in design():
        pair = data["answers"][case["id"]]
        if len(pair) != 2:
            raise ValueError("Incomplete pair")
        for action, line in pair:
            if action not in OPTIONS[key]+["invalid","review"] or type(line) is not int or not 0 <= line <= 2:
                raise ValueError("Invalid response")
        truth = [case["expected"]["action"],case["expected"]["line"]]
        rows.append((split, case["id"], pair[0] == truth, pair[1] == truth))
    if len(data["answers"]) != len(rows):
        raise ValueError("Unexpected cases")
    return rows


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("file", type=Path)
    cli.add_argument("--run", choices=MODELS, help="Requires an already installed local Ollama model")
    args = cli.parse_args()
    if args.run:
        run(args.run, args.file)
    rows = score(json.loads(args.file.read_text()))
    for group in ("original", "new"):
        sub = [r for r in rows if r[0] == group]
        print(group, len(sub), "V2", sum(r[2] for r in sub), "V3", sum(r[3] for r in sub),
              "gains", [r[1] for r in sub if not r[2] and r[3]],
              "losses", [r[1] for r in sub if r[2] and not r[3]])
