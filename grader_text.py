# Code grader for the text-work benchmark. Read JSONL results, grade each by verify_type.
#
# GRADING PRINCIPLE (since the external audit of 2026-12-05; the version of the scoring rules is
# scoring.PROTOCOL_VERSION, this module states none of its own): judge the DELIVERED answer.
#   * Reasoning is not the answer. response_norm cuts every reasoning wrapper it knows.
#   * A response that ends INSIDE its reasoning block (opening tag, no closing tag) follows the one
#     rule both text and reasoning graders share, response_norm.delivered_text: if the generation
#     stopped by itself, what follows the opening tag is the answer and is graded like any other
#     text (the missing closing tag is a formatting quirk) - unless there is text IN FRONT of the
#     tag: then that text is the answer, and a second thought inside the block does not overrule
#     it ("Tokyo / <think> / Hmm. The gala city was Reykjavik" answers Tokyo). If the generation
#     did not finish, nothing was delivered. Until 2026-12-06 this grader failed both cases and
#     grader_reason.py graded both. Graded without its row a response counts as finished, this
#     shape like every other (see grade_one).
#     The same holds when the row, not a tag, says that the text is reasoning: the engine split the
#     reasoning off and returned no answer, and the runner stored that field as the response
#     (response_norm.reasoning_field_only). Finished: graded like any text. Unfinished: nothing
#     delivered - the same generation stored with an inline <think> fails too.
#   * When a response holds several candidates - a draft, then the final JSON - the LAST complete one
#     is the answer (extract_json). The old "earliest parseable structure wins" graded the draft.
#   * A generation that did not finish by itself - cut at the token cap, stopped by the engine with
#     done_reason "length", or aborted by the engine (scoring.stop_kind tells which; the reason names
#     it) - is accepted only when what it delivered is provably the whole answer (see CUT). A draft
#     dug out of an unfinished text is a lottery ticket, not an answer.
#   * Presentation is neither penalised nor rewarded: wrapping words, fences, markup tags, leaked
#     stop tokens, bold marks and accents are ignored; a reasoning dump or a runaway loop is not
#     mistaken for an answer because the expected word occurs somewhere inside it.
#   * Cost: grading is linear in the length of the response (selftest_text.py times 1 MB inputs).
import sys, json, re, unicodedata
from response_norm import delivered_text, reasoning_field_only  # canonical; NOT used by grader.py (coding) - see that module
import scoring

def norm(s):
    return re.sub(r"\s+", " ", str(s).strip().lower())

def plain(s):
    """Lower case with accents folded: 'Reykjavík' is the same city as the passage's 'Reykjavik'."""
    s = unicodedata.normalize("NFKD", str(s))
    return "".join(c for c in s if not unicodedata.combining(c)).lower()

# How an unfinished generation stopped, in words (keys: scoring.stop_kind).
STOPPED = {"cap": "cut at the token cap",
           "length": "stopped by the engine at its length limit",
           "aborted": "aborted by the engine in mid-generation"}

def cut_reason(kind):
    """Reason given when an unfinished generation holds no whole answer; `kind` is scoring.stop_kind."""
    return "%s with no delivered answer" % STOPPED[kind]

# What the graders below return for such a row; grade_one puts in the wording for the row's own
# stop kind (the 4 corpus rows the engine aborted used to read "cut at the token cap" too).
CUT = cut_reason("cap")

_DECODER = json.JSONDecoder()
# Where a JSON object or array can start: "{" then a key or "}", "[" then a value or "]" (whitespace
# as the json module defines it). Any other bracket - "[REDACTED]", "[NAME_1]", "{x}", the braces of
# LaTeX - cannot open a value, raw_decode would reject it on its first character, and it is not
# tried at all.
_JSON_START = re.compile(r'\{[ \t\n\r]*["}]|\[[ \t\n\r]*(?:["{\[\]0-9]|-[0-9I]|null|true|false|NaN|Infinity)')
# Work allowed for parse attempts that FAIL (see json_values): this much per character of text, plus
# the floor; a failed attempt costs _JSON_PARSE_COST per character it parsed plus its end position.
_JSON_WORK_PER_CHAR, _JSON_WORK_FLOOR, _JSON_PARSE_COST = 300, 30000000, 16
# A markup tag such as <response> or </response> (ernie4.5 wraps every answer in that pair), or a
# special token that leaked into the text (<|im_end|>, <|eot_id|>, DeepSeek's end-of-sentence token
# written with the full-width bar U+FF5C). They are wrapping, not words the model added to its
# answer: g_format_rules, g_summary and the one-word graders skip them. Until 2026-12-06 only the
# first kind was known, so "Reykjavik<|im_end|>" failed while "Reykjavik</s>" passed.
# (A token shape that holds the expected ANSWER - "<|bluefinch7|>" - is not wrapping: answer_lines.)
_TAG = re.compile(r"</?[A-Za-z_][\w:.|-]*>|<\|[\w.:\-]+\|>|<\uff5c[^<>\s\uff5c]{1,40}\uff5c>")
# A line that is only a code fence: ``` or ```json. Wrapping as well.
_FENCE_LINE = re.compile(r"^\s*```[\w+.\-]*\s*$")

