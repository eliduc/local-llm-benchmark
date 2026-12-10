# -*- coding: utf-8 -*-
"""repo_guard.py - the last check before a commit of this repository. Standard library only.

It looks at the files git is about to commit - at their content as it is in the index, not
at the working folder, and at the objects themselves, not at what "git replace" may have
put in their place - and ends with exit code 1, naming file and line, when one of them

  * is on the never-list: the live seed and any text file named as a seed file; a live
    instance set of Benchmark v2.0 under any name and at any depth; a live answer folder or
    a folder named like one; the corpus of model answers or a copy of it; a kept copy; a
    log; a cache; an editor or merge leftover; a generated page; model weights, a data
    base, an archive or a program by its extension; a file that looks like a credential or
    that programs keep passwords in (.netrc, .git-credentials, credentials*.json ...); a
    .gitignore below the top folder; a file too large for GitHub; every file that
    .gitignore holds back with a "#HELD" line (the list HELD below repeats those lines on
    purpose);
  * is ignored by the .gitignore at the top and is there all the same (it was added by
    force). The .gitignore ignores everything and lets files in by name, so this test is
    the net behind every list of names. It is made in every mode that reads git - the
    index, a commit, a push - and it is judged by ONE file: the .gitignore at the top as it
    is in the index or in the commit. A .gitignore in a folder below, a .gitignore that was
    changed in the working folder and not staged, and the exclude files of git are not
    asked. git gives the answer in a repository of its own, made for the question, so the
    configuration of this repository and of the user has no say; upper and lower case are
    told apart on every system, as GitHub tells them apart. The build of that file is
    checked too: its first line ignores everything, and a line that lets something in names
    its top folder or file in full. In a push every commit that is new to the remote is
    asked for its OWN .gitignore: a file that a commit brings is judged by the .gitignore
    of that commit, also when a later commit takes the file out again, and a commit with
    no .gitignore or with one of the wrong build is a finding;
  * is a symbolic link, or has a name with a backslash or a control character in it (Git
    for Windows and git on other systems read such a name in two ways);
  * holds the value of the live seed, in its content or in its NAME. The script reads
    v2/seed_live.txt itself when that file is there (in a linked worktree: the file of the
    main working folder), and never prints, copies or hashes the value. Seeds of earlier
    seasons that are not published are read in the same way from the optional file
    repo_guard_retired_seeds.txt in the git directory. The value is searched for
    as it stands, as a hexadecimal number, in the decoded text of a UTF-16 file, between the
    zero bytes of a UTF-16 file without a mark, written with escapes (backslash, u or x, and
    the code of each digit), with the usual digit separators removed (underscore, comma,
    dot, hyphen, space, apostrophe, colon, slash, and quote-plus-quote joins such as
    "123" + "456"), and in part: ten or more of its digits in a row are a finding too;
  * holds the head of a live instance set (the field set with the value live, as JSON
    writes it in any case of the letters, or at the start of a line as YAML, TOML and INI
    files write it) or the fingerprint of one (live-<12 hex digits>, in any case), in a
    file of any name;
  * holds a line with
      - an absolute path under a user profile, or another absolute path that is not on the
        list of harmless ones: the drive letter in either case; folder names in any
        alphabet; a folder name with spaces when it begins with a capital letter, a digit or
        a letter that is not ASCII; also as Git Bash, WSL and Cygwin write it, with slashes
        and the drive letter as a folder; also a network path (two backslashes, host, share,
        or the address smb://host/share);
      - a name of the machine it runs on: a user name, or the name of the machine itself
        (see "Names of the machine" below);
      - an e-mail address (the address git@<host> in front of the path of a repository is
        let through);
      - a string shaped like a key or token, also the shape of a bot token (eight to ten
        digits, a colon, 35 characters), of a tunnel token (a long run of base64 that begins
        as a JSON object does) and the address of a webhook of two chat services;
      - a value after a NAME THAT HOLDS a word such as token, secret, password, passwd, pwd,
        credential, passcode or the name of a key (api_key, private_key, session_key ...),
        whatever stands in front of that word and whatever follows it in the name
        (DB_PASSWORD_PROD, credentials, secret_for_tunnel, API_TOKEN_LIVE), or after a name
        that ENDS with pass, pw or auth: a long value; or one of ANY length in quotes (six
        characters or more) or bare (eight or more) that mixes letters and digits; or, in
        quotes after a password word, whatever it is made of. A few names are let through
        (max_tokens, tokenizer, password_hash, token_file, key_path:
        keyword_name_is_harmless). The name may have a type behind it (token: str = ...),
        the value a scheme word in front (Bearer, Basic, Token). The name may be a string
        in a subscript (settings["db_password"] = ...), the first of two strings when the
        second mixes letters and digits (os.getenv("DB_PASSWORD", "VALUE")), or the field
        key or name next to a field value ({"name": "db_password", "value": ...}). A quote
        may have a backslash in front of it (a string inside a string), a string the
        letters b, r, u or f in front of it. Also after an option
        (--password VALUE, -Password "VALUE", --db-password-prod VALUE, -pw VALUE, /p:VALUE,
        -u <name>:<value>), in a line of a netrc file, after the word password or pwd and a
        space (also "the password is VALUE"), and as XML writes it (the text of an element
        named as a secret; a name in the attribute key or name and the value in the
        attribute value next to it);
      - a user name and a password inside a URL;
      - an IPv4 or IPv6 address that is not a loopback or documentation address or a
        netmask;
      - a time or a date with a time-zone offset other than Z or +00:00, also as git stores
        a date (seconds, a space, the offset), as four digits after a name such as tz or
        timezone, and after a timestamp in the basic form without colons; and the name of a
        time zone, as the zone data base writes it (Region/City) and as Windows writes it
        (words that end in Standard Time or Daylight Time);
      - a uuid, a path below a folder that a coding assistant keeps in a user profile, or a
        host of the site's domain other than the public site.
    The NAME of a file is checked with the same rules as its lines; a name that is a finding
    is not printed (the file is named by its number in the list). A file with a zero byte
    anywhere in it is not a text file and is refused, because its content cannot be checked;
  * holds a word of the private list, in its content or in its name. That list - names of
    people, accounts, machines and other projects that must not appear - is NOT in the
    repository: it is read from the file repo_guard_private.txt in the git directory (.git;
    in a linked worktree also the git directory that all worktrees share) when that file
    exists. One entry per line; "note: <word>" makes an entry that is counted and reported
    but does not fail. A word is found also when digits are glued to it (name2026, 7name).

Every exception is written down in ALLOW below, with the reason. An exception that matched
nothing is reported, so the list cannot rot unseen. A harmless line that has the shape of a
finding (a version number of four parts, a matrix product written with @) needs such an
entry, or another spelling.

    python -B repo_guard.py              every file in the index
    python -B repo_guard.py --staged     only the files the next commit adds or changes
                                         (this is what the hooks pre-commit and
                                         pre-merge-commit run)
    python -B repo_guard.py --rev REV    every file of the commit REV, read from the commit
    python -B repo_guard.py --pre-push [--remote NAME]
                                         for the hook pre-push: it reads the hook's lines
                                         from standard input and checks, for every branch
                                         that is pushed, every file at its end and every
                                         file that a commit new to the remote adds or
                                         changes - its content and its name, also when the
                                         content is an old one under a new name, and also
                                         when a later commit of the push took the file out
                                         again; the ignore test on all of them, each commit
                                         by its own .gitignore; and the author, the
                                         committer, the dates and the message of each commit
                                         that is new (of an annotated tag, and of a tag that
                                         it names: who made it, its date, its message), and
                                         the name of each pushed branch or tag
    python -B repo_guard.py --commit-identity
                                         the commit that would be made now: fails unless the
                                         e-mail addresses of author and committer are
                                         no-reply addresses of GitHub and nothing else
                                         (<id>+<login>@users.noreply.github.com), both
                                         dates carry the offset +0000 (git var
                                         GIT_AUTHOR_IDENT and GIT_COMMITTER_IDENT), and
                                         neither the names nor the part of the addresses in
                                         front of the @ hold a listed word, a name of this
                                         machine or the seed. The names are checked with the
                                         rules for lines as well. Addresses are never printed.
    python -B repo_guard.py --paths-from LIST
                                         the files named in LIST (one path per line, relative
                                         to this folder), read from the working folder -
                                         for use before there is a repository (no ignore
                                         test: there is no git to ask)
    python -B repo_guard.py --self-test  every rule and every closed bypass, tried on made-up
                                         lines, names, seeds and identities, and in a scratch
                                         repository that it makes in the temporary folder
                                         of the system and deletes again (it needs git)
    options: --require-seed     a seed file that is missing or cannot be read is a FAILURE
                                (exit code 1). For the workstation that holds the live seed,
                                and for its hooks. Without it a missing seed file is only
                                reported, because a clone has none.
             --require-private  the same for the private word list
             --show-allowed     print each use of an exception
             --strict           a "note:" entry of the private list fails too, and so does
                                a name of this machine in every mode
             --max-findings N   lines printed per file, default 12

Exit code: 0 nothing found; 1 at least one finding; 2 the check could not be made.

Names of the machine. The user names of the machine the script runs on, and the name of the
machine itself, are searched for in every file: a pasted console line holds them. They are
findings where a commit can be made from - with --staged, --pre-push and --commit-identity,
and in every mode on the workstation (the seed file or the private word list is there). In
a plain run in a clone they are counted and reported as one note: a reader's account name
may be an ordinary word of the files, and a reader commits nothing. Names are never shown.

The login in the identity of a commit. GitHub puts the login of the account into the
no-reply address, and the address of the repository names its owner. So the owner that a
remote of this repository names on github.com is let through in the name and the address of
a commit, even when the private word list holds it; the script says so when it happens. In
the files, in a commit message and in the name of a branch a listed word stays a finding.

What stays out of reach. It is a guard, not a proof: it finds shapes and listed words.
  * The seed is not found when it is the result of arithmetic (two numbers that add up to
    it), when it is encoded (base64, percent or HTML escapes, octal), split over two lines
    or two files, reversed, or spelled in words; when fewer than ten of its digits stand in
    a row; or when something other than a digit separator stands between its digits.
    A seed of an earlier season is searched for only when it is in the file of retired seeds.
  * A secret after a keyword is not found when it has a space in it; when it is shorter
    than six characters in quotes or eight without; when it is made of letters only or of
    digits only and does not stand in quotes after a password word, in a netrc line or
    after -u name:; when it stands after an option of one letter other than /p: and -u
    (-p VALUE, -pVALUE); when it stands on the line after its keyword; and when no telling
    word stands in front of it at all (a call such as ConvertTo-SecureString "..."), or
    inside the brackets of a list, unless it has the shape of a known token. A password that
    is only the word password, secret, changeme or another placeholder is not reported.
    A name is not seen as the name of a secret when more than 32 characters follow the
    keyword in it; when it is one of the names that are let through - so a real secret in
    a variable called api_tokens, token_file or password_hash passes; and when it ends
    with pass, pw or auth and goes on (passport, pw_main). After the bare word pass a bare
    value that looks like the name of a test (test_x, t05_x) is taken for a verdict line.
    In XML only two forms are known: the text of an element, and the attribute value next
    to an attribute key or name. A password after the words "password is" is found like
    one after "password": in quotes, or bare when it mixes letters and digits.
    The address of a webhook is found for two chat services only; a token of a service
    whose tokens have no known shape is found only after a keyword.
    An id written as 32 hex digits without hyphens (an account id) is not looked for: a
    hash has the same shape. A uuid with hyphens is found.
  * A listed word glued to letters (nameBackup) is not found; neither is a word spelled
    with look-alike letters of another alphabet.
  * A live instance set whose head was edited so that it names neither the set live nor
    live-<12 hex digits>, under a name that .gitignore lets in, is not found. Neither is a
    head written as a table (CSV), or as YAML with the field set not at the start of its
    line.
  * A path is not found when it has one folder only; when a folder name with spaces begins
    with a small letter; when it is written as Git Bash writes it with a drive letter in
    capitals and fewer than three folders; a network path written with forward slashes
    and no smb: in front. An absolute path of a Unix system is found only under a home
    folder (/home/<name>, /Users/<name>): /srv/..., /opt/..., /root/..., /Volumes/<name>/...
    and the like are not looked for.
  * An IPv4 address directly after a letter or a hyphen is reported only when it belongs to
    a private network; an IPv6 address directly after a word and a colon only when it has
    four or more groups. The hardware address of a network card is not looked for.
  * A time zone written as an abbreviation (CET, PST) or as a number of hours in code; a
    Windows zone name that does not end in Standard Time, Daylight Time or Summer Time.
  * Binary data that is written as text (base64, a hex dump) is read as text: an archive
    in that form is not seen as one. A file with a zero byte in it is refused.
  * In a push, a tree entry is checked when a commit that is new to the remote adds or
    changes it, or when the end of a pushed branch holds it. A file that came in through
    a line of .gitignore of the right build and went out again with its line is let
    through with a note: it stays in the history, and a person must look at it.
  * The name of another machine, also a host name of a home network (box.local), is found
    only when the private word list holds it.
  * The seed's value and the listed words are searched for only where the seed file and the
    private list are: on the workstation. In a clone the script says that it did not search.
  * The .gitignore at the top decides what enters, and it is a file of the commit: whoever
    adds a line to it lets a file in. The script checks the build of that file, not the
    wisdom of each line. Read the diff of .gitignore.
  * The hooks that run this script are local and can be skipped (--no-verify).
  * A private fact written in plain words is found by nobody but a reader.
"""
import atexit
import bisect
import contextlib
import fnmatch
import getpass
import io
import ipaddress
import os
import platform
import re
import shutil
import socket
import subprocess
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
PRIVATE_LIST_NAME = "repo_guard_private.txt"
RETIRED_SEEDS_NAME = "repo_guard_retired_seeds.txt"   # optional, in the git directory: seeds of earlier seasons
SEED_REL = ("v2", "seed_live.txt")
GITHUB_HARD_LIMIT = 95 * 1024 * 1024          # GitHub refuses a file of 100 MB; stay below it
PUBLIC_SITE = "locallm.fregene.ai"
SITE_PARENT = PUBLIC_SITE.split(".", 1)[1]    # the site's domain; no other host of it may be named
NOREPLY_SUFFIX = "@users.noreply.github.com"  # the only e-mail addresses a commit may carry
COMMIT_MESSAGE = "(commit message)"           # the "path" under which the text of a commit message is checked
REF_NAME = "(branch or tag name)"             # the "path" under which the name of a pushed branch or tag is checked

# --------------------------------------------------------------------------------------------
# 1. the never-list: paths that must not be committed whatever the .gitignore says
#    (matched on the lower-case path with forward slashes)
# --------------------------------------------------------------------------------------------
# 1a. files that .gitignore holds back with a "#HELD" line. The list is repeated here on
#     purpose: taking the "#HELD" away from a line of .gitignore is not enough to let the file
#     in. To release a file the owner's decision is needed; then its line is removed HERE and
#     the "#HELD" is removed THERE, in one commit. --self-test fails while the two lists differ.
#     A held name is refused in every folder, because a copy of a held file is as unwanted
#     as the file.
HELD = [
    r"(^|/)security\.md$",
    r"(^|/)gen_okf\.py$",
    r"(^|/)build_tests_reason3\.py$",
    r"(^|/)tests_wtf[^/]*\.json",
    r"(^|/)wtf_oracles/",
    r"(^|/)known_models\.txt$",
    r"(^|/)master_cells[^/]*\.json",
    r"(^|/)master_matrix[^/]*\.csv",
    r"(^|/)retrunc_minicpm\.ps1$",
    r"(^|/)selftest_runners\.ps1$",
    r"(^|/)deployed_[^/]*\.json$",
    r"(^|/)sha256sums_deployed_[^/]*\.txt$",
    r"(^|/)run_plan\.md$",
]
HELD_WHY = ("a file that .gitignore holds back (#HELD): it enters only after the owner's decision, and then "
            "its line is removed from HELD in repo_guard.py in the same commit")

# 1b. extensions. No file of the repository has one of them. The third field: True when the
#     extension is refused also in front of another one (page.html.txt, model.gguf.part).
_EXTENSIONS = [
    ("a generated page (a built report or dashboard)", "html htm xhtml mhtml", True),
    ("model weights", "gguf ggml safetensors onnx pt pth ckpt bin h5 hdf5 tflite mlmodel pb npy npz pkl pickle joblib",
     True),
    ("a data base or a table in a binary format",
     "db db3 sqlite sqlite2 sqlite3 mdb accdb duckdb lmdb parquet feather arrow orc", True),
    ("an archive", "zip 7z tar gz tgz bz2 xz zst rar cab whl jar", True),
    ("a built report or an office document", "pdf docx doc xlsx xls pptx ppt odt ods", False),
    ("a program in binary form", "exe dll so dylib pyd msi iso img dmg obj lib class wasm", False),
]

NEVER = [
    (r"seed_live", "the live seed of Benchmark v2.0"),
    (r"(^|/)[^/]*seed[^/]*\.txt", "a text file named as a seed file"),
    (r".+/tests\.json$", "a tests.json below the top folder: a live instance set of Benchmark v2.0 or a copy of one"),
    (r"(^|/)v2/(?:.*/)?tests(?!_public\.json$)[^/]*\.json[^/]*$",
     "under v2/ only tests_public.json may be a tests file: this one is a live instance set or a copy of one"),
    (r"(^|/)[^/]*(?:tests[^/]*live|live[^/]*tests)[^/]*$", "a file named as a live instance set or a copy of one"),
    (r"(^|/)v2/(?:.*/)?ref/", "live reference answers of Benchmark v2.0"),
    (r"(^|/)v2/[^/]+/(wrong|accept)/", "live answer folders of a v2.0 suite"),
    (r"(^|/)v2/[^/]+/(?:ref|wrong|accept)(?!_public/)[^/]*/",
     "under v2/<suite>/ only ref_public, wrong_public and accept_public may be answer folders: this one is a live "
     "answer folder or a copy of one"),
    (r"(^|/)_work[^/]*/", "a work folder of a generator (it can hold a live set)"),
    (r"\.(?:jsonl|ndjson)", "rows of model answers (the corpus, a copy of it, or rows of a v2.0 run)"),
    (r"(^|/)results[^/]*\.(?:json|ndjson|csv|tsv|txt)", "the corpus of model answers, or a copy of it in another format"),
    (r"(^|/)purged_", "rows purged from the corpus"),
    (r"\.transcripts(/|$)", "transcripts of agentic runs"),
    (r"(^|/)_(backup|snapshot|bak|archive)[^/]*/", "a folder of kept copies"),
    (r"(^|/)__pycache__/|\.py[co]$", "bytecode"),
    (r"\.bak", "a kept copy of a file"),
    (r"(~|\.orig|\.rej|\.tmp|\.temp|\.swp|\.swo)$|(^|/)\.#|(^|/)(thumbs\.db|desktop\.ini|\.ds_store)$",
     "a leftover of an editor, of a merge or of the system"),
    (r"\.log$|(^|/)(publish|selftest)_log_", "a log"),
    (r"(^|/)master_table_cache\.json$", "the verdict cache (it stores paths of grading runs)"),
]
NEVER += [(r"\.(?:%s)%s$" % ("|".join(exts.split()), r"(?:\.[^/]*)?" if inner else ""), why)
          for why, exts, inner in _EXTENSIONS]
NEVER += [
    (r"\.(?:db|db3|sqlite|sqlite3)-(?:wal|shm|journal)$", "a side file of a data base"),
    (r"(^|/)knowledge/", "the generated knowledge bundle (built from private notes)"),
    (r"(^|/)_handoff/", "handoff notes between working sessions"),
    (r"(^|/)publish_target[^/]*\.txt$", "the local copy target of a publication (it names a machine of the "
     "maintainer); publish.ps1 reads it, it never enters"),
    (r"(^|/)\.env($|\.)|\.pem$|\.key$|(^|/)id_(rsa|ed25519|dsa|ecdsa)|token[^/]*\.txt$|secret",
     "a file that looks like a credential"),
    (r"(^|/)(?:\.netrc|_netrc|\.git-credentials|\.npmrc|\.pypirc|\.pgpass|\.htpasswd|\.dockercfg|\.s3cfg|\.boto"
     r"|known_hosts|authorized_keys)$"
     r"|(^|/)credentials?[^/]*\.(?:json|ya?ml|txt|ini|csv)$|(^|/)cookies[^/]*\.txt$"
     r"|(^|/)\.(?:ssh|aws|gnupg|docker|kube|azure)/|\.(?:pfx|p12|jks|keystore|kdbx|ppk|ovpn)$",
     "a file that programs keep passwords, keys or cookies in"),
    (r"(^|/)repo_guard_(?:private|retired)[^/]*$", "the private word list of this guard, or its file of retired seeds"),
    # the one .gitignore at the top decides what enters. One in a folder below could switch a rule off for
    # that folder; the ignore test of this script does not read such a file, and it may not be committed.
    (r"/\.gitignore$", "a .gitignore below the top folder: only the one at the top decides what enters"),
]
NEVER += [(rx, HELD_WHY) for rx in HELD]
NEVER = [(re.compile(rx), why) for rx, why in NEVER]


def never_reason(path):
    """-> why the path may never be committed, or None."""
    low = path.lower().replace("\\", "/")
    for rx, why in NEVER:
        if rx.search(low):
            return why
    return None


# --------------------------------------------------------------------------------------------
# 2. content rules. The patterns are assembled from pieces where a plain spelling would make
#    this file match itself. A rule is (name, what it finds, pattern, literals, anchor).
#      literals  the pattern is tried on a file only when one of them is in its lower-cased
#                text (None: on every file);
#      anchor    where in the text a match can begin, found by a cheap search, so that the
#                pattern is not tried at every character (None: it is). The matches are the
#                same with and without an anchor; find_matches() says why.
#    No pattern can match across a line end.
# --------------------------------------------------------------------------------------------
_NAME = r"[^\\/\s\"'<>|,;:)`*=]+"
_US = "Us" + "ers"
_HM = "ho" + "me"
_HEX = "0123456789abcdefABCDEF"
_KEYWORDS = (r"token|api[_\-]?key|apikey|secret|password|passwd|passphrase|pwd|bearer|authorization|credential"
             r"|access[_\-]?key")
# every word of _KEYWORDS begins with one of these
_KEYWORD_LITERALS = ("token", "api", "secret", "pass", "pwd", "bearer", "authorization", "credential", "access")
_KEYWORD_ANCHOR = ("literals", _KEYWORD_LITERALS, None)
# The rules for a value of any length know two classes of keywords.
#   The LONG ones: a name that HOLDS one of them names a secret, whatever stands in front of the keyword
#   and whatever goes on behind it - DB_PASSWORD_PROD, credentials, passwords, secret_for_tunnel,
#   API_TOKEN_LIVE, my_passwd_backup. They are the words of _KEYWORDS, passcode, and the names of keys
#   (private_key, auth_key, session_key, signing_key, encryption_key, master_key, license_key, client_key,
#   consumer_key, hmac_key). Up to 32 more characters of the name may follow the keyword. A short list
#   of names is let through: keyword_name_is_harmless() has it, with the reason.
#   The SHORT ones: "pass" where no letter stands in front of it (pass, db_pass), at the end of a name in
#   capitals (PGPASS) or glued to one of a few words (dbpass, mypass, userpass); "pw" where no letter or
#   digit stands in front of it (pw, db_pw); auth where no letter stands in front of it (auth, _auth,
#   basic_auth). After one of them a longer word is the usual thing (passport, passed, pwm, author), so
#   the name must END there, or go on with one of the few endings of _NAME_END.
_GLUED_PASS = "".join("(?<=%s)|" % w for w in ("db", "my", "user", "usr", "admin", "root", "ssh", "ftp", "smtp",
                                               "mail", "sql", "pg", "redis", "app", "web", "api", "wifi",
                                               "vpn", "new", "old"))[:-1]
_KEYWORDS_LONG = (_KEYWORDS + r"|passcode"
                  r"|(?:private|auth|session|signing|encryption|master|licen[sc]e|client|consumer|hmac)[_\-]?key")
_KEYWORDS_SHORT = (r"(?<![A-Za-z])pass|(?-i:(?<=[A-Z])PASS)|(?:" + _GLUED_PASS + r")pass"
                   r"|(?<![A-Za-z0-9])pw|(?<![A-Za-z])auth")
_KEYWORD_NAME_LITERALS = _KEYWORD_LITERALS + ("pw", "auth", "private", "session", "signing", "encryption", "master",
                                              "licen", "client", "consumer", "hmac")
_KEYWORD_NAME_ANCHOR = ("literals", _KEYWORD_NAME_LITERALS, None)
# what may follow a SHORT keyword in a name: pass_value, pw_id, PASS2 - and then the name ends
_NAME_END = r"(?:[_\-]?(?:key|id|secret|value|val|str|string))?\d{0,2}(?![A-Za-z0-9_])"
# what may follow a LONG keyword in a name: the rest of the name, whatever it is
_NAME_TAIL_MAX = 32
_NAME_TAIL = r"(?P<tail>[A-Za-z0-9_\-]{0,%d})(?![A-Za-z0-9_\-])" % _NAME_TAIL_MAX
# a name with a keyword in it, from the keyword to the end of the name (the groups kw and tail, or kw2)
_KEYWORD_IN_NAME = (r"(?:(?P<kw>" + _KEYWORDS_LONG + r")" + _NAME_TAIL +
                    r"|(?P<kw2>" + _KEYWORDS_SHORT + r")" + _NAME_END + r")")
# a type between the name and the equals sign, as Python writes it: token: str = "..."
_ANNOTATION = r"(?:[ \t]*:[ \t]*[A-Za-z_][\w.\[\], |]{0,40}?(?=[ \t]*=[^=]))?"
# a quote, also one with a backslash in front of it: the quote of a string inside a string, as in a row of
# JSON that is itself a string ({\"password\": \"...\"})
_Q = r"\\?[\"']"
# between the name and the value: the closing quote of the name and the closing bracket of a subscript
# (settings["db_password"] = ...), then a colon or an equals sign. A round bracket is not let in here:
# "(user, password): "..." is the head of a function or a note in brackets, not a name and its value.
_SEPARATOR = r"(?:" + _Q + r")?\]?[ \t]*(?::=|=>|[:=])[ \t]*"
# a word that names the kind of a credential may stand in front of the value: Authorization: Basic <value>
_SCHEME = r"(?:(?:Bearer|Basic|Token|Digest)[ \t]+)?"
# a value in quotes: everything up to the closing quote, six characters or more, no white space. The
# letters that a language puts in front of a string (b"...", r'...', f"...") and a backslash in front of
# the quote may stand before it.
# A bare value: the whole run of eight characters or more up to the next white space, quote, comma, semicolon
# or closing bracket; it does not begin with a second sign of an operator (==, =>, =~).
_QUOTED = (r"(?:[bBrRuUfF]{0,2}\\?\"" + _SCHEME + r"(?P<val>[^\s\"]{6,})\"|[bBrRuUfF]{0,2}\\?'" + _SCHEME +
           r"(?P<val2>[^\s']{6,})')")
