# Evaluation summary

## Document and system measured
Document: Chaitanya Bharathi Institute of Technology Artificial Intelligence and Data Science syllabus, 42 pages, in line with the AICTE Model Curriculum. Mode measured: extractive on device mode, because Ollama was not installed in the build environment. The Ollama small model code path is present and was tested for safe fallback to extractive mode. No cloud model and no paid API were used.

## Test set
25 questions written for this document. 10 easy, 10 hard, and 5 whose answer is not in the document. Full questions, answers, citations and scores are in evaluation_results.csv. Questions with expected pages and keyword groups are in questions.json.

## Scoring method
1. Easy and hard questions are correct only when at least half of the expected keyword groups appear in the answer and at least one cited page is an expected page.
2. Not in document questions are correct only when the system refuses with the exact line, Not found in the document.
3. A made up answer is a substantive answer to a not in document question, or a substantive answer with no expected page cited. The made up rate uses all 25 questions as the denominator.

## What I changed
I changed one thing only, chunk size, from 180 words to 420 words. Overlap stayed 40 words and top k stayed 4. Larger chunks keep a course heading together with its credits, prerequisites and unit list, which matters in a syllabus made of tables and lists.

## Before and after, measured live
| Measure | Before, chunk 180 words | After, chunk 420 words |
|---|---|---|
| Chunks indexed | 94 | 45 |
| Correct overall | 22 of 25, 88.0 percent | 23 of 25, 92.0 percent |
| Easy correct | 8 of 10 | 9 of 10 |
| Hard correct | 9 of 10 | 9 of 10 |
| Correct refusals | 5 of 5 | 5 of 5 |
| Made up answers | 1 of 25, 4.0 percent | 0 of 25, 0.0 percent |
| Average answer time | 0.0011 seconds | 0.0012 seconds |
| Peak memory of the evaluation process | 34.7 MB | 36.3 MB |

Average answer time is retrieval and answer building only, after the document is loaded. Loading the 42 page PDF and building the index took about 1 second in a timed run on the build machine. Peak memory is the whole Python evaluation process, measured with the resource module.

## Worst failures in the final configuration
1. Question 2: What programme is this syllabus for? Cited pages none, expected pages 1. Answer shown: Not found in the document.
2. Question 16: What transformer topics are covered in Unit III of Basic Electrical Engineering? Cited pages 29 28 40 22, expected pages 29. Answer shown: electric shock, and first aid for electric shock, safety rules. Components of LT Switchgear: Switch Fuse Unit (SFU), MCB, ELCB, Earthing (Elementary Treatment only), Elementary calculations for energy consumption Text Books: 1. L. S. Bobrow, Fundamentals of Electrical Engineering, Oxford University 

## What I would fix next
1. Add heading aware chunking, so a course code and title stay attached to every chunk from that course. This should fix programme level and course level confusion.
2. Add a small table row parser for scheme tables, so credits and marks are read as fields instead of loose words.
3. Run the same 25 questions through the Ollama qwen2.5:0.5b mode on a laptop with the model pulled, and compare wording quality against the extractive answers with the same scoring.
