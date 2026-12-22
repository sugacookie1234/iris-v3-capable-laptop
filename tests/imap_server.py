"""A tiny real IMAP4rev1 server on 127.0.0.1 for offline end-to-end mail tests.

Unlike the FakeIMAP object in test_mail.py, IRIS talks to this over a socket through the real
imaplib client, so wire-level details are exercised: literals, quoting, FETCH item order, special-use
folders, APPEND, errors mid-session. Synthetic messages only; no TLS (tests pass a plain factory).
"""
from __future__ import annotations

from dataclasses import dataclass, field
from email import message_from_bytes
from email.policy import default as default_policy
from email.utils import parsedate_to_datetime
import re
import socketserver
import threading


@dataclass
class Stored:
    uid: int
    raw: bytes
    flags: set = field(default_factory=set)
    folder: str = "INBOX"


@dataclass
class Mailbox:
    user: str = "owner@example.test"
    password: str = "app-password-synthetic"
    messages: list = field(default_factory=list)
    folders: dict = field(default_factory=lambda: {"INBOX": "", "Drafts": "\\Drafts"})
    flags_after_body: bool = False   # some servers send FLAGS after the message literal
    fail: set = field(default_factory=set)  # commands answered with NO, e.g. {"SEARCH"}
    log: list = field(default_factory=list)
    next_uid: int = 1

    def add(self, raw: bytes, flags=(), folder="INBOX") -> int:
        self.messages.append(Stored(self.next_uid, raw, set(flags), folder))
        self.next_uid += 1
        return self.next_uid - 1


def _tokens(text: str) -> list[str]:
    """IMAP arguments: atoms, quoted strings (unescaped) and parenthesised lists kept whole."""
    out, i = [], 0
    while i < len(text):
        c = text[i]
        if c == " ":
            i += 1
        elif c == '"':
            j, buf = i + 1, []
            while text[j] != '"':
                if text[j] == "\\":
                    j += 1
                buf.append(text[j])
                j += 1
            out.append("".join(buf))
            i = j + 1
        elif c == "(":
            depth, j = 0, i
            while True:
                depth += {"(": 1, ")": -1}.get(text[j], 0)
                if depth == 0:
                    break
                j += 1
            out.append(text[i:j + 1])
            i = j + 1
        else:
            j = text.find(" ", i)
            j = len(text) if j < 0 else j
            out.append(text[i:j])
            i = j
    return out


