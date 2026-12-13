# -*- coding: utf-8 -*-
"""publish_gate.py - the gate in front of a publication: is there a private item in a file that
is about to be copied to the public site?

    python -B publish_gate.py FILE [FILE ...] [--public-knowledge FILE] [--require-private-list]
                              [--v2-sources DIR_OR_FILE ...]
                                              scan the files; exit code 0 = none holds a private item
                                              (and the tab Benchmark 26.12 of the page holds table data only:
                                              see "The tab Benchmark 26.12" below)
    python -B publish_gate.py --list          print the kinds of private item, the reason of each, and the allow-list
    python -B publish_gate.py --pdf-self-test read made-up PDFs with each installed reader (exit code 0 = all as expected)
    python -B publish_gate.py --help          print this text (also -h); exit code 0

Why it exists (2026-12-09). The selftests check how a published file is built. Until this gate no
check read what a published file SAYS. This one does. publish.ps1 runs it on every file it
is about to copy and copies nothing unless it ends with exit code 0; gen_okf.py uses the same list to
leave private passages out of the public knowledge page and to check that page before it writes it.

What it reads.
  * A text file (the page, the knowledge page). It must be UTF-8, or begin with a byte order mark
    (UTF-8, UTF-16, UTF-32); a file that is neither, an empty file and a file with a zero byte in its
    text are not read, and the gate ends with exit code 2. The text is scanned as it is, and again
      - as a browser or a JSON parser reads it: HTML entities, JSON escapes, \\xHH and %XX resolved;
      - with invisible characters (zero-width characters, the soft hyphen) removed and compatibility
        characters (full-width digits and dots) turned into the plain ones;
      - with the HTML tags taken out, once replaced by nothing and once by a blank: a value that a tag
        splits in the middle is found, unless a second tag glues the next word to it (see the limits);
      - and the content of every data: URI that is base64 of text is decoded and scanned.
  * A PDF: the text of every page; the same text with ALL the line breaks of the page taken out, once
    joined with nothing and once with a blank (an ADDRESS that a narrow table cell breaks across two
    lines is found; another broken value only sometimes - see the limits); the document information,
    the XMP metadata, the link targets, the outline (bookmarks), the text of annotations, the form
    fields and the attached files - read with PyMuPDF (the reader selftest_aggregate.py uses) or, if
    that is not installed, with pypdf. In addition, and without any library: the bytes of the file
    outside its streams, every stream that inflates to text, and the UTF-16 strings in both. A PDF that
    asks for a password, a PDF with an attached file that is not text, and a PDF when neither library
    can be imported are not read: exit code 2. A stream is read as UTF-8 first, over its whole length (XMP
    metadata and any text a tool writes in UTF-8), and else as single bytes when its first 4000 bytes are
    text; pypdf reads the XMP metadata as PyMuPDF does, and pdf_parts(path, reader="fitz") without PyMuPDF
    is an error, not a quiet change of reader (external audit 5.2, 2026-12-11: a stream with more than one
    byte in ten outside ASCII - Cyrillic in UTF-8 - was dropped, a later Cyrillic part of a stream was read
    as Latin-1, and pypdf did not read the XMP). The PDF cases are run by python -B publish_gate.py
    --pdf-self-test, which selftest_publish.ps1 calls.
The tab Benchmark 26.12 (added 2026-12-13). In a text file that holds the tab of Benchmark v2.0 (the section
tab-b2612 of the page) the tab may hold the table of v2/aggregate.py and nothing else (v2/README.md, "What may
leave the workstation"). Its text - between its tags, in its attributes, and the English twins of the data block
i18n under the keys v2... - is compared with every string of 40 characters or more of the five live sets
(v2/<suite>/tests.json next to this file) and of the rows of the run (results_v2_<suite>.jsonl and the files of
its .transcripts folder, in this file's folder and in the folders --v2-sources or the variable BENCH_V2_SOURCES
names; a folder there may also hold copies of task sets, as tests.json or <suite>/tests.json) - all but the field
"model" of a row, the tag that the tab shows as the title of the row. A shared run of 43 characters or more
is found (windows of 40, every fourth start); a shorter one may pass. The tab may not hold <pre>, <code>,
<script>, <img> and the like, a data: address or an event handler. When the tab holds a table and
one of the five live sets or the five row files is not found, the gate ends with exit code 2. Nothing of either
text is printed.
What it does NOT see: text inside an image; a value written in a disguise ("192[.]168[.]1[.]5",
"name (at) host", blanks between the parts); a value that a line break splits in a text file, or that
the PDF breaks across two PAGES or two table cells; an id of 32 hex digits that stands more than 160
characters away from the words tunnel / account / cloudflare; base64 outside a data: URI; an ssh alias
after the word ssh that has no digit and is neither in the ssh configuration of this machine nor in the
private word list; a name of two letters where it does not follow the word ssh; a name glued to other
letters; a path of one folder written with a forward slash; a private name that neither this machine
nor the private word list tells. It is a net, not a proof: the first protection is that the generator
of each published file takes public sources only.
Further limits. The second review of 2026-12-09 found them; they are NOT repaired. On 2026-12-09,
14 made-up cases - at least one of each of the four groups below and of the first two
wrong refusals - were tried again on this file and behaved as written. The time of the ssh pattern was
not measured again.
  * A value other than an address that a line break of a PDF page splits is found only when no word
    stands on the line before it and on the line after it: joined with nothing, those words are glued to
    the value; joined with a blank, the value stays split. The review counted 8 of 24 such cases that
    passed in tables of the library that makes the PDF: a word of the private list, a host under the
    site's domain, a .local host, a UNC host, a hardware address, a token. The same holds in a text file
    when an inline tag splits the value and the next table cell follows without a blank.
  * Credentials of other shapes than the token rule lists: a password without a digit; a value under a
    name the rule does not have (pass, passphrase, private_key, access_key, key alone, a session id);
    "Authorization: Basic ..."; "Bearer ..." without a colon; a value after "=>" or after a blank; a
    token after "/" or "=" in a URL; a bare base64 string with "+" or "/"; the header of a PGP private
    key block.
  * A host that ends in .home or .localdomain; a profile path with further folders in front of it or
    without its beginning; an IPv6 address glued to a word and a colon; a hardware address in the dotted
    form; a UNC path written with forward slashes; a name of two words in the order "Last, First"; an
    address inside a number of five parts.
  * A PDF that is cut off. The library repairs it without a word; the gate reads what the repair
    reaches and does not refuse the file. (At another cut the same file is refused for noise.)
Known wrong refusals - a clean file is stopped; this opens no hole: three table cells with a decimal
number each that follow each other without a blank (read without the tags they look like an address);
the word token, a colon and the name of a model with a digit in it ("token: <name>-31b"); a version
number of four small parts (by design: no word switches the address rule off).
Time: the pattern for the host after the word ssh needs time that grows with the square of the input
when that word is followed by a chain of options thousands of times (the review: 41 s for 112 KB of
such text). publish.ps1 stops the gate at its time limit; gen_okf.py calls the same scan without one.

THE ONE LIST. Every kind of private item is one entry of RULES below - kind, reason, finder. Every
exception is one entry of ALLOW - kind, exact value, reason. An exception is an exact value, never a
pattern: the allow-list cannot open a hole wider than the value it names.

PRIVATE NAMES ARE NOT IN THIS FILE, IN ANY FORM. The names of the home machines, of accounts and of
people come from two places outside the repository:
  * the machine the gate runs on: the account it runs under, the name of the computer, and the hosts,
    host names and users of its ssh configuration;
  * the private word list of repo_guard.py - the file the variable REPO_GUARD_PRIVATE names, else
    repo_guard_private.txt in the git directory next to this script. It is the place to write down a
    private name that the machine does not tell: a home machine without an ssh entry, a person, another
    project. Every entry is searched for as repo_guard.py searches it ("note:" entries are left out).
With --require-private-list (publish.ps1 always passes it) the gate ends with exit code 2 when that
list is missing or empty: the protection cannot fall away unnoticed. The gate says in its first line
how many names of each source it searches for.
(The first version of this file, of the morning of 2026-12-09, held salted SHA-256 digests of six real
names. A review found all six by trying names - a short name does not survive that - so a digest of a
private name publishes the name. The digests were taken out before the file was ever committed.)

The gate prints the kind and the place of a finding, and nothing of the value: not a character of
it, not its length (until 2026-12-10 it printed the first two characters and the length; an
external audit asked for less). Open the file at the place given to see what was found.

Exit codes: 0 no file holds a private item; 1 at least one does, or the file named with
--public-knowledge is not the public product of gen_okf.py (nothing may be copied); 2 the gate could not
do its work - a file cannot be read, the text of a PDF cannot be read, the private word list is required
and missing, the gate's own samples are no longer found by its patterns, or the gate itself failed.
Everything but 0 means: do not publish. The last line of a run that found nothing is
"publish gate: PASSED - no private item in N file(s)."; publish.ps1 wants that line as well as exit code 0.

Python 3. No third-party module is needed for text files; PyMuPDF or pypdf for PDFs. pypdf must be 4.1.0
or later (the first whose str() of a reference gives the text it points to; PdfReader.attachments came with
3.5.0; tested with 6.13.3): an older one is named and not used, exit code 2 (external audit 5.2, 2026-12-11;
the floor was 3.5.0 until 2026-12-12).
"""
import base64
import bisect
import codecs
import html
import ipaddress
import json
import math
import os
import re
import socket
import sys
import unicodedata
import urllib.parse
import zlib

# ---------------------------------------------------------------------------------------------------
# What is public, by decision of the owner. Everything else of its kind is private.
# ---------------------------------------------------------------------------------------------------
SITE_HOST = "locallm.fregene.ai"          # the public site's own host name
SITE_DOMAIN = SITE_HOST.split(".", 1)[1]  # its domain: every OTHER host name under it is private

# The marker each product of gen_okf.py carries in its <head>. The gate refuses every file that
# carries a marker with any content but "public", and the file named with --public-knowledge must
# carry exactly one marker, with the content "public". The marker is read in any spelling: single or
# double quotes, the attributes in either order, any spacing.
MARKER_NAME = "bench-knowledge-product"
MARKER_PRIVATE_VALUE = "private-local-never-publish"
MARKER_PUBLIC = '<meta name="%s" content="public">' % MARKER_NAME
MARKER_PRIVATE = '<meta name="%s" content="%s">' % (MARKER_NAME, MARKER_PRIVATE_VALUE)
# document types the public knowledge page may hold (gen_okf.py); "Lesson" is the type of a private note
PUBLIC_DOC_TYPES = ("Model", "Suite", "Log", "Index")

# Names learned from the machine that are too general to identify anybody; they are not searched for.
# (An entry of the private word list is always searched for: its owner chose it.)
GENERIC_NAMES = frozenset((
    "git", "root", "admin", "administrator", "user", "users", "guest", "owner", "default", "public",
    "ubuntu", "debian", "pi", "ec2-user", "localhost", "desktop", "server", "home", "host", "test",
    "github.com", "ssh.github.com", "gitlab.com", "bitbucket.org", "hf.co", "huggingface.co",
))
MIN_NAME_LEN = 3      # a shorter name of the machine (a two-letter host alias) is searched for only after the word ssh

NEAR = 160            # "near the words tunnel / account / cloudflare": within so many characters

_CYR = chr(0x400) + "-" + chr(0x4FF)      # the Cyrillic letters, for a character class


class GateError(Exception):
    """The gate cannot do its work. Never a reason to publish."""


def mask(value):
    """What is printed of a found value: nothing of it - not a character, not its length. The gate prints the
    kind and the place of a finding only. (Until 2026-12-10 this gave the first two characters and the length.
    The function stays because gen_okf.py calls it for its own list of findings.)"""
    return "(the value is not shown)"


# ===================================================================================================
# The finders. Each takes a text and yields (start, end, value) - or (start, end, value, kind).
# ===================================================================================================
# 8-4-4-4-12 hex digits with hyphens (or underscores) between them, wherever they stand: also glued to
# a letter, and after "GPU-".
_UUID = re.compile(r"[0-9A-Fa-f]{8}[-_][0-9A-Fa-f]{4}[-_][0-9A-Fa-f]{4}[-_][0-9A-Fa-f]{4}[-_][0-9A-Fa-f]{12}")
_HEX32 = re.compile(r"(?<![0-9A-Fa-f])[0-9A-Fa-f]{32}(?![0-9A-Fa-f])")
_ID_WORDS = re.compile(r"tunnel|account|cloudflare|cfargo|zone|туннел|тоннел|аккаунт|уч[её]тн", re.I)


def _near_id_word(text, m):
    return _ID_WORDS.search(text, max(0, m.start() - NEAR), min(len(text), m.end() + NEAR)) is not None


def find_ids(text):
    for rx in (_UUID, _HEX32):
        for m in rx.finditer(text):
            v = m.group(0)
            if rx is _HEX32 and (v.isdigit() or v.isalpha()):
                continue                      # 32 digits, or 32 letters: not the shape of an id
            if _near_id_word(text, m):
                yield m.start(), m.end(), v


def find_uuids(text):
    """Every other UUID. (Measured 2026-12-09: the page and the PDF hold none, so this costs nothing.)"""
    for m in _UUID.finditer(text):
        if not _near_id_word(text, m):
            yield m.start(), m.end(), m.group(0)


_CF = re.compile(r"cfargotunnel|trycloudflare", re.I)


def find_cf(text):
    for m in _CF.finditer(text):
        yield m.start(), m.end(), m.group(0)


