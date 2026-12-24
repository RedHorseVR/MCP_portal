"""The one background thread (authorized by Luis, Dec 23): asks the other portals what they serve and reads which sign-ins are stored, so the window never waits.
One at a time; it ends when its answers are in. No timer, nothing kept."""
import threading
import traceback

from PySide6.QtCore import QObject, Signal

from parts import ports, settings, zygote_link


class Look(QObject):
    done = Signal(dict)                                    # {'taken': {chatbot: port}, 'starred': [chatbot], 'problems': [words]}

    def __init__(self, parent=None):
        super().__init__(parent)
        self.thread = None

    def running(self):
        return self.thread is not None

    def start(self, host, base, own, names):
        """False when one is already out: its answers serve."""
        if self.thread is not None:
            return False
        self.thread = threading.Thread(target=self.run, args=(host, base, own, list(names)), daemon=True)
        self.thread.start()
        return True

    def run(self, host, base, own, names):
        found = {'taken': {}, 'starred': [], 'problems': []}
        try:
            found['taken'] = ports.chatbots_taken(host, base, own)
            for name in names:
                try:
                    if zygote_link.stored_cookies(zygote_link.company_word(name)):
                        found['starred'].append(name)
                except settings.PortalError as error:
                    found['problems'].append(str(error))
        except Exception:                                  # said in the window: a thread must never fail silently
            found['problems'].append(f'The look at the other portals failed:\n{traceback.format_exc()}')
        self.done.emit(found)

    def finished(self):
        self.thread = None