class _Handler(socketserver.StreamRequestHandler):
    def send(self, line) -> None:
        self.wfile.write((line if isinstance(line, bytes) else line.encode()) + b"\r\n")

    def read_line(self) -> bytes | None:
        line = self.rfile.readline()
        if not line:
            return None
        literal = re.search(rb"\{(\d+)\}\r\n$", line)
        if literal:  # client literal (APPEND body, non-ASCII search text)
            self.send("+ go ahead")
            data = self.rfile.read(int(literal.group(1)))
            return line[:literal.start()] + b"\x00LITERAL\x00" + data + (self.read_line() or b"")
        return line.rstrip(b"\r\n")

    def handle(self) -> None:
        box: Mailbox = self.server.box
        self.send("* OK [CAPABILITY IMAP4rev1 SPECIAL-USE] synthetic IRIS test server ready")
        selected = None
        while True:
            line = self.read_line()
            if line is None:
                return
            literal = None
            if b"\x00LITERAL\x00" in line:
                line, literal = line.split(b"\x00LITERAL\x00", 1)
            tag, _, rest = line.decode("utf-8", "replace").partition(" ")
            command, _, args = rest.partition(" ")
            command = command.upper()
            if command == "UID":
                command, _, args = args.partition(" ")
                command = "UID " + command.upper()
            box.log.append(command)
            if command.split()[-1] in box.fail:
                self.send(f"{tag} NO [SERVERBUG] synthetic failure")
                continue
            if command == "CAPABILITY":
                self.send("* CAPABILITY IMAP4rev1 SPECIAL-USE")
                self.send(f"{tag} OK CAPABILITY completed")
            elif command == "LOGIN":
                user, password = _tokens(args)[:2]
                if (user, password) != (box.user, box.password):
                    self.send(f"{tag} NO [AUTHENTICATIONFAILED] Invalid credentials")
                else:
                    self.send(f"{tag} OK LOGIN completed")
            elif command in ("SELECT", "EXAMINE"):
                selected = _tokens(args)[0]
                count = sum(m.folder == selected for m in box.messages)
                self.send(f"* {count} EXISTS")
                self.send(f"{tag} OK [{'READ-ONLY' if command == 'EXAMINE' else 'READ-WRITE'}] done")
            elif command == "LIST":
                for name, use in box.folders.items():
                    self.send(f'* LIST ({use}) "/" "{name}"'.replace("() ", "(\\HasNoChildren) "))
                self.send(f"{tag} OK LIST completed")
            elif command == "STATUS":
                name = _tokens(args)[0]
                unseen = sum(m.folder == name and "\\Seen" not in m.flags for m in box.messages)
                self.send(f'* STATUS "{name}" (UNSEEN {unseen})')
                self.send(f"{tag} OK STATUS completed")
            elif command == "UID SEARCH":
                if literal is not None:  # a literal argument stands in for a quoted string
                    args = re.sub(r"\{\d+\}$", "", args) + '"' + literal.decode("utf-8").replace('"', '\\"') + '"'
                hits = self.search(box, selected, _tokens(args))
                self.send("* SEARCH " + " ".join(str(uid) for uid in hits))
                self.send(f"{tag} OK SEARCH completed")
            elif command == "UID FETCH":
                ids, items = args.split(" ", 1)
                wanted = {int(x) for x in ids.split(",") if x.isdigit()}
                for seq, message in enumerate((m for m in box.messages if m.folder == selected), 1):
                    if message.uid not in wanted:
                        continue
                    flags = "FLAGS (" + " ".join(sorted(message.flags)) + ")"
                    if "HEADER.FIELDS" in items:
                        part = message.raw.split(b"\r\n\r\n", 1)[0] + b"\r\n\r\n"
                        section = "BODY[HEADER.FIELDS (MESSAGE-ID REFERENCES SUBJECT)]"
                    else:
                        cap = re.search(r"<0\.(\d+)>", items)
                        part = message.raw[:int(cap.group(1))] if cap else message.raw
                        section = "BODY[]<0>" if cap else "BODY[]"
                    head = f"* {seq} FETCH (UID {message.uid} " + ("" if box.flags_after_body else flags + " ")
                    self.wfile.write(f"{head}{section} {{{len(part)}}}\r\n".encode() + part)
                    self.send((" " + flags + ")") if box.flags_after_body else ")")
                self.send(f"{tag} OK FETCH completed")
            elif command == "APPEND":
                folder = _tokens(args)[0]
                flags = re.search(r"\(([^)]*)\)", args)
                uid = box.add(literal or b"", (flags.group(1).split() if flags else ()), folder)
                self.send(f"{tag} OK [APPENDUID 1 {uid}] APPEND completed")
            elif command == "LOGOUT":
                self.send("* BYE logging out")
                self.send(f"{tag} OK LOGOUT completed")
                return
            elif command in ("STORE", "UID STORE", "EXPUNGE", "DELETE", "COPY", "UID COPY", "UID MOVE"):
                self.send(f"{tag} NO this test server refuses changes")  # IRIS must never send these
            else:
                self.send(f"{tag} BAD unknown command")

    @staticmethod
    def search(box: Mailbox, folder: str, criteria: list[str]) -> list[int]:
        hits = []
        for message in (m for m in box.messages if m.folder == folder):
            parsed = message_from_bytes(message.raw, policy=default_policy)
            body = parsed.get_body(("plain", "html"))
            text = " ".join((str(parsed["Subject"]), str(parsed["From"]), body.get_content() if body else "")).lower()
            ok, i = True, 0
            while i < len(criteria):
                key = criteria[i].upper()
                if key == "CHARSET":  # values are UTF-8; real servers decode headers before matching
                    i += 2
                elif key == "SINCE":
                    from datetime import datetime
                    since = datetime.strptime(criteria[i + 1], "%d-%b-%Y").date()
                    ok &= parsedate_to_datetime(str(parsed["Date"])).date() >= since
                    i += 2
                elif key == "UNSEEN":
                    ok &= "\\Seen" not in message.flags
                    i += 1
                elif key == "FROM":
                    ok &= criteria[i + 1].lower() in str(parsed["From"]).lower()
                    i += 2
                elif key == "TEXT":
                    ok &= criteria[i + 1].lower() in text
                    i += 2
                elif key == "ALL":
                    i += 1
                else:  # unsupported criterion: match nothing rather than everything
                    ok, i = False, len(criteria)
            if ok:
                hits.append(message.uid)
        return hits


class IMAPTestServer:
    """with IMAPTestServer(box) as server: factory = server.factory"""

    def __init__(self, box: Mailbox):
        self.box = box
        self._server = socketserver.ThreadingTCPServer(("127.0.0.1", 0), _Handler)
        self._server.daemon_threads = True
        self._server.box = box
        self.port = self._server.server_address[1]

    def factory(self, host, port):
        import imaplib
        return imaplib.IMAP4("127.0.0.1", self.port, timeout=5)

    def __enter__(self):
        threading.Thread(target=self._server.serve_forever, daemon=True).start()
        return self

    def __exit__(self, *exc):
        self._server.shutdown()
        self._server.server_close()