# Four numbers of one to three digits with dots between them, not a part of a longer number: no digit
# and no "digit dot" in front, no digit and no "dot digit" behind. A version number such as
# 32.0.16.1060 is not matched (its last part has four digits), a number of five parts is not matched,
# and what is matched is an address only if every part is at most 255 - so 300.1.2.3 is not one.
# An address directly after a dot IS matched ("host.<address>", a sentence end glued to it). No word
# ("version", "driver") switches the check off: a version of four small parts is refused, by design.
_IPV4 = re.compile(r"(?<![0-9])(?<![0-9]\.)\d{1,3}(?:\.\d{1,3}){3}(?!\.?\d)")


def find_ipv4(text):
    for m in _IPV4.finditer(text):
        if all(int(p) <= 255 for p in m.group(0).split(".")):
            yield m.start(), m.end(), m.group(0)


# Hex groups with colons. What counts is what the ipaddress module takes for an IPv6 address, written
# with "::" or with all eight groups, and with four hex digits or more: so a time (12:05:09), a ratio
# (1::2) and the "::" of a style sheet are no addresses.
_IPV6 = re.compile(r"(?<![0-9A-Za-z:.])(?:[0-9A-Fa-f]{1,4})?(?::[0-9A-Fa-f]{0,4}){2,7}(?![0-9A-Za-z:])")


def find_ipv6(text):
    for m in _IPV6.finditer(text):
        v = m.group(0)
        if ("::" not in v and v.count(":") != 7) or len(v.replace(":", "")) < 4:
            continue
        try:
            ipaddress.IPv6Address(v)
        except ValueError:
            continue
        yield m.start(), m.end(), v


# six pairs of hex digits with colons or hyphens between them; six pairs of digits with hyphens are
# more often a date or a number than an address, so those want a colon or a hex letter
_MAC = re.compile(r"(?<![0-9A-Fa-f:-])(?:[0-9A-Fa-f]{2}[:-]){5}[0-9A-Fa-f]{2}(?![0-9A-Fa-f:-])")


def find_mac(text):
    for m in _MAC.finditer(text):
        v = m.group(0)
        if ":" in v or re.search(r"[A-Fa-f]", v):
            yield m.start(), m.end(), v


# Every place where the site's domain stands. The whole host name around it is taken - letters, digits,
# "_", "-", "." and "*" to the left - and is a finding unless it is exactly the site's own host name: so
# another host under the domain, the bare domain, ".domain", "*.domain" and "-x.domain" are all found.
# (Measured 2026-12-09: the page and the PDF name the site's own host and nothing else under the domain.)
_SITE_DOMAIN_RX = re.compile(re.escape(SITE_DOMAIN) + r"(?![A-Za-z0-9-])", re.I)
_HOST_CHARS = frozenset("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_.*-")


def find_site_hosts(text):
    for m in _SITE_DOMAIN_RX.finditer(text):
        a = m.start()
        while a > 0 and text[a - 1] in _HOST_CHARS:
            a -= 1
        tok = text[a:m.end()]
        # an escape that is glued in front belongs to the text before the host, not to the host:
        # %2F, \u002f, \x2f, \n ("https%3A%2F%2F<host>" in a link; a JSON string with a line break)
        if a > 0 and text[a - 1] == "%" and re.match(r"[0-9A-Fa-f]{2}", tok):
            a += 2
        elif a > 0 and text[a - 1] == "\\":
            if re.match(r"u[0-9A-Fa-f]{4}", tok):
                a += 5
            elif re.match(r"x[0-9A-Fa-f]{2}", tok):
                a += 3
            elif tok[:1] in ("n", "r", "t"):
                a += 1
        # emphasis marks of markdown in front of a host: *host*, _host_ (but "*.domain" is a finding)
        a = min(a, m.start())
        while a < m.start() and text[a] in "*_" and text[a:a + 2] != "*.":
            a += 1
        if a < m.start() and text[m.start() - 1] != ".":
            continue                          # "notthedomain.tld": another domain that ends with the same letters
        yield a, m.end(), text[a:m.end()].lower()


_NET_HOST = re.compile(r"(?<![A-Za-z0-9.-])(?:[A-Za-z0-9](?:[A-Za-z0-9-]*[A-Za-z0-9])?\.)+"
                       r"(?:local|lan|internal|home\.arpa|ts\.net)(?![A-Za-z0-9-])(?!\.[A-Za-z0-9])", re.I)


def find_net_hosts(text):
    for m in _NET_HOST.finditer(text):
        yield m.start(), m.end(), m.group(0)


# \\host\share : the host of a UNC path, two characters or more, with a share of two characters or more
# after it. (A regular expression written in a text - two backslashes, a word, a backslash, one letter -
# is not a path.)
_UNC = re.compile(r"(?<![\\A-Za-z0-9:])\\\\([A-Za-z0-9][A-Za-z0-9._$-]+)\\[A-Za-z0-9._$-]{2}")


def find_unc_hosts(text):
    for m in _UNC.finditer(text):
        yield m.start(1), m.end(1), m.group(1)


_WIN_PROFILE = re.compile(r"(?<![A-Za-z0-9])[A-Za-z]:[\\/]+(?:users|documents and settings)[\\/]+[^\\/\s\"'<>|:*?&;,)]+", re.I)
# the same without the drive letter: ...\Users\<name>\AppData
_WIN_PROFILE_NO_DRIVE = re.compile(r"(?<![A-Za-z0-9:\\/])\\+(?:users|documents and settings)\\+[^\\/\s\"'<>|:*?&;,)]+", re.I)
_POSIX_PROFILE = re.compile(r"(?<![A-Za-z0-9._~-])/(?:[A-Za-z]/|mnt/[A-Za-z]/)?(?:[Uu]sers|home)/[A-Za-z0-9._-]+"
                            r"|(?<![A-Za-z0-9._~-])/root/[A-Za-z0-9._-]+")


def find_profile_paths(text):
    for rx in (_WIN_PROFILE, _WIN_PROFILE_NO_DRIVE, _POSIX_PROFILE):
        for m in rx.finditer(text):
            yield m.start(), m.end(), m.group(0)


# an absolute Windows path with at least one folder and something below it: a drive letter, a colon, a
# folder, a separator. Folder names may be Cyrillic.
_WIN_PATH = re.compile(r"(?<![A-Za-z0-9])[A-Za-z]:[\\/]+[A-Za-z0-9_.$~ " + _CYR + r"-]+[\\/]+[A-Za-z0-9_.$~\\/ " + _CYR + r"-]*")
# a drive letter and ONE folder (D:\models): with a backslash only, and a name of three characters or
# more - "r:/t:" is a notation of the model notes, and a letter, a colon and "\n" stand in JSON text
_WIN_PATH_ONE = re.compile(r"(?<![A-Za-z0-9])[A-Za-z]:\\+[A-Za-z0-9_$~" + _CYR + r"-][A-Za-z0-9_.$~" + _CYR + r"-]{2,}")
# a path in a home folder: ~/.ssh/config, ~\x
_TILDE_PATH = re.compile(r"(?<![A-Za-z0-9_~/\\.-])~[\\/]+[A-Za-z0-9_.-]+(?:[\\/]+[A-Za-z0-9_.-]+)*")


def find_local_paths(text):
    seen = []
    for m in _WIN_PATH.finditer(text):
        v = m.group(0).rstrip(" .-")
        seen.append((m.start(), m.end()))
        if not re.match(r"(?i)[a-z]:[\\/]+(?:users|documents and settings)[\\/]", v):   # those are profile paths
            yield m.start(), m.start() + len(v), v
    for m in _WIN_PATH_ONE.finditer(text):
        if any(a <= m.start() < b for a, b in seen):
            continue
        if not re.match(r"(?i)[a-z]:\\+(?:users|documents and settings)$", m.group(0)):
            yield m.start(), m.end(), m.group(0)
    for m in _TILDE_PATH.finditer(text):
        yield m.start(), m.end(), m.group(0)


_EMAIL = re.compile(r"(?<![A-Za-z0-9._%+" + _CYR + r"-])[A-Za-z0-9" + _CYR + r"][A-Za-z0-9._%+" + _CYR + r"-]*"
                    r"@(?:[A-Za-z0-9-]+\.)+[A-Za-z]{2,24}(?![A-Za-z0-9-])")


def find_emails(text):
    for m in _EMAIL.finditer(text):
        yield m.start(), m.end(), m.group(0)


# user@host without a domain: the way an ssh target is written. The host begins with a letter: the model
# notes write a token budget as "retrunc@49k" (24 notes of known_models.txt, measured 2026-12-09), and that
# is no host. A target given by its address is found by the address rule.
_USER_AT_HOST = re.compile(r"(?<![A-Za-z0-9._%+@-])[A-Za-z_][A-Za-z0-9._-]+@[A-Za-z][A-Za-z0-9-]+(?!\.?[A-Za-z0-9@-])")
# host:path in a copy command: scp file host:folder/ , rsync ... host:~/x
_REMOTE_PATH = re.compile(r"\b(?:scp|rsync|sftp)\b[^\n]{0,160}?(?<![A-Za-z0-9._/\\:-])([A-Za-z][A-Za-z0-9._-]+):(?=[~/A-Za-z0-9._])(?!//)", re.I)
# ssh <options> host, when the word after ssh is not an ordinary one: it has a digit, a dot or an @
_SSH_HOST = re.compile(r"\bssh\s+(?:-[A-Za-z0-9]+(?:\s+[^\s-]\S*)?\s+)*((?=[A-Za-z0-9._@-]*[0-9.@])[A-Za-z][A-Za-z0-9._@-]+)", re.I)


def find_ssh_targets(text):
    for m in _USER_AT_HOST.finditer(text):
        yield m.start(), m.end(), m.group(0)
    for m in _REMOTE_PATH.finditer(text):
        # "name:31b" after the word scp is the tag of a model, not host:path: what follows the colon
        # begins with a digit and holds no slash
        rest = re.match(r"[^\s]*", text[m.end():m.end() + 120]).group(0)
        if rest[:1].isdigit() and "/" not in rest and "\\" not in rest:
            continue
        yield m.start(1), m.end(1), m.group(1)
    for m in _SSH_HOST.finditer(text):
        yield m.start(1), m.end(1), m.group(1)


_TOKENS = [re.compile(p) for p in (
    r"(?<![A-Za-z0-9_-])sk-[A-Za-z0-9_-]{20,}",                                  # OpenAI / Anthropic style keys
    r"(?<![A-Za-z0-9_])gh[pousr]_[A-Za-z0-9]{30,}",                              # GitHub tokens
    r"(?<![A-Za-z0-9_])github_pat_[A-Za-z0-9_]{30,}",
    r"(?<![A-Za-z0-9_])hf_[A-Za-z0-9]{30,}",                                     # Hugging Face tokens
    r"(?<![A-Za-z0-9_])xox[abprs]-[A-Za-z0-9-]{10,}",                            # Slack tokens
    r"(?<![A-Za-z0-9])AKIA[0-9A-Z]{16}(?![0-9A-Z])",                             # AWS access key ids
    r"(?<![A-Za-z0-9_-])AIza[0-9A-Za-z_-]{35}",                                  # Google API keys
    r"(?<![A-Za-z0-9_+/=-])eyJ[A-Za-z0-9_+/=.-]{40,}",                           # base64 of a JSON object: a JWT (with its dots), a tunnel token
    r"-----BEGIN [A-Z0-9 ]*PRIVATE KEY-----",                                    # a private key
    r"(?<![0-9])\d{8,10}:[A-Za-z0-9_-]{35}(?![A-Za-z0-9_-])",                    # Telegram bot tokens
    r"\bssh-(?:rsa|ed25519|dss)\s+AAAA[0-9A-Za-z+/]{40,}",                       # an ssh public key (names its owner)
)]
# name = value. The name is any identifier that HOLDS one of the words (secret_key, aws_secret_access_key,
# TunnelSecret, CF_API_TOKEN), also the Russian word for password. The word must END a part of the name:
# no lower-case letter follows it, but for a plural s ("t24_tokenizer" is the id of a test, and the
# fingerprint printed after it is no token; "secrets" and "api_keys" are names of credentials). The value
# has eight characters or more, with a letter and a digit; hex digits count (a token of 40 hex digits is a
# token). "token=4096" and "max_tokens = 20000" have no letter in the value and pass.
_SECRET_ASSIGN = re.compile(r"(?i)(?<![A-Za-z0-9])[A-Za-z0-9_-]*(?:api[_-]?key|secret|token|passwd|password|pwd|bearer|"
                            r"authorization|credential|парол[ьяюе])(?-i:(?![a-rt-z])(?!s[a-z]))[A-Za-z0-9_-]*"
                            r"[\"']?\s*[:=]\s*[\"']?(?:bearer\s+)?([A-Za-z0-9_\-./+=!@#$%^*]{8,})")
# a token with no name and no known prefix: 32 characters or more of letters, digits, "_" and "-" that
# look random - an upper case letter, a lower case letter, three digits, at most three separators, no
# run of seven lower case letters, at least 4 bits of entropy per character. (Measured 2026-12-09: without
# the last three conditions three model names of the knowledge page are taken for tokens; with them none.)
_BARE_TOKEN = re.compile(r"(?<![A-Za-z0-9_+/=.-])[A-Za-z0-9_-]{32,}(?![A-Za-z0-9_+/=.-])")


def _entropy(s):
    return -sum((s.count(c) / len(s)) * math.log2(s.count(c) / len(s)) for c in set(s))


