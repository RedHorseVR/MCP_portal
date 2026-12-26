"""The one smoke test: the critical files are there, and the portal starts, answers a tool list, switches port and stops. The browser, the tunnel, the pop-ups and the variable are stand-ins."""
import json
import os
import socket
import sqlite3
import sys
import tempfile
import threading
import time
import unittest
import http.client
import urllib.request
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'app'))
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')

from PySide6.QtWidgets import QApplication, QWidget

import mcp_portal
from parts import location, ports, settings, zygote_link

APP = QApplication.instance() or QApplication([])


class StandBrowser(QWidget):
    def __init__(self):
        super().__init__()
        self.seen = []

    def show_company(self, port, company, home):
        self.seen.append((port, company, home))

    def open(self, port, company, address):
        self.seen.append((port, company, address))

    def close_all(self):
        pass


def free_port():
    with socket.socket() as one:
        one.bind(('127.0.0.1', 0))
        return one.getsockname()[1]


def ask(url, method):
    body = json.dumps({'jsonrpc': '2.0', 'id': 1, 'method': method}).encode()
    with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(urllib.request.Request(url, body), timeout=5) as reply:
        return json.load(reply)['result']


def attach(port, window_id, project):
    connection = http.client.HTTPConnection('127.0.0.1', port, timeout=5)
    connection.request('POST', f'/zygote/attach?window={window_id}&project={project}', body=b'')
    return connection.getresponse()


def settle(window):
    """Wait for the look's thread, then deliver its answers."""
    if window.look_out.thread is not None:
        window.look_out.thread.join(5)
    APP.processEvents()


class StandProcess:
    def __init__(self, *parts):
        self.parts = [part.encode() for part in parts]

    def readAll(self):
        return self.parts.pop(0)


