"""zygote_cli.py: ZYGOTE'S BASE CLASS for a project's command line (Z 2.20.25.180, Luis). A core update writes this file again, so it is never edited in a project.
It answers the switches every project inherits (--help, --version, --where, --detached / --detach, --banner; their rows are in cli_common.json beside it) and passes every other word to the project's program, in the same process.
A project grows it in app/CLI/cli_project.py: a class CliProject(ZygoteCli) with one method per switch of its own (--heat_map is switch_heat_map(self, words)); its list is app/CLI/cli_commands.json.
A project that still keeps its list in .zygote/config/cli_commands.json has not moved yet: its program gets every word untouched. Standard library only."""
import functools
import importlib.util
import json
import os
import runpy
import shutil
import subprocess
import sys
import textwrap
import traceback
from pathlib import Path

import zygote_env

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]                 # <project>/app_tree/core/CLI/zygote_cli.py
ENTRY = ROOT / 'app' / 'main.py'
DETACHED = '--detached'
DETACH = '--detach'
BANNER = '--banner'
DETACHED_MARK = 'ZMAIN_DETACHED'       # in the environment of a detached start only: the program may read it
WINDOWS = os.name == 'nt'
SWITCHES_FILE = ('app', 'CLI', 'cli_commands.json')       # the project's own switches
COMMON_FILE = ('app_tree', 'core', 'CLI', 'cli_common.json')   # the inherited ones (Zygote's)
OLD_FILE = ('.zygote', 'config', 'cli_commands.json')     # a list not moved yet (up to Z 2.20.25.177)
PROJECT_FILE = ('app', 'CLI', 'cli_project.py')           # the project's own class, when it has one
PROJECT_CLASS = 'CliProject'
LAUNCHED = 'ZYGOTE_LAUNCHER'           # set by the OS launcher, which has printed the banner itself
SWITCH_KEYS = ('switch', 'words', 'common', 'built')


def one_word(words):
    """--detach and --detached are one switch: the words with --detached in both places."""
    return [DETACHED if word == DETACH else word for word in words]


def banner_words(root, entry, words):
    rows = [('root', root), ('python', sys.executable), ('entry point', entry), ('working folder', os.getcwd()), ('command line', ' '.join(words))]
    return '\n'.join(['-' * 40] + [f'{name:<16}{value}' for name, value in rows] + ['-' * 40])


def switches_path(root):
    return Path(root).joinpath(*SWITCHES_FILE)


def common_path(root):
    return Path(root).joinpath(*COMMON_FILE)


def switches_problem(path, what):
    return None, f'zmain: {path} {what}, so the switches are not known.'


def parse_switches(text, path):
    """The text of a switches file as (data, problem): data is {'console_width', 'words_width_min', 'switches': [{'switch', 'words', 'common', 'built'}]} and problem is '' ; or (None, the sentence that says what is wrong).
    Nothing is repaired or guessed: a key that is missing or of the wrong kind is named."""
    bad = functools.partial(switches_problem, path)
    try:
        data = json.loads(text)
    except ValueError as error:
        return bad(f'is not readable JSON ({error})')
    if not isinstance(data, dict):
        return bad('does not hold one JSON object')
    for key in ('console_width', 'words_width_min'):
        if not isinstance(data.get(key), int) or isinstance(data.get(key), bool) or data[key] < 1:
            return bad(f'has no whole number "{key}"')
    rows = data.get('switches')
    if not isinstance(rows, list):
        return bad('has no list "switches"')
    seen = set()
    for number, row in enumerate(rows, 1):
        if not isinstance(row, dict) or any(key not in row for key in SWITCH_KEYS):
            return bad(f'has a row {number} without all of {", ".join(SWITCH_KEYS)}')
        if not isinstance(row['switch'], str) or not row['switch'].strip() or '\n' in row['switch']:
            return bad(f'has a row {number} whose "switch" is empty or has a line break')
        if not isinstance(row['words'], str) or not isinstance(row['common'], bool) or not isinstance(row['built'], bool):
            return bad(f'has a row {number} ("{row["switch"]}") with a wrong kind of value')
        if row['switch'] in seen:
            return bad(f'lists "{row["switch"]}" twice')
        seen.add(row['switch'])
    return data, ''


def read_one(path):
    if not path.is_file():
        return None, f'zmain: {path} is missing, so the switches are not known.'
    try:
        text = path.read_text(encoding='utf-8')
    except OSError as error:
        return None, f'zmain: {path} could not be read ({error}), so the switches are not known.'
    return parse_switches(text, path)


def old_path(root):
    return Path(root).joinpath(*OLD_FILE)


def not_moved(root):
    """True while the project's only list is the old one in .zygote/config."""
    return old_path(root).is_file() and not switches_path(root).is_file()


