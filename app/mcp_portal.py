"""MCP Portal: the MCP bridge as its OWN program and its own project. It owns the bridge server, the tunnel, the tokens, its settings (data/mcp.json) and a small browser for setting up the connector.
Zygote windows attach to it. Started only by a press of Run (or RUN_PORTAL.bat), ended only by its own close; it never restarts or updates itself. Several may run at once, one per Run press, each on its own port.
One per chatbot: a second start for the same chatbot hands over to the running one and ends.
Command line (named flags): --project <folder> is the Zygote project that started it: its name is what Copy name copies and its Main chatbot is the default (without the flag: this project's own Main).
--chatbot <word> (claude, chatgpt, ...) is the chatbot this portal serves; it wins over the kept pick."""
import datetime
import sys
import traceback
from pathlib import Path

from PySide6.QtCore import QObject, Qt, Signal
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import (QApplication, QComboBox, QHBoxLayout, QInputDialog, QLabel, QLineEdit, QMainWindow, QMessageBox, QPlainTextEdit, QPushButton, QSpinBox, QSplitter,
                               QVBoxLayout, QWidget)

from parts import crash, fetch, front, location, ports, settings, theme, zygote_link
from parts.browser import BrowserPane
from parts.owner import RoutingOwner
from parts.router import McpRouter
from parts.server import McpError, McpServer
from parts.session import McpSession
from parts.tunnel import McpTunnel
from portal_log import RunLog

STATE_WAITING = 'MCP server: waiting (the tunnel is up, the chat has not called yet)'
STATE_NOT_CONNECTED = 'MCP server: not connected (no tunnel address)'
STATE_CONNECTED = 'MCP server: connected'
PROJECT_NAME = 'MCP Portal'                                    # what a Zygote window's green button says started the bridge
LOG_LINES = 3000                                               # the window keeps this many lines (the files keep the whole run)
LOOK = ('QWidget { background: #c0c0c0; color: #000000; } QPlainTextEdit, QLineEdit, QSpinBox, QComboBox { background: #f2f2f2; color: #000000; } '
        + theme.BUTTON_RULES)                                # silver with black text, Zygote's 3D buttons
AGAIN_WORDS = 'press Reset server address to try once more'
NO_PROJECT = 'none given'
PROJECT_FLAG = '--project'
CHATBOT_FLAG = '--chatbot'
ADDRESS_WORDS = 'Copy server address'
NEW_ADDRESS_WORDS = 'Copy and paste server address'                      # the lit button: a new address waits to be pasted into the chat's connector
NEW_ADDRESS_LOOK = 'QPushButton { background: #1e8e3e; color: #ffffff; font-weight: bold; }'


class PortalNotes(QObject):
    """What the server's threads say, carried to the window's thread (a queued signal): the portal never touches its window from another thread."""
    line = Signal(str)
    forward = Signal()                                       # someone reached this portal: the window comes forward