def json_values(text):
    """Every top-level JSON object / array in `text`, in order of appearance.

    json.JSONDecoder.raw_decode does the parsing, so a bracket inside a string literal is just a
    character. The hand-rolled balancer this replaces counted them: {"a": "x } y", "b": 1} came back
    as "no JSON object" (audit #10.5). A value that parses is skipped as a whole, so the objects
    nested inside it are not reported as separate candidates.

    BOUNDED WORK (2026-12-06). A runaway generation can be one bracket pattern repeated to the
    token cap, and every repeat used to be a parse attempt that ran to the end of the text, or to
    the interpreter's nesting limit, before failing: grading 10,000 "[" against the four JSON
    tests took 16 s of CPU, 3,300 "[1," took 3 s, and the time grew with the square of the
    length. Failed attempts now have a work allowance
    that grows with the length of the text (constants above). An attempt costs what it costs the
    machine: the characters it parsed before failing, and its position in the text, because
    building the error message counts the lines in front of it. An attempt that dies of nesting
    deeper than this interpreter follows (RecursionError) is charged as one that ran to the end of
    the text, which is the most it can be on an interpreter with a deeper stack.
    NOT IDENTICAL ON EVERY PYTHON (review of 2026-12-06). The nesting limit is the interpreter's:
    measured on this workstation, 3.12 gives up between 1,100 and 3,000 open brackets, 3.14
    between 5,000 and 20,000. In between, 3.14 parses on to the first character that is not
    JSON and is charged for that much only. So a text with that many brackets open at once can
    exhaust the allowance on 3.12 and not on 3.14: 3,500 stray "[", then other text, a correct
    array and a megabyte more passes on 3.14 and is "no JSON found" on 3.12. Every stored row
    and every case of selftest_text.py grades the same on both (no stored row has more than 4
    brackets open at once); a fix needs a nesting limit of the grader's own, which it does not
    have.
    The busiest stored text row uses 7% of the allowance (141 broken objects in a loop of 45,000
    characters); a text that exhausts it is bracket noise. The result is then [] - "no JSON
    found" - and not the values seen so far, because the answer is the LAST value and that one
    was not reached. So the limit only ever turns "found something" into "found nothing" (a
    FAIL), never the reverse.
    """
    t, out, i = str(text), [], 0
    work = _JSON_WORK_PER_CHAR * len(t) + _JSON_WORK_FLOOR
    while True:
        m = _JSON_START.search(t, i)
        if not m:
            return out
        try:
            v, end = _DECODER.raw_decode(t, m.start())
        except (ValueError, RecursionError) as e:
            pos = getattr(e, "pos", len(t))
            work -= _JSON_PARSE_COST * (pos - m.start() + 1) + pos
            if work < 0:
                return []
            i = m.start() + 1
            continue
        out.append(v)
        i = end

def extract_json(resp, want=None):
    """The JSON value the model DELIVERED: the last complete top-level object/array in the response
    (of Python type `want` - dict or list - when given), or None.

    Last, not first: a model that drafts, checks itself and then prints the final JSON has answered
    with the final one. Taking the earliest value graded the draft: 11 finished answers failed on a
    list written out while thinking or on a first attempt the model went on to correct (and it is
    what made an unstripped reasoning wrapper so costly). Filtering by type keeps a value of the
    OTHER type from standing in for the answer: a stray "[1]" after an object, an example object
    after an array.

    KNOWN LIMIT, kept on purpose. A later value of the SAME type replaces the answer whatever it
    looks like: an array followed by "Source: [1]" or a markdown checkbox "- [ ]" is graded on that
    trailing array, an object followed by "{}" on the empty object, and fails. A shape filter ("the
    last array OF OBJECTS", "the last object WITH THE KEYS") would pass those, and with them every
    response whose final value has the wrong shape after a draft that had the right one - a false
    pass. The prompts say to output only the JSON; no stored row has either form (0 of 842).
    """
    vals = [v for v in json_values(resp) if want is None or isinstance(v, want)]
    return vals[-1] if vals else None

def sole_json(resp, want):
    """`resp` IS one JSON value of type `want` and nothing else (a ``` fence around it is allowed)."""
    t = str(resp).strip()
    if len(t) >= 6 and t.startswith("```") and t.endswith("```"):
        # the text between the fences, minus a language word: what the regex
        # ```[A-Za-z]*\s*(.*?)\s*``` captured. On a text that opens with a fence and never closes
        # it the regex tried every way of dividing each blank run among its three parts: 2,000
        # blank characters after the fence took 35 s of CPU, ten times the time for 1,000.
        t = t[3:-3]
        k = 0
        while k < len(t) and t[k].isascii() and t[k].isalpha():
            k += 1
        t = t[k:].strip()
    try:
        v = json.loads(t)
    except (ValueError, RecursionError):
        return None
    return v if isinstance(v, want) else None

def _json_answer(resp, want, cut):
    # A cut-off generation never finished its turn, so "the last JSON value in the text" would be
    # whatever draft happened to be complete when the budget ran out (Sage-A1.5 passed t07 on a draft
    # inside 52k characters of unfinished reasoning). Only a text that is the JSON value, whole and
    # alone, shows that the answer itself was delivered.
    return sole_json(resp, want) if cut else extract_json(resp, want)

def g_label(test, resp, cut=False):
    def canon(s):
        return " " + re.sub(r"[^a-z ]", " ", norm(s).replace("_", " ")).strip() + " "
    def line_canon(s):
        return " ".join(canon(s).split())
    labels = {line_canon(l): l for l in test["labels"]}
    # (blank lines are skipped before the regexes, not after: a megabyte of line breaks is a common runaway)
    lines = [c for c in (line_canon(ln) for ln in str(resp).splitlines() if ln and not ln.isspace()) if c]
    best = None
    if cut:
        if len(lines) != 1 or lines[0] not in labels:
            return False, CUT
        best = labels[lines[0]]
    elif lines and lines[-1] in labels:
        # the response closes with a line that is a label and nothing else: that is the answer
        best = labels[lines[-1]]
    elif lines and lines[0] in labels and all(c == lines[0] or c not in labels for c in lines):
        # ANSWER FIRST, EXPLANATION AFTER ("negative\nRationale: ... no positive or neutral balance").
        # The fallback below takes the last label MENTIONED, so it read the answer out of the
        # rationale: Eikos-27B failed t01 and t03 with the right label on line one.
        # Only when no OTHER label stands on a line by itself: "positive\nnegative\nneutral\n\nThe
        # answer is: negative" opens with the option list echoed, not with an answer, and the first
        # line of a list is whatever the prompt named first (2026-12-06: that shape was read as
        # "positive" - and "negative\npositive\nneutral\n\nThe answer is: positive" as a pass).
        best = labels[lines[0]]
    else:
        # no line is a bare label ("Sentiment: negative", a sentence): last label mentioned, as before
        r = canon(resp)
        bestpos = -1
        for l in test["labels"]:
            key = canon(l)
            pos = r.rfind(key.strip().join([" ", " "]))
            if pos > bestpos:
                bestpos, best = pos, l
        if best is not None:
            denied = _label_denied_or_hedged(resp, test["labels"], best, canon)
            if denied:
                return False, denied
    if best is None:
        return False, "no label found"
    return (best.lower() == test["expected_label"].lower(), "got '%s' expected '%s'" % (best, test["expected_label"]))