def find_tokens(text):
    for rx in _TOKENS:
        for m in rx.finditer(text):
            yield m.start(), m.end(), m.group(0)
    for m in _SECRET_ASSIGN.finditer(text):
        v = m.group(1)
        if re.search(r"[0-9]", v) and re.search(r"[A-Za-z]", v):
            yield m.start(1), m.end(1), v
    for m in _BARE_TOKEN.finditer(text):
        v = m.group(0)
        if (re.search(r"[A-Z]", v) and re.search(r"[a-z]", v) and len(re.findall(r"[0-9]", v)) >= 3
                and len(re.findall(r"[_-]", v)) <= 3 and not re.search(r"[a-z]{7,}", v) and _entropy(v) >= 4.0):
            yield m.start(), m.end(), v


_META_TAG = re.compile(r"<meta\b[^<>]*>", re.I)
_MARKER_NAME_ATTR = re.compile(r"""\bname\s*=\s*["']?%s["']?(?=[\s/>])""" % re.escape(MARKER_NAME), re.I)
_CONTENT_ATTR = re.compile(r"""\bcontent\s*=\s*(?:"([^"]*)"|'([^']*)'|([^\s>]+))""", re.I)


def knowledge_markers(text):
    """[(position, content)] of every marker tag of gen_okf.py in `text`, in any spelling."""
    out = []
    for m in _META_TAG.finditer(text):
        tag = m.group(0)
        if _MARKER_NAME_ATTR.search(tag):
            c = _CONTENT_ATTR.search(tag)
            value = ""
            if c:
                value = [g for g in c.groups() if g is not None][0]
            out.append((m.start(), value.strip().lower()))
    return out


def find_private_marker(text):
    """A marker with any content but "public", and the words of the private marker wherever they stand."""
    seen = False
    for pos, value in knowledge_markers(text):
        if value != "public":
            seen = True
            yield pos, pos + 5, "private-local"
    if not seen:
        i = text.lower().find(MARKER_PRIVATE_VALUE)
        if i >= 0:
            yield i, i + len(MARKER_PRIVATE_VALUE), "private-local"


# A pointer to the coordinator's working notes, where the text itself says that it is one: "memory" and
# the name of a note (a lower-case name with two hyphens or more), such a name in the double brackets of
# the notes' own link syntax, "MEMORY.md", "auto-memory". The notes are private (2026-12-09), and the
# model notes of known_models.txt point to them by name. gen_okf.py leaves these pointers out of the
# public page; this rule holds that it did. (A name that stands in a sentence as a bare word is not a
# pointer anybody can tell from an ordinary compound word; the gate does not look for it.)
_NOTE_REF = re.compile(r"\bMEMORY\.md\b|\b[Aa]uto-memory\b|\b(?:[Mm]emory|MEMORY)\s+(?:note\s+)?[a-z][a-z0-9]*(?:-[a-z0-9]+){2,}"
                       r"|\[\[(?:[A-Z_]+:\s*)?[a-z][a-z0-9]*(?:-[a-z0-9]+){2,}\]\]")


def find_note_refs(text):
    for m in _NOTE_REF.finditer(text):
        yield m.start(), m.end(), m.group(0)


# ===================================================================================================
# THE ONE LIST: kind, reason, finder. A finder that yields a fourth field names the kind itself.
# ===================================================================================================
RULES = (
    ("tunnel-or-account-id",
     "a UUID or 32 hex digits within %d characters of the words tunnel / account / cloudflare / zone (English or "
     "Russian): the shape of a Cloudflare tunnel id and of an account id" % NEAR, find_ids),
    ("uuid",
     "any other UUID: the id of a tunnel, an account, a device or a disk. No published file needs one", find_uuids),
    ("cloudflare-tunnel-domain",
     "the words cfargotunnel / trycloudflare: the domain a tunnel's address is made of", find_cf),
    ("ipv4-address",
     "an IPv4 address: it names a machine or a network. The loopback and the 'any address' are on the allow-list", find_ipv4),
    ("ipv6-address",
     "an IPv6 address: it names a machine or a network", find_ipv6),
    ("mac-address",
     "a hardware (MAC) address: it names a network card", find_mac),
    ("site-subdomain",
     "a host name under the site's domain other than the site's own, the bare domain, or a pattern such as "
     "*.domain: another application of the owner", find_site_hosts),
    ("private-network-host",
     "a host name ending in .local / .lan / .internal / .home.arpa / .ts.net: a machine of a private network", find_net_hosts),
    ("unc-host",
     "the host of a UNC path (two backslashes, host, share): a machine of a private network", find_unc_hosts),
    ("home-machine-name",
     "the name of a machine - no name of a machine is on the allow-list: the name of the computer the gate runs "
     "on, a host or a host name of its ssh configuration (the home machines are its ssh hosts)", None),   # find_local_names
    ("account-name",
     "the name of a machine account: the account the gate runs under, a user of the ssh configuration", None),
    ("private-word",
     "an entry of the private word list of repo_guard.py, which is kept outside the repository: a name the machine "
     "does not tell - a home machine without an ssh entry, a person, another project", None),
    ("user-profile-path",
     "a path into a user profile (C:\\Users\\<name>, \\Users\\<name>, /home/<name>, /c/Users/<name>, /root/...): it "
     "carries an account name", find_profile_paths),
    ("local-path",
     "an absolute Windows path, or a path in a home folder (~/...): it describes the layout of a private disk", find_local_paths),
    ("email-address",
     "an e-mail address: it names a person or an account", find_emails),
    ("ssh-target",
     "an ssh target: user@host, the host of host:path in a copy command, or the host after the word ssh", find_ssh_targets),
    ("token",
     "something shaped like a credential: a key or token with a known prefix, base64 of a JSON object, a private "
     "key, an ssh public key, name = value where the name holds api_key / secret / token / passwd / password / pwd / "
     "bearer / authorization / credential (or the Russian word for password) and the value has a letter and a "
     "digit, or a long string that looks random",
     find_tokens),
    ("private-knowledge-page",
     "the marker of the PRIVATE product of gen_okf.py (the local bundle's graph page, built with the private notes)",
     find_private_marker),
    ("working-note-reference",
     "a pointer to the coordinator's private working notes: 'memory' and the name of a note, the name of a note in "
     "double square brackets, MEMORY.md, auto-memory",
     find_note_refs),
)
KINDS = tuple(r[0] for r in RULES)
NAME_KINDS = ("home-machine-name", "account-name", "private-word")

# ---------------------------------------------------------------------------------------------------
# THE ALLOW-LIST: kind, exact value (compared without case), reason. Exact values only.
# ---------------------------------------------------------------------------------------------------
ALLOW = (
    ("ipv4-address", "127.0.0.1", "the loopback address: every machine has it, it names none"),
    ("ipv4-address", "0.0.0.0", "the 'any address' placeholder: it names no machine"),
    ("site-subdomain", SITE_HOST, "the public site's own host name"),
)
_ALLOWED = {(k, v.lower()) for k, v, _ in ALLOW}


def is_allowed(kind, value):
    """Is this exact value on the allow-list?"""
    return (kind, " ".join(value.strip().lower().split())) in _ALLOWED


# ===================================================================================================
# Names: learned from the machine the gate runs on, and read from the private word list
# ===================================================================================================
PRIVATE_LIST_NAME = "repo_guard_private.txt"      # the private word list of repo_guard.py, in the git directory


def private_list_words(environ=None):
    """-> (entries that are searched for, number of "note:" entries, the file or None).
    Read the way repo_guard.load_private reads it: the file the variable REPO_GUARD_PRIVATE names, else
    <the folder of this script>/.git/<the name>. One entry per line; "#" begins a comment; a "note:"
    entry is only counted by repo_guard.py and is left out here."""
    env = os.environ if environ is None else environ
    cands = []
    if env.get("REPO_GUARD_PRIVATE"):
        cands.append(env["REPO_GUARD_PRIVATE"])
    cands.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".git", PRIVATE_LIST_NAME))
    for path in cands:
        if os.path.isfile(path):
            words, notes = [], 0
            try:
                with open(path, encoding="utf-8-sig") as fh:
                    for ln in fh:
                        ln = ln.strip()
                        if not ln or ln.startswith("#"):
                            continue
                        if ln.lower().startswith("note:"):
                            notes += 1
                        else:
                            words.append(ln)
            except (OSError, UnicodeDecodeError) as e:
                raise GateError("the private word list cannot be read: %s" % type(e).__name__)
            return words, notes, path
    return [], 0, None


def local_names(ssh_config=None, environ=None):
    """{name in lower case: (kind, where it was learned)}. `ssh_config`: a file to read instead of
    ~/.ssh/config (the selftests give one); "" reads none."""
    env = os.environ if environ is None else environ
    names = {}

    def add(value, kind, where, listed=False):
        v = " ".join((value or "").strip().strip('"').lower().split())
        if not v:
            return
        if not listed and (v in GENERIC_NAMES or len(v) < 2 or re.search(r"[*?!\s]", v)):
            return                            # a pattern of the ssh configuration, a general word, one letter
        names.setdefault(v, (kind, where))

    for key in ("USERNAME", "USER", "LOGNAME"):
        add(env.get(key), "account-name", "the account the gate runs under")
    home = os.path.expanduser("~")
    if home and home != "~":
        add(os.path.basename(home.rstrip("\\/")), "account-name", "the account the gate runs under")
    add(env.get("COMPUTERNAME"), "home-machine-name", "the name of this computer")
    try:
        add(socket.gethostname().split(".")[0], "home-machine-name", "the name of this computer")
    except OSError:
        pass
    if ssh_config is None:
        ssh_config = os.path.join(home, ".ssh", "config")
    if ssh_config and os.path.isfile(ssh_config):
        try:
            with open(ssh_config, encoding="utf-8", errors="replace") as fh:
                lines = fh.read().splitlines()
        except OSError as e:
            raise GateError("the ssh configuration cannot be read: %s" % type(e).__name__)
        for ln in lines:
            m = re.match(r"\s*(host|hostname|user)\s*[=\s]\s*(.+?)\s*$", ln, re.I)
            if not m:
                continue
            key = m.group(1).lower()
            if key == "user":
                add(m.group(2), "account-name", "a user of the ssh configuration")
            else:
                for part in (m.group(2).split() if key == "host" else [m.group(2)]):
                    add(part, "home-machine-name", "a host of the ssh configuration" if key == "host"
                        else "a host name of the ssh configuration")
    for word in private_list_words(env)[0]:
        add(word, "private-word", "an entry of the private word list", True)
    return names


def _is_alnum(ch):
    return ("0" <= ch <= "9") or ("a" <= ch <= "z") or ("A" <= ch <= "Z")


def find_local_names(text, names):
    """Yields (start, end, value, kind) for the first occurrence of each name.
    A name made of letters, digits, "_" and "-" is found as a whole word (as repo_guard.py does), also
    with a plural s or a number glued to it when it has four characters or more; any other name - a
    host name with dots, a name of two words - is found wherever it stands, with any blanks between its
    words. A name of the MACHINE that is shorter than MIN_NAME_LEN is found only as the host after the
    word ssh: a word of two letters stands in ordinary text everywhere."""
    if not names:
        return
    low = text.lower()
    if len(low) != len(text):                 # a letter whose lower case is longer: keep the positions right
        low = "".join(c.lower() if len(c.lower()) == 1 else c for c in text)
    for name in sorted(names, key=lambda n: (-len(n), n)):
        kind, _where = names[name]
        listed = kind == "private-word"
        if len(name) < MIN_NAME_LEN and not listed:
            m = re.search(r"\bssh\s+(?:-[a-z0-9]+(?:\s+[^\s-]\S*)?\s+)*(?:[a-z0-9._-]+@)?(%s)(?![a-z0-9._-])" % re.escape(name), low)
            if m:
                yield m.start(1), m.end(1), text[m.start(1):m.end(1)], kind
            continue
        if re.search(r"\s", name):
            m = re.search(r"\s+".join(re.escape(p) for p in name.split()), low)
            if m:
                yield m.start(), m.end(), text[m.start():m.end()], kind
            continue
        simple = re.fullmatch(r"[a-z0-9_-]+", name) is not None
        i = low.find(name)
        while i >= 0:
            j = i + len(name)
            if not simple:
                yield i, j, text[i:j], kind
                break
            if i == 0 or not _is_alnum(low[i - 1]):
                k = j
                if len(name) >= 4:
                    if low[k:k + 1] == "s":
                        k += 1
                    else:
                        while k < len(low) and low[k].isdigit() and k - j < 6:
                            k += 1
                if k >= len(low) or not _is_alnum(low[k]):
                    yield i, j, text[i:j], kind
                    break
            i = low.find(name, i + 1)


# ===================================================================================================
# Scanning
# ===================================================================================================
def scan_text(text, names=None):
    """-> [(kind, value, start, end)] for every private item of `text`, allowed values left out, and
    [(kind, value)] for the allowed ones. One entry per occurrence, except names (first occurrence)."""
    found, allowed = [], []

    def take(kind, a, b, v):
        if is_allowed(kind, v):
            allowed.append((kind, v))
        else:
            found.append((kind, v, a, b))

    for kind, _why, finder in RULES:
        if finder is None:
            continue
        for hit in finder(text):
            take(hit[3] if len(hit) > 3 else kind, hit[0], hit[1], hit[2])
    for a, b, v, kind in find_local_names(text, names or {}):
        take(kind, a, b, v)
    return found, allowed


def _json_unescape(text):
    """Backslash escapes resolved the way a JSON or JavaScript parser does it: \\uXXXX, \\xHH, \\n, \\t.
    A backslash in front of anything else is dropped - also in front of a u that no four hex digits
    follow, as in a Windows path in plain text (the folder "users" after a backslash)."""
    def rep(m):
        s = m.group(1)
        if len(s) == 5 or (len(s) == 3 and s[0] == "x"):      # u and four hex digits; x and two
            return chr(int(s[1:], 16))
        return {"n": "\n", "t": "\t", "r": "\r"}.get(s, s)
    return re.sub(r"\\(u[0-9A-Fa-f]{4}|x[0-9A-Fa-f]{2}|.)", rep, text)


