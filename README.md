# Reducate on device AI assistant

AI and Data Science Intern assignment for Reducate.ai and Planto.ai.

I built an on device question answering assistant over a 42 page AI and Data Science syllabus document. Every answer shows the page it came from, and questions whose answer is not in the document are refused instead of answered with made up text.

## Results
Final configuration scored 23 of 25 on my own test set, with 5 of 5 correct refusals and 0 made up answers under the scoring rule in the evaluation summary. Before the chunk size change it scored 22 of 25 with 1 made up answer.

## Run it
See 01_assistant/README.md for setup on Windows and Linux. The assistant runs locally with no paid API and no cloud model. Optional local small model path uses Ollama qwen2.5:0.5b on localhost, with an extractive fallback for low spec laptops.

## Folders
01_assistant has the code and tests. 02_evaluation has the 25 questions, runner, results and summary. 03_universities has the scored list of 25 private universities in India. 04_pitch has the pitch script. 06_notes has the one page note with tools used and week one plan.

Built by Zaid Shaikh, Mumbai. Portfolio zaiddev.me