class Smoke(unittest.TestCase):
    def test_tunnel_says_address_then_ready(self):
        tunnel = mcp_portal.McpTunnel('cloudflared', settings.mcp()['tunnel']['address_pattern'])
        seen = []
        tunnel.address.connect(lambda url: seen.append('address'))
        tunnel.ready.connect(lambda url: seen.append('ready'))
        tunnel.process = StandProcess('INF |  https://abc-def.trycloudflare.com  |\n', 'INF Registered tunnel ', 'connection connIndex=0\n', 'INF Registered tunnel connection connIndex=1\n')
        for _ in range(4):
            tunnel.read()
        self.assertEqual(seen, ['address', 'ready'])

    def test_close_waits_for_the_tunnel_program(self):
        with tempfile.TemporaryDirectory() as scratch:
            with mock.patch.object(settings, 'BIN_DIR', Path(scratch)):
                self.assertIsNone(mcp_portal.McpTunnel('python3', 'x').found())            # one on the PATH is not used
            with mock.patch.object(settings, 'PREFS_FILE', Path(scratch) / 'portal.json'), mock.patch.object(mcp_portal.McpTunnel, 'found', return_value=sys.executable), \
                    mock.patch.object(mcp_portal.McpTunnel, 'arguments', return_value=['-c', 'import time; time.sleep(60)']):
                notes = mcp_portal.PortalNotes()
                window = mcp_portal.PortalWindow(mcp_portal.PortalOwner(notes, settings.version()), notes, settings.mcp(), log_folder=Path(scratch), browser=StandBrowser(), blank=True)
                window.show()
                window.start_tunnel(1)
                process = window.tunnel.process
                self.assertTrue(process.waitForStarted(5000))
                self.assertTrue(window.eye.timer.isActive())
                self.assertFalse(window.close())                                            # not yet: the program is still there
                self.assertTrue(window.isVisible() and window.eye.timer.isActive())
                for _ in range(500):
                    APP.processEvents()
                    if not window.isVisible():
                        break
                    time.sleep(0.01)
                self.assertFalse(window.isVisible())
                self.assertEqual(process.state(), process.ProcessState.NotRunning)
                self.assertFalse(window.eye.timer.isActive() or window.tunnel.is_ending())

    def test_blank_star_and_taken(self):
        with tempfile.TemporaryDirectory() as scratch:
            scratch = Path(scratch)
            store = scratch / '.zygote' / 'user' / 'claude_profile' / 'profile'
            store.mkdir(parents=True)
            link = sqlite3.connect(store / 'Cookies')
            link.execute('create table cookies (host_key, name, value, encrypted_value, path, expires_utc, is_secure, is_httponly, samesite, has_expires)')
            link.execute("insert into cookies values ('.claude.ai', 'k', 'v', x'', '/', 0, 1, 1, -1, 0)")
            link.commit()
            link.close()
            with mock.patch.object(zygote_link, 'install', return_value=scratch), mock.patch.object(settings, 'PREFS_FILE', scratch / 'portal.json'), \
                    mock.patch.object(ports, 'chatbots_taken', return_value={'ChatGPT': 8766}), mock.patch.object(mcp_portal.QMessageBox, 'information') as refused:
                notes = mcp_portal.PortalNotes()
                browser = StandBrowser()
                window = mcp_portal.PortalWindow(mcp_portal.PortalOwner(notes, settings.version()), notes, settings.mcp(), log_folder=scratch, browser=browser, blank=True)
                box = window.company_box
                window.look()
                settle(window)
                self.assertEqual((window.company(), window.owner.chatbot, browser.seen), ('', '', []))
                self.assertTrue(browser.isHidden() and window.width() < mcp_portal.WIDE)     # compact: no empty browser area
                window.say('quiet')
                self.assertEqual(window.log.toPlainText(), '')
                window.say('broken', problem=True)
                self.assertIn('broken', window.log.toPlainText())
                self.assertEqual(box.itemText(box.findData('Claude')), mcp_portal.STAR_MARK + 'Claude')
                self.assertEqual(box.itemText(box.findData('Gemini')), 'Gemini')
                self.assertTrue(box.itemData(box.findData('ChatGPT'), mcp_portal.TAKEN_ROLE))
                box.setCurrentIndex(box.findData('ChatGPT'))
                window.pick_company()
                refused.assert_not_called()                                                  # the answer comes later: the window did not wait
                settle(window)
                refused.assert_called_once()
                self.assertEqual(window.company(), '')
                box.setCurrentIndex(box.findData('Claude'))
                window.pick_company()
                settle(window)
                self.assertEqual((window.company(), window.owner.chatbot), ('Claude', 'Claude'))
                self.assertFalse(browser.isHidden())
                self.assertEqual(window.width(), mcp_portal.WIDE)
                window.say('heard')
                self.assertIn('heard', window.log.toPlainText())
                self.assertIn(window.pages['Claude']['page'], window.url_line.text())

    def test_critical_files(self):
        for rel in ('app/main.py', 'app/mcp_portal.py', 'app/portal_log.py', 'app/data/mcp.json', 'app/data/mcp_tools.json', 'app_tree/assets/icons/MCP_Portal.ico',
                    'app_tree/bat/RUN_PORTAL.bat', 'app_tree/requirements.txt', '.zygote/core/app/data/chatbots.json'):
            self.assertGreater((ROOT / rel).stat().st_size, 0, rel)

    def test_portal_runs(self):
        with tempfile.TemporaryDirectory() as scratch:
            scratch = Path(scratch)
            copy = scratch / 'mcp.json'
            copy.write_bytes(settings.MCP_FILE.read_bytes())
            first, second = free_port(), free_port()
            with mock.patch.object(settings, 'MCP_FILE', copy), mock.patch.object(settings, 'USER_DIR', scratch), mock.patch.object(settings, 'PREFS_FILE', scratch / 'portal.json'), \
                    mock.patch.object(location, 'write', return_value='stand-in: not written') as written, \
                    mock.patch.dict('os.environ', {location.NAME: str(ROOT)}), mock.patch.object(zygote_link, 'install', return_value=scratch), \
                    mock.patch.object(mcp_portal.McpTunnel, 'found', return_value='stand-in'), mock.patch.object(mcp_portal.McpTunnel, 'start', return_value=True):
                settings.set_port(first)
                notes = mcp_portal.PortalNotes()
                browser = StandBrowser()
                window = mcp_portal.PortalWindow(mcp_portal.PortalOwner(notes, settings.version()), notes, settings.mcp(), log_folder=scratch, browser=browser)
                APP.clipboard().setText('untouched')
                with mock.patch.object(zygote_link, 'email', return_value='zygote@example.com'), mock.patch.object(window, 'show_page') as shown:
                    self.assertTrue(window.start())
                written.assert_called_once_with(settings.ROOT)                              # the run's own variable does not count as written
                shown.assert_called_once_with()                                               # the connection page opens by itself
                self.assertEqual(APP.clipboard().text(), 'untouched')                         # no e-mail at start: the address is waited for
                self.assertTrue(window.copy_next)
                self.assertEqual(location.NAME, 'MCP_PORTAL_HOME')
                self.assertEqual(window.windowTitle(), f'MCP Portal {settings.version()}')
                self.assertEqual(window.company(), 'Claude')
                with mock.patch.object(zygote_link, 'project_chatbot', return_value='Gemini'):
                    self.assertEqual(window.first_company(), 'Gemini')                       # the Main chatbot, when nothing was picked
                    window.company_box.setCurrentText('ChatGPT')
                    window.pick_company()
                    settle(window)
                    window.picked = None
                    self.assertEqual(window.first_company(), 'ChatGPT')                      # the pick kept for the port beats Main
                with mock.patch.object(zygote_link, 'email', return_value='zygote@example.com'):
                    APP.clipboard().setText('')
                    window.copy_next = False                                                 # no address waiting: the page button readies the e-mail
                    window.open_page()
                    self.assertEqual(APP.clipboard().text(), 'zygote@example.com')
                with mock.patch.object(zygote_link, 'email', return_value=''), mock.patch.object(mcp_portal.QInputDialog, 'getText', return_value=('me@example.com', True)):
                    window.copy('email')
                    self.assertEqual(APP.clipboard().text(), 'me@example.com')
                with mock.patch.object(zygote_link, 'email', return_value='zygote@example.com'):
                    window.copy('email')
                    self.assertEqual(APP.clipboard().text(), 'zygote@example.com')
                self.assertTrue(ask(window.server.url(), 'tools/list')['tools'])
                self.assertIn('another MCP Portal', ports.check('127.0.0.1', first)[1])
                other_notes = mcp_portal.PortalNotes()
                twin = mcp_portal.PortalWindow(mcp_portal.PortalOwner(other_notes, settings.version()), other_notes, settings.mcp(), log_folder=scratch, browser=StandBrowser())
                with mock.patch.object(mcp_portal.QMessageBox, 'warning') as warned:
                    self.assertTrue(twin.start())
                self.assertGreater(twin.server.port, first)                                  # the next free port
                self.assertEqual(settings.mcp()['port'], first)                              # the file still names the first portal
                self.assertEqual(ports.answer_of('127.0.0.1', twin.server.port)['chatbot'], twin.company())
                self.assertEqual(warned.called, twin.company() == window.company())          # two for one chatbot: said
                twin.close()
                word = zygote_link.company_word(window.company())
                third = mcp_portal.PortalWindow(mcp_portal.PortalOwner(mcp_portal.PortalNotes(), settings.version()), mcp_portal.PortalNotes(), settings.mcp(), log_folder=scratch,
                                                browser=StandBrowser(), chatbot=word)
                with mock.patch.object(mcp_portal.front, 'forward') as raised, mock.patch.object(mcp_portal.QMessageBox, 'warning') as warned:
                    hand = threading.Thread(target=lambda: results.append(ports.introduce('127.0.0.1', first, {'company': word})))
                    results = []
                    hand.start()
                    hand.join(10)
                    APP.processEvents()
                    self.assertEqual((results[0]['company'], results[0]['raised']), (word, True))
                    raised.assert_called_once_with(window)                                    # the running one comes forward
                    self.assertTrue(third.hand_over())                                        # one copy per chatbot: the second start ends
                    self.assertFalse(warned.called)
                    self.assertFalse(third.server.is_running())
                    other = ports.introduce('127.0.0.1', first, {'company': 'grok'})
                    self.assertFalse(other['raised'])
                older, newer = attach(first, 'a', 'demo'), attach(first, 'b', 'demo')
                self.assertEqual((older.status, newer.status), (200, 200))                   # the newest takes the name, nobody is refused
                self.assertEqual(older.read(), b'')                                          # the older one is let go
                self.assertEqual(window.owner.router.target('demo').window_id, 'b')
                self.assertEqual(window.owner.router.names(), ['demo'])
                window.owner.router.close()
                window.port_box.setValue(second)
                window.switch_port()
                self.assertEqual(settings.mcp()['port'], second)
                self.assertTrue(ask(window.server.url(), 'tools/list')['tools'])
                self.assertTrue(ports.check('127.0.0.1', first)[0])
                window.tunnel_address('https://new-one.trycloudflare.com')
                self.assertFalse(window.lit)                                                 # an address alone lights nothing
                self.assertNotIn('new-one', APP.clipboard().text())
                window.tunnel_ready('https://new-one.trycloudflare.com')
                self.assertEqual(APP.clipboard().text(), 'https://new-one.trycloudflare.com/mcp')
                self.assertEqual(window.copy_address_button.text(), mcp_portal.NEW_ADDRESS_WORDS)
                window.copy('address')
                self.assertTrue(window.lit)                                                  # pressing copies; it stays lit
                window.open_page()
                self.assertEqual(APP.clipboard().text(), 'https://new-one.trycloudflare.com/mcp')   # the e-mail never replaces a waiting address
                window.owner.contacted()
                APP.processEvents()
                self.assertEqual(window.copy_address_button.text(), mcp_portal.ADDRESS_WORDS)
                window.close()
                self.assertFalse(window.server.is_running())
                self.assertTrue((scratch / f'mcp_portal_{second}_current.log').stat().st_size > 0)


if __name__ == '__main__':
    unittest.main()
