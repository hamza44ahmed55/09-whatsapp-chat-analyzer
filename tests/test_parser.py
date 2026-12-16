"""Reading an export: the shapes, the notes, and the lines that make no sense."""

import datetime
import unittest

from chat_analysis import parser

BRACKETS = (
    "[12/12/2026, 9:15:03 AM] Ahmed: صباح الخير\n"
    "[12/12/2026, 9:16:00 AM] Sara: hi\n"
)
DASH = (
    "12/12/2026, 9:15 - Ahmed: صباح الخير\n"
    "12/12/2026, 9:16 - Sara: hi\n"
)


class ShapeTests(unittest.TestCase):
    def test_the_bracketed_iphone_shape_is_recognised(self):
        self.assertEqual(parser.detect_shape(BRACKETS), "brackets")

    def test_the_android_dash_shape_is_recognised(self):
        self.assertEqual(parser.detect_shape(DASH), "dash")

    def test_a_two_digit_year_is_read_as_this_century(self):
        chat = parser.parse_text("[12/12/26, 9:15:03 AM] Ahmed: hi\n")
        self.assertEqual(chat.messages[0].at.year, 2026)

    def test_a_file_that_is_not_a_chat_is_refused_with_its_first_line(self):
        with self.assertRaises(parser.ExportError) as caught:
            parser.parse_text("this is a shopping list\nmilk\neggs\n")
        self.assertIn("shopping list", str(caught.exception))

    def test_an_empty_file_is_refused(self):
        with self.assertRaises(parser.ExportError):
            parser.parse_text("\n\n")


class LineTests(unittest.TestCase):
    def test_a_message_carries_its_time_and_its_sender(self):
        chat = parser.parse_text(BRACKETS)
        self.assertEqual(chat.messages[0].at, parser.datetime.datetime(2026, 12, 12, 9, 15, 3))
        self.assertEqual(chat.messages[0].sender, "Ahmed")
        self.assertEqual(chat.messages[0].text, "صباح الخير")

    def test_a_line_without_a_date_belongs_to_the_message_above_it(self):
        chat = parser.parse_text(
            "[12/12/2026, 9:15:03 AM] Ahmed: first line\n"
            "second line\n"
            "third line\n"
        )
        self.assertEqual(len(chat.messages), 1)
        self.assertEqual(chat.messages[0].text, "first line\nsecond line\nthird line")

    def test_a_colon_inside_a_message_does_not_start_a_new_message(self):
        chat = parser.parse_text("[12/12/2026, 9:15:03 AM] Ahmed: note: bring the keys\n")
        self.assertEqual(len(chat.messages), 1)
        self.assertEqual(chat.messages[0].text, "note: bring the keys")

    def test_a_sender_with_a_space_keeps_the_whole_name(self):
        chat = parser.parse_text("[12/12/2026, 9:15:03 AM] Om Ahmed: hi\n")
        self.assertEqual(chat.messages[0].sender, "Om Ahmed")

    def test_the_invisible_direction_marks_a_phone_adds_are_stripped(self):
        chat = parser.parse_text("\u200e[12/12/2026, 9:15:03 AM] Ahmed: hi\n")
        self.assertEqual(chat.messages[0].sender, "Ahmed")

    def test_24_hour_times_are_read_without_an_am_or_pm(self):
        chat = parser.parse_text("12/12/2026, 21:15 - Ahmed: hi\n")
        self.assertEqual(chat.messages[0].at.hour, 21)

    def test_noon_and_midnight_are_not_swapped(self):
        chat = parser.parse_text(
            "[12/12/2026, 12:00:00 PM] Ahmed: noon\n"
            "[12/12/2026, 12:30:00 AM] Sara: midnight\n"
        )
        self.assertEqual(chat.messages[0].at.hour, 12)
        self.assertEqual(chat.messages[1].at.hour, 0)


class MediaTests(unittest.TestCase):
    def test_a_photo_stand_in_is_counted_as_media(self):
        chat = parser.parse_text("[12/12/2026, 9:15:03 AM] Ahmed: <Media omitted>\n")
        self.assertTrue(chat.messages[0].is_media)

    def test_an_arabic_photo_stand_in_is_counted_too(self):
        chat = parser.parse_text("[12/12/2026, 9:15:03 AM] Ahmed: صورة تم إخفاؤها\n")
        self.assertTrue(chat.messages[0].is_media)

    def test_ordinary_text_is_not_media(self):
        chat = parser.parse_text("[12/12/2026, 9:15:03 AM] Ahmed: send me the photo later\n")
        self.assertFalse(chat.messages[0].is_media)


