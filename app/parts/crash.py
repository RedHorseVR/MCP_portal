"""The portal's error log: a failure is written where it can be read after the program is gone."""
import datetime

from parts import settings

FILE = 'mcp_portal_errors.log'


def write(text):
    settings.LOG_DIR.mkdir(parents=True, exist_ok=True)
    with open(settings.LOG_DIR / FILE, 'a', encoding='utf-8') as handle:
        handle.write(f'{datetime.datetime.now():%Y-%m-%d %H:%M:%S}  {text}\n')
