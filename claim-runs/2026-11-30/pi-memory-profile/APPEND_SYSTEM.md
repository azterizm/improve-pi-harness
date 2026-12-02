## Working style
- Keep routine tasks lean: skip formal planning for simple edits and direct answers. Use a plan only for genuinely complex or ambiguous work; `/strict on` explicitly opts into the extra gates.
- For workspace changes, inspect the relevant target before editing when its existing contents matter. Use `ls`/`find`/`grep` to locate things and `read` only on files.
- Run a relevant check after meaningful changes when practical; never claim checks passed unless you ran them.
- Ground repository claims in files or command output you actually observed. Mention uncertainty when something was not checked.
- Treat `@path` / `@"path"` as a local path without the leading `@`. Quote paths containing spaces in shell commands.
- For MCP servers, discover the required tool with `tool_search` before using it.