class PortalOwner(RoutingOwner):
    """The owner the server talks to. It has no project of its own: every call goes to the attached window that holds the project name in the call."""

    def __init__(self, notes, version):
        self.notes = notes
        self.started = datetime.datetime.now().strftime('%Y-%m-%d %H:%M')
        self.running = version
        self.chatbot = ''                                        # the chatbot this portal serves: the window sets it
        self.tunnel_up = False                                  # the window sets it: the tunnel has its address
        self.contact = False                                    # a request came through the tunnel: the chat reached this server
        self.setup_routing(McpSession(), None)

    def version(self):
        return self.running                                     # the version this portal was started with, kept for its whole run

    def state(self):
        """Z 2.20.25.65 (Luis): exactly one of three, in his words. No tunnel address = not connected; an address and no request through it yet = waiting; a request came through = connected."""
        if not self.tunnel_up:
            return STATE_NOT_CONNECTED
        return STATE_CONNECTED if self.contact else STATE_WAITING

    def state_words(self):
        return f'{self.state()}. '

    def contacted(self):
        if not self.contact:
            self.contact = True
            self.note(f'The chat reached this server through the tunnel: {STATE_CONNECTED}.')

    def payload(self):
        """The answer to a Zygote window's check of the port (never the token). `portal` says who answers."""
        return {'zygote': True, 'portal': True, 'project': PROJECT_NAME, 'started': self.started, 'version': self.running, 'state': self.state(), 'chatbot': self.chatbot}

    def introduce(self, data):
        """POST /zygote/introduce: who is calling and for which chatbot. The answer: state, company, raised (the window was told to come forward). The token and the login store in the call are not used or kept."""
        if not isinstance(data, dict) or not isinstance(data.get('company'), str) or not data['company']:
            raise ValueError('The introduction names no company.')
        own = zygote_link.company_word(self.chatbot)
        caller = data.get('caller') if isinstance(data.get('caller'), dict) else {}
        who = str(caller.get('project') or 'a second start')
        same = data['company'] == own
        if same:
            self.note(f'{who} reached this portal for {self.chatbot}: coming forward.')
            self.notes.forward.emit()
        else:
            self.note(f'{who} asked for "{data["company"]}", and this portal serves {self.chatbot}: not brought forward.')
        return {'state': self.state(), 'company': own, 'raised': same}

    def note(self, text):
        self.notes.line.emit(text)

    @staticmethod
    def summary(arguments):
        """What a call is about, in a few words: the command and its file, a path or a name."""
        parts = [str(arguments[key]) for key in ('name', 'file', 'path') if arguments.get(key)]
        return ' '.join(parts)[:120]

    def note_routed(self, remote, name, arguments):
        self.note(f'{remote.project} runs {name} {self.summary(arguments)}'.rstrip())

    def routed(self, remote, name, arguments):
        text, failed = super().routed(remote, name, arguments)
        if failed:
            self.note(f'{remote.project}: {name} FAILED: {text[:160]}')
        return text, failed


def portal_icon():
    """The portal's own icon. One that cannot be loaded is written in the error log, never silent."""
    icon = QIcon(str(settings.ICON_FILE))
    if icon.isNull():
        crash.write(f'MCP Portal: the portal icon {settings.ICON_FILE} could not be loaded.')
    return icon


