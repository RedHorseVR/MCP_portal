"""The portal's own small browser: a chatbot's site. A sign-in stored in the installed Zygote is borrowed: read into a profile held in memory only, nothing written anywhere.
With none stored: signed in once and kept, one profile per running portal (its port) and company, under app_tree/user.
It has no link to Zygote: no buttons of its own, nothing read from the page."""
from PySide6.QtCore import QDateTime, QUrl
from PySide6.QtNetwork import QNetworkCookie
from PySide6.QtWebEngineCore import QWebEnginePage, QWebEngineProfile
from PySide6.QtWebEngineWidgets import QWebEngineView
from PySide6.QtWidgets import QStackedWidget

from parts import settings, zygote_link

SAME_SITE = {0: QNetworkCookie.SameSite.None_, 1: QNetworkCookie.SameSite.Lax, 2: QNetworkCookie.SameSite.Strict}


def put_cookie(profile, row):
    """One stored cookie into a profile. A host-only cookie is given no domain, so it stays host-only."""
    cookie = QNetworkCookie(row['name'].encode(), row['value'].encode())
    if row['host_key'].startswith('.'):
        cookie.setDomain(row['host_key'])
    cookie.setPath(row['path'])
    cookie.setSecure(bool(row['is_secure']))
    cookie.setHttpOnly(bool(row['is_httponly']))
    if row['samesite'] in SAME_SITE:
        cookie.setSameSitePolicy(SAME_SITE[row['samesite']])
    if row['has_expires']:
        cookie.setExpirationDate(QDateTime.fromSecsSinceEpoch(row['expires_utc'] // 1000000 - zygote_link.SINCE_1601))
    scheme = 'https' if row['is_secure'] else 'http'
    profile.cookieStore().setCookie(cookie, QUrl(f'{scheme}://{row["host_key"].lstrip(".")}{row["path"]}'))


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
    def __init__(self, parent=None, say=print):
        super().__init__(parent)
        self.say = say
        self.views = {}                                    # company -> its view

    @staticmethod
    def folder(port, company):
        word = ''.join(letter if letter.isalnum() else '_' for letter in company.lower())
        return settings.USER_DIR / str(port) / f'{word}_profile'

    def view_of(self, port, company):
        view = self.views.get(company)
        if view is None:
            profile = self.borrowed(company) or self.own(port, company)
            view = self.views[company] = SignInView(profile)
            self.addWidget(view)
        return view

    def borrowed(self, company):
        """A profile in memory holding the sign-in stored in Zygote, or None when there is none to borrow (said when it is there and unreadable)."""
        try:
            rows = zygote_link.stored_cookies(zygote_link.company_word(company))
        except settings.PortalError as error:
            self.say(f'{error} Sign in by hand here.')
            return None
        if not rows:
            return None
        profile = QWebEngineProfile(self)                  # no name: off the record, nothing reaches the disk
        for row in rows:
            put_cookie(profile, row)
        self.say(f'{company}: using the sign-in stored in Zygote.')
        return profile

    def own(self, port, company):
        folder = self.folder(port, company)
        profile = QWebEngineProfile(f'mcp_portal_{port}_{folder.name}')
        profile.setPersistentStoragePath(str(folder / 'profile'))
        profile.setCachePath(str(folder / 'cache'))
        return profile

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
