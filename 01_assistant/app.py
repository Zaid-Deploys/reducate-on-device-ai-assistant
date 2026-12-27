"""On device question answering over one public syllabus PDF.

Design in plain words:
1. Read the PDF page by page with pypdf.
2. Split each page into overlapping chunks and remember the page number.
3. Rank chunks for a question with BM25, implemented here with the standard
   library only, so there is no heavy dependency.
4. If a local Ollama server with a small model is running, send only the top
   passages to that local model and ask it to answer with page citations.
5. If Ollama or the model is not available, fall back to an extractive
   answer built from the best matching sentences in the document itself.
   This fallback is honest by construction, because every sentence shown
   comes from the document, and it runs on a low spec laptop.
6. If retrieval is weak, say the answer is not found in the document
   instead of guessing.

No paid API is used. No cloud model is used. The only network call this
program can make is to Ollama on localhost.
"""
import argparse
import json
import math
import re
import sys
import time
import urllib.error
import urllib.request
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

STOPWORDS = set(
    "a an the and or of to in on for with is are was were be been being "
    "what which who whom whose when where why how do does did can could "
    "should would will shall may might must i you he she it we they me him "
    "her us them my your his its our their this that these those as at by "
    "from into about over under between through during before after".split()
)

TOKEN_RE = re.compile(r"[a-z0-9]+(?:\.[0-9]+)?")


def tokenize(text):
    return [t for t in TOKEN_RE.findall(text.lower()) if t not in STOPWORDS and len(t) > 1]


@dataclass
class Chunk:
    page: int
    text: str
    tokens: list


class Assistant:
    def __init__(self, pdf_path, chunk_words=420, overlap_words=40, top_k=4):
        self.pdf_path = Path(pdf_path)
        self.chunk_words = chunk_words
        self.overlap_words = overlap_words
        self.top_k = top_k
        self.pages = self._read_pages()
        self.chunks = self._make_chunks()
        self._build_index()

    def _read_pages(self):
        try:
            from pypdf import PdfReader
        except ImportError:
            sys.exit("pypdf is missing. Run: pip install -r requirements.txt")
        reader = PdfReader(str(self.pdf_path))
        pages = []
        for i, page in enumerate(reader.pages, start=1):
            text = page.extract_text() or ""
            text = re.sub(r"\s+", " ", text).strip()
            pages.append((i, text))
        return pages

    def _make_chunks(self):
        chunks = []
        step = max(1, self.chunk_words - self.overlap_words)
        for page_no, text in self.pages:
            words = text.split()
            if not words:
                continue
            for start in range(0, len(words), step):
                piece = " ".join(words[start:start + self.chunk_words])
                if len(piece.split()) < 12 and start > 0:
                    continue
                chunks.append(Chunk(page=page_no, text=piece, tokens=tokenize(piece)))
                if start + self.chunk_words >= len(words):
                    break
        return chunks

    def _build_index(self):
        self.doc_freq = Counter()
        for chunk in self.chunks:
            for term in set(chunk.tokens):
                self.doc_freq[term] += 1
        self.avg_len = (
            sum(len(c.tokens) for c in self.chunks) / len(self.chunks)
            if self.chunks else 1.0
        )

    def retrieve(self, question, top_k=None):
        top_k = top_k or self.top_k
        q_terms = tokenize(question)
        if not q_terms:
            return [], q_terms
        n = len(self.chunks)
        k1, b = 1.5, 0.75
        scored = []
        for chunk in self.chunks:
            counts = Counter(chunk.tokens)
            dl = len(chunk.tokens) or 1
            score = 0.0
            matched = 0
            for term in set(q_terms):
                tf = counts.get(term, 0)
                if tf == 0:
                    continue
                matched += 1
                df = self.doc_freq.get(term, 0)
                idf = math.log(1 + (n - df + 0.5) / (df + 0.5))
                denom = tf + k1 * (1 - b + b * dl / self.avg_len)
                score += idf * (tf * (k1 + 1)) / denom
            if score > 0:
                scored.append((score, matched, chunk))
        scored.sort(key=lambda x: x[0], reverse=True)
        return scored[:top_k], q_terms

    @staticmethod
    def _sentences(text):
        parts = re.split(r"(?<=[.!?])\s+|(?<=\d\.)\s+(?=[A-Z])", text)
        out = []
        for part in parts:
            part = part.strip(" \t")
            if 25 <= len(part) <= 420:
                out.append(part)
        return out

    def extractive_answer(self, question, hits):
        q_terms = set(tokenize(question))
        candidates = []
        for score, matched, chunk in hits:
            for sent in self._sentences(chunk.text):
                s_terms = set(tokenize(sent))
                overlap = len(q_terms & s_terms)
                if overlap:
                    candidates.append((overlap, score, chunk.page, sent))
            # Syllabus pages are mostly lists and table rows with little
            # sentence punctuation, so also score short windows around
            # matching terms by how many distinct query terms they contain.
            words = chunk.text.split()
            lower = [w.lower().strip(".,:;()") for w in words]
            for idx, word in enumerate(lower):
                if word in q_terms:
                    lo, hi = max(0, idx - 16), idx + 30
                    window = " ".join(words[lo:hi]).strip()
                    distinct = len(q_terms & set(lower[lo:hi]))
                    if len(window) >= 30:
                        candidates.append((distinct + 1, score, chunk.page, window))
        candidates.sort(key=lambda x: (x[0], x[1]), reverse=True)
        picked, seen_pages_text = [], []
        for overlap, score, page, sent in candidates:
            words = set(tokenize(sent))
            duplicate = False
            for seen in seen_pages_text:
                union = words | seen
                if union and len(words & seen) / len(union) > 0.55:
                    duplicate = True
                    break
            if duplicate:
                continue
            seen_pages_text.append(words)
            picked.append((page, sent))
            if len(picked) >= 3:
                break
        if not picked:
            return None
        lines = []
        for page, sent in picked:
            lines.append(f"{sent} [page {page}]")
        return " ".join(lines)

    def ollama_answer(self, question, hits, model, timeout=120):
        passages = "\n\n".join(
            f"[page {chunk.page}] {chunk.text}" for _, _, chunk in hits
        )
        prompt = (
            "Answer the question using only the passages below. "
            "Cite the page for every fact like [page 3]. "
            "If the passages do not contain the answer, reply exactly: "
            "Not found in the document.\n\n"
            f"Passages:\n{passages}\n\nQuestion: {question}\nAnswer:"
        )
        payload = json.dumps(
            {"model": model, "prompt": prompt, "stream": False,
             "options": {"temperature": 0}}
        ).encode("utf-8")
        req = urllib.request.Request(
            "http://localhost:11434/api/generate",
            data=payload,
            headers={"Content-Type": "application/json"},
        )
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        return (data.get("response") or "").strip()

    def answer(self, question, use_ollama=False, model="qwen2.5:0.5b"):
        started = time.perf_counter()
        hits, q_terms = self.retrieve(question)
        result = {
            "question": question,
            "mode": "extractive",
            "answer": "Not found in the document.",
            "citations": [],
            "top_score": 0.0,
            "matched_terms": 0,
            "query_terms": len(set(q_terms)),
            "seconds": 0.0,
        }
        if not hits:
            result["seconds"] = time.perf_counter() - started
            return result
        top_score, matched, _ = hits[0]
        result["top_score"] = round(top_score, 3)
        result["matched_terms"] = matched
        coverage = matched / max(1, len(set(q_terms)))
        # Refusal rule, stated plainly so a reviewer can reproduce it.
        # A weak score or low term coverage means the document most likely
        # does not answer this question, so the assistant refuses.
        if top_score < 3.0 or coverage < 0.34:
            result["seconds"] = time.perf_counter() - started
            return result
        citations = []
        for _, _, chunk in hits:
            if chunk.page not in citations:
                citations.append(chunk.page)
        result["citations"] = citations
        if use_ollama:
            try:
                text = self.ollama_answer(question, hits, model)
                if text:
                    result["mode"] = f"ollama:{model}"
                    result["answer"] = text
                    result["seconds"] = time.perf_counter() - started
                    return result
            except (urllib.error.URLError, OSError, ValueError, TimeoutError) as exc:
                result["ollama_error"] = str(exc)
        text = self.extractive_answer(question, hits)
        if text:
            result["answer"] = text
        result["seconds"] = time.perf_counter() - started
        return result