_BARE_RUN = r"(?![=>~])[^\s\"'`,;)\]}]{8,}"
_BARE = _SCHEME + r"(?P<bare>" + _BARE_RUN + r")"
_OPTION_START = r"(?<![A-Za-z0-9_\-/.:\\])"
_OPTION_NAME_CHARS = frozenset("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_-/")
PASSWORD_WORDS = ("password", "passwd", "passphrase", "pwd", "secret", "credential")
# Names that hold a LONG keyword and name no secret. The list is short on purpose; a name that is not on
# it and trips the rule needs another spelling or an entry in ALLOW.
#   token + s, + izer, + ization ...   what is said about the tokens of a text (max_tokens, tokens_only,
#                                      tokenizer, tokenization, tokenize, tokenised)
#   ... hash, ... file, ... path       the name says that the value is a digest or a place, not the secret
#                                      (password_hash, TOKEN_FILE, secret_key_path, passwordHash)
_TOKEN_TAIL_NO_SECRET = re.compile(r"(?:s|i[sz](?:e[drs]?|ing|ations?))(?![A-Za-z])", re.I)
_TAIL_NO_SECRET = re.compile(r"(?:(?:^|[_\-])(?i:hash(?:e[sd])?|files?|file[_\-]?(?:name|path)s?|paths?)"
                             r"|(?<=[a-z0-9])(?:Hash|File|FileName|FilePath|Path))$")
# A line that reports a verdict has the shape of a password line: "PASS: test_c12_config_parse",
# "pass: t05_log_parse". After the bare word pass a bare value that is the name of a test or of a task
# (test_ and a name; or one letter, digits, an underscore and a name) is not reported.
VERDICT_VALUE = re.compile(r"(?:tests?[_\-]|[A-Za-z][0-9]{1,4}_)[A-Za-z0-9_.\-]*")
_LOCAL_PART_CHARS = frozenset("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789._%+-")
# one folder or file name of a Windows path without a space, and one with spaces (Local LLMs, OneDrive -
# Personal, Documents and Settings). A name with spaces begins with a capital letter, a digit or a letter
# that is not ASCII, and a path separator must follow it: so the text after an escaped line end in a string
# ("%s:" + backslash + "n next line" + backslash + "t") is not taken for a folder.
_SEG = r"[\w.$\-]+"
_SEG_SPACED = r"(?:[A-Z0-9]|[^\W\x00-\x7f])[\w.$\-]*(?: [\w.$\-()&+,']+){1,5}(?=[\\/])"
_FOLDER = r"(?:" + _SEG_SPACED + r"|" + _SEG + r")"
RULES = [
    ("user-path", "an absolute path under a user profile", re.compile(
        r"[A-Za-z]:[\\/]+" + _US + r"[\\/]+(?P<name>" + _NAME + r")"
        r"|(?<![A-Za-z0-9_.~$%\-])/(?:mnt/|cygdrive/)?(?:[a-z]/)?" + _US + r"/(?P<name2>" + _NAME + r")"
        r"|(?<![A-Za-z0-9_.~$%\-])/" + _HM + r"/(?P<name3>" + _NAME + r")", re.I),
     (_US.lower(), "/" + _HM + "/"), None),
    # a drive letter in either case and at least two folders. A lower-case letter before a chain of
    # one-letter escapes ("%d:" + backslash + "n" + backslash + "t") is the end of a line, not a path:
    # abs_path_is_escape() tells the two apart.
    # A folder name may hold letters of any alphabet, and spaces when it is written as _SEG_SPACED says.
    ("abs-path", "an absolute Windows path", re.compile(
        r"(?<![A-Za-z0-9])[A-Za-z]:[\\/]{1,4}(?P<first>" + _FOLDER + r")(?:[\\/]{1,4}" + _FOLDER + r")+"),
     (":\\", ":/"), None),
    # the same path as Git Bash and WSL write it: a slash, the drive letter, a slash, the folders; WSL puts
    # the folder mnt in front, Cygwin the folder cygdrive. The drive is one lower-case letter and the first
    # folder has two characters or more ("/a/b/c" is not reported). A drive letter in capitals is taken
    # for one only when three or more folders follow it.
    ("abs-path", "an absolute Windows path as Git Bash or WSL writes it", re.compile(
        r"/(?<![A-Za-z0-9_.~$%\-/:\\]/)(?:mnt/|cygdrive/)?"
        r"(?:[a-z]/(?P<first>[A-Za-z0-9_.$\-]{2,})(?:/[A-Za-z0-9_.$\-]+)+"
        r"|[A-Z]/(?P<first2>[A-Za-z0-9_.$\-]{2,})(?:/[A-Za-z0-9_.$\-]+){2,})"),
     ("/",), None),
    # a network path: two backslashes, a host, one backslash, a share - or the same inside a string,
    # where every backslash is written twice. The host begins with a letter and has three characters or
    # more, and the share begins with a letter or a digit and has two or more: a row of escapes (two
    # backslashes, n, two backslashes, t) and an escaped dot in a pattern are no network path.
    ("net-path", "a network path (two backslashes, host, share)", re.compile(
        r"\\\\(?<![\\A-Za-z0-9]\\\\)"
        r"(?:(?P<host>[A-Za-z][A-Za-z0-9_.$\-]{2,})\\(?!\\)[A-Za-z0-9][A-Za-z0-9_.$\-]+"
        r"|\\\\(?P<host2>[A-Za-z][A-Za-z0-9_.$\-]{2,})\\\\(?!\\)[A-Za-z0-9][A-Za-z0-9_.$\-]+)"),
     ("\\\\",), None),
    # a share of another machine written as a URL: smb://host/share (also cifs, afp, nfs)
    ("net-path", "a network share written as a URL (smb://host/share)", re.compile(
        r"(?:smb|cifs|afp|nfs)://(?:[^\s/@\"'<>]{1,64}@)?(?P<host>[A-Za-z0-9][A-Za-z0-9_.$\-]{2,})/[A-Za-z0-9$]", re.I),
     ("smb://", "cifs://", "afp://", "nfs://"), None),
    # The anchor: the pattern is tried once for every "@", at the start of the run of characters in front
    # of it. Without it the time grew with the square of the longest run of letters in a file.
    ("email", "an e-mail address", re.compile(
        r"(?P<local>[A-Za-z0-9._%+\-]+)@(?P<dom>[A-Za-z0-9\-]+(?:\.[A-Za-z0-9\-]+)*\.[A-Za-z]{2,})"),
     ("@",), ("pattern", re.compile("@"), _LOCAL_PART_CHARS)),
    # the shape of a bot token of a messenger: eight to ten digits, a colon, 35 characters
    ("token", "a string shaped like a bot token (digits, a colon, 35 characters)", re.compile(
        r"(?<![0-9A-Za-z])[0-9]{8,10}:[A-Za-z0-9_\-]{35}(?![A-Za-z0-9_\-])"),
     (":",), ("pattern", re.compile(r":[A-Za-z0-9_\-]{35}(?![A-Za-z0-9_\-])"), "0123456789")),
    ("token", "a string shaped like a key or token", re.compile(
        r"hf_[A-Za-z0-9]{16,}|(?<![A-Za-z0-9])sk-[A-Za-z0-9_\-]{16,}|gh[posu]_[A-Za-z0-9]{20,}"
        r"|github_pat_[A-Za-z0-9_]{20,}|AKIA[0-9A-Z]{16}|xox[abprs]-[A-Za-z0-9\-]{10,}"
        r"|-----BEGIN [A-Z ]*PRIVATE KEY|ssh-(?:rsa|ed25519|dss) AAAA[A-Za-z0-9+/]{20,}"
        r"|eyJ[A-Za-z0-9_\-]{10,}\.[A-Za-z0-9_\-]{10,}\.[A-Za-z0-9_\-]{5,}|AIza[0-9A-Za-z_\-]{30,}"
        # a long run of base64 that begins as a JSON object does (a tunnel token has this shape), and the
        # addresses of webhooks of two chat services: the address is the secret
        r"|(?<![A-Za-z0-9+/_\-])eyJ[A-Za-z0-9+/_\-]{80,}"
        r"|hooks\.slack\.com/services/[A-Za-z0-9/]{20,}"
        r"|discord(?:app)?\.com/api/webhooks/[0-9]{8,}/[A-Za-z0-9_\-]{20,}"),
     ("hf_", "sk-", "ghp_", "gho_", "ghs_", "ghu_", "github_pat_", "akia", "xox", "private key", "ssh-", "eyj",
      "aiza", "hooks.slack.com", "/api/webhooks/"), None),
    # a LONG value after a name that holds a keyword: no list of harmless names is asked here
    ("keyword-value", "a long value after a word such as token, key or password", re.compile(
        r"(?:" + _KEYWORDS + r")[\w\-]{0,%d}[\"']?[ \t]*[:=][ \t]*[\"']?" % _NAME_TAIL_MAX + _SCHEME +
        r"(?P<val>[A-Za-z0-9+/_\-]{24,}={0,2})", re.I),
     _KEYWORD_LITERALS, _KEYWORD_ANCHOR),
    # a value of ANY length after a name that holds a LONG keyword (DB_PASSWORD_PROD, credentials,
    # api_key_value) or ends with a SHORT one (db_pass, pw, PGPASS); keyword_name_is_harmless() has the
    # names that are let through ("tokenizer=...", "max_tokens=...", "password_hash=...").
    # The value stands in quotes (six characters or more) or bare (eight or more);
    # keyword_value_is_harmless() says which values are reported. The kind is still called
    # keyword-short: until 2026-12-09 the rule stopped at 23 characters.
    ("keyword-short", "a value after a name that holds a word such as token, key, secret or password", re.compile(
        _KEYWORD_IN_NAME + _ANNOTATION + _SEPARATOR + r"(?:" + _QUOTED + r"|" + _BARE + r")", re.I),
     _KEYWORD_NAME_LITERALS, _KEYWORD_NAME_ANCHOR),
    # a name with a keyword in it as the first of two strings, and a value as the second: the default in
    # os.getenv("DB_PASSWORD", "VALUE"), a pair ("api_token", "VALUE"). Such a value is reported when it
    # mixes letters and digits (a list of field names has the same shape).
    ("keyword-short", "a value given next to a name such as password or token (name, value)", re.compile(
        _KEYWORD_IN_NAME + _Q + r"[ \t]*,(?P<default>)[ \t]*" + _QUOTED, re.I),
     _KEYWORD_NAME_LITERALS, _KEYWORD_NAME_ANCHOR),
    # the same after an option of a command line: one or two hyphens or a slash, the name of the option
    # with a keyword in it, a space, the value (--password VALUE, -Password "VALUE", -pw VALUE,
    # /password VALUE, --db-password-prod VALUE, -ApiToken VALUE). The anchor: the pattern is tried where
    # the run of name characters, hyphens and slashes in front of a keyword begins.
    ("keyword-short", "a value after an option such as --password, -Password or -Token", re.compile(
        _OPTION_START + r"(?:--?|/)[A-Za-z0-9_\-]{0,%d}?" % _NAME_TAIL_MAX + _KEYWORD_IN_NAME +
        r"[ \t]+(?:" + _QUOTED + r"|" + _BARE + r")", re.I),
     _KEYWORD_NAME_LITERALS, ("literals", _KEYWORD_NAME_LITERALS, _OPTION_NAME_CHARS, _NAME_TAIL_MAX + 2)),
    # the short option /p: (also /pw: and /pwd:) and its value. A value with an equals sign is a property
    # of a build tool (/p:Name=Value) and is not reported.
    ("keyword-short", "a value after the option /p:", re.compile(
        r"/(?<![A-Za-z0-9_\-/.:\\]/)(?P<kw>pwd|pw|p):(?:" + _QUOTED + r"|(?P<property>" + _BARE_RUN + r"))", re.I),
     ("/p",), None),
    # a user name and a password after the option -u or --user (name:password)
    ("keyword-short", "a password after the option -u or --user (name:password)", re.compile(
        _OPTION_START + r"(?:-u[ \t]+|--user(?:[ \t]+|=))[\"']?[A-Za-z0-9_.@\-]{1,64}:(?P<pwbare>[^\s\"'`]{6,})"),
     ("-u ", "-u\t", "--user"), None),
    # a line of a netrc file: the word login, a name, the word password, a value. Any value is reported that
    # is not a placeholder.
    ("keyword-short", "a password as a netrc file writes it (login <name> password <value>)", re.compile(
        r"(?<![A-Za-z0-9_\-])login[ \t]+\S{1,128}[ \t]+(?:password|passwd)[ \t]+(?P<pwbare>[^\s\"'`]{4,})",
        re.I),
     ("login",), ("literals", ("login",), None)),
    # the word password (or pwd), a space and a value: bare (it mixes letters and digits) or in quotes; the
    # word "is" or "was" may stand between them (the password is VALUE)
    ("keyword-short", "a value after the word password and a space", re.compile(
        r"(?<![A-Za-z0-9_\-.])(?P<kw>password|passwd|passphrase|pwd)[ \t]+(?:(?:is|was)[ \t]+)?"
        r"(?:" + _QUOTED + r"|(?P<bare>" + _BARE_RUN + r"))", re.I),
     ("pass", "pwd"), ("literals", ("pass", "pwd"), None)),
    # a secret as XML writes it. First form: an element named as a secret and its text,
    # <password>VALUE</password>, <ns:ApiKey attr="x">VALUE</ns:ApiKey>. The pattern is tried at every "<".
    ("keyword-short", "a value inside an XML element named as a secret", re.compile(
        r"<(?:[A-Za-z0-9_.\-]{1,32}:)?[A-Za-z0-9_.\-]{0,%d}?(?P<kw>" % _NAME_TAIL_MAX + _KEYWORDS_LONG + r")" +
        _NAME_TAIL + r"(?:[ \t][^<>\r\n]{0,200})?>(?P<xml>[^<>\s]{6,})</", re.I),
     _KEYWORD_LITERALS + ("private", "session", "signing", "encryption", "master", "licen", "client", "consumer",
                          "hmac"),
     ("pattern", re.compile("<"), "")),
    # second form: the name in one attribute and the value in the next,
    # <add key="DbPassword" value="VALUE" />, <setting name="ApiToken" value="VALUE"/> - and the same pair
    # as JSON writes it: {"name": "db_password", "value": "VALUE"}. The pattern is tried at every word key
    # or name.
    ("keyword-short", "a value in the field value next to a field key or name such as password", re.compile(
        r"(?:key|name)(?:" + _Q + r")?[ \t]*[:=][ \t]*" + _Q + r"[A-Za-z0-9_.:\-]{0,%d}?(?P<kw>" % _NAME_TAIL_MAX +
        _KEYWORDS_LONG + r")" + _NAME_TAIL + _Q + r"[ \t]*,?[ \t]*(?:" + _Q + r")?value(?:" + _Q +
        r")?[ \t]*[:=][ \t]*" + _QUOTED, re.I),
     ("value",), ("literals", ("key", "name"), None)),
    # user:password@host, and a long mixed name with no password (a token that is used as the user name)
    ("url-credentials", "a user name and a password, or a token, inside a URL", re.compile(
        r"://(?<=[A-Za-z0-9+.\-]://)(?P<user>[^\s/:@\"'<>]*)(?::(?P<pw>[^\s/@\"'<>]+))?@(?=[A-Za-z0-9\[])"),
     ("://",), None),
    # Four numbers with dots. Directly after a letter or a hyphen (host-<address>, ip<address>) only an
    # address of a private network is reported: there a version number is the usual thing (v1.2.3.4).
    ("ipv4", "an IPv4 address", re.compile(
        r"(?<![0-9.])(?P<ip>(?:\d{1,3}\.){3}\d{1,3})(?![0-9A-Za-z\-]|\.[0-9])"),
     None, ("pattern", re.compile(r"\.\d{1,3}\.\d{1,3}\.\d"), "0123456789")),
    ("ipv6", "an IPv6 address", re.compile(
        r"(?<![0-9A-Za-z:.])(?:[0-9A-Fa-f]{0,4}:){2,7}[0-9A-Fa-f]{0,4}(?![0-9A-Za-z:])"),
     (":",), ("pattern", re.compile(r":[0-9A-Fa-f]{0,4}:"), _HEX)),
    # the same directly after a word and a colon (addr:fe80::1ff:...). The pattern begins at that colon;
    # only an address of four or more groups is reported in this place.
    ("ipv6", "an IPv6 address", re.compile(
        r":(?<=[G-Zg-z]:)(?P<ip6>(?:[0-9A-Fa-f]{0,4}:){2,7}[0-9A-Fa-f]{0,4})(?![0-9A-Za-z:])"),
     (":",), None),
    # a clock time and an offset: the time has seconds, or it follows the letter T of a timestamp. The
    # pattern begins at the colon before the last two digits of the time. Third form: the date line of git.
    ("tz-offset", "a time with a time-zone offset other than Z or +00:00", re.compile(
        r":(?:(?<=\d{2}:\d{2}:)|(?<=T\d{2}:))\d{2}(?:[.,]\d{1,9})?"
        r"(?:[ ]?(?P<off>[+\-]\d{2}:?\d{2})|(?P<offh>[+\-]\d{2})|[ ]\d{4}[ ](?P<off2>[+\-]\d{4}))(?![0-9:])"),
     (":",), None),
    # a time without seconds and an offset: hours, colon, minutes, then a plus sign and the offset (with or
    # without a space in front, with or without a colon), or a space, a minus sign and the offset. A minus
    # sign needs the space: "10:00-12:30" is a span of time, not an offset. (A time after the letter T is
    # left to the rule above.)
    ("tz-offset", "a time with a time-zone offset other than Z or +00:00", re.compile(
        r":(?<=\d{2}:)(?<![0-9:T]\d{2}:)\d{2}(?:[ ]?(?P<off>\+\d{2}:?\d{2})|[ ](?P<off2>-\d{2}:?\d{2}))(?![0-9:])"),
     (":",), None),
    # an offset that stands alone - a sign, two digits, a colon, two digits - as a value in quotes or after
    # an equals sign. Not directly after a digit or a letter: "10:00-12:30" is a span of time. (A place
    # that an earlier tz-offset rule has matched is not reported a second time: check_text() keeps the
    # spans.)
    ("tz-offset", "a time-zone offset other than +00:00", re.compile(
        r"[+\-](?<![0-9A-Za-z:.+\-][+\-])(?P<off>\d{2}:\d{2})(?![0-9:])"),
     (":",), None),
    # an offset written after the letters UTC or GMT
    ("tz-offset", "a time zone written as an offset from UTC", re.compile(
        r"(?<![A-Za-z])(?i:utc|gmt)[ ]?(?P<off>[+\-][ ]?\d{1,2}(?::?\d{2})?)(?![0-9])"),
     ("utc", "gmt"), ("literals", ("utc", "gmt"), None)),
    # a date as git stores it in a commit: nine or ten digits (seconds), a space, a sign and four digits
    ("tz-offset", "a date as git stores it, with an offset other than +0000", re.compile(
        r"(?<![0-9])[0-9]{9,10} (?P<off>[+\-][0-9]{4})(?![0-9])"),
     (" +", " -"), ("pattern", re.compile(r" [+\-][0-9]{4}(?![0-9])"), "0123456789")),
    # an offset of four digits without a colon, after a name that says what it is (tz, timezone, utc_offset)
    ("tz-offset", "a time-zone offset other than +0000 after a name such as tz or timezone", re.compile(
        r"(?<![A-Za-z])(?:tz|time[_\-]?zone|(?:utc|tz|gmt)[_\-]?off(?:set)?)[\"']?[ \t]*[:=][ \t]*[\"']?"
        r"(?P<off>[+\-][0-9]{4})(?![0-9])", re.I),
     ("tz", "zone", "off"), ("literals", ("tz", "time", "utc", "gmt"), None)),
    # a date without a time, and an offset directly after it (date, sign, two digits, a colon, two digits).
    # The pattern begins at the sign.
    ("tz-offset", "a date with a time-zone offset other than Z or +00:00", re.compile(
        r"[+\-](?<=[0-9]{4}-[0-9]{2}-[0-9]{2}[+\-])(?P<off>[0-9]{2}:[0-9]{2})(?![0-9:])"),
     (":",), None),
    # a timestamp in the basic form - eight digits, the letter T, four or six digits, no colons - and an
    # offset directly after it (a sign and two or four digits). The pattern is tried where the digits in
    # front of such a T begin.
    ("tz-offset", "a time in the basic form (no colons) with a time-zone offset other than Z or +0000", re.compile(
        r"(?<![0-9])[0-9]{8}T[0-9]{4}(?:[0-9]{2})?(?:[.,][0-9]{1,9})?(?P<off>[+\-][0-9]{2}(?::?[0-9]{2})?)(?![0-9:])"),
     ("t0", "t1", "t2"), ("pattern", re.compile(r"T[0-9]{4}"), "0123456789")),
    # the name Windows gives a time zone: one to four words that begin with a capital letter, then the
    # words Standard Time, Daylight Time or Summer Time (as Get-TimeZone and tzutil print it). It names a
    # place as Region/City does. TZ_WORDS_OK has ordinary words that may stand in front of the two words.
    ("tz-name", "a time zone written with the name Windows gives it (... Standard Time)", re.compile(
        r"(?<![A-Za-z0-9])(?P<zone>(?:[A-Z][A-Za-z.]{0,20}[ ]){1,4})(?:Standard|Daylight|Summer)[ ]Time(?![A-Za-z])"),
     ("standard time", "daylight time", "summer time"), None),
    # the name of a time zone as the zone data base writes it: a region, a slash, a place. It says where a
    # machine stands as an offset does. (UTC and the Etc/ zones name no place.)
    ("tz-name", "a time zone written as the name of a place (Region/City)", re.compile(
        r"(?<![A-Za-z0-9_/.\-])(?:Africa|America|Antarctica|Arctic|Asia|Atlantic|Australia|Europe|Indian|Pacific)"
        r"/[A-Z][A-Za-z_\-]+(?:/[A-Z][A-Za-z_\-]+)?(?![A-Za-z0-9_/])"),
     ("africa/", "america/", "antarctica/", "arctic/", "asia/", "atlantic/", "australia/", "europe/", "indian/",
      "pacific/"), None),
    ("uuid", "a uuid (tunnel, account and session ids have this shape)", re.compile(
        r"(?<![0-9A-Fa-f])[0-9A-Fa-f]{8}-[0-9A-Fa-f]{4}-[0-9A-Fa-f]{4}-[0-9A-Fa-f]{4}-[0-9A-Fa-f]{12}"
        r"(?![0-9A-Fa-f])"),
     ("-",), ("pattern", re.compile(r"-[0-9A-Fa-f]{4}-[0-9A-Fa-f]{4}-[0-9A-Fa-f]{4}-"), _HEX)),
    # the folders that coding assistants keep in a user profile, and every path below one of them
    ("agent-path", "a path of an agent session", re.compile(
        r"AppData[\\/]+Local[\\/]+Temp[\\/]+cl" + r"aude|\.(?:cl" + r"aude|gemini|codex)[\\/]+[A-Za-z0-9_.\-]",
        re.I),
     ("appdata", ".cl" + "aude", ".gemini", ".codex"), None),
    ("site-domain", "a host of the site's domain other than the public site", re.compile(
        r"(?<![A-Za-z0-9\-.])(?P<host>(?:[A-Za-z0-9\-]+\.)*" + SITE_PARENT.replace(".", r"\.") + r")"
        r"(?![A-Za-z0-9\-])", re.I),
     (SITE_PARENT,), None),
    # the head of a live instance set of Benchmark v2.0, in a file of any name. The pattern begins at the
    # word set, after its quote (also an escaped quote, as inside a string), and the value is the word live
    # and nothing more: its closing quote must follow. A row that names its set by the fingerprint
    # ("set": "live-<12 hex digits>") is no head; the rule live-fingerprint reports that value.
    ("live-set", "the head of a live instance set (the field set with the value live)", re.compile(
        r"set(?<=[\"']set)\\?[\"'][ \t]*:[ \t]*\\?[\"']live(?=\\?[\"'])", re.I),
     ("live",), None),
    # the same field as YAML, TOML or an INI file writes it: at the start of a line (after spaces, or after
    # the hyphen of a list), the word set, a colon or an equals sign, the word live, and the line ends
    # there or goes on with a comma, a closing brace or a comment. The anchor: the pattern is tried where
    # the run of spaces, hyphens and quotes in front of a word set begins.
    ("live-set", "the head of a live instance set (the field set with the value live)", re.compile(
        r"(?<![^\n])[ \t]*(?:-[ \t]+)?[\"']?set[\"']?[ \t]*[:=][ \t]*[\"']?live[\"']?[ \t]*(?=[,}#\r\n]|$)", re.I),
     ("live",), ("pattern", re.compile(r"set", re.I), frozenset(" \t-\"'"))),
    ("live-fingerprint", "the fingerprint of a live instance set (live-<12 hex digits>)", re.compile(
        r"live-(?<![A-Za-z0-9]live-)[0-9A-Fa-f]{12}(?![0-9A-Za-z])", re.I),
     ("live-",), None),
]
# kinds whose matched text is never shown, not even in part
SECRET_KINDS = ("token", "keyword-value", "keyword-short", "url-credentials", "tz-name")
# a finding in the NAME of a file begins with these words. The name is then not printed, whatever the kind
# of the finding: the name is the finding (the seed, a listed word, an address, a uuid, a secret ...)
IN_THE_NAME = "in the NAME of the file: "
# content kinds that are not in RULES: the user names of the machine, the name of the machine, the private
# word list (deny and note entries), the seed
EXTRA_KINDS = 5