class NoteTests(unittest.TestCase):
    def test_the_encryption_notice_is_a_note_not_a_message(self):
        chat = parser.parse_text(
            "[12/12/2026, 9:02:11 AM] Messages and calls are end-to-end encrypted. "
            "No one outside of this chat can read them.\n"
            "[12/12/2026, 9:15:03 AM] Ahmed: hi\n"
        )
        self.assertEqual(len(chat.notes), 1)
        self.assertEqual(len(chat.messages), 1)
        self.assertIn("end-to-end", chat.notes[0].text)

    def test_a_group_rename_is_a_note(self):
        chat = parser.parse_text(
            "12/12/2026, 9:15 - Ahmed changed the subject to \"Friday\"\n"
            "12/12/2026, 9:16 - Sara: hi\n"
        )
        self.assertEqual(len(chat.notes), 1)
        self.assertEqual(len(chat.messages), 1)


class BadLineTests(unittest.TestCase):
    def test_a_line_that_looks_like_a_date_but_is_not_one_is_reported(self):
        chat = parser.parse_text(
            "[12/12/2026, 9:15:03 AM] Ahmed: hi\n"
            "[31/02/2026, 9:20:00 AM] Sara: impossible date\n"
        )
        self.assertEqual(len(chat.messages), 1)
        self.assertEqual(len(chat.bad_lines), 1)
        self.assertEqual(chat.bad_lines[0].line_no, 2)
        self.assertIn("date or time", chat.bad_lines[0].reason)

    def test_a_line_with_no_date_and_no_message_above_it_is_reported(self):
        chat = parser.parse_text(
            "some stray text at the top\n"
            "[12/12/2026, 9:15:03 AM] Ahmed: hi\n"
        )
        self.assertEqual(len(chat.bad_lines), 1)
        self.assertEqual(chat.bad_lines[0].line_no, 1)

    def test_every_line_lands_somewhere_and_nothing_is_dropped_silently(self):
        chat = parser.parse_text(
            "stray\n"
            "[12/12/2026, 9:15:03 AM] Ahmed: hi\n"
            "a line with no date, right after a message\n"
            "12/12/2026, 9:16 - Ahmed changed the subject to \"x\"\n"
        )
        # The stray line is reported; the line after a message is that message's
        # continuation, which is what a wrapped paragraph in an export looks like;
        # and the dash-shaped line at the end is reported too, because a line that
        # starts with a date is not a wrapped paragraph, it is the format changing.
        self.assertEqual(len(chat.bad_lines), 2)
        self.assertEqual([bad.line_no for bad in chat.bad_lines], [1, 4])
        self.assertEqual(len(chat.notes), 0)
        self.assertEqual(len(chat.messages), 1)
        self.assertIn("a line with no date", chat.messages[0].text)
        self.assertEqual(chat.total_lines, 3)


class DateOrderTests(unittest.TestCase):
    def test_a_day_above_twelve_proves_the_order(self):
        chat = parser.parse_text("25/12/2026, 9:15 - Ahmed: hi\n")
        self.assertTrue(chat.order_proven)
        self.assertTrue(chat.day_first)

    def test_the_thirteenth_is_the_boundary(self):
        # 13 can only be a day, so it settles the order; 12 cannot, so it does
        # not. An off-by-one here would read a whole file wrong without any test
        # noticing, which is why the boundary itself is pinned.
        thirteen = parser.parse_text("13/12/2026, 9:15 - Ahmed: hi\n")
        self.assertTrue(thirteen.order_proven)
        self.assertTrue(thirteen.day_first)
        twelve = parser.parse_text("12/12/2026, 9:15 - Ahmed: hi\n")
        self.assertFalse(twelve.order_proven)
        self.assertEqual(twelve.ambiguous, 0)   # equal numbers say nothing either way

    def test_an_ambiguous_date_counts_as_ambiguous_and_proves_nothing(self):
        chat = parser.parse_text("03/04/2026, 9:15 - Ahmed: hi\n04/05/2026, 9:20 - Sara: hi\n")
        self.assertFalse(chat.order_proven)
        self.assertEqual(chat.ambiguous, 2)

    def test_a_month_first_file_is_read_month_first_when_a_line_proves_it(self):
        chat = parser.parse_text("12/25/2026, 9:15 - Ahmed: hi\n")
        self.assertTrue(chat.order_proven)
        self.assertFalse(chat.day_first)
        self.assertEqual(chat.messages[0].at.day, 25)


