"""A small terminal project assistant with a manual tool-calling loop."""

from __future__ import annotations

import os
import subprocess
from pathlib import Path
from typing import Annotated

from dotenv import load_dotenv
from langchain_core.messages import HumanMessage, SystemMessage, ToolMessage
from langchain_core.tools import tool
from langchain_openai import ChatOpenAI


PROJECT_ROOT = Path.cwd().resolve()
ALLOW_OUTSIDE_ROOT = False


def resolve_path(raw_path: str) -> Path:
    """Resolve a user/model path, asking once before leaving the project."""
    global ALLOW_OUTSIDE_ROOT
    candidate = Path(raw_path).expanduser()
    if not candidate.is_absolute():
        candidate = PROJECT_ROOT / candidate
    resolved = candidate.resolve()
    try:
        resolved.relative_to(PROJECT_ROOT)
    except ValueError:
        if not ALLOW_OUTSIDE_ROOT:
            print(f"\nRequested path is outside {PROJECT_ROOT}: {resolved}")
            ALLOW_OUTSIDE_ROOT = input("Allow outside-project access for this session? [y/N] ").strip().lower() == "y"
        if not ALLOW_OUTSIDE_ROOT:
            raise PermissionError("Outside-project access was not approved.")
    return resolved


@tool
def list_files(path: Annotated[str, "Directory to list, relative to the project root"] = ".") -> str:
    """List files and directories under a project directory."""
    directory = resolve_path(path)
    if not directory.is_dir():
        return f"Not a directory: {directory}"
    return "\n".join(str(p.relative_to(directory)) + ("/" if p.is_dir() else "") for p in sorted(directory.iterdir())) or "(empty directory)"


@tool
def read_file(path: Annotated[str, "File path relative to the project root"]) -> str:
    """Read a UTF-8 text file."""
    target = resolve_path(path)
    if not target.is_file():
        return f"Not a file: {target}"
    return target.read_text(encoding="utf-8")


@tool
def search_files(query: Annotated[str, "Text to search for"], path: Annotated[str, "Directory to search under"] = ".") -> str:
    """Search UTF-8 text files recursively and return matching lines."""
    root = resolve_path(path)
    if root.is_file():
        files = [root]
    elif root.is_dir():
        files = (p for p in root.rglob("*") if p.is_file() and ".git" not in p.parts and ".venv" not in p.parts)
    else:
        return f"Path does not exist: {root}"
    matches = []
    for file in files:
        try:
            for number, line in enumerate(file.read_text(encoding="utf-8").splitlines(), 1):
                if query.casefold() in line.casefold():
                    try:
                        shown_path = file.relative_to(PROJECT_ROOT)
                    except ValueError:
                        shown_path = file
                    matches.append(f"{shown_path}:{number}: {line}")
        except (UnicodeDecodeError, OSError, ValueError):
            continue
    return "\n".join(matches[:200]) or "No matches."


@tool
def edit_file(path: Annotated[str, "File path relative to the project root"], content: Annotated[str, "Complete new UTF-8 file contents"]) -> str:
    """Propose replacing a file; write it only after interactive approval."""
    target = resolve_path(path)
    previous = target.read_text(encoding="utf-8") if target.exists() else None
    print(f"\nProposed edit: {target}\n" + "-" * 60)
    if previous is not None:
        print("Current file (first 80 lines):\n" + "\n".join(previous.splitlines()[:80]))
    print("\nProposed file (first 120 lines):\n" + "\n".join(content.splitlines()[:120]))
    if input("Apply this edit? [y/N] ").strip().lower() != "y":
        return "Edit rejected; file was not changed."
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(content, encoding="utf-8")
    return f"Edit applied to {target}."


@tool
def run_bash(command: Annotated[str, "Bash command to run with the project root as working directory"]) -> str:
    """Show a shell command and run it only after interactive approval."""
    print(f"\nProposed command (cwd: {PROJECT_ROOT}):\n$ {command}")
    if input("Run this command? [y/N] ").strip().lower() != "y":
        return "Command rejected; nothing was run."
    result = subprocess.run(command, shell=True, executable="/bin/bash", cwd=PROJECT_ROOT, text=True, capture_output=True, timeout=120)
    return f"exit code: {result.returncode}\nstdout:\n{result.stdout}\nstderr:\n{result.stderr}"


TOOLS = [list_files, read_file, search_files, edit_file, run_bash]
TOOL_MAP = {item.name: item for item in TOOLS}
SYSTEM = "You are mini-codex, a careful terminal project assistant. Use tools for project tasks. Explain proposed changes and never claim an edit or command succeeded unless its tool result says so."


def main() -> None:
    load_dotenv()
    model = ChatOpenAI(
        base_url=os.getenv("MINI_CODEX_BASE_URL", "http://localhost:1234/v1"),
        model=os.getenv("MINI_CODEX_MODEL", "local-model"),
        api_key=os.getenv("MINI_CODEX_API_KEY", "not-needed"),
    ).bind_tools(TOOLS)
    history = [SystemMessage(content=SYSTEM)]
    print(f"mini-codex | project: {PROJECT_ROOT} | type /exit to quit")
    while True:
        try:
            prompt = input("\nyou> ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            break
        if prompt in {"/exit", "/quit"}:
            break
        if not prompt:
            continue
        history.append(HumanMessage(content=prompt))
        while True:
            response = model.invoke(history)
            history.append(response)
            if not response.tool_calls:
                print(f"\nmini-codex> {response.content}")
                break
            for call in response.tool_calls:
                selected = TOOL_MAP.get(call["name"])
                if selected is None:
                    result = f"Unknown tool: {call['name']}"
                else:
                    try:
                        result = selected.invoke(call["args"])
                    except Exception as error:
                        result = f"Tool error: {type(error).__name__}: {error}"
                history.append(ToolMessage(content=str(result), tool_call_id=call["id"], name=call["name"]))


if __name__ == "__main__":
    main()