# first folders of absolute Windows paths that say nothing about a machine of ours
ABS_FIRST_OK = {"windows", "program files", "program files (x86)", "programdata", "temp", "tmp"}
# hosts of network paths that name no machine: this machine, and the placeholders of a usage line
NET_HOST_OK = {"localhost", "server", "host", "hostname", "computer", "computername", "machine"}
# "<drive>:/path/to/..." is the usual placeholder of a usage line
PLACEHOLDER_PATH = re.compile(r"[A-Z]:[\\/]+path[\\/]+to(?:[\\/]|$)", re.I)
# placeholders that stand where a user name would stand
USER_PLACEHOLDER = re.compile(r"^(?:[<$%{\[(.~*#].*|x+|\.\.\.|user|username|you|me|name|somebody|someone|public|default)$", re.I)
# e-mail domains reserved for examples (RFC 2606, RFC 6761) and GitHub's no-reply addresses
EMAIL_DOM_OK = re.compile(r"(?:^|\.)(?:example\.(?:com|org|net)|example|test|invalid|localhost)$"
                          r"|^users\.noreply\.github\.com$", re.I)
# what follows the address git@<host> when it names a repository: a colon or a slash, the owner, a slash
GIT_REMOTE_PATH = re.compile(r"[:/][A-Za-z0-9_.~\-]+/")
# user names of the running machine that are too generic to search for
GENERIC_USERS = {"user", "users", "admin", "administrator", "root", "runner", "docker", "ubuntu", "test",
                 "tester", "main", "home", "guest", "build", "dev", "ci", "git", "code", "work"}
# what stands where a password or a key would stand
PLACEHOLDER_VALUE = re.compile(
    r"^(?:[<$%{\[(*#].*|x+|\.+|none|null|true|false|redacted|changeme|change_me|example|placeholder|password"
    r"|passwd|pass|pwd|pw|secret|token|unknown|n/a)$", re.I)
# names of the running machine that are too generic to search for
GENERIC_MACHINES = {"localhost", "desktop", "laptop", "server", "computer", "workstation", "machine", "host",
                    "hostname", "ubuntu", "debian", "fedora", "linux", "windows", "macbook", "docker", "runner",
                    "build", "builder", "home", "main", "test", "node", "master", "worker", "python", "github",
                    "local", "default", "none", "unknown", "user", "admin"}
# ordinary words in front of "Standard Time" that name no time zone
TZ_WORDS_OK = {"the", "a", "in", "on", "at", "is", "to", "of", "and", "or", "no", "not", "local", "use", "uses",
               "using", "from", "with", "for", "its", "this", "that"}
ESCAPE_CHAIN = re.compile(r"[a-z]:(?:\\[abfnrtv0])+")
IPV6_DOCUMENTATION = ipaddress.ip_network("2001:db8::/32")
# addresses that carriers and overlay networks share out (RFC 6598)
IPV4_SHARED = ipaddress.ip_network("100.64" + ".0.0/10")


def ipv4_is_harmless(ip):
    parts = ip.split(".")
    try:
        nums = [int(x) for x in parts]
    except ValueError:
        return True
    if any(n > 255 for n in nums) or any(len(x) > 1 and x[0] == "0" for x in parts):
        return True                               # not an address
    a, b, c, _ = nums
    if a == 127 or ip == "0.0.0.0" or a == 255:
        return True                               # loopback, any-address, broadcast, a netmask (255.x.x.x)
    if (a, b, c) in ((192, 0, 2), (198, 51, 100), (203, 0, 113)):
        return True                               # documentation ranges (RFC 5737)
    if ip in ("1.1.1.1", "1.0.0.1", "8.8.8.8", "8.8.4.4", "9.9.9.9"):
        return True                               # public resolvers
    return False


def ipv6_is_harmless(text):
    """True for what is no address of a machine: a slice ([::2], [0::2]), a scope operator, a clock time, a
    row of short numbers; and for the loopback, the unspecified and the documentation addresses."""
    try:
        addr = ipaddress.IPv6Address(text)
    except ValueError:
        return True
    groups = [g for g in text.split(":") if g]
    if len(groups) < 2 or max(len(g) for g in groups) < 3:
        return True
    return addr.is_loopback or addr.is_unspecified or addr in IPV6_DOCUMENTATION


def tz_is_harmless(off):
    """True for the offset zero and for a number that cannot be an offset (more than 14 hours, odd minutes)."""
    digits = re.sub(r"[^0-9]", "", off)
    if not digits:
        return True
    hours, minutes = (int(digits), 0) if len(digits) <= 2 else (int(digits[:-2]), int(digits[-2:]))
    if hours == 0 and minutes == 0:
        return True
    return hours > 14 or minutes not in (0, 15, 30, 45)


def abs_path_is_escape(text):
    """A lower-case letter, a colon and nothing but one-letter escapes: the end of a line in a string."""
    return ESCAPE_CHAIN.fullmatch(text) is not None


def keyword_value_is_harmless(keyword, value, how):
    """how: "quoted" (the value stood in quotes), "bare" (it did not), "property" (bare, after /p:),
    "pair" (in quotes, as the second of two strings: ("name", "value")) or "password" (it stood where only
    a password can stand: after the user name of -u, or in a netrc line).
    A placeholder is never reported. A value in quotes after a word of PASSWORD_WORDS, and a value in a
    password place, is reported whatever it is made of - but not a row of digits in a password place
    (-u 1000:100000 names a user and a group). Every other value - also the second string of a pair, which
    may be one more name in a list of field names - is reported when it mixes letters and digits. A bare
    value with an opening bracket is code (a call, an index), not a value; the value of /p: with an
    equals sign is a property of a build tool (/p:Name=Value)."""
    if PLACEHOLDER_VALUE.match(value) or PLACEHOLDER_VALUE.match(value.rstrip(".,;:")):
        return True
    if how == "password":
        return value.isdigit()
    if how == "quoted" and keyword.lower() in PASSWORD_WORDS:
        return False
    if how in ("bare", "property") and re.search(r"[(\[{]", value):
        return True
    if how == "property" and "=" in value:
        return True
    return not (re.search(r"[A-Za-z]", value) and re.search(r"[0-9]", value))


def keyword_name_is_harmless(keyword, tail):
    """keyword: the LONG keyword that was found in a name; tail: what the name goes on with behind it.
    True for the few names that hold a keyword and name no secret: _TOKEN_TAIL_NO_SECRET and
    _TAIL_NO_SECRET say which, and why."""
    if keyword.lower() == "token" and _TOKEN_TAIL_NO_SECRET.match(tail):
        return True
    return _TAIL_NO_SECRET.search(tail) is not None


def ipv4_after_a_word_is_harmless(ip):
    """Directly after a letter or a hyphen four numbers are a version more often than an address: only an
    address of a private network is reported there."""
    try:
        addr = ipaddress.IPv4Address(ip)
    except ValueError:
        return True
    return not (addr.is_private or addr.is_link_local or addr in IPV4_SHARED)


# --------------------------------------------------------------------------------------------
# 3. the exceptions. (rule, path pattern, pattern the matched text must match - or None, reason
#    [, pattern that must be found in the line of the match])
#    The path pattern is an fnmatch pattern on the repository path; "*" also crosses "/".
# --------------------------------------------------------------------------------------------
_SHA256 = r"[0-9a-f]{64}"
_VERSION4 = r"[0-9]\.[0-9]\.[0-9]\.[0-9]"
_SET_LIVE = r"set\\?[\"'][ \t]*:[ \t]*\\?[\"']live"
ALLOW = [
    ("keyword-value", "gen_tests_all.py", _SHA256,
     "the SHA-256 of a frozen prompt; the word before it is the task id t24_tokenizer"),
    ("keyword-value", "selftest_coding_tests.py", _SHA256,
     "the same SHA-256 of the frozen prompt of t24_tokenizer"),
    ("email", "grader_text.py", r"something@host\.tld",
     "a made-up address in the comment that explains the address pattern of the grader"),
    ("email", "selftest_coding.py", r"n@functools\.lru",
     "a Python decorator after an escaped line end, not an address"),
    ("ipv4", "tests.json", r"10\.0\.0\.5",
     "the client address in an invented log line of task t05"),
    ("ipv4", "tests_all.json", r"10\.0\.0\.5",
     "the same invented log line (tests_all.json is generated from tests.json)"),
    ("abs-path", "v2/coding/README.md", r"C:\\+new\\+table",
     "a test string of task c12 (an escaped backslash before the letters n and t)"),
    ("abs-path", "v2/coding/tasks/c12_config_parse.py", r"C:\\+new\\+table",
     "the same test string of task c12"),
    ("abs-path", "v2/coding/tests_public.json", r"C:\\+new\\+table",
     "the same test string in the public instance of task c12"),
    ("ipv4", "v2/coding/tasks/c08_version_pick.py", _VERSION4,
     "version numbers of task c08: four parts of one digit each"),
    ("ipv4", "v2/coding/tests_public.json", _VERSION4,
     "version numbers in the public instance of task c08: four parts of one digit each"),
    # ---- a network path (the pattern is put together from pieces so that this line is not one itself)
    ("net-path", "selftest_publish.ps1", r"\\\\" + "plantnas" + r"\\" + "models",
     "a made-up host in two planted lines of the selftest of the publish gate: the gate must find a network path "
     "in a page. (The two lines come with the delivery of the publish gate of 2026-12-09; until that file is in "
     "the repository this exception matches nothing, and the script says so.)"),
    # ---- time-zone offsets
    ("tz-offset", "tests.json", r"-0700",
     "the offset in the example line of the Common Log Format that task t05 quotes (the line of the Apache manual)"),
    ("tz-offset", "tests_all.json", r"-0700",
     "the same example line (tests_all.json is generated from tests.json)"),
    # ---- the head of a live set: documents that describe the format, and stand-in files of two selftests
    ("live-set", "v2/README.md", _SET_LIVE,
     "the table that says how a tests file names its set; the fingerprint is a placeholder",
     r"live-<12 hex digits>"),
    ("live-set", "v2/agentic/README.md", _SET_LIVE,
     "the description of the head of tests.json; the fingerprint is a placeholder",
     r"live-<12 hex digits>"),
    ("live-set", "v2/longctx_code/README.md", _SET_LIVE,
     "the description of the head of tests.json; the fingerprint is a placeholder",
     r"live-<12 hex digits>"),
    ("live-set", "v2/coding/README.md", _SET_LIVE,
     "the description of the head of a tests file: the three values the field can have",
     r"\"live\" \| \"public\" \| \"custom\""),
    ("live-set", "v2/reasoning/selftest.py", _SET_LIVE,
     "a stand-in file of two fields that the selftest writes to see that a rehearsal does not touch a live set",
     r"\"stand-in\": true"),
    ("live-set", "v2/text/selftest.py", _SET_LIVE,
     "the same stand-in file in the selftest of the text suite",
     r"\"stand-in\": true"),
    # ---- fingerprints of live sets: four made-up values of the selftests, and one rehearsal
    ("live-fingerprint", "v2/*selftest*.py", r"live-" + "0123456789ab",
     "a made-up fingerprint (the digits in order) in fixtures of the v2 selftests"),
    ("live-fingerprint", "v2/*selftest*.py", r"live-" + "ba9876543210",
     "a made-up fingerprint (the digits in reverse order) in fixtures of the v2 selftests"),
    ("live-fingerprint", "v2/selftest_aggregate_v2.py", r"live-a{12}",
     "a made-up fingerprint (one letter twelve times) in fixtures of the aggregator's selftest"),
    ("live-fingerprint", "v2/selftest_aggregate_v2.py", r"live-b{12}",
     "a made-up fingerprint (one letter twelve times) in fixtures of the aggregator's selftest"),
    ("live-fingerprint", "v2/coding/README.md", r"live-" + "f427892e2123",
     "the fingerprint of a rehearsal: a rotation that was tried on a copy of the folder with a seed drawn for "
     "the trial. It names no set a model is or was scored on (external audit of 2026-12-09, section 1)"),
    # ---- (2026-12-09) the seed entries of two live coding sets, which the coding README
    #      names on purpose: it records that the live set was built again that day, with the entry before
    #      and after. A seed entry is the word live and a fingerprint of the CONTENT of the set.
    #      Each entry is tied to the sentences of the README that name it (the last element, a pattern
    #      the LINE must match): the same value anywhere else in that file stays a finding.
    ("live-fingerprint", "v2/coding/README.md", r"live-" + "a7dfe984b2b6",
     "the seed entry of the live coding set of the morning of 2026-12-09. The pilot ran on that set, and the "
     "set was built again the same day: the README says which rows carry this entry. Nothing about the live "
     "seed can be read from a fingerprint (v2/README.md, 'The fingerprint')",
     r"`live-" + "a7dfe984b2b6" + r"`(?:\); the live set was| before\)\. The generator drew|; the command line of `checker\.py`)"),
    ("live-fingerprint", "v2/coding/README.md", r"live-" + "8c71a98ed226",
     "the seed entry of the live coding set as it was built again on 2026-12-09, after five families were "
     "widened: the README records the rebuild with the entry before and the entry after. Every row of a run "
     "carries its seed entry. Nothing about the live seed can be read from a fingerprint (v2/README.md, "
     "'The fingerprint')",
     r"^  `live-" + "8c71a98ed226" + r"` \(`live-" + "a7dfe984b2b6" + r"` before\)\. The generator drew"),
    # ---- commit messages (checked by --pre-push only)
    ("email", COMMIT_MESSAGE, r"noreply@anthropic\.com",
     "the co-author line of the coding assistant: a public no-reply address"),
]
ALLOW = [(e + (None,))[:5] for e in ALLOW]

# --------------------------------------------------------------------------------------------


def out(msg=""):
    sys.stdout.write(msg + "\n")


def mask(s):
    """What is printed of a matched text: enough to find it in the line, not the text itself."""
    s = s.strip()
    if len(s) <= 6:
        return s[:1] + "*" * (len(s) - 1)
    return "%s...(%d chars)" % (s[:4], len(s))


def git_env():
    """The environment of every git command that reads the repository. "git replace" can put another content
    in the place of an object for the commands that read it on this machine, while a push sends the object
    itself: so replacements are switched off, and the script reads what is sent."""
    return dict(os.environ, GIT_NO_REPLACE_OBJECTS="1")


def git(args, root, data=None):
    try:
        p = subprocess.run(["git", "-C", root] + args, input=data, env=git_env(), stdout=subprocess.PIPE,
                           stderr=subprocess.PIPE)
    except OSError:
        return 127, b"", b"git could not be started"
    return p.returncode, p.stdout, p.stderr


def git_dir(root):
    rc, o, _ = git(["rev-parse", "--absolute-git-dir"], root)
    if rc != 0:
        return None
    return o.decode("utf-8", "replace").strip()


def git_common_dir(root):
    """The git directory that all worktrees of the repository share. In the main working folder it is the
    git directory itself; in a linked worktree (git worktree add) it is the one of the main folder."""
    rc, o, _ = git(["rev-parse", "--git-common-dir"], root)
    path = o.decode("utf-8", "replace").strip() if rc == 0 else ""
    if not path:
        return None
    return os.path.normpath(os.path.join(root, path))        # git gives it relative to root, or absolute


def main_worktree(root):
    """The main working folder of the repository, or None. In a linked worktree it is another folder
    than root: the seed file is there, because the file is ignored and a worktree does not get it."""
    rc, o, _ = git(["worktree", "list", "--porcelain"], root)
    if rc != 0:
        return None
    first = o.decode("utf-8", "replace").splitlines()[:1]          # git lists the main working folder first
    if first and first[0].startswith("worktree "):
        return os.path.normpath(first[0][len("worktree "):].strip())
    return None


def _paths(raw):
    return [p for p in raw.decode("utf-8", "surrogateescape").split("\0") if p]


def list_index(root, staged_only):
    if staged_only:
        rc, o, e = git(["diff", "--cached", "--name-only", "-z", "--diff-filter=ACMRT"], root)
    else:
        rc, o, e = git(["ls-files", "-z", "--cached"], root)
    if rc != 0:
        raise RuntimeError("git could not list the files: %s" % e.decode("utf-8", "replace").strip())
    return _paths(o)


# ------------------------------------------------------------------------------------- the ignore test
# The .gitignore of this repository ignores everything and lets files in by name. So "is this path ignored"
# is the general question behind every list of names: a file that is ignored and is there all the same
# came in past the list (git add -f). The question is put to git itself, and it is judged by ONE file: the
# .gitignore at the top, as it is in the index or in the commit that is checked - not by the working folder,
# where that file may be changed and not staged, and where a .gitignore in a folder below (ignored itself,
# so in no commit) could switch the rules off for its folder.
IGNORED_MSG = ("the .gitignore at the top ignores this file and it is here all the same (it was added by force). "
               "A file enters through a line of .gitignore, not past it")
LINK_MODE = "120000"                              # the mode git gives a symbolic link
SUBMODULE_MODE = "160000"                         # the mode git gives the commit of a submodule
LINK_MSG = ("a symbolic link (mode 120000). A link is not a file of the benchmark: what it points to is not "
            "checked, and no file of the repository is a link")


def flag(flags, key, kind, msg):
    """flags: {key: [(kind, message)]} - findings about a file that do not come from its content. The key is
    its path or, for one version of it in a push, (path, object id)."""
    flags.setdefault(key, []).append((kind, msg))


def name_is_odd(path):
    """A name with a backslash or a control character. Git for Windows reads a backslash as a slash, git on
    other systems (and GitHub) as a letter of the name: the two would judge such a name in two ways."""
    return "\\" in path or any(ord(c) < 32 or ord(c) == 127 for c in path)


def printable(text):
    """A name as it may be printed: a control character in it could draw lines of its own."""
    return "".join(c if 32 <= ord(c) != 127 else "?" for c in text)


def read_root_ignore(root, where):
    """where: "" for the index, or a commit id. -> the content of the .gitignore at the top, or None."""
    rc, o, _e = git(["cat-file", "blob", where + ":.gitignore"], root)
    return o if rc == 0 else None


def ignore_shape_problems(data):
    """The .gitignore at the top must keep its build: the first line ignores everything, and a line that
    lets something in names its top folder or file in full. Without that the ignore test proves nothing.
    -> list of messages."""
    probs = []
    lines = data.decode("utf-8-sig", "replace").split("\n")
    lines = [ln[:-1] if ln.endswith("\r") else ln for ln in lines]
    if not lines or lines[0] != "*":
        probs.append("its first line is not the single character * (ignore everything)")
    for n, ln in enumerate(lines, 1):
        if not ln.startswith("!") or ln == "!*/":
            continue
        first = ln[2:].split("/")[0] if ln.startswith("!/") else ""
        if not first or re.search(r"[*?\[\\]", first):
            probs.append("line %d lets files in without naming their top folder or file in full (a line that "
                         "lets something in begins with !/ and a name without wildcards)" % n)
    return probs


_IGNORE_REPO = []                                 # the scratch repository of ignored_paths(), made once per run


def _ignore_env():
    """The environment in which git answers the ignore test: no variable of the hook that runs this script
    (GIT_DIR, GIT_INDEX_FILE ...) and no configuration of the system or of the user."""
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith("GIT_")}
    env["GIT_CONFIG_NOSYSTEM"] = "1"
    if _IGNORE_REPO:
        env["GIT_CONFIG_GLOBAL"] = os.path.join(_IGNORE_REPO[0], "empty")
        env["XDG_CONFIG_HOME"] = _IGNORE_REPO[0]
    return env


