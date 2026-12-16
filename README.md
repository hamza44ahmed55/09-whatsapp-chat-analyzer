# تحليل شات واتساب · WhatsApp chat analyzer

A group chat hides the answer to two plain questions: who is actually talking, and
when. Read the whole thread and it still feels like "everyone talks all the time".
Export the chat, run it through this, and the shape shows up in one screen: two
people carry most of the messages, the busiest hour is nine in the morning, and
one day in five was silent.

**The idea:** the export format keeps changing, so every line the tool cannot read
is kept and counted instead of being dropped, and no total is ever presented as if
it were the whole file. That matters anywhere a chat is read as evidence, not just
for fun: a community group admin deciding who actually answers the questions, or a
support team working out when people ask for help.

Live page: https://hamza44ahmed55.github.io/09-whatsapp-chat-analyzer/

## What it reads

The two shapes WhatsApp uses today, plus their system notes:

```
[14/12/2026, 9:15:03 PM] Ahmed: صباح الخير
14/12/2026, 9:15 - Ahmed: صباح الخير
14/12/26, 9:15 - Messages and calls are end-to-end encrypted.
```

- A line with no date continues the message above it, which is how WhatsApp wraps
  long messages.
- Dates are read day-first unless the file itself proves otherwise: a date with a
  day above 12 settles the order, and the report says which of the two happened.
- Two-digit years, `AM`/`PM`, 24-hour times and both separator styles are accepted.
- A phone set to Arabic writes the same export in another alphabet: Arabic-Indic
  digits (`٢٦/١٢/٢٠٢٦`), the Arabic comma, and `م`/`ص` instead of `PM`/`AM`. Those
  are read as the same numbers, and the digits inside the messages stay as they
  were typed.
- One file is in one shape. A line that starts with a date but does not fit the
  shape of the rest of the file is reported as unread instead of being folded into
  the message above it, because that is what a changed format looks like.
- Media messages are recognised by the stand-in text WhatsApp writes (`<Media
  omitted>`, `image omitted`, `تم حذف الصورة`, …), not by an attachment.
- A date that is not a real day (`31/02/2026`) is reported as unread, with its line
  number, rather than being shifted into March.
- A group subject change (`Ahmed changed the subject to: Friday`) is a note from
  the app, not a person called "Ahmed changed the subject to", even though the
  colon makes it look like a message.

## What it will not do

- It does not decrypt anything, and it does not read a `.db` or a backup. It reads
  the plain text export only.
- It says nothing about who replied to whom, only how long each person took to
  answer *somebody else* after they had spoken.
- It does not guess a missing date. A line it cannot place is unread, not assumed.

## The page

`docs/index.html` runs the same parser in the browser; `docs/analyzer.js` is the
JavaScript copy of `chat_analysis/parser.py`, and `tests/test_analyzer_js.js` parses
the same fixtures with both to keep them together. Pick the exported `.txt` or paste
it, and the page shows the counts, the people, the days including the quiet ones,
the hours, and every line it could not read.

Everything happens in the tab. The page has no network code at all: no upload, no
telemetry, no third-party script. The chat never leaves the device.

Open `docs/index.html` directly, or visit the live page.

## Run it from the command line

```bash
python3 chat_analyzer.py summary --in data/example-chat.txt
python3 chat_analyzer.py people  --in data/example-chat.txt --top 5
python3 chat_analyzer.py days    --in data/example-chat.txt --csv days.csv
```

The exit code is part of the output, so a script can tell a clean read from a
partial one:

| code | meaning |
| ---- | ------- |
| 0 | every line was read |
| 1 | some lines were not understood, and they are listed |
| 2 | nothing could be read |

`data/example-chat.txt` is a made-up Arabic group chat: three people, five days,
one quiet day, three media messages, and no real phone numbers.

## Tests

```bash
python3 -m unittest discover -s tests -p 'test_*.py'   # parser, report, CLI
node tests/test_analyzer_js.js                          # the browser copy against the same fixtures
```

`tests/expected-chats.json` is generated from the Python parser by
`tests/generate_expected.py`; the JavaScript test parses the same fixture files and
compares the result, so the two copies cannot drift apart without a test failing.

MIT licensed.

---

المشروع 9 من 100 · Project 9 of 100
