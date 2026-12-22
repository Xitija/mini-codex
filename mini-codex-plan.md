# Mini-Codex: Terminal Project Assistant

## Summary

Build a standalone `mini-codex` project: a terminal chat assistant that uses a manual tool-calling loop to inspect project files, make approved edits, and run approved shell commands. This applies your tool-calling lessons directly and leaves `create_agent` as a later refactor.

## Key Changes

- Add tools to list files, read files, search project text, edit files, and run Bash commands.
- Keep file and shell access inside the current project directory by default. Ask before expanding access.
- Show each proposed file edit or shell command and require approval before applying or running it.
- Keep conversation history for the current run. Configure the model endpoint, model name, and API key through environment variables.
- Use a terminal chat loop that passes tool calls to Python, returns tool results to the model, and continues until the model responds without a tool call.

## Validation

- Check that the assistant can answer directly without using tools.
- Check file listing, reading, and searching against a small sample project.
- Confirm an edit is applied only after approval and leaves the file unchanged if rejected.
- Confirm shell commands run only after approval and use the project directory as their working directory.
- Confirm a request to access files outside the project prompts for expanded access.

## Assumptions

- The fresh project lives in a `mini-codex` folder under the current workspace.
- File access starts at the project directory. Expanded access is granted for the current session only.
- The user approves or rejects each edit and each shell command.
- Configuration uses environment variables, with a local `.env` file available for development.