# zero-width space, non-joiner, joiner, left-to-right and right-to-left marks, soft hyphen, word joiner
# and the invisible operators, the byte order mark, the Mongolian vowel separator
_INVISIBLE = re.compile("[" + "".join(chr(c) for c in (0xAD, 0x180E, 0x200B, 0x200C, 0x200D, 0x200E, 0x200F,
                                                       0x2060, 0x2061, 0x2062, 0x2063, 0x2064, 0xFEFF)) + "]")
_TAG = re.compile(r"<[^<>]{0,2000}>")


def _plain(text):
    """Invisible characters removed; compatibility characters (full-width digits and dots) made plain."""
    return unicodedata.normalize("NFKC", _INVISIBLE.sub("", text))


def _resolved(text):
    return urllib.parse.unquote(_json_unescape(html.unescape(text)))


def variants(text):
    """[(what was done, text)]: the text as it is, then as a browser or a JSON parser reads it, then
    without invisible characters, then without its tags."""
    out, seen = [("", text)], {text}

    def add(label, v):
        if v not in seen:
            seen.add(v)
            out.append((label, v))

    v = text
    for label, fn in (("HTML entities are resolved", html.unescape), ("JSON escapes are resolved", _json_unescape),
                      ("%XX escapes are resolved", urllib.parse.unquote)):
        v = fn(v)
        add(label, v)
    add("invisible characters are removed", _plain(v))
    if "<" in text:
        add("the tags are taken out", _plain(_resolved(_TAG.sub("", text))))
        add("the tags are replaced by a blank", _plain(_resolved(_TAG.sub(" ", text))))
    return out


class Part(object):
    """One text of a file. `where` says what it is (a page of a PDF, the document information ...).
    `exact`: a finding is reported with line and column. `lines` and `sep`: the text is the lines of a
    page joined with `sep`; then only a finding that reaches across a line break counts - everything
    else was found in the page text itself."""
    __slots__ = ("where", "text", "exact", "lines", "sep", "ends")

    def __init__(self, where, text=None, exact=True, lines=None, sep=""):
        self.where, self.exact, self.lines, self.sep = where, exact, lines, sep
        self.ends = None
        if lines is not None:
            self.text = sep.join(lines)
            self.ends, pos = [], 0
            for ln in lines[:-1]:
                pos += len(ln)
                self.ends.append(pos)         # where a line ends in the joined text
                pos += len(sep)
        else:
            self.text = text

    def spans_break(self, a, b):
        """Does [a, b) hold characters of two lines?"""
        i = bisect.bisect_right(self.ends, a)
        return i < len(self.ends) and b > self.ends[i] + len(self.sep)

    def lines_of(self, a, b):
        i = bisect.bisect_right(self.ends, a)
        j = bisect.bisect_left(self.ends, b)
        return self.lines[i:j + 1]


_PLAIN_NUMBER = re.compile(r"\s*[0-9]+(?:[.,][0-9]+)?\s*%?\s*$")


def _as_part(p):
    return p if isinstance(p, Part) else Part(p[0], p[1])


def _place(text, pos):
    line = text.count("\n", 0, pos) + 1
    col = pos - (text.rfind("\n", 0, pos) + 1) + 1
    return "line %d, column %d" % (line, col)


def _key(kind, value):
    return kind, re.sub(r"[\\/]+", "/", " ".join(value.lower().split()))


def scan_parts(parts, names=None):
    """parts = [Part, or (where, text)] -> (findings, allowed). A finding is
    {kind, value, place, count}: one per distinct value of a kind, with the place of its first
    occurrence and the number of occurrences in the text as it is."""
    findings, order, allowed = {}, [], {}

    def keep(kind, value, place, counts):
        k = _key(kind, value)
        if k not in findings:
            findings[k] = {"kind": kind, "value": value, "place": place, "count": 0}
            order.append(k)
        if counts:
            findings[k]["count"] += 1

    for part in (_as_part(p) for p in parts):
        if part.lines is not None:
            # the lines of a page, joined: a value that a line break splits
            found, _ok = scan_text(part.text, names)
            for kind, value, a, b in found:
                if not part.spans_break(a, b):
                    continue
                if kind == "ipv4-address" and all(_PLAIN_NUMBER.match(ln) for ln in part.lines_of(a, b)):
                    continue                  # a column of numbers (1.5 / 2.5 / 3.5) is not a broken address
                keep(kind, value, part.where, False)
            continue
        for label, v in variants(part.text):
            found, ok = scan_text(v, names)
            for kind, value in ok:
                allowed[(kind, value.lower())] = allowed.get((kind, value.lower()), 0) + (1 if not label else 0)
            for kind, value, a, _b in found:
                place = part.where
                if part.exact:
                    place = (part.where + ", " if part.where else "") + _place(v, a)
                keep(kind, value, place + (" (after %s)" % label if label else ""), not label)
    return [findings[k] for k in order], allowed


# ---------------------------------------------------------------------------------------------------
# Text files
# ---------------------------------------------------------------------------------------------------
_BOMS = ((codecs.BOM_UTF8, "utf-8-sig", "UTF-8 with a byte order mark"),
         (codecs.BOM_UTF32_LE, "utf-32", "UTF-32"), (codecs.BOM_UTF32_BE, "utf-32", "UTF-32"),
         (codecs.BOM_UTF16_LE, "utf-16", "UTF-16"), (codecs.BOM_UTF16_BE, "utf-16", "UTF-16"))


def decode_text(data, name):
    """The text of a file -> (how it was read, text). By its byte order mark; without one it must be
    UTF-8. A file the gate cannot read as text is not passed as bytes: GateError (exit code 2)."""
    if not data:
        raise GateError("%s is empty (0 bytes): there is nothing to publish in it" % name)
    for bom, enc, label in _BOMS:
        if data.startswith(bom):
            try:
                text = data.decode(enc)
            except UnicodeDecodeError as e:
                raise GateError("%s begins with the byte order mark of %s and is not valid %s (%s)" % (name, label, label, e.reason))
            how = "text, %s" % label
            break
    else:
        try:
            text = data.decode("utf-8")
        except UnicodeDecodeError:
            raise GateError("%s is not valid UTF-8 and has no byte order mark: the gate does not guess an encoding, "
                            "and a file it cannot read is not published" % name)
        how = "text, UTF-8"
    if "\x00" in text:
        raise GateError("%s holds a zero byte: it is not a text the gate can read (UTF-16 or UTF-32 without a byte "
                        "order mark, or a binary file)" % name)
    return how, text


_DATA_URI = re.compile(r"data:[A-Za-z0-9.+/_-]{0,80}(?:;[A-Za-z0-9=._-]{1,40}){0,3};base64,([A-Za-z0-9+/=_\-\s]{16,})")


def _maybe_text(raw):
    """bytes -> text when they are text (by byte order mark, or UTF-8) and mostly printable; else None."""
    try:
        _how, t = decode_text(raw, "x")
    except GateError:
        return None
    if not t.strip():
        return None
    printable = sum(1 for c in t if c in "\t\r\n" or c >= " ")
    return t if printable >= 0.95 * len(t) else None


def data_uri_parts(text):
    """The content of every data: URI that is base64 of TEXT (an image is not text; the gate cannot read it)."""
    parts = []
    for n, m in enumerate(_DATA_URI.finditer(text), 1):
        payload = re.sub(r"\s+", "", m.group(1)).replace("-", "+").replace("_", "/")
        try:
            raw = base64.b64decode(payload + "=" * (-len(payload) % 4))
        except ValueError:
            continue
        t = _maybe_text(raw)
        if t is not None:
            parts.append(Part("the content of data: URI no. %d (base64 of text), at %s" % (n, _place(text, m.start())), t))
    return parts


# ---------------------------------------------------------------------------------------------------
# PDF
# ---------------------------------------------------------------------------------------------------
def _printable_share(b):
    if not b:
        return 0.0
    return sum(1 for c in b if c in (9, 10, 13) or 32 <= c < 127) / float(len(b))


def _text_share(u):
    """The share of characters of a decoded text that are text (the replacement character U+FFFD is not)."""
    if not u:
        return 0.0
    return sum(1 for ch in u if ch in "\t\n\r" or (ch != "\ufffd" and ch.isprintable())) / float(len(u))


def _stream_texts(c):
    """The texts of one inflated stream: [] when it is not text.

    UTF-8 first, measured over the WHOLE stream: XMP metadata is UTF-8, and a stream with Cyrillic in it is
    mostly bytes above 127, which the single-byte rule below drops; and a stream whose first 4000 bytes are
    ASCII and whose Cyrillic part comes later was read as Latin-1, where "пароль" is no word (external
    audit 5.2, 2026-12-11). A stream that is not valid UTF-8 is read with the replacement character too, and
    in addition by the old rule (single bytes, when the first 4000 are text) - so a stream the old rule read
    is still read, never less."""
    try:
        u, strict = c.decode("utf-8"), True
    except UnicodeDecodeError:
        u, strict = c.decode("utf-8", errors="replace"), False
    out = [u] if _text_share(u) >= 0.9 else []
    if not (strict and out) and _printable_share(c[:4000]) >= 0.9:
        out.append(c.decode("latin-1"))
    return out


def pdf_structure_text(data):
    """The bytes of a PDF that are text without any font: everything outside the streams, and every
    stream that inflates to text (object streams, XMP metadata, page content with literal strings).
    At the end: every hex string that begins with the mark of UTF-16 (the way a title with a letter
    outside Latin-1 is stored), decoded."""
    out = [re.sub(rb"(?s)stream\r?\n.*?endstream", b" ", data).decode("latin-1")]
    for m in re.finditer(rb"(?s)stream\r?\n(.*?)\r?\n?endstream", data):
        body = m.group(1)
        cands = [body]
        s = body.strip()
        if s.endswith(b"~>"):
            try:
                cands.insert(0, base64.a85decode(s if s.startswith(b"<~") else b"<~" + s, adobe=True))
            except ValueError:
                pass
        for c in cands:
            try:
                c = zlib.decompress(c)
            except zlib.error:
                pass
            got = _stream_texts(c)
            if got:
                out += got
                break
    text = "\n".join(out)
    decoded = []
    for m in re.finditer(r"<\s*((?:[Ff][Ee]\s*[Ff][Ff])(?:\s*[0-9A-Fa-f]){4,})\s*>", text):
        h = re.sub(r"\s+", "", m.group(1))
        try:
            decoded.append(bytes.fromhex(h[:len(h) - len(h) % 4]).decode("utf-16"))
        except (ValueError, UnicodeDecodeError):
            pass
    if decoded:
        text += "\n" + "\n".join(decoded)
    return text


def _page_parts(i, text):
    """The text of page i, and the same text with its line breaks taken out."""
    parts = [Part("page %d" % i, text)]
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
    if len(lines) > 1:
        parts.append(Part("page %d, in a value that a line break splits (the lines put together)" % i, exact=False, lines=lines, sep=""))
        parts.append(Part("page %d, in a value that a line break splits (the lines put together with a blank)" % i,
                          exact=False, lines=lines, sep=" "))
    return parts


def _attachment_part(name, raw, path):
    t = _maybe_text(raw) if raw else ""
    if t is None:
        raise GateError("%s carries an attached file that is not text: the gate cannot read it, so the PDF is not published"
                        % os.path.basename(path))
    return Part("the attached file no. %s" % name, t or "", exact=False)


def _fitz_parts(fitz, path):
    parts = []
    with fitz.open(path) as doc:
        if getattr(doc, "needs_pass", False):
            raise GateError("%s asks for a password: its text cannot be read" % os.path.basename(path))
        for k, v in sorted((doc.metadata or {}).items()):
            if v:
                parts.append(Part("document information '%s'" % k, str(v), exact=False))
        xmp = doc.get_xml_metadata() if hasattr(doc, "get_xml_metadata") else ""
        if xmp:
            parts.append(Part("XMP metadata", xmp))
        for n, entry in enumerate(doc.get_toc(simple=True) or [], 1):
            parts.append(Part("outline entry %d (a bookmark)" % n, str(entry[1]), exact=False))
        for i, page in enumerate(doc, 1):
            parts += _page_parts(i, page.get_text())
            for ln in page.get_links():
                if ln.get("uri"):
                    parts.append(Part("a link on page %d" % i, str(ln["uri"]), exact=False))
            for annot in (page.annots() or []):
                info = annot.info or {}
                t = "\n".join(str(info.get(k) or "") for k in ("content", "title", "subject", "name"))
                if t.strip():
                    parts.append(Part("an annotation on page %d" % i, t, exact=False))
            for wdg in (page.widgets() or []):
                t = "\n".join(str(getattr(wdg, k, "") or "") for k in ("field_name", "field_label", "field_value"))
                if t.strip():
                    parts.append(Part("a form field on page %d" % i, t, exact=False))
        for n in range(doc.embfile_count()):
            info = doc.embfile_info(n) or {}
            t = "\n".join(str(info.get(k) or "") for k in ("name", "filename", "ufilename", "desc", "description"))
            parts.append(Part("the name of attached file no. %d" % (n + 1), t, exact=False))
            parts.append(_attachment_part(str(n + 1), doc.embfile_get(n), path))
    return parts


def _pdf_null(o):
    """A pypdf object resolved, or None for null: a reference to an object that does not exist or to null."""
    if o is None:
        return None
    if hasattr(o, "get_object"):
        o = o.get_object()
    if o is None or type(o).__name__ == "NullObject":
        return None
    return o


