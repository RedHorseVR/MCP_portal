# START HERE — mcp_portal

> **Project:** mcp_portal. **Version:** read `.zygote\VERSION.txt` (first line). This file is the running build log; started from the folder mcp_portal on 2026-12-23.

## State
- M_0.0.15: takes in Luis's push (core Z_2.20.25.185, Setup files, dependencies.json, app_tree/core). The portal's own code is unchanged. Not tried on Windows.
- M_0.0.14: with no chatbot picked the window opens compact and Traffic is empty (problems still show; the run file keeps every line). Not tried on Windows.
- M_0.0.13: cloudflared is the portal's own copy only, and a close waits until it has ended; a Cylon eye (app/parts/cylon.py) while the tunnel starts and while it waits. Not tried with a real cloudflared or on Windows.
- M_0.0.12: the connection page address, bold and clickable, above the steps; a taken chatbot has engraved letters. Not tried on Windows.
- M_0.0.11: the drop list no longer stalls: the other portals and stored sign-ins are asked on one background thread (authorized). Not timed on Windows.
- M_0.0.10: --blank opens another portal with nothing picked; one portal per chatbot (a taken one is refused and coloured); a star marks a sign-in stored in Zygote, and it is borrowed into memory only. Tried with a test sign-in here, not with a real site or on Windows. Ship before Zygote 134.
- M_0.0.9: after Run, Reset or Switch port the address is copied and the button lit only when cloudflared says the tunnel connection is registered. Doctrine Part 4 holds the several-portals exception. Not tried with a real cloudflared.
- M_0.0.8: the newest window takes the project name (an old link that outlived a Zygote reboot kept the new window out). Close the running portal and start it again. Not tried on Windows.
- M_0.0.7: --chatbot <word> names the chatbot; one portal per chatbot (a second start hands over and ends); POST /zygote/introduce brings the window forward without taking focus. The shared login in Zygote's handoff is not built. The Windows window calls are not tried on Windows.
- M_0.0.6: several portals run side by side: at Run a held port moves on to the next free one (data/mcp.json is not written), the port check names the chatbot served, a second portal for the same chatbot says so. Declared exception to no-fallback (Luis, Dec 23). Zygote choosing the portal by its Main chatbot is not handed off yet. Not tried on Windows.
- M_0.0.5: fixed: Run did not write MCP_PORTAL_HOME, because Zygote's Run hands it to the program; the portal now looks at the Windows user variable only. Not yet tried on Windows.
- M_0.0.4: at Run the connection page opens by itself, the new server address (not the e-mail) goes on the clipboard, and MCP_PORTAL_HOME is written to the operating system (no longer MCP_PORTAL_LOCATION). Not yet tried on Windows.
- M_0.0.3: the chatbot defaults to Zygote's Main (a drop-list pick is kept and wins); the sign-in e-mail is put on the clipboard; Switch port starts a new tunnel and copies the address; Copy server address lights until the chat connects. The Zygote handoff is HELD until Luis has tested this and says so. Its items are in `app_tree/notes/OPEN_PINS.md`.
- M_0.0.2: the MCP Portal is this project's program. Press Run. Start: `app/main.py` -> `app/mcp_portal.py`; its pieces are `app/parts/`, its data `app/data/`. Smoke test: `app_tree/bat/RUN_TESTS.bat`. Next pins: first Windows run and sign-in, then a gateway, then the Zygote handoff (`app_tree/notes/OPEN_PINS.md`).
- M_0.0.1: the Zygote tree (`.zygote`) was added to the folder on 2026-12-23. Nothing that was already there was changed.
