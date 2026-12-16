/* The page's engine: the same reading and counting rules as the Python package.

   It reads the export in the browser, keeps every line it could not understand
   so the report can say how many there were, and counts per person, per day and
   per hour. Nothing is uploaded: the file is read where it is. */
'use strict';

const INVISIBLE = /[\u200e\u200f\u202a\u202b\u202c\u2066\u2067\u2068\u2069\ufeff]/g;

/* The same numbers in another alphabet, folded to ASCII so a phone set to
   Arabic reads the same as one set to English. Each of these is one code point,
   so a position in the folded line is the same position in the original. */
const DIGITS = /[\u0660-\u0669\u06f0-\u06f9]/g;
const ARABIC_COMMA = /\u060c/g;

function matchable(line) {
  return String(line)
    .replace(DIGITS, (digit) => {
      const code = digit.charCodeAt(0);
      return String(code >= 0x06f0 ? code - 0x06f0 : code - 0x0660);
    })
    .replace(ARABIC_COMMA, ',');
}

const PATTERNS = [
  { name: 'brackets', pattern: /^\[(\d{1,4}[/.\-]\d{1,2}[/.\-]\d{1,4}),?\s+(\d{1,2}:\d{2}(?::\d{2})?\s*(?:[APap]\.?[Mm]\.?|[\u0635\u0645])?)\]\s*([^:]{1,80}?):\s?([\s\S]*)$/d },
  { name: 'dash', pattern: /^(\d{1,4}[/.\-]\d{1,2}[/.\-]\d{1,4}),?\s+(\d{1,2}:\d{2}(?::\d{2})?\s*(?:[APap]\.?[Mm]\.?|[\u0635\u0645])?)\s*[-\u2013]\s*([^:]{1,80}?):\s?([\s\S]*)$/d },
  { name: 'dash', pattern: /^(\d{1,2}[/.\-]\d{1,2}[/.\-]\d{2}),?\s+(\d{1,2}:\d{2}(?::\d{2})?\s*(?:[APap]\.?[Mm]\.?|[\u0635\u0645])?)\s*[-\u2013]\s*([^:]{1,80}?):\s?([\s\S]*)$/d },
];

const SYSTEM_PATTERNS = [
  /^\[(\d{1,4}[/.\-]\d{1,2}[/.\-]\d{1,4}),?\s+(\d{1,2}:\d{2}(?::\d{2})?\s*(?:[APap]\.?[Mm]\.?|[\u0635\u0645])?)\]\s*([\s\S]*)$/d,
  /^(\d{1,4}[/.\-]\d{1,2}[/.\-]\d{1,4}),?\s+(\d{1,2}:\d{2}(?::\d{2})?\s*(?:[APap]\.?[Mm]\.?|[\u0635\u0645])?)\s*[-\u2013]?\s*([\s\S]*)$/d,
];

const SYSTEM_HINTS = ['messages and calls are end-to-end encrypted', 'messages to this chat and calls are now secured',
  'changed the subject', "changed this group's icon", 'changed the group description', 'created group',
  'changed their phone number', 'deleted this message', 'this message was deleted', 'you were added',
  'تمت إضافة', 'غيرت الموضوع', 'غيّرت الموضوع', 'تم حذف هذه الرسالة'];

/* A subject change can carry a colon, which makes it look like a message from
   somebody called "Ahmed changed the subject to". These come from the app only. */
const CHANGE_HINTS = ['changed the subject', "changed this group's icon", 'changed the group description',
  'changed their phone number', 'created group', '\u063a\u064a\u0631\u062a \u0627\u0644\u0645\u0648\u0636\u0648\u0639', '\u063a\u064a\u0651\u0631\u062a \u0627\u0644\u0645\u0648\u0636\u0648\u0639',
  '\u063a\u064a\u0631\u062a \u0635\u0648\u0631\u0629 \u0627\u0644\u0645\u062c\u0645\u0648\u0639\u0629', '\u063a\u064a\u0651\u0631\u062a \u0635\u0648\u0631\u0629 \u0627\u0644\u0645\u062c\u0645\u0648\u0639\u0629'];

