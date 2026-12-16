"""The numbers: who talks, when, and how fast they answer."""

import datetime
import unittest

from chat_analysis import parser, report

SAMPLE = (
    "[12/12/2026, 9:00:00 AM] Ahmed: one\n"
    "[12/12/2026, 9:10:00 AM] Sara: two\n"
    "[12/12/2026, 9:20:00 AM] Ahmed: three\n"
    "[12/12/2026, 9:21:00 AM] Ahmed: four\n"
    "[14/12/2026, 10:00:00 AM] Sara: five\n"
)


class SummaryTests(unittest.TestCase):
    def setUp(self):
        self.chat = parser.parse_text(SAMPLE)
        self.summary = report.summarise(self.chat)

    def test_the_totals_are_the_messages_that_were_read(self):
        self.assertEqual(self.summary.total, 5)
        self.assertEqual(len(self.summary.people), 2)
        self.assertEqual(self.summary.first, datetime.datetime(2026, 12, 12, 9, 0))
        self.assertEqual(self.summary.last, datetime.datetime(2026, 12, 14, 10, 0))

    def test_people_are_ordered_by_how_much_they_wrote(self):
        self.assertEqual([person.sender for person in self.summary.people], ["Ahmed", "Sara"])
        self.assertEqual(self.summary.people[0].messages, 3)

    def test_the_share_adds_up_to_one(self):
        self.assertAlmostEqual(sum(person.share for person in self.summary.people), 1.0)

    def test_a_quiet_day_is_a_row_with_a_zero_not_a_gap(self):
        days = [day.day.isoformat() for day in self.summary.days]
        self.assertEqual(days, ["2026-12-12", "2026-12-13", "2026-12-14"])
        self.assertEqual(self.summary.quiet_days, 1)

    def test_the_busiest_day_and_hour_are_named(self):
        self.assertEqual(self.summary.busiest_day.day, datetime.date(2026, 12, 12))
        self.assertEqual(self.summary.busiest_hour, 9)

    def test_the_hours_add_up_to_the_messages(self):
        self.assertEqual(sum(self.summary.hours), self.summary.total)

    def test_words_are_counted_across_the_chat(self):
        self.assertEqual(self.summary.words_total, 5)

    def test_a_photo_stand_in_is_not_counted_as_words(self):
        # "<Media omitted>" is written by the app, not by the person, so it is a
        # photo and not two words in the totals.
        chat = parser.parse_text(
            "[12/12/2026, 9:00:00 AM] Ahmed: <Media omitted>\n"
            "[12/12/2026, 9:01:00 AM] Sara: one two\n")
        summary = report.summarise(chat)
        self.assertEqual(summary.words_total, 2)
        self.assertEqual(summary.people[0].words, 0)



class ReplyTests(unittest.TestCase):
    def test_only_a_change_of_sender_counts_as_a_reply(self):
        # Ahmed writes twice in a row: that is not a reply from him, and the gap
        # between his own two messages is not a reply time.
        chat = parser.parse_text(SAMPLE)
        gaps = report.reply_minutes(chat.messages)
        # Sara answers ten minutes later, and then not for two days, which is
        # too long to be an answer time and is dropped.
        self.assertEqual(gaps["Sara"], [10.0])
        self.assertEqual(gaps["Ahmed"], [10.0])

    def test_a_gap_longer_than_a_day_is_not_a_reply_time(self):
        chat = parser.parse_text(
            "[01/12/2026, 9:00:00 AM] Ahmed: one\n"
            "[09/12/2026, 9:00:00 AM] Sara: much later\n"
        )
        self.assertEqual(report.reply_minutes(chat.messages), {})

    def test_a_person_who_never_answers_has_no_reply_time(self):
        chat = parser.parse_text("[12/12/2026, 9:00:00 AM] Ahmed: one\n")
        summary = report.summarise(chat)
        self.assertIsNone(summary.people[0].median_reply_minutes)


class EmptyTests(unittest.TestCase):
    def test_a_file_of_notes_only_has_no_numbers(self):
        chat = parser.parse_text("12/12/2026, 9:15 - Ahmed changed the subject to \"x\"\n")
        summary = report.summarise(chat)
        self.assertEqual(summary.total, 0)
        self.assertEqual(summary.people, [])
        self.assertIsNone(summary.busiest_day)
        self.assertIsNone(summary.busiest_hour)

    def test_the_media_count_matches_the_stand_ins(self):
        chat = parser.parse_text(
            "[12/12/2026, 9:00:00 AM] Ahmed: <Media omitted>\n"
            "[12/12/2026, 9:01:00 AM] Ahmed: hello\n"
        )
        summary = report.summarise(chat)
        self.assertEqual(summary.media_total, 1)
        self.assertEqual(summary.people[0].media, 1)


if __name__ == "__main__":
    unittest.main()
