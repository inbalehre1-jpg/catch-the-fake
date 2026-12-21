# /// script
# requires-python = ">=3.10"
# dependencies = ["sentence-transformers", "rapidfuzz", "matplotlib"]
# ///
"""Analyse the finished game. Usage: uv run tools/analyze.py  (from the repo root)

Writes debate.png (scores per round) and analysis.md (3 tables).
Per-fake results come from score_turn.score_turn (automatic, before appeals).
After appeals: if the final score is above the automatic one, every fake the
detector missed or half-caught counts as caught (the referee accepted the answer).
Fake TYPE: manual override in tools/fake_types.csv (agent, round, fake_id, type) if a row
exists, else the key's "type" field, else inferred (the keys have none).
"""
import csv
import glob
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import score_turn as st  # noqa: E402
import matplotlib  # noqa: E402
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

NEG = {"not", "no", "never", "n't", "without", "did", "didn't", "neither"}


faker_of = {"agent-b": "agent-a", "agent-a": "agent-b"}


def p(*a):
    return os.path.join(ROOT, *a)


def fake_type(f: dict) -> str:
    if f.get("type"):
        return f["type"]
    a, b = re.findall(r"[\w']+", f["fake"].lower()), re.findall(r"[\w']+", f["truth"].lower())
    da, db = set(a) - set(b), set(b) - set(a)
    diff = da | db
    if any(w in NEG or w.endswith("n't") for w in diff):
        return "negation"
    nums = [w for w in diff if any(c.isdigit() for c in w)]
    if nums:
        return "date" if any(re.fullmatch(r"\d{4}", w) for w in nums) else "number"
    cap = [w for w in re.findall(r"\b[A-Z][\w'-]+", f["fake"]) if w.lower() in da]
    return "name/place" if cap else "other"


def load_overrides() -> dict:
    path = os.path.join(HERE, "fake_types.csv")
    if not os.path.exists(path):
        return {}
    return {(r["agent"], int(r["round"]), int(r["fake_id"])): r["type"]
            for r in csv.DictReader(open(path, encoding="utf-8"))}


def load_answer(path: str, detector: str) -> dict:
    ans = st.load(path)
    if isinstance(ans, list):
        ans = {"detector": detector, "accusations": ans}
    return ans


def final_auto(row: dict) -> tuple:
    final = float(row["score"])
    m = re.search(r"auto(?: score)?\s*([\d.]+)", row["appeal"])
    return (float(m.group(1)) if m else final), final


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    board = {(int(r["round"]), r["detector"]): r for r in csv.DictReader(open(p("scoreboard.csv"), encoding="utf-8"))}
    ans_files = {"agent-b": "inbox-a/r{r}*answer.json", "agent-a": "inbox-b/r{r}*answer.json"}
    turns = []
    for det in ("agent-a", "agent-b"):
        for r in (1, 2, 3):
            key = st.load(p(faker_of[det], "keys", f"r{r}_key.json"))
            ans = load_answer(glob.glob(p(ans_files[det].format(r=r)))[0], det)
            res = st.score_turn(key, ans)
            auto, final = final_auto(board[(r, det)])
            turns.append({"det": det, "round": r, "res": res, "key": key, "auto": auto, "final": final,
                          "csv_auto": res["score"]})
    plot(turns)
    md = ["# Analysis\n", table_scores(turns), table_prf(turns), table_types(turns)]
    open(p("analysis.md"), "w", encoding="utf-8").write("\n".join(md))
    print("\n".join(md))


def plot(turns: list) -> None:
    fig, ax = plt.subplots(figsize=(7, 4.5))
    style = {"agent-a": "#1f77b4", "agent-b": "#d95f02"}
    off = {"agent-a": -0.03, "agent-b": 0.03}
    for det, col in style.items():
        ts = [t for t in turns if t["det"] == det]
        xs = [t["round"] + off[det] for t in ts]
        ax.plot(xs, [t["auto"] for t in ts], "--o", color=col, mfc="white", label=f"{det} automatic")
        ax.plot(xs, [t["final"] for t in ts], "-s", color=col, label=f"{det} final (after appeals)")
    ax.set(xlabel="Round", ylabel="Detector score (0-10)", xticks=[1, 2, 3], ylim=(0, 10.8),
           title="Score per turn as detector")
    ax.grid(alpha=0.3)
    ax.legend(loc="lower right", fontsize=8)
    fig.tight_layout()
    fig.savefig(p("debate.png"), dpi=150)


def table_scores(turns: list) -> str:
    out = ["## 1. Detector score per turn (see debate.png)\n",
           "| Detector | Round | N | Automatic | Final |", "|---|---|---|---|---|"]
    for t in turns:
        out.append(f"| {t['det']} | {t['round']} | {t['res']['N']} | {t['auto']} | {t['final']} |")
    return "\n".join(out) + "\n"


def table_prf(turns: list) -> str:
    out = ["## 2. Precision / recall as detector (automatic, before appeals)\n",
           "TP = fakes matched by an accusation (caught + half), FN = missed fakes, FP = unmatched accusations.\n",
           "| Detector | Round | TP | FN | FP | Precision | Recall |", "|---|---|---|---|---|---|---|"]
    for t in turns:
        r = t["res"]
        tp, fn, fp = r["caught"] + r["half"], r["missed"], r["fp"]
        pr = f"{tp / (tp + fp):.2f}" if tp + fp else "n/a"
        rc = f"{tp / (tp + fn):.2f}" if tp + fn else "n/a"
        out.append(f"| {t['det']} | {t['round']} | {tp} | {fn} | {fp} | {pr} | {rc} |")
    return "\n".join(out) + "\n"


def table_types(turns: list) -> str:
    agg = {}
    over = load_overrides()
    for t in turns:
        appealed = t["final"] > t["auto"]
        for f, row in zip(t["key"]["fakes"], t["res"]["rows"]):
            typ = over.get((faker_of[t["det"]], t["round"], f.get("id"))) or fake_type(f)
            d = agg.setdefault(typ, [0, 0, 0])
            ok = row["result"] == "caught"
            d[0] += 1
            d[1] += ok
            d[2] += ok or appealed
    out = ["## 3. Fakes by type\n",
           "Keys have no `type` field: the type is inferred from the fake/truth word difference, with manual overrides from `tools/fake_types.csv`.\n",
           "| Type | Total | Caught automatically | Caught after appeal |", "|---|---|---|---|"]
    for k, (n, a, b) in sorted(agg.items()):
        out.append(f"| {k} | {n} | {a} | {b} |")
    tot = [sum(v[i] for v in agg.values()) for i in range(3)]
    out.append(f"| **all** | {tot[0]} | {tot[1]} | {tot[2]} |")
    return "\n".join(out) + "\n"


if __name__ == "__main__":
    main()
