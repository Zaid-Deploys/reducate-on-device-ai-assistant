import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from app import Assistant

PDF = Path(__file__).resolve().parent / "data" / "cbit_ai_data_science_syllabus.pdf"

def test_document_pages():
    a = Assistant(PDF)
    assert len(a.pages) == 42
    assert len(a.chunks) > 20

def test_answer_has_citation():
    a = Assistant(PDF)
    r = a.answer("What is the course code for the Python Programming Lab?")
    assert "22adc05n" in r["answer"].lower()
    assert r["citations"]

def test_refusal():
    a = Assistant(PDF)
    r = a.answer("What is the hostel fee per year for students?")
    assert r["answer"] == "Not found in the document."

def test_ollama_fallback_when_server_missing():
    a = Assistant(PDF)
    r = a.answer("How many credits does Chemistry carry?", use_ollama=True)
    assert r["answer"] != "Not found in the document."
    assert r["citations"]
