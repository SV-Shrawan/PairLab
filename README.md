# PairLab

A Python review workspace for two or more people on the same server. Edit together over WebSockets, review a snapshot and compare the last two successful reviews. Python code is parsed without executing it.

## Run on your computer

Use Python 3.11+ and a virtual environment. From the project directory:

```sh
python -m venv .venv
```

Activate with `.venv\Scripts\activate.bat` in Windows Command Prompt or `source .venv/bin/activate` on macOS/Linux.

```sh
python -m pip install -r requirements.txt
python app.py
```

Open [PairLab](http://127.0.0.1:8765). Use that exact host. Create a profile and save your **private sign-in key** in a password manager. Sessions expire after 24 hours. There is no account recovery. The current version uses a fresh `pairlab.sqlite` database and leaves the old single-file demo's `lab.sqlite` untouched.

1. Create a room. To try collaboration, select **Invite** and share the one-use code privately. Open a second profile in another browser or private window and join with that code. A new invite replaces the last unused one.
2. Review the starter function. Replace `items=[]` with `items=None` and add `if items is None: items = []` inside the function before the append. Wait for **Synced**, then review again.
3. Select **Compare reviews**. Repeated checks on the same revision count once. Above 1,500 lines, only feedback is compared.

## What happens on a conflicting save?

The server compares the submitted draft and current text against the submitted base revision. Independent line changes can merge automatically. If edits overlap, the UI preserves your draft and displays the current server version. Copy any needed lines before choosing which version to edit. Only the last 100 document revisions per room are retained. Review snapshots persist separately.

## Optional AI

Built-in checks catch syntax errors, mutable literal defaults and bare exceptions. These checks run even when AI is unavailable. Verify any AI suggestions yourself.

- **Offline:** the default needs no keys. To add Ollama, set `PAIR_MODEL` to a locally installed model tag before starting the app. Use a local-only Ollama configuration. The server calls the loopback chat endpoint.
- **Free cloud:** create your profile first. Stop the server and restart with `python app.py --cloud`. Enter the PairLab sign-in key and one OpenRouter key at the hidden terminal prompts. An existing server-side `OPENROUTER_API_KEY` is also supported. Do not put keys in command arguments, source, screenshots or shared code.
- Only the selected profile can request **Free cloud review**. Each click asks permission to send the entire saved file to OpenRouter and its providers. Review results are visible to room members. The credential filter is heuristic. Never paste secrets into the editor.
- Default preference is Qwen3 Coder free, Nemotron 3 Ultra free, then `openrouter/free`. Override the first choices using `PAIR_FREE_MODELS`, a comma-separated list of `provider/model:free` IDs. The router rejects unmarked models, sets zero price caps for prompt, completion and request fees, and never switches to paid IDs. Availability varies. Authentication, credit or rate-limit errors stop cloud attempts. Failures fall back to configured local Ollama and then Python checks.
- Restarting drops pending cloud consent. The server stores review code and feedback in SQLite, not provider credentials. [OpenRouter free models](https://openrouter.ai/collections/free-models/) and [routing options](https://openrouter.ai/docs/guides/routing/provider-selection).

## Inspect an existing OmniRoute installation

On the computer running OmniRoute, use `python inspect_models.py`. It only queries the local model list at `127.0.0.1:20128/v1/models`. Use `--port NUMBER` for a custom port or `--auth` if a local OmniRoute key is required. It filters common key formats before printing IDs. Review the list before sharing it. A listed model does not prove that a provider is logged in or free. This tool does not modify accounts, create keys or make model calls. PairLab's cloud reviews go directly to OpenRouter.

## Test and preview

```sh
python -m unittest -v
python build_demo.py
python -m http.server 8080 --bind 127.0.0.1 --directory dist
```

Open [the guided demo](http://127.0.0.1:8080) to try three built-in examples. It uses saved results from the same Python checker. No database or cloud account is needed for the static demo. Tests use disposable databases and mock AI responses.

## Deployment boundary

The full application is a single-process prototype for trusted users. It binds to loopback by default. The shared server stores plaintext code and reviews. Keep it private. It has no public signup controls, membership revocation UI, usage quotas or production abuse protection. The static demo can be deployed separately from the server.
