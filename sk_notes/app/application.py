"""sk_notes application: window, web engine profile, API wiring, watchers."""

from __future__ import annotations

import json
import logging
import os
import secrets
import subprocess
import sys
import threading
import time
from pathlib import Path

from PyQt6.QtCore import QFileSystemWatcher, QObject, Qt, QTimer, QUrl, pyqtSignal
from PyQt6.QtGui import QDesktopServices, QIcon, QKeySequence, QShortcut
from PyQt6.QtNetwork import QLocalServer
from PyQt6.QtWidgets import QApplication, QMainWindow
from PyQt6.QtWebEngineCore import (QWebEnginePage, QWebEngineProfile, QWebEngineScript, QWebEngineSettings,
                                   QWebEngineUrlRequestInterceptor)
from PyQt6.QtWebEngineWidgets import QWebEngineView

from ..core import i18n
from ..core.service import VaultService
from ..core.vault import VaultError
from . import config, uri as sknotes_uri
from .bridge import Api, ApiError, SchemeHandler
from .watcher import VaultWatcher

log = logging.getLogger(__name__)
ICON = Path(__file__).resolve().parent.parent / "web" / "dist" / "logo.svg"
BIG_EVENT = 256 * 1024


class NetworkGuard(QWebEngineUrlRequestInterceptor):
    """Offline by default: the page may only reach skn://, data:, blob: and the local
    AI engine host. Remote hosts are allowed only after a plugin got the 'network'
    permission (raw fetch() cannot be attributed to a plugin; see docs)."""

    def __init__(self, app: "SkNotesApp"):
        super().__init__()
        self.app = app

    def interceptRequest(self, info):  # noqa: N802 - Qt API
        url = info.requestUrl()
        scheme = url.scheme()
        if scheme in ("skn", "data", "blob", "devtools", "chrome-devtools", "qrc", "about"):
            return
        if scheme in ("http", "https", "ws", "wss"):
            if config.is_engine_url(url.toString()):  # other local services need the permission too (B-21)
                return
            if self.app.remote_network_allowed():
                return
        info.block(True)


class Page(QWebEnginePage):
    def __init__(self, profile, app: "SkNotesApp", parent=None, *, boot: bool = True):
        super().__init__(profile, parent)
        self.app = app
        self._page_id = secrets.token_hex(8)
        if boot:  # not for window.open() pages: their opener could read the secret
            self.loadStarted.connect(self._new_boot)
            self._new_boot()
        callers = app.scheme.callers
        page_id = self._page_id
        self.destroyed.connect(lambda *_: callers.drop_page(page_id))

    def _new_boot(self) -> None:
        """One-time secret for this page load, set before any page script runs; the plugin
        manager trades it for the plugin tokens (see callers.py)."""
        boot = self.app.scheme.callers.new_page(self._page_id)
        scripts = self.scripts()
        for old in scripts.find("skn-boot"):
            scripts.remove(old)
        sc = QWebEngineScript()
        sc.setName("skn-boot")
        sc.setSourceCode(f"window.__sknBoot = {{ token: {json.dumps(boot)} }};")
        sc.setInjectionPoint(QWebEngineScript.InjectionPoint.DocumentCreation)
        sc.setWorldId(QWebEngineScript.ScriptWorldId.MainWorld)
        sc.setRunsOnSubFrames(False)
        scripts.insert(sc)

    def acceptNavigationRequest(self, url, nav_type, is_main):  # noqa: N802 - Qt API
        if url.scheme() in ("http", "https", "mailto") and nav_type == QWebEnginePage.NavigationType.NavigationTypeLinkClicked:
            QDesktopServices.openUrl(url)
            return False
        if is_main:
            # the window only ever shows the app itself: any other document (a vault file,
            # data:, blob:) would receive the page's boot secret (B2-1)
            return url.scheme() == "skn" and url.host() == "app"
        return url.scheme() in ("skn", "data", "blob", "about")

    def createWindow(self, _type):  # noqa: N802
        # window.open() gets no page: a pop-up keeps a handle on this window and could read
        # the next boot secret after a reload (B2-2). The page's window.open sends web links
        # to the browser instead (core/api.js); pop-out windows come from window.popout.
        return None

    def javaScriptConsoleMessage(self, level, message, line, source):  # noqa: N802
        if level == QWebEnginePage.JavaScriptConsoleMessageLevel.ErrorMessageLevel:
            log.warning("JS %s:%s %s", source.rsplit("/", 1)[-1], line, message)


