# Open pins

One line per open item, each starting with "- " at the left edge (Zygote counts those lines). Test findings and design decisions go here; the chatbot reads this file first.

- PORTAL: sign in to the other chatbots in the portal browser (Claude passed); Google sign-in may refuse an embedded browser.
- PORTAL: decide where the chosen port is kept, so a Pull does not put mcp.json back to 8765.
- PORTAL: RUN_PORTAL.bat still holds "if" checks (brought in as it was); decide whether to make it dumb.
- ZYGOTE HANDOFF: give up control of the portal (port override, start code, data files); a link file in Zygote's app_tree/utils replaces the mcp_portal folder; delete the old folder only when Luis says.
- ZYGOTE HANDOFF: every development project checks Zygote is installed and finds the portal by MCP_PORTAL_HOME; list every project that touches MCP.
- ZYGOTE HANDOFF: Setup runs a project's own step (setup.bat is a baseline file, so this project cannot add one); it writes MCP_PORTAL_HOME.
- ZYGOTE HANDOFF: browser, sign-in and chatbot drop list become one standalone component in its own folder, used by Zygote and the portal.
- ZYGOTE HANDOFF: the portal's tool list (app/data/mcp_tools.json) is updated when Zygote gets new tools.
- LATER: deployed portal carries its own copy of the chatbot list (and cloudflared) and runs without Zygote.
- PORTAL: test that adding the connector in the chat clears the lit Copy and paste server address button.
- PORTAL: after Switch port, send attached Zygote windows the new port. Built with the Zygote side: today's window stops on a message it does not know.
- PORTAL: connection file to paste or drop onto a running project, attaching it to this portal; settle what it holds (the token is per project).
- ZYGOTE HANDOFF (written Dec 23, waiting for Zygote): MCP buttons follow the portal's reported state, lit only when a chat is really connected.
- ZYGOTE HANDOFF: links to core utilities live in core baseline utils and name a project variable (MCP portal home), no path, so they stay in Git; one portal install per computer.
- ZYGOTE HANDOFF: the MCP button with no portal installed says so, gives the GitHub link and an install button; auto install comes later (any new subprocess is proposed first).
- ZYGOTE HANDOFF: Luis wants MCP_PORTAL_HOME written at Setup too; a project cannot add a Setup step (baseline files), so Zygote's Setup has to do it or call the project's step.
- ZYGOTE HANDOFF (next one, after step one): a project connects only to the portal whose chatbot is its Main (look from 8765 upward), replacing 'read the port from mcp.json'.
- ZYGOTE HANDOFF: the Command Prompt and PowerShell buttons (and the shell tabs) pass on user variables read fresh, so MCP_PORTAL_HOME is seen without restarting Zygote; today open_cli refreshes only PATH.
- ZYGOTE HANDOFF: Create repo writes the kept address as origin; Create repo, Commit, Push and Pull are never grey, also after a restart or a core update; Git settings adds .git to a web address that lacks it.
- ZYGOTE HANDOFF: downloads is in .gitignore by default and has a .zignore by default, and its icon shows the .zignore marker; files already tracked there leave Git.
- ZYGOTE HANDOFF: Commit and the other Git actions are slow to respond, about 3 seconds (Luis, Dec 23, mcp_portal). Time each step in the Log, then fix the cause.
- PORTAL BUG: ChatGPT stayed black for a while in the portal browser, then loaded (Luis, Dec 23, M_0.0.11). Maybe a slow connection; watch for it.
- PORTAL (Zygote asks, undecided): a way for Zygote's update window to ask the portal to shut down, only on a button press. Needs a change on both sides.
- PORTAL BUG (seen in Luis's picture, Dec 26, Windows): the stored Claude sign-in could not be read (Cookies: unable to open database file), probably held by an open Zygote window, so no star and no borrowed sign-in.