# The last label MENTIONED is the answer only when the mention does not deny or hedge it (external
# audit of 2026-12-11, 6.2): "not negative" and "positive or negative" were read as "negative".
# Read on the LINE of that mention, at the words right next to it - never in the reasoning above
# it: a check over the whole response failed a real answer ("No need to consider neutral or
# positive here.negative", laguna-xs-2.1 t01). Contractions arrive split by canon ("isn't" ->
# "isn t").
_LABEL_NOT = {"not", "never", "isnt", "arent", "wasnt", "werent", "dont", "doesnt", "didnt", "cant",
              "cannot", "wont", "nor"}
_LABEL_NOT_STEM = {"isn", "aren", "wasn", "weren", "don", "doesn", "didn", "can", "won", "couldn", "shouldn",
                   "wouldn", "hasn", "haven"}

def _label_denied_or_hedged(resp, labels, best, canon):
    """None, or the reason why the last mention of the label `best` is no answer: a negation right
    in front of it, or another label joined to it by "or" ("positive or negative", "negative or
    positive"). `canon` is g_label's own folding of a text."""
    key = " ".join(canon(best).split())
    others = [" ".join(canon(o).split()) for o in labels if " ".join(canon(o).split()) != key]
    for ln in reversed(str(resp).splitlines()):
        c = " " + " ".join(canon(ln).split()) + " "
        pos = c.rfind(" " + key + " ")
        if pos < 0:
            continue
        before = c[:pos].split()
        if before and (before[-1] in _LABEL_NOT or (before[-1] == "t" and len(before) > 1 and before[-2] in _LABEL_NOT_STEM)):
            return "the last label mentioned is denied: '%s'" % " ".join(ln.split())[-80:]
        head, tail = c[:pos + 1], c[pos + len(key) + 1:]      # " ... " up to the mention / from behind it
        joined = any(head.endswith(" %s or " % o) or tail.startswith(" or %s " % o) for o in others)
        if joined:
            return "the last label mentioned is one of two joined by 'or': '%s'" % " ".join(ln.split())[-80:]
        return None
    return None

def g_json_fields(test, resp, cut=False):
    obj = _json_answer(resp, dict, cut)
    if not isinstance(obj, dict):
        return False, CUT if cut else "no JSON object"
    exp, ft = test["expected"], test["field_types"]
    for k, typ in ft.items():
        if k not in obj:
            return False, "missing field %s" % k
        v, e = obj[k], exp[k]
        if typ == "exact":
            if norm(v) != norm(e):
                return False, "%s: '%s' != '%s'" % (k, v, e)
        elif typ == "name_substr":
            if norm(e) not in norm(v):
                return False, "%s: '%s' lacks '%s'" % (k, v, e)
        elif typ == "number":
            try:
                fv = float(re.sub(r"[^0-9.\-]", "", str(v)))
            except Exception:
                return False, "%s not a number: %s" % (k, v)
            if abs(fv - float(e)) > 0.01:
                return False, "%s: %s != %s" % (k, fv, e)
    return True, "ok"

def _plain_word(w):
    """The letters a word opens with, lower case: "It's" -> "it", "Eighteen-hour" -> "eighteen"."""
    k = 0
    while k < len(w) and w[k].isalpha():
        k += 1
    return w[:k].lower()

def _ordinary_use(rule, words, i):
    """Is words[i] - a banned NAME that is also an ordinary word - used as the ordinary word here?

    The prompt of t04 bans proper nouns; "may" is on the list for the month the paragraph names.
    The modal verb is the same four letters and no proper noun: "- May run eighteen hours on
    battery" names no month (third report of the external auditor, 2026-12-06, finding 6.1; the
    grader failed it). Telling the two apart is done with closed lists from the test definition
    (`ordinary_use`), never by guessing at a word, and it leans to the name - a wrongly passed
    month is worse than a wrongly failed modal:
      * a capital letter inside a bullet is the name ("Ships worldwide, May onward"); only a
        lower-case occurrence or the first word of the bullet can be the ordinary word;
      * after a word of `never_after` it is the name ("in may", "from may", "the may launch");
      * it must be followed by a word of `then` (verbs a modal takes: "may run", "may be"), with
        nothing but words of `with` in between ("may not last", "may also vary"). Any other word
        behind it - "May launch", "May ship date", "May" at the end - leaves it the name.
    """
    w = words[i]
    if i and not w[:1].islower():
        return False
    if i and _plain_word(words[i - 1].rstrip(".,;:!?")) in rule.get("never_after", ()):
        return False
    if w[-1:] in ".,;:!?":
        return False                          # punctuation right behind it: nothing follows in its clause
    j = i + 1
    while j < len(words) and words[j].lower() in rule.get("with", ()):
        j += 1
    return j < len(words) and words[j].rstrip(".,;:!?").lower() in rule.get("then", ())

