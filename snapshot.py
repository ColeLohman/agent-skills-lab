"""Extract only action codes and line numbers from one explicitly selected run."""
import argparse
from contextlib import closing
import json
from pathlib import Path
import sqlite3
from lab import ROOT, fixture_hash, model_replay


def snapshot(db, run_id):
    engine, raw = db.execute("SELECT engine,result FROM runs WHERE id=?", (run_id,)).fetchone()
    if engine != "qwen3:8b":
        raise ValueError("This walkthrough is for qwen3:8b")
    groups = json.loads(raw)
    outputs = {c["id"]:[[o["action"], o["line"]] for o in c["outputs"]]
               for g in groups for c in g["cases"]}
    data = dict(engine=engine, fixture=fixture_hash(), outputs=outputs)
    if json.dumps(model_replay(data),sort_keys=True) != json.dumps(groups,sort_keys=True):
        raise ValueError("Stored run does not match current examples")
    return data


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("database",type=Path)
    parser.add_argument("run",type=int)
    args = parser.parse_args()
    with closing(sqlite3.connect(args.database.resolve().as_uri()+"?mode=ro",uri=True)) as db:
        data = snapshot(db,args.run)
    (ROOT/"qwen-run.json").write_text(json.dumps(data,indent=2)+"\n")