def _ignore_repo():
    """-> (folder of a repository of its own, an empty file). The repository is made once, in the temporary
    folder of the system, with git init and without a template; it is deleted when the script ends."""
    if not _IGNORE_REPO:
        base = tempfile.mkdtemp(prefix="repo_guard_ignore_")
        _IGNORE_REPO.append(base)
        atexit.register(lambda: remove_tree(base))
        os.makedirs(os.path.join(base, "w"))
        with open(os.path.join(base, "empty"), "wb"):
            pass
        try:
            p = subprocess.run(["git", "init", "-q", "--template=", "."], cwd=os.path.join(base, "w"),
                               env=_ignore_env(), stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        except OSError:
            raise RuntimeError("git could not be started for the ignore test")
        if p.returncode != 0:
            raise RuntimeError("git could not make the scratch repository of the ignore test")
    return os.path.join(_IGNORE_REPO[0], "w"), os.path.join(_IGNORE_REPO[0], "empty")


def ignored_paths(ignore, paths):
    """-> those of the paths that a .gitignore with the content `ignore`, standing at the top, ignores.

    git answers in a repository of its own that holds nothing but that file (_ignore_repo). So nothing of
    the repository that is checked has a say: not its configuration, not its exclude file, not a
    .gitignore in a folder below, and not the configuration or the exclude file of the user. Upper and
    lower case are told apart (core.ignorecase=false) on every system, as GitHub tells them apart: a line
    !/README.md does not let in readme.MD.

    A name that is odd (name_is_odd) is not given to git: it counts as ignored. A line of .gitignore lets a
    file in by its folders, written with slashes, and Git for Windows would read the backslashes of such a
    name as slashes. If git answers with a path that was not asked for, the test stops: it has then read
    a name in another way than this script."""
    paths = set(paths)
    odd = {p for p in paths if name_is_odd(p)}
    asked = sorted(paths - odd)
    if not asked:
        return odd
    work, empty = _ignore_repo()
    with open(os.path.join(work, ".gitignore"), "wb") as fh:
        fh.write(ignore)
    # "./" in front of every path: a path that begins with a colon is then not read as an option
    data = "".join("./" + p + "\0" for p in asked).encode("utf-8", "surrogateescape")
    try:
        p = subprocess.run(["git", "-c", "core.ignorecase=false", "-c", "core.excludesFile=" + empty, "check-ignore",
                            "--no-index", "-z", "--stdin"], cwd=work, env=_ignore_env(), input=data,
                           stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    except OSError:
        raise RuntimeError("git could not be started for the ignore test")
    if p.returncode not in (0, 1):                    # 0: at least one path is ignored; 1: none is
        raise RuntimeError("git could not make the ignore test")
    got = {x[2:] if x.startswith("./") else x for x in _paths(p.stdout)}
    if got - set(asked):
        raise RuntimeError("the ignore test gave a path that was not asked for")
    return got | odd


def ignore_test(root, where, paths):
    """where: "" for the index, or a commit id; paths: the files that are there.
    -> (those of the paths that the .gitignore at the top of `where` ignores, messages about that file)."""
    name = "the index" if not where else "commit %s" % where[:10]
    ignore = read_root_ignore(root, where)
    if ignore is None:
        return set(), [".gitignore  ignore-file: %s has no .gitignore at its top: nothing says what may enter, "
                       "and the ignore test could not be made" % name]
    probs = [".gitignore  ignore-file: in %s %s" % (name, msg) for msg in ignore_shape_problems(ignore)]
    return ignored_paths(ignore, paths), probs


def index_modes(root):
    """-> {path: mode} of the index. A symbolic link has the mode 120000, the commit of a submodule 160000."""
    rc, o, e = git(["ls-files", "-s", "-z"], root)
    if rc != 0:
        raise RuntimeError("git could not list the index: %s" % e.decode("utf-8", "replace").strip())
    modes = {}
    for rec in o.split(b"\0"):
        if not rec:
            continue
        meta, _, path = rec.partition(b"\t")
        modes[path.decode("utf-8", "surrogateescape")] = meta.split()[0].decode("ascii", "replace")
    return modes


def list_tree(root, rev):
    """-> [(path, object id or None, mode)] of the commit REV; the id is None for an entry that is not a
    file (the commit of a submodule)."""
    rc, o, e = git(["ls-tree", "-r", "-z", rev], root)
    if rc != 0:
        raise RuntimeError("git could not list the files of the commit: %s" % e.decode("utf-8", "replace").strip())
    entries = []
    for rec in o.split(b"\0"):
        if not rec:
            continue
        meta, _, path = rec.partition(b"\t")
        mode, kind, oid = meta.decode("ascii", "replace").split()
        entries.append((path.decode("utf-8", "surrogateescape"), oid if kind == "blob" else None, mode))
    return entries


class GitReader(object):
    """Content of git objects through one git process. A spec is ":<path>" (the file as it is in the index,
    which is what a commit would hold) or the id of a blob."""

    def __init__(self, root):
        self.p = subprocess.Popen(["git", "-C", root, "cat-file", "--batch"], env=git_env(),
                                  stdin=subprocess.PIPE, stdout=subprocess.PIPE)

    def read(self, spec):
        if spec is None or "\n" in spec:
            return None
        self.p.stdin.write((spec + "\n").encode("utf-8", "surrogateescape"))
        self.p.stdin.flush()
        head = self.p.stdout.readline().decode("utf-8", "replace").rstrip("\n")
        # git answers "<object id> <type> <size>" and then the content and a line end - or, when there
        # is no such object, one line that ends with the word missing (no content follows).
        m = re.fullmatch(r"[0-9a-f]{40,64} ([a-z]+) ([0-9]+)", head)
        if not m:
            return None
        size = int(m.group(2))
        data = b""
        while len(data) < size:
            chunk = self.p.stdout.read(size - len(data))
            if not chunk:
                break
            data += chunk
        self.p.stdout.read(1)
        # An object that is not a file (the commit of a submodule) is read to its end all the same: what
        # is left unread would be taken for the answer to the next question.
        return data if m.group(1) == "blob" else None

    def close(self):
        try:
            self.p.stdin.close()
            self.p.wait(timeout=30)
        except Exception:
            pass


class FolderReader(object):
    def __init__(self, root):
        self.root = root

    def read(self, path):
        try:
            with open(os.path.join(self.root, *path.split("/")), "rb") as fh:
                return fh.read()
        except OSError:
            return None

    def close(self):
        pass


def load_private(root, gdirs):
    """gdirs: the git directory of this working folder and the one all worktrees share.
    -> (deny entries, note entries, where). Entries are never printed."""
    cands = []
    if os.environ.get("REPO_GUARD_PRIVATE"):
        cands.append(os.environ["REPO_GUARD_PRIVATE"])
    for gdir in gdirs:
        if gdir:
            cands.append(os.path.join(gdir, PRIVATE_LIST_NAME))
    for path in cands:
        if os.path.isfile(path):
            deny, note = [], []
            with open(path, "r", encoding="utf-8-sig") as fh:
                for ln in fh:
                    ln = ln.strip()
                    if not ln or ln.startswith("#"):
                        continue
                    if ln.lower().startswith("note:"):
                        w = ln[5:].strip()
                        if w:
                            note.append(w)
                    else:
                        deny.append(ln)
            return deny, note, path
    return [], [], None


def lower_for_search(text):
    """The text in lower case, for the tests "is this literal in the file at all". Two letters that the
    patterns match without regard to case and that str.lower() leaves alone are folded by hand."""
    low = text.lower()
    if chr(0x131) in low or chr(0x17f) in low:
        low = low.replace(chr(0x131), "i").replace(chr(0x17f), "s")
    return low


class Words(object):
    """A list of words to search for. A word made of letters, digits, '_' and '-' only is matched where no
    LETTER touches it: digits glued to it do not hide it (name2026, 7name). Anything else is matched as
    it stands. finditer() gives (number of the entry, match)."""

    def __init__(self, words):
        self.items = []
        for i, w in enumerate(words, 1):
            e = re.escape(w)
            if re.fullmatch(r"[A-Za-z0-9_\-]+", w):
                e = r"(?<![A-Za-z])" + e + r"(?![A-Za-z])"
            self.items.append((i, lower_for_search(w), re.compile(e, re.I)))

    def __len__(self):
        return len(self.items)

    def finditer(self, text, low):
        for i, literal, rx in self.items:
            if literal in low:
                for m in rx.finditer(text):
                    yield i, m


def machine_users():
    names = set()
    try:
        names.add(getpass.getuser())
    except Exception:
        pass
    for var in ("USERNAME", "USER", "LOGNAME"):
        if os.environ.get(var):
            names.add(os.environ[var])
    home = os.path.basename(os.path.expanduser("~").rstrip("\\/"))
    if home:
        names.add(home)
    return sorted(n for n in names if len(n) >= 3 and n.lower() not in GENERIC_USERS)


def machine_names():
    """The names of the running machine, as the system gives them: a pasted console line or log line holds
    such a name. A name of fewer than four characters, a generic word and a row of digits are left out."""
    raw = set()
    for var in ("COMPUTERNAME", "HOSTNAME"):
        if os.environ.get(var):
            raw.add(os.environ[var])
    for ask in (socket.gethostname, platform.node):
        try:
            raw.add(ask())
        except Exception:
            pass
    names = set()
    for n in raw:
        n = (n or "").strip()
        for part in (n, n.split(".")[0]):                # the full name, and the name without its domain
            if len(part) >= 4 and part.lower() not in GENERIC_MACHINES and not part.isdigit():
                names.add(part)
    return sorted(names)


def public_logins(root):
    """The owners that the remotes of this repository name on github.com, in lower case. Such a login is
    public with the repository: it is in its address, and GitHub puts it into the no-reply address of every
    commit. So it is let through in the identity of a commit even when the private word list holds it.
    (In the FILES a listed word stays a finding.)"""
    rc, o, _e = git(["config", "--get-regexp", r"^remote\..*\.(push)?url$"], root)
    logins = set()
    if rc == 0:
        for ln in o.decode("utf-8", "replace").splitlines():
            m = re.search(r"github\.com[:/]+([A-Za-z0-9](?:[A-Za-z0-9\-]*[A-Za-z0-9])?)/", ln, re.I)
            if m:
                logins.add(m.group(1).lower())
    return logins


def make_ctx(deny, note, users, strict, machines=(), local_fail=True, logins=()):
    """local_fail: a name of the running machine (a user, the machine) in a file is a finding; when it is
    False such a name is counted and reported as a note. logins: public_logins()."""
    return {"users": Words(users), "machines": Words(machines), "deny": Words(deny), "note": Words(note),
            "notes": {}, "note_files": {}, "strict": strict, "local_fail": local_fail, "local_notes": {},
            "logins": set(logins), "logins_used": 0}


# ---------------------------------------------------------------------------------------------- the seed
# what is taken out of a text before the seed is searched for a second time: digit separators, quotes and
# the plus sign of a join, and the bytes of the no-break spaces and of the typographic apostrophe in UTF-8
SEED_SEPARATORS = b"_,.- \t'\"+`:/|" + bytes([0xC2, 0xA0, 0xE2, 0x80, 0x89, 0xAF, 0x99])
SEED_MIN = 6                 # a line of the seed file shorter than this is not searched for
SEED_MIN_SQUEEZED = 8        # the search without separators is made for values of at least this length
SEED_RUN = 10                # every run of this many digits of a longer seed is searched for as well
_ESCAPED = re.compile(rb"\\u00([0-9A-Fa-f]{2})|\\x([0-9A-Fa-f]{2})")
_UTF16_MARKS = (b"\xff\xfe", b"\xfe\xff")
_UTF32_MARKS = (b"\xff\xfe\x00\x00", b"\x00\x00\xfe\xff")


def seed_needles(raws):
    """raws: [(content of a seed file, True when the file must hold a value)] - the live seed file must, the
    file of retired seeds may be empty. -> {"exact": [...], "lower": [...], "squeezed": [...], "runs": [...]},
    or None when a file cannot be decoded or holds no value long enough to search for although it must.
    Nothing of it is ever printed.

    A seed file is read as the generators read it: the text is decoded first (a byte-order mark and UTF-16
    are understood), and a line that begins with "#" is a comment. A comment is searched for as it stands
    and in no other form. A value is searched for as it stands, as the number it is (int() takes a sign and
    underscores between digits), in every run of eight or more digits it holds, in hexadecimal, in lower
    case, and with separators removed. Of a number longer than SEED_RUN digits every run of SEED_RUN
    digits is searched for too ("runs"): so the value with its first or its last digits cut off is found."""
    exact, lower, squeezed, runs = [], [], [], set()
    for raw, must_hold_value in raws:
        text = decode(raw)
        if text is None:
            return None
        values = 0
        for ln in text.splitlines():
            v = ln.strip()
            if len(v) < SEED_MIN:
                continue
            b = v.encode("utf-8", "replace")
            exact.append(b)
            if v.startswith("#"):
                continue
            values += 1
            forms = [b.lower()]
            numbers = set(re.findall(r"[0-9]{8,}", v))
            try:
                numbers.add("%d" % abs(int(v)))
            except ValueError:
                pass
            for num in sorted(numbers):
                d = num.encode("ascii", "replace")
                if d != b and len(d) >= SEED_MIN:
                    exact.append(d)
                    forms.append(d)
                for i in range(len(d) - SEED_RUN + 1 if len(d) > SEED_RUN else 0):
                    runs.add(d[i:i + SEED_RUN])
                try:
                    h = ("%x" % int(num)).encode("ascii")
                except ValueError:
                    continue
                if len(h) >= 8:
                    forms.append(h)
            for f in forms:
                if f != b:
                    lower.append(f)
                s = f.translate(None, SEED_SEPARATORS)
                if len(s) >= SEED_MIN_SQUEEZED:
                    squeezed.append(s)
        if must_hold_value and not values:
            return None
    return {"exact": exact, "lower": lower, "squeezed": squeezed, "runs": sorted(runs)}


def read_seed(root, common=None, main=None):
    """common: the git directory that all worktrees share; main: the main working folder (both may be None).
    -> (needles, state text, present). needles: a dict of byte strings (never printed); {} when there is no
    seed file; None when a seed file is there and cannot be used. present: the file of the live seed was
    found - in this folder or, when this folder is a linked worktree, in the main working folder."""
    live, where = None, ""
    cands = [(os.path.join(root, *SEED_REL), "seed file read")]
    if main and os.path.normcase(os.path.normpath(main)) != os.path.normcase(os.path.normpath(root)):
        cands.append((os.path.join(main, *SEED_REL),
                      "seed file of the main working folder read (this folder is a linked worktree)"))
    for path, text in cands:
        if os.path.isfile(path):
            live, where = path, text
            break
    retired = os.path.join(common, RETIRED_SEEDS_NAME) if common else None
    if retired is not None and not os.path.isfile(retired):
        retired = None
    if live is None and retired is None:
        return {}, "no seed file in this folder: the search for the seed's value was not made", False
    raws = []
    for path, what in ((live, "the seed file"), (retired, "the file of retired seeds")):
        if path is None:
            continue
        try:
            with open(path, "rb") as fh:
                raws.append((fh.read(), path == live))
        except OSError:
            return None, "%s is there and could not be read" % what, live is not None
    needles = seed_needles(raws)
    if needles is None:
        return None, ("a seed file is there and cannot be used: it cannot be decoded, or it holds no value "
                      "long enough to search for"), live is not None
    if live is None:
        return needles, ("no seed file in this folder: the live seed's value was not searched for. The file of "
                         "retired seeds was read; its values were searched for in every file (not shown)"), False
    state = where + "; its value was searched for in every file and every file name (the value is not shown)"
    if retired is not None:
        state += ". The file of retired seeds was read too"
    return needles, state, True


def seed_hit(data, text, needles):
    """-> (line number, how it was written) of the first place where the seed's value stands, or None."""
    views = [(data, "")]
    if text is not None and (data[:2] in _UTF16_MARKS or data[:4] in _UTF32_MARKS):
        views.append((text.encode("utf-8", "replace"), ", in the decoded text"))
    elif b"\x00" in data:
        views.append((data.replace(b"\x00", b""), ", between zero bytes"))
    for v, how in list(views):
        if b"\\u00" in v or b"\\x" in v:
            w = _ESCAPED.sub(lambda m: bytes([int(m.group(1) or m.group(2), 16)]), v)
            if w != v:
                views.append((w, how + ", written with escapes"))
    for v, how in views:
        for nd in needles["exact"]:
            pos = v.find(nd)
            if pos >= 0:
                return v.count(b"\n", 0, pos) + 1, how
        if needles["lower"]:
            low = v.lower()
            for nd in needles["lower"]:
                pos = low.find(nd)
                if pos >= 0:
                    return low.count(b"\n", 0, pos) + 1, how + ", in another notation"
        if needles["squeezed"]:
            sq = v.translate(None, SEED_SEPARATORS).lower()
            for nd in needles["squeezed"]:
                pos = sq.find(nd)
                if pos >= 0:
                    return sq.count(b"\n", 0, pos) + 1, how + ", with separators between its digits"
    for v, how in views:
        for nd in needles.get("runs", ()):
            pos = v.find(nd)
            if pos >= 0:
                return v.count(b"\n", 0, pos) + 1, how + ", in part: a run of %d of its digits" % SEED_RUN
    return None


# ---------------------------------------------------------------------------------------------- the text
def allowed(kind, path, text, used, line=None):
    """line: a function that gives the line of the match (asked for only by an exception that needs it)."""
    for i, (k, pat, rx, _why, line_rx) in enumerate(ALLOW):
        if k != kind or not fnmatch.fnmatchcase(path, pat):
            continue
        if rx is not None and not re.fullmatch(rx, text, re.I | re.S):
            continue
        if line_rx is not None and (line is None or not re.search(line_rx, line())):
            continue
        used[i] = used.get(i, 0) + 1
        return True
    return False


class Lines(object):
    """Line and column of a position in a text; the table is built when the first position is asked for."""

    def __init__(self, text):
        self.text = text
        self.starts = None

    def at(self, pos):
        if self.starts is None:
            self.starts = [0] + [m.end() for m in re.finditer("\n", self.text)]
        i = bisect.bisect_right(self.starts, pos) - 1
        return i + 1, pos - self.starts[i] + 1

    def line(self, pos):
        a = self.text.rfind("\n", 0, pos) + 1
        b = self.text.find("\n", pos)
        return self.text[a:] if b < 0 else self.text[a:b]


def find_matches(rx, anchor, text, low):
    """The matches of rx in text, as rx.finditer(text) gives them. With an anchor the pattern is tried only
    where a match can begin, which is many times faster on a large file:

      ("literals", words, None)   every match begins with one of the words (in any case), so the pattern
                                  is tried where one of them stands in the lower-cased text;
      ("literals", words, chars)  every match begins with a run of `chars` and then one of the words: the
                                  pattern is tried where the run in front of such a word begins;
      ("literals", words, chars, limit)
                                  the same, and no match has more than `limit` characters in front of
                                  the word: a longer run is not walked to its start (walking every
                                  long run for every word in it would take the square of its length);
      ("pattern", cheap, chars)   every match holds a match of the cheap pattern (it begins with a fixed
                                  character, which the regular-expression engine finds fast), and the
                                  match begins where the run of `chars` in front of that place begins.

    As with finditer, a match that begins inside an earlier match is not looked for."""
    if anchor is None:
        return rx.finditer(text)
    how, what, chars = anchor[:3]
    limit = anchor[3] if len(anchor) > 3 else None
    if how == "literals":
        if len(low) != len(text):                 # a letter whose lower case is two letters: positions differ
            return rx.finditer(text)
        starts = set()
        for word in what:
            p = low.find(word)
            while p >= 0:
                starts.add(p)
                p = low.find(word, p + 1)
        if chars:
            moved = set()
            for p in starts:
                stop = 0 if limit is None else max(0, p - limit)
                while p > stop and text[p - 1] in chars:
                    p -= 1
                if p == 0 or text[p - 1] not in chars:    # the run begins here (else: it is longer than a match)
                    moved.add(p)
            starts = moved
        starts = sorted(starts)
    else:
        starts = []
        for a in what.finditer(text):
            p = a.start()
            while p > 0 and text[p - 1] in chars:
                p -= 1
            if not starts or starts[-1] != p:
                starts.append(p)
    matches = []
    end = -1
    for p in starts:
        if p < end:
            continue
        m = rx.match(text, p)
        if m:
            matches.append(m)
            end = max(m.end(), p + 1)
    return matches


def check_text(path, text, ctx, used):
    """-> list of (line number, column, kind, message), in the order of the lines."""
    found = []
    low = lower_for_search(text)
    lines = Lines(text)
    user_spans = []
    # Several rules of one family can match one place. A place is reported once: tz-offset - the first
    # rule that matches it decides; keyword and live-set - the first rule that reports it.
    spans = {"tz-offset": [], "keyword": [], "live-set": []}
    for kind, what, rx, literals, anchor in RULES:
        if literals is not None and not any(lit in low for lit in literals):
            continue
        family = "keyword" if kind in ("keyword-value", "keyword-short") else kind if kind in spans else None
        for m in find_matches(rx, anchor, text, low):
            t = m.group(0)
            start = m.start()
            groups = m.groupdict()
            if family and any(a < m.end() and start < b for a, b in spans[family]):
                continue
            if kind == "user-path":
                name = m.group("name") or m.group("name2") or m.group("name3") or ""
                user_spans.append(m.span())
                if USER_PLACEHOLDER.match(name):
                    continue
            elif kind == "abs-path":
                if any(a <= start < b for a, b in user_spans):
                    continue
                first = (groups.get("first") or groups.get("first2") or "").strip().lower()
                if first == _US.lower() or first in ABS_FIRST_OK:
                    continue
                if PLACEHOLDER_PATH.match(t):
                    continue
                if len(t) < 5 or abs_path_is_escape(t):
                    continue
            elif kind == "net-path":
                host = (groups.get("host") or groups.get("host2") or "").lower()
                if host in NET_HOST_OK or EMAIL_DOM_OK.search(host):
                    continue
            elif kind == "email":
                if EMAIL_DOM_OK.search(m.group("dom")):
                    continue
                if m.group("local").lower() == "git" and GIT_REMOTE_PATH.match(text, m.end()):
                    continue                              # git@host:owner/repo - the address of a repository
            elif kind == "ipv4":
                if ipv4_is_harmless(m.group("ip")):
                    continue
                before = text[start - 1:start]
                if (before.isalpha() or before == "-") and ipv4_after_a_word_is_harmless(m.group("ip")):
                    continue
            elif kind == "ipv6":
                if groups.get("ip6") is not None:         # the form after a word and a colon
                    t, start = groups["ip6"], m.start("ip6")
                    if len([g for g in t.split(":") if g]) < 4:
                        continue
                if ipv6_is_harmless(t):
                    continue
            elif kind == "tz-offset":
                spans[family].append(m.span())
                t = groups.get("off") or groups.get("offh") or groups.get("off2") or ""
                if tz_is_harmless(t):
                    continue
            elif kind == "tz-name":
                if (groups.get("zone") or "x").strip().lower() in TZ_WORDS_OK:
                    continue                              # "the Standard Time", "Local Standard Time"
            elif kind == "site-domain":
                if m.group("host").lower() == PUBLIC_SITE:
                    continue
            elif kind == "keyword-value":
                t = m.group("val")
            elif kind == "keyword-short":
                keyword = groups.get("kw") or groups.get("kw2") or "password"
                if groups.get("val") is not None or groups.get("val2") is not None:
                    # (a backslash at the end belongs to the closing quote of a string inside a string)
                    t, how = (groups.get("val") or groups.get("val2")).rstrip("\\"), "quoted"
                elif groups.get("xml") is not None:
                    t, how = groups["xml"], "quoted"          # the text of an element is closed in, as by quotes
                elif groups.get("pwbare") is not None:
                    t, how = groups["pwbare"], "password"
                elif groups.get("property") is not None:
                    t, how = groups["property"], "property"
                else:
                    t, how = groups["bare"], "bare"
                if groups.get("default") is not None:
                    how = "pair"                              # ("name", "value"): see keyword_value_is_harmless()
                if groups.get("tail") is not None and keyword_name_is_harmless(keyword, groups["tail"]):
                    continue
                if how == "bare" and (groups.get("kw2") or "").lower() == "pass" and VERDICT_VALUE.fullmatch(t):
                    before = text[m.start("kw2") - 1:m.start("kw2")]
                    if not (before.isalnum() or before in ("_", "-", ".", "$")):
                        continue                          # "PASS: test_x" - the verdict of a test, not a password
                if keyword_value_is_harmless(keyword, t, how):
                    continue
            elif kind == "url-credentials":
                t = m.group("pw")
                if t is None:
                    # no password: a long name that mixes letters and digits is a token used as the user name
                    t = m.group("user")
                    if len(t) < 16 or not (re.search(r"[A-Za-z]", t) and re.search(r"[0-9]", t)):
                        continue
                if PLACEHOLDER_VALUE.match(t):
                    continue
            if family and kind != "tz-offset":
                spans[family].append(m.span())
            if allowed(kind, path, t, used, lambda m=m: lines.line(m.start())):
                continue
            shown = "" if kind in SECRET_KINDS else " [%s]" % mask(t)
            n, col = lines.at(start)
            found.append((n, col, kind, what + shown))
    # the names of the running machine: its users and the machine itself. Where a commit can be made from
    # they are findings; in a plain run in a clone they are counted and reported as one note (run()).
    for kind, words, what in (("user-name", ctx["users"], "a user name of this machine"),
                              ("machine-name", ctx["machines"], "the name of this machine")):
        for _i, m in words.finditer(text, low):
            if allowed(kind, path, m.group(0), used):
                continue
            if ctx["local_fail"]:
                n, col = lines.at(m.start())
                found.append((n, col, kind, what))
            else:
                count = ctx["local_notes"].setdefault(kind, [0, set()])
                count[0] += 1
                count[1].add(path)
    for i, m in ctx["deny"].finditer(text, low):
        n, col = lines.at(m.start())
        found.append((n, col, "private-word", "entry %d of the private word list" % i))
    for i, m in ctx["note"].finditer(text, low):
        ctx["notes"][i] = ctx["notes"].get(i, 0) + 1
        ctx["note_files"].setdefault(i, set()).add(path)
        if ctx["strict"]:
            n, col = lines.at(m.start())
            found.append((n, col, "private-note", "note entry %d of the private word list (--strict)" % i))
    found.sort(key=lambda f: (f[0], f[1]))
    return found


def decode(data):
    """-> the text of a file, or None when it is not a text file. A zero byte ANYWHERE in the content makes
    it binary (unless a byte-order mark says UTF-16 or UTF-32): so binary data behind a long head of text -
    an archive behind a page of comments - is not read as text and passed."""
    if data[:4] in _UTF32_MARKS:
        try:
            return data.decode("utf-32")
        except UnicodeDecodeError:
            return None
    if data[:2] in _UTF16_MARKS:
        try:
            return data.decode("utf-16")
        except UnicodeDecodeError:
            return None
    if b"\x00" in data:
        return None
    try:
        return data.decode("utf-8-sig")
    except UnicodeDecodeError:
        return data.decode("latin-1")


def check_file(path, data, ctx, used, needles, flagged=()):
    """Every finding of one file -> list of (line number, column, kind, message).
    flagged: [(kind, message)] - what the ignore test and the mode of the entry say about it (or nothing)."""
    probs = []
    why = never_reason(path)
    if why:
        probs.append((0, 0, "never-list", why))
    for kind, msg in flagged:
        probs.append((0, 0, kind, msg))
    if name_is_odd(path):
        probs.append((0, 0, "odd-name", "the name holds a backslash or a control character. Git for Windows and "
                      "git on other systems read such a name in two ways, so no line of .gitignore can be said "
                      "to let it in"))
    # the NAME of the file is published as well: the same rules, the listed words and the seed
    for _n, _col, kind, msg in check_text(path, path, ctx, used):
        probs.append((0, 0, kind, IN_THE_NAME + msg))
    if needles and seed_hit(path.encode("utf-8", "surrogateescape"), path, needles):
        probs.append((0, 0, "live-seed", IN_THE_NAME + "the value of the live seed (not shown)"))
    if data is None:
        probs.append((0, 0, "unreadable", "the content could not be read (or the entry is not a file)"))
        return probs
    if len(data) > GITHUB_HARD_LIMIT:
        probs.append((0, 0, "too-large", "%d bytes: GitHub refuses files of 100 MB" % len(data)))
    text = decode(data)
    if needles:
        hit = seed_hit(data, text, needles)
        if hit:
            probs.append((hit[0], 0, "live-seed", "the value of the live seed%s (not shown)" % hit[1]))
    if text is None:
        if not allowed("binary", path, "", used):
            probs.append((0, 0, "binary", "not a text file: its content cannot be checked"))
    else:
        probs.extend(check_text(path, text, ctx, used))
    return probs


def report(shown, probs, limit):
    for n, col, kind, msg in probs[:limit]:
        loc = shown if not n else ("%s:%d" % (shown, n) + (":%d" % col if col else ""))
        out("FAIL  %s  %s: %s" % (loc, kind, msg))
    if len(probs) > limit:
        out("FAIL  %s  ... and %d more in this file" % (shown, len(probs) - limit))


def requirement_problems(opts, needles, seed_state, seed_present, private_found):
    """The findings that belong to no file. A seed file that is there and cannot be used is always one.
    With --require-seed a seed file that is not there is one; with --require-private a private word list
    that is not there is one. -> list of messages."""
    probs = []
    if needles is None:
        probs.append("%s: %s" % ("/".join(SEED_REL), seed_state))
    elif opts["require_seed"] and not seed_present:
        probs.append("%s: --require-seed was given and the seed file is not here: the search for the seed's value "
                     "could not be made" % "/".join(SEED_REL))
    if opts["require_private"] and not private_found:
        probs.append("%s: --require-private was given and the private word list is not here: listed names could "
                     "not be searched for" % PRIVATE_LIST_NAME)
    return probs


def run(root, items, reader, opts, flags=None, commits=None, refs=(), extra=(), let_in=None):
    """items: [(name that is printed, repository path, what the reader is asked for)].
    flags: {path: [(kind, message)]} - the findings of the ignore test and of the modes of the entries; a key
    may also be (path, what the reader is asked for), for a finding about one version of a file.
    commits: for --pre-push, the commits whose identity and message are checked as well.
    refs: for --pre-push, the names of the branches and tags that are pushed.
    extra: findings that belong to no file of the list (ignore_test).
    let_in: for --pre-push, {path: commit} - files that came in through a line of an earlier .gitignore
    and that the end of the branch no longer has (ignore_test_push): each is printed as a note."""
    gdir = git_dir(root)
    common = git_common_dir(root)
    deny, note, where = load_private(root, [gdir] if common in (None, gdir) else [gdir, common])
    users = machine_users()
    machines = machine_names()
    needles, seed_state, seed_present = read_seed(root, common, main_worktree(root))
    # A name of the running machine is a finding where a commit can be made from: when the staged files or
    # a push are checked, and on the workstation (the seed file or the private word list is there). In a
    # plain run in a clone it is a note: there the reader's own account name may be an ordinary word of the
    # files, and the reader commits nothing.
    local_fail = bool(opts.get("names_fail") or opts["strict"] or where or seed_present)
    ctx = make_ctx(deny, note, users, opts["strict"], machines, local_fail,
                   public_logins(root) if commits is not None else ())
    out("repo_guard: %d file(s) to check" % len(items))
    out("repo_guard: %s" % seed_state)
    if where:
        out("repo_guard: private word list read (%d entries that fail, %d that are only counted)"
            % (len(deny), len(note)))
    else:
        out("repo_guard: no private word list here (%s in the git directory): listed names were not searched for"
            % PRIVATE_LIST_NAME)
    out("repo_guard: names of this machine searched for: %d user name(s), %d machine name(s)%s"
        % (len(users), len(machines), "" if local_fail else
           " - counted, not a failure: no seed file and no private word list here, so this is not the "
           "workstation that commits (a failure with --staged, --pre-push and --strict)"))
    failures = 0
    files_failed = 0
    total = 0
    used = {}
    hidden = set()                                # the paths whose names are findings and are not printed
    for msg in requirement_problems(opts, needles, seed_state, seed_present, bool(where)) + list(extra):
        out("FAIL  %s" % msg)
        failures += 1
    for number, (shown, path, spec) in enumerate(items, 1):
        data = reader.read(spec)
        if data is not None:
            total += len(data)
        probs = check_file(path, data, ctx, used, needles,
                           list(flags.get(path, ())) + list(flags.get((path, spec), ())) if flags else ())
        if probs:
            files_failed += 1
            failures += len(probs)
            if any(msg.startswith(IN_THE_NAME) for _n, _col, _kind, msg in probs):
                # the name itself is a finding - it holds the seed, a listed word, an address, a secret:
                # it is not printed
                shown = "file number %d of the %d that were checked (its name is not shown)" % (number, len(items))
                hidden.add(path)
            report(printable(shown), probs, opts["max"])
    reader.close()
    for c in commits or ():
        probs = commit_problems(c, ctx, used, needles)
        if probs:
            files_failed += 1
            failures += len(probs)
            for msg in probs:
                out("FAIL  %s %s  %s" % (c["what"], c["id"][:10], msg))
    for n_ref, ref in enumerate(refs, 1):
        # the name of a branch or tag is published too. It is not printed: it may be the finding.
        probs = ["%s: %s" % (kind, msg) for _n, _col, kind, msg in check_text(REF_NAME, ref, ctx, used)]
        if needles and seed_hit(ref.encode("utf-8", "replace"), ref, needles):
            probs.append("live-seed: the value of the live seed (not shown)")
        if probs:
            files_failed += 1
            failures += len(probs)
            for msg in probs:
                out("FAIL  the name of pushed branch or tag number %d  %s" % (n_ref, msg))
    for i, (k, pat, rx, why, _line_rx) in enumerate(ALLOW):
        n = used.get(i, 0)
        if opts["show_allowed"] and n:
            out("allowed %5d x  %-16s %-40s %s" % (n, k, pat, why))
        if not n and opts["whole"] and (pat != COMMIT_MESSAGE or commits is not None):
            out("note: exception %d (%s, %s) matched nothing - remove it if the reason is gone" % (i + 1, k, pat))
    for idx in sorted(ctx["notes"]):
        out("note: note entry %d of the private word list: %d place(s) in %d file(s)"
            % (idx, ctx["notes"][idx], len(ctx["note_files"][idx])))
    for kind, what in (("user-name", "a user name of this machine"), ("machine-name", "the name of this machine")):
        if kind in ctx["local_notes"]:
            places, files = ctx["local_notes"][kind]
            out("note: %s stands in %d place(s) of %d file(s) (the name is not shown). That is no failure in "
                "this run; it is one when a commit or a push is checked (--staged, --pre-push)"
                % (what, places, len(files)))
    if ctx["logins_used"]:
        out("note: the login that a remote of this repository names on github.com was let through %d time(s) in "
            "the name or the address of a commit: it is public with the repository" % ctx["logins_used"])
    if opts.get("ignore_changed"):
        out("note: the .gitignore at the top is changed by what was checked here. That file decides what may enter: "
            "read its diff, line by line")
    for path in sorted(let_in or ()):
        out("note: %s came in through a line of the .gitignore of commit %s, and the end of the branch has neither "
            "the file nor the line. The file stays in the history that is pushed, and the diff of .gitignore over "
            "the whole push does not show its line: look at that commit"
            % ("a file whose name is not shown" if path in hidden else printable(path), let_in[path][:10]))
    out("repo_guard: %d file(s), %d bytes checked; %d exception(s) used %d time(s)"
        % (len(items), total, len([i for i in used if used[i]]), sum(used.values())))
    if commits is not None:
        out("repo_guard: %d commit(s) and annotated tag(s) checked (author, committer or tagger, dates, message)"
            % len(commits))
    if failures:
        out("repo_guard: FAILED - %d finding(s) in %d place(s). Nothing may be committed or pushed until they are gone"
            % (failures, files_failed))
        out("            (take the file out of the commit, or change the line; an exception needs a reason in ALLOW).")
        return 1
    out("repo_guard: OK")
    return 0


# ------------------------------------------------------------------------------- the commit itself
_IDENT = re.compile(r"^(?P<name>.*?) ?<(?P<mail>[^<>]*)> (?P<when>\d+) (?P<off>[+\-]\d{4})$")


IDENTITY_NAME = "(name in a commit)"            # the "path" under which the name of an author is checked
NO_WORDS = make_ctx([], [], [], False)          # the content rules alone, without any list of words
# The whole address must be a no-reply address of GitHub: <id>+<login>, or the login alone, and nothing
# else in front of the @. A login is made of letters, digits and single hyphens; a bot's ends in [bot].
_NOREPLY_ADDRESS = re.compile(r"(?:[0-9]+\+)?[A-Za-z0-9](?:[A-Za-z0-9\-]*[A-Za-z0-9])?(?:\[bot\])?"
                              + re.escape(NOREPLY_SUFFIX), re.I)


def identity_problems(role, ident, ctx=None, needles=None):
    """`ident`: a line as `git var GIT_AUTHOR_IDENT` prints it, or as a commit stores it:
    "Name <address> seconds offset". -> list of messages. No address and no offset is put into a message.
    The name and the part of the address in front of the @ are searched for the listed words, the names of
    this machine and the seed. A login in ctx["logins"] is let through in both (public_logins())."""
    m = _IDENT.match(ident.strip())
    if not m:
        return ["the %s cannot be read from what git gives - the check could not be made" % role]
    probs = []
    mail = m.group("mail")
    if not _NOREPLY_ADDRESS.fullmatch(mail):
        probs.append("the e-mail address of the %s is not a GitHub no-reply address - <id>+<login>%s and nothing "
                     "else (the address is not shown)" % (role, NOREPLY_SUFFIX))
    if m.group("off") not in ("+0000", "-0000"):
        probs.append("the date of the %s carries a time-zone offset other than +0000 (the offset is not shown)" % role)
    # the name is free text: the rules for lines are tried on it (an address, a path, a key ...)
    for kind in sorted({k for _n, _c, k, _m in check_text(IDENTITY_NAME, m.group("name"), NO_WORDS, {})}):
        probs.append("the name of the %s holds a finding of the kind %s" % (role, kind))
    for part, text in (("name", m.group("name")), ("e-mail address", mail.rsplit("@", 1)[0])):
        if ctx is not None:
            low = lower_for_search(text)
            public = []                                   # where a public login stands in the text
            if len(low) == len(text):
                for login in ctx["logins"]:
                    p = low.find(login)
                    while p >= 0:
                        public.append((p, p + len(login)))
                        p = low.find(login, p + 1)
            for words, what in ((ctx["deny"], "a word of the private word list"),
                                (ctx["users"], "a user name of this machine"),
                                (ctx["machines"], "the name of this machine")):
                hits = [hit.span() for _i, hit in words.finditer(text, low)]
                let_through = [h for h in hits if any(a <= h[0] and h[1] <= b for a, b in public)]
                ctx["logins_used"] += len(let_through)
                if len(hits) > len(let_through):
                    probs.append("the %s of the %s holds %s" % (part, role, what))
        if needles and seed_hit(text.encode("utf-8", "replace"), text, needles):
            probs.append("the %s of the %s holds the value of the live seed (not shown)" % (part, role))
    return probs


IDENTITY_HELP = """            The address:  git config user.email "<id>+<login>%s"
                          (GitHub shows it under Settings - Emails - "Keep my email addresses private")
            The offset:   make the commit with the time zone set to UTC -
                          Git Bash:    TZ=UTC git commit ...
                          PowerShell:  $env:TZ = "UTC"; git commit ...
                          A hook cannot do this for you: the zone is taken from the environment of the git
                          command itself, before any hook runs.""" % NOREPLY_SUFFIX


def commit_identity(root):
    """The commit that would be made now, in this environment."""
    common = git_common_dir(root)
    deny, note, _where = load_private(root, [git_dir(root), common])
    ctx = make_ctx(deny, note, machine_users(), False, machine_names(), True, public_logins(root))
    needles, seed_state, _present = read_seed(root, common, main_worktree(root))
    probs = []
    if needles is None:
        probs.append("%s: %s" % ("/".join(SEED_REL), seed_state))
    for role, var in (("author", "GIT_AUTHOR_IDENT"), ("committer", "GIT_COMMITTER_IDENT")):
        rc, o, _e = git(["var", var], root)
        if rc != 0:
            probs.append("git knows no %s for a commit here (git var %s failed): set user.name and user.email"
                         % (role, var))
            continue
        probs.extend(identity_problems(role, o.decode("utf-8", "replace"), ctx, needles))
    for msg in probs:
        out("FAIL  commit identity: %s" % msg)
    if probs:
        out("repo_guard: FAILED - a commit made now would carry a private name or address, or the time zone of "
            "this machine.")
        out(IDENTITY_HELP)
        return 1
    out("repo_guard: commit identity OK (author and committer: a GitHub no-reply address and nothing else in it; "
        "both dates with offset +0000; no listed word, no name of this machine and no seed in name or address)")
    if ctx["logins_used"]:
        out("note: the login that a remote of this repository names on github.com was let through %d time(s) in "
            "the name or the address: it is public with the repository" % ctx["logins_used"])
    return 0


def read_commits(root, revs):
    """-> [{"id", "author", "committer", "message"}] for the commit ids in revs."""
    commits = []
    if not revs:
        return commits
    fmt = "%H%x00%an <%ae> %ad%x00%cn <%ce> %cd%x00%B%x00%x01"
    rc, o, e = git(["log", "--no-walk=unsorted", "--date=raw", "--format=" + fmt, "--stdin"], root,
                   data=("\n".join(revs) + "\n").encode("ascii"))
    if rc != 0:
        raise RuntimeError("git could not read the commits: %s" % e.decode("utf-8", "replace").strip())
    for rec in o.decode("utf-8", "replace").split("\x01"):
        rec = rec.strip("\n")
        if not rec:
            continue
        parts = rec.split("\x00")
        if len(parts) < 4:
            raise RuntimeError("git gave a commit in a form that cannot be read")
        commits.append({"id": parts[0], "what": "commit", "idents": [("author", parts[1]), ("committer", parts[2])],
                        "message": parts[3]})
    return commits


def read_tag(root, oid):
    """An annotated tag is an object of its own: it carries the name, the address and the date of the one
    who made it, and a message. -> a record like those of read_commits()."""
    rc, o, e = git(["cat-file", "tag", oid], root)
    if rc != 0:
        raise RuntimeError("git could not read a tag: %s" % e.decode("utf-8", "replace").strip())
    head, _, message = o.decode("utf-8", "replace").partition("\n\n")
    tagger = [ln[len("tagger "):] for ln in head.split("\n") if ln.startswith("tagger ")]
    return {"id": oid, "what": "tag", "idents": [("tagger", tagger[0] if tagger else "")], "message": message}


def commit_problems(c, ctx, used, needles=None):
    probs = []
    for role, ident in c["idents"]:
        probs.extend(identity_problems(role, ident, ctx, needles))
    for n, col, kind, msg in check_text(COMMIT_MESSAGE, c["message"], ctx, used):
        probs.append("message, line %d: %s: %s" % (n, kind, msg))
    if needles:
        hit = seed_hit(c["message"].encode("utf-8", "replace"), c["message"], needles)
        if hit:
            probs.append("message, line %d: live-seed: the value of the live seed%s (not shown)" % hit)
    return probs


def tag_chain(root, oid):
    """An annotated tag can name another annotated tag. -> the ids of the tags from `oid` inwards, the outer
    one first; an empty list when `oid` is no annotated tag. Each of them is sent by a push of the outer one."""
    chain = []
    while True:
        rc, o, _e = git(["cat-file", "-t", oid], root)
        if rc != 0 or o.decode("ascii", "replace").strip() != "tag":
            return chain
        if oid in chain or len(chain) >= 50:
            raise RuntimeError("a chain of tags that cannot be followed to its end")
        chain.append(oid)
        rc, o, _e = git(["cat-file", "tag", oid], root)
        m = re.match(rb"object ([0-9a-f]{40,64})\n", o) if rc == 0 else None
        if not m:
            raise RuntimeError("git could not read a tag")
        oid = m.group(1).decode("ascii")


def commit_changes(root, commits):
    """-> {commit id: [(path, mode, object id)]}: every entry that the commit adds or changes against its
    parent - against EACH of its parents for a merge, and everything it holds for a commit without a parent.
    Renames are not followed: a renamed or copied file is an added one. So every name that a commit brings
    is listed, whatever the age of the content under it."""
    changes = {c: [] for c in commits}
    if not commits:
        return changes
    rc, o, e = git(["diff-tree", "--stdin", "-r", "-m", "--root", "--raw", "--no-abbrev", "--no-renames", "-z",
                    "--diff-filter=ACMT"], root, data=("\n".join(commits) + "\n").encode("ascii"))
    if rc != 0:
        raise RuntimeError("git could not list what the commits change: %s" % e.decode("utf-8", "replace").strip())
    # git prints, separated by zero bytes: the id of a commit; then for each entry a record
    # ":<old mode> <new mode> <old id> <new id> <letter>" and, as the next piece, its path
    tokens = o.split(b"\0")
    cur, i = None, 0
    while i < len(tokens):
        tok = tokens[i]
        i += 1
        if not tok.strip():
            continue
        if tok.startswith(b":"):
            meta = tok.decode("ascii", "replace").split()
            if cur is None or i >= len(tokens) or len(meta) != 5:
                raise RuntimeError("git gave the changes of the commits in a form that cannot be read")
            changes[cur].append((tokens[i].decode("utf-8", "surrogateescape"), meta[1], meta[3]))
            i += 1
        else:
            m = re.match(rb"\s*([0-9a-f]{40,64})(?![0-9a-f])", tok)
            cur = m.group(1).decode("ascii") if m else None
            if cur not in changes:
                raise RuntimeError("git gave the changes of the commits in a form that cannot be read")
    return changes


def root_ignore_ids(root, commits):
    """-> {commit id: the object id of the .gitignore file at its top, or None when it has none}."""
    if not commits:
        return {}
    rc, o, e = git(["cat-file", "--batch-check=%(objectname) %(objecttype)"], root,
                   data="".join(c + ":.gitignore\n" for c in commits).encode("ascii"))
    lines = o.decode("utf-8", "replace").splitlines()
    if rc != 0 or len(lines) != len(commits):
        raise RuntimeError("git could not name the .gitignore of each commit")
    ids = {}
    for cid, ln in zip(commits, lines):
        parts = ln.split()
        ids[cid] = parts[0] if len(parts) == 2 and parts[1] == "blob" else None
    return ids


def pre_push_plan(root, lines, remote):
    """The lines git gives the hook pre-push ("<local ref> <local id> <remote ref> <remote id>") ->
    {"tips": the commits at the ends of the pushed branches and tags,
     "new": every commit that is new to the remote, oldest first,
     "sent": {tip: the new commits that are pushed with it},
     "tags": the annotated tags that are pushed (a tag of a tag: each of the chain),
     "refs": the names the branches and tags get on the remote}."""
    plan = {"tips": [], "new": [], "sent": {}, "tags": [], "refs": []}
    for ln in lines:
        parts = ln.split()
        if len(parts) != 4:
            continue
        _lref, lid, rref, rid = parts
        if set(lid) == {"0"}:
            continue                                  # a branch is deleted: nothing is sent
        if rref not in plan["refs"]:
            plan["refs"].append(rref)
        for tag in tag_chain(root, lid):
            if tag not in plan["tags"]:
                plan["tags"].append(tag)
        rc, o, _e = git(["rev-parse", "--verify", "--quiet", lid + "^{commit}"], root)
        if rc != 0:
            raise RuntimeError("what is pushed is not a commit that can be read")
        lid = o.decode("ascii", "replace").strip()
        if lid not in plan["tips"]:
            plan["tips"].append(lid)
        args = None
        if set(rid) != {"0"}:
            rc, _o, _e = git(["cat-file", "-e", rid + "^{commit}"], root)
            if rc == 0:
                args = ["rev-list", "--reverse", lid, "^" + rid]
        if args is None:                              # a new branch, or the remote end is not known here
            args = ["rev-list", "--reverse", lid, "--not"] + (["--remotes=" + remote] if remote else [])
            if not remote:
                args = ["rev-list", "--reverse", lid]
        rc, o, e = git(args, root)
        if rc != 0:
            raise RuntimeError("git could not list the commits that are pushed: %s" % e.decode("utf-8", "replace").strip())
        sent = plan["sent"].setdefault(lid, [])
        for cid in o.decode("ascii", "replace").split():
            if cid not in sent:
                sent.append(cid)
            if cid not in plan["new"]:
                plan["new"].append(cid)
    return plan


def pre_push_items(root, plan, changes):
    """What a push is checked for, each content once under each of its names: every file at the end of
    each pushed branch or tag - the state that is published, whatever its age - and every entry that a new
    commit adds or changes (changes: commit_changes). A file that a later commit of the push took out again
    is among them, and so is a copy of an old file under a new name: the name is checked as well as the
    content.
    -> ([(name that is printed, path, blob id)], {tip: the paths it holds}, the (path, object id) pairs of
    the entries that are symbolic links)."""
    items, seen, trees, links = [], set(), {}, set()
    first = plan["tips"][0] if plan["tips"] else None
    for cid in plan["tips"]:
        trees[cid] = set()
        for path, oid, mode in list_tree(root, cid):
            trees[cid].add(path)
            if mode == LINK_MODE:
                links.add((path, oid))
            if (path, oid) not in seen:
                seen.add((path, oid))
                items.append((path if cid == first else "%s (commit %s)" % (path, cid[:10]), path, oid))
    for cid in plan["new"]:
        for path, mode, oid in changes[cid]:
            if mode == LINK_MODE:
                links.add((path, oid))
            if mode == SUBMODULE_MODE:
                oid = None                            # the commit of a submodule: not a file
            if (path, oid) not in seen:
                seen.add((path, oid))
                items.append(("%s (as it is in commit %s of this push, which is not its last)" % (path, cid[:10]),
                              path, oid))
    return items, trees, links


def ignore_test_push(root, plan, changes, trees):
    """The ignore test of a push. -> (the paths that came in past a .gitignore, messages about .gitignore
    files, {path: commit} for the paths that are only noted).

    The end of each pushed branch: every file it holds is judged by its own .gitignore, as in ignore_test().

    The commits before the end: every commit that is new to the remote is asked for its own .gitignore.
    One that has none, or one of the wrong build, is a finding - and such a file excuses nothing. Then every
    path that a new commit adds or changes and that the end of the branch no longer holds is judged as the
    hook pre-commit would have judged it when that commit was made: by the .gitignore of THAT commit. EVERY
    commit that added or changed the path must have let it in through a line of its own .gitignore of the
    right build; if one did not, the path is a finding (it came in by force, in a commit that met no hook).
    A later version of .gitignore cannot excuse it, and neither can the one at the end.

    A path that every such commit let in, and that the .gitignore of the end ignores, came in through a
    line and went out again with its line. That is no finding. But the file stays in the history that is
    pushed, and the diff of .gitignore over the whole push does not show its line. So it is given back to be
    printed as a note."""
    forced, probs, let_in = set(), [], {}
    ids = root_ignore_ids(root, plan["new"])
    usable = {}                                       # id of a .gitignore -> its content, or None: excuses nothing
    answers = {}                                      # (id of a .gitignore, path) -> True when it ignores the path
    ends = {}
    for tip in plan["tips"]:
        ignore = read_root_ignore(root, tip)
        ends[tip] = ignore
        got, said = ignore_test(root, tip, trees[tip])
        forced |= got
        probs.extend(said)
        if tip in ids:
            usable[ids[tip]] = None if (ignore is None or said) else ignore
    for cid in plan["new"]:
        oid = ids[cid]
        if oid in usable:
            continue
        if oid is None:
            probs.append(".gitignore  ignore-file: commit %s of this push has no .gitignore at its top: nothing said "
                         "what may enter that commit" % cid[:10])
            usable[oid] = None
            continue
        rc, o, _e = git(["cat-file", "blob", oid], root)
        if rc != 0:
            raise RuntimeError("git could not read the .gitignore of a commit")
        shape = ignore_shape_problems(o)
        for msg in shape:
            probs.append(".gitignore  ignore-file: commit %s of this push, which is not its last, holds a .gitignore "
                         "of the wrong build: %s. Such a file excuses nothing that came in with it" % (cid[:10], msg))
        usable[oid] = None if shape else o
    for tip in plan["tips"]:
        earlier = {}                                  # path -> the commits that add or change it
        for cid in plan["sent"].get(tip, ()):
            for path, _mode, _oid in changes[cid]:
                if path not in trees[tip]:
                    earlier.setdefault(path, []).append(cid)
        if not earlier:
            continue
        ask = {}                                      # id of a .gitignore -> the paths it is asked about
        for path, cids in earlier.items():
            for cid in cids:
                if usable[ids[cid]] is not None and (ids[cid], path) not in answers:
                    ask.setdefault(ids[cid], set()).add(path)
        for oid, paths in ask.items():
            ignored = ignored_paths(usable[oid], paths)
            for path in paths:
                answers[(oid, path)] = path in ignored
        by_force = {path for path, cids in earlier.items()
                    if any(usable[ids[cid]] is None or answers[(ids[cid], path)] for cid in cids)}
        forced |= by_force
        rest = set(earlier) - by_force
        if rest:
            for path in (rest if ends[tip] is None else ignored_paths(ends[tip], rest)):
                let_in.setdefault(path, earlier[path][0])
    return forced, probs, {p: c for p, c in let_in.items() if p not in forced}


def pre_push(root, lines, remote, opts):
    """The whole check of the hook pre-push. lines: what git gives the hook on standard input."""
    plan = pre_push_plan(root, lines, remote)
    if not plan["tips"]:
        out("repo_guard: nothing is sent by this push (no branch, or only deletions) - nothing to check")
        return 0
    out("repo_guard: this push sends %d branch or tag end(s), %d commit(s) that are new to the remote "
        "and %d annotated tag(s)" % (len(plan["tips"]), len(plan["new"]), len(plan["tags"])))
    changes = commit_changes(root, plan["new"])
    items, trees, links = pre_push_items(root, plan, changes)
    forced, extra, let_in = ignore_test_push(root, plan, changes, trees)
    flags = {}
    for path in sorted(forced):
        flag(flags, path, "ignored-file", IGNORED_MSG)
    for key in sorted(links):
        flag(flags, key, "link", LINK_MSG)
    changed = any(path == ".gitignore" for cid in plan["new"] for path, _mode, _oid in changes[cid])
    return run(root, items, GitReader(root), dict(opts, names_fail=True, ignore_changed=changed), flags=flags,
               extra=extra, let_in=let_in, refs=plan["refs"],
               commits=read_commits(root, plan["new"]) + [read_tag(root, t) for t in plan["tags"]])


def tree_flags(root, where, entries):
    """entries: [(path, mode)] of the index (where: "") or of a commit (where: its id).
    -> (flags for run(), messages about the .gitignore): the ignore test, and the entries that are links."""
    flags = {}
    forced, extra = ignore_test(root, where, [p for p, _mode in entries])
    for path in sorted(forced):
        flag(flags, path, "ignored-file", IGNORED_MSG)
    for path, mode in entries:
        if mode == LINK_MODE:
            flag(flags, path, "link", LINK_MSG)
    return flags, extra


def check_rev(root, rev, opts):
    """Every file of one commit, read from the commit."""
    rc, o, _ = git(["rev-parse", "--verify", "--quiet", rev + "^{commit}"], root)
    if rc != 0:
        out("repo_guard: %s names no commit here - nothing was checked" % printable(rev))
        return 2
    cid = o.decode("ascii", "replace").strip()
    out("repo_guard: the files of commit %s" % cid[:10])
    entries = list_tree(root, cid)
    flags, extra = tree_flags(root, cid, [(p, mode) for p, _oid, mode in entries])
    return run(root, [(p, p, oid) for p, oid, _mode in entries], GitReader(root), opts, flags=flags, extra=extra)


def check_index(root, staged_only, opts):
    """Every file of the index, or only what the next commit adds or changes. The ignore test is made by the
    .gitignore that is in the index: that is the one the commit will hold."""
    paths = list_index(root, staged_only)
    modes = index_modes(root)
    flags, extra = tree_flags(root, "", [(p, modes.get(p, "")) for p in paths])
    opts = dict(opts, whole=not staged_only, names_fail=staged_only,
                ignore_changed=staged_only and ".gitignore" in paths)
    return run(root, [(p, p, ":" + p) for p in paths], GitReader(root), opts, flags=flags, extra=extra)


# ---------------------------------------------------------------------------------------------- self-test
def remove_tree(path):
    """Delete a scratch folder. Git writes its objects read-only; on Windows such a file must be made
    writable before it can be deleted."""
    def retry(func, p, _exc):
        try:
            os.chmod(p, 0o700)
            func(p)
        except OSError:
            pass
    if sys.version_info >= (3, 12):
        shutil.rmtree(path, onexc=retry)
    else:
        shutil.rmtree(path, onerror=retry)


def held_lines_of_gitignore(path):
    """The "#HELD !/<pattern>" lines of a .gitignore -> a sample path for each ("*" becomes a letter)."""
    samples = []
    with open(path, "r", encoding="utf-8-sig") as fh:
        for ln in fh:
            m = re.match(r"#HELD\s+!/(\S+)\s*$", ln)
            if m:
                samples.append(m.group(1).replace("**", "x").replace("*", "x"))
    return samples


def self_test():
    """Every rule must fire on a made-up line and stay silent on a harmless one, and every bypass that the
    external audit of 2026-12-09 reproduced (section 4, A and B) must be closed. The made-up lines are put
    together here, at run time, so that this file holds none of them."""
    bs = "\\"
    q = '"'
    state = {"ok": True, "cases": 0}

    def expect(cond, msg):
        state["cases"] += 1
        if not cond:
            state["ok"] = False
            out("self-test FAIL: %s" % msg)

    ctx = make_ctx(["zzprivate"], ["zznote"], [], False)
    tried = []                                    # every made-up line, for the comparison of the anchors at the end

    def kinds(line, path="made/up.txt"):
        tried.append(line)
        return {k for _, _, k, _ in check_text(path, line, ctx, {})}

    made_up_mail = "first.last" + "@" + "mailhost" + ".com"
    fingerprint = "live-" + "a7dfe984" + "b2b6"
    bad = {
        "user-path": "x = " + "C:" + bs + _US + bs + "jdoe7" + bs + "bench",
        "abs-path": "dir " + "D:" + bs + "projects" + bs + "private" + bs + "thing",
        "email": "write to " + made_up_mail,
        "token": "h" + "f_" + "A" * 20,
        "keyword-value": "api_key" + " = " + "Z9" * 14,
        "ipv4": "host " + ".".join(["192", "168", "7", "21"]),
        "uuid": "id " + "-".join(["0a1b2c3d", "1111", "2222", "3333", "0a1b2c3d4e5f"]),
        "agent-path": "AppData" + bs + "Local" + bs + "Temp" + bs + "cl" + "aude" + bs + "x",
        "site-domain": "see " + "other." + SITE_PARENT,
    }
    good = ["python -B scoring.py", "http://127.0.0.1:11434/api/generate", "https://" + PUBLIC_SITE + "/",
            "C:" + bs + "Windows" + bs + "Fonts" + bs + "arial.ttf", "mail someone" + "@" + "example.com",
            "version 3.12", "C:" + bs + _US + bs + "<user>" + bs + "bench"]
    for kind, line in sorted(bad.items()):
        expect(kind in kinds(line), "rule %s did not fire" % kind)
    for line in good:
        res = kinds(line)
        expect(not res, "a harmless line was reported (%s)" % ", ".join(sorted(res)))
    expect("private-word" in kinds("the ZZprivate word"), "a word of the private list was not found")
    expect(not kinds("the zznote word") and ctx["notes"].get(1) == 1,
           "a note entry must be counted and must not fail")

    # ---- audit 4.A: the never-list
    never_bad = ["v2/seed_live.txt", "v2/coding/tests.json", "v2/text/ref/a.py", "v2/coding/wrong/x.py",
                 "v2/coding/accept/x.py", "results_new.jsonl", "results_text.jsonl.bak-1", "_backup_x/grader.py",
                 "_snapshot_y/v2/text/tests.json", "run.log", "__pycache__/a.pyc", "grader.py.bak-pre",
                 "master_table_cache.json", "knowledge/index.md", "x/.env", "old/_archive_1/a.txt",
                 # A.1 every file that .gitignore holds back
                 "tests_wtf.json", "wtf_oracles/gen_cases.py", "wtf_oracles/wtf_a_oracle.py",
                 "build_tests_reason3.py", "v2/RUN_PLAN.md", "_staging_runners_v2/DEPLOYED_gpu.json",
                 "_staging_runners_v2/SHA256SUMS_deployed_gpu.txt", "master_matrix.csv", "master_cells.json",
                 "SECURITY.md", "gen_okf.py", "known_models.txt", "retrunc_minicpm.ps1", "selftest_runners.ps1",
                 "_staging_runners_v2/retrunc_minicpm.ps1", "_staging_runners_v2/selftest_runners.ps1",
                 "kept/tests_wtf.json",
                 # the local copy target of a publication, by name (not only through .gitignore)
                 "publish_target.txt", "publish_target.local.txt", "tools/publish_target_old.txt",
                 # A.2 generated pages
                 "benchmark_combined.html", "site/index.html", "report.htm",
                 # A.3 a live set under another name or deeper in the tree
                 "v2/coding/sub/tests.json", "v2/coding/tests_live_copy.json", "v2/coding/tests_copy.json",
                 "v2/text/a/b/tests.json", "copy/coding/tests.json", "tests_live.json", "live_tests_text.json",
                 "v2/reasoning/tests.json.txt", "v2/agentic/keep/ref/answer.py",
                 # A.4 model weights, data bases, binaries
                 "m.onnx", "x.sqlite3", "w.pt", "a.bin", "d.db", "t.parquet", "x.gguf", "x.safetensors",
                 "x/y.pkl", "cache.sqlite", "d.db-wal", "tool.exe", "pack.zip", "report.pdf", "sheet.xlsx",
                 # leftovers of editors and merges
                 "grader.py~", "grader.py.orig", "grader.py.rej", "notes.tmp", ".grader.py.swp"]
    never_good = ["v2/coding/tests_public.json", "v2/text/ref_public/a.py", "tests.json", "grader.py",
                  "v2/coding/wrong_public/x.py", "README.md", "v2/README.md", "repo_guard.py", "tests_text.json",
                  "v2/agentic/ref_public/ag01/wrong/hardcode/pkg/mod.py", "v2/coding/accept_public/x.py",
                  "run_public_checks.py", "tools_repo/hooks/pre-commit", "tools_repo/install_hooks.py",
                  "requirements.txt", "_staging_runners_v2/SHA256SUMS.txt", "selftest_wtf.py", "LICENSE",
                  "v2/coding/tasks/c01.py", "wtf_tools/cpu_child.py", ".gitignore", "tests_reason3.json"]
    for p in never_bad:
        expect(never_reason(p) is not None, "the never-list lets %s through" % p)
    for p in never_good:
        expect(never_reason(p) is None, "the never-list stops %s" % p)
    ignore_file = os.path.join(HERE, ".gitignore")
    held_checked = 0
    if os.path.isfile(ignore_file):
        samples = held_lines_of_gitignore(ignore_file)
        held_checked = len(samples)
        for p in samples:
            expect(any(re.search(rx, p.lower()) for rx in HELD),
                   "%s is held back by a #HELD line of .gitignore and is not in HELD of repo_guard.py" % p)
        for rx in HELD:
            expect(any(re.search(rx, p.lower()) for p in samples),
                   "HELD of repo_guard.py has an entry without a #HELD line in .gitignore (remove the entry "
                   "when the owner has released the file): %s" % rx)
        with open(ignore_file, "r", encoding="utf-8-sig") as fh:
            ignore_lines = {ln.strip() for ln in fh}
        for _why, exts, _inner in _EXTENSIONS:
            for ext in exts.split():
                expect("*." + ext in ignore_lines,
                       "repo_guard.py refuses the extension .%s and the never-list of .gitignore has no line *.%s"
                       % (ext, ext))
    else:
        out("self-test note: no .gitignore next to the script - its #HELD lines were not compared with HELD")

    # ---- audit 4.B.1: the content of a live set under a harmless name
    head = "{" + q + "benchmark" + q + ": " + q + "v2.0" + q + ", " + q + "set" + q + ": " + q + "live" + q + ", " \
           + q + "seed" + q + ": " + q + fingerprint + q + "}"
    got = kinds(head, "v2/coding/tests_copy.json")
    expect("live-set" in got and "live-fingerprint" in got,
           "the head of a live set in a file of another name was not found (%s)" % sorted(got))
    expect("live-set" in kinds(head.replace(q, "'"), "notes.txt"), "the head of a live set in single quotes was not found")
    expect("live-set" in kinds(head.replace(q, bs + q), "a.py"), "the head of a live set inside a string was not found")
    expect("live-fingerprint" in kinds("seed " + fingerprint, "v2/coding/README.md"),
           "a real fingerprint in the README that holds the rehearsal one was let through")
    fixture = "live-" + "0123456789ab"
    expect(not kinds("x = " + q + fixture + q, "v2/coding/selftest.py"), "the fixture fingerprint of a v2 selftest was reported")
    expect("live-fingerprint" in kinds("x = " + q + fixture + q, "v2/coding/gen.py"),
           "the fixture fingerprint is allowed outside the selftests")
    stand_in = "b'{" + q + "set" + q + ": " + q + "live" + q + ", " + q + "stand-in" + q + ": true}'"
    expect(not kinds(stand_in, "v2/text/selftest.py"), "the stand-in file of the text selftest was reported")
    expect("live-set" in kinds(head, "v2/text/selftest.py"), "a real head in the selftest that holds a stand-in was let through")
    expect(not kinds("set = " + q + "live" + q + "; a live-set; deliver-0123456789ab1"), "a harmless line about sets was reported")
    # a row that names its set by the fingerprint: one finding for the value, and none as the head of a set
    row = "{" + q + "set" + q + ": " + q + fingerprint + q + ", " + q + "suite" + q + ": " + q + "coding" + q + "}"
    expect(kinds(row, "rows.txt") == {"live-fingerprint"},
           "a row that names its set by a fingerprint must be reported once, for the fingerprint")

    # ---- audit 4.B.2: the drive letter in lower case
    lower_path = "c:" + bs + "work" + bs + "Sandbox" + bs + "Testing" + bs + "bench"
    expect("abs-path" in kinds("cd " + lower_path), "an absolute path with a lower-case drive letter was not found")
    expect("abs-path" in kinds("cd " + lower_path.replace(bs, "/")), "the same path with forward slashes was not found")
    expect("user-path" in kinds("c:" + bs + _US.lower() + bs + "jdoe7" + bs + "x"), "a lower-case path under a user profile was not found")
    expect(not kinds("print(" + q + "%d:" + bs + "n" + bs + "t%s" + q + ")"), "an escaped line end after a colon was reported as a path")

    # ---- audit 4.B.3: the seed - a missing file, and the notations of its value
    tmp = tempfile.mkdtemp(prefix="repo_guard_selftest_")
    try:
        needles, _state, present = read_seed(tmp)
        expect(needles == {} and not present, "a folder without a seed file was not told apart from one with it")
        strict_opts = {"require_seed": True, "require_private": True}
        loose_opts = {"require_seed": False, "require_private": False}
        probs = requirement_problems(strict_opts, needles, _state, present, False)
        expect(len(probs) == 2 and "--require-seed" in probs[0] and "--require-private" in probs[1],
               "with --require-seed and --require-private a missing seed file and a missing private list must fail")
        expect(not requirement_problems(loose_opts, needles, _state, present, False),
               "without the two options a clone - no seed file, no private list - must not fail")
        os.makedirs(os.path.join(tmp, SEED_REL[0]))
        seed_file = os.path.join(tmp, *SEED_REL)
        with open(seed_file, "wb") as fh:
            fh.write(b"12\n")
        expect(read_seed(tmp)[0] is None, "a seed file without a usable value must be a failure")
        expect(len(requirement_problems(loose_opts, *read_seed(tmp), private_found=False)) == 1,
               "a seed file that cannot be used must fail with or without --require-seed")
        seed = "".join(str((7 * i + 3) % 10) for i in range(15))            # fifteen made-up digits
        with open(seed_file, "wb") as fh:
            fh.write(seed.encode("ascii") + b"\r\n")
        needles, _state, present = read_seed(tmp)
        expect(bool(needles) and present, "a made-up seed file was not read")
        g3 = [seed[i:i + 3] for i in range(0, 15, 3)]
        planted = {
            "as it stands": ("SEED = %s\n" % seed).encode("ascii"),
            "UTF-16 with a mark": ("\ufeffseed %s\n" % seed).encode("utf-16-le"),
            "UTF-16 big-endian with a mark": ("\ufeffseed %s\n" % seed).encode("utf-16-be"),
            "UTF-16 without a mark": ("seed %s\n" % seed).encode("utf-16-le"),
            "underscores": ("SEED = %s\n" % "_".join(g3)).encode("ascii"),
            "commas": ("seed: %s\n" % ",".join(g3)).encode("ascii"),
            "spaces": ("seed %s\n" % " ".join(g3)).encode("ascii"),
            "apostrophes": ("seed %s\n" % "'".join(g3)).encode("ascii"),
            "joined strings": ("s = %s\n" % " + ".join(q + g + q for g in g3)).encode("ascii"),
            "hexadecimal": ("seed = 0x%X\n" % int(seed)).encode("ascii"),
            "unicode escapes": ("{%sseed%s: %s%s%s}\n" % (q, q, q, "".join(bs + "u00%02x" % ord(c) for c in seed), q)).encode("ascii"),
            "line 3": ("a\nb\nseed %s\n" % seed).encode("ascii"),
        }
        for how, data in sorted(planted.items()):
            hit = seed_hit(data, decode(data), needles)
            expect(hit is not None, "the seed's value was not found when written: %s" % how)
            if how == "line 3":
                expect(hit is not None and hit[0] == 3, "the line of the seed's value is not reported")
        harmless = ("SEED_PUBLIC = 20261205\nx = [1, 2, 3, 4, 5, 6, 7, 8, 9]\n" + seed[:7] + " " + seed[8:] + "\n").encode("ascii")
        expect(seed_hit(harmless, decode(harmless), needles) is None, "a text without the seed's value was reported")
        probs = check_file("notes.txt", planted["underscores"], ctx, {}, needles, ())
        expect(any(k == "live-seed" for _, _, k, _ in probs) and not any(seed in msg for _, _, _, msg in probs),
               "check_file must report the seed's value and must not show it")
        # the seed's value in the NAME of a file, and in a commit message
        probs = check_file("notes_%s.txt" % seed, b"nothing\n", ctx, {}, needles, ())
        expect(any(k == "live-seed" for _, _, k, _ in probs) and not any(seed in msg for _, _, _, msg in probs),
               "the seed's value in the name of a file was not found, or was shown")
        made_commit = {"id": "2" * 40, "what": "commit", "idents": [], "message": "new set\n\nseed %s\n" % "_".join(g3)}
        probs = commit_problems(made_commit, ctx, {}, needles)
        expect(len(probs) == 1 and seed not in probs[0] and g3[0] + "_" not in probs[0],
               "the seed's value in a commit message was not found, or was shown")
        # the seed FILE in other forms: the search must not go blind because of how the file is written
        plain = planted["as it stands"]
        for how, content in (
                ("with a byte-order mark", bytes([0xEF, 0xBB, 0xBF]) + seed.encode("ascii") + b"\n"),
                ("in UTF-16", (chr(0xFEFF) + seed + "\r\n").encode("utf-16-le")),
                ("with a comment line", b"# made-up comment of 2026-12-07\n" + seed.encode("ascii") + b"\n"),
                ("with underscores between the digits", "_".join(g3).encode("ascii") + b"\n"),
                ("with a word in front of the value", b"seed=" + seed.encode("ascii") + b"\n"),
                ("with zeros in front of the value", b"000" + seed.encode("ascii") + b"\n")):
            with open(seed_file, "wb") as fh:
                fh.write(content)
            other, _state, present = read_seed(tmp)
            expect(bool(other) and present and seed_hit(plain, decode(plain), other) is not None,
                   "the seed's value was not found when the seed file is written %s" % how)
            if how == "with a comment line":
                dated = b"notes of 2026-12-07, a made up comment\n"
                expect(seed_hit(dated, decode(dated), other) is None,
                       "a comment line of the seed file was searched for in another form than as it stands")
        with open(seed_file, "wb") as fh:
            fh.write(b"# only a comment line, no value\n")
        expect(read_seed(tmp)[0] is None, "a seed file that holds only a comment must be a failure")
        with open(seed_file, "wb") as fh:
            fh.write(seed.encode("ascii") + b"\n")
        # the whole run on a folder: the seed in the NAME of a file and in its line. Nothing of the value
        # may be printed, and the name is the value here, so the name is not printed either.
        named = "notes_%s.txt" % seed
        with open(os.path.join(tmp, named), "wb") as fh:
            fh.write(planted["commas"])
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            rc = run(tmp, [(named, named, named)], FolderReader(tmp),
                     {"strict": False, "show_allowed": False, "max": 12, "whole": False, "require_seed": True,
                      "require_private": False})
        printed = buf.getvalue()
        expect(rc == 1 and "live-seed" in printed and "its name is not shown" in printed,
               "a run on a file with the seed in its name and in a line did not fail as it must")
        expect(seed not in printed and ",".join(g3) not in printed and g3[0] + g3[1] not in printed,
               "the seed's value was printed by a run")
        os.remove(os.path.join(tmp, named))
        # a linked worktree has no seed file of its own: the one of the main working folder is read
        elsewhere = os.path.join(tmp, "linked")
        os.makedirs(elsewhere)
        other, said, present = read_seed(elsewhere, None, tmp)
        expect(bool(other) and present and "main working folder" in said
               and seed_hit(plain, decode(plain), other) is not None,
               "in a linked worktree the seed file of the main working folder was not read")
        expect(read_seed(elsewhere, None, None)[0] == {}, "a folder without a seed file and without a main folder")
        # seeds of earlier seasons: the optional file in the git directory
        common = os.path.join(tmp, "gitdir")
        os.makedirs(common)
        retired = "".join(str((3 * i + 1) % 10) for i in range(15))          # another made-up seed
        old_text = ("the old seed was %s\n" % retired).encode("ascii")
        expect(seed_hit(old_text, decode(old_text), needles) is None, "a retired seed is not known before it is listed")
        with open(os.path.join(common, RETIRED_SEEDS_NAME), "wb") as fh:
            fh.write(b"# seeds of earlier seasons that are not published\n" + retired.encode("ascii") + b"\n")
        other, said, present = read_seed(tmp, common, None)
        expect(bool(other) and present and "retired" in said and seed_hit(old_text, decode(old_text), other) is not None
               and seed_hit(plain, decode(plain), other) is not None,
               "a seed of the file of retired seeds was not found next to the live one")
        other, said, present = read_seed(elsewhere, common, None)
        expect(bool(other) and not present and seed_hit(old_text, decode(old_text), other) is not None,
               "without a live seed file the retired seeds must still be searched for, and --require-seed must fail")
        with open(os.path.join(common, RETIRED_SEEDS_NAME), "wb") as fh:
            fh.write(b"# no retired seed yet\n")
        other, said, present = read_seed(tmp, common, None)
        expect(bool(other) and present, "an empty file of retired seeds must not be a failure")
        # the private word list of a linked worktree lies in the git directory that all worktrees share
        saved_env = os.environ.pop("REPO_GUARD_PRIVATE", None)
        try:
            own_gitdir = os.path.join(tmp, "gitdir_of_the_worktree")
            os.makedirs(own_gitdir)
            expect(load_private(tmp, [own_gitdir, common])[2] is None, "a private list was found where there is none")
            with open(os.path.join(common, PRIVATE_LIST_NAME), "w", encoding="utf-8") as fh:
                fh.write("# made-up list\nzzshared\nnote: zzcounted\n")
            deny, note, where = load_private(tmp, [own_gitdir, common])
            expect(deny == ["zzshared"] and note == ["zzcounted"] and where is not None,
                   "the private list of the shared git directory was not read from a linked worktree")
        finally:
            if saved_env is not None:
                os.environ["REPO_GUARD_PRIVATE"] = saved_env
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    # ---- audit 4.B.4: short secrets, and credentials inside a URL
    short_value = "MySuper" + "Secret" + "12345"
    expect("keyword-short" in kinds("pass" + "word = " + q + short_value + q), "a short password in quotes was not found")
    expect("keyword-short" in kinds("PASS" + "WORD=" + short_value), "a short password without quotes was not found")
    expect("keyword-short" in kinds(q + "api_" + "key" + q + ": " + q + "ab12cd34ef" + q), "a short key in JSON was not found")
    expect("keyword-short" in kinds("pwd" + " = '" + "correcthorse" + "'"), "a short password of letters only, in quotes, was not found")
    shown = [msg for _, _, k, msg in check_text("m.txt", "pass" + "word = " + q + short_value + q, ctx, {})]
    expect(shown and not any(short_value[:4] in msg for msg in shown), "a short secret must not be shown, not even in part")
    for line in ("max_tokens = 4096", q + "abstain_token" + q + ": " + q + "NOT_IN_TEXT" + q,
                 "redaction_token=" + q + "[REDACTED]" + q, "pass" + "word = " + q + "<your password>" + q,
                 "tokens_only = " + q + "--prompt-tokens" + q + " in args", "pass" + "word = None",
                 "max_tokens=" + q + "48,000" + q, "secret = args.secret", "the tokenizer=bpe32k-v2 setting",
                 "max_tokens = ctx2_limit", "password_hash = " + q + "ab12cd34ef56" + q, "token = line.split()[0]"):
        res = kinds(line)
        expect(not res, "a harmless line with a keyword was reported (%s)" % ", ".join(sorted(res)))
    url = "https://" + "admin:" + "MyPass" + "123456" + "@" + "example.net/api"
    expect("url-credentials" in kinds("get " + url), "a user name and a password inside a URL were not found")
    for line in ("https://user:pass" + "word@" + "example.com/x", "http://127.0.0.1:11434/api/generate",
                 "git clone https://github.com/someone/thing.git", "see https://" + PUBLIC_SITE + "/#a:b"):
        res = kinds(line)
        expect(not res, "a harmless URL was reported (%s)" % ", ".join(sorted(res)))

    # ---- audit 4.B.5: a listed word with digits glued to it
    for line in ("zzprivate2026", "2026zzprivate", "x_zzprivate7.txt", "ZZPRIVATE"):
        expect("private-word" in kinds(line), "a listed word was hidden by what touches it: %s" % line)
    expect(not kinds("zzprivately and unzzprivate"), "a listed word inside a longer word of letters was reported")
    users_ctx = make_ctx([], [], ["jdoeuser"], False)
    expect(any(k == "user-name" for _, _, k, _ in check_text("m.txt", "home of jdoeuser2026", users_ctx, {})),
           "a user name with digits glued to it was not found")

    # ---- audit 4.B.6: IPv6 addresses, time-zone offsets, the commit itself
    for line in ("listen on " + ":".join(["fe80", "", "1c2d", "3e4f"]),
                 "addr " + ":".join(["2a02", "6b8", "0", "0", "0", "0", "0", "1a2b"])):
        expect("ipv6" in kinds(line), "an IPv6 address was not found: %s" % mask(line))
    for line in ("out[::-1]", "tg[0::2] == start[1::2]", "at 12:34:56", "bind ::1", "doc 2001:db8::1",
                 "[System.IO.File]::ReadAllText($p)", "x = a::b", "re.compile(r'(?::[^x]+)?')"):
        res = kinds(line)
        expect(not res, "a harmless line with colons was reported (%s)" % ", ".join(sorted(res)))
    stamp = "2026-12-07T10:00:00"
    for line in ("time=" + q + stamp + "+13" + ":00" + q, stamp + "-05" + "00", stamp + ".123 +05" + ":30",
                 "Date:   Mon Dec 7 10:00:00 2026 " + "+13" + "00", "it is UTC" + "+13 here", stamp + "+03"):
        expect("tz-offset" in kinds(line), "a time-zone offset was not found: %s" % line[:12])
    for line in (stamp + "Z", stamp + "+00:00", stamp + " +0000", "open 09:00:00-17:00:00", "UTC+0", "took 00:01:30",
                 "Date:   Mon Dec 7 10:00:00 2026 +0000"):
        res = kinds(line)
        expect(not res, "a harmless time was reported (%s)" % ", ".join(sorted(res)))
    ok_mail = "1234567+somebody" + NOREPLY_SUFFIX
    expect(not identity_problems("author", "Some Body <%s> 1796799927 +0000" % ok_mail, ctx),
           "a no-reply address with offset +0000 was refused")
    probs = identity_problems("author", "Some Body <%s> 1796799927 +0000" % made_up_mail, ctx)
    expect(len(probs) == 1 and made_up_mail not in probs[0], "a private e-mail address of the author was let through, or shown")
    probs = identity_problems("committer", "Some Body <%s> 1796799927 +13" % ok_mail + "00", ctx)
    expect(len(probs) == 1 and "+13" not in probs[0], "a time-zone offset of the committer was let through, or shown")
    expect(identity_problems("author", "Some Body <x%s.evil.org> 1 +0000" % NOREPLY_SUFFIX, ctx),
           "an address that only holds the no-reply domain in the middle was let through")
    expect(identity_problems("author", "Zzprivate Person <%s> 1796799927 +0000" % ok_mail, ctx),
           "a listed word in the name of the author was let through")
    expect(identity_problems("author", "no identity here"), "an identity that cannot be read was let through")
    commit = {"id": "0" * 40, "what": "commit",
              "idents": [("author", "Some Body <%s> 1796799927 +0000" % ok_mail),
                         ("committer", "Some Body <%s> 1796799927 +0000" % ok_mail)],
              "message": "Fix the grader\n\nCo-Authored-By: Helper <noreply" + "@" + "anthropic.com>\n"}
    expect(not commit_problems(commit, ctx, {}), "a clean commit with the co-author line of the assistant was refused")
    commit["message"] = "Fix\n\nReported by " + made_up_mail + "\n"
    expect(commit_problems(commit, ctx, {}), "an e-mail address in a commit message was let through")
    tag = {"id": "1" * 40, "what": "tag", "idents": [("tagger", "Some Body <%s> 1796799927 +13" % ok_mail + "00")],
           "message": "version 1\n"}
    expect(commit_problems(tag, ctx, {}), "an annotated tag with the time zone of the machine was let through")

    # ---- cases next to the audited ones, found by our own check
    # names: an answer folder, the corpus, a seed file under another name; an extension in front of another
    for p in ("v2/coding/ref_live/x.py", "v2/coding/wrong2/x.py", "v2/text/accept_old/a.py", "v2/coding/refs/x.py",
              "results_new.json", "kept/results_text.csv", "v2/seed.txt", "seed_backup.txt", "page.html.txt",
              "model.gguf.part", "x.sqlite3.old", "pack.tar.gz", PRIVATE_LIST_NAME, RETIRED_SEEDS_NAME):
        expect(never_reason(p) is not None, "the never-list lets %s through" % p)
    for p in ("v2/coding/ref_public/c01.py", "v2/agentic/ref_public/ag01/solution/pkg/mod.py", "summary_table.py",
              "v2/coding/wrong_public/c01/a.py", "v2/coding/accept_public/c01/a.py", "v2/reasoning/gen.py",
              "v2/agentic/refcheck.py", "docs/seeds.md"):
        expect(never_reason(p) is None, "the never-list stops %s" % p)
    # a listed word, a user name or an address in the NAME of a file
    probs = check_file("docs/zzprivate2026_notes.md", b"nothing\n", ctx, {}, {}, ())
    expect(any(k == "private-word" for _, _, k, _ in probs), "a listed word in the name of a file was not found")
    probs = check_file("home_jdoeuser/a.txt", b"nothing\n", users_ctx, {}, {}, ())
    expect(any(k == "user-name" for _, _, k, _ in probs), "a user name in the name of a file was not found")
    expect(not check_file("v2/coding/tasks/c08_version_pick.py", b"x = 1\n", ctx, {}, {}, ()),
           "a harmless file with a harmless name was reported")
    # paths as Git Bash and WSL write them, and network paths
    expect("user-path" in kinds("cd /mnt/c/" + _US + "/jdoe7/bench"), "a path under a user profile, as WSL writes it, was not found")
    for line in ("cd /c" + "/work/area/bench", "ls /mnt/" + "d/projects/private/thing",
                 "root = " + q + "/e" + "/data/private" + q):
        expect("abs-path" in kinds(line), "an absolute path as Git Bash or WSL writes it was not found: %s" % line[:12])
    for line in ("sed s/a/bb/g file", "https://example.com/c/work/x", "see /a/b/c", "./c/work/x", "$HOME/c/work/x",
                 "/c/Windows/Fonts/arial.ttf", "GET /v1/items/42", "a/b/cd/e"):
        res = kinds(line)
        expect(not res, "a harmless line with slashes was reported (%s)" % ", ".join(sorted(res)))
    for line in ("copy to " + bs * 2 + "gpubox" + bs + "share" + bs + "bench",
                 "p = " + q + bs * 4 + "gpubox" + bs * 2 + "share" + q):
        expect("net-path" in kinds(line), "a network path was not found: %s" % line[:10])
    for line in (q + bs * 2 + "new" + bs * 2 + "table" + q, bs * 2 + "localhost" + bs + "share",
                 bs * 2 + "." + bs + "pipe" + bs + "name", "C:" + bs * 2 + "Windows" + bs * 2 + "Fonts",
                 q + "a" + bs * 2 + "nbb" + bs * 2 + "ncc" + q):
        res = kinds(line)
        expect(not res, "a harmless line with backslashes was reported (%s)" % ", ".join(sorted(res)))
    # time-zone offsets after a time without seconds, and alone
    for line in ("at 10:00+13" + ":00", "2026-12-07 10:00 +13" + "00", q + "tz" + q + ": " + q + "+13" + ":00" + q,
                 "tz=+05" + ":30", "run at 10:00 -05" + "00"):
        expect("tz-offset" in kinds(line), "a time-zone offset was not found: %s" % line[:10])
    for line in ("open 10:00-12:30", "2026-12-07 10:00-12:30", "offset +00:00", "from 09:00 - 17:00", "ratio 3:2",
                 "took -01:07 less"):
        res = kinds(line)
        expect(not res, "a harmless line with a time was reported (%s)" % ", ".join(sorted(res)))
    for line in ("it is UT" + "C +13" + ":00", stamp + " +13" + ":00", "at 10:00 +13" + ":00"):
        n = len(check_text("made/up.txt", line, ctx, {}))
        expect(n == 1, "one time-zone offset must be reported once, not %d times" % n)
    # a token used as the user name of a URL, and a secret after an option of a command line
    expect("url-credentials" in kinds("git clone https://" + "abcdef0123456789abcdef" + "@" + "example.net/x.git"),
           "a token in the place of the user name of a URL was not found")
    expect("keyword-short" in kinds("tool --pass" + "word Abc12345xyz --verbose"), "a password after an option was not found")
    for line in ("ssh://git@" + "example.com/someone/thing.git", "tool --max-tokens 4096", "tool --token-budget 20000",
                 "tool --pass" + "word <password>", "tool --secret-key YOURKEYHERE"):
        res = kinds(line)
        expect(not res, "a harmless URL or command line was reported (%s)" % ", ".join(sorted(res)))

    # ======================== the review of 2026-12-09 (round 1): ten problems, each with planted cases
    # ---- (2) a secret after a keyword: no upper bound, more keywords, options, a netrc line, a bot token
    long_value = short_value + "!" + "MySuper"                 # 25 characters; one is no letter and no digit
    mixed_value = "aB3#xY7!kL9" + "$mN2@pQ5&rS8tU"             # 25 characters, as a generator makes them
    bot_token = "123456789" + ":" + "AAH" + "x9Kq2_LmN0pQrStUvWxYz1234567-abc"
    for what, line in (
            ("25 characters in quotes, one of them no letter and no digit", "pass" + "word = " + q + long_value + q),
            ("a generated password in quotes", "pass" + "word = " + q + mixed_value + q),
            ("26 characters without quotes", "DB_PASS" + "WORD=" + mixed_value + "1"),
            ("the option -Password and a value in quotes", "New-Thing -User admin -Pass" + "word " + q + short_value + q),
            ("the option -Password and a bare value", "New-Thing -User admin -Pass" + "word " + short_value),
            ("the option -pw", "plink -pw " + short_value + " somehost"),
            ("the word pass", "pass = " + q + short_value + q),
            ("a name that ends in _pass", "db_pass: " + short_value),
            ("a name in capitals that ends in PASS", "PGPASS=" + short_value),
            ("the field pw", q + "pw" + q + ": " + q + short_value + q),
            ("the scheme word Token", "Authorization: Token " + "abc123" + "def456"),
            ("a netrc line", "machine example.net login admin pass" + "word " + short_value),
            ("a netrc line, a password of letters only", "machine example.net login admin pass" + "word " + "correcthorse"),
            ("the word password, a space and a value", "the pass" + "word " + short_value + " opens it"),
            ("the option /p:", "net use x: /p:" + short_value),
            ("the option -u", "curl -u admin:" + short_value + " https://example.net/"),
            ("the option --user", "curl --user admin:" + "letmeinnow" + " https://example.net/"),
            ("a name with a type", "pass" + "word: str = " + q + short_value + q),
            ("an option with an equals sign inside a string", "cmd = " + q + "tool --pass" + "word=" + short_value + q),
            ("a bot token after TOKEN=", "TELEGRAM_BOT_TOKEN=" + bot_token)):
        expect("keyword-short" in kinds(line), "a secret after a keyword was not found: %s" % what)
    expect("keyword-value" in kinds("Authorization: Basic " + "QWxhZGRpbjpvcGVu" + "IHNlc2FtZTEyMzQ1"),
           "a long value after the scheme word Basic was not found")
    expect("token" in kinds("send with " + bot_token + " today"), "the shape of a bot token was not found")
    for line in ("pass" + "word = " + q + long_value + q, "api_" + "key = " + q + "Z9" * 14 + q,
                 "machine example.net login admin pass" + "word " + short_value):
        msgs = [msg for _, _, _, msg in check_text("m.txt", line, ctx, {})]
        expect(len(msgs) == 1, "one secret must be reported once (%d times)" % len(msgs))
        expect(not any(short_value[:4] in msg or "Z9Z9" in msg for msg in msgs), "a secret after a keyword was shown")
    for line in ("pass", "    pass  # nothing to do", "n_pass = 12", "all_pass = True", q + "pass" + q + ": true",
                 "first_pass = " + q + "warmup" + q, "bypass = " + q + "none" + q, "compass = " + q + "north1" + q,
                 "passed = sum(1 for r in rows if r[" + q + "pass" + q + "])", "if token == expected1:",
                 "token==expected12:", "api_key = os.environ[" + q + "API_KEY" + q + "]", "f(token=tok, max_len=5)",
                 "pass" + "word = getpass.getpass(" + q + "Password: " + q + ")", "token: str = None",
                 "mkdir -p dir1/dir2abc", "msbuild /p:Configuration=Release /p:Platform=x64",
                 "docker run -u 1000:100000 img", "docker run -p 8080:8080 img", "sort -u names.txt",
                 "git push -u origin main", "the pass" + "word manager is fine", "a pass" + "word protected archive",
                 "login as admin, then set the pass" + "word", "Enter-PSSession -Credential $cred",
                 "-Pass" + "word $env:PW1234", "--pass" + "word <password>", "tool --pass" + "word-file /run/x1/y2",
                 "Authorization: Basic <base64 of user:password>", "curl -u user:pass" + "word https://example.net/",
                 "curl -u $USER:$PASS https://example.net/"):
        res = kinds(line)
        expect(not res, "a harmless line with a keyword was reported (%s): %s" % (", ".join(sorted(res)), line[:24]))
    for p in (".netrc", "_netrc", "home/.git-credentials", ".npmrc", ".pypirc", "credentials.json",
              "conf/credentials_prod.json", "cookies.txt", "cookies_site.txt", "keys/id_ecdsa", "answers_all.ndjson",
              "sub/.gitignore", "v2/coding/.gitignore"):
        expect(never_reason(p) is not None, "the never-list lets %s through" % p)
    for p in (".gitignore", ".gitattributes", "docs/credentials.md", "cookies.py", "netrc_notes.md"):
        expect(never_reason(p) is None, "the never-list stops %s" % p)

    # more names of secrets, found by our own check of the neighbours
    for what, line in (
            ("a name with pass glued to a word", "dbpass = " + q + short_value + q),
            ("userpass without quotes", "userpass: " + short_value),
            ("passcode", "passcode = " + q + "ab12" + "cd34" + q),
            ("the field auth of a configuration file", q + "auth" + q + ": " + q + "dXNlcjpwYXNz" + "MTIzNDU2" + q),
            ("private_key", "private_key = " + q + short_value + q),
            ("SESSION_KEY", "SESSION_KEY=" + short_value),
            ("--user with an equals sign", "curl --user=admin:" + short_value + " https://example.net/")):
        expect("keyword-short" in kinds(line), "a secret after a keyword was not found: %s" % what)
    for line in ("author = " + q + "name1234" + q, "oauth = " + q + "flow2legged" + q, "primary_key = " + q + "id1234" + q,
                 "monkey = " + q + "abc123" + q, "authenticate = " + q + "step2now" + q, "keyboard_key = " + q + "F12key" + q):
        res = kinds(line)
        expect(not res, "a harmless line with a keyword inside a longer word was reported (%s): %s" % (", ".join(sorted(res)), line[:16]))
    # a time zone after a name that says what it is, and the name of a time zone
    for line in (q + "tz" + q + ": " + q + "+13" + "00" + q, "timezone = +05" + "30", "utc_offset: -05" + "00"):
        expect("tz-offset" in kinds(line), "an offset of four digits after a name such as tz was not found: %s" % line[:10])
    for line in ("TZ=" + "Europe" + "/Paris", "zone " + q + "Asia" + "/Tokyo" + q, "America" + "/Argentina/Buenos_Aires"):
        got = check_text("m.txt", line, ctx, {})
        tried.append(line)
        expect([k for _, _, k, _ in got] == ["tz-name"] and "Paris" not in got[0][3] and "Tokyo" not in got[0][3],
               "the name of a time zone was not found, or was shown: %s" % line[:6])
    for line in ("tz = +0000", "offset = -1000", "timezone = UTC", "TZ=Etc/UTC", "see docs/" + "Europe" + "/Paris.md",
                 "europe/paris"):
        res = kinds(line)
        expect(not res, "a harmless line about time zones was reported (%s): %s" % (", ".join(sorted(res)), line[:14]))

    # ---- (3) the e-mail rule on a long run of letters: once it grew with the square of the run
    long_run = "a" * 200000
    t0 = time.time()
    res = kinds(long_run + " " + made_up_mail + " @ " + long_run + "@ " + "7" * 200000 + "@")
    took = time.time() - t0
    expect("email" in res, "an e-mail address between two long runs of letters was not found")
    expect(took < 20, "a line with a long run of letters and an @ took %.0f s to check (it must take well under one)" % took)
    tried.pop()                                                # too long for the comparison below

    # ---- (6) spellings that the first version let through
    cyrillic = "".join(chr(c) for c in (0x41F, 0x440, 0x43E, 0x435, 0x43A, 0x442, 0x44B))
    for kind, line in (
            ("abs-path", "cd " + q + "C:" + bs + "Local LLMs" + bs + "bench" + bs + "v2" + q),
            ("abs-path", "C:" + bs + "OneDrive - Personal" + bs + "bench" + bs + "x.txt"),
            ("abs-path", "C:" + bs + "Documents and Settings" + bs + "jsmith" + bs + "Desktop"),
            ("abs-path", "D:" + bs + cyrillic + bs + "bench" + bs + "v2"),
            ("abs-path", "ls /C" + "/projects/private/thing"),
            ("net-path", "dir " + bs * 2 + "wsl$" + bs + "Ubuntu" + bs + "srv" + bs + "bench"),
            ("ipv4", "ping host-" + ".".join(["192", "168", "7", "21"])),
            ("ipv4", "ping ip" + ".".join(["192", "168", "7", "21"])),
            ("ipv6", "inet6 addr:" + ":".join(["fe80", "", "1ff", "fe23", "4567", "890a"])),
            ("tz-offset", "author X <a" + "@" + "example.com> 1796821629 +13" + "00"),
            ("tz-offset", "valid from 2026-12-07+13" + ":00"),
            ("live-fingerprint", "seed " + fingerprint.upper()),
            ("live-set", "{" + q + "SET" + q + ": " + q + "live" + q + "}"),
            ("live-set", "benchmark: v2.0\nset: live\nseed: x\n"),
            ("live-set", "set = " + q + "live" + q + "\nseed = 1\n"),
            ("live-set", "  - set: 'live'   # the set\n"),
            ("agent-path", "see ~/.cl" + "aude/settings.json"),
            ("agent-path", "see ~/.cl" + "aude/memory/"),
            ("agent-path", "see ~/.gem" + "ini/settings.json")):
        expect(kind in kinds(line), "rule %s did not fire on a spelling of the review: %s" % (kind, line[:16]))
    # ---- (7) harmless lines, some of them reported by the first version
    for line in ("git clone git" + "@" + "github.com:owner/repo.git", "git remote add origin ssh://git" + "@" + "github.com/owner/repo.git",
                 "mask 255.255.255.0", "release v1.2.3.4 is out", "pkg-1.2.3.4.tar",
                 "print(" + q + "%s:" + bs + "n next line" + bs + "t" + q + ")", "std::dead::beef", "at:12:34:56",
                 "the field set: live means the live set", "dataset: live", "reset: live",
                 "x = {" + q + "set" + q + ": " + q + "public" + q + "}", "took 1796821629 ms", "id 1796821629 +0000",
                 "/N/A", "format /D/MM/YYYY", "C:" + bs + "Windows" + bs + "Fonts" + bs + "a b.ttf",
                 "see .gitignore and .github"):
        res = kinds(line)
        expect(not res, "a harmless line was reported (%s): %s" % (", ".join(sorted(res)), line[:24]))
    expect("email" in kinds("write to git" + "@" + "mailhost.com today"), "the address git@<host> without a path after it was let through")

    # ---- (9) the name of the running machine; (8) names of the machine as notes in a plain run in a clone
    box_ctx = make_ctx([], [], ["zzlocaluser"], False, ["zzboxname"])
    got = {k for _, _, k, _ in check_text("m.txt", "PS zzlocaluser" + "@" + "ZZBOXNAME-7 ~ run", box_ctx, {})}
    expect("machine-name" in got and "user-name" in got, "the name of the machine in a pasted console line was not found")
    probs = check_file("logs_zzboxname/a.txt", b"nothing\n", box_ctx, {}, {}, ())
    expect(any(k == "machine-name" for _, _, k, _ in probs), "the name of the machine in the name of a file was not found")
    note_ctx = make_ctx([], [], ["zzlocaluser"], False, ["zzboxname"], False)
    expect(not check_text("m.txt", "made by zzlocaluser on zzboxname", note_ctx, {})
           and note_ctx["local_notes"].get("user-name", [0])[0] == 1
           and note_ctx["local_notes"].get("machine-name", [0])[0] == 1,
           "where no commit can be made from, a name of the machine must be counted and must not fail")
    for n in machine_names():
        expect(len(n) >= 4 and n.lower() not in GENERIC_MACHINES, "machine_names() gave a name that is too generic")

    # ---- (5) the identity of a commit: the whole address, and what stands in front of the @
    seed2 = "".join(str((7 * i + 3) % 10) for i in range(15))
    needles2 = seed_needles([(seed2.encode("ascii") + b"\n", True)])
    when = "> 1796799927 +0000"
    for what, ident, c in (
            ("a second address in front of the no-reply one", "Some Body <some.body" + "@" + "mailhost.com x" + NOREPLY_SUFFIX + when, ctx),
            ("a listed word in front of the @", "Some Body <zzprivate" + NOREPLY_SUFFIX + when, ctx),
            ("a listed word after the id", "Some Body <1234567+zzprivate" + NOREPLY_SUFFIX + when, ctx),
            ("a user name of this machine in front of the @", "Some Body <1234567+jdoeuser" + NOREPLY_SUFFIX + when, users_ctx),
            ("the name of this machine as the name", "zzboxname <" + ok_mail + when, box_ctx),
            ("nothing in front of the @", "Some Body <" + NOREPLY_SUFFIX + when, ctx),
            ("a space in front of the @", "Some Body <a b" + NOREPLY_SUFFIX + when, ctx),
            ("two plus signs", "Some Body <1+2+x" + NOREPLY_SUFFIX + when, ctx),
            ("a hyphen at the start of the login", "Some Body <1234567+-x-" + NOREPLY_SUFFIX + when, ctx)):
        expect(identity_problems("author", ident, c), "an identity was let through: %s" % what)
    probs = identity_problems("author", "Some Body " + made_up_mail + " <" + ok_mail + when, ctx)
    expect(len(probs) == 1 and "email" in probs[0] and made_up_mail not in probs[0],
           "an e-mail address inside the NAME of the author was let through, or shown")
    probs = identity_problems("author", "Seed %s <%s%s" % (seed2, ok_mail, when), ctx, needles2)
    expect(len(probs) == 1 and seed2 not in probs[0], "the seed's value in the name of the author was let through, or shown")
    probs = identity_problems("committer", "Some Body <%s+somebody%s%s" % (seed2, NOREPLY_SUFFIX, when), ctx, needles2)
    expect(len(probs) == 1 and seed2 not in probs[0], "the seed's value in front of the @ was let through, or shown")
    for good in (ok_mail, "some-body" + NOREPLY_SUFFIX, "49699333+dependabot[bot]" + NOREPLY_SUFFIX):
        expect(not identity_problems("author", "Some Body <" + good + when, ctx, needles2),
               "a no-reply address of GitHub was refused: %s" % good.split("@")[0][:12])
    # the login that a remote of the repository names is public with it: let through in name and address
    login_ctx = make_ctx(["zzprivate", "zzother"], [], [], False, logins=["zzprivate"])
    expect(not identity_problems("author", "ZZprivate <1234567+zzprivate" + NOREPLY_SUFFIX + when, login_ctx)
           and login_ctx["logins_used"] == 2,
           "the login that the remote names was refused in the identity of a commit")
    expect(identity_problems("author", "zzother <1234567+zzprivate" + NOREPLY_SUFFIX + when, login_ctx),
           "another listed word in the name was let through because the remote names a login")
    expect("private-word" in {k for _, _, k, _ in check_text("m.txt", "made by zzprivate", login_ctx, {})},
           "the login of the remote is let through in a FILE: it must stay a finding there")

    # ---- (1), (4), (10a) the ignore test and the reader of git objects, in a scratch repository
    expect(not ignore_shape_problems(b"*\n!*/\n!/.gitignore\n!/v2/*/gen.py\n# a comment\n/v2/**/ref/\n"),
           "a .gitignore of the right build was refused")
    for what, content in (("an empty file", b""), ("no first line *", b"!/ok.py\n*\n"),
                          ("a line that lets in by extension", b"*\n!*.csv\n"), ("a line that lets in everything", b"*\n!/*\n"),
                          ("a line that lets in without a top folder", b"*\n!ok.py\n")):
        expect(ignore_shape_problems(content), "a .gitignore that proves nothing was accepted: %s" % what)
    if os.path.isfile(ignore_file):
        with open(ignore_file, "rb") as fh:
            expect(not ignore_shape_problems(fh.read()), "the .gitignore next to the script has not the build that the ignore test needs")
    tmp = tempfile.mkdtemp(prefix="repo_guard_selftest_")
    saved_env = os.environ.pop("REPO_GUARD_PRIVATE", None)
    saved_names = machine_users, machine_names
    try:
        repo = os.path.join(tmp, "repo")
        os.makedirs(repo)
        genv = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
        genv.update({"GIT_AUTHOR_NAME": "Self Test", "GIT_AUTHOR_EMAIL": ok_mail, "GIT_AUTHOR_DATE": "1796799927 +0000",
                     "GIT_COMMITTER_NAME": "Self Test", "GIT_COMMITTER_EMAIL": ok_mail,
                     "GIT_COMMITTER_DATE": "1796799927 +0000"})

        def sgit(args, data=None):
            try:
                p = subprocess.run(["git", "-C", repo] + args, input=data, env=genv, stdout=subprocess.PIPE,
                                   stderr=subprocess.PIPE)
            except OSError:
                return 127, ""
            return p.returncode, p.stdout.decode("utf-8", "replace").strip()

        def stage(path, content):
            rc, oid = sgit(["hash-object", "-w", "--stdin"], content)
            return rc or sgit(["update-index", "--add", "--cacheinfo", "100644,%s,%s" % (oid, path)])[0]

        def commit(message, parent=None):
            tree = sgit(["write-tree"])[1]
            return sgit(["commit-tree", tree, "-m", message] + (["-p", parent] if parent else []))[1]

        def quiet(func, *args):
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                rc = func(*args)
            return rc, buf.getvalue()

        plain_opts = {"strict": False, "show_allowed": False, "max": 12, "whole": False, "require_seed": False,
                      "require_private": False}
        if sgit(["init", "-q"])[0] != 0:
            expect(False, "git could not be started: the cases that need a scratch repository were not run")
        else:
            ignore_text = b"*\n!*/\n!/.gitignore\n!/ok.py\n!/docs/in.md\n# the never-list\n/docs/held/\n"
            entered = {".gitignore": ignore_text, "ok.py": b"x = 1\n", "docs/in.md": b"a clean line\n"}
            sneaked = {"answers_all.csv": b"a,b\n", "docs/known_copy.txt": b"nothing to see here\n",
                       "docs/held/in.md": b"nothing\n", "sub/answers.csv": b"a,b\n", "v2_old/coding/ref/c01.py": b"x = 2\n"}
            for path, content in sorted(entered.items()) + sorted(sneaked.items()):
                expect(stage(path, content) == 0, "the scratch repository could not take %s" % path)
            # three things in the WORKING folder that must not change the answer: the .gitignore at the top is
            # emptied and not staged; a .gitignore in a folder below lets everything in; so does the exclude
            # file of the git directory
            os.makedirs(os.path.join(repo, "sub"))
            for rel, content in ((".gitignore", b""), (os.path.join("sub", ".gitignore"), b"!*\n"),
                                 (os.path.join(".git", "info", "exclude"), b"!*\n")):
                os.makedirs(os.path.dirname(os.path.join(repo, rel)), exist_ok=True)
                with open(os.path.join(repo, rel), "wb") as fh:
                    fh.write(content)
            everything = sorted(entered) + sorted(sneaked)
            forced, said = ignore_test(repo, "", everything)
            expect(forced == set(sneaked) and not said,
                   "the ignore test of the index gave %d path(s) in place of the %d planted ones" % (len(forced), len(sneaked)))
            rc, printed = quiet(check_index, repo, True, plain_opts)
            expect(rc == 1 and printed.count(" ignored-file:") == len(sneaked),
                   "--staged did not report every file that came in past the .gitignore")
            expect("note: the .gitignore at the top is changed" in printed,
                   "--staged did not say that the .gitignore itself is among the staged files")
            odd = [":(top)x.txt", "a b/c d.txt", "-n.txt", ":/y.txt"]
            expect(ignored_paths(ignore_text, odd + ["ok.py"]) == set(odd),
                   "the ignore test went wrong on a path with a colon, a space or a hyphen in front")
            first = commit("first")
            rc, printed = quiet(check_rev, repo, first, plain_opts)
            expect(rc == 1 and printed.count(" ignored-file:") == len(sneaked), "--rev did not report the ignored files of a commit")
            zeros = "0" * 40
            rc, printed = quiet(pre_push, repo, ["refs/heads/main %s refs/heads/main %s" % (first, zeros)], None, plain_opts)
            expect(rc == 1 and printed.count(" ignored-file:") == len(sneaked),
                   "--pre-push did not report the ignored files at the end of the pushed branch")
            # the next commit takes the files out again: they are still sent, as earlier versions
            for path in sneaked:
                sgit(["update-index", "--force-remove", path])
            second = commit("second", first)
            rc, printed = quiet(check_rev, repo, second, plain_opts)
            expect(rc == 0 and "repo_guard: OK" in printed, "a clean commit of the scratch repository was refused")
            rc, printed = quiet(pre_push, repo, ["refs/heads/main %s refs/heads/main %s" % (second, zeros)], None, plain_opts)
            expect(rc == 1 and printed.count(" ignored-file:") == len(sneaked) and "not its last" in printed,
                   "--pre-push did not report ignored files that an earlier commit of the push holds")
            # a file that came in through a line of .gitignore and went out again with its line is no finding
            stage(".gitignore", ignore_text + b"!/late.py\n")
            stage("late.py", b"y = 3\n")
            third = commit("third", second)
            stage(".gitignore", ignore_text)
            sgit(["update-index", "--force-remove", "late.py"])
            fourth = commit("fourth", third)
            rc, printed = quiet(pre_push, repo, ["refs/heads/main %s refs/heads/main %s" % (fourth, second)], None, plain_opts)
            expect(rc == 0, "--pre-push refused a file that came in through a line of .gitignore and went out again with it")
            # the build of the .gitignore in a commit, and a commit without one
            stage(".gitignore", b"!/ok.py\n")
            rc, printed = quiet(check_rev, repo, commit("no first line", fourth), plain_opts)
            expect(rc == 1 and " ignore-file:" in printed, "a commit whose .gitignore does not ignore everything was let through")
            sgit(["update-index", "--force-remove", ".gitignore"])
            rc, printed = quiet(check_rev, repo, commit("no ignore file", fourth), plain_opts)
            expect(rc == 1 and "has no .gitignore" in printed, "a commit without a .gitignore was let through")
            stage(".gitignore", ignore_text)
            # (10a) an entry that is not a file (the commit of a submodule) must not put the reader out of step
            sgit(["update-index", "--add", "--cacheinfo", "160000,%s,docs/sub" % first])
            reader = GitReader(repo)
            got = [reader.read(":docs/sub"), reader.read(":ok.py"), reader.read(":no/such/file"), reader.read(":docs/in.md")]
            reader.close()
            expect(got == [None, entered["ok.py"], None, entered["docs/in.md"]],
                   "after an entry that is not a file the reader gave the content of another object")
            # the owners that the remotes name on github.com
            sgit(["config", "remote.origin.url", "https://github.com/" + "ZZowner/zzrepo.git"])
            sgit(["config", "remote.origin.pushurl", "git" + "@" + "github.com:zz-other/zzrepo.git"])
            sgit(["config", "remote.local.url", "../elsewhere.git"])
            expect(public_logins(repo) == {"zzowner", "zz-other"}, "the owners that the remotes name were not read")
            # ================ review round 2 and the security review: the push, the ignore test, the entries
            sgit(["update-index", "--force-remove", "docs/sub"])
            base = commit("round 2 base", fourth)

            def push(end, since=None):
                return quiet(pre_push, repo, ["refs/heads/main %s refs/heads/main %s" % (end, since or base)], None,
                             plain_opts)

            old_content = entered["ok.py"]                    # a content that the "remote" side has already
            # ---- (2) an earlier commit of the push holds a .gitignore that excuses nothing: one of the wrong
            # build, an empty one, none at all. The next commit puts the right one back and takes the file out.
            for what, content in (("one space", b" \n"), ("a comment and a line that lets everything in", b"# all\n!*\n"),
                                  ("the first line * and a line that lets everything in", b"*\n!*\n"),
                                  ("an empty file", b""), ("no .gitignore at all", None)):
                if content is None:
                    sgit(["update-index", "--force-remove", ".gitignore"])
                else:
                    stage(".gitignore", content)
                stage("docs/answers_all.csv", b"a,b\n")
                bad = commit("came in past the hooks", base)
                stage(".gitignore", ignore_text)
                sgit(["update-index", "--force-remove", "docs/answers_all.csv"])
                good = commit("the next commit takes it out again", bad)
                rc, printed = push(good)
                expect(rc == 1 and " ignore-file:" in printed and " ignored-file:" in printed and "of this push" in printed,
                       "--pre-push let a file through that an earlier commit brought with a .gitignore that is %s" % what)
            # a line of the right build in the earlier commit: no finding, and a note that names the file
            stage(".gitignore", ignore_text + b"!/docs/answers_all.csv\n")
            stage("docs/answers_all.csv", b"a,b\n")
            with_line = commit("in through a line", base)
            stage(".gitignore", ignore_text)
            sgit(["update-index", "--force-remove", "docs/answers_all.csv"])
            rc, printed = push(commit("out again with its line", with_line))
            expect(rc == 0 and "note: docs/answers_all.csv came in through a line" in printed,
                   "--pre-push must let through, with a note, a file that came in through a line and went out with it")
            # the line comes one commit AFTER the file: the commit that brought the file did not let it in
            stage("docs/answers_all.csv", b"a,b\n")
            by_force = commit("the file, by force", base)
            stage(".gitignore", ignore_text + b"!/docs/answers_all.csv\n")
            sgit(["update-index", "--force-remove", "docs/answers_all.csv"])
            rc, printed = push(commit("a line for it afterwards, and the file is gone", by_force))
            expect(rc == 1 and " ignored-file:" in printed,
                   "--pre-push let a file through that came in by force because a LATER .gitignore has a line for it")
            stage(".gitignore", ignore_text)
            # ---- (3) the NAME of a file that an earlier commit brings, when its content is an old one
            with open(os.path.join(repo, ".git", PRIVATE_LIST_NAME), "w", encoding="utf-8") as fh:
                fh.write("zzlisted\n")
            copies = ["docs/answers_all.csv", "v2/coding/keep/tests.json", "docs/zzlisted_notes.md"]
            for path in copies:
                stage(path, old_content)
            copied = commit("copies of a file the remote has", base)
            for path in copies:
                sgit(["update-index", "--force-remove", path])
            rc, printed = push(commit("the copies are taken out again", copied))
            expect(rc == 1 and printed.count(" ignored-file:") == 3 and " never-list:" in printed
                   and " private-word:" in printed and "zzlisted" not in printed and "its name is not shown" in printed,
                   "--pre-push did not check the names that an earlier commit gave to a content the remote has already")
            os.remove(os.path.join(repo, ".git", PRIVATE_LIST_NAME))
            # ---- (4) the ignore test tells upper and lower case apart, and a name with a backslash is no path
            expect(ignored_paths(ignore_text, ["OK.PY", "Docs/in.md", "docs/IN.md", "ok.py", "docs/in.md"])
                   == {"OK.PY", "Docs/in.md", "docs/IN.md"},
                   "the ignore test took a name in another case for the name that a line of .gitignore lets in")
            slashed = "docs" + bs + "in.md"
            expect(ignored_paths(ignore_text, [slashed, "ok.py"]) == {slashed},
                   "the ignore test read a backslash in a name as the slash of a path")
            sgit(["config", "core.ignorecase", "true"])       # the configuration of the repository has no say
            sgit(["config", "core.excludesFile", os.path.join(repo, ".git", "info", "exclude")])
            expect(ignored_paths(ignore_text, ["OK.PY", "nothing/here.txt", "ok.py"]) == {"OK.PY", "nothing/here.txt"},
                   "the configuration of the repository changed the answer of the ignore test")
            rc, listed = sgit(["ls-tree", "-z", base])
            oid = sgit(["hash-object", "-w", "--stdin"], b"a clean line\n")[1]
            entries = [e for e in listed.split("\0") if e] + ["100644 blob %s\t%s" % (oid, slashed)]
            rc, tree = sgit(["mktree", "-z"], "".join(e + "\0" for e in entries).encode("utf-8"))
            if rc != 0 or not tree:
                out("self-test note: this git makes no tree entry with a backslash in its name - one case was not run")
            else:
                odd_commit = sgit(["commit-tree", tree, "-p", base, "-m", "an entry with a backslash in its name"])[1]
                rc, printed = quiet(check_rev, repo, odd_commit, plain_opts)
                expect(rc == 1 and " odd-name:" in printed and " ignored-file:" in printed,
                       "--rev let through a tree entry with a backslash in its name")
                rc, printed = push(odd_commit)
                expect(rc == 1 and " odd-name:" in printed, "--pre-push let through a tree entry with a backslash in its name")
            # ---- (5a) a tag of a tag: the inner tag is sent too, with its message
            sgit(["tag", "-a", "zzinner", "-m", "write to " + made_up_mail, base])
            sgit(["tag", "-a", "zzouter", "-m", "the outer tag", "zzinner"])
            outer = sgit(["rev-parse", "zzouter"])[1]
            expect(len(tag_chain(repo, outer)) == 2 and tag_chain(repo, base) == [], "a tag of a tag was not followed")
            rc, printed = quiet(pre_push, repo, ["refs/tags/zzouter %s refs/tags/zzouter %s" % (outer, base)], None, plain_opts)
            expect(rc == 1 and "2 annotated tag(s)" in printed and " email:" in printed and made_up_mail not in printed,
                   "--pre-push did not read the message of a tag that another tag names")
            # ---- (5b) an entry that is a symbolic link
            target = sgit(["hash-object", "-w", "--stdin"], b"../ok.py")[1]
            sgit(["update-index", "--add", "--cacheinfo", "%s,%s,docs/in.md" % (LINK_MODE, target)])
            rc, printed = quiet(check_index, repo, False, plain_opts)
            expect(rc == 1 and printed.count(" link:") == 1, "the index run let through an entry that is a symbolic link")
            linked = commit("a link", base)
            rc, printed = quiet(check_rev, repo, linked, plain_opts)
            expect(rc == 1 and " link:" in printed, "--rev let through an entry that is a symbolic link")
            stage("docs/in.md", entered["docs/in.md"])
            rc, printed = push(commit("the link is a file again", linked))
            expect(rc == 1 and " link:" in printed and "not its last" in printed,
                   "--pre-push let through a symbolic link that an earlier commit of the push holds")
            rc, printed = quiet(check_index, repo, False, plain_opts)
            expect(rc == 0, "the clean index of the scratch repository was refused at the end")
            # ---- "git replace" puts a clean content in the place of an object for the commands of this machine;
            # a push sends the object itself. The script must read the object.
            stage("docs/in.md", ("write to " + made_up_mail + "\n").encode("ascii"))
            dirty = sgit(["rev-parse", ":docs/in.md"])[1]
            clean = sgit(["hash-object", "-w", "--stdin"], entered["docs/in.md"])[1]
            if sgit(["replace", dirty, clean])[0] != 0:
                expect(False, "git replace could not be tried in the scratch repository")
            else:
                rc, printed = quiet(check_index, repo, False, plain_opts)
                expect(rc == 1 and " email:" in printed, "the index run read the replacement of an object, not the object")
                rc, printed = quiet(check_rev, repo, commit("an object with a replacement", base), plain_opts)
                expect(rc == 1 and " email:" in printed, "--rev read the replacement of an object, not the object")
                sgit(["replace", "-d", dirty])
            stage("docs/in.md", entered["docs/in.md"])
        # (8) a plain run in a clone: a name of this machine is a note; with --staged or --pre-push a finding
        folder = os.path.join(tmp, "plain")
        os.makedirs(folder)
        with open(os.path.join(folder, "notes.txt"), "wb") as fh:
            fh.write(b"made by zzlocaluser on zzboxname-7\n")
        globals()["machine_users"] = lambda: ["zzlocaluser"]
        globals()["machine_names"] = lambda: ["zzboxname"]
        item = [("notes.txt", "notes.txt", "notes.txt")]
        rc, printed = quiet(run, folder, item, FolderReader(folder), dict(plain_opts, names_fail=False))
        expect(rc == 0 and "note: a user name of this machine stands in 1 place(s)" in printed
               and "note: the name of this machine stands in 1 place(s)" in printed and "zzlocaluser" not in printed
               and "zzboxname" not in printed,
               "in a plain run in a clone a name of the machine must be a note, and must not be shown")
        rc, printed = quiet(run, folder, item, FolderReader(folder), dict(plain_opts, names_fail=True))
        expect(rc == 1 and " user-name:" in printed and " machine-name:" in printed and "zzlocaluser" not in printed,
               "where a commit is checked a name of the machine must be a finding")
        rc, printed = quiet(run, folder, item, FolderReader(folder), dict(plain_opts, names_fail=False, strict=True))
        expect(rc == 1, "with --strict a name of the machine must be a finding in every run")
        # (5d) a file whose NAME is a finding of any kind - here an address, then a uuid: the name is not printed
        for named in ("notes_" + made_up_mail + ".txt",
                      "run_" + "-".join(["0a1b2c3d", "1111", "2222", "3333", "0a1b2c3d4e5f"]) + ".txt"):
            with open(os.path.join(folder, named), "wb") as fh:
                fh.write(b"a clean line\n")
            rc, printed = quiet(run, folder, [(named, named, named)], FolderReader(folder), dict(plain_opts, names_fail=False))
            expect(rc == 1 and "its name is not shown" in printed and named not in printed and named[6:20] not in printed,
                   "a file name that is itself a finding was printed")
        # a control character in a name is not printed: it could draw lines of its own on the screen
        odd = "zz" + chr(27) + "[2J" + chr(13) + "name.txt"
        rc, printed = quiet(run, folder, [(odd, odd, odd)], FolderReader(folder), dict(plain_opts, names_fail=False))
        expect(rc == 1 and " odd-name:" in printed and chr(27) not in printed and chr(13) not in printed,
               "a control character in the name of a file was printed, or the name was not reported")
    finally:
        globals()["machine_users"], globals()["machine_names"] = saved_names
        if saved_env is not None:
            os.environ["REPO_GUARD_PRIVATE"] = saved_env
        remove_tree(tmp)

    # ======================== the review of 2026-12-09 (round 2) and the security review of the same day
    # ---- (1) a secret after a name that goes on behind the keyword, or has words in front of it
    for what, line in (
            ("credentials, in quotes", "credentials = " + q + "Abc123xyz" + q),
            ("DB_PASSWORD_PROD, eight characters in quotes", "DB_PASS" + "WORD_PROD = " + q + "Pr0dP4ss" + q),
            ("DB_PASSWORD_PROD, 26 characters with a ! among them", "DB_PASS" + "WORD_PROD = " + q + long_value + q),
            ("API_TOKEN_LIVE, a bare value", "API_TOKEN_LIVE=" + "ab12cd34ef56"),
            ("passwords", "pass" + "words = " + q + "Abc123xyz" + q),
            ("db_password_prod, a bare value after a colon", "db_pass" + "word_prod: " + "ab12cd34ef"),
            ("PASSWORD_FILE_CONTENT", "PASS" + "WORD_FILE_CONTENT = " + q + short_value + q),
            ("secret_for_tunnel", "secret_for_tunnel = " + q + short_value + q),
            ("my_passwd_backup", "my_pass" + "wd_backup = " + q + short_value + q),
            ("SMTP_PASSWORD_GMAIL", "SMTP_PASS" + "WORD_GMAIL=" + short_value),
            ("a name with 32 characters behind the keyword", "token_" + "a" * 25 + "_value = " + q + "ab12cd34" + q),
            ("a name that only looks like one of the harmless ones", "token_profile = " + q + "ab12cd34" + q),
            ("an option with words around the keyword", "tool --db-pass" + "word-prod " + short_value),
            ("an option in capitals with a word in front", "New-Thing -ApiToken " + q + "ab12cd34ef" + q)):
        expect("keyword-short" in kinds(line), "a secret after a name with a keyword in it was not found: %s" % what)
    expect("keyword-value" in kinds("SMTP_PASS" + "WORD_GMAIL_ACCOUNT_TWO = " + "Z9" * 14),
           "a long value after a name that goes on behind the keyword was not found")
    # the name as a string: in a subscript, as the first of two strings, in the field name of a pair of fields
    for what, line in (
            ("a subscript", "settings[" + q + "db_pass" + "word" + q + "] = " + q + "Pr0dP4ss" + q),
            ("a subscript with single quotes and a bare value", "os.environ['API_TOKEN'] = " + "ab12cd34ef"),
            ("the default of a call", "os.getenv(" + q + "DB_PASS" + "WORD" + q + ", " + q + "Pr0dP4ss" + q + ")"),
            ("a pair of two strings", "pairs = [('api_token', '" + "ab12cd34ef" + "')]"),
            ("the fields name and value", "{" + q + "name" + q + ": " + q + "db_pass" + "word" + q + ", " + q + "value" + q
             + ": " + q + "Pr0dP4ss" + q + "}"),
            ("a string with the letter b in front", "PASS" + "WORD = b" + q + "Pr0dP4ss" + q),
            ("a string with the letters rb in front, in single quotes", "api_token = rb'" + "ab12cd34ef" + "'"),
            ("quotes with a backslash in front (a string inside a string)",
             "row = " + q + "{" + bs + q + "db_pass" + "word" + bs + q + ": " + bs + q + "Pr0dP4ss" + bs + q + "}" + q),
            ("name and value with a backslash in front of each quote",
             "{" + bs + q + "name" + bs + q + ": " + bs + q + "api_token" + bs + q + ", " + bs + q + "value" + bs + q + ": "
             + bs + q + "ab12cd34ef" + bs + q + "}")):
        expect("keyword-short" in kinds(line), "a secret next to a name written as a string was not found: %s" % what)
    for line in ("row = " + q + "{" + bs + q + "pass" + "word" + bs + q + ": " + bs + q + "changeme" + bs + q + "}" + q,
                 "pass" + "word = f" + q + "{user}-{year}" + q, "token = b" + q + q):
        res = kinds(line)
        expect(not res, "a placeholder in a string inside a string was reported (%s): %s" % (", ".join(sorted(res)), line[:20]))
    for line in ("fields = [" + q + "pass" + "word" + q + ", " + q + "username" + q + ", " + q + "created" + q + "]",
                 "row.get(" + q + "token" + q + ", " + q + q + ")", "if row[" + q + "token" + q + "] == expected12:",
                 "{" + q + "name" + q + ": " + q + "max_tokens" + q + ", " + q + "value" + q + ": " + q + "4096ctx" + q + "}",
                 "d[" + q + "token" + q + "] = line.split()[0]",
                 "def check(user, pass" + "word): " + q + "one-line-docstring1" + q,
                 "# endings (token_id, PASS" + "WORD2): " + q + "tokenizer=..." + q + " names no secret"):
        res = kinds(line)
        expect(not res, "a harmless line with a name written as a string was reported (%s): %s" % (", ".join(sorted(res)), line[:20]))
    for line in ("tokenizer = " + q + "bpe32k" + q, "tokenization_mode = " + q + "v2fast" + q,
                 "tokens_per_second = rate2x4abc", "n_tokens: total3_of_run", "detokenize = " + q + "step2x" + q,
                 "pass" + "word_hash = " + q + "ab12cd34ef56" + q, "PASS" + "WORD_FILE = " + q + "conf/db1.txt" + q,
                 "secret_key_path: /run/x1/y2.pem", "pass" + "wordHash = " + q + "ab12cd34ef56" + q,
                 "tokenFilePath = " + q + "conf/t1.txt" + q, "tool --token-file conf/tok1.txt",
                 "tool --tokenizer-path conf/tok1.json"):
        res = kinds(line)
        expect(not res, "a name that holds a keyword and names no secret was reported (%s): %s" % (", ".join(sorted(res)), line[:20]))
    expect(keyword_name_is_harmless("token", "s") and keyword_name_is_harmless("TOKEN", "IZER")
           and keyword_name_is_harmless("password", "_hash") and keyword_name_is_harmless("secret", "_key_path")
           and not keyword_name_is_harmless("token", "") and not keyword_name_is_harmless("token", "secret")
           and not keyword_name_is_harmless("password", "s") and not keyword_name_is_harmless("credential", "s")
           and not keyword_name_is_harmless("password", "_profile") and not keyword_name_is_harmless("password", "_prod"),
           "the list of names that hold a keyword and name no secret is not the narrow one")

    # the rule for options walks back to the start of the name in front of a keyword. That walk has a bound:
    # without it a long run of name characters with many keywords in it took the square of its length.
    t0 = time.time()
    kinds("x " + "token_" * 8000 + " y12345678")
    took = time.time() - t0
    expect(took < 5, "a long run of name characters with keywords in it took %.0f s to check (it must take well under one)" % took)
    tried.pop()                                                # too long for the comparison below

    # ---- (7) the verdict line of a test has the shape of a password line
    for line in ("PASS: test_c12_config_parse", "pass: t05_log_parse", "PASS: tests-wtf.reverse_2", "  pass: c12_config_parse"):
        res = kinds(line)
        expect(not res, "the verdict line of a test was reported (%s): %s" % (", ".join(sorted(res)), line[:12]))
    for line in ("db_pass" + ": t05_log_parse", "PGPASS" + "=test_abc12345", "pass: " + short_value,
                 "pass = " + q + "t05_log_parse" + q):
        expect("keyword-short" in kinds(line), "a password line was taken for the verdict line of a test: %s" % line[:10])

    # ---- (6) more spellings: XML, "the password is", shapes of tokens, time zones, paths
    for kind, line in (
            ("keyword-short", "<pass" + "word>" + short_value + "</pass" + "word>"),
            ("keyword-short", "<db:DbPass" + "word enc=" + q + "no" + q + ">" + "correcthorse" + "</db:DbPass" + "word>"),
            ("keyword-short", "<ApiKey>" + "ab12cd34ef" + "</ApiKey>"),
            ("keyword-short", "<add key=" + q + "DbPass" + "word" + q + " value=" + q + short_value + q + " />"),
            ("keyword-short", "<setting name='smtp.pass" + "word' value='" + "correcthorse" + "'/>"),
            ("keyword-short", "the pass" + "word is " + short_value),
            ("keyword-short", "the pass" + "word is " + q + "correcthorse" + q),
            ("keyword-short", "login with pwd " + short_value),
            ("token", "run with ey" + "JhIjoi" + "A1b2C3d4" * 12),
            ("token", "post to https://hooks." + "slack.com/services/" + "T0AB12CD3/B0EF45GH6/" + "abcDEF123456ghiJKL789012"),
            ("token", "post to https://discord" + ".com/api/webhooks/" + "123456789012345678/" + "Ab1_" * 8),
            ("tz-offset", "at 20261207" + "T100000" + "+13" + "00"),
            ("tz-offset", "at 20261207" + "T1000" + "-05"),
            ("tz-name", "Id: Tonga" + " Standard Time"),
            ("tz-name", "TimeZone W. Europe" + " Standard Time"),
            ("tz-name", "zone: E. South America" + " Daylight Time"),
            ("abs-path", "cd /cygdrive/c" + "/work/area/bench"),
            ("user-path", "ls /cygdrive/c/" + _US + "/jdoe7/bench"),
            ("net-path", "mount smb:" + "//gpubox/share/bench"),
            ("net-path", "mount smb:" + "//admin" + "@" + "gpubox.lan/models")):
        got = check_text("made/up.txt", line, ctx, {})
        tried.append(line)
        expect(kind in {k for _, _, k, _ in got}, "rule %s did not fire on a spelling of review round 2: %s" % (kind, line[:14]))
        expect(not any("Tonga" in msg or "Europe" in msg or short_value[:4] in msg for _, _, _, msg in got),
               "a secret or the name of a time zone was shown: %s" % line[:14])
    for line in ("<pass" + "word>${DB_PASS" + "WORD}</pass" + "word>", "<pass" + "word>changeme</pass" + "word>",
                 "<token>abc</token>", "<add key=" + q + "Theme" + q + " value=" + q + "dark2blue" + q + " />",
                 "<input name=" + q + "pass" + "word" + q + " value=" + q + q + ">", "the pass" + "word is required",
                 "the pass" + "word is " + q + "<your password>" + q, "pwd && ls", "at 20261207" + "T100000Z",
                 "at 20261207" + "T100000+0000", "stamp 20261207" + "T100000", "the Standard Time of a place",
                 "Local Standard Time", "Coordinated Universal Time", "mount smb:" + "//localhost/share",
                 "mount smb:" + "//files.example.com/pub", "see /cygdrive/c/Windows/Fonts/arial.ttf", "eyJ" + "abc"):
        res = kinds(line)
        expect(not res, "a harmless line was reported (%s): %s" % (", ".join(sorted(res)), line[:24]))
    # the seed in part, and with colons or slashes between its groups
    g3b = [seed2[i:i + 3] for i in range(0, 15, 3)]
    for how, value in (("without its first digit", seed2[1:]), ("without its last digit", seed2[:-1]),
                       ("without its first three and its last two digits", seed2[3:-2]),
                       ("with colons between its groups", ":".join(g3b)), ("with slashes between its groups", "/".join(g3b))):
        data = ("value %s here\n" % value).encode("ascii")
        hit = seed_hit(data, decode(data), needles2)
        expect(hit is not None and seed2[1:-1] not in hit[1], "the seed's value was not found %s" % how)
    for value in (seed2[:9], seed2[:7] + "x" + seed2[7:], seed2[3:12]):
        data = ("value %s here\n" % value).encode("ascii")
        expect(seed_hit(data, decode(data), needles2) is None, "fewer than ten digits of the seed in a row were reported")

    # ---- (5c) binary data behind a long head of text; (5d) a name that is a finding is not printed
    behind = b"# a line of text\n" * 600 + b"PK" + bytes([3, 4, 0, 0, 8, 0]) + b"rest"
    expect(len(behind) > 9000 and decode(behind) is None, "binary data behind 9,000 bytes of text was read as text")
    expect(any(k == "binary" for _, _, k, _ in check_file("v2/coding/tasks/zz.py", behind, ctx, {}, {}, {})),
           "a file with binary data behind a head of text was not reported as binary")
    expect(printable("a" + chr(10) + "b" + chr(27) + "[0m" + chr(127)) == "a?b?[0m?", "a control character in a name would be printed")
    expect(name_is_odd("docs" + bs + "in.md") and name_is_odd("a" + chr(10) + "b") and not name_is_odd("docs/in a.md"),
           "name_is_odd() does not tell a name with a backslash or a control character from a plain one")
    expect(any(k == "odd-name" for _, _, k, _ in check_file("docs" + bs + "in.md", b"x\n", ctx, {}, {}, {})),
           "a name with a backslash was not reported")

    # ---- the anchors: a rule with an anchor must find what the plain search finds, on every made-up line
    sample = "\n".join(tried) + "\n"
    sample_low = lower_for_search(sample)
    for kind, what, rx, _literals, anchor in RULES:
        if anchor is not None:
            expect([m.span() for m in find_matches(rx, anchor, sample, sample_low)] == [m.span() for m in rx.finditer(sample)],
                   "the anchor of a rule %s (%s) finds other places than the plain search" % (kind, what[:40]))

    out("repo_guard self-test: %s (%d content rules, %d never-list patterns, %d exceptions, %d held-back lines of "
        ".gitignore compared, %d planted cases)"
        % ("OK" if state["ok"] else "FAILED", len({r[0] for r in RULES}) + EXTRA_KINDS, len(NEVER), len(ALLOW),
           held_checked,
           state["cases"]))
    return 0 if state["ok"] else 1


def main(argv):
    try:
        sys.stdout.reconfigure(errors="backslashreplace")
    except Exception:
        pass
    opts = {"strict": False, "show_allowed": False, "max": 12, "whole": True, "require_seed": False,
            "require_private": False}
    mode = "index"
    paths_from = None
    rev = None
    remote = None
    i = 0
    while i < len(argv):
        a = argv[i]
        if a == "--staged":
            mode = "staged"
        elif a == "--strict":
            opts["strict"] = True
        elif a == "--show-allowed":
            opts["show_allowed"] = True
        elif a == "--require-seed":
            opts["require_seed"] = True
        elif a == "--require-private":
            opts["require_private"] = True
        elif a == "--self-test":
            mode = "self-test"
        elif a == "--commit-identity":
            mode = "identity"
        elif a == "--pre-push":
            mode = "pre-push"
        elif a == "--remote" and i + 1 < len(argv):
            i += 1
            remote = argv[i]
        elif a == "--rev" and i + 1 < len(argv):
            i += 1
            mode, rev = "rev", argv[i]
        elif a == "--paths-from" and i + 1 < len(argv):
            i += 1
            mode, paths_from = "paths", argv[i]
        elif a == "--max-findings" and i + 1 < len(argv):
            i += 1
            opts["max"] = int(argv[i])
        else:
            out(__doc__)
            return 2
        i += 1
    if mode == "self-test":
        return self_test()
    root = HERE
    try:
        if mode == "paths":
            with open(paths_from, "r", encoding="utf-8-sig") as fh:
                paths = [ln.split("\t")[0].strip().replace("\\", "/") for ln in fh
                         if ln.strip() and not ln.startswith("#")]
            opts["whole"] = False
            return run(root, [(p, p, p) for p in paths], FolderReader(root), opts)
        rc, o, _ = git(["rev-parse", "--show-toplevel"], root)
        top = o.decode("utf-8", "replace").strip() if rc == 0 else ""
        if not top or os.path.normcase(os.path.realpath(top)) != os.path.normcase(os.path.realpath(root)):
            out("repo_guard: this folder is not the top of a git repository - nothing was checked")
            return 2
        if mode == "identity":
            return commit_identity(root)
        if mode == "rev":
            return check_rev(root, rev, opts)
        if mode == "pre-push":
            return pre_push(root, sys.stdin.read().splitlines(), remote, opts)
        return check_index(root, mode == "staged", opts)
    except Exception as e:                                   # never a traceback with data in it
        out("repo_guard: could not finish (%s) - nothing may be committed on this result" % type(e).__name__)
        return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
