/* The page's engine has to agree with the Python package, chat for chat.
   Run with:  node tests/test_analyzer_js.js */
'use strict';

const assert = require('assert');
const path = require('path');

const analyzer = require(path.join(__dirname, '..', 'docs', 'analyzer.js'));
const expected = require(path.join(__dirname, 'expected-chats.json'));

let checks = 0;
function is(actual, want, message) {
  assert.deepStrictEqual(actual, want, message);
  checks += 1;
}

expected.cases.forEach((item) => {
  const chat = analyzer.parseText(item.text);
  const summary = analyzer.summarise(chat);

  is(chat.shape, item.shape, `${item.name}: shape`);
  is(chat.dayFirst, item.day_first, `${item.name}: day first`);
  is(chat.orderProven, item.order_proven, `${item.name}: order proven`);
  is(chat.ambiguous, item.ambiguous, `${item.name}: ambiguous lines`);
  is(summary.total, item.total, `${item.name}: messages`);
  is(summary.media, item.media, `${item.name}: media`);
  is(summary.words, item.words, `${item.name}: words`);
  is(summary.hours, item.hours, `${item.name}: hours`);
  is(summary.people.map((person) => ({ sender: person.sender, messages: person.messages,
    media: person.media, words: person.words, busiest_hour: person.busiestHour,
    median_reply: person.medianReply })), item.people, `${item.name}: people`);
  is(summary.days.map((day) => ({ day: day.day, messages: day.messages, people: day.people })),
     item.days, `${item.name}: days`);
  // The line numbers are compared exactly; the sentence each side writes about
  // the reason is its own, so only its presence is checked.
  is(chat.badLines.map((bad) => bad.line), item.unread.map((bad) => bad.line),
     `${item.name}: unread line numbers`);
  is(chat.badLines.every((bad) => bad.reason.length > 0), true,
     `${item.name}: every unread line says why`);
});

// The rules themselves, on their own.
is(analyzer.parseDate('25/12/2026').dayFirst, true, 'a day above twelve is day first');
is(analyzer.parseDate('12/25/2026').dayFirst, false, 'a month above twelve is month first');
is(analyzer.parseDate('12/12/26').year, 2026, 'a two-digit year is this century');
is(analyzer.parseDate('13/12/2026').dayFirst, true, 'thirteen can only be a day');
is(analyzer.parseDate('12/12/2026').dayFirst, true, 'equal numbers default to day first');
is(analyzer.parseText('13/12/2026, 9:15 - Ahmed: hi\n').orderProven, true,
   'the thirteenth proves the order');
is(analyzer.parseTime('9:15 PM').hour, 21, 'PM is the afternoon');
is(analyzer.parseTime('12:05 am').hour, 0, 'midnight is zero');
is(analyzer.parseTime('21:15').hour, 21, 'a 24-hour time is left alone');

let refused = null;
try { analyzer.parseTime('25:00'); } catch (problem) { refused = problem.message; }
is(refused, 'not a real time', 'an impossible time is refused');

let notAChat = null;
try { analyzer.parseText('milk\neggs\n'); } catch (problem) { notAChat = problem.message.startsWith('shape:'); }
is(notAChat, true, 'a shopping list is refused with its first line');

is(analyzer.looksLikeMedia('<Media omitted>'), true, 'a photo stand-in is media');
is(analyzer.looksLikeMedia('send me the photo'), false, 'asking for a photo is not media');
is(analyzer.looksLikeSystem('Ahmed changed the subject to "Friday"'), true, 'a rename is a system note');

const oneLine = analyzer.parseText('[12/12/2026, 9:00:00 AM] Ahmed: one\n');
is(analyzer.summarise(oneLine).people[0].medianReply, null, 'nobody to answer means no reply time');

const gap = analyzer.replyGaps(analyzer.parseText(
  '[12/12/2026, 9:00:00 AM] Ahmed: one\n[12/12/2026, 9:30:00 AM] Sara: two\n').messages);
is(gap.get('Sara'), [30], 'a reply thirty minutes later is thirty minutes');

console.log(`browser engine: ${checks} checks passed`);
