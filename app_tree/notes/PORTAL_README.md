# MCP Portal

The MCP bridge as its own program and project (mcp_portal). Zygote must be installed. It runs until it is closed, and closing it ends its cloudflared (the copy in app_tree/tools/bin).

- Start: press Run on this project, or `app_tree/bat/RUN_PORTAL.bat` (Windows; uses the Python named in ZYGOTE_PYTHONW). Linux and macOS launchers are not built.
- At Run: the server and the cloudflared tunnel start, the connection page of the chosen chatbot opens, and the new server address goes on the clipboard once the tunnel is connected.
- --blank: a portal with no chatbot picked. A star in the list marks a sign-in stored in the installed Zygote; it is read into memory, never copied. A coloured item is served by another portal.
- Chatbot: the drop list. A pick is kept per port; with none it follows Zygote's Main chatbot, else Claude.
- Port: shown in the window; Switch port takes a free one. The number is in `app/data/mcp.json`.
- Buttons: Copy and paste server address (lit until the chat reaches a new address), Reset server address, Copy name, Copy e-mail.
- Several portals: a Run while the port is held takes the next free one; one portal per chatbot. `app/data/mcp.json` keeps the first port.
- Variable: MCP_PORTAL_HOME is this folder, written at Run when it is unset or points at no portal (Windows).
- State: waiting / not connected / connected.
- Logs: `.zygote/logs/`, this run and the run before, one pair per port.

Code: `app/mcp_portal.py` (the program), `app/portal_log.py` (the logs), `app/parts/` (its pieces).
