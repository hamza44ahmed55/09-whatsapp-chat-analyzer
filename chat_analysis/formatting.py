"""The lines a person reads: the totals, the people, the days, and the doubt.

Two rules run through all of it. A number never appears without the count of
lines it could not read sitting next to it, and a date order that was assumed
says so, because a report that looks certain about a guess is worse than no
report at all.
"""

from __future__ import annotations

from chat_analysis.report import Summary

LABELS = {
    "ar": {
        "messages": "رسائل", "people": "أشخاص", "days": "أيام", "media": "صور وفيديو",
        "words": "كلمات", "shape": "شكل الملف", "first": "أول رسالة", "last": "آخر رسالة",
        "unread": "سطور مش مفهومة", "unread_none": "كل السطور اتقرت.",
        "order": "ترتيب التاريخ",
        "order_proven": "يوم/شهر، والملف نفسه أثبت ده.",
        "order_assumed": "يوم/شهر، بالافتراض: مفيش سطر في الملف يثبت الترتيب.",
        "person": "الاسم", "count": "رسائل", "share": "النسبة", "hour": "أكتر ساعة",
        "reply": "وقت الرد (دقيقة)", "day": "اليوم", "busiest": "أكتر يوم",
        "quiet": "أيام ساكتة", "hour_of_day": "الساعة", "bar": "",
        "line": "سطر", "text": "النص", "reason": "السبب",
        "empty": "الملف مفيهوش أي رسالة.",
    },
    "en": {
        "messages": "Messages", "people": "People", "days": "Days", "media": "Media",
        "words": "Words", "shape": "File shape", "first": "First message", "last": "Last message",
        "unread": "Lines not understood", "unread_none": "Every line was read.",
        "order": "Date order",
        "order_proven": "day first, and the file proves it.",
        "order_assumed": "day first, by assumption: no line in the file proves the order.",
        "person": "Person", "count": "Messages", "share": "Share", "hour": "Busiest hour",
        "reply": "Median reply (min)", "day": "Day", "busiest": "Busiest day",
        "quiet": "Quiet days", "hour_of_day": "Hour", "bar": "",
        "line": "Line", "text": "Text", "reason": "Reason",
        "empty": "This file holds no messages.",
    },
}


def label(lang: str, key: str) -> str:
    """The word for a key in that language."""
    return LABELS.get(lang, LABELS["en"]).get(key, key)


def table(headers, rows) -> str:
    """A plain table that lines up in a terminal."""
    widths = [len(head) for head in headers]
    for row in rows:
        for index, cell in enumerate(row):
            if index < len(widths):
                widths[index] = max(widths[index], len(cell))
    lines = ["  ".join(head.ljust(widths[index]) for index, head in enumerate(headers)).rstrip()]
    lines.append("  ".join("-" * width for width in widths).rstrip())
    for row in rows:
        lines.append("  ".join(cell.ljust(widths[index]) for index, cell in enumerate(row)).rstrip())
    return "\n".join(lines)


def clock(moment) -> str:
    """A timestamp as a person reads it."""
    return moment.strftime("%Y-%m-%d %H:%M")


def people_text(summary: Summary, lang: str = "en") -> str:
    """One row a person: how much they wrote, when, and how fast they answer."""
    rows = []
    for person in summary.people:
        reply = "-" if person.median_reply_minutes is None else f"{person.median_reply_minutes:.1f}"
        rows.append([person.sender, str(person.messages), f"{person.share * 100:.0f}%",
                     str(person.media), f"{person.busiest_hour:02d}:00", reply])
    return table([label(lang, "person"), label(lang, "count"), label(lang, "share"),
                  label(lang, "media"), label(lang, "hour"), label(lang, "reply")], rows)


def days_text(summary: Summary, lang: str = "en") -> str:
    """One row a day, quiet days included, with a bar so the shape is visible."""
    peak = max((day.messages for day in summary.days), default=0) or 1
    rows = []
    for day in summary.days:
        bar = "#" * max(0, round(day.messages * 20 / peak)) if day.messages else ""
        rows.append([day.day.isoformat(), str(day.messages), str(day.people), bar])
    text = table([label(lang, "day"), label(lang, "count"), label(lang, "people"),
                  label(lang, "bar")], rows)
    busiest = summary.busiest_day
    if busiest:
        text += (f"\n{label(lang, 'busiest')}: {busiest.day.isoformat()} ({busiest.messages})"
                 f"   {label(lang, 'quiet')}: {summary.quiet_days}")
    return text


def hours_text(summary: Summary, lang: str = "en") -> str:
    """The day as 24 rows, so the hour a chat actually happens is obvious."""
    peak = max(summary.hours) or 1
    rows = []
    for hour, count in enumerate(summary.hours):
        bar = "#" * max(0, round(count * 20 / peak)) if count else ""
        rows.append([f"{hour:02d}:00", str(count), bar])
    return table([label(lang, "hour_of_day"), label(lang, "count"), label(lang, "bar")], rows)


def summary_text(summary: Summary, lang: str = "en") -> str:
    """The whole report: totals, people, days, hours, and what could not be read."""
    chat = summary.chat
    lines = [
        f"{label(lang, 'shape')}: {chat.shape}",
        f"{label(lang, 'messages')}: {summary.total}   "
        f"{label(lang, 'people')}: {len(summary.people)}   "
        f"{label(lang, 'days')}: {summary.span_days()}   "
        f"{label(lang, 'media')}: {summary.media_total}   "
        f"{label(lang, 'words')}: {summary.words_total}",
    ]
    if summary.first and summary.last:
        lines.append(f"{label(lang, 'first')}: {clock(summary.first)}   "
                     f"{label(lang, 'last')}: {clock(summary.last)}")
    lines.append(f"{label(lang, 'order')}: "
                 + label(lang, "order_proven" if chat.order_proven else "order_assumed"))

    if not chat.messages:
        lines.append("")
        lines.append(label(lang, "empty"))
        return "\n".join(lines)

    lines += ["", people_text(summary, lang), "", days_text(summary, lang),
              "", hours_text(summary, lang)]
    if chat.bad_lines:
        lines += ["", f"{label(lang, 'unread')}: {len(chat.bad_lines)}"]
        lines.append(table(
            [label(lang, "line"), label(lang, "text"), label(lang, "reason")],
            [[str(bad.line_no), bad.text[:60], bad.reason] for bad in chat.bad_lines[:10]],
        ))
    else:
        lines += ["", label(lang, "unread_none")]
    return "\n".join(lines)
