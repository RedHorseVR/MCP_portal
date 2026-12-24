"""The MCP tunnel (Z 2.19.126.62): ONE cloudflared process that gives the bridge an https address a chatbot can reach.

Approved by Luis (2026-12-08): one process, started only by the MCP button going in, ended only by the button going out, the red X or the window closing. No timer, no
watchdog, no restart: when the program ends by itself or cannot start, Zygote says so and waits. It is a QProcess (events, no thread, no polling). Nothing is started when the
program is not found; the address is read from the program's own words when it prints one."""
import re

from PySide6.QtCore import QObject, QProcess, Signal

from parts import fetch


class McpTunnel(QObject):
    address = Signal(str)          # the https address, once the program says it
    ready = Signal(str)            # the same address, once the program says its connection is registered
    problem = Signal(str)          # a plain sentence: not found, could not start, ended
    stopped = Signal()             # every program that stop() ended is really gone

    AGAIN = 'press MCP out and in again to try once more'
    REGISTERED = 'Registered tunnel connection'       # cloudflared's own words once its link to Cloudflare is made: only then can the address answer

    def __init__(self, program, pattern, parent=None, again=AGAIN):
        super().__init__(parent)
        self.again = again                                  # Z 2.20.25.64: what the person does to try once more (the MCP Portal says its own words)
        self.program = program
        self.pattern = re.compile(pattern)
        self.process = None
        self.ending = []                                   # told to end, not gone yet
        self.url = ''
        self.registered = False
        self.stopping = False
        self.output = ''                                  # Z 2.19.126.84: the program's own words (the newest part), so an end says WHY in its own words

    def found(self):
        """The full path of the portal's own copy, in this project's bin folder; None when it is not there. One on the PATH is never used (Luis, Dec 24)."""
        return fetch.installed(self.program)

    def arguments(self, port):
        """cloudflared in its quick-tunnel mode: no account, no file. The host header is made local so the bridge's own this-computer-only check stays as it is."""
        return ['tunnel', '--no-autoupdate', '--url', f'http://127.0.0.1:{port}', '--http-host-header', f'127.0.0.1:{port}']

    def start(self, port):
        """Starts the one process. Returns False (and says why through `problem`) when it cannot."""
        self.stopping, self.output, self.url, self.registered = False, '', '', False       # Z 2.20.25.65: a tunnel that was stopped can be started again (the portal's Reset tunnel button)
        try:
            path = self.found()
        except RuntimeError as error:                                 # Z 2.20.25.104 (Luis): a project that does not know where Zygote is installed says so (never a copy of its own)
            self.problem.emit(str(error))
            return False
        if path is None:
            self.problem.emit(f'The tunnel program "{self.program}" is not in app_tree/tools/bin of this project. The bridge works on this computer only until it is.')
            return False
        self.process = QProcess(self)
        self.process.setProcessChannelMode(QProcess.MergedChannels)
        self.process.readyRead.connect(self.read)
        self.process.errorOccurred.connect(self.failed)
        self.process.finished.connect(self.ended)
        self.process.start(path, self.arguments(port))
        return True

    def read(self):
        if self.process is None:
            return
        text = bytes(self.process.readAll()).decode('utf-8', errors='replace')
        self.output = (self.output + text)[-3000:]
        if not self.url:
            found = self.pattern.search(text)
            if found:
                self.url = found.group(0)
                self.address.emit(self.url)
        if self.url and not self.registered and self.REGISTERED in self.output:
            self.registered = True
            self.ready.emit(self.url)

    def failed(self, _error):
        if not self.stopping and self.process is not None:
            self.problem.emit(f'The tunnel program could not run: {self.process.errorString()}. The bridge works on this computer only.')

    def ended(self, code, _status):
        if not self.stopping:
            self.url = ''
            lines = [line.strip() for line in self.output.replace('\r', '').split('\n') if line.strip()][-6:]
            said = ('\nThe program said:\n' + '\n'.join(lines)) if lines else '\nThe program printed nothing.'
            self.problem.emit(f'The tunnel ended by itself (exit code {code}). Nothing is restarted: {self.again}.{said}')

    def is_running(self):
        return self.process is not None and self.process.state() != QProcess.NotRunning

    def stop(self):
        """Ends the process (asks, then insists after three seconds). Safe to call when nothing runs."""
        self.stopping = True
        if self.process is None:
            return
        process, self.process = self.process, None
        for signal, slot in ((process.readyRead, self.read), (process.errorOccurred, self.failed), (process.finished, self.ended)):
            signal.disconnect(slot)                              # Z 2.20.25.65: the ended process says nothing more (a new one may already run in its place)
        if process.state() != QProcess.NotRunning:
            self.ending.append(process)                          # the window's thread never blocks: `stopped` says when it is gone
            process.finished.connect(self.gone)
            process.errorOccurred.connect(self.gone)             # a program that never started sends no "finished"
            process.kill()
        else:
            process.deleteLater()
        self.url = ''

    def gone(self, *_):
        done = [one for one in self.ending if one.state() == QProcess.NotRunning]
        for one in done:
            self.ending.remove(one)
            one.deleteLater()
        if done and not self.ending:
            self.stopped.emit()

    def is_ending(self):
        return bool(self.ending)
