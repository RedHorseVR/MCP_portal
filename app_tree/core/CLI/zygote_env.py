"""zygote_env.py: THE BORROWED ENVIRONMENT of a project (Z 2.20.25.181, Luis). A core update writes this file again, so it is never edited in a project. Standard library only (tkinter only when there is no console to ask on).
A project whose app_tree/requirements.txt is there and lists NOTHING has no environment of its own: it runs with Zygote's own environment. When the program stops because a package is missing there, the person is
asked (yes or no): the needed packages are written into requirements.txt, the project's own environment (app_tree/env) is built from it, the launcher is written again, and the program is offered to start again inside it.
NOTHING is written, built or started without a yes. A requirements list that holds anything is never overwritten.
SUBPROCESSES (declared): after a yes, at most ensurepip and ONE pip install (projectenv); after a second yes, ONE start of the program."""
import ast
import importlib.metadata
import os
import subprocess
import sys
from pathlib import Path

REQUIREMENTS = ('app_tree', 'requirements.txt')
ENV = ('app_tree', 'env')
SKIPPED_FOLDERS = ('env', '.venv', 'venv', '__pycache__', 'site-packages')
STAMP = '# No packages of its own: this project runs with Zygote\'s environment until it needs one.\n'


def requirements_path(root):
    return Path(root).joinpath(*REQUIREMENTS)


def listed(path):
    """The lines of a requirements file that name something (comments and empty lines do not)."""
    text = Path(path).read_text(encoding='utf-8-sig', errors='replace')
    return [line for line in (one.split('#', 1)[0].strip() for one in text.splitlines()) if line]


def blank_list(root):
    """True when the requirements file is there and lists nothing: the project borrows Zygote's environment. A missing file is not a blank one (Setup stamps it first)."""
    path = requirements_path(root)
    return path.is_file() and not listed(path)


def stamp(root):
    """Setup: a blank requirements file where there is none. A file that is there is left exactly as it is. Returns True when it was written."""
    path = requirements_path(root)
    if path.exists():
        return False
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(STAMP, encoding='utf-8')
    return True


def own_names(folder):
    """The names a program of this folder can import from itself: its .py files and the folders that hold them."""
    names = set()
    for path in Path(folder).rglob('*.py'):
        parts = path.relative_to(folder).parts
        if any(part in SKIPPED_FOLDERS for part in parts):
            continue
        names.update(parts[:-1])
        names.add(path.stem)
    return names


def imported_names(folder):
    """The top names every .py file of the folder imports (read as text, nothing is run). A file that cannot be parsed is returned in the second list."""
    names, unread = set(), []
    for path in sorted(Path(folder).rglob('*.py')):
        if any(part in SKIPPED_FOLDERS for part in path.relative_to(folder).parts):
            continue
        try:
            tree = ast.parse(path.read_bytes())
        except (SyntaxError, ValueError, OSError):
            unread.append(path.name)
            continue
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                names.update(alias.name.split('.')[0] for alias in node.names)
            elif isinstance(node, ast.ImportFrom) and not node.level and node.module:
                names.add(node.module.split('.')[0])
    return names, unread


def borrowed_lines(folder, missing):
    """(the requirement lines for what the program imports and THIS environment has, with the exact versions; the imported names this environment does not have, the missing one aside)."""
    names, unread = imported_names(folder)
    names -= set(sys.stdlib_module_names) | own_names(folder) | {missing, 'zygote_cli', 'zygote_env'}
    providers = importlib.metadata.packages_distributions()
    lines, absent = {}, []
    for name in sorted(names):
        found = providers.get(name)
        if not found:
            absent.append(name)
            continue
        for distribution in found:
            lines[distribution.lower()] = f'{distribution}=={importlib.metadata.version(distribution)}'
    return [lines[key] for key in sorted(lines)], absent + [f'{one} (file not readable)' for one in unread]


class ConsoleAsk:
    """The questions on the prompt (the command line, the Console tab)."""

    def text(self, question, default):
        word = input(f'{question} [{default}]: ').strip()
        return word or default

    def yes(self, question):
        return input(f'{question} (yes/no): ').strip().lower() in ('y', 'yes')

    def say(self, words):
        print(words)


