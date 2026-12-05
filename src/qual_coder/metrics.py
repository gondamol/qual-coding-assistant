"""Agreement between two codings of the same segments (coder vs gold, or coder vs coder).

Each (segment, code) pair is a yes/no decision. Per code: precision, recall, F1 and Cohen's
kappa. Overall: micro-averaged F1 (all decisions pooled) and mean kappa across codes.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass
class CodeScore:
    code: str
    tp: int
    fp: int
    fn: int
    tn: int

    @property
    def precision(self) -> float | None:
        return self.tp / (self.tp + self.fp) if self.tp + self.fp else None

    @property
    def recall(self) -> float | None:
        return self.tp / (self.tp + self.fn) if self.tp + self.fn else None

    @property
    def f1(self) -> float | None:
        d = 2 * self.tp + self.fp + self.fn
        return 2 * self.tp / d if d else None

    @property
    def kappa(self) -> float | None:
        n = self.tp + self.fp + self.fn + self.tn
        if not n:
            return None
        po = (self.tp + self.tn) / n
        p_yes = ((self.tp + self.fp) / n) * ((self.tp + self.fn) / n)
        p_no = ((self.fn + self.tn) / n) * ((self.fp + self.tn) / n)
        pe = p_yes + p_no
        return 1.0 if pe == 1 else (po - pe) / (1 - pe)


def score(
    pred: dict[str, set[str]], gold: dict[str, set[str]], codes: list[str]
) -> list[CodeScore]:
    """pred and gold map segment id -> set of codes. Only segments in gold are scored."""
    out = []
    for c in codes:
        tp = fp = fn = tn = 0
        for seg, g in gold.items():
            p = pred.get(seg, set())
            if c in p and c in g:
                tp += 1
            elif c in p:
                fp += 1
            elif c in g:
                fn += 1
            else:
                tn += 1
        out.append(CodeScore(c, tp, fp, fn, tn))
    return out


def summary(scores: list[CodeScore]) -> dict:
    tp = sum(s.tp for s in scores)
    fp = sum(s.fp for s in scores)
    fn = sum(s.fn for s in scores)
    kappas = [s.kappa for s in scores if s.kappa is not None and (s.tp + s.fn) > 0]
    return {
        "micro_precision": tp / (tp + fp) if tp + fp else None,
        "micro_recall": tp / (tp + fn) if tp + fn else None,
        "micro_f1": 2 * tp / (2 * tp + fp + fn) if (2 * tp + fp + fn) else None,
        "mean_kappa": sum(kappas) / len(kappas) if kappas else None,
    }
