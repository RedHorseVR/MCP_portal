"""Where this portal's own files are, and what they say. Everything is found from this file's own folder."""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / 'app' / 'data'
MCP_FILE = DATA / 'mcp.json'
TOOLS_FILE = DATA / 'mcp_tools.json'
VERSION_FILE = ROOT / '.zygote' / 'VERSION.txt'
LOG_DIR = ROOT / '.zygote' / 'logs'
USER_DIR = ROOT / 'app_tree' / 'user'                      # this computer only: sign-ins and choices, never in a ZIP or a push
PREFS_FILE = USER_DIR / 'portal.json'
BIN_DIR = ROOT / 'app_tree' / 'tools' / 'bin'
ICON_FILE = ROOT / 'app_tree' / 'assets' / 'icons' / 'MCP_Portal.ico'
PORTS = (1024, 65535)


class PortalError(RuntimeError):
    """Something the portal needs is wrong: its words are what the person reads."""


def read_json(path):
    try:
        return json.loads(Path(path).read_text(encoding='utf-8'))
    except (OSError, ValueError) as error:
        raise PortalError(f'{path} cannot be read ({error}). Fix it.') from error


def version_line(number):
    lines = VERSION_FILE.read_text(encoding='utf-8').splitlines()
    if len(lines) <= number:
        raise PortalError(f'{VERSION_FILE} has no line {number + 1}.')
    return lines[number].strip()


def version():
    return version_line(0)


def name():
    return version_line(1)


def mcp():
    """data/mcp.json, read now. The host is this computer only and the port is checked: no default."""
    data = read_json(MCP_FILE)
    if data.get('host') != '127.0.0.1':
        raise PortalError(f'{MCP_FILE}: host must be 127.0.0.1.')
    if not isinstance(data.get('port'), int) or not PORTS[0] <= data['port'] <= PORTS[1]:
        raise PortalError(f'{MCP_FILE}: port must be a number from {PORTS[0]} to {PORTS[1]}.')
    return data


def set_port(port):
    """Change the one port number in mcp.json; the rest of the hand-written file stays byte for byte."""
    text, count = re.subn(r'("port"\s*:\s*)\d+', lambda found: f'{found.group(1)}{int(port)}', MCP_FILE.read_bytes().decode('utf-8'), count=1)
    if count != 1:
        raise PortalError(f'{MCP_FILE} has no "port" line to change.')
    MCP_FILE.write_bytes(text.encode('utf-8'))


def prefs():
    """What the person chose in this portal. No file yet: nothing chosen."""
    return read_json(PREFS_FILE) if PREFS_FILE.is_file() else {}


def save_email(email):
    data = prefs()
    data['email'] = email
    write_prefs(data)


def save_chatbot(port, company):
    data = prefs()
    data.setdefault('chatbot', {})[str(port)] = company
    write_prefs(data)


def write_prefs(data):
    USER_DIR.mkdir(parents=True, exist_ok=True)
    PREFS_FILE.write_text(json.dumps(data, indent=2), encoding='utf-8')