def g_format_rules(test, resp, cut=False):
    if cut:
        # three bullets followed by the cut are not known to be the whole answer (Fara1.5-4B was cut
        # inside its third bullet); nothing here can show the list was finished
        return False, CUT
    lines = [ln.strip() for ln in str(resp).splitlines() if ln.strip()]
    bullets = [ln for ln in lines if ln.startswith("- ")]
    if len(bullets) != test["n_bullets"]:
        return False, "%d bullets != %d" % (len(bullets), test["n_bullets"])
    # "Output only the three bullets." Lines that are not bullets used to be dropped before any check,
    # so the cell could be passed by 49k characters of unfinished reasoning that happened to hold
    # exactly three "- " lines (Qwen3.5-9B-Kimi-k3-Distilled), or by chatter naming every banned term.
    # This rule and the removal of "oled" from banned_terms go together: without it, dropping "oled"
    # turns a second reasoning dump (darwin-36b-opus) into a pass.
    # A line that is only a markup tag (<response>, the wrapper ernie4.5 puts round every answer), a
    # leaked stop token or a code fence is not text the model added, so it does not count.
    extra = [ln for ln in lines if not ln.startswith("- ") and _TAG.sub("", ln).strip() and not _FENCE_LINE.match(ln)]
    if extra:
        return False, "text besides the bullets: %s" % extra[0][:80]
    banned = [b.lower() for b in test["banned_terms"]]
    ordinary = test.get("ordinary_use") or {}
    for ln in bullets:
        body = ln[2:].strip()
        words = body.split()
        if len(words) > test["max_words"]:
            return False, "bullet > %d words: %s" % (test["max_words"], body)
        low = body.lower()
        for b in banned:
            if not re.search(r"\b" + re.escape(b) + r"\b", low):
                continue
            if b in ordinary:
                # a name that is also an ordinary word (see _ordinary_use): banned unless EVERY
                # occurrence in the bullet is the ordinary word
                at = [i for i, w in enumerate(words) if re.search(r"\b" + re.escape(b) + r"\b", w.lower())]
                if at and all(words[i].rstrip(".,;:!?").lower() == b and _ordinary_use(ordinary[b], words, i) for i in at):
                    continue
            return False, "banned term '%s' in: %s" % (b, body)
        if not words or not words[0][:1].isupper():
            return False, "first word not capitalized: %s" % body
    # Rule (c) of the prompt: "the first word after '- ' is a capitalized VERB". Capitalisation is
    # checked above; that the word is a verb was not checked at all, so "- Laptop features a
    # 14-inch OLED screen" passed (third report of the auditor, finding 6.1). A grader without a
    # dictionary cannot tell that an unknown word is a verb, and it does not guess: it rejects a
    # first word only when it is on the closed list of the test definition (`first_word_not_verb`:
    # articles, pronouns, determiners, number words; prepositions, conjunctions and the adverbs
    # there / here / also; the nouns of the source paragraph - laptop, device, screen, battery,
    # OLED. The list is written and explained in build_tests_text.py).
    # (A first word that starts with a digit, "14-inch OLED display", has no capital and failed
    # above.) Checked after everything else, so that the reason of an answer that already failed
    # does not change.
    # Fourth external review, 2026-12-08 (finding 3.7.1: "Computer offers", "Machine delivers",
    # "Unit ships" passed). The list is no longer grown probe by probe: every first word of every
    # stored t04 bullet was classified by hand, and the test definition holds the result in two
    # closed lists - `first_word_not_verb` (now also the adjectives and nouns the stored answers
    # open a bullet with, the product nouns of the review and their neighbours) and
    # `first_word_verbs` (the verb forms the stored answers use). See first_word_class.
    # WHAT THIS CHECK CANNOT KNOW: a word on neither list has never been seen, and whether it is a
    # verb is not guessed - it passes, as before, a verb and a noun alike (the invented words
    # "Zorbs ..." and "Zorblet offers ..." stand for them in the selftests), and selftest_text.py
    # prints a WARNING that names the word and the model when a stored answer passes with such a
    # word, so the pass is not published unseen. (From the fourth review to the fifth, 2026-12-09,
    # that selftest failed instead and stopped the publication; the warning stops nothing.)
    # The word can then be classified by hand in build_tests_text.py: a verb goes on
    # `first_word_verbs` and changes no verdict; a word that is no verb goes on
    # `first_word_not_verb` and fails the answer that passed - a change of the rules, which takes
    # a new protocol version (the comment in build_tests_text.py says how; selftest_text.py holds
    # that list against the list of the version it was last changed in). And a word of
    # `first_word_verbs` used as a noun passes ("Features include ...", "Display measures ..."):
    # one word is read, not the sentence.
    not_verbs = test.get("first_word_not_verb")
    if not_verbs:
        for ln in bullets:
            if _plain_word(ln[2:].split()[0]) in not_verbs:
                return False, "first word is not a verb: %s" % ln[2:].strip()
    return True, "ok"

def first_word_class(test, word):
    """How the test definition classifies `word` as the first word of a bullet: "not a verb" (it
    is on `first_word_not_verb`: g_format_rules fails the bullet), "verb" (on `first_word_verbs`)
    or None - a word nobody has classified, which g_format_rules passes because it does not guess.
    Read by its letters, lower case, as g_format_rules reads it ("It's" -> "it"). The two lists
    are a hand classification of what the stored answers hold (build_tests_text.py);
    selftest_text.py uses this function to find stored first words that are on neither."""
    w = _plain_word(str(word))
    if w in (test.get("first_word_not_verb") or ()):
        return "not a verb"
    if w in (test.get("first_word_verbs") or ()):
        return "verb"
    return None

def unclassified_first_words(test, resp):
    """The first words of the bullets of `resp` that first_word_class knows nothing about, in
    order; [] for a test without the two lists. A bullet that opens with no letter (a digit, a
    quote: it has no capital and fails) or with a banned term (it fails on the term) needs no
    classification and is left out."""
    if not test.get("first_word_not_verb") and not test.get("first_word_verbs"):
        return []
    banned = set(b.lower() for b in test.get("banned_terms") or ())
    out = []
    for ln in str(resp).splitlines():
        ln = ln.strip()
        if not ln.startswith("- ") or not ln[2:].split():
            continue
        first = ln[2:].split()[0]
        if not _plain_word(first) or first.strip(".,;:!?\"'()").lower() in banned:
            continue
        if first_word_class(test, first) is None:
            out.append(first)
    return out

