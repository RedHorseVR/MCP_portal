# M_0.0.10

Nothing to delete. Install this before Zygote 134.

- --blank opens another portal with no chatbot picked: no page, nothing borrowed, until one is picked.
- One portal per chatbot: one served by another window is coloured in the list and refused.
- A star marks each chatbot with a sign-in stored in Zygote. It is read into memory only: nothing is written to your project or to Zygote's store.
- A second portal's Switch port no longer rewrites data/mcp.json while the first portal is running.
- Port answer now also carries "company".

Close every running portal and start again after the Pull.

## Not tested
1. A real chatbot accepting the borrowed sign-in (cookies only; no other site storage is carried).
2. Windows: readable cookie file, or locked or encrypted.
3. A star means a stored, unexpired cookie, not a sign-in proven still valid.
4. The right-click in Zygote 134.

## Quick checks
1. DROP LIST: stars on stored sign-ins.
2. PORTAL WINDOW: pick a starred one, signed in.
3. SECOND WINDOW: RUN with --blank, nothing picked.
4. SECOND WINDOW: first one's chatbot coloured, refused.