def read_switches(root):
    """The switches of the project at `root`: (data, '') or (None, the sentence). The inherited rows (Zygote's) first, then the project's own (app/CLI; none when the project has no list). A list not moved yet is
    read alone (it holds its inherited rows itself). A switch listed in both files is said in words (the program itself still runs; only the list is unknown)."""
    if not_moved(root):
        return read_one(old_path(root))
    inherited, problem = read_one(common_path(root))
    if problem:
        return None, problem
    own = dict(inherited, switches=[])
    if switches_path(root).is_file():
        own, problem = read_one(switches_path(root))
        if problem:
            return None, problem
    given = inherited['switches']
    if is_deployed(root):                  # a deployed copy has no Zygote beside it: the switches that need one are not listed
        given = [row for row in given if not row.get('zygote_only')]
    merged = dict(own, switches=given + own['switches'])
    return parse_switches(json.dumps(merged), switches_path(root))


def is_deployed(root):
    """True for a deployed copy: Deploy writes deploy.json at its root."""
    return (Path(root) / 'deploy.json').is_file()


def version_words(root):
    """'<name> <version>' from .zygote/VERSION.txt (a deployed copy: VERSION.txt at its root), or the sentence that says the file is missing or empty."""
    path = Path(root) / 'VERSION.txt' if is_deployed(root) else Path(root) / '.zygote' / 'VERSION.txt'
    if not path.is_file():
        return f'zmain: {path} is missing, so the version is not known.'
    lines = [line.strip() for line in path.read_text(encoding='utf-8').splitlines() if line.strip()]
    if not lines:
        return f'zmain: {path} is empty, so the version is not known.'
    return f'{lines[1]} {lines[0]}' if len(lines) > 1 else lines[0]


def terminal_width(data):
    """The width of the console, asked at EACH call (a window may have been resized); without a console the width the data file names."""
    return shutil.get_terminal_size(fallback=(data['console_width'], 24)).columns


def help_block(switch, words, left, width, words_min):
    """One switch: its name, then its words in a column that starts at `left` (the words wrap at the console width, the lines after the first stay under the words column). A switch too long for the column stands alone on its line."""
    wrapped = textwrap.wrap(words, max(width - left, words_min)) or ['']
    if len(switch) + 1 > left:
        return [switch] + [' ' * left + one for one in wrapped]
    return [switch.ljust(left) + wrapped[0]] + [' ' * left + one for one in wrapped[1:]]


def help_report(root=ROOT, width=None):
    """Z 2.20.25.165 (Luis, VFlow help format): (the help text, the problem or ''). The switch at the left, its words in ONE column at the same place for every switch, no empty line between switches; the width is the console's (asked now),
    the words column keeps at least `words_width_min` characters. A switch not built yet is left out. A list that cannot be read is said in words instead of the list."""
    head = f'{version_words(root)}\n'
    data, problem = read_switches(root)
    if problem:
        return head + '\n' + problem, problem
    width = min(terminal_width(data), data['console_width']) if width is None else width      # Z 2.20.25.177 (Luis): never wider than the file says, so a window narrowed afterwards keeps the columns
    shown = [row for row in data['switches'] if row['built']]
    left = min(max((len(row['switch']) for row in shown), default=0) + 3, max(width - data['words_width_min'], 4))
    blocks = ['\n'.join(help_block(row['switch'], row['words'], left, width, data['words_width_min'])) for row in shown]
    return head + '\n' + '\n'.join(blocks), ''


def help_words(root=ROOT, width=None):
    return help_report(root, width)[0]


def detached_program():
    """The program of a detached start: on Windows the pythonw.exe beside this python.exe (no console, like the icon); elsewhere this Python. '' when the Windows one is not there (said, nothing guessed)."""
    if not WINDOWS:
        return sys.executable
    program = Path(sys.executable).with_name('pythonw.exe')
    return str(program) if program.is_file() else ''


def detach(words, root=ROOT, entry=ENTRY, through=()):
    """--detached: the SAME entry point starts in ITS OWN process (ONE new process, started by this switch only), with no console and no input, and this console gets its prompt back at once. A failure there shows
    crashlog's error window. Returns the exit code: 0 once the process is started, 2 when it could not be (said in words). Z 2.20.25.146 (Luis): it starts in the folder the console is in (the caller's), so a new-project
    panel offers THAT folder, like a start in the console does."""
    if not Path(entry).is_file():
        print(f'zmain: the entry point {entry} is missing, nothing was started.')
        return 2
    program = detached_program()
    if not program:
        print(f'zmain: {Path(sys.executable).with_name("pythonw.exe")} is missing, so nothing was started detached. Run Setup, or start without --detached.')
        return 2
    flags = {'creationflags': 0x00000008 | 0x00000200} if WINDOWS else {'start_new_session': True}          # DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP: it outlives this console
    try:
        subprocess.Popen([program, *through, str(entry)] + list(words), cwd=os.getcwd(), stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, close_fds=True, env=dict(os.environ, **{DETACHED_MARK: '1'}), **flags)
    except OSError as error:
        print(f'zmain: the detached start failed ({error}), nothing was started.')
        return 2
    print(f'{version_words(root)} started on its own (detached).')
    return 0


def method_name(switch):
    """--heat_map is the method switch_heat_map."""
    return 'switch_' + switch.lstrip('-').replace('-', '_')


