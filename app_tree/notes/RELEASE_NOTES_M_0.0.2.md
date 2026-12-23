# mcp_portal M_0.0.2

Nothing to delete. Run this project's Setup once (app_tree/requirements.txt is new: PySide6).

## Changed
- The MCP Portal is this project's program (app/). Its copies of Zygote's server, session, router, owner, tunnel and fetch are in app/parts (core 2.20.25.121).
- It owns app/data/mcp.json and mcp_tools.json, and fetches its own cloudflared into app_tree/tools/bin.
- New in the window: chatbot drop list, small browser with its own sign-in, port switch, Set portal location, Change e-mail.
- Run directly, Copy name copies "mcp_portal".
- MCP_PORTAL_LOCATION is written when the portal starts and it is not set (not by Setup: see OPEN_PINS).
- README.md of the portal is app_tree/notes/PORTAL_README.md; RUN.bat is app_tree/bat/RUN_PORTAL.bat (one path changed). The placeholder app/main.py and app_tree/bat/RUN.bat now start the portal.

## Quick checks
- PORTAL WINDOW: title says MCP Portal M_0.0.2.
- TUNNEL LINE: Yes to the cloudflared question, then an address appears.
- BROWSER: Claude sign-in works and is still there after a restart.
- DROP LIST: ChatGPT shows its own site and steps.
- PORT LINE: a second Run says taken; Switch port starts it.
- PORTAL LOCATION: shows this folder.

## Not exercised
Windows (all of it ran on Linux): the variable, the .bat files, Setup, the real cloudflared, a real sign-in, a chat calling a tool, a Zygote window attaching.