# One-word answers (t05 "just the city name", t09 "one word only").
# The check used to be `expected in response`, anywhere. That passed a wrong answer ("...it is
# impossible to determine the exact city" - the passage it quotes names Reykjavik), a model that
# printed the word and then looped the passage for 16000 tokens, and every reasoning dump. What the
# prompt asks for is an answer, so the word has to be where an answer is:
#   - the response ENDS with it ("Reykjavik", "Answer: Reykjavik", "The city name is Reykjavik.",
#     untagged reasoning that closes with the word), or
#   - its FIRST line is the word and nothing else (answer first, a "Rationale:" paragraph after).
# Wrapping words, quotes, bold marks, a <response> tag and the accent in "Reykjavík" are presentation
# and do not matter. A word that is merely mentioned along the way is not an answer.
# A runaway loop that opens or closes with the word is left to `cut`: a loop runs until the token
# cap stops it, so the row's token count is the signal - a caller that passes no `row` cannot see it.
def answer_lines(resp, words=()):
    """Non-empty lines of the response with markup tags dropped, accents folded, lower case.

    `words` are the expected answers, folded the same way. A token shape whose content IS one of
    them - "<|bluefinch7|>", "The codename is <|Reykjavik|>" - is the answer written in token
    brackets, not a stop token that leaked: its content stays. (Review of 2026-12-06: when leaked
    tokens became wrapping, such an answer was dropped with them and failed.) The same for an
    opening tag whose name IS one of them, "<Reykjavik>" (external audit of 2026-12-11, 6.2: it was
    dropped as an HTML tag); a closing tag stays wrapping."""
    def wrapping(m):
        t = m.group(0)
        if t[1] in "|\uff5c":                         # <|...|> or its full-width spelling, not <tag>
            inner = t[2:-2]
            if inner.lower() in words or (not inner.isascii() and plain(inner) in words):
                return " " + inner + " "
        elif t[1] != "/":                              # <Reykjavik>: the answer in angle brackets
            inner = t[1:-1]
            if inner.lower() in words or (not inner.isascii() and plain(inner) in words):
                return " " + inner + " "
        return " "
    out = []
    for ln in _TAG.sub(wrapping if words else " ", str(resp)).splitlines():
        if not ln or ln.isspace():
            continue
        ln = " ".join(plain(ln).split())
        if re.search(r"[a-z0-9]", ln):
            out.append(ln)
    return out

def _is_word(line, word):
    """`line` is `word` and nothing else once the punctuation round it is dropped ("**reykjavik.**").
    Same result as re.sub(r"^[\\W_]+|[\\W_]+$", "", line) == word, which walked every run of
    punctuation once per character of the run ("x" + 8,000 dashes + "y" took 0.23 s of CPU, and
    four times that for twice as many)."""
    i, j = 0, len(line)
    while i < j and not line[i].isalnum():
        i += 1
    while j > i and not line[j - 1].isalnum():
        j -= 1
    return line[i:j] == word

# A word right in front of the answer that denies it: "not Reykjavik", "Tokyo, not Reykjavik" (external
# audit of 2026-12-11, 6.2: both passed). The line is folded by answer_lines (lower case, one blank).
_DENIES_WORD = r"(?<!\bnot )(?<!\bnever )(?<!n't )(?<!n\u2019t )(?<!\bnor )"

def _ends_with_word(line, word):
    return re.search(r"(?<![a-z0-9])" + _DENIES_WORD + re.escape(word) + r"[\W_]*$", line) is not None

# A later line that opens with a word of self-correction takes the first line back: "Reykjavik" /
# "Wait, no, Tokyo" is no answer of Reykjavik (external audit of 2026-12-11, 6.2: it passed on the
# rule "the first line is the word"). Only at the head of the line: a rationale that merely uses
# "actually" somewhere ("The gala actually took place there.") does not.
_CORRECTS_LINE = re.compile(r"[\W_]*(?:no[\s,]+wait|wait|actually|correction|sorry|oops|scratch that|i mean|i meant"
                            r"|make that|hmm+|no(?=\s*[,.;:!]))\b")

def _word_answer(test, resp, cut, miss):
    words = [" ".join(plain(e).split()) for e in test["expected"]]
    lines = answer_lines(resp, words)
    if cut:
        # cut at the cap: only the bare word shows that the answer came out whole ("BLUE" did not)
        if len(lines) == 1 and any(_is_word(lines[0], w) for w in words):
            return True, "ok"
        return False, CUT
    corrected = any(_CORRECTS_LINE.match(ln) for ln in lines[1:])
    if lines and any(_ends_with_word(lines[-1], w) or (_is_word(lines[0], w) and not corrected) for w in words):
        return True, "ok"
    if any(w in plain(resp) for w in words):
        return False, "%s is mentioned but is not the answer given: ...%s" % (test["expected"], " ".join(lines[-1:])[-70:])
    return False, miss % test["expected"]

def g_qa(test, resp, cut=False):
    return _word_answer(test, resp, cut, "none of %s in answer")

def g_summary(test, resp, cut=False):
    if cut:
        return False, CUT  # a summary that stops at the cut is not known to be finished
    # Markup tags, leaked stop tokens and fence lines are wrapping, not words of the summary: counted,
    # they made a 60-word summary inside <response> ... </response> a 62-word one. (Tags are taken
    # out without leaving a blank, so a tag glued to a word changes no count: "week.</s>" is one word.)
    body = "\n".join(ln for ln in _TAG.sub("", str(resp)).splitlines() if not _FENCE_LINE.match(ln))
    body = re.sub(r"^\s*summary\s*:\s*", "", body.strip(), flags=re.I)
    wc = len(body.split())
    if wc > test["max_words"]:
        return False, "%d words > %d" % (wc, test["max_words"])
    if wc < test["min_words"]:
        return False, "%d words < %d" % (wc, test["min_words"])
    low = norm(body)
    for kw in test["required"]:
        if kw.lower() not in low:
            return False, "missing keyphrase '%s'" % kw
    return True, "ok"

_PLACEHOLDER = re.compile(r"\[[A-Za-z]+_\d+\]")

def _ph_key(k):
    """'[PER_1]', 'PER_1' and '[per_1] ' name the same placeholder. The brackets are how the token is
    written inside the text; a mapping keyed 'PER_1' carries exactly the same information, so it is
    not marked down for it (17 otherwise exact mappings are written that way)."""
    return re.sub(r"[\[\]\s]", "", str(k)).upper()