# The vault screen (no vault open yet: create or choose one) is a small window of this fixed size,
# centred on the screen. A fixed size makes i3 and Hyprland float it like a dialog instead of tiling
# it; once a vault opens, a normal window takes its place (SkNotesApp.leave_vault_screen).
VAULT_SCREEN_SIZE = (940, 600)


class MainWindow(QMainWindow):
    def __init__(self, app: "SkNotesApp", popout: bool = False, boot: bool = True,
                 vault_screen: bool = False):
        super().__init__()
        self.app = app
        self.popout = popout
        self.vault_screen = vault_screen
        self.view = QWebEngineView(self)
        self.view.setPage(Page(app.profile, app, self.view, boot=boot))
        self.view.page().setBackgroundColor(Qt_color(app.theme))
        self.setCentralWidget(self.view)
        self.setWindowTitle("sk_notes")
        if ICON.exists():
            self.setWindowIcon(QIcon(str(ICON)))
        self._closing_ok = False
        self.devtools = None
        sc = QShortcut(QKeySequence("Ctrl+Shift+I"), self)
        sc.activated.connect(self.toggle_devtools)
        geo = app.settings.window
        if vault_screen:
            self._fit_vault_screen()
        elif geo.get("w") and not popout:
            self.resize(geo["w"], geo["h"])
            if geo.get("max"):
                self.showMaximized()
        else:
            self.resize(1200, 800)

    def _screen(self):
        from PyQt6.QtGui import QCursor, QGuiApplication
        return QGuiApplication.screenAt(QCursor.pos()) or QGuiApplication.primaryScreen()

    def _fit_vault_screen(self) -> None:
        w, h = VAULT_SCREEN_SIZE
        screen = self._screen()
        if screen:  # small screens: never larger than the screen
            area = screen.availableGeometry()
            w, h = min(w, int(area.width() * 0.95)), min(h, int(area.height() * 0.95))
        self.setFixedSize(w, h)

    def place_vault_screen(self) -> None:
        """Centre the vault screen on the screen under the mouse. On X11 (i3) the window moves
        itself; on Wayland a window cannot, the compositor centres floating windows."""
        from PyQt6.QtGui import QGuiApplication
        if not self.vault_screen or QGuiApplication.platformName().startswith("wayland"):
            return
        screen = self._screen()
        if screen:
            frame = self.frameGeometry()
            frame.moveCenter(screen.availableGeometry().center())
            self.move(frame.topLeft())

    def load(self, hash_part: str = "") -> None:
        self.view.setUrl(QUrl("skn://app/index.html" + (("#" + hash_part) if hash_part else "")))

    def toggle_devtools(self) -> None:
        if self.devtools is None:
            self.devtools = QWebEngineView()
            self.devtools.setWindowTitle("sk_notes – developer tools")
            self.view.page().setDevToolsPage(self.devtools.page())
            self.devtools.resize(900, 600)
        self.devtools.setVisible(not self.devtools.isVisible())

    def closeEvent(self, event):  # noqa: N802 - Qt API
        if self._closing_ok:
            if not self.popout and not self.vault_screen:  # the vault screen's size is fixed
                self.app.settings.window = {"w": self.width(), "h": self.height(), "max": self.isMaximized()}
                self.app.settings.save()
            event.accept()
            return
        event.ignore()

        def done(_result=None):
            if not self._closing_ok:
                self._closing_ok = True
                self.close()

        # let the UI save open editors first (max 3 s)
        self.view.page().runJavaScript("window.__skn && window.__skn.flush ? window.__skn.flush() : true", done)
        QTimer.singleShot(3000, done)


def _quiet(fn) -> None:
    try:
        fn()
    except Exception as exc:  # noqa: BLE001 - offline at exit: sent at the next start
        log.info("last sync not done: %s", exc)


def Qt_color(theme: str):  # noqa: N802
    from PyQt6.QtGui import QColor
    return QColor("#0d0d0d" if theme == "dark" else "#f6f4f1")


