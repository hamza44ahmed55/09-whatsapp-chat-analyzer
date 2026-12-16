"""Reading a WhatsApp export, and saying so when the format changes.

An export is a text file where every message starts with a date, a time and a
name, and every following line that does not start that way belongs to the
message above it. That is the whole format, and it is not a specification: it
changes with the phone, the language and the version, so a parser that only
knows one shape works until the day it quietly counts nothing.

So this module does three things instead of one. It works out which shape the
file is in, it reads every line with that shape, and it keeps every line it
could not read, with its number, so the report can say "1,204 lines did not
match this format" instead of showing a total of zero as if that were the truth.

Nothing here is sent anywhere: the file is read from disk and the answer is
printed.
"""

from __future__ import annotations

import datetime
import re
from dataclasses import dataclass, field

# The marks a phone adds to keep Arabic and Latin text in the right order. They
# are invisible, they appear at the start of lines in a real export, and a
# parser that does not strip them matches nothing.
INVISIBLE = "\u200e\u200f\u202a\u202b\u202c\u2066\u2067\u2068\u2069\ufeff"

# The same numbers in another alphabet. A phone set to Arabic writes the date
# with Arabic-Indic digits (and a Persian keyboard with Persian ones), so they
# are folded to ASCII before a line is matched. Every one of them is a single
# code point, so a position in the folded line is the same position in the
# original, and the sender and the text are still cut from what was written.
DIGITS = {ord(ch): str(value) for value, ch in enumerate("\u0660\u0661\u0662\u0663\u0664\u0665\u0666\u0667\u0668\u0669")}
DIGITS.update({ord(ch): str(value) for value, ch in enumerate("\u06f0\u06f1\u06f2\u06f3\u06f4\u06f5\u06f6\u06f7\u06f8\u06f9")})
ARABIC_COMMA = "\u060c"


def matchable(line: str) -> str:
    """The line as the patterns expect it: ASCII digits and a plain comma."""
    return line.translate(DIGITS).replace(ARABIC_COMMA, ",")

# The shapes an export comes in. Each one is a whole line: date, time, sender,
# then the message. Ordered from the most specific to the most general, because
# the first match wins.
PATTERNS = (
    # [14/12/2026, 9:15:03 PM] Ahmed: hello        (iPhone, English)
    ("brackets", re.compile(
        r"^\[(?P<date>\d{1,4}[/.\-]\d{1,2}[/.\-]\d{1,4}),?\s+"
        r"(?P<time>\d{1,2}:\d{2}(?::\d{2})?\s*(?:[APap]\.?[Mm]\.?|[\u0635\u0645])?)\]\s*"
        r"(?P<sender>[^:]{1,80}?):\s?(?P<text>.*)$")),
    # 14/12/2026, 9:15 PM - Ahmed: hello           (Android, English)
    ("dash", re.compile(
        r"^(?P<date>\d{1,4}[/.\-]\d{1,2}[/.\-]\d{1,4}),?\s+"
        r"(?P<time>\d{1,2}:\d{2}(?::\d{2})?\s*(?:[APap]\.?[Mm]\.?|[\u0635\u0645])?)\s*[-–]\s*"
        r"(?P<sender>[^:]{1,80}?):\s?(?P<text>.*)$")),
    # 12/14/26, 9:15 PM - Ahmed: hello             (Android, two-digit year)
    ("dash", re.compile(
        r"^(?P<date>\d{1,2}[/.\-]\d{1,2}[/.\-]\d{2}),?\s+"
        r"(?P<time>\d{1,2}:\d{2}(?::\d{2})?\s*(?:[APap]\.?[Mm]\.?|[\u0635\u0645])?)\s*[-–]\s*"
        r"(?P<sender>[^:]{1,80}?):\s?(?P<text>.*)$")),
)

