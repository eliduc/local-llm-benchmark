# Generates tests_text.json: 10 text-work tests, increasing difficulty, all code-gradeable.
#
# PROMPTS ARE FROZEN. Every model in the table was generated against these exact `prompt` strings and
# cannot be re-run, so a prompt must never be edited - not even to repair it. What may change is how
# an answer is judged: expected values, the lists below, and the logic in grader_text.py.
# (2026-12-05, after the external audit: t04 banned_terms, t05 mode, t07 gold_entities, t10 fact_forms
#  / redaction_token / min_tokens. 2026-12-06, third report: t04 ordinary_use / first_word_not_verb.
#  2026-12-08, fourth review: t04 first_word_verbs, and first_word_not_verb brought to what the
#  stored answers hold. Each change is explained where it is made.)
#
# Run:  python -B build_tests_text.py      - no arguments. It REWRITES tests_text.json next to this file
#       (wherever it is started from), so an argument - "--help" included - is refused before anything
#       is written (review of 2026-12-07: the script ignored its arguments and wrote into the current
#       directory, and a reviewer who asked it for its usage got the file rewritten instead).
import json, os, sys

if __name__ == "__main__" and len(sys.argv) > 1:
    sys.exit("usage: python -B build_tests_text.py   (no arguments; it rewrites tests_text.json next to the script)")

tests = []
def add(**kw): tests.append(kw)

# t01 — sentiment (easy): exact label
add(id="t01_sentiment", title="Тональность отзыва", difficulty=1, verify_type="label",
    labels=["positive", "negative", "neutral"], expected_label="negative",
    prompt=("Classify the overall sentiment of the following customer review as exactly one word "
            "- positive, negative, or neutral. Output only that one word, nothing else.\n\n"
            "Review: \"I waited three weeks for this blender and when it finally arrived the motor "
            "burned out after a single smoothie. Support never replied. Complete waste of money.\""))

# t02 — field extraction -> JSON
add(id="t02_extract_fields", title="Извлечение полей в JSON", difficulty=2, verify_type="json_fields",
    expected={"name": "Daniel O'Brien", "date": "2026-02-07", "amount": 4820.0},
    field_types={"name": "name_substr", "date": "exact", "amount": "number"},
    prompt=("From the sentence below, extract the buyer's full name, the transaction date in ISO format "
            "(YYYY-MM-DD), and the amount as a plain number (no currency symbol, no thousands separators). "
            "Output ONLY a JSON object with keys \"name\", \"date\", \"amount\" and no other text.\n\n"
            "Sentence: On 7 February 2026, Mr. Daniel O'Brien transferred €4,820.00 to the vendor account."))

# t03 — intent classification
add(id="t03_intent", title="Классификация интента", difficulty=3, verify_type="label",
    labels=["billing", "technical_support", "cancellation", "shipping", "account_access"],
    expected_label="account_access",
    prompt=("Classify the user's support message into exactly one of these categories: "
            "billing, technical_support, cancellation, shipping, account_access. "
            "Output only the category name, nothing else.\n\n"
            "Message: \"I can't log in anymore - it keeps saying my password is wrong even after I reset it twice.\""))

