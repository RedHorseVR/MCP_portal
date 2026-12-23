"""mcp_portal: Run starts the MCP Portal (mcp_portal.py)."""
import sys
import traceback

from parts import crash

try:
    from mcp_portal import main
except ImportError:
    words = f'MCP Portal cannot start: a package is missing. Run Setup of this project.\n\n{traceback.format_exc()}'
    crash.write(words)                                       # never silent, also with no console
    print(words)
    import tkinter.messagebox
    tkinter.messagebox.showerror('MCP Portal', words)
    sys.exit(1)

if __name__ == '__main__':
    sys.exit(main())