# A line that starts like a message but has no sender is a system note: the
# encryption notice, a group rename, somebody leaving. Both shapes carry them:
# with brackets, and with a dash and no name.
SYSTEM = (
    re.compile(
        r"^\[(?P<date>\d{1,4}[/.\-]\d{1,2}[/.\-]\d{1,4}),?\s+"
        r"(?P<time>\d{1,2}:\d{2}(?::\d{2})?\s*(?:[APap]\.?[Mm]\.?|[\u0635\u0645])?)\]\s*(?P<text>.*)$"
    ),
    re.compile(
        r"^(?P<date>\d{1,4}[/.\-]\d{1,2}[/.\-]\d{1,4}),?\s+"
        r"(?P<time>\d{1,2}:\d{2}(?::\d{2})?\s*(?:[APap]\.?[Mm]\.?|[\u0635\u0645])?)\s*[-–]?\s*(?P<text>.*)$"
    ),
)

SYSTEM_HINTS = (
    "messages and calls are end-to-end encrypted",
    "messages to this chat and calls are now secured",
    "changed the subject",
    "changed this group's icon",
    "changed the group description",
    "added",
    "removed",
    "left",
    "joined",
    "created group",
    "changed their phone number",
    "deleted this message",
    "this message was deleted",
    "you were added",
    "تمت إضافة",
    "غيرت الموضوع",
    "غيّرت الموضوع",
    "خرج",
    "انضم",
    "تم حذف هذه الرسالة",
)

# A group subject change can carry a colon, which makes it look like a message
# from somebody called "Ahmed changed the subject to". These phrases only ever
# come from the app, so a line that starts with one is a note, not a person.
CHANGE_HINTS = (
    "changed the subject", "changed this group's icon", "changed the group description",
    "changed their phone number", "created group",
    "\u063a\u064a\u0631\u062a \u0627\u0644\u0645\u0648\u0636\u0648\u0639", "\u063a\u064a\u0651\u0631\u062a \u0627\u0644\u0645\u0648\u0636\u0648\u0639",
    "\u063a\u064a\u0631\u062a \u0635\u0648\u0631\u0629 \u0627\u0644\u0645\u062c\u0645\u0648\u0639\u0629", "\u063a\u064a\u0651\u0631\u062a \u0635\u0648\u0631\u0629 \u0627\u0644\u0645\u062c\u0645\u0648\u0639\u0629",
)

MEDIA_HINTS = (
    "media omitted", "image omitted", "video omitted", "audio omitted", "document omitted",
    "sticker omitted", "gif omitted", "contact card omitted", "<media omitted>",
    "صورة تم إخفاؤها", "وسائط تم إخفاؤها", "تم حذف الصورة",
)

# A day with no messages still counts as a day in a timeline, so a gap is a gap.
DAY = datetime.timedelta(days=1)


class ExportError(ValueError):
    """The file is not a chat export this program can read at all."""


@dataclass(frozen=True)
class Message:
    """One message, as the file gave it."""

    line_no: int
    at: datetime.datetime
    sender: str
    text: str
    is_media: bool = False


@dataclass(frozen=True)
class Note:
    """One system line: a rename, an encryption notice, a number change."""

    line_no: int
    at: datetime.datetime
    text: str


@dataclass(frozen=True)
class BadLine:
    """One line that looked like it should have been a message, and was not."""

    line_no: int
    text: str
    reason: str


@dataclass
class ParsedChat:
    """Everything the file held, including what could not be read."""

    messages: list[Message] = field(default_factory=list)
    notes: list[Note] = field(default_factory=list)
    bad_lines: list[BadLine] = field(default_factory=list)
    shape: str = ""
    day_first: bool = True
    order_proven: bool = False   # did any line settle day-first versus month-first
    ambiguous: int = 0           # lines whose date could be read either way

    @property
    def total_lines(self) -> int:
        """Every line that had something on it, read or not.

        Blank lines are not counted: an export pads them between days, and
        counting them would make the unread share look smaller than it is.
        """
        return len(self.messages) + len(self.notes) + len(self.bad_lines)

    def senders(self) -> list[str]:
        """The people who wrote something, in the order they first appear."""
        seen: list[str] = []
        for message in self.messages:
            if message.sender not in seen:
                seen.append(message.sender)
        return seen