class WindowAsk:
    """The same questions as small windows, for a start with no console."""

    def __init__(self):
        import tkinter
        self.window = tkinter.Tk()
        self.window.withdraw()

    def text(self, question, default):
        from tkinter import simpledialog
        word = simpledialog.askstring('Zygote', question, initialvalue=default, parent=self.window)
        return (word or '').strip()

    def yes(self, question):
        from tkinter import messagebox
        return bool(messagebox.askyesno('Zygote', question, parent=self.window))

    def say(self, words):
        from tkinter import messagebox
        messagebox.showinfo('Zygote', words, parent=self.window)


def asker():
    """The prompt when there is one to answer on; otherwise windows."""
    if sys.stdin is not None and sys.stdout is not None and sys.stdin.isatty():
        return ConsoleAsk()
    return WindowAsk()


def zygote_app():
    """The app folder of the Zygote whose Python runs this: ZYGOTE_LOCATION."""
    location = os.environ.get('ZYGOTE_LOCATION')
    app = Path(location) / 'app' if location else None
    if app is None or not (app / 'projectenv.py').is_file():
        raise RuntimeError(f'ZYGOTE_LOCATION ({location}) has no app/projectenv.py, so the environment cannot be built. Run Zygote\'s Setup.')
    return app


class EnvOffer:
    """The offer of a private environment to a project that borrows Zygote's and missed a package."""

    def __init__(self, root, entry, ask=None):
        self.root = Path(root)
        self.entry = Path(entry)
        self.ask = ask

    def concerns(self, missing):
        """True when this missing name is a package (not the standard library, not the program's own file) and the project borrows."""
        return bool(missing) and blank_list(self.root) and missing not in sys.stdlib_module_names and missing not in own_names(self.entry.parent)

    def build(self, ask):
        """The project's environment from its requirements (with no console, in Zygote's own small build window). Returns its python. Raises when it could not be built."""
        sys.path.insert(0, str(zygote_app()))
        import projectenv
        one = projectenv.ProjectEnv(self.root)
        work = projectenv.ProjectEnvBuild(one)
        if isinstance(ask, WindowAsk):
            import bootstrap
            bootstrap.StatusWindow(work).show()
        else:
            work.run()
        if work.error is not None:
            raise RuntimeError(str(work.error))
        return one.python()

    def write_launcher(self):
        """The launcher is written again so it names the project's own Python. Returns the sentence."""
        sys.path.insert(0, str(zygote_app()))
        try:
            from functional import os_launcher
            return os_launcher.write_launchers(self.root)
        except Exception as error:                        # the environment is built; a launcher that could not be written is said, with what to do
            return f'The launcher was not written ({error}). Run Setup.'

    def start_again(self, python, words):
        """ONE new start of the program with the project's own Python (no console stays no console). Returns its exit code."""
        program = Path(python)
        if Path(sys.executable).stem.lower() == 'pythonw':
            program = program.with_name('pythonw.exe')
        return subprocess.call([str(program), str(Path(__file__).with_name('zygote_cli.py')), str(self.entry)] + list(words))

    def offer(self, missing, words):
        """Returns the exit code after a yes, or None when the person said no (the program's own error then stands)."""
        ask = self.ask or asker()
        lines, absent = borrowed_lines(self.entry.parent, missing)
        package = ask.text(f'Zygote\'s environment does not have "{missing}".\nName of the package to install for it', missing)
        if not package:
            return None
        lines = lines + [package]
        note = f'\nAlso imported but in neither list (not added): {", ".join(absent)}' if absent else ''
        if not ask.yes(f'This environment is not sufficient for {self.root.name}. Set up its own, with these packages in app_tree/requirements.txt?\n  ' + '\n  '.join(lines) + note + '\n'):
            return None
        if not blank_list(self.root):
            ask.say('app_tree/requirements.txt is no longer blank: it was left as it is. Run Setup.')
            return None
        path = requirements_path(self.root)
        before = path.read_bytes()
        path.write_text(''.join(line + '\n' for line in lines), encoding='utf-8')
        print(f'Building the environment of {self.root.name}. This can take a few minutes.')
        try:
            python = self.build(ask)
        except Exception as error:
            path.write_bytes(before)                      # not built: the project goes on borrowing, and the person is told why
            ask.say(f'The environment was NOT built, so requirements.txt is as it was. {error}')
            return 1
        said = self.write_launcher()
        print(said)
        if ask.yes(f'The environment of {self.root.name} is built. Start the program again now?'):
            return self.start_again(python, words)
        return 0
