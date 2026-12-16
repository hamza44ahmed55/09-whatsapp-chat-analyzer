#!/usr/bin/env python3
"""Write the fixture the browser test replays.

Every chat here is invented: three made-up names, made-up messages, made-up
times. The Python package is the reference, and the browser test fails when the
page and the command line disagree about a single count.
"""

import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))

from chat_analysis import parser, report  # noqa: E402

CASES = {
    "brackets": (
        "[12/12/2026, 9:00:00 AM] Ahmed: صباح الخير\n"
        "[12/12/2026, 9:10:00 AM] Sara: hi\n"
        "[12/12/2026, 9:20:00 AM] Ahmed: three\n"
        "[12/12/2026, 9:21:00 AM] Ahmed: four\n"
        "[14/12/2026, 10:00:00 AM] Sara: five\n"
    ),
    "dash": (
        "12/12/2026, 21:15 - Mona: first\n"
        "12/12/2026, 21:20 - Ahmed: second\n"
        "13/12/2026, 08:05 - Mona: third\n"
    ),
    "media_and_notes": (
        "[12/12/2026, 9:02:11 AM] Messages and calls are end-to-end encrypted. "
        "No one outside of this chat can read them.\n"
        "[12/12/2026, 9:05:00 AM] Ahmed: <Media omitted>\n"
        "[12/12/2026, 9:06:00 AM] Sara: nice\n"
        "[12/12/2026, 9:07:00 AM] Ahmed: a message\n"
        "that runs onto a second line\n"
    ),
    "arabic_locale": (
        "[\u0661\u0662/\u0661\u0662/\u0662\u0660\u0662\u0666\u060c \u0669:\u0661\u0665:\u0660\u0663 \u0645] \u0623\u062d\u0645\u062f: \u0645\u0631\u062d\u0628\u0627 \u0665\n"
        "[\u0661\u0662/\u0661\u0662/\u0662\u0660\u0662\u0666\u060c \u0669:\u0662\u0660:\u0660\u0660 \u0635] \u0645\u0646\u0649: \u0635\u0628\u0627\u062d \u0627\u0644\u062e\u064a\u0631\n"
        "[\u0661\u0662/\u0661\u0662/\u0662\u0660\u0662\u0666\u060c \u0669:\u0662\u0665:\u0660\u0660 \u0645] \u0623\u062d\u0645\u062f: \u062a\u0627\u0646\u064a \u0631\u0633\u0627\u0644\u0629\n"
    ),
    "subject_change": (
        "[12/12/2026, 9:00:00 AM] Ahmed: hi\n"
        "[12/12/2026, 9:05:00 AM] Ahmed changed the subject to: Friday\n"
        "[12/12/2026, 9:06:00 AM] Sara: nice\n"
        "[12/12/2026, 9:07:00 AM] Sara: <Media omitted>\n"
    ),
    "broken_lines": (
        "[12/12/2026, 9:05:00 AM] Ahmed: hi\n"
        "stray text with no date and nothing above it\n"
        "[31/02/2026, 9:06:00 AM] Sara: impossible\n"
        "[12/12/2026, 9:07:00 AM] Mona: bye\n"
    ),
}


def one(name: str, text: str) -> dict:
    """Parse one invented chat and describe what the Python package made of it."""
    chat = parser.parse_text(text)
    summary = report.summarise(chat)
    return {
        "name": name,
        "text": text,
        "shape": chat.shape,
        "day_first": chat.day_first,
        "order_proven": chat.order_proven,
        "ambiguous": chat.ambiguous,
        "total": summary.total,
        "media": summary.media_total,
        "words": summary.words_total,
        "hours": summary.hours,
        "people": [
            {"sender": person.sender, "messages": person.messages, "media": person.media,
             "words": person.words, "busiest_hour": person.busiest_hour,
             "median_reply": person.median_reply_minutes}
            for person in summary.people
        ],
        "days": [{"day": day.day.isoformat(), "messages": day.messages, "people": day.people}
                 for day in summary.days],
        "unread": [{"line": bad.line_no, "reason": bad.reason} for bad in chat.bad_lines],
    }


def main() -> None:
    """Write the fixture beside this file."""
    payload = {"cases": [one(name, text) for name, text in CASES.items()]}
    path = os.path.join(HERE, "expected-chats.json")
    with open(path, "w", encoding="utf-8") as handle:
        json.dump(payload, handle, ensure_ascii=False, indent=1)
        handle.write("\n")
    print(f"wrote {path} with {len(payload['cases'])} cases")


if __name__ == "__main__":
    main()