def main():
    parser = argparse.ArgumentParser(description="On device syllabus assistant")
    here = Path(__file__).resolve().parent
    parser.add_argument(
        "--pdf",
        default=str(here / "data" / "cbit_ai_data_science_syllabus.pdf"),
    )
    parser.add_argument("--question", default=None)
    parser.add_argument("--ollama", action="store_true",
                        help="Use a local Ollama small model if it is running")
    parser.add_argument("--model", default="qwen2.5:0.5b")
    parser.add_argument("--chunk-words", type=int, default=420)
    parser.add_argument("--top-k", type=int, default=4)
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()

    assistant = Assistant(args.pdf, chunk_words=args.chunk_words, top_k=args.top_k)
    print(f"Loaded {len(assistant.pages)} pages, {len(assistant.chunks)} chunks.",
          file=sys.stderr)

    def show(question):
        res = assistant.answer(question, use_ollama=args.ollama, model=args.model)
        if args.json:
            print(json.dumps(res, indent=2))
        else:
            print(f"\nQ: {question}")
            print(f"A ({res['mode']}): {res['answer']}")
            if res["citations"]:
                print("Sources: " + ", ".join(f"page {p}" for p in res["citations"]))
            print(f"Time: {res['seconds']:.3f} seconds")

    if args.question:
        show(args.question)
        return
    print("Ask a question. Type exit to stop.")
    while True:
        try:
            question = input("\n> ").strip()
        except (EOFError, KeyboardInterrupt):
            break
        if question.lower() in {"exit", "quit", ""}:
            break
        show(question)


if __name__ == "__main__":
    main()
