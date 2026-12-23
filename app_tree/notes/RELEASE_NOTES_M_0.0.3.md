# mcp_portal M_0.0.3

Nothing to delete. No Setup needed.

## Changed
- Default chatbot: the last drop-list pick for the port; else the Zygote project's Main chatbot; else Claude.
- The sign-in e-mail is put on the clipboard when the portal starts and when Open connection page is pressed.
- Switch port starts a new tunnel and copies the new address, like Reset.
- After Reset or Switch port, Copy server address turns green ("Copy and paste server address") until the chat reaches the new address.

## Quick checks
- DROP LIST: with no pick made, shows Zygote's Main chatbot; a pick survives a restart.
- CLIPBOARD: at start, paste gives the e-mail.
- PORT LINE: Switch port, then paste gives the new address.
- ADDRESS BUTTON: green until the connector is added.

## Not exercised
Windows, the real cloudflared, a real sign-in, a real chat connecting.