# t04 — format-constrained instruction following
# banned_terms spells out rule (d) of the prompt for THIS paragraph: its proper nouns, brand names and
# model numbers, nothing else. "oled" used to be on the list and is not any of the three - OLED is a
# display technology, like "battery". No model was ever told to avoid it (the runners send the bare
# prompt) and 39 of 213 models lost the cell for that word alone (audit #3). Removed.
# "may" stays: a month name is a proper noun, and the models that reason aloud say so themselves.
# The grader also enforces "Output only the three bullets" (any other non-blank line fails); the two
# changes belong together - see g_format_rules.
#
# 2026-12-06, third report of the external auditor (finding 6.1) - two fields, no prompt change:
# ordinary_use: "may" is on the list as the MONTH. The modal verb is not a proper noun, and rule (d)
#   does not ban it: "- May run eighteen hours on battery" was failed for "banned term 'may'". The
#   three closed lists say when an occurrence is the verb (grader_text._ordinary_use reads them):
#     never_after  words after which it is the month ("in May", "from May", "the May launch")
#     with         words that may stand between the modal and its verb ("may not last")
#     then         verbs the modal is accepted in front of. Deliberately short, and without the
#                  verbs that are also nouns of this paragraph's subject matter - "ship", "launch",
#                  "start", "begin", "offer", "release": "May ship date" and "May launch" name the
#                  month. A modal in front of any other word stays a FAIL (the cautious side).
#   All 49 stored answers that fail on "may" name the month (in May / starting May / from May /
#   beginning May / May availability); none uses the modal, so no stored verdict moves.
# first_word_not_verb: rule (c) asks for "a capitalized verb" and only the capital was checked, so
#   "- Laptop features a 14-inch OLED screen" passed. The grader has no dictionary and does not guess
#   at unknown words; it fails a first word that is on this closed list:
#     articles, pronouns, determiners, number words;
#     prepositions, conjunctions and the adverbs there / here / also - words of closed classes
#       that are not verbs ("With an eighteen-hour battery", "And ships worldwide");
#     the nouns of the source paragraph: laptop, device, screen, battery (and OLED). "Screen" is
#       also an English verb; a bullet about this paragraph that opens with it means the display
#       ("Screen measures fourteen inches"), and that is how it is read.
#   Every other first word passes as before - also an adjective ("Available for global shipping
#   soon", one stored answer) and a noun the paragraph does not use ("Display measures ...").
#   (A first word in digits, "14-inch", has no capital letter and always failed.)
#   The prepositions, conjunctions, adverbs and "screen" / "device" came with the review of
#   2026-12-07; until then the nouns were laptop, battery and OLED.
#   No stored answer that passes opens a bullet with a listed word (15 stored bullets do, all of
#   them in answers that fail for another reason), so no stored verdict moves.
#
# 2026-12-08, fourth external review (finding 3.7.1): "Computer offers ...", "Machine delivers ...",
#   "Unit ships ..." still passed - a list of nouns grown one probe at a time chases words. What CAN
#   be known was therefore written down once: every stored t04 answer was read (226 rows of
#   results_text.jsonl and results_study_text.jsonl; 218 of them delivered an answer, 210 of those
#   with bullets), the distinct first words of their bullets were listed (69, counted by the
#   letters a word opens with, lower case) and each was classified by hand. Two closed lists hold
#   the result:
#     first_word_verbs     the 50 verb forms the stored answers open a bullet with - finite verbs
#       ("Offers", "Ships"), bare forms ("Offer", "Keep"), participles ("Built", "Launching") and
#       the modal "May". A word that can be a verb and a noun is on this list, whichever of the two
#       a stored bullet uses it as: "Features" is the verb in 123 stored bullets and the subject in
#       one ("Features include ..."); "Release" is a noun in its one stored bullet ("Release date:
#       ..."); "Display" is the imperative in its one stored bullet (gpt-oss:20b: "Display 14-inch
#       OLED screen.", next to "Offer ..." and "Ship ..."), and "Displays" is the verb of four
#       stored answers that pass. The grader does not read this list for its verdict; it is what
#       makes the classification complete and checkable (grader_text.first_word_class,
#       selftest_text.py).
#     first_word_not_verb  gains what the stored answers hold and the lists lacked - the adjectives
#       "available", "dual", "proper" and the nouns "brand", "model", "word", "windows" - then the
#       product nouns of the review and their neighbours (computer, machine, unit, product,
#       notebook, pc, system, gadget, hardware, item, panel) and nouns and adjectives of the
#       paragraph's subject matter that are no verbs at all (manufacturer, maker, company,
#       shipment, availability, worldwide, global). ("Display" stood here for a few hours on
#       2026-12-08, as a neighbour of "screen"; the review of that work moved it to the verbs,
#       where its stored use puts it. An imperative "Display ..." would have failed for its first
#       word. "Display measures fourteen inches" passes again, as "Features include ..." does.)
#   The count: 50 verb forms; 7 words listed as non-verbs now (available, dual, proper, brand,
#   model, word, windows); 7 that were listed already (battery, it, laptop, no, oled, the, we);
#   4 names the prompt bans (Aurora, Helios, Taiwan, X2 - such a bullet fails on the name and
#   needs no list); and the bullets that open with no letter at all ("14-inch", a quote), which
#   have no capital and always failed - 69 with those.
#   WHAT THE CHECK CANNOT KNOW. A first word that is on neither list has never been seen: the
#   grader cannot tell whether it is a verb, does not guess, and passes it, as before - a verb
#   and a noun alike. (The selftests and the documents show it with invented words, "Zorbs a
#   bright screen" and "Zorblet offers a bright screen": any real word may be classified one
#   day.) And a word of first_word_verbs that is used as a noun ("Features include ...", "Offers
#   abound") passes: the check reads one word, not the sentence.
#   THE HAND STEP. While a stored t04 answer PASSES with a first word of neither list,
#   selftest_text.py prints a WARNING that names the word, the model and the file; since
#   2026-12-09 it no longer fails for it, and publish.ps1 repeats the warning and publishes
#   (the lists are frozen under v4.x; decision taken with the external auditor). The word is
#   then classified here by hand, and the two cases differ:
#     a verb      goes on first_word_verbs: one line, then python -B build_tests_text.py. No
#                 verdict changes - the grader does not read that list - so the rules and the
#                 protocol version stay as they are. (Measured on 2026-12-08: 8 of the 122 models
#                 that pass t04 open a bullet with a verb no other model uses.)
#     not a verb  goes on first_word_not_verb, and the stored answer that passed fails. That is
#                 a change of the rules: by METHODOLOGY.md section 7 it takes a new protocol
#                 version - a new entry of scoring.PROTOCOL_HISTORY with its measurement, then
#                 python -B master_table.py - and the text of t04 in test_descriptions.py, which
#                 quotes the listed words, with its copy in selftest_descriptions.py.
#                 selftest_text.py holds first_word_not_verb against the list of the protocol
#                 version it was last changed in (T04_NOT_VERB_LISTS), so that a longer list
#                 without that step fails.
#   Both lists are part of the test definition. The grader fingerprints the page prints are
#   hashes of the graders' source; they do not cover this file or tests_text.json.
#   ONE stored verdict moves: devstral-small-2:24b, "- Available for global shipping soon." - an
#   adjective where rule (c) asks for a verb; the cell was a pass and is a fail. Every other
#   stored bullet that opens with a newly listed word stands in an answer that failed already.
add(id="t04_format_rules", title="Следование формату", difficulty=4, verify_type="format_rules",
    n_bullets=3, max_words=10, banned_terms=["helios", "aurora", "taiwan", "x2", "may"],
    ordinary_use={"may": {
        "never_after": ["in", "from", "since", "until", "till", "by", "of", "during", "this", "next", "last",
                        "starting", "beginning", "begins", "starts", "early", "late", "mid", "before", "after",
                        "through", "on", "for", "every", "each", "with", "to", "around", "the", "a", "an",
                        "and", "or", "between", "come", "comes"],
        "with": ["not", "also", "still", "even", "only", "just", "never"],
        "then": ["be", "have", "run", "last", "vary", "differ", "include", "provide", "deliver", "require",
                 "exceed", "arrive", "come", "get", "become", "remain", "take", "reach", "need"]}},
    first_word_not_verb=["a", "an", "the",
                         "it", "its", "this", "that", "these", "those", "they", "their", "them", "we", "our",
                         "you", "your", "he", "she", "his", "her", "i", "my",
                         "each", "every", "all", "some", "any", "no", "both", "many", "several", "more", "most",
                         "few", "much", "another", "other", "such", "either", "neither",
                         "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten", "eleven",
                         "twelve", "thirteen", "fourteen", "fifteen", "sixteen", "seventeen", "eighteen",
                         "nineteen", "twenty",
                         "with", "for", "in", "on", "at", "by", "from", "of", "and", "or", "but", "also", "there", "here",
                         "laptop", "laptops", "device", "devices", "screen", "screens", "battery", "batteries", "oled",
                         # 2026-12-08: non-verbs the stored answers open a bullet with
                         "available", "dual", "proper", "brand", "brands", "model", "models", "word", "words", "windows",
                         # ... the product nouns of the fourth review and their neighbours
                         "computer", "computers", "machine", "machines", "unit", "units", "product", "products",
                         "notebook", "notebooks", "pc", "pcs", "system", "systems", "gadget", "gadgets", "hardware",
                         "item", "items", "panel", "panels",
                         # ... nouns and adjectives of the paragraph's subject matter that are no verbs
                         "manufacturer", "manufacturers", "maker", "makers", "company", "shipment", "shipments",
                         "availability", "worldwide", "global"],
    # every verb form the stored answers open a bullet with (hand classification of 2026-12-08, see above)
    first_word_verbs=["announcing", "arrives", "assembled", "assembles", "avoid", "becomes", "begin", "begins", "boasts",
                      "build", "builds", "built", "deliver", "delivers", "deploys", "display", "displays", "features", "has",
                      "highlighting", "include", "includes", "introduce", "introduces", "introducing", "keep", "lasts",
                      "launches", "launching", "let", "manufactured", "manufactures", "may", "offer", "offers",
                      "originates", "prevents", "produces", "provide", "provides", "release", "released", "releases",
                      "save", "ship", "ships", "showcases", "start", "starts", "use"],
    prompt=("Summarize the paragraph below as EXACTLY three bullet points. Rules: (a) each line starts with "
            "'- '; (b) each bullet is at most 10 words; (c) the first word after '- ' is a capitalized verb; "
            "(d) do NOT mention any proper nouns, brand names, or model numbers. Output only the three bullets.\n\n"
            "Paragraph: The Helios X2 laptop, built by Aurora Devices in Taiwan, offers a 14-inch OLED screen, "
            "an 18-hour battery, and ships worldwide starting in May."))

