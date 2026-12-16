"""The command line: the words a person reads and the exit code a script reads."""

import contextlib
import io
import json
import os
import tempfile
import unittest

from chat_analysis.cli import main

CLEAN = (
    "[12/12/2026, 9:00:00 AM] Ahmed: one\n"
    "[12/12/2026, 9:10:00 AM] Sara: two\n"
)
WITH_A_BAD_LINE = CLEAN + "this line belongs to the message above it\n" + "[31/02/2026, 9:20:00 AM] Sara: impossible\n"


def run(*argv):
    """Run the command line and return (exit code, stdout, stderr)."""
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = main(list(argv))
    return code, out.getvalue(), err.getvalue()


class File:
    def __init__(self, body, name="chat.txt"):
        self.dir = tempfile.mkdtemp()
        self.path = os.path.join(self.dir, name)
        with open(self.path, "w", encoding="utf-8") as handle:
            handle.write(body)


class SummaryTests(unittest.TestCase):
    def test_a_clean_file_exits_zero_and_prints_the_totals(self):
        file = File(CLEAN)
        code, out, err = run("summary", "--in", file.path)
        self.assertEqual(code, 0, err)
        self.assertIn("Messages: 2", out)
        self.assertIn("Every line was read.", out)

    def test_a_line_that_makes_no_sense_exits_one_and_is_named(self):
        file = File(WITH_A_BAD_LINE)
        code, out, _ = run("summary", "--in", file.path)
        self.assertEqual(code, 1)
        self.assertIn("Lines not understood: 1", out)
        self.assertIn("4", out)

    def test_the_json_carries_the_unread_lines_as_evidence(self):
        file = File(WITH_A_BAD_LINE)
        code, out, _ = run("summary", "--in", file.path, "--json")
        self.assertEqual(code, 1)
        payload = json.loads(out)
        self.assertEqual(payload["messages"], 2)
        self.assertEqual(len(payload["unread"]), 1)
        self.assertEqual(payload["unread"][0]["line"], 4)
        self.assertFalse(payload["date_order"]["proven"] is None)

    def test_the_json_people_and_days_agree_with_the_totals(self):
        file = File(CLEAN)
        code, out, _ = run("summary", "--in", file.path, "--json")
        payload = json.loads(out)
        self.assertEqual(sum(person["messages"] for person in payload["person_stats"]), 2)
        self.assertEqual(sum(day["messages"] for day in payload["day_stats"]), 2)
        self.assertEqual(sum(payload["hours"]), 2)

    def test_arabic_is_available(self):
        file = File(CLEAN)
        code, out, _ = run("summary", "--in", file.path, "--lang", "ar")
        self.assertEqual(code, 0)
        self.assertIn("رسائل", out)


class PeopleTests(unittest.TestCase):
    def test_people_are_listed_with_the_most_first(self):
        file = File(CLEAN + "[12/12/2026, 9:11:00 AM] Ahmed: three\n")
        code, out, _ = run("people", "--in", file.path)
        self.assertEqual(code, 0)
        self.assertLess(out.index("Ahmed"), out.index("Sara"))

    def test_top_limits_the_list(self):
        file = File(CLEAN + "[12/12/2026, 9:11:00 AM] Ahmed: three\n")
        code, out, _ = run("people", "--in", file.path, "--top", "1")
        self.assertIn("Ahmed", out)
        self.assertNotIn("Sara", out)


class DaysTests(unittest.TestCase):
    def test_days_can_be_written_to_a_csv(self):
        file = File(CLEAN)
        target = os.path.join(file.dir, "days.csv")
        code, out, _ = run("days", "--in", file.path, "--csv", target)
        self.assertEqual(code, 0)
        with open(target, encoding="utf-8") as handle:
            lines = handle.read().strip().splitlines()
        self.assertEqual(lines[0], "day,messages,people")
        self.assertEqual(lines[1], "2026-12-12,2,2")


class FailureTests(unittest.TestCase):
    def test_a_missing_file_is_one_line_and_exit_two(self):
        code, out, err = run("summary", "--in", "/definitely/not/here.txt")
        self.assertEqual(code, 2)
        self.assertEqual(out, "")
        self.assertIn("cannot read", err)
        self.assertNotIn("Traceback", err)

    def test_a_file_that_is_not_a_chat_is_one_line_and_exit_two(self):
        file = File("milk\neggs\nbread\n")
        code, _, err = run("summary", "--in", file.path)
        self.assertEqual(code, 2)
        self.assertIn("no line in the first 50", err)

    def test_help_names_the_commands(self):
        code, out, _ = run("--help")
        self.assertEqual(code, 0)
        for word in ("summary", "people", "days"):
            self.assertIn(word, out)

    def test_no_command_and_an_unknown_one_both_exit_two(self):
        self.assertEqual(run()[0], 2)
        code, _, err = run("count", "--in", "x.txt")
        self.assertEqual(code, 2)
        self.assertIn("unknown command", err)


if __name__ == "__main__":
    unittest.main()