def g_ner(test, resp, cut=False):
    obj = _json_answer(resp, dict, cut)
    if not isinstance(obj, dict):
        return False, CUT if cut else "no JSON object"
    for k in ("anonymized", "mapping", "deanonymized"):
        if k not in obj:
            return False, "missing %s" % k
    if norm(obj["deanonymized"]) != norm(test["original_text"]):
        return False, "deanonymized != original"
    anon = str(obj["anonymized"])
    anon_low = anon.lower()
    for ent in test["gold_entities"]:
        if ent.lower() in anon_low:
            return False, "entity not masked: %s" % ent
    if not isinstance(obj["mapping"], dict) or not obj["mapping"]:
        return False, "empty mapping"
    ph = set(_PLACEHOLDER.findall(anon))
    if len(ph) < len(test["gold_entities"]):
        return False, "only %d placeholders < %d entities" % (len(ph), len(test["gold_entities"]))
    # THE ROUND TRIP (audit #10.1). `deanonymized` is compared with a sentence the model has verbatim
    # in its prompt, so on its own it shows only that the model can copy. The task is that the
    # mapping takes `anonymized` back to the original, and until now the mapping was never read:
    # "[PER_1]" -> "Dr. Elena Vasquez" next to "Dr. [PER_1] joined ..." rebuilds "Dr. Dr. Elena
    # Vasquez" and passed (20 such cells). Substitute and compare.
    table = {_ph_key(k): str(v) for k, v in obj["mapping"].items()}
    rebuilt = _PLACEHOLDER.sub(lambda m: table.get(_ph_key(m.group(0)), m.group(0)), anon)
    a, b = norm(rebuilt), norm(test["original_text"])
    if a != b:
        i = next((j for j in range(min(len(a), len(b))) if a[j] != b[j]), min(len(a), len(b)))
        return False, "mapping does not rebuild the original: ...%s" % a[max(0, i - 12):i + 40]
    return True, "ok"

def g_triples(test, resp, cut=False):
    arr = _json_answer(resp, list, cut)
    if not isinstance(arr, list):
        return False, CUT if cut else "no JSON array"
    pred = set()
    for t in arr:
        if isinstance(t, dict):
            pred.add((norm(t.get("subject", "")), norm(t.get("relation", "")), norm(t.get("object", ""))))
    gold = set((g["subject"], g["relation"], g["object"]) for g in test["gold_triples"])
    missing = gold - pred
    if missing:
        return False, "missing triples: %s" % sorted(missing)   # sorted: same reason text on every run
    if len(pred) > len(gold) + test.get("max_extra", 1):
        return False, "too many triples: %d" % len(pred)
    return True, "ok"

def g_needle(test, resp, cut=False):
    return _word_answer(test, resp, cut, "needle %s not found")

# An address: something@host.tld. Written with a one-character look-behind instead of "[\w.+-]+@":
# it finds an address in exactly the same texts, but the open-ended prefix made the search walk
# every run of letters once per letter of the run.
EMAIL = re.compile(r"(?<=[\w.+-])@[\w-]+\.[\w.-]+")
# A phone number: not a date written the ISO way ("2026-05-01" was "phone pattern remains"; external
# audit of 2026-12-11, 6.2), and never begun in the middle of a run of digits (where the date rule
# would not see the date). A date glued to more digits ("2026-05-0123") is read as before.
PHONE = re.compile(r"(?<!\d)(?!\d{4}-\d{2}-\d{2}(?!\d))\+?\d[\d\s().\-]{7,}\d")

# A required fact used to be checked with a bare `fact.lower() in text`, which made the redaction test
# reject the o'clock time written any other way: the fact is "3 PM", and a model that wrote "3:00 PM"
# was failed for "missing fact" even though it had kept the fact perfectly. That hit 10 models across
# the matrix, so it was a systematic false NEGATIVE rather than a one-off.
# The tolerance below is deliberately narrow - ONLY whole-hour clock times, both directions. Loosening
# the match in general would risk false POSITIVES, which are far more damaging to a benchmark than a
# false negative: a wrong pass silently inflates a score with nothing to notice it later.
#
# 2026-12-05 (audit #10.2): the same false negative, one size up. The prompt orders a rewrite "in a
# formal register" AND "preserve all non-PII facts"; the models that actually rewrote produced
# "second-quarter budget" and "15:00" and were failed for it (21 cells), while a copy of the source
# with tokens pasted in passed. The other spellings of a fact are now listed, fact by fact, in the
# test definition (`fact_forms`, see build_tests_text.py) where they can be read and argued with -
# the grader stays generic and still knows nothing about quarters. A form is the SAME fact in other
# words; "3:30 PM", "Q3 budget" and "quarterly budget" are different facts and match nothing.
_HOUR = re.compile(r"^(\d{1,2})(?::00)?\s*([ap]\.?m\.?)$", re.I)

def fact_present(fact, text_lower, forms=()):
    """Is `fact` stated in `text_lower`? `forms`: regexes (lower case) for other spellings of it."""
    if any(re.search(p, text_lower) for p in forms):
        return True
    f = fact.strip().lower()
    m = _HOUR.match(f)
    if not m:
        return f in text_lower
    # Hour facts go through the regex ONLY - not the substring test as well. Plain `"3 pm" in text`
    # also fires on "23 pm", a false POSITIVE the substring check has always had; \b closes it while
    # still accepting "3 pm", "3:00 pm", "3pm", "3:00pm" and the "3 p.m." spelling for the same hour.
    # A leading zero is the same hour ("03:00 PM"). The look-behinds refuse a digit, and a ":" or
    # "." that follows a digit, so that the minutes of "10:03 PM" are not read as the hour 3. After
    # a WORD the same characters are punctuation: "Time:3 PM" and "Friday.3 PM" state the hour
    # (review of 2026-12-06: refusing every ":" and "." failed those).
    hour, mer = m.group(1), m.group(2).replace(".", "")
    alt = re.compile(r"(?<!\d)(?<!\d[:.])0?%s(?::00)?\s*%s\.?m\.?\b" % (re.escape(hour.lstrip("0") or "0"), mer[0]), re.I)
    return bool(alt.search(text_lower))

