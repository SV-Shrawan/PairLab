# PairLab
Run python app.py with Python 3.10+ and open http://127.0.0.1:8765 in two tabs. No dependencies. Keep the server local. One shared file, no accounts. The editor polls every half second. Stale writes are rejected. Copy your draft before reloading after a conflict.
Queue a review on the starter example, then replace items=[] with items=None and initialize items inside the function when it is None. Review again and compare versions.
Run python test_demo.py in a second terminal with AI off. This saves the current text as a new version and checks stale writes and background completion.
Optional AI: start Ollama locally with an installed local model. In PowerShell set $env:PAIR_MODEL="your-local-model-tag" before starting the app. Review sends the source to the local Ollama endpoint. Use non-sensitive sample code. AI feedback can be wrong.
SQLite stores the current document and review snapshots. One worker resumes interrupted jobs on restart. No code execution, automatic merging, GitHub integration or multi-machine access.