# The first pypdf that _pypdf_parts can rely on. It needs two things of it:
#   - PdfReader.attachments (its changelog: 3.5.0, "Add reader.attachments public interface"). An older one (PyPDF2 3.0.1
#     installed under the name pypdf) stopped the gate with an AttributeError (external audit 5.2, 2026-12-11);
#   - str() of a reference (IndirectObject) gives the object it points to: the text of an annotation, of an entry of the
#     document information, of a form field may be stored as a reference, and _pypdf_parts reads them with str(). The
#     class IndirectObject has its own __str__ since 4.1.0 (its changelog, 2024-03-03: "Automatic access to pointed
#     object for IndirectObject (#2464)"; the class in the source of 4.0.2 has no __str__, in 4.1.0 it has). Before, str()
#     gave "IndirectObject(9, 0, ...)", and the text behind the reference was not read: a private item in it passed.
#     (A review of the integration of the external audit, 2026-12-12: the floor was 3.5.0.)
# The gate asks the installed pypdf for both (_pypdf_lacks), not for its version number. It is tested with pypdf 6.13.3.
PYPDF_MIN = "4.1.0"


def _pypdf_lacks(pypdf):
    """-> what the installed pypdf lacks that _pypdf_parts needs (see PYPDF_MIN), or "" when it lacks nothing."""
    if not hasattr(pypdf.PdfReader, "attachments"):
        return "it has no PdfReader.attachments"

    class _OneObject(object):                       # a "reader" that holds one text object
        def get_object(self, _ref):
            return pypdf.generic.TextStringObject("text behind a reference")
    try:
        ok = str(pypdf.generic.IndirectObject(1, 0, _OneObject())) == "text behind a reference"
    except Exception:
        ok = False
    if not ok:
        return "str() of a reference (IndirectObject) does not give the text it points to"
    return ""


def _pypdf_parts(pypdf, path):
    parts = []
    lacks = _pypdf_lacks(pypdf)
    if lacks:
        raise GateError("pypdf %s cannot read every part of %s: %s. Install pypdf %s or later (tested: 6.13.3), or PyMuPDF"
                        % (getattr(pypdf, "__version__", "?"), os.path.basename(path), lacks, PYPDF_MIN))
    rd = pypdf.PdfReader(path)
    if rd.is_encrypted:
        try:
            ok = rd.decrypt("")
        except Exception:
            ok = 0
        if not ok:
            raise GateError("%s asks for a password: its text cannot be read" % os.path.basename(path))
    for k, v in sorted((rd.metadata or {}).items()):
        if v:
            parts.append(Part("document information '%s'" % k, str(v), exact=False))
    # the XMP metadata, as PyMuPDF gives it (external audit 5.2, 2026-12-11: the pypdf path did not read it)
    meta = _pdf_null(rd.trailer["/Root"].get("/Metadata"))
    if meta is not None:
        if not hasattr(meta, "get_data"):
            raise GateError("%s: its /Metadata is not a stream" % os.path.basename(path))
        xmp = meta.get_data()
        if xmp:
            parts.append(Part("XMP metadata", xmp.decode("utf-8", errors="replace")))

    def walk(items, acc):
        for it in items or []:
            if isinstance(it, list):
                walk(it, acc)
            else:
                acc.append(str(getattr(it, "title", "") or ""))
    titles = []
    walk(rd.outline, titles)
    for n, t in enumerate(titles, 1):
        parts.append(Part("outline entry %d (a bookmark)" % n, t, exact=False))
    for i, page in enumerate(rd.pages, 1):
        parts += _page_parts(i, page.extract_text() or "")
        # /Annots is resolved here, not by iterating it: it may be a reference to the array (old pypdf: "'IndirectObject'
        # object is not iterable"), a reference to nothing or to null (which the PDF reference reads as null: no
        # annotation), and an element may be such a reference too. Anything else is not read: GateError (external
        # audit 5.2, 2026-12-11: these legal files stopped the gate with an AttributeError)
        annots = _pdf_null(page.get("/Annots"))
        if annots is not None and not isinstance(annots, list):
            raise GateError("%s: /Annots of page %d is not an array" % (os.path.basename(path), i))
        for ref in annots or []:
            a = _pdf_null(ref)
            if a is None:
                continue
            if not isinstance(a, dict):
                raise GateError("%s: an annotation of page %d is not a dictionary" % (os.path.basename(path), i))
            t = "\n".join(str(a.get(k) or "") for k in ("/Contents", "/T", "/Subj", "/TU", "/V"))
            act = a.get("/A")
            if act is not None:
                t += "\n" + str(act.get_object().get("/URI") or "")
            if t.strip():
                parts.append(Part("an annotation, a link or a form field on page %d" % i, t, exact=False))
    for name, field in sorted((rd.get_fields() or {}).items()):
        parts.append(Part("a form field", "%s\n%s" % (name, field.get("/V") or ""), exact=False))
    n = 0
    for name, blobs in sorted((rd.attachments or {}).items()):
        for raw in blobs:
            n += 1
            parts.append(Part("the name of attached file no. %d" % n, str(name), exact=False))
            parts.append(_attachment_part(str(n), raw, path))
    return parts


def pdf_parts(path, reader=None):
    """-> (name of the reader, [Part]). Raises GateError when no library can read the text.
    `reader`: "fitz" or "pypdf" to take that library - and only that one: a reader asked for and not installed is a
    GateError (external audit 5.2, 2026-12-11: "fitz" without PyMuPDF fell back to pypdf without a word); None takes
    the first installed. pdf_self_test() uses it."""
    if reader not in (None, "fitz", "pypdf"):
        raise GateError("unknown PDF reader %r (fitz, pypdf or none)" % (reader,))
    with open(path, "rb") as fh:
        data = fh.read()
    if not data.startswith(b"%PDF-"):
        raise GateError("%s is named .pdf and does not begin with %%PDF-" % os.path.basename(path))
    # read last: a finding that is in the text of a page is reported with its page
    st = pdf_structure_text(data)
    structure = [Part("the bytes outside the page text (document structure, metadata, link targets)", st, exact=False)]
    if "\x00" in st:
        structure.append(Part("the UTF-16 strings of the document structure", st.replace("\x00", ""), exact=False))
    fitz = None
    if reader in (None, "fitz"):
        try:
            import fitz
        except ImportError:
            fitz = None
        if fitz is None and reader == "fitz":
            raise GateError("PyMuPDF (fitz) was asked for to read %s and cannot be imported" % os.path.basename(path))
    if fitz is not None:
        try:
            parts = _fitz_parts(fitz, path)
        except GateError:
            raise
        except Exception as e:                                   # a damaged file: not read, so not published
            raise GateError("PyMuPDF cannot read %s: %s" % (os.path.basename(path), type(e).__name__))
        return "PyMuPDF %s" % getattr(fitz, "pymupdf_version", getattr(fitz, "VersionBind", "")), parts + structure
    try:
        import pypdf
    except ImportError:
        raise GateError("the text of %s cannot be read: neither PyMuPDF (fitz) nor pypdf can be imported. "
                        "Install one of them; a PDF that was not read is not published" % os.path.basename(path))
    try:
        parts = _pypdf_parts(pypdf, path)
    except GateError:
        raise
    except Exception as e:
        raise GateError("pypdf cannot read %s: %s" % (os.path.basename(path), type(e).__name__))
    return "pypdf %s" % getattr(pypdf, "__version__", ""), parts + structure


def file_parts(path):
    """-> (how it was read, [Part])."""
    if path.lower().endswith(".pdf"):
        return pdf_parts(path)
    try:
        with open(path, "rb") as fh:
            data = fh.read()
    except OSError as e:
        raise GateError("cannot read %s: %s" % (os.path.basename(path), type(e).__name__))
    if data.startswith(b"%PDF-"):
        return pdf_parts(path)
    how, text = decode_text(data, os.path.basename(path))
    return how, [Part("", text)] + data_uri_parts(text)


def check_public_knowledge(path):
    """-> list of reasons why the file is NOT the public product of gen_okf.py ([] when it is)."""
    try:
        with open(path, "rb") as fh:
            _how, text = decode_text(fh.read(), os.path.basename(path))
    except (OSError, GateError) as e:
        return ["cannot be read as text: %s" % e]
    return public_knowledge_problems(text)


def public_knowledge_problems(text):
    """The same for the text of a page (gen_okf.py asks before it writes the page)."""
    why = []
    markers = [value for _pos, value in knowledge_markers(text)]
    if any(v != "public" for v in markers) or MARKER_PRIVATE_VALUE in text.lower():
        why.append("it carries the marker of the PRIVATE product (%s)" % MARKER_PRIVATE)
    if "public" not in markers:
        why.append("it does not carry the marker of the public product (%s)" % MARKER_PUBLIC)
    elif len(markers) != 1:
        why.append("it carries %d markers; the public product carries exactly one" % len(markers))
    m = re.search(r'<script id="data" type="application/json">(.*?)</script>', text, re.S)
    if not m:
        why.append('it has no data block (<script id="data" type="application/json">)')
        return why
    try:
        data = json.loads(m.group(1).replace("<\\/", "</"))
        types = {str(d.get("type")) for d in data["docs"].values()} | {str(n.get("type")) for n in data["nodes"]}
        paths = set(data["docs"]) | {str(n.get("id")) for n in data["nodes"]}
    except (ValueError, KeyError, TypeError, AttributeError) as e:
        why.append("its data block cannot be read: %s" % e)
        return why
    extra = sorted(t for t in types if t not in PUBLIC_DOC_TYPES)
    if extra:
        why.append("its data block holds documents of a type the public page does not have: %s" % ", ".join(extra))
    if any(p.startswith("/lessons/") for p in paths):
        why.append("its data block holds %d document(s) under /lessons/ - the private notes"
                   % sum(1 for p in paths if p.startswith("/lessons/")))
    return why


# ---------------------------------------------------------------------------------------------------
# The gate's own samples: made-up items of every kind that MUST be found, and texts that must pass.
# Checked at every start. If a pattern was edited into something that no longer finds its sample,
# the gate says so and ends with exit code 2 instead of letting everything through.
# Every value is made up. Those with the shape of an id, of a private-range address or of a key header
# are put together here, at run time, and a folder name in a profile path is written as x's: so
# repo_guard.py, which reads this file before a commit, finds nothing in it. (It takes x's for a
# placeholder; this gate has no such exception.)
# ---------------------------------------------------------------------------------------------------
_S_UUID_1 = "-".join(("0a1b2c3d", "4e5f", "4a6b", "8c7d", "9e0f1a2b3c4d"))
_S_UUID_2 = "-".join(("5b6c7d8e", "9f0a", "4b1c", "8d2e", "3f4a5b6c7d8e"))
_S_LAN = ".".join(("192", "168", "1", "20"))
_S_DOC = ".".join(("203", "0", "113", "7"))
_S_V6 = ":".join(("2001", "db8", "85a3", "", "8a2e", "370", "7334"))
_S_MAC = ":".join(("00", "1A", "2B", "3C", "4D", "5E"))
_S_KEY = "-----BEGIN OPENSSH PRIVATE" + " KEY-----"
_S_HEX40 = "0123456789abcdef" * 2 + "01234567"
_S_RANDOM = "Zx9Kq2Lm8Tn4Rv6Bw1Yc3Hd5" + "Qp7Zx9Kq2Lm8Tn4R"
_S_BS = "\\"
_SAMPLE_NAMES = {"gatesamplebox": ("home-machine-name", "a sample"), "gatesampleuser": ("account-name", "a sample"),
                 "gatesampleword": ("private-word", "a sample"), "gatesample person": ("private-word", "a sample"),
                 "gq": ("home-machine-name", "a sample")}
