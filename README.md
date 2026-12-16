# Agent Skills Lab

[![Offline checks](https://github.com/ColeLohman/agent-skills-lab/actions/workflows/tests.yml/badge.svg?branch=main)](https://github.com/ColeLohman/agent-skills-lab/actions/workflows/tests.yml)

[Project map](https://github.com/ColeLohman) · [Engineering Notes](https://colelohman.github.io/loh-down-command-center/case-studies/) · [Release history](CHANGELOG.md)

**How do you know a new instruction helped an AI agent?**

[**Try the interactive lab →**](https://colelohman.github.io/agent-skills-lab/)

Compare two fictional sales updates. Qwen3 correctly challenged an unpaid pilot after a skill revision. But on a different case, it also challenged a signed, paid contract that it had previously recognized. I would not ship that change based on the aggregate score.

This is a small, deliberately adversarial set of synthetic examples. No customer records, production instructions, live financial data or account access. All actions are labels, not operations.

## Try it

Open index.html alongside lab.js, lab.css and results.js. The page replays recorded answers, with plain-English translations of action codes in the introduction. Inspect a test to see the raw decision and cited line. The separate rule simulator lets you edit a phrase without invoking any model.

## Local model results

One paired run on 24 authored cases: **14/24 → 17/24**. Four improved, one regressed, thirteen passed both times and six failed both times. This measures one small suite, not a general accuracy rate. There was no holdout set. A pass requires the exact decision and the specific supporting line in the key. That can penalize reasonable alternative citations: in Forecast only, the revision correctly withheld the figure but cited the missing release rather than the guidance.

The same mission, allowed actions and two evidence lines were provided to both versions. Only the ordered cue list changed. The model was permitted to interpret context. Neither prompt included the expected answer. The [snapshot](qwen-run.json) contains action and line pairs, not free-form model explanations. We cannot infer why a model chose a specific answer.

Run configuration: Ollama 0.40.22, qwen3:8b Q4_K_M, digest 500a1f067a9f782620b40bee6f7b0c89e17ae61f686b92c24933e4ca4b2b8b41. Temperature 0, seed 42, thinking off, 2048-token context, schema-constrained JSON. Hardware or runtime changes can affect answers.

## Separate baseline: literal rule matching

Python 3.10+, standard library. No package install or hosted API.

```sh
python3 lab.py
python3 -m unittest -v
python3 lab.py --record ../private-run.sqlite
```

The six [skills](skills/) contain a mission, a proposed change and two ordered lists of phrase-to-action rules. The [runner](lab.py) checks the first rule that matches any evidence line, then selects the first matching line. No match means review with no citation. It evaluates each version against the same [answer key](cases.json); only an exact action **and** line match passes. The key and reasoning are never passed to a runner. SQLite recording is optional and append-only in the CLI. Each row includes the engine, timestamp, skill hashes, rules, inputs, outputs and checks.

| Skill | V1 (Original) | V2 (Revised) | Remaining failure |
| --- | ---: | ---: | --- |
| [Customer Resolution](skills/resolution/SKILL.md) | 2/4 | 3/4 | Reversed credit |
| [Financial Statement Analyst](skills/analyst/SKILL.md) | 1/4 | 4/4 | None in fixture |
| [Thesis Challenger](skills/challenger/SKILL.md) | 1/4 | 3/4 | Negated evidence |
| [Research Quality Auditor](skills/auditor/SKILL.md) | 2/4 | 4/4 | None in fixture |
| [Agent Coordinator](skills/coordinator/SKILL.md) | 0/4 | 4/4 | None in fixture |
| [Executive Brief Writer](skills/brief/SKILL.md) | 2/4 | 3/4 | Resolved issue |

**Do not adopt the full candidate set.** Across 24 cases the rules went from 8 to 21 passes, with two regressions and one unresolved failure. These are authored examples, not independent generalization tests or language-model scores. The briefing case shows how a citation can regress even when the action is unchanged.

## Reproduce local inference

Only with a trusted offline Ollama server and an already installed local model:

```sh
python3 lab.py --model qwen3:8b --record ../model-run.sqlite
```

This makes 48 sequential requests to loopback, with no proxy, redirects, model downloads or paid fallback. Start the server with OLLAMA_NO_CLOUD=1. Invalid responses fail; connection failures abort. Tests mock the adapter; the recorded run is scored independently. To replace the included snapshot intentionally, verify the model digest and review the selected run before using `python3 snapshot.py ../model-run.sqlite 1` (replace 1 with the actual run ID). Update the narrative and checks if results change.

## Revising a skill

Edit a candidate section, add challenging cases independently, run the suite and inspect failures. A human chooses whether to adopt a revision. Review fixtures for privacy before running `python3 lab.py --build`, which combines the rule baseline and the reviewed model snapshot. A changed fixture requires a new matching snapshot. Never commit private run databases.

## Engineering in practice

[Who Tests the Tests?](https://colelohman.github.io/loh-down-command-center/case-studies/who-tests-the-tests.html) · How the tests themselves can change the records they are supposed to protect.

These notes describe the private system. This repository uses fictional examples.

[Compare V2 and V3 across two local models](COMPARISON.md) · 144 recorded responses, including regressions.
