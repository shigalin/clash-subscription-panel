import ctypes
from http.cookies import CookieError, SimpleCookie
import re
import secrets
from time import monotonic


COOKIE = "__Secure-clash-panel-session"
SESSION_SECONDS = 24 * 60 * 60
MAX_SESSIONS = 128
PASSWORD_HASH = re.compile(r"\$6\$(?:rounds=[0-9]+\$)?[./A-Za-z0-9]{1,16}\$[./A-Za-z0-9]{86}")


class PanelAuth:
    def __init__(self, password_file):
        self.passwords = {}
        try:
            for line in password_file.read_text(encoding="utf-8").splitlines():
                if not line or line.startswith("#"):
                    continue
                username, _, entry = line.partition(":")
                encoded = entry.partition(":")[0]
                if not username or username in self.passwords or not PASSWORD_HASH.fullmatch(encoded):
                    raise RuntimeError("Panel accounts must use unique usernames and SHA-512 crypt hashes")
                self.passwords[username] = encoded.encode("ascii")
        except (OSError, UnicodeError) as exc:
            raise RuntimeError("Unable to read the panel password file") from exc
        if not self.passwords:
            raise RuntimeError("The panel password file has no accounts")
        self.dummy_hash = next(iter(self.passwords.values()))
        self.crypt = ctypes.CDLL("libcrypt.so.1").crypt
        self.crypt.argtypes = (ctypes.c_char_p, ctypes.c_char_p)
        self.crypt.restype = ctypes.c_char_p
        self.sessions = {}

    def verify(self, username, password):
        data = password.encode("utf-8")
        if not data or b"\x00" in data or len(data) > 1024:
            return False
        stored = self.passwords.get(username)
        actual = self.crypt(data, stored if stored is not None else self.dummy_hash)
        return actual is not None and secrets.compare_digest(actual, stored or self.dummy_hash) and stored is not None

    def session(self, cookie):
        try:
            value = SimpleCookie(cookie).get(COOKIE)
        except CookieError:
            return None
        token = value.value if value else ""
        expires = self.sessions.get(token)
        if expires is None:
            return None
        if expires <= monotonic():
            self.sessions.pop(token)
            return None
        return token

    def start(self, previous):
        self.end(previous)
        now = monotonic()
        self.sessions = {token: expiry for token, expiry in self.sessions.items() if expiry > now}
        if len(self.sessions) >= MAX_SESSIONS:
            self.sessions.pop(next(iter(self.sessions)))
        token = secrets.token_urlsafe(32)
        self.sessions[token] = now + SESSION_SECONDS
        return self.cookie(token, SESSION_SECONDS)

    def end(self, token):
        self.sessions.pop(token, None)
        return self.cookie("", 0)

    @staticmethod
    def cookie(token, seconds):
        return f"{COOKIE}={token}; Path=/panel/; Max-Age={seconds}; Secure; HttpOnly; SameSite=Strict"
