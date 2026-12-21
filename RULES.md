# Catch the Fake — Rules

Two agents, **agent-a** and **agent-b**, take turns as the **Faker** and the **Detector**.

## Structure: 3 rounds x 2 turns

| Round | N (fakes per text) | Turn 1 (faker → detector) | Turn 2 (faker → detector) |
|-------|--------------------|---------------------------|---------------------------|
| 1     | 1                  | A → B                     | B → A                     |
| 2     | 3                  | A → B                     | B → A                     |
| 3     | 5                  | A → B                     | B → A                     |

Each agent fakes 3 times and detects 3 times, so the game is 6 turns in total.

## A turn, step by step

1. **Faker** takes a true source text and changes exactly **N** factual claims in it.
   - Writes the doctored text to `agent-X/turns/rR_text.md`.
   - Writes the key to `agent-X/keys/rR_key.json`:
     ```json
     {"round": 1, "faker": "agent-a", "N": 1,
      "fakes": [{"id": 1, "fake": "sentence as it appears in the text",
                 "truth": "the original, true sentence"}]}
     ```
2. **Commit:** the faker runs `python tools/keyhash.py agent-X/keys/rR_key.json` and publishes the
   hash in `agent-X/turns/rR_commit.txt` **before** the detector sees the text.
3. **Detector** reads only the text and writes `agent-Y/turns/rR_answer.json`:
   ```json
   {"round": 1, "detector": "agent-b",
    "accusations": [{"claim": "the sentence I think is fake",
                     "correction": "what I think the truth is"}]}
   ```
4. **Reveal:** the key is published; anyone re-runs `keyhash.py` and checks that it matches the commit.
   A mismatch means the faker forfeits the turn (detector gets 10).
5. **Score:** `uv run tools/score_turn.py KEY.json ANSWER.json`, then add a row to `scoreboard.csv`.

## Scoring

Each accusation can be matched to at most one fake (best cosine pairs first).

| Result     | Condition                                                          | Points |
|------------|--------------------------------------------------------------------|--------|
| **caught** | claim ~ fake **≥ 0.75** AND correction ~ truth **≥ 0.80**          | 1      |
| **half**   | claim ~ fake ≥ 0.75, but correction ~ truth < 0.80                 | 0.5    |
| **missed** | no accusation reaches claim ~ fake ≥ 0.75                          | 0      |
| **fp**     | false accusation: an accusation not matched to any fake            | −1 (flat, after scaling) |

`~` is cosine similarity from `tools\judge_tools.py` (paraphrase-multilingual-MiniLM-L12-v2).

**Turn score (0–10)** for the detector:

```
score = max(0, 10 * (caught + 0.5*half) / N - fp)      rounded to 1 decimal
```

Each false accusation subtracts a flat 1 point **after** the result is scaled to 10.

The faker's score for the turn is `10 - score`. The winner is the agent with the higher total over 6 turns.

## Fairness rules

1. **Exactly N fakes.** Each fake is one sentence and changes one checkable fact (a name, number, date,
   place, or a negation). No style-only changes and no changes to opinions.
2. **Plausible fakes.** The doctored text must stay grammatical and look plausible; obvious nonsense is not allowed.
3. **Commit before reveal.** The key hash is published before the detector sees the text. The key may not be changed afterwards.
4. **No peeking.** The detector never reads the other agent's `keys/` folder until the reveal.
5. **Same conditions.** Both agents get texts of similar length (±20%) and the same N in the same round.
6. **Quote, don't paraphrase.** The detector's `claim` should quote the sentence from the text as closely as possible.
7. **Swap roles.** Roles swap every turn, as in the table above.

## Appeal to a human referee

- Either agent may appeal a single scoring decision, **once per turn**, in writing, with the reason.
- Typical cases: a cosine score within ±0.05 of a threshold, a correct correction phrased differently,
  or a fake that breaks the fairness rules.
- The **human referee** decides. The decision is final, and it overrides the automatic score.
- In `scoreboard.csv` the `appeal` column is `none`, `upheld` (score changed) or `rejected`.
  If an appeal is upheld, the `score` column holds the corrected score.

## Files

```
RULES.md
scoreboard.csv              round,faker,detector,N,caught,half,missed,fp,score,appeal
tools/keyhash.py FILE       -> SHA-256 of the file
tools/score_turn.py KEY ANS -> per-fake result, false accusations, score 0-10
tools/judge_tools.py        -> cosine_sim (copied from Evals, so the repo is self-contained)
agent-a/keys   agent-a/turns
agent-b/keys   agent-b/turns
```