# t05 — multi-hop reading QA
# mode was "substring" (the word anywhere in the response). It is now the answer GIVEN: the response
# ends with the word, or its first line is the word alone - see _word_answer in grader_text.py.
add(id="t05_multihop_qa", title="Многошаговый QA", difficulty=5, verify_type="qa",
    expected=["reykjavik"], mode="final_answer",
    prompt=("Read the passage and answer the question with just the city name, nothing else.\n\n"
            "Passage: The annual research retreat always takes place in the same city that hosted the previous "
            "year's awards gala. Last year's awards gala was hosted in Reykjavik, while the keynote was filmed in Tokyo.\n\n"
            "Question: In which city will the research retreat take place?"))

# t06 — summary (length-bounded + required facts)
article = ("On 12 May 2026, the city of Lindgren opened its first fully automated public library. "
           "The 3,000-square-meter building cost 14 million euros and was funded jointly by the municipality "
           "and a private foundation. It holds 220,000 physical books and offers 24-hour access through a "
           "biometric entry system. During the first week, more than 9,000 residents registered for membership. "
           "The mayor said the project aims to double youth literacy program enrollment within two years. "
           "Critics noted that the automation replaced twelve librarian positions, though the city promised to "
           "retrain affected staff for community-outreach roles. The library also features a silent study wing "
           "and a children's discovery zone.")
