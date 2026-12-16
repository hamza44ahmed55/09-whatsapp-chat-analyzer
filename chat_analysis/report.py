"""Turning a parsed chat into the few numbers that answer the question.

A busy group chat hides two things: who is actually talking, and who answers
quickly. So the report counts messages per person and per day, fills the quiet
days in so a gap is visible rather than skipped, and measures how long each
person takes to answer somebody else.

The numbers are only as good as the parse, so the report carries the count of
lines that could not be read and never presents a total as if it were the whole
file.
"""

from __future__ import annotations

import datetime
import statistics
from dataclasses import dataclass, field

from chat_analysis.parser import Message, ParsedChat


@dataclass(frozen=True)
class PersonStat:
    """One person, as the file shows them."""

    sender: str
    messages: int
    media: int
    words: int
    first: datetime.datetime
    last: datetime.datetime
    busiest_hour: int
    median_reply_minutes: float | None
    share: float  # 0 to 1 of the messages in the chat


@dataclass(frozen=True)
class DayStat:
    """One day of the chat, including the days nobody wrote anything."""

    day: datetime.date
    messages: int
    people: int

    @property
    def quiet(self) -> bool:
        """True for a day with nothing in it."""
        return self.messages == 0


@dataclass
class Summary:
    """Everything the report needs, computed once."""

    chat: ParsedChat
    people: list[PersonStat] = field(default_factory=list)
    days: list[DayStat] = field(default_factory=list)
    hours: list[int] = field(default_factory=lambda: [0] * 24)
    first: datetime.datetime | None = None
    last: datetime.datetime | None = None
    media_total: int = 0
    words_total: int = 0

    @property
    def total(self) -> int:
        """Messages that were read."""
        return len(self.chat.messages)

    @property
    def busiest_day(self) -> DayStat | None:
        """The day with the most messages, first one wins a tie."""
        if not self.days:
            return None
        return max(self.days, key=lambda day: (day.messages, -day.day.toordinal()))

    @property
    def busiest_hour(self) -> int | None:
        """The hour of the day with the most messages, or None for an empty chat."""
        if not any(self.hours):
            return None
        return max(range(24), key=lambda hour: (self.hours[hour], -hour))

    @property
    def quiet_days(self) -> int:
        """Days inside the range with no messages at all."""
        return sum(1 for day in self.days if day.quiet)

    def span_days(self) -> int:
        """How many days the chat covers, first to last inclusive."""
        return len(self.days)


def _words(text: str) -> int:
    """How many words a message holds, without counting a stand-in for a photo."""
    return len([word for word in text.replace("\n", " ").split(" ") if word.strip()])


def reply_minutes(messages: list[Message]) -> dict[str, list[float]]:
    """How long each person takes to answer somebody else, in minutes.

    Only a change of sender counts as an answer: five messages in a row from one
    person are not five replies from them. A gap longer than a day is dropped,
    because somebody coming back a week later is not an answer time.
    """
    gaps: dict[str, list[float]] = {}
    for previous, current in zip(messages, messages[1:]):
        if current.sender == previous.sender:
            continue
        minutes = (current.at - previous.at).total_seconds() / 60
        if 0 <= minutes <= 24 * 60:
            gaps.setdefault(current.sender, []).append(minutes)
    return gaps


def summarise(chat: ParsedChat) -> Summary:
    """Work out every number the report shows, in one pass over the messages."""
    summary = Summary(chat=chat)
    if not chat.messages:
        return summary

    summary.first = min(message.at for message in chat.messages)
    summary.last = max(message.at for message in chat.messages)
    summary.media_total = sum(1 for message in chat.messages if message.is_media)
    # A stand-in for a photo is written by the app, not by the person, so it is
    # counted as media and not as words.
    summary.words_total = sum(_words(message.text) for message in chat.messages if not message.is_media)

    per_person: dict[str, list[Message]] = {}
    per_day: dict[datetime.date, list[Message]] = {}
    for message in chat.messages:
        per_person.setdefault(message.sender, []).append(message)
        per_day.setdefault(message.at.date(), []).append(message)
        summary.hours[message.at.hour] += 1

    gaps = reply_minutes(chat.messages)
    total = len(chat.messages)
    for sender, messages in per_person.items():
        hours = [0] * 24
        for message in messages:
            hours[message.at.hour] += 1
        busiest = max(range(24), key=lambda hour: (hours[hour], -hour))
        measured = gaps.get(sender, [])
        summary.people.append(PersonStat(
            sender=sender,
            messages=len(messages),
            media=sum(1 for message in messages if message.is_media),
            words=sum(_words(message.text) for message in messages if not message.is_media),
            first=min(message.at for message in messages),
            last=max(message.at for message in messages),
            busiest_hour=busiest,
            median_reply_minutes=round(statistics.median(measured), 1) if measured else None,
            share=len(messages) / total,
        ))
    summary.people.sort(key=lambda person: (-person.messages, person.sender))

    day = summary.first.date()
    last_day = summary.last.date()
    while day <= last_day:
        messages = per_day.get(day, [])
        summary.days.append(DayStat(day, len(messages), len({message.sender for message in messages})))
        day += datetime.timedelta(days=1)
    return summary