def g_redact(test, resp, cut=False):
    obj = _json_answer(resp, dict, cut)
    if not isinstance(obj, dict):
        return False, CUT if cut else "no JSON object"
    for k in ("redacted_text", "entities_removed", "word_count"):
        if k not in obj:
            return False, "missing %s" % k
    rt = str(obj["redacted_text"]); rtl = rt.lower()
    # (see fact_present above for why the required-fact check is not a bare substring test)
    for pii in test["gold_pii"]:
        if pii.lower() in rtl:
            return False, "PII leaked: %s" % pii
    if EMAIL.search(rt):
        return False, "email pattern remains"
    if PHONE.search(rt):
        return False, "phone pattern remains"
    # An entry covers a PII string when it CONTAINS it ("client ID 88321" covers "88321"). The test
    # used to run the other way round as well (`entry in pii`), and the empty string is contained in
    # everything: entities_removed [""] was credited with all four. No real answer needed that
    # direction, so it is gone rather than patched.
    er = [norm(x) for x in obj["entities_removed"]] if isinstance(obj["entities_removed"], list) else []
    overlap = sum(1 for p in test["gold_pii"] if any(norm(p) in e for e in er))
    if overlap < 3:
        return False, "entities_removed covers %d/4 PII" % overlap
    try:
        wc = int(obj["word_count"])
    except Exception:
        return False, "word_count not int"
    actual = len(rt.split())
    if abs(wc - actual) > 2:
        return False, "word_count %d != actual %d" % (wc, actual)
    forms = test.get("fact_forms") or {}
    for f in test["required_facts"]:
        if not fact_present(f, rtl, forms.get(f, ())):
            return False, "missing fact: %s" % f
    # "...by replacing each with the literal token [REDACTED]". Nothing checked that the token was
    # used: a text with the PII simply deleted passed, and so did every answer that dropped the
    # client-ID sentence or wrote "the individual" for the name. `min_tokens` (test definition) is
    # one per PII item of the source. Checked last so that older reasons keep their meaning.
    token = test.get("redaction_token")
    if token:
        need, have = int(test.get("min_tokens", 1)), rt.count(token)
        if have < need:
            return False, "%d %s token(s) for %d PII items" % (have, token, need)
    return True, "ok"

GRADERS = {"label": g_label, "json_fields": g_json_fields, "format_rules": g_format_rules, "qa": g_qa,
           "summary": g_summary, "ner_roundtrip": g_ner, "triples": g_triples, "needle": g_needle, "redact": g_redact}

def grade_one(test, resp, row=None):
    """(ok, reason) for one response.

    `row` is the full JSONL record the response came from, or None when only the text is known. It is
    used for one thing: scoring.stop_kind(row), i.e. whether the generation finished by itself and,
    if not, how it stopped (token cap / done_reason length / aborted by the engine). Without it an
    unfinished row is graded like a finished one, so aggregators pass it.

    That holds for EVERY response, also one that ends inside its reasoning block: with no row it is
    taken as finished and graded on what response_norm.delivered_text hands over. Of the stored
    rows of that shape 25 of 27 in the text corpus did not finish, and graded without their rows
    four of them pass on a draft inside the block (shisa-de-1 t01, t02 and t10, sarvam-30b t10) -
    the price of calling the grader without the row, which no scoring path does. (For a few hours
    on 2026-12-06 "no row" meant "nothing delivered" for that shape. It was taken back in review:
    the rule both graders share is stop_kind(row) is None, METHODOLOGY.md 4.3 and per_cell.py count
    the cells of the old no-row rule with it, and selftest_descriptions.py probes it.)
    """
    kind = scoring.stop_kind(row) if row else None
    if kind is not None and reasoning_field_only(row):
        # the same rule for a row whose text is the engine's reasoning FIELD (no tag in the text says so)
        return False, "the engine returned reasoning only (%s): no delivered answer" % STOPPED[kind]
    # normalise at GRADE time: the file-level sweep is reverted by every scp (see response_norm.py)
    text = delivered_text(resp, finished=kind is None)
    if text is None:                  # stopped inside its reasoning block (kind is never None here)
        return False, "response ends inside its reasoning (%s): no delivered answer" % STOPPED[kind]
    if not isinstance(text, str):
        text = ""
    ok, reason = GRADERS[test["verify_type"]](test, text, kind is not None)
    if kind is not None and reason == CUT:
        reason = cut_reason(kind)
    return ok, reason

_NO_ANSWER = "no answer (transport failure or empty response)"   # scoring.score_cell's reason for a row it does not grade
NOT_SCORED = "NOT SCORED: "                                       # prefix of a cell that cannot be scored
ANNULLED = "ANNULLED: "                                           # prefix of the cell of an annulled test

class DefinitionError(ValueError):
    """The "annulled" field of a test definition is written in a way nobody documented."""


def is_annulled(test):
    """The test definition carries "annulled" (a defective task: graded when asked, counted nowhere).

    Read as master_table.annulment() reads it (strictly, since the review of 2026-12-07): an absent
    field, null and false do not annul; the documented object - "reason" a non-empty text, "date" a
    text or absent - does; anything else (true, a text, a number, a list, an object without a
    reason) raises DefinitionError, because whether a task counts is not guessed from a value
    nobody documented. (No test of this suite is annulled today.)"""
    v = test.get("annulled") if isinstance(test, dict) else None
    if v is None or v is False:
        return False
    if isinstance(v, dict):
        reason, date = v.get("reason"), v.get("date")
        if isinstance(reason, str) and reason.strip() and (date is None or isinstance(date, str)):
            return True
    raise DefinitionError(
        "test %r: its \"annulled\" field is %s. An annulled test carries  \"annulled\": {\"date\": \"YYYY-MM-DD\", "
        "\"reason\": \"why the task is defective\"}  with a non-empty reason; a test that counts carries no such field "
        "(or null, or false). Nothing else is read as either: correct the test definition."
        % (test.get("id") if isinstance(test, dict) else None, json.dumps(v, ensure_ascii=True)[:200]))

