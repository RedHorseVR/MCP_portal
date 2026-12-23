"""The ONE place this portal touches Zygote. It only reads; it never writes into Zygote.
In development the chatbot list comes from this project's own .zygote core. When the portal is deployed, that file is copied into the deployed folder and CHATBOTS_FILE is the one line that changes."""
import re
from pathlib import Path
from urllib.parse import urlparse

from parts import location, settings

CHATBOTS_FILE = settings.ROOT / '.zygote' / 'core' / 'app' / 'data' / 'chatbots.json'
DOWNLOAD = 'https://github.com/RedHorseVR'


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
