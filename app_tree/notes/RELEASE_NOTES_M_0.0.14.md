# M_0.0.14

Nothing to delete.

- With no chatbot picked the window opens compact: the left column only. It widens when you pick one.
- Traffic is empty until a chatbot is picked. Problems still show, and the log file keeps every line (Copy log).

## Not tested
1. The compact width on Windows fonts and scaling.
2. The widening with a real chatbot site.
3. The stored sign-in problem is not fixed: its line still shows in Traffic.

## Quick checks
1. NEW PORTAL: narrow window, no blank area.
2. TRAFFIC: empty, or only a problem line.
3. DROP LIST: pick one, window widens.
4. TRAFFIC: new lines appear.
5. COPY LOG: startup lines are there.

## Regression (run before deploy)
1. app_tree\bat\RUN_TESTS.bat passes.
2. Run: tunnel connects, address copied.
3. Press X: cloudflared gone from Task Manager.
