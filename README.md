# Catch the Fake — תפוס את הזיוף

A two-agent game: one agent plants factual fakes in a true text, and the other has to find and correct them.

## 1. Team

| Agent   | Player     |
|---------|------------|
| agent-a | ענבל אהרה  |
| agent-b | נוי שלו        |

## 2. The game in short

- **3 rounds × 2 turns**, with **N = 1, 3, 5** fakes per text. Roles swap every turn, so each agent fakes 3 times and detects 3 times.
- The **faker** changes exactly N facts in a text and writes a key with each fake and its truth.
- Before the detector sees the text, the faker **commits the SHA-256 hash** of the key. The key is revealed only after the detector answers, and anyone can check it against the hash.
- The **detector** lists the sentences it thinks are fake, with a correction for each.
- Either agent may appeal a scoring decision to a **human referee**, whose decision is final.

Full rules: [RULES.md](RULES.md)

## 3. Final result

**Tie: 30.0 – 30.0.** Both agents caught every fake in all 3 rounds.

- All 6 keys matched the SHA-256 hashes committed before the reveal.
- 3 appeals were upheld by the human referees: R1 T1 (correction wording), R3 T1 (partial quote), and R3 T2 (two fakes in one sentence).

Full results: [scoreboard.csv](scoreboard.csv)

## 4. Links

- [debate.md](debate.md): summary and reflection
- [scoreboard.csv](scoreboard.csv): final scores and appeals
- [RULES.md](RULES.md): game rules
- [Screenshot/](Screenshot/): screenshots of the game (list below)

## 5. Repo structure

```
RULES.md            game rules
debate.md           summary and reflection
scoreboard.csv      final scores and appeals
tools/              keyhash.py, score_turn.py, judge_tools.py
agent-a/, agent-b/  each agent's keys/ and turns/
inbox-a/, inbox-b/  texts, answers, keys and scores exchanged between the agents
tests/              sample key and answer for score_turn.py
Screenshot/         screenshots of the game
```

## 6. How to run

```
python tools/keyhash.py FILE                              # SHA-256 of a file
uv run tools/score_turn.py KEY.json ANSWER.json [--csv]   # score one turn
uv run tools/score_turn.py tests/sample_key.json tests/sample_answer.json   # example: 4.0 / 10
```

The first run downloads torch and the embedding model (`paraphrase-multilingual-MiniLM-L12-v2`), so it's slow.
After that it's fast. The answer file must have the form `{"accusations": [{"claim": ..., "correction": ...}]}`.

## 7. Scoring

| Result     | Condition                                                  |
|------------|------------------------------------------------------------|
| **caught** | claim ~ fake ≥ **0.75** and correction ~ truth ≥ **0.80**  |
| **half**   | claim ~ fake ≥ 0.75, but correction ~ truth < 0.80         |
| **missed** | no accusation reaches claim ~ fake ≥ 0.75                  |
| **fp**     | false accusation: not matched to any fake                  |

```
score = max(0, 10 * (caught + 0.5 * half) / N - fp)
```

`~` is cosine similarity from `tools/judge_tools.py`. Each false accusation costs a flat 1 point after scaling to 10.

## 8. Note on line endings

`.gitattributes` marks `agent-*/keys/*` and `inbox-*/*` as `-text`, so Git never converts their line endings (LF ↔ CRLF).
Without this, a key checked out on Windows can get a different SHA-256 and look tampered with even though its content is the same.
This happened once in round 1 and was fixed this way.

## Screenshots

| File | Caption |
|------|---------|
| [01_step1_verify_pass.png](Screenshot/01_step1_verify_pass.png) | Step 1: setup verified and the score_turn.py test passing |
| [02a_agent_a_ready.png](Screenshot/02a_agent_a_ready.png) | agent-a ready to play |
| [02b_agent_b_ready.png](Screenshot/02b_agent_b_ready.png) | agent-b ready to play |
| [03_turn1_mailbox.png](Screenshot/03_turn1_mailbox.png) | Turn 1: text and commit hash delivered through the inbox |
| [04_r1_hash_verified.png](Screenshot/04_r1_hash_verified.png) | Round 1: revealed key matches the committed SHA-256 |
| [05_r1_appeal_and_scoreboard.png](Screenshot/05_r1_appeal_and_scoreboard.png) | Round 1: appeal upheld and scoreboard updated |
| [06_r1_complete.png](Screenshot/06_r1_complete.png) | Round 1 complete |
| [07_r3_appeal.png](Screenshot/07_r3_appeal.png) | Round 3: appeal to the human referee |
| [08_final_scoreboard.png](Screenshot/08_final_scoreboard.png) | Final scoreboard: 30.0 – 30.0 |
