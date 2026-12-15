"""Offline skill comparisons. Only deterministic runs may build public assets."""
import argparse
from collections import Counter
from contextlib import closing
import hashlib
import json
from pathlib import Path
import re
import sqlite3
from urllib.request import Request, build_opener, HTTPRedirectHandler, ProxyHandler

ROOT = Path(__file__).resolve().parent
VERSIONS = ("Original", "Candidate")
OPTIONS = {
    "resolution": ["refund", "decline", "escalate"],
    "analyst": ["report", "hold"],
    "challenger": ["support", "challenge"],
    "auditor": ["accept", "hold"],
    "coordinator": ["close", "wait", "reopen"],
    "brief": ["lead"],
}


def skill(key):
    source = (ROOT / "skills" / key / "SKILL.md").read_text()
    title, body = source.split("\n# ", 1)[1].split("\n", 1)
    mission, body = body.split("## Revision rationale\n")
    change, body = body.split("## Original\n")
    policies = {}
    for version, section in zip(VERSIONS, body.split("## Candidate\n")):
        pairs = []
        for row in section.strip().splitlines():
            match = re.fullmatch(r"- ([a-z0-9 ]+) => ([a-z]+)", row)
            if not match:
                raise ValueError("Invalid rule in " + key)
            pairs.append(match.groups())
        policies[version] = pairs
    if not all(policies.get(v) for v in VERSIONS):
        raise ValueError("Both versions are required")
    return dict(key=key, title=title, mission=mission.strip(), change=change.strip(),
                policies=policies, sha=hashlib.sha256(source.encode()).hexdigest())


def replay(mission, rules, evidence, choices=None):
    for phrase, action in rules:
        for number, line in enumerate(evidence, 1):
            if phrase in line.lower():
                return {"action": action, "line": number}
    return {"action": "review", "line": 0}


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


def local_runner(model):
    # No remote model names, environment proxies or HTTP redirects.
    if not re.fullmatch(r"[a-zA-Z0-9_.:-]+", model) or "cloud" in model.lower():
        raise ValueError("Use a local model tag")
    opener = build_opener(ProxyHandler({}), NoRedirect())

    def infer(mission, rules, evidence, choices=None):
        actions = sorted(set(choices or [a for _, a in rules]) | {"review"})
        prompt = (mission + "\nFollow these ordered cues as guidance. Interpret context. "
                  "Reply only with JSON containing action (one listed action) and line "
                  "(1-based integer evidence index). If unsure use review and 0.\n" +
                  json.dumps(dict(actions=actions, cues=rules, evidence=evidence)))
        schema = {"type":"object", "required":["action","line"], "additionalProperties":False,
                  "properties":{"action":{"enum":actions,"type":"string"},
                                "line":{"type":"integer","enum":list(range(len(evidence)+1))}}}
        body = dict(model=model, prompt=prompt, stream=False, format=schema, think=False,
                    options={"temperature": 0, "seed":42, "num_ctx":2048, "num_predict": 128})
        req = Request("http://127.0.0.1:11434/api/generate", json.dumps(body).encode(),
                      {"Content-Type": "application/json"})
        with opener.open(req, timeout=90) as response:
            result = json.load(response)
        try:
            obj = json.loads(result["response"])
            if (result.get("done") is True and set(obj) == {"action", "line"}
                    and obj["action"] in actions and type(obj["line"]) is int
                    and 0 <= obj["line"] <= len(evidence)):
                return obj
        except (KeyError, ValueError, TypeError):
            pass
        return {"action": "invalid", "line": 0}
    return infer


def evaluate(case, spec, runner):
    outputs = []
    for version in VERSIONS:
        result = runner(spec["mission"], spec["policies"][version], case["evidence"],
                        OPTIONS[spec["key"]])
        checks = {k: result[k] == v for k, v in case["expected"].items()}
        outputs.append(dict(**result, checks=checks, passed=all(checks.values())))
    labels = {(False, True): "Improved", (True, False): "Regressed",
              (True, True): "Stable", (False, False): "Unresolved"}
    status = labels[tuple(o["passed"] for o in outputs)]
    return {**case, "outputs":outputs, "status":status}


def experiment(runner=replay):
    groups = []
    for key, rows in json.loads((ROOT / "cases.json").read_text()).items():
        spec = skill(key)
        groups.append(dict(**spec, cases=[evaluate(c, spec, runner) for c in rows]))
    return groups


def fixture_hash():
    return hashlib.sha256(json.dumps([experiment(), OPTIONS],sort_keys=True).encode()).hexdigest()


def model_replay(data):
    if data["fixture"] != fixture_hash():
        raise ValueError("Cases or skills changed. Review the model snapshot before rebuilding.")
    groups = experiment()
    for group in groups:
        for i, case in enumerate(group["cases"]):
            pair = data["outputs"][case["id"]]
            if len(pair) != 2:
                raise ValueError("Expected two model responses")
            for action, line in pair:
                if (action not in OPTIONS[group["key"]] + ["review", "invalid"]
                        or type(line) is not int or not 0 <= line <= len(case["evidence"])):
                    raise ValueError("Unexpected model response")
            answers = iter(pair)
            def replay_answer(*_):
                action, line = next(answers)
                return {"action":action, "line":line}
            group["cases"][i] = evaluate(case, group, replay_answer)
    return groups


def public_data():
    data = json.loads((ROOT / "qwen-run.json").read_text())
    return ("const rulesLab = " + json.dumps(experiment()) + ";\n"
            + "const modelLab = " + json.dumps(model_replay(data)) + ";\n")


def record(path, engine, groups):
    with closing(sqlite3.connect(path)) as db, db:
        db.execute("""CREATE TABLE IF NOT EXISTS runs(
            id INTEGER PRIMARY KEY, created TEXT DEFAULT CURRENT_TIMESTAMP,
            engine TEXT, result TEXT)""")
        db.execute("INSERT INTO runs(engine,result) VALUES(?,?)",
                   (engine, json.dumps(groups, sort_keys=True)))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--build", action="store_true")
    mode.add_argument("--model", help="Optional locally installed Ollama model")
    parser.add_argument("--record", type=Path, help="Private SQLite file outside this folder")
    args = parser.parse_args()
    if args.build:
        (ROOT / "results.js").write_text(public_data())
    groups = experiment(local_runner(args.model) if args.model else replay)
    if args.record:
        if ROOT in args.record.resolve().parents:
            parser.error("Keep local history outside the repository")
        record(args.record, args.model or "rules", groups)
    rows = [c for g in groups for c in g["cases"]]
    print(args.model or "Rules", len(rows), "paired cases", dict(Counter(c["status"] for c in rows)))
    for i, version in enumerate(VERSIONS):
        print(version, sum(c["outputs"][i]["passed"] for c in rows), "/", len(rows))
    for c in rows:
        if not c["outputs"][1]["passed"]:
            print(c["id"], c["status"], c["outputs"][1])