def _median(xs):
    """Median of the numbers given (the mean of the two middle ones for an even count); None for none."""
    xs = sorted(xs)
    if not xs:
        return None
    n = len(xs)
    return xs[n // 2] if n % 2 else (xs[n // 2 - 1] + xs[n // 2]) / 2.0

def score_cell_cli(test, rows):
    """One (model, test) cell for the command line -> (cell, problem).

    cell     scoring.score_cell's result - the call master_table.py makes for a cell, so
             cell["frac"] is the number that script adds up - with these keys added:
               "tok_s"        median tok/s over ALL scored samples (score_cell's "rows"), None if
                              no sample recorded a speed
               "eval_count"   median output tokens over the same samples, None if none recorded
               "lost_reason"  the grader's reason for the first LOST sample, None for a full pass
                              (score_cell's own "reason" is that of a passing sample when there is
                              one: "FAIL t01: got 'negative' expected 'negative'")
             Until 2026-12-06 speed was read from score_cell's "row", which in a cell with several
             samples is the first one that PASSED - a number chosen by its outcome.
             None when the cell holds retry rows only, or no row at all: the base test never ran.
    problem  None, or the message of a cell that cannot be scored: a row whose fields the scoring
             reads are in a form no runner writes (scoring.record_problem, since 2026-12-11), or base
             rows with a sample index
             next to base rows without one (scoring.MixedSamplesError). Neither layout may silently
             win, so the cell has no score and the caller reports it as an error.
    """
    reasons = {}

    def grade(r):
        v = grade_one(test, r.get("response", ""), row=r)
        if not v[0]:
            reasons[id(r)] = v[1]
        return v
    # A row whose fields the scoring reads are in a form no runner writes (scoring.record_problem:
    # meta not an object, a meta.retrunc that is not a boolean, a boolean token count, a damaged
    # token budget) cannot be scored: the cell is reported, not scored on a guess - and not a
    # traceback (external audit of 2026-12-11, 6.3).
    for r in rows:
        bad = scoring.record_problem(r)
        if bad:
            return None, "a row of this cell cannot be read: %s" % bad
    try:
        s = scoring.score_cell(rows, grade)
    except scoring.MixedSamplesError as e:
        return None, str(e)
    if s is None:
        return None, None
    scored = s.get("rows") or [s["row"]]
    lost = [r for r in scored if id(r) in reasons or not scoring.is_usable(r)]
    s["tok_s"] = _median([r["tok_s"] for r in scored if isinstance(r.get("tok_s"), (int, float)) and r["tok_s"]])
    s["eval_count"] = _median([r["eval_count"] for r in scored
                               if isinstance(r.get("eval_count"), (int, float)) and r["eval_count"]])
    s["lost_reason"] = reasons.get(id(lost[0]), _NO_ANSWER) if lost else None
    return s, None

def score_rows(tests, rows):
    """Score result rows through scoring.score_cell. Returns [(model, score, fails, avg_tok_s)], model-sorted.

    tests - {test_id: test}; rows - JSONL records in file order (any number per cell).
    Every (model, test) cell goes through scoring.score_cell: it counts the BASE attempt only (or the
    pass fraction over `sample`-indexed rows) and never a best-of over whatever rows piled up. The CLI
    used to keep the LAST row of a cell, which let a later re-run overwrite the scored attempt.
    `score` is the sum of the cell fractions: a whole number while every cell has one sample.
    `fails` lists (test_id, text) for every cell that is not a full pass. A cell of several samples
    is listed as soon as ONE sample is lost - it adds less than 1 to the score - with the count and
    the reason of the first lost sample (until 2026-12-06 it was left out when half or more of its
    samples passed). A cell that cannot be scored (see score_cell_cli) is listed with the text
    NOT_SCORED + message and is in no sum.
    An ANNULLED test (is_annulled) is graded like any other and is in no sum either - not in `score`,
    not in the speed, and main() leaves it out of the denominator: its cell is listed with the text
    ANNULLED + "pass" or the reason it would have failed with.
    `avg_tok_s` is the mean over the counted cells of each cell's median speed (score_cell_cli).
    """
    got = {}
    for r in rows:
        got.setdefault(r.get("model"), {}).setdefault(r.get("test_id"), []).append(r)
    out = []
    for m in sorted(got):
        score, fails, toks = 0.0, [], []
        for tid, test in tests.items():
            cell, problem = score_cell_cli(test, got[m].get(tid, []))
            if problem:
                fails.append((tid, NOT_SCORED + problem))
                continue
            if cell is None:        # the model never ran this test
                continue
            why = "pass"
            if cell["frac"] < 1:
                why = cell["lost_reason"]
                if cell["k"] > 1:
                    why = "%d/%d samples passed; %s" % (round(cell["frac"] * cell["k"]), cell["k"], why)
            if is_annulled(test):
                fails.append((tid, ANNULLED + str(why)))
                continue
            score += cell["frac"]
            if cell["frac"] < 1:
                fails.append((tid, why))
            if cell["tok_s"]:
                toks.append(cell["tok_s"])
        out.append((m, score, fails, sum(toks) / len(toks) if toks else 0))
    return out

def main():
    """python grader_text.py tests.json results.jsonl [model-substring] -> exit code 0, or 1 when a
    cell could not be scored (it is printed as an ERROR line and is in no sum), or 2 when a test
    definition carries an "annulled" field that is not in the documented form (a message, nothing
    scored). The cell of an annulled test is printed as an ANNULLED line and is in neither the
    score nor the "/n" behind it. A diagnostic: the published table is built by build_combined.py."""
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
    tests = {t["id"]: t for t in json.load(open(sys.argv[1], encoding="utf-8"))["tests"]}
    results_path = sys.argv[2]
    model_filter = sys.argv[3] if len(sys.argv) > 3 else None
    rows = []
    with open(results_path, encoding="utf-8-sig") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                r = json.loads(line)
            except Exception:
                continue
            if model_filter and model_filter not in (r.get("model") or ""):
                continue
            rows.append(r)
    unscored = 0
    try:
        counted = sum(1 for t in tests.values() if not is_annulled(t))
    except DefinitionError as e:
        print("ERROR: %s" % e)
        return 2
    for m, score, fails, avg in score_rows(tests, rows):
        # same line as ever; the score is an integer unless a cell was run with several samples
        whole = round(score, 6)                    # 1/3 + 1/3 + 1/3 must print as 1, not 1.00
        shown = "%2d" % whole if whole == int(whole) else "%.2f" % score
        print("%-32s %s/%d  avg %.1f tok/s" % (m, shown, counted, avg))
        for tid, reason in fails:
            if str(reason).startswith(NOT_SCORED):
                unscored += 1
                print("    ERROR %s: %s" % (tid, str(reason)))
            elif str(reason).startswith(ANNULLED):
                print("    ANNULLED %s: %s - in no sum" % (tid, str(reason)[len(ANNULLED):130]))
            else:
                print("    FAIL %s: %s" % (tid, str(reason)[:130]))
    return 1 if unscored else 0

if __name__ == "__main__":
    sys.exit(main())
