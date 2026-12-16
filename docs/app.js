/* The page: read a chat export, show the numbers, and show every line that
   could not be read instead of quietly dropping it. */
(function () {
  'use strict';

  const DEMO_TEXT = "[12/12/2026, 9:02:11 AM] Messages and calls are end-to-end encrypted. No one outside of this chat, not even WhatsApp, can read or listen to them.\n[12/12/2026, 9:05:40 AM] Ahmed: \u0635\u0628\u0627\u062d \u0627\u0644\u062e\u064a\u0631 \u064a\u0627 \u062c\u0645\u0627\u0639\u0629\u060c \u0645\u064a\u0639\u0627\u062f \u0627\u0644\u0642\u0639\u062f\u0629 \u064a\u0648\u0645 \u0627\u0644\u062c\u0645\u0639\u0629\u061f\n[12/12/2026, 9:07:12 AM] Sara: \u0623\u064a\u0648\u0629 \u0627\u0644\u062c\u0645\u0639\u0629 \u0623\u062d\u0633\u0646\u060c \u0623\u0646\u0627 \u0641\u0627\u0636\u064a\u0629 \u0628\u0639\u062f \u0627\u0644\u0636\u0647\u0631\n[12/12/2026, 9:09:03 AM] Mona: \u062a\u0645\u0627\u0645\u060c \u0623\u0646\u0627 \u0643\u0645\u0627\u0646 \u0641\u0627\u0636\u064a\u0629\n[12/12/2026, 9:10:44 AM] Ahmed: \u062e\u0644\u0627\u0635 \u0627\u0644\u062c\u0645\u0639\u0629 \u0627\u0644\u0633\u0627\u0639\u0629 \u0666 \u0641\u064a \u0627\u0644\u0628\u064a\u062a\n[12/12/2026, 1:32:20 PM] Sara: <Media omitted>\n[12/12/2026, 1:33:02 PM] Sara: \u062f\u064a \u0635\u0648\u0631\u0629 \u0627\u0644\u0645\u0643\u0627\u0646\u060c \u0641\u064a\u0647 \u062d\u062f \u064a\u0639\u0631\u0641 \u062d\u0627\u062c\u0629 \u0642\u0631\u064a\u0628\u0629\u061f\n[12/12/2026, 1:40:15 PM] Mona: \u0623\u0646\u0627 \u0623\u0639\u0631\u0641 \u0643\u0627\u0641\u064a\u0647 \u0647\u0646\u0627\u0643\u060c \u0647\u0646\u0642\u0639\u062f \u0641\u064a\u0647\n[12/12/2026, 2:01:00 PM] Ahmed: \u062a\u0645\u0627\u0645 \u062c\u062f\u064b\u0627\n[12/12/2026, 2:01:30 PM] Ahmed: \u0647\u062c\u064a\u0628 \u0627\u0644\u062d\u0627\u062c\u0629 \u0645\u0639\u0627\u064a\u0627\n[12/12/2026, 2:02:10 PM] Mona: \u0645\u0627\u0634\u064a\n[14/12/2026, 10:15:00 AM] Sara: \u0635\u0628\u0627\u062d \u0627\u0644\u062e\u064a\u0631\u060c \u0641\u0627\u0636\u0644 \u064a\u0648\u0645\u064a\u0646\n[14/12/2026, 10:20:45 AM] Ahmed: \u0623\u064a\u0648\u0629\u060c \u0623\u0646\u0627 \u062c\u0627\u0647\u0632\n[14/12/2026, 11:05:30 AM] Mona: \u0623\u0646\u0627 \u0647\u062a\u0623\u062e\u0631 \u0634\u0648\u064a\u0629\u060c \u0645\u0645\u0643\u0646 \u0646\u0623\u062c\u0644 \u0646\u0635 \u0633\u0627\u0639\u0629\u061f\n[14/12/2026, 11:30:00 AM] Ahmed: \u0645\u0641\u064a\u0634 \u0645\u0634\u0643\u0644\u0629\u060c \u0666 \u0648\u0646\u0635\n[14/12/2026, 11:31:12 AM] Sara: \u062a\u0645\u0627\u0645\n[15/12/2026, 8:45:00 PM] Sara: \u0634\u0643\u0631\u064b\u0627 \u0639\u0644\u0649 \u0627\u0644\u064a\u0648\u0645\u060c \u0643\u0627\u0646 \u064a\u0648\u0645 \u062c\u0645\u064a\u0644\n[15/12/2026, 8:47:30 PM] Ahmed: \u0631\u0628\u0646\u0627 \u064a\u062e\u0644\u064a\u0643\u064a\u060c \u0627\u0644\u0645\u0631\u0629 \u0627\u0644\u062c\u0627\u064a\u0629 \u0641\u064a \u0645\u0643\u0627\u0646 \u062a\u0627\u0646\u064a\n[15/12/2026, 8:50:00 PM] Mona: \u0623\u0646\u0627 \u0635\u0648\u0631\u062a \u0634\u0648\u064a\u0629 \u0635\u0648\u0631\u060c \u0647\u0628\u0639\u062a\u0647\u0645 \u0628\u0643\u0631\u0629\n[16/12/2026, 9:00:00 AM] Mona: <Media omitted>\n[16/12/2026, 9:00:05 AM] Mona: <Media omitted>\n[16/12/2026, 9:02:00 AM] Sara: \u062d\u0644\u0648\u064a\u0646 \u0623\u0648\u064a\u060c \u0634\u0643\u0631\u064b\u0627\n[16/12/2026, 9:15:00 AM] Ahmed: \u062a\u0633\u0644\u0645 \u0625\u064a\u062f\u0643\n";

  const TEXT = {
    ar: {
      title: 'تحليل شات واتساب',
      lede: 'الصق تصدير المحادثة أو اختار الملف، وشوف مين بيتكلم أكتر وإمتى.',
      lang: 'EN',
      inputHeading: 'المحادثة',
      pick: 'اختار ملف',
      analyse: 'حلّل',
      demo: 'جرّب مثال',
      privacy: 'كل حاجة بتحصل في المتصفح. مفيش أي حاجة بتترفع.',
      resultHeading: 'النتيجة',
      messages: 'رسالة',
      people: 'مشارك',
      days: 'يوم',
      media: 'ميديا',
      words: 'كلمة',
      unread: 'سطر مقروءش',
      daysHeading: 'الأيام',
      hoursHeading: 'الساعات',
      quiet: 'مفيش رسايل',
      median: 'وسيط الرد',
      minuteShort: 'د',
      share: 'من الرسايل',
      unreadHeading: 'سطور مقروءتش',
      unreadMore: (n) => `و${n} سطر كمان`,
      empty: 'مفيش رسالة في الملف ده.',
      patternBrackets: 'الصيغة: [تاريخ، وقت] الاسم: النص',
      patternDash: 'الصيغة: تاريخ، وقت - الاسم: النص',
      orderProven: 'ترتيب اليوم والشهر اتأكد من الملف.',
      orderGuessed: (n) => `الملف مبيوضحش لو اليوم قبل الشهر في ${n} تاريخ، فاتقري يوم/شهر.`,
      foot: 'الفكرة: صيغة التصدير بتتغير، فكل سطر مش قادرين نقراه بنحتفظ بيه ونعدّه بدل ما نرميه.',
      readError: 'مقدرناش نقرا الملف.',
      placeholder: '[12/12/2026, 9:02:11 AM] Ahmed: صباح الخير'
    },
    en: {
      title: 'WhatsApp chat analyzer',
      lede: 'Paste an exported chat or pick the file, and see who actually talks and when.',
      lang: 'ع',
      inputHeading: 'The chat',
      pick: 'Pick a file',
      analyse: 'Analyze',
      demo: 'Try the example',
      privacy: 'Everything runs in the browser. Nothing is uploaded.',
      resultHeading: 'The numbers',
      messages: 'messages',
      people: 'people',
      days: 'days',
      media: 'media',
      words: 'words',
      unread: 'unread lines',
      daysHeading: 'Days',
      hoursHeading: 'Hours',
      quiet: 'nothing said',
      median: 'median reply',
      minuteShort: 'min',
      share: 'of messages',
      unreadHeading: 'Lines that could not be read',
      unreadMore: (n) => `and ${n} more`,
      empty: 'No messages in this file.',
      patternBrackets: 'Format: [date, time] Name: text',
      patternDash: 'Format: date, time - Name: text',
      orderProven: 'Day and month order is proven by the file.',
      orderGuessed: (n) => `The file never shows whether day or month comes first (${n} dates), so it is read day first.`,
      foot: 'The idea: the export format keeps changing, so every line we cannot read is kept and counted instead of dropped.',
      readError: 'That file could not be read.',
      placeholder: '[12/12/2026, 9:02:11 AM] Ahmed: morning all'
    }
  };

  let lang = 'ar';
  let lastSummary = null;

  // The reasons come from the parser in English; the page says them in the
  // language it is reading in. An unknown one is shown as it came.
  const REASONS = {
    ar: {
      'no date, and no message above it': 'مفيش تاريخ، ومفيش رسالة فوقه',
      'not a real day': 'يوم مش موجود في الشهر ده',
      'not a date': 'تاريخ مش مفهوم',
      'date parts': 'التاريخ مش كامل',
      'date numbers': 'التاريخ فيه حروف',
      'not a time': 'وقت مش مفهوم',
      'not a 12-hour time': 'الساعة مش بين 1 و12',
      'not a real time': 'وقت مش موجود'
    },
    en: {}
  };

  function reasonText(bad) {
    const known = REASONS[lang][bad.reason];
    if (known) return known;
    if (bad.reason.indexOf('date or time: ') === 0) {
      const detail = bad.reason.slice('date or time: '.length);
      const inner = REASONS[lang][detail];
      const head = lang === 'ar' ? 'تاريخ أو وقت: ' : 'date or time: ';
      return head + (inner || detail);
    }
    if (bad.reason.indexOf('a dated line in another shape') === 0) {
      return lang === 'ar'
        ? 'سطر بتاريخ بشكل تاني: الملف كله بشكل واحد'
        : 'a dated line in another shape: this file is in one shape';
    }
    return bad.reason;
  }

  const el = (id) => document.getElementById(id);
  const t = () => TEXT[lang];

  function setLang(next) {
    lang = next;
    document.documentElement.lang = lang === 'ar' ? 'ar' : 'en';
    document.documentElement.dir = lang === 'ar' ? 'rtl' : 'ltr';
    document.title = t().title;
    el('title').textContent = t().title;
    el('lede').textContent = t().lede;
    el('lang-button').textContent = t().lang;
    el('lang-button').setAttribute('aria-label', lang === 'ar' ? 'English' : 'العربية');
    el('input-heading').textContent = t().inputHeading;
    el('pick').textContent = t().pick;
    el('analyse').textContent = t().analyse;
    el('demo').textContent = t().demo;
    el('privacy').textContent = t().privacy;
    el('chat').setAttribute('placeholder', t().placeholder);
    el('result-heading').textContent = t().resultHeading;
    el('days-heading').textContent = t().daysHeading;
    el('hours-heading').textContent = t().hoursHeading;
    if (lastSummary) render(lastSummary);
  }

  function stat(value, label) {
    const box = document.createElement('div');
    box.className = 'stat';
    const big = document.createElement('b');
    big.textContent = String(value);
    const small = document.createElement('span');
    small.textContent = label;
    box.appendChild(big);
    box.appendChild(small);
    return box;
  }

  function bar(fraction, extraClass) {
    const wrap = document.createElement('div');
    wrap.className = 'bar' + (extraClass ? ' ' + extraClass : '');
    const fill = document.createElement('i');
    // A day with nothing said gets no bar at all; a small count still gets a
    // visible one, so a drawn bar always means somebody wrote.
    fill.style.width = fraction > 0 ? Math.max(2, Math.round(fraction * 100)) + '%' : '0';
    wrap.appendChild(fill);
    return wrap;
  }

  function row(nameText, countText) {
    const line = document.createElement('div');
    line.className = 'row';
    const name = document.createElement('div');
    name.className = 'name';
    name.textContent = nameText;
    const count = document.createElement('div');
    count.className = 'count';
    count.textContent = countText;
    line.appendChild(name);
    line.appendChild(count);
    return line;
  }

  function showError(message) {
    const box = el('error');
    box.textContent = message;
    box.classList.remove('hidden');
  }

  function render(summary) {
    lastSummary = summary;
    const chat = summary.chat;
    const words = t();
    const error = el('error');
    error.classList.add('hidden');

    const card = el('result-card');
    card.classList.remove('hidden');

    const stats = el('summary');
    stats.textContent = '';
    stats.appendChild(stat(summary.total, words.messages));
    stats.appendChild(stat(summary.people.length, words.people));
    stats.appendChild(stat(summary.days.length, words.days));
    stats.appendChild(stat(summary.media, words.media));
    stats.appendChild(stat(summary.words, words.words));
    stats.appendChild(stat(chat.badLines.length, words.unread));

    const note = el('order-note');
    const shapeLine = chat.shape === 'dash' ? words.patternDash : words.patternBrackets;
    const orderLine = chat.orderProven ? words.orderProven : words.orderGuessed(chat.ambiguous);
    note.textContent = shapeLine + ' · ' + orderLine;

    const people = el('people');
    people.textContent = '';
    if (!summary.total) {
      const empty = document.createElement('p');
      empty.className = 'note';
      empty.textContent = words.empty;
      people.appendChild(empty);
    }
    summary.people.forEach((person) => {
      const share = Math.round(person.share * 100);
      const line = row(person.sender, person.messages + ' ' + words.messages + ' · ' + share + '%');
      if (person.medianReply !== null) {
        const meta = document.createElement('div');
        meta.className = 'count';
        meta.style.gridColumn = '1 / -1';
        meta.style.textAlign = 'start';
        meta.textContent = words.median + ' ' + person.medianReply + ' ' + words.minuteShort;
        line.appendChild(meta);
      }
      line.appendChild(bar(person.share));
      people.appendChild(line);
    });

    const days = el('days');
    days.textContent = '';
    const quiet = summary.days.filter((day) => !day.messages).length;
    el('days-note').textContent = quiet
      ? (lang === 'ar' ? `${quiet} يوم مفيش فيهم ولا رسالة` : `${quiet} of these days had nothing in them`)
      : (lang === 'ar' ? 'كل يوم فيه رسايل' : 'every day here has messages');
    const busiest = Math.max(1, ...summary.days.map((day) => day.messages));
    summary.days.forEach((day) => {
      const countText = day.messages ? day.messages + ' ' + words.messages : words.quiet;
      const line = row(day.day, countText);
      if (!day.messages) line.style.opacity = '0.55';
      line.appendChild(bar(day.messages / busiest, 'day'));
      days.appendChild(line);
    });

    const hours = el('hours');
    hours.textContent = '';
    const topHour = Math.max(1, ...summary.hours);
    summary.hours.forEach((count, hour) => {
      const cell = document.createElement('div');
      cell.className = 'hour';
      const tick = document.createElement('span');
      tick.className = 'tick';
      const fill = document.createElement('i');
      fill.style.height = Math.round((count / topHour) * 34) + 'px';
      tick.appendChild(fill);
      cell.appendChild(tick);
      cell.appendChild(document.createTextNode(String(hour)));
      cell.title = hour + ':00 · ' + count;
      hours.appendChild(cell);
    });

    const unread = el('unread');
    unread.textContent = '';
    if (chat.badLines.length) {
      unread.classList.remove('hidden');
      const heading = document.createElement('div');
      heading.style.fontFamily = 'inherit';
      heading.style.fontWeight = '600';
      heading.textContent = words.unreadHeading;
      unread.appendChild(heading);
      chat.badLines.slice(0, 5).forEach((bad) => {
        const line = document.createElement('div');
        line.textContent = '#' + bad.line + ' · ' + reasonText(bad);
        unread.appendChild(line);
      });
      if (chat.badLines.length > 5) {
        const more = document.createElement('div');
        more.textContent = words.unreadMore(chat.badLines.length - 5);
        unread.appendChild(more);
      }
    } else {
      unread.classList.add('hidden');
    }

    el('foot').textContent = words.foot;
  }

  function analyse(text) {
    if (!text.trim()) {
      showError(t().empty);
      return;
    }
    const chat = analyzer.parseText(text);
    render(analyzer.summarise(chat));
  }

  el('lang-button').addEventListener('click', () => setLang(lang === 'ar' ? 'en' : 'ar'));
  el('analyse').addEventListener('click', () => analyse(el('chat').value));
  el('demo').addEventListener('click', () => {
    el('chat').value = DEMO_TEXT;
    analyse(DEMO_TEXT);
  });
  el('file').addEventListener('change', (event) => {
    const file = event.target.files && event.target.files[0];
    if (!file) return;
    const reader = new FileReader();
    reader.onload = () => {
      el('chat').value = String(reader.result || '');
      analyse(el('chat').value);
    };
    reader.onerror = () => showError(t().readError);
    reader.readAsText(file, 'utf-8');
  });

  // A link can open straight on the example, so the page can be shared as a
  // demo: #example runs the built-in chat, ?lang=en opens in English.
  const params = new URLSearchParams(location.search);
  setLang(params.get('lang') === 'en' ? 'en' : 'ar');
  if (location.hash === '#example') {
    el('chat').value = DEMO_TEXT;
    analyse(DEMO_TEXT);
  }
}());
