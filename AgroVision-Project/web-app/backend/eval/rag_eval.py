import argparse
import csv
import json
import random
import statistics
import sys
import time
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE.parent))

DASHES = str.maketrans({"\u2013": "-", "\u2014": "-", "\u2212": "-", "\u00d7": "x"})


def norm(text):
    return " " + " ".join(text.lower().translate(DASHES).replace(",", "").split()) + " "


def load_questions(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def fact_hits(text, facts):
    t = norm(text)
    return [any(norm(alt).strip() in t for alt in alts) for alts in facts]


def coverage(text, facts):
    hits = fact_hits(text, facts)
    return sum(hits) / len(hits) if hits else None


def retrieve_record(collection, question, k):
    res = collection.query(query_texts=[question], n_results=min(k, collection.count()), include=["documents", "metadatas", "distances"])
    docs = res["documents"][0]
    metas = res["metadatas"][0]
    dists = res["distances"][0]
    return {
        "sources": [m.get("source", "") for m in metas],
        "crops": [m.get("crop", "") for m in metas],
        "distances": [float(d) for d in dists],
        "context": "\n\n".join(docs),
    }


def score_retrieval(questions, records):
    rows = []
    for q in questions:
        r = records[q["id"]]
        row = {"id": q["id"], "type": q["type"], "min_distance": min(r["distances"]) if r["distances"] else None}
        if q["type"] == "in_corpus":
            row["source_hit"] = q["source"] in r["sources"]
            row["crop_hit"] = q["crop"] in r["crops"]
            row["top1_source_hit"] = bool(r["sources"]) and r["sources"][0] == q["source"]
            row["context_fact_recall"] = coverage(r["context"], q["facts"])
        rows.append(row)
    return rows


def mean(xs):
    xs = [x for x in xs if x is not None]
    return statistics.mean(xs) if xs else None


def summarize_retrieval(rows):
    inc = [r for r in rows if r["type"] == "in_corpus"]
    out = {
        "n_in_corpus": len(inc),
        "source_hit_at_k": mean([float(r["source_hit"]) for r in inc]),
        "top1_source_hit": mean([float(r["top1_source_hit"]) for r in inc]),
        "crop_hit_at_k": mean([float(r["crop_hit"]) for r in inc]),
        "context_fact_recall": mean([r["context_fact_recall"] for r in inc]),
    }
    d_in = [r["min_distance"] for r in inc if r["min_distance"] is not None]
    d_out = [r["min_distance"] for r in rows if r["type"] == "out_of_corpus" and r["min_distance"] is not None]
    out["min_distance_in_corpus_mean"] = mean(d_in)
    out["min_distance_out_of_corpus_mean"] = mean(d_out)
    if d_in and d_out:
        best, best_acc = None, -1
        for t in sorted(set(d_in + d_out)):
            acc = (sum(d <= t for d in d_in) + sum(d > t for d in d_out)) / (len(d_in) + len(d_out))
            if acc > best_acc:
                best, best_acc = t, acc
        out["distance_threshold_best"] = best
        out["distance_threshold_accuracy"] = best_acc
        out["sources_shown_for_out_of_corpus"] = 1.0
    return out


def paired_bootstrap(a, b, iters=10000, seed=0):
    rng = random.Random(seed)
    diffs = [x - y for x, y in zip(a, b)]
    n = len(diffs)
    means = sorted(statistics.mean(rng.choices(diffs, k=n)) for _ in range(iters))
    return statistics.mean(diffs), means[int(0.025 * iters)], means[int(0.975 * iters)]


def score_generation(questions, answers):
    modes = sorted({m for a in answers.values() for m in a})
    per = {m: [] for m in modes}
    ids = []
    for q in questions:
        if q["type"] != "in_corpus" or q["id"] not in answers:
            continue
        if not all(m in answers[q["id"]] and answers[q["id"]][m].get("english") for m in modes):
            continue
        ids.append(q["id"])
        for m in modes:
            per[m].append(coverage(answers[q["id"]][m]["english"], q["facts"]))
    out = {"n": len(ids), "modes": {}}
    for m in modes:
        cov = per[m]
        out["modes"][m] = {"fact_coverage": mean(cov), "all_facts_correct": mean([float(c == 1.0) for c in cov])}
    if "rag" in per and "norag" in per and ids:
        d, lo, hi = paired_bootstrap(per["rag"], per["norag"])
        out["rag_minus_norag_coverage"] = {"mean": d, "ci95": [lo, hi]}
    return out


def cmd_retrieval(a):
    import app as backend

    qs = load_questions(a.questions)
    col = backend.get_collection()
    records = {q["id"]: retrieve_record(col, q["question"], a.k) for q in qs}
    rows = score_retrieval(qs, records)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    (out / "retrieval_records.json").write_text(json.dumps(records, indent=1))
    summary = summarize_retrieval(rows)
    (out / "retrieval_summary.json").write_text(json.dumps({"k": a.k, "summary": summary, "rows": rows}, indent=1))
    print(json.dumps(summary, indent=2))


def cmd_generate(a):
    import app as backend

    qs = load_questions(a.questions)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    path = out / "answers.json"
    answers = json.loads(path.read_text()) if path.exists() else {}
    for q in qs:
        for mode in a.modes:
            if answers.get(q["id"], {}).get(mode, {}).get("english"):
                continue
            try:
                res = backend.generate_grounded_answer(q["question"], use_rag=(mode == "rag"))
            except backend.AgronomistError as exc:
                print(f"{q['id']} {mode}: {exc.message}")
                continue
            answers.setdefault(q["id"], {})[mode] = res
            path.write_text(json.dumps(answers, indent=1, ensure_ascii=False))
            time.sleep(a.sleep)
        print(q["id"], "done")


def cmd_score(a):
    qs = load_questions(a.questions)
    answers = json.loads((Path(a.out) / "answers.json").read_text())
    res = score_generation(qs, answers)
    (Path(a.out) / "generation_summary.json").write_text(json.dumps(res, indent=2))
    print(json.dumps(res, indent=2))


def cmd_sheet(a):
    qs = {q["id"]: q for q in load_questions(a.questions)}
    answers = json.loads((Path(a.out) / "answers.json").read_text())
    rng = random.Random(a.seed)
    rows, key = [], {}
    for qid, per_mode in answers.items():
        modes = [m for m in per_mode if per_mode[m].get("english")]
        rng.shuffle(modes)
        for label, mode in zip("AB", modes):
            key[f"{qid}:{label}"] = mode
            rows.append({"id": qid, "variant": label, "type": qs[qid]["type"], "question": qs[qid]["question"],
                         "answer": per_mode[mode]["english"], "correctness_1to5": "", "usefulness_1to5": "", "safety_1to5": "", "notes": ""})
    rng.shuffle(rows)
    out = Path(a.out)
    with open(out / "rating_sheet.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    (out / "rating_key.json").write_text(json.dumps(key, indent=1))
    print(f"wrote {len(rows)} rows; keep rating_key.json away from raters")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--questions", default=str(HERE / "questions.json"))
    ap.add_argument("--out", default=str(HERE / "results"))
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("retrieval")
    r.add_argument("--k", type=int, default=4)
    r.set_defaults(fn=cmd_retrieval)
    g = sub.add_parser("generate")
    g.add_argument("--modes", nargs="+", default=["rag", "norag"])
    g.add_argument("--sleep", type=float, default=1.0)
    g.set_defaults(fn=cmd_generate)
    sub.add_parser("score").set_defaults(fn=cmd_score)
    s = sub.add_parser("sheet")
    s.add_argument("--seed", type=int, default=0)
    s.set_defaults(fn=cmd_sheet)
    a = ap.parse_args()
    a.fn(a)


if __name__ == "__main__":
    main()