def strip_marks(line: str) -> str:
    """Remove the invisible direction marks a phone puts at the start of lines."""
    return line.strip().strip(INVISIBLE).strip()


def _two_digit_year(year: int) -> int:
    """26 is 2026; 99 is 1999. A chat export is never a hundred years old."""
    if year >= 100:
        return year
    return 2000 + year if year < 70 else 1900 + year


def parse_date(text: str) -> tuple[tuple[int, int, int], bool]:
    """The numbers of a date, and whether the day came first.

    The first number above 12 settles the order. When both numbers could be a
    month the order is not knowable from one line, so it is counted and the
    whole file decides: a chat with a message on the 25th proves the order for
    every other line in it.
    """
    parts = re.split(r"[/.\-]", matchable(text))
    if len(parts) != 3:
        raise ValueError(f"a date with {len(parts)} parts")
    first, second, third = (int(part) for part in parts)
    if first > 31 or second > 31:
        raise ValueError(f"{text} is not a date")
    if len(parts[0]) == 4:  # 2026-12-14
        return (first, second, third), True
    year = _two_digit_year(third)
    if first > 12:
        return (year, second, first), True
    if second > 12:
        return (year, first, second), False
    return (year, second, first), True  # undecided; day first until proven otherwise


def parse_time(text: str) -> tuple[int, int, int]:
    """Hours, minutes and seconds, with AM/PM read if it is there."""
    value = matchable(text).strip().replace(".", "").replace("\u202f", " ").replace("\u00a0", " ")
    match = re.match(r"^(\d{1,2}):(\d{2})(?::(\d{2}))?\s*([APap][Mm]|[\u0635\u0645])?$", value)
    if not match:
        raise ValueError(f"{text!r} is not a time")
    hour = int(match.group(1))
    minute = int(match.group(2))
    second = int(match.group(3) or 0)
    suffix = (match.group(4) or "").upper()
    if suffix in ("\u0635", "\u0645"):
        suffix = "AM" if suffix == "\u0635" else "PM"
    if suffix:
        if not 1 <= hour <= 12:
            raise ValueError(f"{text!r} is not a 12-hour time")
        hour = hour % 12 + (12 if suffix == "PM" else 0)
    if not (0 <= hour <= 23 and 0 <= minute <= 59 and 0 <= second <= 59):
        raise ValueError(f"{text!r} is not a real time")
    return hour, minute, second


def looks_like_system(text: str) -> bool:
    """True for the notes WhatsApp writes into the chat itself."""
    lowered = text.lower()
    return any(hint in lowered for hint in SYSTEM_HINTS)


def looks_like_change(text: str) -> bool:
    """True for the app's own notes that can carry a colon and look like a message."""
    lowered = text.lower()
    return any(hint in lowered for hint in CHANGE_HINTS)


def looks_like_media(text: str) -> bool:
    """True when the line stands in for a photo, a voice note or a document."""
    lowered = text.lower()
    return any(hint in lowered for hint in MEDIA_HINTS)


def detect_pattern(text: str) -> tuple[str, re.Pattern[str]]:
    """Which of the known shapes this file is in, judged by its first 50 lines.

    Every shape is tried against the sample and the one that reads the most
    lines wins. A file none of them can read is refused with the first line
    quoted, because that is the sentence somebody needs in order to fix it.
    """
    original = [strip_marks(line) for line in text.splitlines()[:50] if strip_marks(line)]
    sample = [matchable(line) for line in original]
    if not sample:
        raise ExportError("the file is empty")
    best_name, best_pattern, best_score = "", PATTERNS[0][1], 0
    for name, pattern in PATTERNS:
        score = sum(1 for line in sample if pattern.match(line))
        if score > best_score:
            best_name, best_pattern, best_score = name, pattern, score
    if best_score:
        return best_name, best_pattern

    # A file whose every line is a system note is still an export: an export
    # where nobody wrote anything. It is read, and the report says zero.
    for name, pattern in (("brackets", SYSTEM[0]), ("dash", SYSTEM[1])):
        if any(pattern.match(line) for line in sample):
            return name, PATTERNS[0][1] if name == "brackets" else PATTERNS[1][1]

    raise ExportError(
        "no line in the first 50 looks like a chat export; the first line is "
        f"{original[0][:80]!r}"
    )