class ZygoteCli:
    """The base class: the inherited switches, the project's own switch methods, then the project's program."""

    def __init__(self, root=ROOT, entry=ENTRY):
        self.root = Path(root)
        self.entry = Path(entry)

    def switch_handout(self, words):
        """--handout <file> (Z 2.20.25.187, Luis): the handout goes to THIS project's chat. ONE process, started by this typed command: the installed Zygote (ZYGOTE_LOCATION) opens the project, or tells the window that has it."""
        if len(words) != 1 or not Path(words[0]).is_file():
            print('zmain: --handout needs one file that is there, so nothing was sent.')
            return 2
        home = os.environ.get('ZYGOTE_LOCATION', '').strip()
        main_file = Path(home) / 'app' / 'main.py'
        if not home or not main_file.is_file():
            print('zmain: ZYGOTE_LOCATION does not name the installed Zygote, so nothing was sent. Run Setup of the Zygote install once.')
            return 2
        program = detached_program()
        if not program:
            print('zmain: pythonw.exe is missing, so nothing was sent. Run Setup.')
            return 2
        flags = {'creationflags': 0x00000008 | 0x00000200} if WINDOWS else {'start_new_session': True}
        subprocess.Popen([program, str(main_file), '--project', str(self.root), '--open', '--handout', str(Path(words[0]).resolve())], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, close_fds=True, **flags)
        print(f'Zygote takes {Path(words[0]).name} to the chat of this project; its Log says how it went.')
        return 0

    def switch_help(self, words):
        text, problem = help_report(self.root)
        print(text)
        return 2 if problem else 0

    def switch_version(self, words):
        text = version_words(self.root)
        print(text)
        return 2 if text.startswith('zmain:') else 0

    def switch_where(self, words):
        """--where (Z 2.20.25.200, Luis): the folder this program is installed in."""
        print(self.root)
        return 0

    def program(self, words):
        """The project's own program, in this process, as if it was started by name (its own exit and its own errors are untouched)."""
        if not self.entry.is_file():
            print(f'zmain: the entry point {self.entry} is missing, nothing was started.')
            return 2
        sys.argv = [str(self.entry)] + list(words)
        sys.path[0] = str(self.entry.parent)
        try:
            runpy.run_path(str(self.entry), run_name='__main__')
        except ModuleNotFoundError as error:                  # Z 2.20.25.181 (Luis): a borrowing project is offered its own environment
            code = self.missing_package(error, words)
            if code is None:
                raise
            return code
        return 0

    def missing_package(self, error, words):
        """The exit code after the person said yes to an own environment; None: the error stands (not a borrowing project, not a package, or a no)."""
        offer = zygote_env.EnvOffer(self.root, self.entry)
        missing = (error.name or '').split('.')[0]
        if is_deployed(self.root) or not offer.concerns(missing):
            return None
        traceback.print_exc()
        return offer.offer(missing, words)

    def run(self, words):
        """Returns the exit code."""
        words = list(words)
        if not_moved(self.root):
            return self.program(words)
        if words and words[0] in ('--help', '-h'):
            return self.switch_help(words[1:])
        if BANNER in words:
            if not os.environ.get(LAUNCHED):
                print(banner_words(self.root, self.entry, words))
            words = [one for one in words if one != BANNER]
            if not words:
                return 0
        words = one_word(words)
        if DETACHED in words:
            return detach([one for one in words if one != DETACHED], self.root, self.entry, through=(str(HERE / 'zygote_cli.py'),))
        if words and words[0].startswith('--'):
            own = getattr(self, method_name(words[0]), None)
            if own is not None:
                code = own(words[1:])
                if code is not None:                  # None: the method leaves the words to the program
                    return code
        return self.program(words)


def project_class(root):
    """(the class to run, '') : the project's CliProject from app/CLI/cli_project.py, or the base class when the project has no such file. (None, the sentence) when the file is there but has no such class."""
    path = Path(root).joinpath(*PROJECT_FILE)
    if not path.is_file():
        return ZygoteCli, ''
    spec = importlib.util.spec_from_file_location('cli_project', path)
    module = importlib.util.module_from_spec(spec)
    sys.modules['cli_project'] = module
    spec.loader.exec_module(module)
    found = getattr(module, PROJECT_CLASS, None)
    if not isinstance(found, type) or not issubclass(found, ZygoteCli):
        return None, f'zmain: {path} has no class {PROJECT_CLASS} built on ZygoteCli, so nothing was started.'
    return found, ''


def main(argv):
    """argv: the entry point, then the words typed."""
    if not argv:
        print('zmain: no entry point was given, nothing was started.')
        return 2
    found, problem = project_class(ROOT)
    if problem:
        print(problem)
        return 2
    return found(ROOT, argv[0]).run(argv[1:])


if __name__ == '__main__':
    sys.modules.setdefault('zygote_cli', sys.modules['__main__'])      # cli_project.py imports zygote_cli: the same module, the same base class
    sys.exit(main(sys.argv[1:]))