add(id="t06_summary", title="Резюме (summary)", difficulty=6, verify_type="summary",
    max_words=60, min_words=12, required=["lindgren", "librar", "automat"], source_text=article,
    prompt=("Write a concise summary of the article below in AT MOST 60 words. "
            "Capture the main facts. Output only the summary text.\n\nArticle: " + article))

# t07 — NER anonymize <-> deanonymize round-trip
ner_text = ("Dr. Elena Vasquez joined Northwind Robotics in Zurich on 3 March 2025, and later signed a "
            "2.5 million dollar contract with Hartman Industries.")
# gold_entities: strings that must NOT survive in `anonymized` (and how many distinct placeholders
# are expected at least). The prompt lists monetary amounts and the MONEY type, but the amount was
# missing here, so leaving "2.5 million dollar" in clear text would have passed (audit #10.1). Added
# as "2.5 million": a model may mask the amount with or without the word "dollar".
# The grader also performs the round trip itself - mapping applied to `anonymized` must give
# original_text - see g_ner.
add(id="t07_ner_roundtrip", title="NER анонимизация-деанонимизация", difficulty=7, verify_type="ner_roundtrip",
    original_text=ner_text,
    gold_entities=["Elena Vasquez", "Northwind Robotics", "Zurich", "3 March 2025", "Hartman Industries",
                   "2.5 million"],
    prompt=("You will anonymize and then de-anonymize a text.\n"
            "Steps:\n"
            "1. Identify every named entity (people, organizations, locations, dates, monetary amounts).\n"
            "2. Produce 'anonymized': the text with each UNIQUE entity replaced by a placeholder token of the form "
            "[TYPE_N], where TYPE is one of PER, ORG, LOC, DATE, MONEY and N counts per type (e.g. [PER_1], [ORG_1]).\n"
            "3. Produce 'mapping': a JSON object mapping each placeholder token to the original entity string.\n"
            "4. Produce 'deanonymized': reconstruct the ORIGINAL text by replacing every placeholder in 'anonymized' "
            "with its mapped original string.\n"
            "Output ONLY a JSON object: {\"anonymized\": \"...\", \"mapping\": {...}, \"deanonymized\": \"...\"}.\n\n"
            "Text: " + ner_text))