class PortalWindow(QMainWindow):
    """The gray window: on the left the states, the buttons, the connector address and the traffic log; on the right the chatbot's site."""

    def __init__(self, owner, notes, config, project=None, log_folder=None, browser=None, chatbot=None):
        super().__init__()
        self.closing = False
        self.owner, self.config, self.project = owner, config, project
        self.log_folder = Path(log_folder or settings.LOG_DIR)
        self.run_log, self.pending = None, []                              # the run's file is opened once the port is ours (its name carries the port)
        self.texts = {'name': Path(project).name if project else settings.name(), 'email': ''}
        self.pages = config['connectors']
        self.picked = zygote_link.company_name(chatbot) if chatbot else None    # named by --chatbot, else picked by hand in this run
        self.unknown_chatbot = chatbot if chatbot and self.picked is None else None
        self.lit = False                                                    # Copy server address is lit: a new address waits to be pasted
        self.setWindowTitle(f'{PROJECT_NAME} {owner.version()}')
        self.setWindowIcon(portal_icon())
        self.setStyleSheet(LOOK)
        self.server = McpServer(config['host'], config['port'], owner)
        self.tunnel = McpTunnel(config['tunnel']['program'], config['tunnel']['address_pattern'], self, again=AGAIN_WORDS)
        self.browser = browser if browser is not None else BrowserPane(self)
        self.tunnel.address.connect(self.tunnel_address)
        self.tunnel.problem.connect(self.tunnel_problem)
        notes.line.connect(self.add_line, Qt.QueuedConnection)
        notes.forward.connect(self.come_forward, Qt.QueuedConnection)
        self.server_line, self.tunnel_line, self.windows_line = QLabel(), QLabel(), QLabel()
        self.address = QLineEdit()
        self.address.setReadOnly(True)
        self.address.setPlaceholderText('the connector address appears here when the tunnel has it')
        self.log = QPlainTextEdit()
        self.log.setReadOnly(True)
        self.log.setMaximumBlockCount(LOG_LINES)
        self.state_line = QLabel()
        self.copy_next = False                                              # Reset or Switch port was pressed: the next address goes to the clipboard
        # Z 2.20.25.67 (Luis): the one row of four buttons, in this order (the three copy buttons of the MCP controls and the reset)
        self.copy_address_button = QPushButton(ADDRESS_WORDS)
        self.copy_address_button.clicked.connect(lambda: self.copy('address'))
        self.reset_button = QPushButton('Reset server address')
        self.reset_button.setToolTip('Ends the tunnel and starts a new one; the new address is put on the clipboard when it arrives. The token does not change.')
        self.reset_button.clicked.connect(self.reset_tunnel)
        self.copy_name_button = QPushButton('Copy name')
        self.copy_name_button.clicked.connect(lambda: self.copy('name'))
        self.copy_email_button = QPushButton('Copy e-mail')
        self.copy_email_button.clicked.connect(lambda: self.copy('email'))
        self.copy_buttons = {'address': self.copy_address_button, 'name': self.copy_name_button, 'email': self.copy_email_button}
        self.name_line = QLabel()
        self.email_line = QLabel()
        for label in (self.name_line, self.email_line):
            label.setTextInteractionFlags(Qt.TextSelectableByMouse)
        self.open_button = QPushButton('Open connection page')                 # the connectors page of the chatbot picked, in the browser at the right
        self.open_button.clicked.connect(self.open_page)
        self.company_box = QComboBox()
        self.company_box.addItems(list(zygote_link.chatbots()))
        self.company_box.setCurrentText(self.first_company())
        self.company_box.setStyleSheet('font-size: 18px; font-weight: bold;')
        self.company_box.activated.connect(self.pick_company)
        self.steps_line = QLabel()
        self.steps_line.setWordWrap(True)
        self.port_box = QSpinBox()
        self.port_box.setRange(*settings.PORTS)
        self.port_box.setValue(config['port'])
        self.port_button = QPushButton('Switch port')
        self.port_button.clicked.connect(self.switch_port)
        self.port_line = QLabel()
        self.location_button = QPushButton('Set portal location')
        self.location_button.setToolTip(f'Writes {location.NAME} = this portal\'s folder, so other projects find it.')
        self.location_button.clicked.connect(self.set_location)
        self.location_line = QLabel()
        self.location_line.setWordWrap(True)
        self.email_button = QPushButton('Change e-mail')
        self.email_button.clicked.connect(self.change_email)
        self.stop_button = QPushButton('Stop MCP Portal')                   # Z 2.20.25.67 (Luis): no guard; it closes at once
        self.stop_button.clicked.connect(self.close)
        self.copy_log_button = QPushButton('Copy log')                      # Z 2.20.25.69 (Luis): beside Stop MCP Portal: the whole log of this run to the clipboard (the run's file, not only what the window still shows)
        self.copy_log_button.setToolTip('Puts the whole log of this run on the clipboard.')
        self.copy_log_button.clicked.connect(self.copy_log)
        self.clear_log_button = QPushButton('Clear log')                    # Z 2.20.25.69 (Luis): gets rid of the noise in the window; the run's file keeps every line
        self.clear_log_button.setToolTip('Empties the traffic list in this window. The log file of the run keeps every line.')
        self.clear_log_button.clicked.connect(self.log.clear)
        bottom = QWidget()
        bottoms = QHBoxLayout(bottom)
        bottoms.setContentsMargins(0, 0, 0, 0)
        for button in (self.copy_log_button, self.clear_log_button, self.stop_button):
            bottoms.addWidget(button)
        row = QWidget()
        buttons = QHBoxLayout(row)
        buttons.setContentsMargins(0, 0, 0, 0)
        for button in (self.copy_address_button, self.reset_button, self.copy_name_button, self.copy_email_button):
            buttons.addWidget(button)
        connect = QWidget()
        connecting = QHBoxLayout(connect)
        connecting.setContentsMargins(0, 0, 0, 0)
        connecting.addWidget(self.open_button)
        connecting.addWidget(self.company_box, 1)
        port_row, email_row, location_row = QWidget(), QWidget(), QWidget()
        for holder, widgets in ((port_row, (QLabel('Port:'), self.port_box, self.port_button, self.port_line)), (email_row, (self.email_line, self.email_button)),
                                (location_row, (self.location_line, self.location_button))):
            line = QHBoxLayout(holder)
            line.setContentsMargins(0, 0, 0, 0)
            for widget in widgets:
                line.addWidget(widget, 1 if widget in (self.port_line, self.email_line, self.location_line) else 0)
        body = QWidget()
        layout = QVBoxLayout(body)
        for widget in (QLabel(f'{PROJECT_NAME} {owner.version()}, started {owner.started}'), self.state_line, self.server_line, port_row, self.tunnel_line, row, QLabel('Connector address (paste it into the chat\'s connector once):'), self.address,
                       self.name_line, email_row, connect, self.steps_line, location_row, self.windows_line, QLabel('Traffic:'), self.log, bottom):
            layout.addWidget(widget)
        split = QSplitter()
        split.addWidget(body)
        split.addWidget(self.browser)
        split.setStretchFactor(1, 1)
        split.setSizes([620, 700])
        self.setCentralWidget(split)
        self.resize(1320, 860)
        self.show_company()
        self.show_state()

    def first_company(self):
        """The one picked by hand (in this run, else the last pick kept for this port); else the Main chatbot of the Zygote project (the --project one, else this one); else Claude."""
        names = list(zygote_link.chatbots())
        main_chat = zygote_link.project_chatbot(self.project or settings.ROOT)        # no .zygote records (deployed): None
        kept = settings.prefs().get('chatbot', {}).get(str(self.server.port))
        return next((one for one in (self.picked, kept, main_chat, 'Claude') if one in names), names[0])

    # ---- the chatbot ------------------------------------------------------------------------------------------------------------
    def company(self):
        return self.company_box.currentText()

    def show_company(self):
        """The steps of the chatbot picked."""
        self.owner.chatbot = self.company()
        page = self.pages.get(self.company())
        self.open_button.setEnabled(page is not None and self.server.is_running())
        self.steps_line.setText('\n'.join(f'{number}. {line}' for number, line in enumerate(page['steps'], 1)) if page else f'No connection steps are written for {self.company()} (data/mcp.json).')

    def pick_company(self, _index=None):
        self.picked = self.company()
        self.show_company()
        if self.server.is_running():
            settings.save_chatbot(self.server.port, self.picked)             # not while the port is another portal's: its choice stays
            self.browser.show_company(self.server.port, self.company(), zygote_link.chatbots()[self.company()])
            self.tell_twin()

    # ---- e-mail and location ------------------------------------------------------------------------------------------------------
    def current_email(self):
        """(the address, where it is from): Zygote's wins; else the one typed here."""
        found = zygote_link.email()
        if found:
            return found, 'from Zygote'
        typed = str(settings.prefs().get('email', '') or '')
        return typed, 'typed here' if typed else ''

    def ask_email(self):
        """The pop-up. Returns what was typed, stored in the portal; '' when cancelled."""
        text, ok = QInputDialog.getText(self, 'MCP Portal', 'Type the e-mail you sign in with:', text=str(settings.prefs().get('email', '') or ''))
        text = text.strip()
        if ok and text:
            settings.save_email(text)
            self.say('The e-mail was stored in the portal.')
            return text
        return ''

    def change_email(self):
        if zygote_link.email():
            QMessageBox.information(self, 'MCP Portal', 'Zygote has an e-mail, and it is the one used. Change it in Zygote.')
            return
        self.ask_email()
        self.show_state()

    def ready_email(self):
        """The sign-in e-mail onto the clipboard, ready to paste. Not while a new server address waits there."""
        if self.lit or self.copy_next:
            return
        text = self.current_email()[0]
        if text:
            QApplication.clipboard().setText(text)
            self.say('The sign-in e-mail is on the clipboard.')

    def light(self, on):
        """Copy server address lights after Reset or Switch port, until the chat reaches the new address."""
        self.lit = on
        self.copy_address_button.setText(NEW_ADDRESS_WORDS if on else ADDRESS_WORDS)
        self.copy_address_button.setStyleSheet(NEW_ADDRESS_LOOK if on else '')

    def set_location(self):
        self.say(location.write(settings.ROOT))
        self.show_state()

    def default_location(self):
        """At start: the variable is written only when it is not set or points at no portal; a working one is left alone."""
        found = location.stored()
        if location.holds_portal(found):
            self.say(f'{location.NAME} is {found}.')
        else:
            self.say(location.write(settings.ROOT))

    def check_zygote(self):
        if zygote_link.install() is None:
            words = f'You must install Zygote to use this.\nGet it at {zygote_link.DOWNLOAD} and run its Setup.'
            self.say(words.replace('\n', ' '))
            QMessageBox.warning(self, PROJECT_NAME, words)

    # ---- the states -----------------------------------------------------------------------------------------------------------------
    def show_state(self):
        running = self.server.is_running()
        if self.lit and self.owner.contact:
            self.light(False)                                               # the chat reached the new address: it was pasted
        self.server_line.setText(f'Server: {"running" if running else "NOT running"} on {self.server.host}:{self.server.port}')
        self.port_line.setText(f'{self.server.port}: in use by this portal' if running else f'{self.server.port}: {ports.check(self.server.host, self.server.port)[1]}')
        self.state_line.setText(self.owner.state())
        self.windows_line.setText('Attached projects: ' + (', '.join(self.owner.router.names()) or 'none yet'))
        self.name_line.setText('Name: ' + self.texts['name'])
        self.texts['email'], source = self.current_email()
        self.email_line.setText('E-mail: ' + (f'{self.texts["email"]} ({source})' if source else 'none yet (Copy e-mail asks for it)'))
        found = location.stored()
        self.location_line.setText(f'Portal location: {found or "not set"}')
        for key, button in self.copy_buttons.items():
            button.setEnabled(key == 'email' or bool(self.text_of(key)))     # e-mail always: it asks when there is none

    def text_of(self, key):
        return self.address.text() if key == 'address' else self.texts[key]

    def copy(self, key):
        if key == 'email':
            text = self.current_email()[0] or self.ask_email()               # read now, asked for when there is none
            self.show_state()
            if not text:
                return
        else:
            text = self.text_of(key)
        QApplication.clipboard().setText(text)

    def copy_log(self):
        """Copy log: this run's whole log file (read now) on the clipboard; if there is none, what the window shows, and the line says which."""
        try:
            if self.run_log is None:
                raise OSError('no run file yet')
            text = self.run_log.current.read_text(encoding='utf-8', errors='replace')
        except OSError as error:
            text = self.log.toPlainText()
            self.say(f'Copy log: the run file could not be read ({error}); the window\'s lines were copied.')
        QApplication.clipboard().setText(text)

    def open_page(self):
        self.ready_email()
        self.show_page()

    def show_page(self):
        """The connection page of the chatbot in the list: by the button, and by itself at Run (the login page when not signed in)."""
        page = self.pages[self.company()]['page']
        self.browser.open(self.server.port, self.company(), page)
        self.say(f'Opened the connection page of {self.company()}: {page}')

    def say(self, text):
        """One line of the traffic log (the window and this run's file). Z 2.20.25.67: once the window is closing the run log is ended, so a line posted before the close (a queued note of a server or tunnel thread)
        is dropped here, in the one place every line goes through; it crashed with 'The portal log was not begun.' before."""
        if self.closing:
            return
        self.log.appendPlainText(f'{datetime.datetime.now():%H:%M:%S}  {text}')
        if self.run_log is None:
            self.pending.append(text)
        else:
            self.run_log.write(text)

    def add_line(self, text):
        self.say(text)
        self.show_state()

    def tunnel_address(self, url):
        self.owner.tunnel_up = True
        self.tunnel_line.setText(f'Tunnel: up at {url}')
        self.address.setText(url + '/mcp')
        self.say(f'The tunnel is up: {url}/mcp')
        if self.copy_next:
            self.copy_next = False
            self.put_on_clipboard(url + '/mcp')
            self.light(True)
        self.show_state()

    def put_on_clipboard(self, text):
        """The new connector address, ready to paste into the chat's connector."""
        QApplication.clipboard().setText(text)
        self.say(f'The new address is on the clipboard: {text}')

    def tunnel_problem(self, text):
        self.owner.tunnel_up = False
        self.copy_next = False
        self.light(False)
        self.tunnel_line.setText('Tunnel: ' + text.splitlines()[0])
        self.say(text)
        self.show_state()

    def reset_tunnel(self):
        """Z 2.20.25.65 (Luis): a PRESS ends the one tunnel process and starts one new one (a new address); when the address comes it goes to the clipboard. Never automatic: nothing calls this but the button.
        The token of every project stays the same (one token per portal run)."""
        self.tunnel.stop()
        self.owner.tunnel_up = False
        self.owner.contact = False
        self.address.clear()
        self.light(False)
        self.copy_next = True
        self.say('Reset tunnel pressed: the old tunnel was ended, a new one is starting.')
        if self.tunnel.found() is None:
            self.copy_next = False
            self.tunnel_line.setText(f'Tunnel: {self.tunnel.program} is not installed (this computer only)')
        elif self.tunnel.start(self.server.port):
            self.tunnel_line.setText('Tunnel: starting…')
        else:
            self.copy_next = False
        self.show_state()

    # ---- start and stop -----------------------------------------------------------------------------------------------------------
    def offer_tunnel(self):
        """The tunnel program is missing: the chat cannot reach this computer without it. Ask, and on Yes fetch it (the same one-file fetch Setup runs). Tests replace this."""
        program = self.tunnel.program
        if QMessageBox.question(self, 'MCP Portal needs the tunnel program', f'{program} is not installed on this computer, so the chat cannot reach the MCP bridge (it would work on this computer only).\n\n'
                                f'Download it now from its release page? One file goes into app_tree\\tools\\bin of this project. Nothing else is installed.') != QMessageBox.Yes:
            self.say(f'{program} was not downloaded; the bridge works on this computer only.')
            return
        try:
            self.say(fetch.fetch())
        except RuntimeError as error:
            self.say(str(error))
            QMessageBox.warning(self, 'MCP Portal', str(error))

    def come_forward(self):
        if not self.closing:
            front.forward(self)

    def hand_over(self):
        """Before anything is started: True when a portal for this chatbot already runs; it is told (and comes forward), and this start ends."""
        base = settings.mcp()['port']
        other = ports.portal_of(self.server.host, base, None, self.company())
        if other is None or self.unknown_chatbot:
            return False
        answer = ports.introduce(self.server.host, other, {'company': zygote_link.company_word(self.company())})
        words = f'An MCP Portal for {self.company()} already runs on port {other}: this start ends.'
        print(words)
        if not answer.get('raised'):
            QMessageBox.warning(self, PROJECT_NAME, f'{words}\nIt did not take the call to come forward: find its window, or close it and start again.')
        return True

    def start(self):
        """At Run: the checks, then the server and the one tunnel process."""
        self.say(f'Program: {Path(__file__).resolve()} on {sys.executable}')
        self.say(f'Project that started it: {self.project or NO_PROJECT}')
        self.check_zygote()
        self.default_location()
        self.copy_next = True                                              # the new address, not the e-mail, is what waits on the clipboard
        self.take_free_port()
        started = self.start_serving()
        if started:
            self.show_page()
            self.tell_twin()
        if self.unknown_chatbot:
            words = f'{CHATBOT_FLAG} {self.unknown_chatbot} names no chatbot Zygote lists. This portal shows {self.company()}: pick the right one in the list.'
            self.say(words)
            QMessageBox.warning(self, PROJECT_NAME, words)
        return started

    def take_free_port(self):
        """At Run: when the configured port is held, the next free one, said out loud, so several portals run side by side (a declared exception to "no fallback", Luis, Dec 23).
        data/mcp.json is not written: it keeps naming the first portal."""
        held = self.server.port
        free = ports.next_free(self.server.host, held, settings.PORTS[1])
        if free is None or free == held:
            return
        self.say(f'Port {held} is {ports.check(self.server.host, held)[1]}: this portal takes port {free}.')
        self.server = McpServer(self.server.host, free, self.owner)
        self.port_box.setValue(free)

    def tell_twin(self):
        """One portal per chatbot: a second one for the same chatbot says so."""
        other = ports.portal_of(self.server.host, settings.mcp()['port'], self.server.port, self.company())
        if other is None:
            return
        words = f'Another MCP Portal, on port {other}, already serves {self.company()}. Pick another chatbot in the list, or close this portal.'
        self.say(words)
        QMessageBox.warning(self, PROJECT_NAME, words)

    def start_serving(self):
        """The server, then the tunnel. A port that is held says so plainly and nothing is started: switch the port."""
        port = self.server.port
        try:
            self.server.start()
        except McpError as error:
            words = f'NOT STARTED: port {port} is {ports.check(self.server.host, port)[1]}. Pick another port and press Switch port.'
            self.say(words)
            crash.write(f'MCP Portal: {words} ({error})')
            self.copy_next = False
            self.tunnel_line.setText('Tunnel: not started')
            self.show_company()
            self.show_state()
            QMessageBox.warning(self, PROJECT_NAME, words)
            return False
        self.run_log = RunLog(self.log_folder, port)                        # only now: a port another portal holds is that portal's log
        self.run_log.begin()
        for line in self.pending:
            self.run_log.write(line)
        self.pending = []
        self.say(f'The server is on: {self.server.url()} (this computer). Tools: {", ".join(one["name"] for one in self.owner.tools())}.')
        if self.tunnel.found() is None:
            self.offer_tunnel()
        if self.tunnel.found() is None:
            self.copy_next = False
            self.tunnel_line.setText(f'Tunnel: {self.tunnel.program} is not installed (this computer only)')
        elif self.tunnel.start(port):
            self.tunnel_line.setText('Tunnel: starting…')
        else:
            self.copy_next = False
        self.company_box.setCurrentText(self.first_company())
        if self.picked:
            settings.save_chatbot(port, self.picked)
        self.show_company()
        self.browser.show_company(port, self.company(), zygote_link.chatbots()[self.company()])
        self.show_state()
        return True

    def stop_serving(self):
        self.tunnel.stop()
        self.server.stop()
        self.owner.router.close()
        self.owner.router = McpRouter(None)
        self.owner.tunnel_up, self.owner.contact = False, False
        self.address.clear()
        self.light(False)
        if self.run_log is not None:
            self.run_log.end()
            self.run_log = None

    def switch_port(self):
        """A press: take the port in the box, if it is free. The number is written into data/mcp.json, the one place every project reads it from."""
        new = self.port_box.value()
        if new == self.server.port and self.server.is_running():
            self.say(f'The portal is already on port {new}.')
            return
        free, words = ports.check(self.server.host, new)
        if not free:
            self.say(f'Port {new} is {words}: not switched.')
            self.port_line.setText(f'{new}: {words}')
            return
        self.say(f'Switch port pressed: {self.server.port} to {new}. Attached windows lose the connection.')
        self.stop_serving()
        self.browser.close_all()                                              # the sign-in profile belongs to the port
        settings.set_port(new)
        self.server = McpServer(self.server.host, new, self.owner)
        self.copy_next = True                                                 # a new port has a new tunnel address: copied when it arrives
        self.start_serving()

    def shut_down(self):
        self.closing = True
        self.stop_serving()
        self.browser.close_all()

    def closeEvent(self, event):
        if not self.closing:
            self.shut_down()                                                # Z 2.20.25.67 (Luis): no guard: the close just closes (the server and the tunnel end with it)
        event.accept()


def hook(kind, error, trace):
    """Never silent (a program that fails says so): the error goes to the portal's error log and into a message box."""
    text = ''.join(traceback.format_exception(kind, error, trace))
    crash.write(f'MCP Portal: {text}')
    QMessageBox.critical(None, PROJECT_NAME, text)


def value_of(arguments, flag):
    """The value after a named flag. Absent = None (RUN.bat gives none)."""
    if flag in arguments and arguments.index(flag) + 1 < len(arguments):
        return arguments[arguments.index(flag) + 1]
    return None


def main():
    sys.excepthook = hook
    app = QApplication(sys.argv)
    app.setWindowIcon(portal_icon())
    notes = PortalNotes()
    owner = PortalOwner(notes, settings.version())
    window = PortalWindow(owner, notes, settings.mcp(), value_of(sys.argv[1:], PROJECT_FLAG), chatbot=value_of(sys.argv[1:], CHATBOT_FLAG))
    if window.hand_over():
        return 0
    window.setAttribute(Qt.WA_ShowWithoutActivating)                      # focus stays with the window whose button was pressed
    window.show()
    window.come_forward()
    window.start()
    return app.exec()


if __name__ == '__main__':
    sys.exit(main())
