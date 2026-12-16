"""Command line for the chat analyzer.

    summary   the whole report: totals, people, days, hours, unread lines
    people    just the people, longest first
    days      just the days, with a CSV if asked

Exit codes, because a script needs to tell the difference:
  0  the file was read and every line made sense
  1  the file was read, but some lines did not, and they are listed
  2  nothing could be read at all (no such file, not a chat export)
"""

from __future__ import annotations

import argparse
import json
import sys

from chat_analysis import formatting, parser, report

EXIT_CLEAN = 0
EXIT_PROBLEMS = 1
EXIT_FAILED = 2


class CliError(Exception):
    """A problem the person can fix, printed without a traceback."""


class Parser(argparse.ArgumentParser):
    """argparse that raises CliError instead of dumping usage."""

    def error(self, message: str) -> None:  # type: ignore[override]
        raise CliError(message)


def build_parser() -> Parser:
    """The command line surface."""
    top = Parser(prog="chat_analyzer.py", description="Read a WhatsApp chat export.")
    sub = top.add_subparsers(dest="command", parser_class=Parser)

    def common(sp: Parser) -> None:
        sp.add_argument("--in", dest="source", required=True, help="the exported .txt file")
        sp.add_argument("--lang", default="en", choices=["ar", "en"])
        sp.add_argument("--json", action="store_true")

    common(sub.add_parser("summary", help="totals, people, days and hours"))
    people = sub.add_parser("people", help="who wrote how much, and how fast they answer")
    common(people)
    people.add_argument("--top", type=int, default=0, help="only the first N people")
    days = sub.add_parser("days", help="messages per day, quiet days included")
    common(days)
    days.add_argument("--csv", default=None, help="write the days to this CSV")
    return top


def load(source: str) -> tuple[parser.ParsedChat, report.Summary]:
    """Read the file and summarise it, turning every failure into one sentence."""
    try:
        with open(source, "r", encoding="utf-8-sig") as handle:
            text = handle.read()
    except OSError as error:
        raise CliError(f"cannot read {source}: {error.strerror or error}") from error
    chat = parser.parse_text(text)
    return chat, report.summarise(chat)


def payload(chat: parser.ParsedChat, summary: report.Summary) -> dict:
    """The report as JSON, with the unread lines kept as evidence."""
    return {
        "shape": chat.shape,
        "messages": summary.total,
        "people": len(summary.people),
        "days": summary.span_days(),
        "media": summary.media_total,
        "words": summary.words_total,
        "first": summary.first.isoformat(timespec="seconds") if summary.first else None,
        "last": summary.last.isoformat(timespec="seconds") if summary.last else None,
        "date_order": {"day_first": chat.day_first, "proven": chat.order_proven,
                       "ambiguous_lines": chat.ambiguous},
        "unread": [{"line": bad.line_no, "text": bad.text, "reason": bad.reason}
                   for bad in chat.bad_lines],
        "person_stats": [
            {"person": person.sender, "messages": person.messages, "media": person.media,
             "words": person.words, "share": round(person.share, 4),
             "busiest_hour": person.busiest_hour,
             "median_reply_minutes": person.median_reply_minutes}
            for person in summary.people
        ],
        "day_stats": [{"day": day.day.isoformat(), "messages": day.messages, "people": day.people}
                      for day in summary.days],
        "hours": summary.hours,
    }


def cmd_summary(args: argparse.Namespace) -> int:
    chat, summary = load(args.source)
    if args.json:
        print(json.dumps(payload(chat, summary), ensure_ascii=False, indent=1))
    else:
        print(formatting.summary_text(summary, args.lang))
    return EXIT_PROBLEMS if chat.bad_lines else EXIT_CLEAN


def cmd_people(args: argparse.Namespace) -> int:
    chat, summary = load(args.source)
    people = summary.people[: args.top] if args.top > 0 else summary.people
    if args.json:
        print(json.dumps([{"person": person.sender, "messages": person.messages,
                           "share": round(person.share, 4), "media": person.media,
                           "busiest_hour": person.busiest_hour,
                           "median_reply_minutes": person.median_reply_minutes}
                          for person in people], ensure_ascii=False, indent=1))
    else:
        print(formatting.people_text(
            report.Summary(chat=chat, people=people), args.lang))
        if chat.bad_lines:
            print()
            print(f"{formatting.label(args.lang, 'unread')}: {len(chat.bad_lines)}")
    return EXIT_PROBLEMS if chat.bad_lines else EXIT_CLEAN


def cmd_days(args: argparse.Namespace) -> int:
    chat, summary = load(args.source)
    if args.csv:
        with open(args.csv, "w", encoding="utf-8", newline="") as handle:
            handle.write("day,messages,people\n")
            for day in summary.days:
                handle.write(f"{day.day.isoformat()},{day.messages},{day.people}\n")
    if args.json:
        print(json.dumps([{"day": day.day.isoformat(), "messages": day.messages,
                           "people": day.people} for day in summary.days],
                         ensure_ascii=False, indent=1))
    else:
        print(formatting.days_text(summary, args.lang))
        if args.csv:
            print()
            print(f"{formatting.label(args.lang, 'day')}: {args.csv}")
    return EXIT_PROBLEMS if chat.bad_lines else EXIT_CLEAN


HANDLERS = {"summary": cmd_summary, "people": cmd_people, "days": cmd_days}


def main(argv: list[str] | None = None) -> int:
    """Run one command and return the exit code."""
    argv = sys.argv[1:] if argv is None else argv
    try:
        if argv and argv[0] in ("-h", "--help", "help"):
            print("usage: chat_analyzer.py <command> --in chat.txt [options]")
            print("commands: " + ", ".join(HANDLERS))
            print("  summary --in chat.txt            totals, people, days, hours")
            print("  people  --in chat.txt --top 5    who wrote how much")
            print("  days    --in chat.txt --csv days.csv")
            print("exit: 0 every line read, 1 some lines not understood, 2 nothing read")
            return EXIT_CLEAN
        if not argv:
            raise CliError("no command given (use one of: " + ", ".join(HANDLERS) + ")")
        if argv[0] not in HANDLERS:
            raise CliError(f"unknown command: {argv[0]} (use one of: " + ", ".join(HANDLERS) + ")")
        args = build_parser().parse_args(argv)
        return HANDLERS[args.command](args)
    except CliError as error:
        message = str(error)
    except parser.ExportError as error:
        message = str(error)
    except ValueError as error:
        message = str(error)
    except OSError as error:
        message = f"cannot read or write a file: {error.filename or error}"
    except Exception as error:  # never show a traceback over somebody's chat
        message = f"unexpected error: {error}"
    print(f"error: {' '.join(message.split())}", file=sys.stderr)
    return EXIT_FAILED
