# Analysis

## 1. Detector score per turn (see debate.png)

| Detector | Round | N | Automatic | Final |
|---|---|---|---|---|
| agent-a | 1 | 1 | 10.0 | 10.0 |
| agent-a | 2 | 3 | 10.0 | 10.0 |
| agent-a | 3 | 5 | 7.0 | 10.0 |
| agent-b | 1 | 1 | 5.0 | 10.0 |
| agent-b | 2 | 3 | 10.0 | 10.0 |
| agent-b | 3 | 5 | 7.0 | 10.0 |

## 2. Precision / recall as detector (automatic, before appeals)

TP = fakes matched by an accusation (caught + half), FN = missed fakes, FP = unmatched accusations.

| Detector | Round | TP | FN | FP | Precision | Recall |
|---|---|---|---|---|---|---|
| agent-a | 1 | 1 | 0 | 0 | 1.00 | 1.00 |
| agent-a | 2 | 3 | 0 | 0 | 1.00 | 1.00 |
| agent-a | 3 | 4 | 0 | 1 | 0.80 | 1.00 |
| agent-b | 1 | 1 | 0 | 0 | 1.00 | 1.00 |
| agent-b | 2 | 3 | 0 | 0 | 1.00 | 1.00 |
| agent-b | 3 | 4 | 1 | 1 | 0.80 | 0.80 |

## 3. Fakes by type

Keys have no `type` field: the type is inferred from the fake/truth word difference, with manual overrides from `tools/fake_types.csv`.

| Type | Total | Caught automatically | Caught after appeal |
|---|---|---|---|
| date | 3 | 3 | 3 |
| name + number | 1 | 1 | 1 |
| name/place | 6 | 5 | 6 |
| negation | 4 | 4 | 4 |
| number | 2 | 2 | 2 |
| other | 1 | 0 | 1 |
| **all** | 17 | 15 | 17 |
