# -*- coding: utf-8 -*-
"""根据 intent-cases-500-result.json 计算整体 Accuracy / Macro-F1 / 单类指标 / 主要混淆对。"""

import json
import os
import statistics
from collections import Counter, defaultdict

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "data", "eval", "intent-cases-500-result.json")


def main():
    with open(SRC, encoding="utf-8") as f:
        data = json.load(f)
    cases = data["cases"]
    total = len(cases)
    correct = sum(1 for c in cases if c["predicted"] == c["expected"])

    labels = sorted({c["expected"] for c in cases} | {c["predicted"] for c in cases})
    per_class = {}
    for label in labels:
        tp = sum(c["predicted"] == label and c["expected"] == label for c in cases)
        fp = sum(c["predicted"] == label and c["expected"] != label for c in cases)
        fn = sum(c["predicted"] != label and c["expected"] == label for c in cases)
        prec = tp / (tp + fp) if (tp + fp) else 0.0
        rec = tp / (tp + fn) if (tp + fn) else 0.0
        f1 = 2 * prec * rec / (prec + rec) if (prec + rec) else 0.0
        per_class[label] = {"support": sum(c["expected"] == label for c in cases),
                            "precision": round(prec, 4), "recall": round(rec, 4), "f1": round(f1, 4)}

    macro_f1 = statistics.mean(v["f1"] for v in per_class.values())

    conf = Counter((c["expected"], c["predicted"]) for c in cases if c["predicted"] != c["expected"])
    avg_conf = statistics.mean(c["confidence"] for c in cases)
    avg_conf_right = statistics.mean(c["confidence"] for c in cases if c["predicted"] == c["expected"])
    avg_conf_wrong = (statistics.mean(c["confidence"] for c in cases if c["predicted"] != c["expected"])
                      if conf else 0.0)

    print(f"总用例: {total}  正确: {correct}")
    print(f"Accuracy: {correct / total:.4f}")
    print(f"Macro-F1: {macro_f1:.4f}")
    print(f"平均置信度: 全部 {avg_conf:.4f} / 判对 {avg_conf_right:.4f} / 判错 {avg_conf_wrong:.4f}")
    print("\n单类指标（按 F1 升序，最差 8 类）:")
    for label, v in sorted(per_class.items(), key=lambda kv: kv[1]["f1"])[:8]:
        print(f"  {label:<20} support={v['support']:<3} P={v['precision']:.3f} R={v['recall']:.3f} F1={v['f1']:.3f}")
    print("\n主要混淆对（expected → predicted）:")
    for (e, p), n in conf.most_common(10):
        print(f"  {e} → {p}: {n} 条")

    out = {
        "total": total, "correct": correct,
        "accuracy": round(correct / total, 4),
        "macro_f1": round(macro_f1, 4),
        "confidence": {"all": round(avg_conf, 4), "correct": round(avg_conf_right, 4),
                       "wrong": round(avg_conf_wrong, 4)},
        "per_class": per_class,
        "confusions": [{"expected": e, "predicted": p, "count": n} for (e, p), n in conf.most_common()],
    }
    dst = os.path.join(ROOT, "data", "eval", "intent-cases-500-metrics.json")
    with open(dst, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
    print(f"\n指标已保存: {dst}")


if __name__ == "__main__":
    main()
