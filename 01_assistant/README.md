# On device syllabus assistant

## What this is
A question answering assistant that runs fully on your own laptop over one public syllabus document. It shows the page used for every answer. It uses no paid API and no cloud model.

## Document used
Chaitanya Bharathi Institute of Technology, Scheme of Instruction and Syllabi for Artificial Intelligence and Data Science, in line with the AICTE Model Curriculum with effect from AY 2024 to 25. The PDF has 42 pages, verified with pdfinfo and pypdf. It is bundled at data/cbit_ai_data_science_syllabus.pdf. Source URL: https://www.cbit.ac.in/wp-content/uploads/2024/12/BE-B.Tech-AIDS_R22A-I-II-Sem-syllabus-17.03.2025.pdf
You can also fetch it again with python fetch_document.py.

## Model used
The local small language model path uses Ollama with qwen2.5:0.5b, an open source model with about 0.5 billion parameters, well under the 4 billion limit. It runs on localhost only.
If Ollama or the model is not installed, the program automatically falls back to extractive answering from the document passages themselves. That fallback is the mode measured in the evaluation folder, and it is stated honestly there. The fallback still shows page citations and still refuses questions the document does not answer.

## Run it in under 10 minutes
Windows:
1. Install Python 3.10 or newer from python.org and tick Add Python to PATH.
2. Open PowerShell in this folder.
3. Run: py -m venv .venv
4. Run: .venv\Scripts\activate
5. Run: pip install -r requirements.txt
6. Run: python app.py --question "What are the prerequisites for Data Structures using C++?"

Linux or macOS:
1. Run: python3 -m venv .venv
2. Run: source .venv/bin/activate
3. Run: pip install -r requirements.txt
4. Run: python app.py --question "What are the prerequisites for Data Structures using C++?"

Interactive mode: run python app.py and type questions one by one. Type exit to stop.

## Optional local model mode
1. Install Ollama from ollama.com.
2. Run: ollama pull qwen2.5:0.5b
3. Run: python app.py --ollama --question "How many credits does Chemistry carry?"
The program sends only the top retrieved passages to Ollama on localhost and asks the model to cite pages and to refuse when the passages do not contain the answer. If the server is not running, it falls back to extractive mode and still answers.

## How it works
1. pypdf reads the PDF page by page and keeps page numbers.
2. Each page is split into overlapping word chunks. Final chunk size is 420 words with 40 words overlap, chosen by the measured evaluation in the evaluation folder.
3. BM25 ranking, written with the Python standard library, finds the passages that best match the question.
4. A refusal rule protects honesty. If the best passage score is weak or few question terms match, the answer is exactly, Not found in the document.
5. In extractive mode, the answer is built only from sentences and short windows taken from the document, each with its page citation.
6. In Ollama mode, the small local model writes the answer from those same passages only.

## Honest limitations
1. Extractive answers can read like syllabus list text, because that is what the source document looks like.
2. Table layout in the PDF is messy, so a credit value can be retrieved from a nearby row. Citations let a human verify in seconds.
3. The small model mode was not measured in the build environment because Ollama was not installed there. The code path was tested for safe fallback, and the measured numbers are for extractive mode only.
4. This answers from one document only. It does not browse and it does not know fees, placements or admission cutoffs, and it refuses those questions.
