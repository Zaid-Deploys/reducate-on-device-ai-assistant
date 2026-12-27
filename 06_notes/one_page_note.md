# One page note

## Tools used and where
1. Python 3.12 for the assistant, evaluation runner and tests.
2. pypdf to read the 42 page syllabus PDF page by page.
3. BM25 retrieval written with the Python standard library, so the assistant has only one small dependency.
4. Ollama with qwen2.5:0.5b as the local small model path in code. It was not installed in the build environment, so measured results are from extractive mode and the fallback was tested.
5. Muse, an AI assistant, helped me build, test and write this package faster. I can explain the architecture, retrieval, refusal rule, scoring method and failures on a live call.
6. Piper text to speech and ffmpeg for the demo video narration and assembly. The intro video is recorded by me personally.
7. Public websites of the 25 universities for the scoring sheet. No private data was used.

## Time spent
One focused build session on 27 December 2026, about three to four hours including evaluation runs, university scoring, pitch video and packaging. This is an honest estimate of the session, not a stopwatch record.

## What I would build in week one with Reducate
1. Take one real Coding Pro document, such as a syllabus, exam rule file or student support handbook, and make it answer questions on device with page citations.
2. Build a 50 question test set with the team, including questions that must be refused, and publish the accuracy and refusal numbers internally.
3. Connect the same core to a simple voice flow for Vani style use, so a student can ask by voice and still see the source page.
4. Prepare a small demo for one university decision maker, with privacy, offline use and citation checking as the main points.
5. Write down failures honestly and fix the top three before adding any new feature.

I have built many projects before this, including Blind Assist, Myth Messenger and a Restaurant AI Agent. I can join immediately from Mumbai, full time or part time as decided with the team.