const MEDIA_HINTS = ['media omitted', 'image omitted', 'video omitted', 'audio omitted', 'document omitted',
  'sticker omitted', 'gif omitted', 'contact card omitted', '<media omitted>',
  'صورة تم إخفاؤها', 'وسائط تم إخفاؤها'];

function stripMarks(line) {
  return line.replace(INVISIBLE, '').trim();
}

function twoDigitYear(year) {
  if (year >= 100) return year;
  return year < 70 ? 2000 + year : 1900 + year;
}

/* The numbers of a date, and whether the day came first. */
function parseDate(text) {
  const parts = matchable(text).split(/[/.\-]/);
  if (parts.length !== 3) throw new Error('date parts');
  const numbers = parts.map(Number);
  if (numbers.some((value) => Number.isNaN(value))) throw new Error('date numbers');
  const [first, second, third] = numbers;
  if (first > 31 || second > 31) throw new Error('not a date');
  if (parts[0].length === 4) return { year: first, month: second, day: third, dayFirst: true };
  const year = twoDigitYear(third);
  if (first > 12) return { year, month: second, day: first, dayFirst: true };
  if (second > 12) return { year, month: first, day: second, dayFirst: false };
  return { year, month: second, day: first, dayFirst: true };
}

/* Hours, minutes and seconds, with AM/PM read if it is there. */
function parseTime(text) {
  const value = matchable(text).replace(/\./g, '').replace(/[\u202f\u00a0]/g, ' ').trim();
  const match = /^(\d{1,2}):(\d{2})(?::(\d{2}))?\s*([APap][Mm]|[\u0635\u0645])?$/.exec(value);
  if (!match) throw new Error('not a time');
  let hour = Number(match[1]);
  const minute = Number(match[2]);
  const second = Number(match[3] || 0);
  let suffix = (match[4] || '').toUpperCase();
  if (suffix === '\u0635') suffix = 'AM';
  if (suffix === '\u0645') suffix = 'PM';
  if (suffix) {
    if (hour < 1 || hour > 12) throw new Error('not a 12-hour time');
    hour = (hour % 12) + (suffix === 'PM' ? 12 : 0);
  }
  if (hour > 23 || minute > 59 || second > 59) throw new Error('not a real time');
  return { hour, minute, second };
}

function looksLikeSystem(text) {
  const lowered = String(text).toLowerCase();
  return SYSTEM_HINTS.some((hint) => lowered.includes(hint));
}

function looksLikeChange(text) {
  const lowered = String(text).toLowerCase();
  return CHANGE_HINTS.some((hint) => lowered.includes(hint));
}

function looksLikeMedia(text) {
  const lowered = String(text).toLowerCase();
  return MEDIA_HINTS.some((hint) => lowered.includes(hint));
}

/* Which shape this file is in, judged by its first 50 lines. */
function detectPattern(lines) {
  const original = lines.map(stripMarks).filter(Boolean).slice(0, 50);
  const sample = original.map(matchable);
  if (!sample.length) throw new Error('empty');
  let best = null;
  let bestScore = 0;
  PATTERNS.forEach((candidate) => {
    const score = sample.filter((line) => candidate.pattern.test(line)).length;
    if (score > bestScore) { best = candidate; bestScore = score; }
  });
  if (best) return best;
  // A file whose every line is a system note is still an export where nobody
  // wrote anything: it is read, and the report says zero.
  const shapes = [['brackets', 0], ['dash', 1]];
  for (const [name, index] of shapes) {
    if (sample.some((line) => SYSTEM_PATTERNS[index].test(line))) {
      return { name, pattern: PATTERNS[index].pattern };
    }
  }
  throw new Error('shape:' + original[0].slice(0, 80));
}

