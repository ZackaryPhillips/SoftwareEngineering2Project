# Evaluation

We tried the app on 10 small Python programs, each with one known kind of bug. Every bug was reported the way a user would report it: a description, the source files and any error message. The AI's fix was then checked with the app's **Test fix** feature, using tests the AI had not seen.

## Results

AI used: Ollama with `gemma4:e4b`, on 2026-12-04.

| Run | Bugs fixed | Details |
|---|---|---|
| First run | 5 of 10 | [results_ollama_first_run.md](results_ollama_first_run.md) |
| After correcting the app | 7 of 10 | [results_ollama.md](results_ollama.md) |

- **The first run exposed a bug in our app.** The AI copied line numbers from our prompt into its fixes, so 4 of them couldn't be applied. The app now removes those numbers.
- **The 3 remaining failures came from the AI.** It misquoted the code it wanted to replace, so the fix couldn't be applied or tested. Its explanation of the bug was right each time.
- **The AI's confidence was no guide.** It said "high" for every bug, including the ones it didn't fix.
- **Results vary between runs.** `06_text_numbers` was fixed in the first run but not in the second.

The instructor's AI service has not been evaluated yet.

## Run it again

Start the backend, then run this from the project folder:
```
python evaluation/run_evaluation.py
```
The results are saved in this folder, in a file named after the `LLM_PROVIDER` setting. Set it to `cmsai` or `ollama` rather than `auto`, so the file shows which AI was used.