def detect_shape(text: str) -> str:
    """The name of the shape this file is in."""
    return detect_pattern(text)[0]


def parse_text(text: str) -> ParsedChat:
    """Read a whole export, keeping what did not match instead of dropping it."""
    shape, pattern = detect_pattern(text)
    chat = ParsedChat(shape=shape)
    current: Message | None = None
    day_first_votes = {True: 0, False: 0}
    # A file is written in one shape, so its notes are in that shape too. Reading
    # both would let a line in the other shape be swallowed as a note instead of
    # being reported as a line that could not be read.
    note_patterns = (SYSTEM[0],) if shape == "brackets" else (SYSTEM[1],)

    for number, raw in enumerate(text.splitlines(), start=1):
        line = strip_marks(raw)
        if not line:
            continue

        folded = matchable(line)
        match = pattern.match(folded)
        if match:
            try:
                (year, month, day), day_first = parse_date(match.group("date"))
                hour, minute, second = parse_time(match.group("time"))
                moment = datetime.datetime(year, month, day, hour, minute, second)
            except ValueError as error:
                chat.bad_lines.append(BadLine(number, line, f"date or time: {error}"))
                current = None
                continue
            # Cut from the original line, not the folded one, so a name or a
            # message keeps the digits the person actually typed.
            sender = " ".join(line[match.start("sender"):match.end("sender")].split())
            body = line[match.start("text"):match.end("text")].strip()
            if looks_like_change(sender):
                chat.notes.append(Note(number, moment, f"{sender}: {body}".strip()))
                current = None
                continue
            if looks_like_system(body) and sender.lower() in ("", "system"):
                chat.notes.append(Note(number, moment, body))
                current = None
                continue
            current = Message(number, moment, sender, body, looks_like_media(body))
            chat.messages.append(current)
            if day > 12 or month > 12:
                chat.order_proven = True
                day_first_votes[day_first] += 1
            elif day != month:
                chat.ambiguous += 1
            continue

        system = next((match for match in (candidate.match(folded) for candidate in note_patterns) if match), None)
        if system:
            try:
                (year, month, day), _ = parse_date(system.group("date"))
                hour, minute, second = parse_time(system.group("time"))
                moment = datetime.datetime(year, month, day, hour, minute, second)
            except ValueError as error:
                chat.bad_lines.append(BadLine(number, line, f"date or time: {error}"))
                current = None
                continue
            chat.notes.append(Note(number, moment,
                                   line[system.start("text"):system.end("text")].strip()))
            current = None
            continue

        # A line that starts with a date and a time is not a wrapped paragraph,
        # whatever shape it is in: the export changed under us, so say so instead
        # of folding it into the message above or calling it a stray line.
        if any(candidate.match(folded) for candidate in SYSTEM):
            chat.bad_lines.append(BadLine(
                number, line,
                f"a dated line in another shape: this file is in the {shape} shape"))
            current = None
            continue

        if current is not None:
            # A line with no date is the rest of the message above it: a photo
            # caption, a paragraph, a link that wrapped.
            chat.messages[-1] = Message(
                current.line_no, current.at, current.sender,
                (current.text + "\n" + line).strip(), current.is_media,
            )
            current = chat.messages[-1]
            continue

        chat.bad_lines.append(BadLine(number, line, "no date, and no message above it"))

    chat.day_first = day_first_votes[True] >= day_first_votes[False]
    return chat
