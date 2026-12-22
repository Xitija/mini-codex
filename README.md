# mini-codex

A small terminal project assistant built around the same manual tool-calling pattern shown in `../langchain/src/07-tool-calling.py`: bind tools, inspect `AIMessage.tool_calls`, execute them in Python, append `ToolMessage` results, and ask the model to continue.

## Run

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

Set `MINI_CODEX_BASE_URL`, `MINI_CODEX_MODEL`, and `MINI_CODEX_API_KEY` in `.env` for your OpenAI-compatible endpoint, then run:

```bash
python main.py
```

File tools resolve relative paths from the directory where `main.py` starts. Outside-project paths ask for a one-session approval. File replacements and shell commands display a proposal and require approval. Approved shell commands run with the project directory as their working directory. Conversation history lasts for the current process only.

## Current tools

- `list_files`, `read_file`, and `search_files` inspect project content.
- `edit_file` replaces a file after displaying the current and proposed content.
- `run_bash` runs an approved command from the project root.