/* Read the whole export, keeping what did not match instead of dropping it. */
function parseText(text) {
  const lines = String(text).replace(/^\ufeff/, '').split(/\r\n|\n|\r/);
  const shape = detectPattern(lines);
  const chat = { shape: shape.name, messages: [], notes: [], badLines: [], dayFirst: true,
    orderProven: false, ambiguous: 0, totalLines: 0 };
  const votes = { true: 0, false: 0 };
  let current = null;

  lines.forEach((raw, index) => {
    const lineNo = index + 1;
    const line = stripMarks(raw);
    if (!line) return;

    // Match the folded line so the Arabic alphabet reads the same way, then cut
    // the sender and the text out of the original: the person's own digits stay.
    const folded = matchable(line);
    const match = shape.pattern.exec(folded);
    if (match) {
      const [, dateText, timeText] = match;
      const sender = line.slice(match.indices[3][0], match.indices[3][1]);
      const body = line.slice(match.indices[4][0], match.indices[4][1]);
      let date;
      let time;
      try {
        date = parseDate(dateText);
        time = parseTime(timeText);
        checkRealDate(date);
      } catch (problem) {
        chat.badLines.push({ line: lineNo, text: line, reason: 'date or time: ' + problem.message });
        current = null;
        return;
      }
      const at = new Date(Date.UTC(date.year, date.month - 1, date.day, time.hour, time.minute, time.second));
      if (looksLikeChange(sender)) {
        chat.notes.push({ line: lineNo, at, text: (sender + ': ' + body).trim() });
        current = null;
        return;
      }
      const cleanSender = sender.split(/\s+/).join(' ');
      const message = { line: lineNo, at, sender: cleanSender, text: body.trim(),
        isMedia: looksLikeMedia(body) };
      chat.messages.push(message);
      current = message;
      if (date.day > 12 || date.month > 12) {
        chat.orderProven = true;
        votes[String(date.dayFirst)] += 1;
      } else if (date.day !== date.month) {
        chat.ambiguous += 1;
      }
      return;
    }

    // One shape per file: a note in the other shape is a line that could not be
    // read, not something to swallow.
    const system = (chat.shape === 'brackets' ? [SYSTEM_PATTERNS[0]] : [SYSTEM_PATTERNS[1]])
      .map((pattern) => pattern.exec(folded)).find(Boolean);
    if (system) {
      try {
        const date = parseDate(system[1]);
        const time = parseTime(system[2]);
        checkRealDate(date);
        chat.notes.push({ line: lineNo, at: new Date(Date.UTC(date.year, date.month - 1, date.day,
          time.hour, time.minute, time.second)),
          text: line.slice(system.indices[3][0], system.indices[3][1]).trim() });
      } catch (problem) {
        chat.badLines.push({ line: lineNo, text: line, reason: 'date or time: ' + problem.message });
      }
      current = null;
      return;
    }

    // A line that starts with a date and a time is not a wrapped paragraph,
    // whatever shape it is in: the export changed, so say so.
    if (SYSTEM_PATTERNS.some((pattern) => pattern.test(folded))) {
      chat.badLines.push({ line: lineNo, text: line,
        reason: 'a dated line in another shape: this file is in the ' + chat.shape + ' shape' });
      current = null;
      return;
    }

    if (current) {
      // A line with no date is the rest of the message above it.
      current.text = (current.text + '\n' + line).trim();
      return;
    }
    chat.badLines.push({ line: lineNo, text: line, reason: 'no date, and no message above it' });
  });

  chat.dayFirst = votes.true >= votes.false;
  chat.totalLines = chat.messages.length + chat.notes.length + chat.badLines.length;
  return chat;
}

function checkRealDate(date) {
  const probe = new Date(Date.UTC(date.year, date.month - 1, date.day));
  if (probe.getUTCFullYear() !== date.year || probe.getUTCMonth() !== date.month - 1
      || probe.getUTCDate() !== date.day) {
    throw new Error('not a real day');
  }
}

