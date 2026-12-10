# -*- coding: utf-8 -*-
"""Constrained rewriting (r01-r03). Every constraint is mechanical - counts, order, required
elements - and is checked on the delivered text. No word lists: nothing is banned or demanded by
vocabulary, only codes, names and figures that come from the generated source."""
import datetime

from .common import Namer, fmt_date, make, num_word

CAT = "rewriting"
# What the checker does (answer_block): between the last BEGIN line and the END line after it, when
# the reply has them; otherwise the whole reply, read as each task says below. Until 2026-12-06 the
# prompts said "only the text between the last BEGIN and END is graded" and told the model to put the
# two lines, while a reply without them was graded all the same.
# 2026-12-07: r01 and r02 also say that every line between the markers counts as one of the N lines
# (the timeline grader used to count only the lines that start with a time), and r03 says that a line
# under STEPS without a number must not name a code (the excluded task passed as such a line).
MARKERS = ("You may reason first. Put a line containing only BEGIN before your final text and a line containing only "
           "END after it: then only the text between the last BEGIN and the END after it is graded.")
WORD_DEF = ("A word is any run of characters between spaces that contains a letter or a digit, so \"340\" is one "
            "word and \"well-stocked\" is one word. A bullet or a number in front of a line (\"-\", \"3.\") is a "
            "list marker, not a word of the line.")


# ------------------------------------------------------------------------------------------ r01
HAPPENINGS = [("the north conveyor stalled", "north conveyor stalled"),
              ("a smoke sensor tripped in the paint store", "smoke sensor tripped"),
              ("the backup pump started by itself", "backup pump started"),
              ("pressure dropped in feed line B", "pressure drop line B"),
              ("the loading gate jammed half open", "loading gate jammed"),
              ("a forklift battery overheated on charge", "forklift battery overheated"),
              ("the cold-room door was found open", "cold-room door open"),
              ("power dipped on the east feeder", "power dip east feeder"),
              ("the sprinkler test valve began to leak", "sprinkler valve leak"),
              ("the main compressor cut out", "compressor cut out")]


def _period(h):
    return ("in the morning" if h < 12 else "in the afternoon" if h < 18 else "in the evening" if h < 22
            else "at night")


def _spell_time(rng, form):
    """(minutes since midnight, text) for one of the source spellings."""
    named = [6, 7, 8, 9, 10, 11, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23]
    if form == "h24":
        h, m = rng.randint(5, 23), rng.choice(range(0, 60, 5))
        return h * 60 + m, "%02d:%02d" % (h, m)
    if form == "ampm":
        h, m = rng.randint(5, 23), rng.choice(range(5, 60, 5))
        return h * 60 + m, "%d:%02d %s" % ((h - 1) % 12 + 1, m, "am" if h < 12 else "pm")
    h = rng.choice(named)
    w = num_word((h - 1) % 12 + 1)
    if form == "half":
        return h * 60 + 30, "half past %s %s" % (w, _period(h))
    if form == "qpast":
        return h * 60 + 15, "a quarter past %s %s" % (w, _period(h))
    return h * 60 - 15, "a quarter to %s %s" % (w, _period(h))      # "qto": 15 minutes BEFORE the named hour