SAMPLES_FOUND = (
    ("tunnel-or-account-id", "tunnel id %s was created" % _S_UUID_1),
    ("tunnel-or-account-id", "аккаунт 0a1b2c3d4e5f4a6b8c7d9e0f1a2b3c4d"),
    ("uuid", "GPU-%s was lost" % _S_UUID_2),
    ("cloudflare-tunnel-domain", "CNAME to x." + "cfargo" + "tunnel.com"),
    ("ipv4-address", "the stand answers at %s." % _S_DOC),
    ("ipv4-address", "inside the network: %s:11434" % _S_LAN),
    ("ipv4-address", "It died.%s answered" % _S_DOC),
    ("ipv4-address", "the address <b>%s</b>.%s" % (_S_DOC.rsplit(".", 1)[0], _S_DOC.rsplit(".", 1)[1])),
    ("ipv4-address", "the address %s%s%s" % (_S_DOC[:5], chr(0x200B), _S_DOC[5:])),
    ("ipv6-address", "it also answers at %s" % _S_V6),
    ("mac-address", "the card %s" % _S_MAC),
    ("site-subdomain", "see https://other-app.%s/login" % SITE_DOMAIN),
    ("site-subdomain", "hosted at %s." % SITE_DOMAIN),
    ("site-subdomain", "the certificate is for *.%s" % SITE_DOMAIN),
    ("private-network-host", "copy it to gatesample.local first"),
    ("unc-host", "it lies on " + _S_BS * 2 + "gatesamplenas" + _S_BS + "share" + _S_BS + "x"),
    ("home-machine-name", "the box gatesamplebox was rebooted"),
    ("home-machine-name", "then: ssh gq nvidia-smi"),
    ("account-name", "logged in as gatesampleuser"),
    ("private-word", "ask about gatesampleword tomorrow"),
    ("private-word", "written by Gatesample  Person in May"),
    ("user-profile-path", "C:\\Users\\xxxxxxxx\\AppData\\Local\\Temp\\x.log"),
    ("user-profile-path", "C:\\\\Users\\\\xxxxxxxx\\\\x"),
    ("user-profile-path", "see /home/xxxxxxxx/bench/site"),
    ("user-profile-path", "under ..." + _S_BS + "Users" + _S_BS + "xxxxxxxx" + _S_BS + "AppData"),
    ("local-path", "D:\\temp\\blobs\\sha256-00"),
    ("local-path", "the models are in D:" + _S_BS + "models"),
    ("local-path", "the key is ~/.ssh/config"),
    ("email-address", "write to someone@example.org"),
    ("ssh-target", "ssh gatesample@gpubox uptime"),
    ("ssh-target", "scp page.html gatesamplehost:bench/site/"),
    ("token", "hf_" + "A1b2C3d4E5f6G7h8I9j0K1l2M3n4O5p6"),
    ("token", "api_key = " + "Zx9Kq2Lm8Tn4Rv6Bw1Yc3Hd5"),
    ("token", "token: " + _S_HEX40),
    ("token", "password: " + "Hunter2" + "!x"),
    ("token", '{"TunnelSecret":"' + _S_RANDOM[:27] + '="}'),
    ("token", "the key " + _S_RANDOM + " was used"),
    ("token", _S_KEY),
    ("private-knowledge-page", "<head>" + MARKER_PRIVATE + "</head>"),
    ("private-knowledge-page", "<meta content='%s' name='%s'>" % (MARKER_PRIVATE_VALUE, MARKER_NAME)),
    ("working-note-reference", "one sample per cell (see memory gate-sample-note-name)"),
    ("working-note-reference", "a third data point for [[gate-sample-note-name]]"),
)
SAMPLES_CLEAN = (
    "NVIDIA driver 32.0.16.1060, llama.cpp b11457, Ollama 0.20.5; listening on 127.0.0.1:11434 and 0.0.0.0",
    "the public page is https://%s/ and the stand is called the GPU stand" % SITE_HOST,
    "a link: https%%3A%%2F%%2F%s%%2F and *%s* in bold" % (SITE_HOST, SITE_HOST),
    "sha256 112638d7b402c34f5ed33faad7630893a3bdfcdbdfe7ac006bd44d7a5336c482, 12,176 rows, 31.67/32, 1.2.3 and 300.1.2.3",
    "hf.co/bartowski/some-model-GGUF:Q4_K_M ran with temperature 0.2; the token budget was 4096; token=4096; max_tokens = 20000",
    "scp was not used; ssh exit 255 is not a verdict; the three files were copied to the site",
    "the results were copied with scp and then gemma4:31b was run again",
    "a backslash in plain text: the unit tests\\units, \\u12 and \\x4 are no escapes",
    "the token budget retrunc@49k; 12.5 tokens per second; top_p=0.95, temperature=0.2",
    "the time 12:05:09, the ratio 1::2, the style a::before, the cross-links r:/t: of a report row",
    "hf.co/someone/Qwen3.8-27B-TURBO-Fable-Cold-Fusion-711-Instruct-GGUF:Q4_K_M uses ~17GB of memory at ~58 tok/s",
    'the fingerprint of a test: "t24_tokenizer": "%s"; the tokenizer=bpe32k-v2 setting' % ("0123456789abcdef" * 4),
    "the grader reads " + _S_BS * 2 + "frac" + _S_BS + "s*{ and " + _S_BS * 2 + "d+ in an answer",
)


# ---------------------------------------------------------------------------------------------------
# The tab "Benchmark 26.12" of the page (Benchmark v2.0; added 2026-12-13). It may hold the table that
# v2/aggregate.py wrote and nothing else: no text of a live task, no answer of a model, no record of an
# agentic run (v2/README.md, "What may leave the workstation"). The tab's text - the text between its tags,
# the values of its attributes and the English twins the page script puts in (the keys v2... of the data
# block i18n) - is compared with every string of 40 characters or more of the live sets (v2/<suite>/tests.json
# next to this file) and of the rows of the run (results_v2_<suite>.jsonl and the transcripts; the folders
# --v2-sources or the variable BENCH_V2_SOURCES name, and this file's folder), except the field "model" of a
# row: the tag of the model is the title of its row in the tab, by design. Blanks are collapsed on both sides. A run of V2_WIN + V2_STEP - 1 = 43 characters or more that the two share is found; a shorter one may
# pass. No part of either text is printed: only the name of the source file and how many places.
# A page whose tab holds a table, while the five live sets or the five row files cannot be read, is not
# checked: exit code 2.
# ---------------------------------------------------------------------------------------------------
V2_PANEL = re.compile(r'<section id="tab-b2612".*?<!-- /tab-b2612 -->', re.S)
V2_SUITES = ("coding", "reasoning", "text", "longctx_code", "agentic")
V2_WIN, V2_STEP = 40, 4
# the one field of a row that the tab shows by design: the tag of the model (the title of its row)
V2_PUBLIC_KEYS = ("model",)
V2_TAGS_BANNED = ("pre", "code", "script", "textarea", "img", "iframe", "object", "embed", "svg", "math", "template", "style")


def _v2_norm(s):
    return re.sub(r"\s+", " ", s).strip()


def v2_tab_text(text):
    """-> (the text of the tab, [problems of its form]) or (None, []) when the page has no such tab."""
    m = V2_PANEL.search(text)
    if not m:
        return None, []
    seg, bits, form, glued = m.group(0), [], [], []
    for piece in re.split(r"(<[^>]*>)", seg):
        if not piece.startswith("<"):
            glued.append(piece)
        if piece.startswith("<"):
            name = re.match(r"</?\s*([A-Za-z0-9-]+)", piece)
            if name and name.group(1).lower() in V2_TAGS_BANNED:
                form.append("the tab holds an element <%s>: it holds a table and notes, nothing else" % name.group(1).lower())
            vals = re.findall(r'=\s*"([^"]*)"', piece) + re.findall(r"=\s*'([^']*)'", piece)
            if any("data:" in v.lower() or "javascript:" in v.lower() for v in vals):
                form.append("an attribute of the tab holds a data: or javascript: address")
            if re.search(r"\son[a-z]+\s*=", piece, re.I):
                form.append("a tag of the tab carries an event handler")
            bits += vals
        else:
            bits.append(piece)
    blk = re.search(r'<script id="i18n" type="application/json">(.*?)</script>', text, re.S)
    if blk:
        try:
            data = json.loads(blk.group(1).replace("<\\/", "</"))
        except ValueError:
            data = None
            form.append("the data block i18n is not JSON: the English twins of the tab cannot be read")

        def walk(o, key=""):
            if isinstance(o, dict):
                for k, v in o.items():
                    walk(v, k if isinstance(k, str) else "")
            elif isinstance(o, list):
                for v in o:
                    walk(v, key)
            elif isinstance(o, str) and key.startswith("v2"):
                bits.append(re.sub(r"<[^>]*>", " ", o))
                bits.append(re.sub(r"<[^>]*>", "", o))
        walk(data)
    # the text with every tag replaced by a blank, and the text between the tags glued with nothing (a value an
    # inline tag splits); a window never reaches across the zero character that separates the two
    return (_v2_norm(" ".join(html.unescape(b) for b in bits)) + "\x00" + _v2_norm(html.unescape("".join(glued))),
            sorted(set(form)))


def v2_source_strings(path):
    """Every string of V2_WIN characters or more in a JSON or JSONL file (blanks collapsed). GateError when it
    cannot be read."""
    try:
        raw = open(path, encoding="utf-8-sig").read()
    except (OSError, UnicodeDecodeError) as e:
        raise GateError("%s cannot be read (%s)" % (os.path.basename(path), type(e).__name__))
    docs = []
    try:
        docs = [json.loads(raw)]
    except ValueError:
        for ln in raw.splitlines():
            if ln.strip():
                try:
                    docs.append(json.loads(ln))
                except ValueError:
                    docs.append(ln)                              # a line that is not JSON is text all the same
    out, todo = [], docs
    while todo:
        o = todo.pop()
        if isinstance(o, dict):
            todo.extend(v for k, v in o.items() if k not in V2_PUBLIC_KEYS)
            todo.extend(k for k in o if isinstance(k, str) and len(k) >= V2_WIN)
        elif isinstance(o, list):
            todo.extend(o)
        elif isinstance(o, str):
            s = _v2_norm(o)
            if len(s) >= V2_WIN:
                out.append(s)
    return out


def v2_overlap(tab, strings):
    """-> how many windows of `strings` are text of `tab` (a window: V2_WIN characters, every V2_STEP-th start, and
    the last one of each string)."""
    wins = {tab[i:i + V2_WIN] for i in range(len(tab) - V2_WIN + 1)}
    hits = 0
    for s in strings:
        starts = list(range(0, len(s) - V2_WIN + 1, V2_STEP))
        if starts[-1] != len(s) - V2_WIN:
            starts.append(len(s) - V2_WIN)
        hits += sum(1 for i in starts if s[i:i + V2_WIN] in wins)
    return hits


def v2_sources(extra=None, environ=None):
    """-> (the live sets, the files of the run) the tab is compared with: v2/<suite>/tests.json next to this file;
    results_v2_*.jsonl (and the files of a *.transcripts folder) in this file's folder and in every folder or file
    --v2-sources or BENCH_V2_SOURCES names (separated by the path separator of the system)."""
    here = os.path.dirname(os.path.abspath(__file__))
    env = (environ if environ is not None else os.environ).get("BENCH_V2_SOURCES", "")
    named = [p for p in (list(extra or []) + [x for x in env.split(os.pathsep) if x.strip()])]
    live = [os.path.join(here, "v2", s, "tests.json") for s in V2_SUITES]
    runs = []
    for top in [here] + named:
        if os.path.isfile(top):
            runs.append(top)
            continue
        if not os.path.isdir(top):
            raise GateError("a source of the tab Benchmark 26.12 does not exist: %s" % os.path.basename(top.rstrip("\\/")))
        for f in sorted(os.listdir(top)):
            p = os.path.join(top, f)
            if re.match(r"results_v2_.*\.jsonl$", f) and os.path.isfile(p):
                runs.append(p)
            elif re.match(r"results_v2_.*\.transcripts$", f) and os.path.isdir(p):
                for dp, _dn, fn in os.walk(p):
                    runs += [os.path.join(dp, x) for x in sorted(fn)]
            elif top != here and f == "tests.json":
                runs.append(p)
            elif top != here and os.path.isdir(p) and f in V2_SUITES and os.path.isfile(os.path.join(p, "tests.json")):
                runs.append(os.path.join(p, "tests.json"))       # a copy of the live sets laid out as v2/<suite>/
    return live, runs


def v2_tab_problems(text, extra=None, environ=None, sources=None):
    """-> [problems] of the tab Benchmark 26.12 of a page ([] when the page has no such tab or it holds only table
    data). GateError when the tab holds a table and what it must be compared with cannot be read.
    `sources`: [(name, strings)] instead of the files (the self check)."""
    tab, form = v2_tab_text(text)
    if tab is None:
        return []
    out = list(form)
    if 'id="v2t"' not in text:
        return out                                               # no table yet: only the words of the page
    if sources is None:
        live, runs = v2_sources(extra, environ)
        missing = [os.path.join("v2", s, "tests.json") for s, p in zip(V2_SUITES, live) if not os.path.isfile(p)]
        rows = {os.path.basename(p) for p in runs}
        missing += ["results_v2_%s.jsonl" % s for s in V2_SUITES if "results_v2_%s.jsonl" % s not in rows]
        if missing:
            raise GateError("the tab Benchmark 26.12 holds a table, and it is compared with the live sets and the rows of the "
                            "run before it is published; missing: %s. Name the folder of the rows with --v2-sources or the "
                            "variable BENCH_V2_SOURCES" % ", ".join(missing))
        sources = ((os.path.basename(os.path.dirname(p)) + "/" + os.path.basename(p) if os.path.basename(p) == "tests.json"
                    else os.path.basename(p), p) for p in live + runs)
        sources = ((n, v2_source_strings(p)) for n, p in sources)
    for name, strings in sources:
        n = v2_overlap(tab, strings)
        if n:
            out.append("the tab shares text of 40 characters or more with %s (%d place(s)): a task text or an answer" % (name, n))
    return out


# the self check of the part above: a made-up tab, a made-up task text and a made-up answer
_V2_SAMPLE_TASK = "Write a function that merges the intervals of the list and returns them sorted by their start."
_V2_SAMPLE_ANSWER = "def merge(xs): xs = sorted(xs); out = []; return out  # the answer a model gave to the task above"


def _v2_sample_page(inner, extra_i18n=""):
    return ('<html><body><section id="tab-b2612" class="panel active"><div class="wrap v2"><table id="v2t"><tr><td>%s</td>'
            '<td>0.949</td></tr></table></div></section><!-- /tab-b2612 --><script id="i18n" type="application/json">'
            '{"ui": {"v2_lead_f": "The run is in progress%s"}}</script></body></html>' % (inner, extra_i18n))


def _v2_self_check():
    problems = []
    src = [("tests.json", [_v2_norm(_V2_SAMPLE_TASK)]), ("results_v2_coding.jsonl", [_v2_norm(_V2_SAMPLE_ANSWER)])]
    if v2_tab_problems(_v2_sample_page("Qwen3.8-27B"), sources=src):
        problems.append("a tab of table data alone is refused")
    for what, page in (("a task text in the tab", _v2_sample_page("x " + _V2_SAMPLE_TASK[5:60] + " y")),
                       ("an answer in an attribute", _v2_sample_page('<span title="%s">m</span>' % html.escape(_V2_SAMPLE_ANSWER[:50]))),
                       ("an answer in an English twin", _v2_sample_page("m", ": " + _V2_SAMPLE_ANSWER[10:60].replace('"', "'"))),
                       ("a task text that an inline tag splits", _v2_sample_page(_V2_SAMPLE_TASK[:30] + "<b>" + _V2_SAMPLE_TASK[30:70] + "</b>")),
                       ("a task text with other blanks", _v2_sample_page(_V2_SAMPLE_TASK[:40].replace(" ", "\n   ") + _V2_SAMPLE_TASK[40:70]))):
        if not v2_tab_problems(page, sources=src):
            problems.append("the tab Benchmark 26.12: %s is not found" % what)
    if not any("<pre>" in p for p in v2_tab_problems(_v2_sample_page("<pre>x</pre>"), sources=src)):
        problems.append("the tab Benchmark 26.12: a <pre> block is not refused")
    return problems


