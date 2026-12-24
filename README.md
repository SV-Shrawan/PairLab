# PairLab

PairLab is a local Python code review workspace. Edit one shared file in two tabs, queue a review, then compare the code and feedback before and after a fix.

## Run locally

With Python 3.10 or later, run `python app.py` and open [the editor](http://127.0.0.1:8765) in two tabs. The app uses the Python standard library. Keep the server on localhost.

## Try a review

1. On a fresh workspace, click **Queue review**. The starter function reuses a list between calls.
2. Replace the function with the code below. Wait for **Synced**, then queue another review.
3. Once both reviews finish, click **Compare latest reviews**. The earlier warning should disappear. The comparison highlights removed and added lines alongside both review results.

```python
def collect(item, items=None):
    if items is None:
        items = []
    items.append(item)
    return items
```

The comparison uses the last two distinct successfully reviewed revisions. Repeated reviews use the latest successful feedback for that revision. Above 1,500 lines in either version, only feedback is shown.

## How it works

- Tabs poll every half second. Each save includes the last known revision. If another tab saved first, copy your draft before loading the latest version.
- SQLite stores the current file and review snapshots in `lab.sqlite`. A background worker resumes interrupted jobs on restart.
- Python's AST parser checks syntax, mutable literal defaults and bare exceptions. PairLab never runs submitted code. A clean review only covers those checks.
- Optional AI feedback uses local Ollama. With an installed model, run `$env:PAIR_MODEL="your-local-model-tag"` in PowerShell before starting PairLab. This sends the source to the local Ollama endpoint. Use non-sensitive examples and verify suggestions.

## Tests

Run `python -m unittest test_compare` for isolated comparison tests. With the server running and AI off, run `python test_demo.py` in another terminal to check stale saves and background completion. This creates a new revision and a review in the current workspace.

This prototype has one shared file, no accounts, and no automatic merging or multi-machine access.