function words(text) {
  return String(text).replace(/\n/g, ' ').split(' ').filter((word) => word.trim()).length;
}

/* How long each person takes to answer somebody else, in minutes. */
function replyGaps(messages) {
  const gaps = new Map();
  for (let index = 1; index < messages.length; index += 1) {
    const previous = messages[index - 1];
    const current = messages[index];
    if (current.sender === previous.sender) continue;
    const minutes = (current.at - previous.at) / 60000;
    if (minutes >= 0 && minutes <= 24 * 60) {
      if (!gaps.has(current.sender)) gaps.set(current.sender, []);
      gaps.get(current.sender).push(minutes);
    }
  }
  return gaps;
}

function median(values) {
  if (!values.length) return null;
  const sorted = values.slice().sort((left, right) => left - right);
  const middle = Math.floor(sorted.length / 2);
  const value = sorted.length % 2 ? sorted[middle] : (sorted[middle - 1] + sorted[middle]) / 2;
  return Math.round(value * 10) / 10;
}

function isoDay(date) {
  return date.getUTCFullYear() + '-' + String(date.getUTCMonth() + 1).padStart(2, '0')
    + '-' + String(date.getUTCDate()).padStart(2, '0');
}

/* Every number the report shows, worked out in one pass. */
function summarise(chat) {
  const summary = { chat, people: [], days: [], hours: new Array(24).fill(0),
    first: null, last: null, media: 0, words: 0, total: chat.messages.length };
  if (!chat.messages.length) return summary;

  chat.messages.forEach((message) => {
    if (!summary.first || message.at < summary.first) summary.first = message.at;
    if (!summary.last || message.at > summary.last) summary.last = message.at;
    if (message.isMedia) summary.media += 1;
    // A stand-in for a photo is written by the app, not by the person.
    if (!message.isMedia) summary.words += words(message.text);
    summary.hours[message.at.getUTCHours()] += 1;
  });

  const perPerson = new Map();
  const perDay = new Map();
  chat.messages.forEach((message) => {
    if (!perPerson.has(message.sender)) perPerson.set(message.sender, []);
    perPerson.get(message.sender).push(message);
    const day = isoDay(message.at);
    if (!perDay.has(day)) perDay.set(day, []);
    perDay.get(day).push(message);
  });

  const gaps = replyGaps(chat.messages);
  perPerson.forEach((messages, sender) => {
    const hours = new Array(24).fill(0);
    messages.forEach((message) => { hours[message.at.getUTCHours()] += 1; });
    let busiestHour = 0;
    hours.forEach((count, hour) => { if (count > hours[busiestHour]) busiestHour = hour; });
    summary.people.push({
      sender,
      messages: messages.length,
      media: messages.filter((message) => message.isMedia).length,
      words: messages.reduce((total, message) => total + (message.isMedia ? 0 : words(message.text)), 0),
      share: messages.length / chat.messages.length,
      busiestHour,
      medianReply: median(gaps.get(sender) || []),
    });
  });
  summary.people.sort((left, right) => right.messages - left.messages || (left.sender < right.sender ? -1 : 1));

  let day = new Date(Date.UTC(summary.first.getUTCFullYear(), summary.first.getUTCMonth(), summary.first.getUTCDate()));
  const last = new Date(Date.UTC(summary.last.getUTCFullYear(), summary.last.getUTCMonth(), summary.last.getUTCDate()));
  while (day <= last) {
    const key = isoDay(day);
    const messages = perDay.get(key) || [];
    summary.days.push({ day: key, messages: messages.length,
      people: new Set(messages.map((message) => message.sender)).size });
    day = new Date(day.getTime() + 86400000);
  }
  return summary;
}

const analyzer = { parseText, summarise, parseDate, parseTime, looksLikeSystem, looksLikeChange,
  looksLikeMedia, matchable, replyGaps, median, isoDay, words, detectPattern };

if (typeof module !== 'undefined' && module.exports) {
  module.exports = analyzer;
}
