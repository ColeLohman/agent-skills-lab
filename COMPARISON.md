# V3: can a clarification repair a regression?

I changed one instruction per skill, then ran both instruction sets on two local models. One change was about timing: if a pilot ends and a paid contract begins, use the more recent evidence. Both models recovered the previously missed paid contract. Neither got every new case right.

| Local model | Cases | V2 (Revised) | V3 (Clarified) | Fixed | Regressed |
| --- | --- | ---: | ---: | ---: | ---: |
| Qwen3 8B | Original 24 | 17 | 19 | 4 | 2 |
| Qwen3 4B | Original 24 | 11 | 17 | 6 | 0 |
| Qwen3 8B | New 12 | 6 | 10 | 4 | 0 |
| Qwen3 4B | New 12 | 8 | 10 | 3 | 1 |

**Decision: keep V3 experimental.** On familiar cases 8B lost the reversed refund and routine briefing. Both models missed the same two new examples: they chose to wait rather than reopen returned work, and asked for review rather than leading with the completed factory opening after a risk was resolved. That second miss was a regression for 4B. A higher total would have hidden those losses.

## Method and limits

- Before either run, I fixed [six clarifications](v3.json) and [12 new cases](holdout.json), two per skill. They were written for this project, not independently sampled or secret from the author. They are now public regression cases, not a fresh holdout for future revisions.
- Each model received both versions in V2 then V3 order, one response each. The choice list, cues and evidence stayed fixed. V3 appended the skill-specific clarification to the mission. No answer keys were supplied. Exact action and citation were both required. There were 144 local requests in this round, separate from the earlier V1/V2 run.
- Ollama 0.40.22; Qwen3 8B and 4B; temperature 0, seed 42, thinking off, structured JSON. See the [8B results](paired-8b.json) and [4B results](paired-4b.json) for model digests, design fingerprint and ordered answer pairs. These small, single-pass results cannot establish model superiority or production readiness.

## Reproduce

Score the saved predictions offline with Python 3.10+:

```sh
python3 compare.py paired-8b.json
python3 compare.py paired-4b.json
```

For a new run, use a trusted local Ollama server with cloud disabled, both tags already installed and a new private destination outside this checkout. Each command makes 72 local calls. Preserve the previous results.

```sh
python3 compare.py ../new-8b.json --run qwen3:8b
python3 compare.py ../new-4b.json --run qwen3:4b
```

The fingerprint binds the current inputs and runner files. Use the corresponding release checkout to rescore a historical experiment.
