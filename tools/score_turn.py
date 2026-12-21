# /// script
# requires-python = ">=3.10"
# dependencies = ["sentence-transformers", "rapidfuzz"]
# ///
"""Score one turn of "Catch the fake".

Usage: uv run tools/score_turn.py KEY.json ANSWER.json [--csv]

  caught : claim~fake >= 0.75 and correction~truth >= 0.80   (1 point)
  half   : claim~fake >= 0.75, correction~truth  < 0.80      (0.5)
  missed : no accusation matches the fake                    (0)
  fp     : accusation not matched to any fake                (-0.5)
  score  = 10 * (caught + 0.5*half - 0.5*fp) / N, clipped to [0, 10]
"""
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "Evals"))
from judge_tools import cosine_sim  # noqa: E402

CLAIM_T = 0.75
CORR_T = 0.80


def load(path: str) -> dict:
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def match(fakes: list, accs: list, sim=cosine_sim) -> list:
    """Greedy one-to-one matching, best claim~fake pairs first."""
    pairs = sorted(
        ((sim(a["claim"], f["fake"]), fi, ai)
         for fi, f in enumerate(fakes) for ai, a in enumerate(accs)),
        reverse=True,
    )
    used_f, used_a, out = set(), set(), []
    for s, fi, ai in pairs:
        if s < CLAIM_T:
            break
        if fi in used_f or ai in used_a:
            continue
        used_f.add(fi)
        used_a.add(ai)
        out.append((fi, ai, s))
    return out


def score_turn(key: dict, answer: dict, sim=cosine_sim) -> dict:
    fakes, accs = key["fakes"], answer.get("accusations", [])
    n = key.get("N", len(fakes))
    if len(fakes) != n:
        print(f"WARNING: key says N={n} but has {len(fakes)} fakes (fairness rule 1)")
    matched = {fi: (ai, s) for fi, ai, s in match(fakes, accs, sim)}
    rows, caught, half = [], 0, 0
    for fi, f in enumerate(fakes):
        if fi not in matched:
            rows.append({"id": f.get("id", fi + 1), "result": "missed", "claim_sim": None, "corr_sim": None})
            continue
        ai, cs = matched[fi]
        rs = sim(accs[ai].get("correction", ""), f["truth"])
        res = "caught" if rs >= CORR_T else "half"
        caught += res == "caught"
        half += res == "half"
        rows.append({"id": f.get("id", fi + 1), "result": res,
                     "claim_sim": round(cs, 3), "corr_sim": round(rs, 3)})
    used = {ai for ai, _ in matched.values()}
    fp_list = [a["claim"] for ai, a in enumerate(accs) if ai not in used]
    fp = len(fp_list)
    raw = 10 * (caught + 0.5 * half - 0.5 * fp) / n if n else 0.0
    return {"N": n, "rows": rows, "caught": caught, "half": half,
            "missed": len(fakes) - caught - half, "fp": fp, "fp_claims": fp_list,
            "score": round(min(10.0, max(0.0, raw)), 1)}


def report(key: dict, answer: dict, r: dict) -> None:
    print(f"Round {key.get('round', '?')}: faker={key.get('faker', '?')} "
          f"detector={answer.get('detector', '?')} N={r['N']}")
    for row in r["rows"]:
        sims = "" if row["claim_sim"] is None else \
            f"  (claim~fake={row['claim_sim']}, correction~truth={row['corr_sim']})"
        print(f"  fake {row['id']}: {row['result']}{sims}")
    for c in r["fp_claims"]:
        print(f"  false accusation: {c!r}")
    print(f"caught={r['caught']} half={r['half']} missed={r['missed']} fp={r['fp']}")
    print(f"SCORE: {r['score']} / 10")


def main() -> None:
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except AttributeError:
        pass
    args = [a for a in sys.argv[1:] if a != "--csv"]
    if len(args) != 2:
        sys.exit("usage: uv run tools/score_turn.py KEY.json ANSWER.json [--csv]")
    key, answer = load(args[0]), load(args[1])
    r = score_turn(key, answer)
    report(key, answer, r)
    if "--csv" in sys.argv:
        print("CSV: " + ",".join(str(x) for x in (
            key.get("round", ""), key.get("faker", ""), answer.get("detector", ""), r["N"],
            r["caught"], r["half"], r["missed"], r["fp"], r["score"], "none")))


if __name__ == "__main__":
    main()