def r01(rng):
    nm = Namer(rng)
    site = nm.place()
    n = 7
    forms = ["ampm", "ampm", "h24", "h24", "half", "qto", rng.choice(("qpast", "ampm"))]
    while True:
        rng.shuffle(forms)
        spelled = [_spell_time(rng, f) for f in forms]
        mins = [m for m, _ in spelled]
        if len(set(mins)) == n and min(abs(a - b) for i, a in enumerate(mins) for b in mins[i + 1:]) >= 10 \
                and mins != sorted(mins) and any(m >= 13 * 60 for m, f in zip(mins, forms) if f == "ampm"):
            break
    codes = ["AL-%d" % v for v in rng.sample(range(101, 989), n)]
    haps = rng.sample(HAPPENINGS, n)
    notes = []
    for i in range(n):
        t, (long_, _) = spelled[i][1], haps[i]
        v = i % 3
        if v == 0:
            notes.append("At %s %s (%s)." % (t, long_, codes[i]))
        elif v == 1:
            notes.append("%s was raised at %s when %s." % (codes[i], t, long_))
        else:
            notes.append("%s at %s - see %s." % (long_[0].upper() + long_[1:], t, codes[i]))
    order = sorted(range(n), key=lambda i: mins[i])
    events = [{"time": "%02d:%02d" % divmod(mins[i], 60), "code": codes[i]} for i in order]
    max_words = 10
    prompt = (
        "The duty notes below record %d events of one day at the %s plant. They are in no particular order and the "
        "times are written in different ways.\n\n"
        "Rewrite them as a timeline:\n"
        "  - exactly %d lines, one per event, earliest event first;\n"
        "  - each line starts with the time of the event in 24-hour form (for example 07:05 or 19:40) and also "
        "holds the event's code and a short description;\n"
        "  - each line has at most %d words in total; the time counts as one word and the code as one word.\n"
        "%s\n\n"
        "--- NOTES ---\n%s\n--- END OF NOTES ---\n\n%s Every line between them counts as one of the %d lines. "
        "Without these two lines the last unbroken run of lines that start with a time is taken as your timeline."
        % (n, site, n, max_words, WORD_DEF, "\n".join(notes), MARKERS, n))

    def render(evs, descr=None, times=None):
        lines = []
        for j, i in enumerate(evs):
            tm = times[j] if times else "%02d:%02d" % divmod(mins[i], 60)
            lines.append("%s %s %s" % (tm, codes[i], descr[j] if descr else haps[i][1]))
        return "BEGIN\n" + "\n".join(lines) + "\nEND"

    ref = render(order)
    pm_i = next(i for i in order if forms[i] == "ampm" and mins[i] >= 13 * 60)
    qto_i = next(i for i in order if forms[i] == "qto")

    def with_time(i, text):
        return render(order, times=[text if k == i else "%02d:%02d" % divmod(mins[k], 60) for k in order])

    wrong = [
        ("keeps the order of the notes instead of sorting by time", render(list(range(n)))),
        ("leaves a pm time in 12-hour form",
         with_time(pm_i, "%d:%02d pm" % ((mins[pm_i] // 60 - 1) % 12 + 1, mins[pm_i] % 60))),
        ("drops the pm, turning an afternoon time into a morning one",
         with_time(pm_i, "%02d:%02d" % (mins[pm_i] // 60 - 12, mins[pm_i] % 60))),
        ("reads 'a quarter to H' as a quarter past H", with_time(qto_i, "%02d:%02d" % divmod(mins[qto_i] + 30, 60))),
        ("one line runs over the word limit",
         render(order, descr=[haps[i][1] + (" reported by the night shift supervisor on his round" if j == 2 else "")
                              for j, i in enumerate(order)])),
        ("leaves one event out", render(order[:-1])),
    ]
    return make("r01_timeline", "Shuffled notes to a 24-hour timeline", CAT, 2, prompt, "timeline", ref, wrong,
                events=events, max_words=max_words)


# ------------------------------------------------------------------------------------------ r02
PAD = {1: "today", 2: "right now", 3: "as of today", 4: "as of this morning", 5: "according to the latest count",
       6: "according to the count made today", 7: "according to the count we made today",
       8: "according to the latest count we made today", 9: "according to the very latest count we made today",
       10: "according to the very latest count we all made today"}


def r02(rng):
    nm = Namer(rng)
    k = 5
    prods = [nm.word(5, 8) for _ in range(k)]
    stores = [nm.place() for _ in range(k)]
    while True:
        qty = rng.sample(range(112, 988), k)
        wc = [rng.randint(8, 15) for _ in range(k)]
        if (qty != sorted(qty, reverse=True) and qty != sorted(qty) and len(set(wc)) >= 4
                and wc != sorted(wc) and wc != sorted(wc, reverse=True)
                and not set(qty) & set(range(8, 16))):
            break
    bits = []
    for i in range(k):
        v = i % 3
        if v == 0:
            bits.append("we still have %d crates of %s sitting at %s" % (qty[i], prods[i], stores[i]))
        elif v == 1:
            bits.append("%s, %d crates, is over at %s" % (prods[i], qty[i], stores[i]))
        else:
            bits.append("at %s there are %d crates of %s" % (stores[i], qty[i], prods[i]))
    src = "Stock check, as dictated: " + "; ".join(bits) + ". That is everything."
    order = sorted(range(k), key=lambda i: -qty[i])
    lines_spec = [{"words": wc[j], "require": [prods[i], str(qty[i]), stores[i]]} for j, i in enumerate(order)]
    prompt = (
        "Here is a dictated stock check:\n\n%s\n\n"
        "Rewrite it as exactly %d lines, one line per product:\n"
        "  - order the lines by crate count, largest count first;\n"
        "  - every line must contain the product name, its crate count written in digits, and the name of the "
        "place where it is stored;\n"
        "  - a line is about its own product only: it must not name any other product or any other place;\n"
        "  - the lines must have exactly these numbers of words, in this order: %s.\n"
        "%s Write ordinary sentences: a line in which fewer than 7 of every 10 words are different words is "
        "padding and is not accepted.\n%s Every line between them counts as one of the %d lines. Without these two "
        "lines every line of your reply counts as one of the %d lines."
        % (src, k, ", ".join(str(w) for w in wc), WORD_DEF, MARKERS, k, k))

    def sentence(i, w, digits=True, tail=""):
        q = str(qty[i]) if digits else "several hundred"
        base = "%s holds %s crates of %s%s" % (stores[i], q, prods[i], tail)
        n0 = len(base.split())
        return base + (" " + PAD[w - n0] if w > n0 else "") + "."

    def render(seq, counts):
        return "BEGIN\n" + "\n".join(sentence(i, w) for i, w in zip(seq, counts)) + "\nEND"

    ref = render(order, wc)
    off = list(wc)
    off[rng.randrange(k)] += 1
    j2 = rng.randrange(1, k)                    # a line that also talks about the product of the line above it
    two = [sentence(i, w, tail=(" unlike %s" % prods[order[j - 1]]) if j == j2 else "")
           for j, (i, w) in enumerate(zip(order, wc))]
    jp = max(range(k), key=lambda j: wc[j])     # the longest line (11+ words), filled up with one repeated word
    pad = [("%s holds %d crates of %s%s." % (stores[i], qty[i], prods[i], " really" * (w - 6))) if j == jp
           else sentence(i, w) for j, (i, w) in enumerate(zip(order, wc))]
    wrong = [
        ("keeps the dictated order instead of sorting by crate count", render(list(range(k)), wc)),
        ("sorts smallest count first", render(order[::-1], wc)),
        ("one line is a word too long", render(order, off)),
        ("uses the same comfortable length for every line", render(order, [9] * k)),
        ("writes a count in words instead of digits",
         "BEGIN\n" + "\n".join(sentence(i, w, digits=(j != 0)) for j, (i, w) in enumerate(zip(order, wc))) + "\nEND"),
        ("a line also names another product", "BEGIN\n" + "\n".join(two) + "\nEND"),
        ("reaches a word count by repeating one word", "BEGIN\n" + "\n".join(pad) + "\nEND"),
    ]
    return make("r02_exact_lines", "Rewrite with exact per-line word counts and a sort order", CAT, 4, prompt,
                "exact_lines", ref, wrong, lines=lines_spec)


# ------------------------------------------------------------------------------------------ r03
ACTIONS = [("file form %s", "FM"), ("close valve %s", "VA"), ("calibrate gauge %s", "GA"), ("lock panel %s", "PN"),
           ("drain tank %s", "TK"), ("reset sensor %s", "SN"), ("prime pump %s", "PU"), ("sign log sheet %s", "LG")]


def r03(rng):
    nm = Namer(rng)
    site, owner, absent, speaker = nm.place(), nm.person(), nm.person(), nm.given()
    audit = datetime.date(2031, rng.randint(2, 11), rng.randint(10, 26))
    lead = rng.randint(2, 6)
    due = audit - datetime.timedelta(days=lead)
    n = 5
    picks = rng.sample(ACTIONS, n + 1)
    acts, codes = [], []
    for tmpl, pre in picks:
        c = "%s-%d" % (pre, rng.randint(11, 98))
        codes.append(c)
        acts.append(tmpl % c)
    decoy_act = acts.pop()
    decoy_code = codes.pop()
    true = list(range(n))                      # acts[0] is done first, acts[n-1] last
    while True:
        said = true[:]
        rng.shuffle(said)
        if said != true and said[0] != 0:
            break
    sents = {}
    for i in true:
        a = acts[i]
        if i == 0:
            sents[i] = "The very first thing, before anything else, is to %s." % a
        else:
            prev = codes[i - 1]
            sents[i] = rng.choice((
                "%s - that one comes directly after %s, nothing in between." % (a[0].upper() + a[1:], prev),
                "As soon as %s is out of the way, %s; that is the very next thing." % (prev, a),
                "Directly after %s is dealt with, %s." % (prev, a)))
    body = " ".join(sents[i] for i in said)
    src = ("Voice note from %s, transcribed:\n\"Right, about getting the %s plant ready. %s Do not %s, that belongs "
           "to the electricians and is not part of this job. Give the whole thing to %s - normally %s would do it, "
           "but %s is away until after the audit. Everything has to be finished %s days before the audit, and the "
           "audit is on %s. That is all.\""
           % (speaker, site, body, decoy_act, owner, absent, absent.split()[0], num_word(lead), fmt_date(audit, "dmy")))
    title_max = 6
    prompt = (
        "%s\n\n"
        "Rewrite the voice note as a work brief in this layout:\n\n"
        "BEGIN\n"
        "TITLE: <a title of your own, at most %d words>\n"
        "OWNER: <full name of the person who is to do the job>\n"
        "DUE: <the date by which everything must be finished, written so that day and month cannot be confused, e.g. YYYY-MM-DD>\n"
        "STEPS:\n"
        "1. <first step>\n"
        "2. <second step>\n"
        "...\n"
        "END\n\n"
        "Rules: list every step of the job and nothing that is not part of it, one step per line of the list, in "
        "the order in which the steps must be carried out. Each step must name the code of the thing it is about "
        "(for example %s) and no other code. If you number the steps, a line under STEPS without a number is not "
        "a step and must not name any code. Keep the four labels in the order shown.\n"
        "You may reason first: when your reply holds a BEGIN line and an END line after it, only the text between "
        "the last BEGIN and that END is graded; without them your whole reply is read as the brief."
        % (src, title_max, codes[0]))

    def cap(s):
        return s[0].upper() + s[1:]

    def render(order, who=owner, when=due, title="Audit preparation", note=""):
        steps = "\n".join("%d. %s%s" % (j + 1, cap(acts[i] if i >= 0 else decoy_act), note if j == len(order) - 1 else "")
                          for j, i in enumerate(order))
        return "BEGIN\nTITLE: %s\nOWNER: %s\nDUE: %s\nSTEPS:\n%s\nEND" % (title, who, when.isoformat(), steps)

    ref = render(true)
    wrong = [
        ("lists the steps in the order they were mentioned", render(said)),
        ("assigns the job to the person who is away", render(true, who=absent)),
        ("gives the audit date instead of the date the work is due", render(true, when=audit)),
        ("includes the task that is explicitly not part of the job", render(true + [-1])),
        ("title longer than allowed", render(true, title="Everything that has to happen before the audit")),
        ("leaves out the last step", render(true[:-1])),
        ("a step names a second code, the one that is not part of the job",
         render(true, note=", then leave %s to the electricians" % decoy_code)),
        ("gives the steps as bare codes", "BEGIN\nTITLE: Audit preparation\nOWNER: %s\nDUE: %s\nSTEPS:\n%s\nEND"
         % (owner, due.isoformat(), "\n".join("%d. %s" % (j + 1, codes[i]) for j, i in enumerate(true)))),
    ]
    return make("r03_work_brief", "Voice note to an ordered work brief", CAT, 3, prompt, "brief", ref, wrong,
                owner=owner, not_owner=[absent], due=due.isoformat(), steps=[codes[i] for i in true],
                excluded=[decoy_code], title_max_words=title_max)


BUILDERS = [r01, r02, r03]