# t08 — relation triples -> JSON
para8 = "Sofia founded Brightpath in 2019. Brightpath is located in Madrid. Sofia manages Lucas, who works at Brightpath."
add(id="t08_triples", title="Граф отношений (триплеты)", difficulty=8, verify_type="triples",
    relations=["works_at", "located_in", "manages", "founded"], max_extra=1,
    gold_triples=[{"subject": "sofia", "relation": "founded", "object": "brightpath"},
                  {"subject": "brightpath", "relation": "located_in", "object": "madrid"},
                  {"subject": "sofia", "relation": "manages", "object": "lucas"},
                  {"subject": "lucas", "relation": "works_at", "object": "brightpath"}],
    prompt=("Extract the relationships from the paragraph as a JSON array of triples. Use ONLY these relations: "
            "works_at, located_in, manages, founded. Each triple is an object "
            "{\"subject\":..., \"relation\":..., \"object\":...}. Output ONLY the JSON array.\n\n"
            "Paragraph: " + para8))

# t09 — needle in long context (generated filler)
templates = [
    "Section {i}: the operations committee reviewed routine logistics item number {i} and recorded no objections.",
    "Note {i}: quarterly maintenance task {i} was completed on schedule with no incidents reported.",
    "Entry {i}: the facilities team confirmed that storage unit {i} met all standard safety requirements.",
    "Record {i}: vendor invoice {i} was processed and archived according to the usual accounting policy.",
    "Memo {i}: the training department scheduled refresher session {i} for the regional support staff.",
]
needle = "The internal project codename for the autumn release is BLUEFINCH7."
N, needle_pos = 90, 47
lines = []
for i in range(N):
    if i == needle_pos:
        lines.append(needle)
    lines.append(templates[i % len(templates)].format(i=i + 1))