class SkNotesApp(QObject):
    event_ready = pyqtSignal(str, str)  # name, json (thread-safe hop to the UI thread)
    vault_opened_here = pyqtSignal()  # a vault opened in the vault screen (any thread)

    def __init__(self, qapp: QApplication, vault_path: str | None = None, safe_mode: bool = False):
        super().__init__()
        self.qapp = qapp
        self.safe_mode = safe_mode  # no community plugins this session
        self._run_marker: Path | None = None
        self.settings = config.GlobalSettings.load()
        self.language = self.settings.language or i18n.system_language()
        self.theme = config.read_skai_theme()
        self.service: VaultService | None = None
        self.watcher: VaultWatcher | None = None
        self.windows: list[MainWindow] = []
        self.big_events: dict[int, str] = {}
        self._big_id = 0
        self.network_plugins: set[str] = set()
        self.page_ready = False
        self.pending_uris: list[str] = []
        self.uri_server: QLocalServer | None = None
        self.api = Api()
        self.event_ready.connect(self._deliver)
        self.vault_opened_here.connect(self.leave_vault_screen, Qt.ConnectionType.QueuedConnection)

        storage = config.cache_dir() / "webengine"
        self.profile = QWebEngineProfile("sk_notes", qapp)
        self.profile.setPersistentStoragePath(str(storage))
        self.profile.setCachePath(str(storage / "cache"))
        self.profile.setHttpCacheType(QWebEngineProfile.HttpCacheType.MemoryHttpCache)
        self.profile.setSpellCheckEnabled(False)
        s = self.profile.settings()
        A = QWebEngineSettings.WebAttribute
        for attr, on in ((A.LocalStorageEnabled, True), (A.JavascriptCanAccessClipboard, True),
                         (A.JavascriptCanPaste, True), (A.PluginsEnabled, False), (A.PdfViewerEnabled, True),
                         (A.LocalContentCanAccessRemoteUrls, False), (A.FullScreenSupportEnabled, True),
                         (A.ScrollAnimatorEnabled, False), (A.PlaybackRequiresUserGesture, False),
                         (A.JavascriptCanOpenWindows, True)):
            s.setAttribute(attr, on)
        self.guard = NetworkGuard(self)
        self.profile.setUrlRequestInterceptor(self.guard)
        self.scheme = SchemeHandler(self.api, self.vault_root, self)
        self.profile.installUrlSchemeHandler(b"skn", self.scheme)

        self.theme_watch = QFileSystemWatcher(self)
        self._watch_theme()
        self.theme_watch.fileChanged.connect(self._theme_changed)
        self.theme_watch.directoryChanged.connect(self._theme_changed)

        from . import api_core, crypt_session
        from ..core.crypt import is_blob
        self.crypt_session = crypt_session.CryptSession(self)
        api_core.register(self)
        crypt_session.register(self)
        self._register_optional()

        # an encrypted vault starts locked: its password is asked on the vault screen
        if vault_path and is_blob(vault_path) and Path(vault_path).is_file():
            self.crypt_session.start_locked(vault_path)
        elif vault_path:
            self.open_vault(vault_path)
        elif self.settings.last_vault and is_blob(self.settings.last_vault) and Path(self.settings.last_vault).is_file():
            self.crypt_session.start_locked(self.settings.last_vault)
        elif self.settings.last_vault and Path(self.settings.last_vault).is_dir():
            self.open_vault(self.settings.last_vault)

    def _register_optional(self) -> None:
        """Feature modules register their own API methods."""
        import importlib
        for mod in ("sk_notes.ai.api", "sk_notes.plugins.api", "sk_notes.extras.api", "sk_notes.extras.sync_api", "sk_notes.extras.gallery_api"):
            try:
                importlib.import_module(mod).register(self)
            except ModuleNotFoundError as exc:
                if exc.name and exc.name.startswith("sk_notes"):
                    continue
                raise

    # ------------------------------------------------------------------ vault
    def vault_root(self) -> Path | None:
        return self.service.vault.root if self.service else None

    def open_vault(self, path: str, record: str | None = None) -> dict:
        """Open a vault folder. `record`: what the vault list remembers instead of the folder
        (the encrypted file, for the decrypted folder of an encrypted vault)."""
        path = str(Path(path).expanduser().resolve())
        if self.service is not None and str(self.service.vault.root) == path:
            return {"path": path}
        if self.service is not None:
            raise ApiError("vault-already-open")

        def emit(name, payload):
            self.emit(name, payload)
            if self.crypt_session.vault is not None:
                self.crypt_session.touch()  # an encrypted vault: into its file shortly
        try:
            self.service = VaultService(path, emit=emit)
        except VaultError as exc:
            raise ApiError(str(exc), path) from exc
        t0 = time.perf_counter()
        stats = self.service.open()
        log.info("vault ready in %.2fs (%s)", time.perf_counter() - t0, stats)
        self.watcher = VaultWatcher(self.service.vault.root, self, reads=self.service.vault.protected)
        self.watcher.changed.connect(self.service.external_change)
        self.watcher.opened.connect(self.service.external_read)
        self.watcher.moved.connect(self.service.external_rename)
        self.watcher.rescan.connect(self.service.rescan)
        key = record or path
        self.settings.vaults[key] = {"ts": int(time.time() * 1000)}
        self.settings.last_vault = key
        self.settings.save()
        for w in self.windows:
            w.setWindowTitle(f"{self.service.vault.name} – sk_notes")
        self._listen_for_links(path)
        self._check_last_exit(path)
        return {"path": path, **stats}

    def _last_sync(self) -> None:
        """Closing with Git sync on: what was written since the last round is sent now (at most 20 s)."""
        try:
            st = self.sync_status() if hasattr(self, "sync_status") else {}
        except Exception:  # noqa: BLE001
            return
        if not (st.get("linked") and st.get("auto")):
            return
        t = threading.Thread(target=lambda: _quiet(self.sync_round), daemon=True)
        t.start()
        t.join(20)

    def close_vault(self) -> None:
        """Close the open vault (an encrypted vault being locked or turned into a folder)."""
        if self.watcher:
            self.watcher.close()
            self.watcher = None
        if self.service:
            self.service.close()
            self.service = None
        if self.uri_server:
            self.uri_server.close()
            self.uri_server = None
        if self._run_marker:
            self._run_marker.unlink(missing_ok=True)
            self._run_marker = None
        for w in self.windows:
            w.setWindowTitle("sk_notes")

    def _check_last_exit(self, vault: str) -> None:
        """A plugin that freezes or exhausts memory would do it again at every start, and
        Settings cannot be reached then (B-20): if the last session with community plugins
        did not close normally, offer to start without them."""
        from ..plugins.permissions import refresh_network
        refresh_network(self)
        marker = config.cache_dir() / f"running-{sknotes_uri.server_name(vault)}"
        from ..plugins.permissions import active_plugins
        plugins_on = bool(active_plugins(self))
        if marker.exists() and plugins_on and not self.safe_mode:
            from ..plugins.permissions import confirm
            s = i18n.strings(self.language)
            self.safe_mode = confirm(self, s.get("plugins.unclean-title", "Safe mode"),
                                     s.get("plugins.unclean-question", "Start without community plugins?"),
                                     ok=s.get("plugins.unclean-ok", "Start without plugins"))
        try:
            marker.write_text(str(os.getpid()))
            self._run_marker = marker
        except OSError:
            pass

    # ------------------------------------------------------------------ sknotes:// links
    def _listen_for_links(self, vault: str) -> None:
        """Other `sk-notes sknotes://...` processes hand their link to us (we own this vault)."""
        name = sknotes_uri.server_name(vault)
        server = QLocalServer(self)
        server.setSocketOptions(QLocalServer.SocketOption.UserAccessOption)
        if not server.listen(name):
            QLocalServer.removeServer(name)  # stale socket left by a crash
            if not server.listen(name):
                log.warning("cannot listen for sknotes:// links: %s", server.errorString())
                return
        server.newConnection.connect(lambda: self._read_link(server))
        self.uri_server = server

    def _read_link(self, server: QLocalServer) -> None:
        sock = server.nextPendingConnection()
        if sock is None:
            return

        def done():
            data = bytes(sock.readAll()).decode("utf-8", "replace").strip()
            sock.disconnectFromServer()
            if data:
                self.handle_uri(data)
        sock.readyRead.connect(done)

    def handle_uri(self, link: str) -> None:
        try:
            action, params = sknotes_uri.parse(link)
        except sknotes_uri.UriError as exc:
            log.warning("ignored link %r: %s", link, exc)
            return
        if not self.page_ready:
            self.pending_uris.append(link)
            return
        if self.service:
            params = sknotes_uri.vault_relative(params, str(self.service.vault.root))
        self.emit("open-uri", {"action": action, "params": params})
        for w in self.windows[:1]:
            if w.isMinimized():
                w.showNormal()
            w.raise_()
            w.activateWindow()

    def set_page_ready(self) -> None:
        self.page_ready = True
        pending, self.pending_uris = self.pending_uris, []
        for link in pending:
            self.handle_uri(link)

    def remote_network_allowed(self) -> bool:
        return bool(self.network_plugins)

    # ------------------------------------------------------------------ windows
    def leave_vault_screen(self) -> None:
        """A vault was opened in the small vault screen: a normal window (tiled on i3 and Hyprland,
        saved size) shows it and the vault screen closes."""
        small = [w for w in self.windows if w.vault_screen]
        if not small:
            return
        win = self.new_window()
        win.view.setZoomFactor(self.settings.zoom)
        win.load("")
        win.show()
        for w in small:
            w._closing_ok = True
            w.close()
            if w in self.windows:
                self.windows.remove(w)  # no more events for it
            w.deleteLater()

    def new_window(self, popout: bool = False, boot: bool = True, vault_screen: bool = False) -> MainWindow:
        w = MainWindow(self, popout=popout, boot=boot, vault_screen=vault_screen)
        self.windows.append(w)
        w.destroyed.connect(lambda *_: self.windows.remove(w) if w in self.windows else None)
        if self.service:
            w.setWindowTitle(f"{self.service.vault.name} – sk_notes")
        return w

    def spawn_process(self, args: list[str]) -> None:
        main = Path(__file__).resolve().parent.parent.parent / "main.py"
        cmd = [sys.executable, str(main), *args] if main.exists() else ["sk-notes", *args]
        subprocess.Popen(cmd, start_new_session=True)  # noqa: S603 - our own launcher

    # ------------------------------------------------------------------ events
    def emit(self, name: str, payload: dict) -> None:
        """Send an event to every window (callable from any thread)."""
        self.event_ready.emit(name, json.dumps(payload, ensure_ascii=False, separators=(",", ":")))

    def _deliver(self, name: str, data: str) -> None:
        if len(data) > BIG_EVENT:
            self._big_id += 1
            self.big_events[self._big_id] = data
            data = json.dumps({"_fetch": self._big_id})
            # forget big payloads nobody fetched
            bid = self._big_id
            QTimer.singleShot(60_000, lambda: self.big_events.pop(bid, None))
        script = f"window.__skn && window.__skn.emit({json.dumps(name)}, {data});"
        for w in list(self.windows):
            w.view.page().runJavaScript(script)

    # ------------------------------------------------------------------ theme
    def _watch_theme(self) -> None:
        # the file, its folder (the launcher replaces the file) and the config folder above it
        # (pylauncher_settings does not exist until a SKAI app switches the theme the first time)
        f = config.SKAI_THEME_FILE
        for p in (str(f), str(f.parent), str(f.parent.parent)):
            if Path(p).exists() and p not in self.theme_watch.files() + self.theme_watch.directories():
                self.theme_watch.addPath(p)

    def _theme_changed(self, *_):
        self._watch_theme()  # atomic replace drops the file watch
        theme = config.read_skai_theme()
        if theme != self.theme:
            self.theme = theme
            self.emit("skai-theme", {"theme": theme})

    def quit(self) -> None:
        self._last_sync()
        self.crypt_session.shutdown()  # an encrypted vault: saved, its decrypted files removed
        if self._run_marker:
            self._run_marker.unlink(missing_ok=True)  # closed normally
        if self.uri_server:
            self.uri_server.close()
        if self.watcher:
            self.watcher.close()
        if self.service:
            self.service.close()