class TimeTests(unittest.TestCase):
    def test_impossible_times_are_refused(self):
        for value in ("25:00", "9:61", "not a time"):
            with self.assertRaises(ValueError):
                parser.parse_time(value)

    def test_am_pm_is_read_in_every_spelling(self):
        for value, hour in (("9:15 AM", 9), ("9:15 pm", 21), ("9:15 P.M.", 21), ("12:05 am", 0)):
            self.assertEqual(parser.parse_time(value)[0], hour)


# A phone set to Arabic writes the same export in a different alphabet: Arabic
# digits, an Arabic comma, and \u0645/\u0635 instead of PM/AM. That is the export
# most of this project's readers will actually have, so it is not an edge case.
ARABIC = (
    "[\u0661\u0662/\u0661\u0662/\u0662\u0660\u0662\u0666\u060c \u0669:\u0661\u0665:\u0660\u0663 \u0645] \u0623\u062d\u0645\u062f: \u0645\u0631\u062d\u0628\u0627 \u0665\n"
    "[\u0661\u0662/\u0661\u0662/\u0662\u0660\u0662\u0666\u060c \u0669:\u0662\u0660:\u0660\u0660 \u0635] \u0645\u0646\u0649: \u0635\u0628\u0627\u062d \u0627\u0644\u062e\u064a\u0631\n"
)


class ArabicLocaleTests(unittest.TestCase):
    """The same file, written by a phone whose language is Arabic."""

    def setUp(self):
        self.chat = parser.parse_text(ARABIC)

    def test_arabic_digits_and_the_arabic_comma_are_read(self):
        self.assertEqual(len(self.chat.messages), 2)
        self.assertEqual(self.chat.messages[0].sender, "\u0623\u062d\u0645\u062f")
        self.assertEqual(self.chat.messages[0].at, datetime.datetime(2026, 12, 12, 21, 15, 3))

    def test_the_arabic_marks_are_morning_and_afternoon(self):
        self.assertEqual(self.chat.messages[0].at.hour, 21)   # \u0645 is PM
        self.assertEqual(self.chat.messages[1].at.hour, 9)    # \u0635 is AM

    def test_digits_inside_a_message_are_left_as_they_were_typed(self):
        # Folding digits is for reading the date, not for rewriting what somebody
        # wrote: the message keeps its own \u0665.
        self.assertIn("\u0665", self.chat.messages[0].text)

    def test_no_line_is_lost_to_the_other_alphabet(self):
        self.assertEqual(self.chat.bad_lines, [])


class NoteTests(unittest.TestCase):
    def test_a_subject_change_with_a_colon_is_a_note_and_not_a_person(self):
        # "Ahmed changed the subject to: Friday" carries a colon, so it reads
        # like a message from somebody called "Ahmed changed the subject to".
        text = (BRACKETS
                + "[12/12/2026, 9:20:00 AM] Ahmed changed the subject to: Friday\n")
        chat = parser.parse_text(text)
        self.assertEqual([note.text for note in chat.notes],
                         ["Ahmed changed the subject to: Friday"])
        self.assertNotIn("Ahmed changed the subject to", chat.senders())
        self.assertEqual(len(chat.messages), 2)

    def test_a_line_in_the_other_shape_is_unread_rather_than_a_note(self):
        # One file, one shape. A dash-shaped line inside a bracketed export is
        # reported, not quietly filed away as something the app said.
        text = BRACKETS + "12/12/2026, 9:20 - Mona: \u0645\u0631\u062d\u0628\u0627\n"
        chat = parser.parse_text(text)
        self.assertEqual(len(chat.messages), 2)
        self.assertEqual(len(chat.bad_lines), 1)
        self.assertEqual(chat.bad_lines[0].line_no, 3)

    def test_a_file_of_nothing_but_notes_keeps_its_shape(self):
        chat = parser.parse_text(
            "[12/12/2026, 9:02:11 AM] Messages and calls are end-to-end encrypted.\n")
        self.assertEqual(chat.shape, "brackets")
        self.assertEqual(chat.messages, [])
        self.assertEqual(len(chat.notes), 1)


if __name__ == "__main__":
    unittest.main()
