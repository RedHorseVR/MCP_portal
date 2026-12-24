"""The ONE place this portal touches Zygote. It only reads; it never writes into Zygote.
In development the chatbot list comes from this project's own .zygote core. When the portal is deployed, that file is copied into the deployed folder and CHATBOTS_FILE is the one line that changes."""
import re
import sqlite3
import time
from pathlib import Path
from urllib.parse import urlparse

from parts import location, settings

CHATBOTS_FILE = settings.ROOT / '.zygote' / 'core' / 'app' / 'data' / 'chatbots.json'
DOWNLOAD = 'https://github.com/RedHorseVR'
SINCE_1601 = 11644473600                                   # seconds from 1601 (the cookie file's clock) to 1970


def install():
    """The installed Zygote's folder, or None."""
    folder = location.read(location.ZYGOTE)
    return Path(folder) if folder and (Path(folder) / 'app' / 'main.py').is_file() else None


def email():
    """Zygote's sign-in e-mail for this computer, read now. '' when Zygote is not there or has none."""
    folder = install()
    path = folder / '.zygote' / 'user' / 'settings.json' if folder else None
    return str(settings.read_json(path).get('chatbot_email', '') or '') if path and path.is_file() else ''


def chatbots():
    """{name: address} of the chatbots Zygote offers, in its order."""
    return {one['name']: one['url'] for one in settings.read_json(CHATBOTS_FILE)['chatbots']}


def company_word(name):
    """The one word of a chatbot, as Zygote writes it after --chatbot: 'claude', 'chatgpt', ..."""
    return re.sub(r'[^a-z0-9]+', '_', name.lower()).strip('_')


def company_name(word):
    """The chatbot the word names, or None."""
    return next((name for name in chatbots() if company_word(name) == word), None)


def project_chatbot(project):
    """The name of the chatbot ticked in a Zygote project, read from that project's own records now. None when it has none."""
    record = {}
    for rel in ('.zygote/user/zygote.json', '.zygote/config/project.json'):                 # the project's own file wins, as in Zygote
        path = Path(project) / rel
        if path.is_file():
            record.update(settings.read_json(path))
    address = next((one.get('url', '') for one in record.get('chatbots') or [] if one.get('on')), '')
    site = urlparse(address).netloc
    return next((name for name, url in chatbots().items() if site and urlparse(url).netloc == site), None)


def cookie_file(word):
    """The cookie file of the company's sign-in in the store of the installed Zygote, or None. Only ever read."""
    folder = install()
    if folder is None:
        return None
    path = folder / '.zygote' / 'user' / f'{word}_profile' / 'profile' / 'Cookies'
    return path if path.is_file() else None


def stored_cookies(word):
    """The unexpired cookies of the company's stored sign-in, read now, never copied to disk. [] when nothing is stored.
    A file that cannot be read, or whose values are encrypted, raises PortalError. No value is ever put in the words."""
    path = cookie_file(word)
    if path is None:
        return []
    query = 'select host_key, name, value, encrypted_value, path, expires_utc, is_secure, is_httponly, samesite, has_expires from cookies'
    try:
        link = sqlite3.connect(f'{path.resolve().as_uri()}?mode=ro', uri=True, timeout=1)
        try:
            link.row_factory = sqlite3.Row
            rows = [dict(row) for row in link.execute(query)]
        finally:
            link.close()
    except (sqlite3.Error, OSError) as error:
        raise settings.PortalError(f'The stored sign-in {path} cannot be read ({error}). A Zygote window that has this chatbot open may be holding it.') from error
    now = (time.time() + SINCE_1601) * 1000000
    live = [row for row in rows if not row['has_expires'] or row['expires_utc'] > now]
    if any(row['encrypted_value'] and not row['value'] for row in live):
        raise settings.PortalError(f'The stored sign-in {path} is encrypted: this portal cannot read it.')
    return live
