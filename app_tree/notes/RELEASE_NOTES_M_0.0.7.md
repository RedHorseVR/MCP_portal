# mcp_portal M_0.0.7

- --chatbot <word> (claude, chatgpt, ...) names the chatbot the portal serves.
- One portal per chatbot: a second start for the same one brings the running one forward and ends.
- POST /zygote/introduce answers state, company, raised.
- The window is restored if minimized and comes forward without taking focus; it is not maximized.
- Not built: the shared login.
