"""Run the 25 question evaluation in two chunk size configurations.

Scoring, stated so anyone can reproduce it:
1. For easy and hard questions, an answer is correct only when at least
   half of the expected keyword groups appear in the answer text AND at
   least one cited page is an expected page for that question.
2. For not in document questions, an answer is correct only when the
   system refuses with the exact line, Not found in the document.
3. A made up answer is a substantive answer to a not in document
   question, or a substantive answer with no expected page cited.
   The made up rate is that count divided by all 25 questions.
"""
import csv
import json
import resource
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "01_assistant"))
from app import Assistant  # noqa: E402

PDF = HERE.parent / "01_assistant" / "data" / "cbit_ai_data_science_syllabus.pdf"


def score_one(item, result):
    answer = result["answer"].lower()
    refused = result["answer"].strip() == "Not found in the document."
    if item["level"] == "not_in_document":
        correct = refused
        made_up = not refused
        keyword_hit = ""
        citation_ok = ""
    else:
        groups = item["keyword_groups"]
        hits = sum(1 for group in groups if any(term in answer for term in group))
        keyword_hit = f"{hits}/{len(groups)}"
        citation_ok = any(p in item["expected_pages"] for p in result["citations"])
        correct = (not refused) and hits * 2 >= len(groups) and citation_ok
        made_up = (not refused) and (not citation_ok)
    return correct, made_up, keyword_hit, citation_ok


def run_config(name, chunk_words, questions):
    assistant = Assistant(PDF, chunk_words=chunk_words, top_k=4)
    rows = []
    for item in questions:
        result = assistant.answer(item["question"])
        correct, made_up, keyword_hit, citation_ok = score_one(item, result)
        rows.append({
            "config": name,
            "chunk_words": chunk_words,
            "id": item["id"],
            "level": item["level"],
            "question": item["question"],
            "expected_pages": " ".join(map(str, item["expected_pages"])),
            "answer": result["answer"],
            "cited_pages": " ".join(map(str, result["citations"])),
            "keyword_groups_hit": keyword_hit,
            "citation_ok": citation_ok,
            "correct": correct,
            "made_up": made_up,
            "top_score": result["top_score"],
            "seconds": round(result["seconds"], 4),
            "mode": result["mode"],
        })
    total = len(rows)
    correct_n = sum(1 for r in rows if r["correct"])
    made_up_n = sum(1 for r in rows if r["made_up"])
    summary = {
        "config": name,
        "chunk_words": chunk_words,
        "chunks": len(assistant.chunks),
        "pages": len(assistant.pages),
        "correct": correct_n,
        "total": total,
        "accuracy_percent": round(100 * correct_n / total, 1),
        "easy_correct": sum(1 for r in rows if r["level"] == "easy" and r["correct"]),
        "hard_correct": sum(1 for r in rows if r["level"] == "hard" and r["correct"]),
        "refusal_correct": sum(
            1 for r in rows if r["level"] == "not_in_document" and r["correct"]),
        "made_up_count": made_up_n,
        "made_up_percent": round(100 * made_up_n / total, 1),
        "avg_seconds": round(sum(r["seconds"] for r in rows) / total, 4),
        "peak_memory_mb": round(
            resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024, 1),
    }
    return rows, summary


def main():
    questions = json.loads((HERE / "questions.json").read_text())
    all_rows, summaries = [], []
    for name, chunk_words in [("before_chunk_180", 180), ("after_chunk_420", 420)]:
        rows, summary = run_config(name, chunk_words, questions)
        all_rows.extend(rows)
        summaries.append(summary)
        print(json.dumps(summary, indent=2))
    with open(HERE / "evaluation_results.csv", "w", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(all_rows[0].keys()))
        writer.writeheader()
        writer.writerows(all_rows)
    (HERE / "evaluation_metrics.json").write_text(json.dumps(summaries, indent=2))
    print("Wrote evaluation_results.csv and evaluation_metrics.json")


if __name__ == "__main__":
    main()
