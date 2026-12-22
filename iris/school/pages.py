"""Turn school page HTML into small, structured facts (read-only, no scripts executed).

The markup is based on the standard Moodle upcoming-events view, Outlook on the web's message list
(rows carry an aria-label / title summary), and PeopleSoft Campus Solutions grids used by the
Concordia Student Centre. Real pages vary; every reader returns what it is sure of and an empty
list otherwise, and the fixtures in tests/fixtures/school are replaced by saved real pages after
the owner's first live session.
"""
from __future__ import annotations

from datetime import datetime
from html.parser import HTMLParser
import re

MAX_ITEMS = 40


class _Node:
    __slots__ = ("tag", "attrs", "children", "text", "parent")

    def __init__(self, tag, attrs, parent):
        self.tag, self.attrs, self.parent = tag, dict(attrs), parent
        self.children, self.text = [], []

    def classes(self) -> set[str]:
        return set((self.attrs.get("class") or "").split())

    def all_text(self) -> str:
        parts = list(self.text)
        for child in self.children:
            parts.append(child.all_text())
        return re.sub(r"\s+", " ", " ".join(p for p in parts if p)).strip()

    def walk(self):
        yield self
        for child in self.children:
            yield from child.walk()

    def find(self, predicate):
        return [node for node in self.walk() if predicate(node)]


_VOID = {"br", "img", "input", "meta", "link", "hr", "source", "area", "base", "col", "embed", "wbr"}


