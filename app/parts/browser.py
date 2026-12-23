"""The portal's own small browser: a chatbot's site, signed in once and kept. One profile per running portal (its port) and company, under app_tree/user.
It has no link to Zygote: no buttons of its own, nothing read from the page."""
from PySide6.QtCore import QUrl
from PySide6.QtWebEngineCore import QWebEnginePage, QWebEngineProfile
from PySide6.QtWebEngineWidgets import QWebEngineView
from PySide6.QtWidgets import QStackedWidget

from parts import settings


class SignInView(QWebEngineView):
    """A view whose pop-up windows (a sign-in with another account) open in a window that shares its sign-in."""

    def __init__(self, profile, parent=None):
        super().__init__(parent)
        self.profile = profile
        self.popups = []
        self.setPage(QWebEnginePage(profile, self))

    def createWindow(self, kind):
        popup = SignInView(self.profile)
        popup.page().windowCloseRequested.connect(popup.close)
        popup.resize(520, 680)
        popup.show()
        self.popups.append(popup)
        return popup

    def end(self):
        """The pages go first, then the view: the profile must outlive its pages."""
        for popup in self.popups:
            popup.end()
        self.popups = []
        self.close()
        self.page().deleteLater()
        self.deleteLater()


class BrowserPane(QStackedWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.views = {}                                    # company -> its view

    @staticmethod
    def folder(port, company):
        word = ''.join(letter if letter.isalnum() else '_' for letter in company.lower())
        return settings.USER_DIR / str(port) / f'{word}_profile'

    def view_of(self, port, company):
        view = self.views.get(company)
        if view is None:
            folder = self.folder(port, company)
            profile = QWebEngineProfile(f'mcp_portal_{port}_{folder.name}')
            profile.setPersistentStoragePath(str(folder / 'profile'))
            profile.setCachePath(str(folder / 'cache'))
            view = self.views[company] = SignInView(profile)
            self.addWidget(view)
        return view

    def show_company(self, port, company, home):
        """Bring this company's view forward; a new one opens its site."""
        new = company not in self.views
        view = self.view_of(port, company)
        self.setCurrentWidget(view)
        if new:
            view.load(QUrl(home))

    def open(self, port, company, address):
        view = self.view_of(port, company)
        self.setCurrentWidget(view)
        view.load(QUrl(address))

    def close_all(self):
        for view in self.views.values():
            self.removeWidget(view)
            view.end()
            view.profile.deleteLater()                     # queued after its pages
        self.views = {}
