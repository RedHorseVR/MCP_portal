FROM Primary (mcp_portal) FOR Zygote
# HANDOFF: command windows and shell tabs read your variables fresh

## Problem (Luis, Dec 23, testing on Windows)
MCP_PORTAL_HOME has been written, but a Command Prompt or PowerShell opened from the workbench does not see it. The MCP button does launch the portal.

## Cause (read in core Z_2.20.25.127)
- `functional/os_open.py` `open_cli`: copies `os.environ` and refreshes only PATH (`pathsetup.fresh_path()`).
- `functional/env_vars.py` `process_environment` (Run, external console, shell tabs): `os.environ` plus the project's variables.
- `os.environ` is what Zygote had when it started. A variable written later is missing until Zygote is closed and started again.

## Wanted
- Command Prompt and PowerShell buttons, and the shell tabs, get the variables a new terminal would get now, MCP_PORTAL_HOME among them.
- One function reads them, beside `fresh_path`, and every place above uses it. Read at each press: no cache, no timer, no new process or thread.
- The project's Environment settings still win over the computer's. Zygote's own protected names (`NEVER_SET`) stay untouched.
- PATH keeps working as it does today.
- Expand REG_EXPAND_SZ values.
- Not checked: what the "as administrator" window inherits. Test it and fix it if it is stale.
- A shell tab already open keeps its old values; a new one gets the fresh ones.

## Test
1. Start Zygote. Then set a new user variable in Windows.
2. Without restarting Zygote, open each: Command Prompt, PowerShell, a shell tab. Each shows the new value.
3. A project Environment setting with the same name shows the project's value in the shell tab.