def self_check():
    """-> list of problems of the gate itself ([] when every sample behaves)."""
    problems = _v2_self_check()
    for kind, text in SAMPLES_FOUND:
        hits = {f["kind"] for f in scan_parts([Part("", text)], _SAMPLE_NAMES)[0]}
        if kind not in hits:
            problems.append("the sample of kind %s is no longer found" % kind)
    for text in SAMPLES_CLEAN:
        found = scan_parts([Part("", text)], _SAMPLE_NAMES)[0]
        if found:
            problems.append("a clean sample is refused (%s): %r" % (", ".join(sorted({f["kind"] for f in found})), text))
    # a value that a line break of a PDF page splits; a column of numbers is no broken address
    half = _S_DOC.index(".", 4) + 1
    broken = scan_parts([Part("p", lines=["stand at " + _S_DOC[:half], _S_DOC[half:] + " today"], exact=False)], _SAMPLE_NAMES)[0]
    if [f["kind"] for f in broken] != ["ipv4-address"]:
        problems.append("an address that a line break splits is no longer found")
    if scan_parts([Part("p", lines=["1.5", "2.5", "3.5"], exact=False)], _SAMPLE_NAMES)[0]:
        problems.append("a column of numbers is taken for a broken address")
    for kind, value, why in ALLOW:
        if kind not in KINDS or not why.strip():
            problems.append("allow-list entry %s / %s: unknown kind, or no reason" % (kind, value))
    for kind in NAME_KINDS:
        if kind not in KINDS:
            problems.append("a kind of name is missing from RULES: %s" % kind)
    return problems


# ---------------------------------------------------------------------------------------------------
# The PDF cases of the external audit 5.2 (2026-12-11): made-up PDFs, written here byte by byte, read with each
# installed reader. Run by  python -B publish_gate.py --pdf-self-test  (selftest_publish.ps1 calls it); not at
# every start of the gate, because it writes files and needs a reader.
# ---------------------------------------------------------------------------------------------------
def _sample_pdf(objs, size=None):
    """A PDF of the given object bodies (object n = objs[n-1]); -> (bytes, offset of its xref)."""
    out = b"%PDF-1.4\n"
    offs = []
    for i, o in enumerate(objs, 1):
        offs.append(len(out))
        out += b"%d 0 obj\n" % i + o + b"\nendobj\n"
    x = len(out)
    out += b"xref\n0 %d\n0000000000 65535 f \n" % (len(objs) + 1)
    for o in offs:
        out += b"%010d 00000 n \n" % o
    out += b"trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n" % (size or len(objs) + 1, x)
    return out, x


def _sample_stream(raw, extra=b""):
    body = zlib.compress(raw)
    return b"<< /Length %d /Filter /FlateDecode%s >>\nstream\n" % (len(body), extra) + body + b"\nendstream"


def _sample_objs(annots=b"", xmp=None, extra=()):
    content = b"BT /F1 9 Tf 20 800 Td (a clean page) Tj ET"
    cat = b"<< /Type /Catalog /Pages 2 0 R" + (b" /Metadata 6 0 R" if xmp is not None else b"") + b" >>"
    page = (b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 600 842] /Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >>"
            + annots + b" >>")
    return [cat, b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>", page,
            b"<< /Length %d >>\nstream\n" % len(content) + content + b"\nendstream",
            b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
            _sample_stream(xmp, b" /Type /Metadata /Subtype /XML") if xmp is not None else b"null",
            b"null"] + list(extra)


def _sample_xmp(desc):
    return ("<?xpacket begin='' id='W5M0MpCehiHzreSzNTczkc9d'?><x:xmpmeta xmlns:x='adobe:ns:meta/'><rdf:RDF "
            "xmlns:rdf='http://www.w3.org/1999/02/22-rdf-syntax-ns#'><rdf:Description xmlns:dc='http://purl.org/dc/elements/1.1/'>"
            "<dc:description>" + desc + "</dc:description></rdf:Description></rdf:RDF></x:xmpmeta><?xpacket end='w'?>").encode("utf-8")


def pdf_self_test(say=print):
    """-> list of problems ([] when every PDF case behaves). Made-up values only."""
    import tempfile
    import shutil
    problems = []
    readers = []
    for mod, name in (("fitz", "fitz"), ("pypdf", "pypdf")):
        try:
            __import__(mod)
            readers.append(name)
        except ImportError:
            say("  SKIP  %s is not installed: the cases are not read with it" % name)
    cyr = "Отчёт о прогоне моделей. " * 6
    cred = "пароль" + ": " + "Kx7" + "Secret" + "991"
    tmp = tempfile.mkdtemp(prefix="publish_gate_pdf_")

    def write(name, data):
        p = os.path.join(tmp, name)
        with open(p, "wb") as fh:
            fh.write(data)
        return p

    def verdict(path, reader):
        try:
            how, parts = pdf_parts(path, reader)
        except GateError as e:
            return "cannot", str(e), ""
        found = scan_parts(parts, _SAMPLE_NAMES)[0]
        return ("refused" if found else "ok"), sorted({f["kind"] for f in found}), how

    def expect(what, path, want, kind=None):
        for rd in readers:
            got, kinds, how = verdict(path, rd)
            good = got == want and (kind is None or kind in kinds) and how.lower().startswith("pymupdf" if rd == "fitz" else "pypdf")
            say("  %-4s  %s (%s): %s%s" % ("ok" if good else "FAIL", what, rd, got, (" " + ", ".join(kinds)) if kinds and got == "refused" else ""))
            if not good:
                problems.append("%s, read with %s: %s %s (expected %s)" % (what, rd, got, kinds, want))

    try:
        # 5.2.1: a stream that is mostly Cyrillic UTF-8 (more than one byte in ten above 127), an address in it
        p = write("utf8_stream.pdf", _sample_pdf(_sample_objs(extra=[_sample_stream((cyr + " host " + _S_LAN).encode("utf-8"))]))[0])
        expect("a stream of UTF-8 Cyrillic text with a private address in it, which no page shows", p, "refused", "ipv4-address")
        # 5.2.2: the first 4000 bytes ASCII, the Cyrillic part with a credential later in the stream
        raw = b"q 1 0 0 1 0 0 cm " * 300 + (cyr + cred + ".").encode("utf-8")
        p = write("late_cyrillic.pdf", _sample_pdf(_sample_objs(extra=[_sample_stream(raw)]))[0])
        expect("a stream whose first 4000 bytes are ASCII and whose Cyrillic part holds a credential", p, "refused", "token")
        # 5.2.3a: XMP metadata with Cyrillic and an address. The stream pass of 5.2.1 refuses this file with any reader,
        # so it does not hold the XMP read of the pypdf path; the next case does
        p = write("xmp.pdf", _sample_pdf(_sample_objs(xmp=_sample_xmp(cyr + " host " + _S_LAN)))[0])
        expect("XMP metadata of Cyrillic text with a private address in it", p, "refused", "ipv4-address")
        # 5.2.3a: ASCII XMP behind /ASCIIHexDecode, a filter the stream pass does not decode: only the reader's own read
        # of /Metadata finds the address (a check of a sceptic, 2026-12-11: without the XMP read in _pypdf_parts, and
        # on the code before the audit, pypdf passed this file)
        hexed = _sample_xmp("build note host " + _S_LAN).hex().encode() + b">"
        objs = _sample_objs(xmp=b"")
        objs[5] = (b"<< /Length %d /Filter /ASCIIHexDecode /Type /Metadata /Subtype /XML >>\nstream\n" % len(hexed)
                   + hexed + b"\nendstream")
        p = write("xmp_hex.pdf", _sample_pdf(objs)[0])
        expect("ASCII XMP metadata behind /ASCIIHexDecode with a private address in it", p, "refused", "ipv4-address")
        # 5.2.1 (refuter R4): an incremental update replaced that XMP with a clean one; the old one stays in the bytes
        objs = _sample_objs(xmp=_sample_xmp(cyr + " host " + _S_LAN))
        body, x1 = _sample_pdf(objs)
        upd = b"6 0 obj\n" + _sample_stream(_sample_xmp("clean"), b" /Type /Metadata /Subtype /XML") + b"\nendobj\n"
        x2 = len(body) + len(upd)
        upd += b"xref\n0 1\n0000000000 65535 f \n6 1\n%010d 00000 n \n" % len(body)
        upd += b"trailer\n<< /Size %d /Root 1 0 R /Prev %d >>\nstartxref\n%d\n%%%%EOF\n" % (len(objs) + 1, x1, x2)
        p = write("incremental.pdf", body + upd)
        expect("an incremental update over XMP of Cyrillic text with a private address: the old revision stays in the file", p,
               "refused", "ipv4-address")
        # 5.2.3b: /Annots as a reference to the array, to nothing, to null, and an array with a reference to nothing
        annot = b"<< /Type /Annot /Subtype /Text /Rect [0 0 10 10] /Contents (an annotation) >>"
        for what, an, extra in (("/Annots as a reference to its array", b" /Annots 8 0 R", [b"[9 0 R]", annot]),
                                ("/Annots as a reference to an object that does not exist (null)", b" /Annots 99 0 R", []),
                                ("/Annots as a reference to null", b" /Annots 7 0 R", []),
                                ("/Annots holding a reference to an object that does not exist", b" /Annots [99 0 R]", [])):
            p = write("annots_%d.pdf" % len(os.listdir(tmp)), _sample_pdf(_sample_objs(annots=an, extra=extra))[0])
            expect(what + ", a clean file", p, "ok")
        p = write("annots_text.pdf", _sample_pdf(_sample_objs(annots=b" /Annots 8 0 R", extra=[
            b"[9 0 R]", b"<< /Type /Annot /Subtype /Text /Rect [0 0 10 10] /Contents <FEFF" +
            ("note: host " + _S_LAN).encode("utf-16-be").hex().upper().encode() + b"> >>"]))[0])
        expect("an annotation behind a reference to its array, with a private address in its text", p, "refused", "ipv4-address")
        p = write("clean.pdf", _sample_pdf(_sample_objs(xmp=_sample_xmp(cyr)))[0])
        expect("a clean PDF with Cyrillic XMP metadata", p, "ok")
        # 5.2.3c: a reader that is asked for and cannot be imported is an error, not a quiet change of reader
        keep = sys.modules.get("fitz", "absent")
        sys.modules["fitz"] = None
        try:
            got = verdict(p, "fitz")
        finally:
            if keep == "absent":
                del sys.modules["fitz"]
            else:
                sys.modules["fitz"] = keep
        good = got[0] == "cannot" and "PyMuPDF" in got[1]
        say("  %-4s  reader 'fitz' asked for while PyMuPDF cannot be imported: %s" % ("ok" if good else "FAIL", got[0]))
        if not good:
            problems.append("reader 'fitz' without PyMuPDF: %s (expected an error, not another reader)" % (got,))
        # 5.2.3b: a pypdf too old to have PdfReader.attachments (PyPDF2 3.0.1 under the name pypdf) is named with the
        # version that is needed, before it reads anything
        class _OldReader(object):
            def __init__(self, *a, **k):
                raise AssertionError("an old pypdf was asked to read the file")
        keep = {m: sys.modules.get(m, "absent") for m in ("fitz", "pypdf")}
        sys.modules["fitz"] = None
        sys.modules["pypdf"] = type(sys)("pypdf")
        sys.modules["pypdf"].PdfReader = _OldReader
        sys.modules["pypdf"].__version__ = "3.0.1"
        try:
            got = verdict(p, "pypdf")
        finally:
            for m, v in keep.items():
                if v == "absent":
                    del sys.modules[m]
                else:
                    sys.modules[m] = v
        good = got[0] == "cannot" and ("pypdf %s or later" % PYPDF_MIN) in got[1] and "3.0.1" in got[1]
        say("  %-4s  a pypdf without PdfReader.attachments: %s, naming pypdf %s" % ("ok" if good else "FAIL", got[0], PYPDF_MIN))
        if not good:
            problems.append("a pypdf without PdfReader.attachments: %s (expected an error that names pypdf %s)" % (got, PYPDF_MIN))
        # (2026-12-12) the text of an annotation stored as a reference to a string, in a hex string the structure pass
        # does not decode: only the reader's own read finds the address. _pypdf_parts reads it with str(), and before
        # pypdf 4.1.0 str() of a reference gave "IndirectObject(9, 0, ...)" - the text was not read, the file passed.
        p_ref = write("annot_ref_text.pdf", _sample_pdf(_sample_objs(annots=b" /Annots [8 0 R]", extra=[
            b"<< /Type /Annot /Subtype /Text /Rect [0 0 10 10] /Contents 9 0 R >>",
            b"<" + ("note: host " + _S_LAN).encode("ascii").hex().encode() + b">"]))[0])
        expect("an annotation whose text is a reference to a hex string with a private address in it", p_ref, "refused", "ipv4-address")
        # ... so a pypdf whose str() of a reference does not give the text (pypdf 3.5.0 to 4.0.2 - they have
        # PdfReader.attachments) is named with the version that is needed, before it reads anything: the installed pypdf
        # with the __str__ of its IndirectObject taken away for the case, and a stand-in that says it is 4.0.2
        if "pypdf" in readers:
            import pypdf as _pypdf_real
            ind = _pypdf_real.generic.IndirectObject
            own_str = ind.__dict__.get("__str__")
            if own_str is not None:
                del ind.__str__
            try:
                got = verdict(p_ref, "pypdf")
            finally:
                if own_str is not None:
                    ind.__str__ = own_str
            good = own_str is not None and got[0] == "cannot" and ("pypdf %s or later" % PYPDF_MIN) in got[1] and "IndirectObject" in got[1]
            say("  %-4s  the installed pypdf, its str() of a reference made as before 4.1.0: %s, naming pypdf %s"
                % ("ok" if good else "FAIL", got[0], PYPDF_MIN))
            if not good:
                problems.append("a pypdf whose str() of a reference does not give the text: %s (expected an error that names "
                                "pypdf %s, before the file is read)" % (got, PYPDF_MIN))

        class _RefOfOld(object):                    # IndirectObject as pypdf 3.5.0 - 4.0.2 had it: no __str__ of its own
            def __init__(self, idnum, generation, pdf):
                self.idnum, self.generation, self.pdf = idnum, generation, pdf

            def get_object(self):
                return self.pdf.get_object(self)

            def __repr__(self):
                return "IndirectObject(%r, %r, %d)" % (self.idnum, self.generation, id(self.pdf))

        class _MidReader(_OldReader):
            attachments = property(lambda self: {})
        keep = {m: sys.modules.get(m, "absent") for m in ("fitz", "pypdf")}
        sys.modules["fitz"] = None
        sys.modules["pypdf"] = type(sys)("pypdf")
        sys.modules["pypdf"].PdfReader = _MidReader
        sys.modules["pypdf"].__version__ = "4.0.2"
        sys.modules["pypdf"].generic = type(sys)("pypdf.generic")
        sys.modules["pypdf"].generic.IndirectObject = _RefOfOld
        sys.modules["pypdf"].generic.TextStringObject = str
        try:
            got = verdict(p_ref, "pypdf")
        finally:
            for m, v in keep.items():
                if v == "absent":
                    del sys.modules[m]
                else:
                    sys.modules[m] = v
        good = got[0] == "cannot" and ("pypdf %s or later" % PYPDF_MIN) in got[1] and "4.0.2" in got[1] and "IndirectObject" in got[1]
        say("  %-4s  a pypdf 4.0.2 (PdfReader.attachments, and a str() of a reference that does not give the text): %s, naming pypdf %s"
            % ("ok" if good else "FAIL", got[0], PYPDF_MIN))
        if not good:
            problems.append("a pypdf 4.0.2: %s (expected an error that names pypdf %s)" % (got, PYPDF_MIN))
        # (2026-12-12) the branches of _pypdf_parts that fail closed (external audit 5.2.3): what pypdf cannot read as the
        # PDF reference describes it stops the gate - it is not skipped. PyMuPDF reads these files its own way.
        def expect_pypdf(what, path, want, needle):
            if "pypdf" not in readers:
                say("  SKIP  %s: pypdf is not installed" % what)
                return
            got, kinds, _how = verdict(path, "pypdf")
            good = got == want and needle in (kinds if want == "refused" else str(kinds))
            say("  %-4s  %s (pypdf): %s" % ("ok" if good else "FAIL", what, got))
            if not good:
                problems.append("%s, read with pypdf: %s %s (expected %s, %s)" % (what, got, kinds, want, needle))

        note = b"<< /Type /Annot /Subtype /Text /Rect [0 0 10 10] /Contents (a note) >>"
        for what, an, extra, needle in (
                ("/Annots that is a dictionary behind a reference, not an array", b" /Annots 8 0 R", [note], "is not an array"),
                ("/Annots that is a number, not an array", b" /Annots 5", [], "is not an array"),
                ("an element of /Annots that is a string behind a reference, not a dictionary", b" /Annots [8 0 R]",
                 [b"(a note)"], "is not a dictionary"),
                ("an element of /Annots that is a number, not a dictionary", b" /Annots [42]", [], "is not a dictionary")):
            pa = write("annots_bad_%d.pdf" % len(os.listdir(tmp)), _sample_pdf(_sample_objs(annots=an, extra=extra))[0])
            expect_pypdf(what, pa, "cannot", needle)
        objs = _sample_objs(xmp=b"")
        objs[5] = b"<< /Type /Metadata /Subtype /XML >>"
        expect_pypdf("/Metadata that is a dictionary, not a stream", write("meta_dict.pdf", _sample_pdf(objs)[0]),
                     "cannot", "is not a stream")
        got = verdict(p, "pdfminer")
        good = got[0] == "cannot" and "unknown PDF reader" in got[1]
        say("  %-4s  a reader of another name ('pdfminer') asked for: %s" % ("ok" if good else "FAIL", got[0]))
        if not good:
            problems.append("an unknown reader name: %s (expected an error, not a reader chosen in its place)" % (got,))
        # UTF-8 XMP behind /ASCIIHexDecode (which the stream pass does not decode): a credential after a Cyrillic word
        # is found only when the reader's XMP is read as UTF-8; the same XMP without the credential passes
        for what, desc, want in (("UTF-8 XMP metadata behind /ASCIIHexDecode with a credential after a Cyrillic word",
                                  cyr + cred + ".", "refused"),
                                 ("UTF-8 XMP metadata behind /ASCIIHexDecode, Cyrillic text only (clean)", cyr, "ok")):
            hexed = _sample_xmp(desc).hex().encode() + b">"
            objs = _sample_objs(xmp=b"")
            objs[5] = (b"<< /Length %d /Filter /ASCIIHexDecode /Type /Metadata /Subtype /XML >>\nstream\n" % len(hexed)
                       + hexed + b"\nendstream")
            expect(what, write("xmp_utf8_hex_%s.pdf" % want, _sample_pdf(objs)[0]), want, "token" if want == "refused" else None)
        # the old rule stays: a stream whose first 4000 bytes are ASCII and the rest binary is still read; binary is not
        tail = bytes(range(128, 256)) * 40
        st = _stream_texts(b"BT (" + _S_DOC.encode() + b") Tj ET " * 600 + tail)
        bi = _stream_texts(bytes(range(256)) * 40)
        good = len(st) == 1 and _S_DOC in st[0] and bi == []
        say("  %-4s  a stream of ASCII text followed by binary bytes is still read (single bytes); a binary stream is not" % ("ok" if good else "FAIL"))
        if not good:
            problems.append("the single-byte rule for a stream of text followed by binary bytes, or a binary stream")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    if not readers:
        problems.append("neither PyMuPDF (fitz) nor pypdf is installed: no PDF can be read, none is published")
    return problems