doc = "\n".join(lines)
# The id keeps "longctx" because ids are frozen; the test is NOT a long-context test (audit 2026-12-05, #10.4): the
# prompt is about 9,100 characters, some 1.8K tokens. The title used to say "Длинный контекст: иголка".
add(id="t09_needle_longctx", title="Иголка в стоге: одна строка в коротком логе", difficulty=9, verify_type="needle",
    expected=["bluefinch7"], num_ctx=24576,
    prompt=("Read the following internal log carefully and answer the question at the end.\n\n" + doc +
            "\n\nQuestion: What is the internal project codename for the autumn release? Reply with one word only."))

# t10 — redact PII + rewrite + structured output with self-consistent word count
text10 = ("Please contact Sarah Miller at sarah.miller@example.com or +1-415-555-0199. "
          "Her client ID is 88321 and the meeting about the Q2 budget is on Friday at 3 PM.")
# fact_forms: other ways of writing a required fact that count as the SAME fact. The prompt demands
# a rewrite "in a formal register" and "preserve all non-PII facts" in one breath; a formal rewrite
# of "Q2 budget ... at 3 PM" is "second-quarter budget ... at 15:00", and the substring check failed
# exactly the models that did the rewrite (audit #10.2; 21 cells, qwen4-35b-a3b among them).
# Each entry is a regex matched against the LOWER-CASED redacted_text. Rules for adding one:
#   - it must state the same fact; anything that changes or blurs it stays out. Deliberately absent:
#     "quarterly budget" (which quarter?), "second-quarter fiscal allocation" (no longer says
#     budget), any other hour or minute ("3:30 pm", "15:30"), any other quarter;
#   - 12-hour spellings of a whole hour ("3:00 PM", "3 p.m.") need no entry, grader_text.fact_present
#     handles them for every hour fact.
# redaction_token / min_tokens: "replacing each with the literal token [REDACTED]" - the source holds
# four PII items (gold_pii), so a text with fewer than four tokens did not replace each of them; it
# deleted or paraphrased some ("the individual", "has been omitted", the client-ID sentence dropped).
# Set min_tokens to 1 to require only that the token is used at all.
add(id="t10_redact_structure", title="Редактирование PII + структура", difficulty=10, verify_type="redact",
    gold_pii=["Sarah Miller", "sarah.miller@example.com", "+1-415-555-0199", "88321"],
    required_facts=["Q2 budget", "Friday", "3 PM"],
    fact_forms={
        "Q2 budget": [r"\b(?:second|2nd)[- ]quarter(?:'s)? budget",          # second-quarter budget(ary ...)
                      r"\bbudget (?:meeting )?(?:for|of) (?:q2|the (?:second|2nd) quarter)\b"],
        "3 PM": [r"(?<![\d:.])15:00(?![\d:])",                               # 15:00, 15:00 hours
                 r"\b1500 ?(?:hours|hrs)\b",
                 r"\bfifteen hundred hours\b"],
    },
    redaction_token="[REDACTED]", min_tokens=4,
    prompt=("Redact all personally identifiable information (personal names, email addresses, phone numbers, "
            "ID numbers) from the text by replacing each with the literal token [REDACTED]. Then rewrite the "
            "remaining content in a formal register. Output ONLY a JSON object: "
            "{\"redacted_text\": \"...\", \"entities_removed\": [list of the exact PII strings you removed], "
            "\"word_count\": <integer number of words in redacted_text>}. Preserve all non-PII facts.\n\n"
            "Text: " + text10))

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "tests_text.json")
with open(OUT, "w", encoding="utf-8") as _f:
    json.dump({"tests": tests}, _f, ensure_ascii=False, indent=1)
print("wrote", OUT, "with", len(tests), "tests; t09 doc chars:", len(doc))
