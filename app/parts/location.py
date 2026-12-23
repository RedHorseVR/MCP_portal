"""MCP_PORTAL_HOME (the project name of VERSION.txt, then _HOME): the one variable that says where this portal is, so any project in any language can find it.
This is the only code that knows its name. Windows only for now (the user's variables, in the registry), the same way Zygote writes ZYGOTE_LOCATION."""
import os
import sys
from pathlib import Path

from parts import settings

NAME = f'{settings.name().upper()}_HOME'
ZYGOTE = 'ZYGOTE_LOCATION'


def read(name=NAME):
    """The variable as it is NOW: from the registry on Windows (a window opened before it was written still sees it), else from the environment. '' when not set."""
    if sys.platform == 'win32':
        import winreg
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, 'Environment') as key:
                return str(winreg.QueryValueEx(key, name)[0]).strip()
        except FileNotFoundError:
            pass
    return os.environ.get(name, '').strip()


def stored(name=NAME):
    """The variable as Windows holds it for this user, never the run's environment: Zygote's Run hands a project its own home variable, so the environment does not show that it was ever written. '' when not set."""
    if sys.platform != 'win32':
        return ''
    import winreg
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, 'Environment') as key:
            return str(winreg.QueryValueEx(key, name)[0]).strip()
    except FileNotFoundError:
        return ''


def holds_portal(folder):
    return bool(folder) and (Path(folder) / 'app' / 'mcp_portal.py').is_file()


def write(folder):
    """Write the variable for this user. Returns the sentence that says what happened."""
    if sys.platform != 'win32':
        return f'{NAME} is written on Windows only for now: nothing was written.'
    import ctypes
    import winreg
    with winreg.CreateKeyEx(winreg.HKEY_CURRENT_USER, 'Environment', 0, winreg.KEY_SET_VALUE) as key:
        winreg.SetValueEx(key, NAME, 0, winreg.REG_SZ, str(folder))
    os.environ[NAME] = str(folder)
    ctypes.windll.user32.SendMessageTimeoutW(0xFFFF, 0x001A, 0, 'Environment', 0x0002, 5000, None)          # WM_SETTINGCHANGE: new programs see it at once
    return f'{NAME} was set to {folder}.'
