# M_0.0.13

Nothing to delete.

- The portal runs only its own cloudflared (app_tree/tools/bin). One on the PATH is not used. When its own is missing it offers to download it.
- Closing the portal ends cloudflared, and the window stays until it is gone.
- A Cylon eye under the tunnel line while the tunnel starts and while a close waits.
- No crash protection: after a crash, end cloudflared in Task Manager.

Close every running portal (and end any cloudflared left over) before the Pull.

## Not tested
1. A real cloudflared: starting, the eye stopping at connected, ending at close.
2. Windows: the process ending and its file unlocking.
3. The download offer when the own copy is missing.

## Quick checks
1. PORTAL WINDOW: eye sweeps until tunnel up.
2. TASK MANAGER: cloudflared listed once per portal.
3. PORTAL WINDOW: press X, window closes.
4. TASK MANAGER: that cloudflared gone.
5. RESET ADDRESS: eye again, then new address.

## Regression (run before deploy)
1. app_tree\bat\RUN_TESTS.bat passes.
2. Run: tunnel connects, address copied.
3. Second portal takes the next port.