class _Tree(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.root = _Node("root", (), None)
        self.current = self.root
        self._skip = 0

    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style", "noscript", "template"):
            self._skip += 1
            return
        node = _Node(tag, attrs, self.current)
        self.current.children.append(node)
        if tag not in _VOID:
            self.current = node

    def handle_endtag(self, tag):
        if tag in ("script", "style", "noscript", "template"):
            self._skip = max(0, self._skip - 1)
            return
        node = self.current
        while node is not None and node.tag != tag:
            node = node.parent
        if node is not None and node.parent is not None:
            self.current = node.parent

    def handle_data(self, data):
        if not self._skip and data.strip():
            self.current.text.append(data.strip())


def parse(html: str) -> _Node:
    tree = _Tree()
    tree.feed(html[:3_000_000])
    tree.close()
    return tree.root


# --- Moodle -------------------------------------------------------------------------------------

_DUE = re.compile(r"(?:(?:Monday|Tuesday|Wednesday|Thursday|Friday|Saturday|Sunday),\s*)?"
                  r"(\d{1,2})\s+(January|February|March|April|May|June|July|August|September|October|November|December)"
                  r"(?:\s+(\d{4}))?,?\s*(?:(\d{1,2}):(\d{2})\s*(AM|PM)?)?", re.I)


def _due(text: str, year: int) -> str | None:
    match = _DUE.search(text)
    if not match:
        return None
    day, month, explicit_year, hour, minute, half = match.groups()
    hour, minute = int(hour or 23), int(minute or 59)
    if half:
        hour = hour % 12 + (12 if half.upper() == "PM" else 0)
    try:
        moment = datetime.strptime(f"{day} {month} {explicit_year or year} {hour}:{minute}", "%d %B %Y %H:%M")
    except ValueError:
        return None
    return moment.isoformat(timespec="minutes")


def moodle_upcoming(html: str, *, year: int) -> list[dict]:
    """Assignments, quizzes and other dated items from Moodle's upcoming-events page."""
    root = parse(html)
    items = []
    for event in root.find(lambda n: n.attrs.get("data-type") == "event" or "event" in n.classes()
                           and n.attrs.get("data-event-id")):
        name = next((n.all_text() for n in event.find(lambda n: n.tag in ("h3", "h4") or "name" in n.classes())), "")
        course = next((n.all_text() for n in event.find(lambda n: n.tag == "a" and "/course/view.php" in
                                                        (n.attrs.get("href") or ""))), "")
        due = _due(event.all_text(), year)
        if name and due:
            items.append({"title": name[:200], "course": course[:120], "due_local": due,
                          "kind": (event.attrs.get("data-event-eventtype") or event.attrs.get("data-event-component")
                                   or "event")[:40]})
    return items[:MAX_ITEMS]


def moodle_courses(html: str) -> list[dict]:
    root = parse(html)
    seen, courses = set(), []
    for link in root.find(lambda n: n.tag == "a" and re.search(r"/course/view\.php\?id=\d+", n.attrs.get("href") or "")):
        name = link.all_text()
        if name and name not in seen:
            seen.add(name)
            courses.append({"name": name[:160]})
    return courses[:MAX_ITEMS]


# --- Outlook on the web ---------------------------------------------------------------------------

def outlook_inbox(html: str) -> list[dict]:
    """Message rows: Outlook's list items carry a readable aria-label; the text is the sender's data."""
    root = parse(html)
    rows = root.find(lambda n: n.attrs.get("role") == "option" and (n.attrs.get("aria-label") or n.all_text()))
    messages = []
    for row in rows:
        label = re.sub(r"\s+", " ", row.attrs.get("aria-label") or row.all_text()).strip()
        unread = bool(re.match(r"unread\b", label, re.I)) or "unread" in (row.attrs.get("class") or "").lower()
        label = re.sub(r"^(?:unread|read)\s+", "", label, flags=re.I)
        sender = next((n.all_text() for n in row.find(lambda n: n.attrs.get("data-testid") == "sender"
                                                      or "sender" in (n.attrs.get("class") or "").lower())), "")
        subject = next((n.all_text() for n in row.find(lambda n: n.attrs.get("data-testid") == "subject"
                                                       or "subject" in (n.attrs.get("class") or "").lower())), "")
        when = next((n.all_text() for n in row.find(lambda n: n.tag == "time" or "time" in
                                                    (n.attrs.get("class") or "").lower())), "")
        preview = next((n.all_text() for n in row.find(lambda n: "preview" in (n.attrs.get("class") or "").lower())), "")
        if sender or subject:
            messages.append({"from": sender[:120], "subject": subject[:200], "received": when[:40],
                             "preview": preview[:240], "unread": unread})
        elif label:
            messages.append({"summary": label[:300], "unread": unread})
    return messages[:MAX_ITEMS]


def reading_pane(html: str) -> dict:
    root = parse(html)
    pane = next(iter(root.find(lambda n: n.attrs.get("aria-label") == "Reading Pane"
                               or n.attrs.get("role") == "main")), None)
    if pane is None:
        return {}
    subject = next((n.all_text() for n in pane.find(lambda n: n.tag in ("h1", "h2") or n.attrs.get("role") == "heading")), "")
    body = next((n.all_text() for n in pane.find(lambda n: n.attrs.get("aria-label") == "Message body"
                                                 or "body" in (n.attrs.get("class") or "").lower())), pane.all_text())
    return {"subject": subject[:300], "body": body[:8000]}


# --- Concordia Student Centre (PeopleSoft Campus Solutions) ---------------------------------------

def _grid_rows(root, table_id_hint: str) -> list[list[str]]:
    tables = root.find(lambda n: n.tag == "table" and table_id_hint in (n.attrs.get("id") or ""))
    rows = []
    for table in tables[:1]:
        for row in table.find(lambda n: n.tag == "tr"):
            cells = [c.all_text() for c in row.children if c.tag in ("td", "th")]
            if cells and any(cells):
                rows.append(cells)
    return rows


def student_schedule(html: str) -> list[dict]:
    """Class meetings from 'My Class Schedule' (list view)."""
    root = parse(html)
    classes = []
    for block in root.find(lambda n: "PSGROUPBOXWBO" in (n.attrs.get("class") or "") or
                           (n.attrs.get("id") or "").startswith("win0divDERIVED_REGFRM1_DESCR20")):
        title = next((n.all_text() for n in block.find(lambda n: "PAGROUPDIVIDER" in (n.attrs.get("class") or ""))), "")
        for row in block.find(lambda n: n.tag == "tr" and (n.attrs.get("id") or "").startswith("trCLASS_MTG_VW")):
            cells = [c.all_text() for c in row.children if c.tag == "td"]
            if len(cells) >= 7 and title:
                classes.append({"course": title[:160], "section": cells[1], "component": cells[2],
                                "days_times": cells[3], "room": cells[4], "instructor": cells[5],
                                "dates": cells[6]})
    return classes[:MAX_ITEMS]


def student_grades(html: str) -> list[dict]:
    root = parse(html)
    grades = []
    for cells in _grid_rows(root, "TERM_CLASSES"):
        if len(cells) >= 5 and cells[0] and not cells[0].lower().startswith("class"):
            grades.append({"course": cells[0][:60], "description": cells[1][:120], "units": cells[2],
                           "grading": cells[3], "grade": cells[4]})
    return grades[:MAX_ITEMS]