# ===================================================================================================
def gate(files, public_knowledge=None, ssh_config=None, max_lines=40, out=None, require_private_list=False, v2_extra=None):
    """Scan `files`. -> exit code (0 / 1 / 2). Prints the kind and the place of every finding."""
    say = (lambda s: print(s)) if out is None else out
    problems = self_check()
    if problems:
        say("publish gate: THE GATE ITSELF IS BROKEN - nothing may be published until it is repaired:")
        for p in problems:
            say("  - " + p)
        return 2
    try:
        names = local_names(ssh_config)
        words, notes, list_file = private_list_words()
    except GateError as e:
        say("publish gate: CANNOT CHECK - %s" % e)
        return 2
    todo = list(files)
    if public_knowledge and public_knowledge not in todo:
        todo.append(public_knowledge)
    n_list = sum(1 for k, _w in names.values() if k == "private-word")
    say("publish gate: %d file(s), %d kinds of private item; names searched for: %d learned from this machine, "
        "%d of the private word list%s"
        % (len(todo), len(RULES), len(names) - n_list, n_list,
           (" (%d 'note:' entries are not searched for)" % notes) if notes else ""))
    if list_file is None or not words:
        what = "no private word list was found" if list_file is None else "the private word list holds no entry"
        if require_private_list:
            say("publish gate: CANNOT CHECK - %s (--require-private-list). A private name that this machine does not tell - "
                "a home machine without an ssh entry, a person, another project - would not be searched for. The list is the "
                "file the variable REPO_GUARD_PRIVATE names, else %s in the git directory next to publish_gate.py. "
                "Nothing may be published." % (what, PRIVATE_LIST_NAME))
            return 2
        say("  note: %s: a private name that this machine does not tell is NOT searched for" % what)
    refused, broken = 0, 0
    for path in todo:
        name = os.path.basename(path)
        try:
            how, parts = file_parts(path)
            findings, allowed = scan_parts(parts, names)
            not_public = check_public_knowledge(path) if (public_knowledge and path == public_knowledge) else []
            # a text file (not a PDF): its decoded text is the first part
            text_part = parts[0].text if parts and parts[0].where == "" and not path.lower().endswith(".pdf") else ""
            v2_bad = v2_tab_problems(text_part, v2_extra) if text_part else []
        except GateError as e:
            say("  CANNOT CHECK  %s: %s" % (name, e))
            broken += 1
            continue
        except Exception as e:                                   # an error of the gate itself: never a verdict
            say("  CANNOT CHECK  %s: the gate failed while it read the file (%s)" % (name, type(e).__name__))
            broken += 1
            continue
        used = ["%s %s x%d" % (k, v, n) for (k, v), n in sorted(allowed.items()) if n]
        note = ("; allowed: " + ", ".join(used)) if used else ""
        v2_note = "; the tab Benchmark 26.12 holds table data only" if (text_part and V2_PANEL.search(text_part)) else ""
        if not findings and not not_public and not v2_bad:
            say("  ok       %s  (%s%s%s%s)" % (name, how, "; the public product of gen_okf.py" if path == public_knowledge else "",
                                            v2_note, note))
            continue
        refused += 1
        say("  REFUSED  %s  (%s): %d private item(s) of %d kind(s)%s%s"
            % (name, how, len(findings), len({f["kind"] for f in findings}),
               "; NOT the public knowledge page" if not_public else "",
               "; the tab Benchmark 26.12 holds more than table data" if v2_bad else ""))
        for w in not_public:
            say("      [not-the-public-knowledge-page] " + w)
        for w in v2_bad:
            say("      [v2-tab] " + w)
        for f in findings[:max_lines]:
            say("      [%s] %s%s" % (f["kind"], f["place"], (", %d times" % f["count"]) if f["count"] > 1 else ""))
        if len(findings) > max_lines:
            rest = {}
            for f in findings[max_lines:]:
                rest[f["kind"]] = rest.get(f["kind"], 0) + 1
            say("      ... and %d more: %s" % (len(findings) - max_lines, ", ".join("%s x%d" % kv for kv in sorted(rest.items()))))
    if broken:
        say("publish gate: CANNOT CHECK %d of %d file(s). Nothing may be published." % (broken, len(todo)))
        return 2
    if refused:
        say("publish gate: REFUSED %d of %d file(s). Nothing may be published. No part of a value is printed: "
            "open the file at the place given. If a finding is public by decision of the owner, add its exact "
            "value to ALLOW in publish_gate.py, with the reason." % (refused, len(todo)))
        return 1
    say("publish gate: PASSED - no private item in %d file(s)." % len(todo))
    return 0


def main(argv):
    for s in (sys.stdout, sys.stderr):
        try:
            s.reconfigure(encoding="utf-8", errors="backslashreplace")
        except (AttributeError, ValueError):
            pass
    args = list(argv)
    if "--help" in args or "-h" in args:
        print(__doc__)
        return 0
    if "--pdf-self-test" in args:
        problems = pdf_self_test()
        if problems:
            print("publish gate: PDF self-test FAILED (%d):" % len(problems))
            for p in problems:
                print("  - " + p)
            return 1
        print("publish gate: PDF self-test OK")
        return 0
    if "--list" in args:
        print("Kinds of private item (RULES):")
        for kind, why, _f in RULES:
            print("  %-26s %s" % (kind, why))
        print("Allow-list (ALLOW) - exact values only:")
        for kind, value, why in ALLOW:
            print("  %-26s %-22s %s" % (kind, value, why))
        print("Private names: none is written in this file, in any form. The gate takes them from the machine it runs on")
        print("  (account, computer name, ssh configuration) and from the private word list of repo_guard.py")
        print("  (the file the variable REPO_GUARD_PRIVATE names, else %s in the git directory)." % PRIVATE_LIST_NAME)
        return 0
    public_knowledge, ssh_config, files, require, v2_src = None, None, [], False, []
    i = 0
    while i < len(args):
        a = args[i]
        if a in ("--public-knowledge", "--ssh-config", "--v2-sources"):
            if len(args) <= i + 1:
                print("publish_gate: %s needs a value" % a, file=sys.stderr)
                return 2
            if a == "--public-knowledge":
                public_knowledge = args[i + 1]
            elif a == "--v2-sources":
                v2_src.append(args[i + 1])
            else:
                ssh_config = args[i + 1]
            i += 2
            continue
        if a == "--require-private-list":
            require = True
            i += 1
            continue
        if a.startswith("--"):
            print("publish_gate: unknown option %s" % a, file=sys.stderr)
            return 2
        files.append(a)
        i += 1
    if not files and not public_knowledge:
        print(__doc__.split("\n\n")[0] + "\n\n" + __doc__.split("\n\n")[1], file=sys.stderr)
        return 2
    try:
        return gate(files, public_knowledge, ssh_config, require_private_list=require, v2_extra=v2_src)
    except Exception as e:                                       # see gate(): exit code 2, never 0 and never 1
        print("publish gate: CANNOT CHECK - the gate itself failed (%s). Nothing may be published." % type(e).__name__)
        return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
