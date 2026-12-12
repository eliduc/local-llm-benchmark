# -*- coding: utf-8 -*-
"""repo_guard.py - the last check before a commit of this repository. Standard library only.

It looks at the files git is about to commit - at their content as it is in the index, not
at the working folder, and at the objects themselves, not at what "git replace" may have
put in their place - and ends with exit code 1, naming file and line, when one of them

  * is on the never-list: the live seed and any text file named as a seed file; a live
    instance set of Benchmark v2.0 under any name and at any depth; a live answer folder
    (ref, wrong or accept at any depth under v2/, but not inside the three public answer
    folders) or a folder named like one; the corpus of model answers or a copy of it; a kept copy; a
    log; a cache; an editor or merge leftover; a generated page; model weights, a data
    base, an archive or a program by its extension; a file that looks like a credential or
    that programs keep passwords in (.netrc, .git-credentials, credentials*.json ...); a
    .gitignore below the top folder; a file or folder whose name begins with "results",
    whatever its extension; below the folders ref_public, wrong_public and accept_public a
    file with an extension other than py, md, sql, txt and json; the local file that names
    the copy target of a publication (publish_target*.txt); a file too large for
    GitHub; every file that .gitignore holds back with a "#HELD" line (the list HELD below
    repeats those lines on purpose);
  * is ignored by the .gitignore at the top and is there all the same (it was added by
    force). The .gitignore ignores everything and lets files in by name, so this test is
    the net behind every list of names. It is made in every mode that reads git - the
    index, a commit, a push - and it is judged by ONE file: the .gitignore at the top as it
    is in the index or in the commit. A .gitignore in a folder below, a .gitignore that was
    changed in the working folder and not staged, and the exclude files of git are not
    asked. git gives the answer in a repository of its own, made for the question, so the
    configuration of this repository and of the user has no say; upper and lower case are
    told apart on every system, as GitHub tells them apart. The build of that file is
    checked too: its first line ignores everything, a line that lets something in names
    its top folder or file in full, and the block of released seasons (between the marks
    "# >>> released seasons" and "# <<< released seasons", written by rotate.py --release
    once the design of retired seasons is applied) stands ABOVE the never-list at the end of
    the file, so that the never-list wins over it. In a push every commit that is new to the remote is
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
    files write it - also over several lines, the value on a line of its own; also with
    any of its letters written as escapes, backslash and u, U or x; also as a YAML text
    inside a string, after an escaped line end) or the fingerprint of one (live-<12 hex
    digits>, in any case, also with letters written as such escapes), in a file of any
    name. (Until the external audit of 2026-12-11, 5.3, an escaped letter was found only
    in a text that held the word set or an escape of its s, and never in a fingerprint.);
  * holds a line with
      - an absolute path under a user profile, or another absolute path that is not on the
        list of harmless ones: the drive letter in either case; folder names in any
        alphabet; a folder name with spaces when it begins with a capital letter, a digit or
        a letter that is not ASCII; also as Git Bash, WSL and Cygwin write it, with slashes
        and the drive letter as a folder; also a network path (two backslashes, host, share;
        the address smb://host/share; or //host/share with forward slashes where a string
        or a token begins - not the slashes of a URL, not a comment of code, not a web
        address that begins with two slashes directly after src=, href= or url( when its
        host has a dot and a top-level domain);
      - a name of the machine it runs on: a user name, or the name of the machine itself
        (see "Names of the machine" below);
      - an e-mail address (the address git@<host> in front of the path of a repository is
        let through);
      - a string shaped like a key or token, also the shape of a bot token (eight to ten
        digits, a colon, 35 characters), of a tunnel token (a long run of base64 that begins
        as a JSON object does), the address of a webhook of two chat services, and the
        tokens of five more services by the letters they begin with (glpat-, npm_, pypi-,
        SG., sk_live_);
      - a value after a NAME THAT HOLDS a word such as token, secret, password, passwd, pwd,
        credential, passcode or the name of a key (api_key, private_key, session_key ...),
        whatever stands in front of that word and whatever follows it in the name
        (DB_PASSWORD_PROD, credentials, secret_for_tunnel, API_TOKEN_LIVE), or one of the
        Russian words for password, token and key (in the singular), or after a name
        that ENDS with pass, pw or auth, or with _KEY in capitals (OPENAI_KEY): a long
        value; or one of ANY length in quotes (six characters or more) or bare (eight or
        more) that mixes letters and digits; or, in quotes after a password word, whatever
        it is made of. A value between two backticks is a value in quotes. A few names are
        let through (max_tokens, tokenizer, password_hash, token_file, key_path:
        keyword_name_is_harmless). The name may have a type behind it (token: str = ...),
        the value a scheme word in front (Bearer, Basic, Token). The name may be a string
        in a subscript (settings["db_password"] = ...), the first of two strings when the
        second mixes letters and digits (os.getenv("DB_PASSWORD", "VALUE")), or the field
        key or name next to a field value ({"name": "db_password", "value": ...}). A quote
        may have a backslash in front of it (a string inside a string), a string the
        letters b, r, u or f in front of it. The marks of Markdown are skipped between a
        name and its value - stars, underscores and backticks around the name, stars and
        underscores in front of the value - and so is the bar of a table row, when the
        line begins with a bar. A match that is thrown away - a harmless name, a
        placeholder, a call, a bar that belongs to no table - does not hide a name and a
        value that stand inside it: the search goes on directly behind its first character
        (echo $token | NAME=VALUE; ?max_tokens=100&NAME=VALUE). Also after an option
        (--password VALUE, -Password "VALUE", --db-password-prod VALUE, -pw VALUE, /p:VALUE,
        -u <name>:<value>), in a line of a netrc file, after the word password or pwd and a
        space (also "the password is VALUE" and "password - VALUE"), after a word such as
        token or secret and the word is (in both the word and the value may stand in bold:
        The **password** is **VALUE**), after such a word and one to three words or a note
        in brackets, then a colon, an equals sign, a dash, the word is or the bar of a table
        row (password for the server: VALUE, DB password (prod): VALUE, the token for the
        tunnel: VALUE, | Password for admin | VALUE |, also in Russian), after a key named in
        two words with a space directly before its separator (API key: VALUE, **API key:**
        VALUE, | API key | VALUE |, Encryption key = VALUE, The private key is VALUE; the
        first words: api, access, secret, private, auth, session, signing, encryption,
        master, license, client, consumer, hmac), after a secret word and the word to with a
        verb that gives the secret its value (Set the password to VALUE, Change the root
        password to VALUE, The password was changed to VALUE; the verbs set, change, reset,
        update, rotate, switch, and the Russian ones; the word may be part of a name, and
        the name may stand in backticks: Set DB_PASSWORD to VALUE, Set `DB_PASSWORD` to
        `VALUE`, the db_password was set to VALUE, Set the dbPassword to VALUE; a name that
        ends in pass, pw or auth after an underscore or a dot, or in _KEY in capitals: Set
        OPENAI_KEY to VALUE, Set DB_PASS to VALUE, Set BASIC_AUTH to VALUE; a password word
        glued to letters: Set PGPASSWORD to VALUE, Set the adminpassword to VALUE; the signs
        of a variable around the name: Set $DB_PASSWORD to VALUE, Set ${DB_PASSWORD} to
        VALUE, Set %DB_PASSWORD% to VALUE, Set $env:DB_PASSWORD to VALUE, Set
        config['db_password'] to VALUE), in quotes after
        ConvertTo-SecureString when -AsPlainText stands on its
        line (a password in plain text in a script), after ?key= or &key= in a URL, in a line that
        carries a cookie, and as XML writes it (the text of an element named as a secret; a
        name in the attribute key or name and the value in the attribute value next to it).
        A list below such a name, as YAML writes it in block style (the name and a colon on
        one line, then "- VALUE" on the lines below), has each of its items judged as a
        value after that name; of a list in brackets (JSON, the flow style of YAML) the first
        item, when it stands in quotes. A name of a key may have a dot between its two words
        (api.key, openai.api.key, app.encryption.key, secret.key, jwt.secret.key,
        play.http.secret.key: a file of Java properties, a dotted key of TOML, a flattened
        key of YAML, HOCON). Behind the secret word a name may go on behind a dot with one
        or two of these words: a place (prod, production, dev, development, stage, staging,
        test, testing, qa, uat, live, local), a version (v2, 2), and value, val, base, raw,
        plain, current, primary, secondary, default, old, new (db.password.prod,
        api.key.v2, app.token.value, secret.key.base: _DOT_TAIL_WORDS).
        A value that is wholly the name of a cipher, a hash or a way of signing (AES-256-GCM,
        argon2id, HMAC-SHA256: ALGORITHM_VALUE) is not reported: it is fixed text - when it
        stands alone. A bare one that a letter or a digit follows directly behind a comma, a
        semicolon or another sign (AES-256-GCM,VALUE), or whose next word mixes letters and
        digits (AES-256-GCM VALUE), is judged as any value (algorithm_value_alone).
        A placeholder is not reported, and a placeholder is a WHOLE known shape - never a
        first character: <...>, ${NAME}, $NAME in capitals or in letters only, $env:NAME,
        $(...), %NAME%, {{...}}, {name}, a whole value in square or round brackets, a row
        of stars, hashes, x or dots, a few words (value_is_placeholder has the list), and
        the letters a token of a service begins with followed by nothing but a row of x,
        stars, zeros or dots (hf_xxxxxxxxxxxxxxxxxxxx, sk-proj-xxxx...; also for the rule of
        the shapes of tokens).
        So a hash as crypt writes it, a stored password with its scheme in braces in front
        of it ({noop}..., {SSHA}... - also inside the braces of YAML in flow style), and a
        password that only begins with one of those signs are reported;
      - a user name and a password inside a URL;
      - an IPv4 or IPv6 address that is not a loopback or documentation address or a
        netmask;
      - a time or a date with a time-zone offset other than Z or +00:00, also as git stores
        a date (seconds, a space, the offset), as four digits after a name such as tz or
        timezone, and after a timestamp in the basic form without colons; also an offset
        written out directly behind a time that is BUILT, where format fields stand in the
        place of its digits (%H:%M:%S, T10:%02d:%02d, {:02d}:{:02d}, ${hh}:${mm}, HH:mm:ss
        and then the offset) or one field stands for the whole time (%sT%s and then the
        offset); and the name of a
        time zone, as the zone data base writes it (Region/City) and as Windows writes it
        (words that end in Standard Time or Daylight Time);
      - a uuid, a path below a folder that a coding assistant keeps in a user profile, or a
        host of the site's domain other than the public site.
    The NAME of a file is checked with the same rules as its lines; a name that is a finding
    is not printed (the file is named by its number in the list). A file with a zero byte
    anywhere in it is not a text file and is refused, because its content cannot be checked;
    so is a file that is neither valid UTF-8 nor UTF-16 or UTF-32 with a byte-order mark
    (compressed data need not hold a zero byte). A text file in another encoding needs an
    entry of the kind binary in ALLOW; no file of the repository needs one;
  * holds a word of the private list, in its content or in its name. That list - names of
    people, accounts, machines and other projects that must not appear - is NOT in the
    repository: it is read from the file repo_guard_private.txt in the git directory (.git;
    in a linked worktree also the git directory that all worktrees share) when that file
    exists. One entry per line; "note: <word>" makes an entry that is counted and reported
    but does not fail. A word is found also when digits are glued to it (name2026, 7name),
    and inside a name in camelCase, where a word of that name begins or ends (myNameHere,
    HTTPName, MYNAMEHere). The names of the machine are searched for in the same way.

Every exception is written down in ALLOW below, with the reason. An exception that matched
nothing is reported, so the list cannot rot unseen - except an entry that serves the history
(a line of a file as it was in an earlier commit, which only a check of the whole history
reads; its reason begins with "(history)"). A harmless line that has the shape of a
finding (a version number of four parts, a matrix product written with @) needs such an
entry, or another spelling.

    python -B repo_guard.py              every file in the index
    python -B repo_guard.py --staged     only the files the next commit adds or changes
                                         (this is what the hooks pre-commit and
                                         pre-merge-commit run)
    python -B repo_guard.py --rev REV    every file of the commit REV, read from the commit
    python -B repo_guard.py --pre-push [--remote NAME] [--remote-url ADDRESS]
                                         for the hook pre-push: it reads the hook's lines
                                         from standard input. What is new to the remote? For
                                         a branch that the remote has, git names the commit
                                         at its remote end. For a branch or tag that the
                                         remote calls new, the remote itself is asked what
                                         it has (git ls-remote --refs ADDRESS, 60 seconds at
                                         most), and only the commits it names count as
                                         known. The remote-tracking refs of the clone are
                                         not asked: after "git remote set-url", or when the
                                         repository at the address was made anew, they
                                         still name the old commits, and a first push to the
                                         new place sends the whole history. If the remote
                                         cannot be asked the script ends with exit code 2:
                                         see that "git ls-remote --refs <remote>" answers,
                                         then push again. Without --remote and --remote-url
                                         every commit of a new branch counts as new.
                                         The script then checks, for every branch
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
             --require-private  the same for the private word list; a list that holds no
                                entry that fails (it was emptied) is a FAILURE too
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
A contributor whose account or computer name IS an ordinary word of the files could not
commit with the hooks installed. The way out is the variable REPO_GUARD_MACHINE_NAMES=note
in the environment of the git command: the names are still searched for, and each place is
counted and reported as a note, not as a finding - in the files, in the name and address of
a commit, in a message and in the name of a branch. The script prints that the variable is
set, so the hooks do. On the workstation the variable is NOT followed, and the script says
so: there a name of the machine is always a finding. Nothing else is checked less.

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
    (-p VALUE, -pVALUE); when it stands on the line after its keyword (but as an item of a
    YAML list below the name it is found), or its opening quote is not closed on the same
    line; in a list in brackets, when it is not the first item or stands bare; in a YAML
    list, when the line of the name holds more than the name and a colon (an anchor &x,
    a tag !x), when the name is a key named in two words (API keys:, Private keys:; the
    list is read below a name in one piece, api_keys:) or an item is a mapping (- value:
    VALUE); as a key of YAML nested below another key (api: and then key: VALUE on the
    line below: only the name on the line of the value counts); and when no telling
    word stands in front of it at all, unless it has the shape of a known token or stands
    in quotes in ConvertTo-SecureString with -AsPlainText on its line (within 200
    characters). Between a telling word and the colon, equals sign, dash, word is or bar
    of a table row in front of its value one to three words (each of at most 20 characters, without a colon, an
    equals sign, a quote, a bracket, a bar, a comma or a semicolon) and one note in
    brackets (at most 30 characters) may stand - password for the server: VALUE, DB
    password (prod): VALUE; with more words, a longer word or note, or no white space
    behind the separator the value is not found. There a bare value with an equals
    sign in it is taken for a setting (token limit: num_predict=-1), and a number with
    the unit of a count or a size, or a range of such numbers, for a count (token budget
    for context: 32k-128k). A bare value (no quotes) is read up to the next
    white space, quote, comma, semicolon or closing bracket: a password with one of those
    signs among its first eight characters is found only in quotes. A bare value is taken
    for code, and not reported, when a round or square bracket stands in it directly after
    a letter, a digit, a dot or a closing bracket (a call, an index), and when it begins
    with a bracket that is still open at its end and is closed later on its line (a list,
    an expression in brackets).
    The search goes back into a match that was thrown away only within a budget for each
    LINE (eight times the length of the line, plus 256 characters): in ONE line that holds
    very many harmless names with long values, a name and a value at its end may be
    passed. Earlier lines do not use up the budget of a later one.
    A password that has the WHOLE shape of a placeholder is not reported: the word
    password, secret, changeme and the like; $NAME in capitals or in letters only;
    anything between < and >, between braces, or - as the whole value - between square or
    round brackets; a row of stars, hashes, x or dots.
    In Markdown: a table whose HEAD names the column (a row that holds the value and no
    keyword); a value that is not in the cell directly behind the cell of its name; a row
    that does not begin with a bar; a cell more than a thousand characters into its line;
    more than three marks between a name and its value; a word in italics that is written
    with underscores in front of the word is (_token_ is ...); a tag of HTML between a name
    and its value (<b>Password:</b> ...).
    The Russian words are known in the singular only, and not when a Cyrillic letter
    touches them. A name that ends in key is the name of a secret only in capitals after an
    underscore (OPENAI_KEY) or with one of the listed first words (api_key, private_key,
    api.key); sort_key, cache_key and the bare word key are not. Written as two words with a space,
    a key name is known only with those first words (and secret) and only directly in
    front of its separator, a dash, is or was: Deploy key: VALUE and SSH key: VALUE are not
    found, and with words between the name and the colon (Private key for the server:
    VALUE) only api key and access key are known. The word to hides the value unless one
    of the verbs set, change, reset, update, rotate or switch (or a Russian verb for change,
    set or reset) stands in front of the secret word or directly in front of to, with at
    most three words between the pieces: Make the password VALUE is found (the word
    password and a space), but the password for the box goes to VALUE is not, and neither
    is Set the password for the admin user to VALUE (four words). A word with an
    apostrophe is no such word (Reset the admin's password to VALUE). The secret word may
    be part of a name there (DB_PASSWORD, dbPassword), with at most three pieces in front
    of it and one word glued to it - in camelCase, or in letters of one case in front of
    password, passwd, passphrase and passcode only (PGPASSWORD); a word glued so to token,
    secret, pwd or a key name (githubtoken, OLDPWD) is not known, nor is a name that ends in
    pass, pw or auth behind a hyphen (db-pass), one that ends in key in small letters
    (openai_key) or goes on behind such a short word (DB_PASS_PROD), and a dot behind the
    secret word (Set db.password.prod to VALUE). A colon behind to is not known (Set
    DB_PASSWORD to: VALUE). In the other rules of prose (the word and a space, the word is,
    a few words and a colon) the secret word must stand alone: The DB_PASSWORD is VALUE
    and DB_PASSWORD for the server: VALUE are not found (a name is found before its own
    colon or equals sign: DB_PASSWORD: VALUE). An arrow is no separator anywhere (API
    key -> VALUE, Password set -> VALUE). After token,
    secret or a key name a value that stands behind a space only is not found (Use the
    token VALUE for the API; Use token `VALUE`; The secret VALUE): only after a password
    word is a space enough - the word alone, not a name that holds it. So a value behind a
    NAME and a space only is not found either: the command lines setx OPENAI_API_KEY
    VALUE, setx DB_PASSWORD "VALUE" and aws configure set aws_secret_access_key VALUE, and
    a line of Java properties written with a space (db.password VALUE, api.key VALUE).
    The name of an algorithm hides a value behind it and a word that does not mix letters
    and digits (Encryption key: AES-256-GCM and VALUE). In the query of a URL only key= is
    added to the names with a keyword (?token=, ?api_key=); of a cookie line only the first
    pair is looked at. A value between HTML escapes of a quote (the entity quot) is not
    found. A hash as crypt writes it is found only after a keyword, not alone in a line of
    a password file.
    A name is not seen as the name of a secret when more than 32 characters follow the
    keyword in it; when it is one of the names that are let through - so a real secret in
    a variable called api_tokens, token_file or password_hash passes; and when it ends
    with pass, pw or auth and goes on (passport, pw_main). A dot behind the secret word is
    known only before the words of _DOT_TAIL_WORDS (prod, v2, value, base ...): a name
    such as db.password.admin, api.key.header or secret.key.id is not the name of a
    secret, and neither is a dot behind pass, pw or auth (db.pass.prod). After the bare word pass a bare
    value that looks like the name of a test (test_x, t05_x) is taken for a verdict line.
    In XML only two forms are known: the text of an element, and the attribute value next
    to an attribute key or name. A password after the words "password is" is found like
    one after "password": in quotes, or bare when it mixes letters and digits.
    The address of a webhook is found for two chat services only; a token of a service
    whose tokens have no known shape is found only after a keyword.
    An id written as 32 hex digits without hyphens (an account id) is not looked for: a
    hash has the same shape. A uuid with hyphens is found.
  * A listed word glued to letters of the same case (namebackup, NAMEBACKUP, mynamehere)
    is not found - in camelCase it is; neither is a word spelled with look-alike letters of
    another alphabet. A short listed word inside camelCase is found wherever a word of a
    name begins with it (an entry "old" in myOldFile): keep the entries specific.
  * A live instance set whose head was edited so that it names neither the set live nor
    live-<12 hex digits>, under a name that .gitignore lets in, is not found. Neither is a
    head written as a table (CSV), as YAML with the field set not at the start of its
    line, as a call with named arguments (dict(benchmark=..., set=...)), or with letters
    written as HTML entities or percent escapes.
    Below ref_public, wrong_public and accept_public a copy of live answers in a file
    with one of the five extensions cannot be told from a public answer.
  * A path is not found when it has one folder only; when a folder name with spaces begins
    with a small letter; when it is written as Git Bash writes it with a drive letter in
    capitals and fewer than three folders; a network path written with forward slashes
    behind a letter, a digit, a colon or another sign that does not begin a string or a
    token (x//host/share, scheme://host/share other than smb:, cifs:, afp:, nfs:), one
    whose host is a word of a usage line (server, host, localhost), and one whose host has
    a dot and a top-level domain of letters directly after src=, href=, srcset=, action=,
    poster=, cite=, data= or url( - there it is taken for a web address that begins with
    two slashes (src="//cdn.host.net/lib.js"). An absolute path of a Unix system is found only under a home
    folder (/home/<name>, /Users/<name>): /srv/..., /opt/..., /root/..., /Volumes/<name>/...
    and the like are not looked for.
  * An IPv4 address directly after a letter or a hyphen is reported only when it belongs to
    a private network; an IPv6 address directly after a word and a colon only when it has
    four or more groups. The hardware address of a network card is not looked for.
  * A time zone written as an abbreviation (CET, PST) or as a number of hours in code; a
    Windows zone name that does not end in Standard Time, Daylight Time or Summer Time; the
    name of a zone of the zone data base in small letters (region/city). An offset behind
    a built time is found only directly behind one of the known format fields (a percent
    field, a field in braces, a shell variable, the letters mm or ss): not behind the call
    of a function, and not when it is itself put together from pieces. Behind a field that
    stands for the whole time, an offset with a minus sign, or one without its colon, is
    found only when the letter T stands in front of the field.
  * A contributor who sets REPO_GUARD_MACHINE_NAMES=note is not stopped by a name of the
    own machine in a file: that is the purpose of the variable. On the workstation it is
    not followed.
  * Binary data that is written as text (base64, a hex dump) is read as text: an archive
    in that form is not seen as one. A file with a zero byte in it, and a file that is
    not UTF-8, is refused.
  * In a push, a tree entry is checked when a commit that is new to the remote adds or
    changes it, or when the end of a pushed branch holds it. A file that came in through
    a line of .gitignore of the right build and went out again with its line is let
    through with a note: it stays in the history, and a person must look at it.
    What the remote has already is what the remote says at the moment of the push (git
    ls-remote): a commit that reached the remote earlier, past the hooks, is not looked at
    again unless it is new to the place that is pushed to. git applies the settings
    url.<base>.insteadOf to the address that is asked: when they map the push address to
    ANOTHER repository that holds the history (two rewrites that someone set on purpose),
    that one is asked, its history counts as known, and only the tree at the end and the
    commits new to it are checked. The line "it names N branch(es) and tag(s)" counts the
    different commits that the refs of the remote name, not the refs: two refs on one
    commit count once.
  * The hooks run the repo_guard.py of the working folder. A commit that changes this
    script, a hook or install_hooks.py - a new exception, a changed rule - is judged by its
    own new version. The script prints a note when such a file is among those it checks:
    read the diff.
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
import zlib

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
    # a folder wrong or accept at ANY depth under v2/, as ref above - but not inside one of the three public
    # answer folders, which hold such folders of their own (v2/agentic/ref_public/ag01/wrong/...)
    (r"(^|/)v2/(?:(?!(?:ref|wrong|accept)_public/)[^/]+/)*(?:wrong|accept)/", "live answer folders of a v2.0 suite"),
    (r"(^|/)v2/[^/]+/(?:ref|wrong|accept)(?!_public/)[^/]*/",
     "under v2/<suite>/ only ref_public, wrong_public and accept_public may be answer folders: this one is a live "
     "answer folder or a copy of one"),
    (r"(^|/)_work[^/]*/", "a work folder of a generator (it can hold a live set)"),
    (r"\.(?:jsonl|ndjson)", "rows of model answers (the corpus, a copy of it, or rows of a v2.0 run)"),
    (r"(^|/)results[^/]*(/|$)", "a name that begins with results: the corpus of model answers, or a copy of it, "
                                "whatever its extension"),
    # The three *_public folders are let in whole by .gitignore (a line that ends in /**). Their files have
    # five extensions and no other; rows of answers under one more extension would enter with a plain git add.
    (r"(^|/)(?:ref|wrong|accept)_public/(?!(?:.*/)?[^/]+\.(?:py|md|sql|txt|json)$)",
     "below ref_public/, wrong_public/ and accept_public/ a file has the extension py, md, sql, txt or json: this "
     "one has another, or none"),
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
    # the local file that gives publish.ps1 its copy target holds the name of a machine. The .gitignore
    # ignores it, and the ignore test would refuse it - until a commit adds a line "!/publish_target..." to
    # .gitignore. Here no line of .gitignore has a say. (The entry a few lines above, of commit a96ec38, takes
    # the names that END in .txt; this one also takes a copy whose name goes on, publish_target.local.txt.old.
    # The first entry that matches gives the reason.)
    (r"(^|/)publish_target[^/]*\.txt", "the local file that names the copy target of a publication (the name "
                                        "of a machine), or a copy of it"),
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
#    No pattern can match across a line end - but the two live-set rules: the head of a live set may be
#    written over several lines (JSON and YAML allow that), so they let line ends stand between its pieces.
# --------------------------------------------------------------------------------------------
_NAME = r"[^\\/\s\"'<>|,;:)`*=]+"
_US = "Us" + "ers"
_HM = "ho" + "me"
_HEX = "0123456789abcdefABCDEF"
# The Russian words for password, token and key, in the forms of the singular (the plural speaks of many:
# the number of tokens of a text). No Cyrillic letter may touch the word: the word for key is also the
# middle of the words for exception and for conclusion. They are written with escapes, so that this file
# stays plain ASCII.
_RU_LETTER = "[\u0430-\u044f\u0451]"
_RU_P = "\u043f\u0430\u0440\u043e\u043b"                       # the stem of the word for password
_RU_T = "\u0442\u043e\u043a\u0435\u043d"
_RU_K = "\u043a\u043b\u044e\u0447"
_RU_P_WORD = _RU_P + "(?:\u044c|\u044f|\u044e|\u0435\u043c|\u0435)"
_RU_T_WORD = _RU_T + "(?:\u0430|\u0443|\u043e\u043c|\u0435)?"
_RU_K_WORD = _RU_K + "(?:\u0430|\u0443|\u043e\u043c|\u0435)?"
_KEYWORDS_RU = ("(?<!" + _RU_LETTER + ")(?:" + _RU_P_WORD + "|" + _RU_T_WORD + "|" + _RU_K_WORD + ")"
                "(?!" + _RU_LETTER + ")")
# A key name may have an underscore, a hyphen or a DOT between its two words, or nothing: api_key, api-key, apiKey, and
# api.key as a file of Java properties, a dotted key of TOML or a flattened key of YAML writes it (openai.api.key=VALUE).
_KEYWORDS = (r"token|api[_\-.]?key|apikey|secret|password|passwd|passphrase|pwd|bearer|authorization|credential"
             r"|access[_\-.]?key|" + _KEYWORDS_RU)
# every word of _KEYWORDS begins with one of these
_KEYWORD_LITERALS = ("token", "api", "secret", "pass", "pwd", "bearer", "authorization", "credential", "access",
                     _RU_P, _RU_T, _RU_K)
_KEYWORD_ANCHOR = ("literals", _KEYWORD_LITERALS, None)
# The rules for a value of any length know two classes of keywords.
#   The LONG ones: a name that HOLDS one of them names a secret, whatever stands in front of the keyword
#   and whatever goes on behind it - DB_PASSWORD_PROD, credentials, passwords, secret_for_tunnel,
#   API_TOKEN_LIVE, my_passwd_backup. They are the words of _KEYWORDS, passcode, and the names of keys
#   (private_key, auth_key, session_key, signing_key, encryption_key, master_key, license_key, client_key,
#   consumer_key, hmac_key, secret_key - each also with a dot between its two words: secret.key, jwt.secret.key,
#   play.http.secret.key). Up to 32 more characters of the name may follow the keyword, and then up to two
#   pieces behind a DOT, each one of the words of _DOT_TAIL_WORDS (db.password.prod, api.key.v2, secret.key.base).
#   A short list of names is let through: keyword_name_is_harmless() has it, with the reason.
#   The SHORT ones: "pass" where no letter stands in front of it (pass, db_pass), at the end of a name in
#   capitals (PGPASS) or glued to one of a few words (dbpass, mypass, userpass); "pw" where no letter or
#   digit stands in front of it (pw, db_pw); auth where no letter stands in front of it (auth, _auth,
#   basic_auth). After one of them a longer word is the usual thing (passport, passed, pwm, author), so
#   the name must END there, or go on with one of the few endings of _NAME_END.
#   Also SHORT: the word KEY at the end of a name in capitals, after an underscore (OPENAI_KEY, HF_KEY,
#   STRIPE_KEY2). In small letters such a name is too often the key of a table (sort_key, cache_key).
_GLUED_PASS = "".join("(?<=%s)|" % w for w in ("db", "my", "user", "usr", "admin", "root", "ssh", "ftp", "smtp",
                                               "mail", "sql", "pg", "redis", "app", "web", "api", "wifi",
                                               "vpn", "new", "old"))[:-1]
_KEYWORDS_LONG = (_KEYWORDS + r"|passcode"
                  r"|(?:private|auth|session|signing|encryption|master|licen[sc]e|client|consumer|hmac|secret)[_\-.]?key")
_KEYWORDS_SHORT = (r"(?<![A-Za-z])pass|(?-i:(?<=[A-Z])PASS)|(?:" + _GLUED_PASS + r")pass"
                   r"|(?<![A-Za-z0-9])pw|(?<![A-Za-z])auth|(?-i:(?<=[A-Z0-9]_)KEY)")
_KEYWORD_NAME_LITERALS = _KEYWORD_LITERALS + ("pw", "auth", "private", "session", "signing", "encryption", "master",
                                              "licen", "client", "consumer", "hmac", "key")
# A key named in TWO WORDS, with a space or a tab between them: API key, Access key, Secret key, Private key, Encryption
# key, and the others whose first word stands here. Written with an underscore or a hyphen (api_key, private-key) the
# same name holds a LONG keyword. The first words are those of the names of keys above, and secret.
_KEY_FIRST_WORDS = r"api|access|secret|private|auth|session|signing|encryption|master|licen[sc]e|client|consumer|hmac"
_KEY_FIRST_LITERALS = ("api", "access", "secret", "private", "auth", "session", "signing", "encryption", "master",
                       "licen", "client", "consumer", "hmac")
_KEY_SPACED = r"(?:" + _KEY_FIRST_WORDS + r")[ \t]{1,2}key"
# The words of the two rules of the word to: "Set the password to VALUE", "The password was changed to VALUE".
#   _TO_SECRET  a word that names a secret: the password words, token, secret, credentials, a key named in one word
#               (apikey, api_key, private-key, api.key) or in two words (_KEY_SPACED), and the Russian words for
#               password, token and key; and the END of a name: pass, pw or auth after a letter or a digit and an
#               underscore or a dot (DB_PASS, SMTP_PASS, DB_PW, BASIC_AUTH, db.pass), and KEY in capitals after an
#               underscore (OPENAI_KEY, STRIPE_KEY), each perhaps with one or two digits behind it (HF_KEY2) - and
#               the name ends there (DB_PASS_THROUGH, passport and author are no such names)
#   _TO_NAME_HEAD, _TO_NAME_TAIL
#               the rest of a NAME that holds such a word, as setup notes name a variable: in front of the word up to
#               three pieces of letters and digits, each followed by an underscore, a hyphen or a dot (DB_PASSWORD,
#               OPENROUTER_API_KEY, db.password), and then one word glued to it in camelCase (dbPassword,
#               GitHubToken) or, in front of password, passwd, passphrase and passcode only, glued in letters of one
#               case (PGPASSWORD, dbpassword, adminpassword); behind the word up to three pieces, each after an
#               underscore or a hyphen or as a word in camelCase (HF_TOKEN_PROD, passwordProd). Each piece has at most
#               20 characters, so no match has more than _TO_NAME_HEAD_MAX characters in front of the word. The name
#               ends there: a name that goes on with small letters (tokenizer, MAX_TOKENS, passwordless) is not such
#               a name, and one that ends in hash, file or path (DB_PASSWORD_FILE, passwordFile) is let through as
#               everywhere (keyword_name_is_harmless, the group tail). The name may stand in backticks, in bold or in
#               italics: _TO_MARKS.
#   _TO_FRONT, _TO_BACK
#               the signs with which a shell, a batch file or a program names a variable, around the name: $NAME,
#               ${NAME}, %NAME%, $env:NAME, and a subscript (config['db_password'], os.environ["DB_PASSWORD"]). In
#               front of the name they are part of the first rule of to only: the second rule begins at the name.
#   _TO_VERB    a verb that gives a secret its value: set, change, reset, update, rotate, switch (with their endings),
#               and the stems of the Russian verbs for change, set and reset (pomenyat, smenit, izmenit, ustanovit,
#               sbrosit)
#   _TO_WORD    the word to, and the Russian word that stands in its place (na)
_TO_SECRET = (r"password|passwd|passphrase|pwd|passcode|token|secret|credentials?|apikey|(?:" + _KEY_FIRST_WORDS +
              r")[_\-.]key|" + _KEY_SPACED + r"|" + _KEYWORDS_RU +
              r"|(?<=[A-Za-z0-9][_.])(?:pass|pw|auth)[0-9]{0,2}(?![A-Za-z0-9_\-])"
              r"|(?-i:(?<=[A-Z0-9]_)KEY)[0-9]{0,2}(?![A-Za-z0-9_\-])")
_TO_SECRET_LITERALS = ("pass", "pwd", "pw", "token", "secret", "credential", "key") + _KEY_FIRST_LITERALS + (_RU_P, _RU_T,
                                                                                                         _RU_K)
_TO_NAME_HEAD = (r"(?:[A-Za-z0-9]{1,20}[_\-.]){0,3}(?:(?-i:[A-Za-z][A-Za-z0-9]{0,19}(?=[A-Z][a-z]))"
                 r"|[A-Za-z0-9]{1,20}(?=pass(?:word|wd|phrase|code)))?")
_TO_NAME_HEAD_MAX = 3 * 21 + 20
_TO_NAME_TAIL = r"(?P<tail>(?:[_\-][A-Za-z0-9]{1,20}|(?-i:[A-Z][a-z0-9]{1,19})){0,3})(?![A-Za-z0-9_\-])"
_TO_NAME_CHARS = frozenset("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_-.")
_TO_MARKS = r"[*_`]{0,3}"
_TO_FRONT = r"(?:\$env:|\$\{|[$%]|[A-Za-z_][A-Za-z0-9_.]{0,30}\[[\"']?)?"
_TO_BACK = r"(?:[\"']?\]|[}%])?"
_RU_VERB_STEMS = ("\u043f\u043e\u043c\u0435\u043d\u044f", "\u0441\u043c\u0435\u043d", "\u0438\u0437\u043c\u0435\u043d",
                  "\u0443\u0441\u0442\u0430\u043d\u043e\u0432", "\u0441\u0431\u0440\u043e")
_TO_VERB = (r"set|sets|setting|change[sd]?|changing|reset(?:s|ting)?|update[sd]?|updating|rotate[sd]?|rotating"
            r"|switch(?:e[sd]|ing)?|(?<!" + _RU_LETTER + ")(?:" + "|".join(_RU_VERB_STEMS) + ")" + _RU_LETTER + "{0,5}")
_TO_VERB_LITERALS = ("set", "chang", "reset", "updat", "rotat", "switch") + _RU_VERB_STEMS
_TO_WORD = r"(?:to|\u043d\u0430)"
# one word of prose between the pieces of such a rule: at most 20 characters, no colon, equals sign, quote, bracket,
# bar, comma or semicolon
_PROSE_WORD = r"[^\s:=()\[\]{}<>\"'`|,;]{1,20}"
_KEYWORD_NAME_ANCHOR = ("literals", _KEYWORD_NAME_LITERALS, None)
# what may follow a SHORT keyword in a name: pass_value, pw_id, PASS2 - and then the name ends
_NAME_END = r"(?:[_\-]?(?:key|id|secret|value|val|str|string))?\d{0,2}(?![A-Za-z0-9_])"
# what may follow a LONG keyword in a name: the rest of the name, whatever it is; and then up to two pieces behind a
# DOT, as a file of Java properties or a flattened key of YAML names the copy of a secret for one place or one version:
# db.password.prod, api.key.v2, app.token.value, secret.key.base. Behind a dot only these words keep the name a name of
# the secret: the name of a place (prod, dev, test ...), a version (v2, 2), and value, val, base, raw, plain, current,
# primary, secondary, default, old, new. Any other word behind a dot names something about the secret, not the secret
# (token.issuer, api.key.header.name, token.endpoint, secret.name), and such a name is not taken.
_DOT_TAIL_WORDS = (r"prod|production|dev|development|stage|staging|test|testing|qa|uat|live|local|v[0-9]{1,3}|[0-9]{1,3}"
                   r"|value|val|base|raw|plain|current|primary|secondary|default|old|new")
_NAME_TAIL_MAX = 32
_NAME_TAIL = (r"(?P<tail>[A-Za-z0-9_\-]{0,%d}(?:\.(?:%s)(?![A-Za-z0-9])){0,2})(?![A-Za-z0-9_\-])"
              % (_NAME_TAIL_MAX, _DOT_TAIL_WORDS))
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
# The marks of Markdown are skipped: a name may stand in bold, in italics or as code (**Password:** x,
# `password`: x), and so may its value (Password: **x**). Up to three marks after the name and up to three
# in front of the value - a fixed bound, so the rule stays linear in the length of a line. In front of
# the value only * and _ are skipped: a value in backticks is a value in quotes (_QUOTED).
# The bar of a table row is a separator too (| password | x |): the group bar. check_text() takes such
# a match only when its line begins with a bar, so the pipe of a command line is no separator - and a match
# that it does not take hides nothing: the search goes on behind the first character of that match (Rescan),
# so the NAME=VALUE behind a pipe is tried on its own.
_MD_MARKS = r"[*_`]{0,3}"
# The same for the rules "the word password, a space, a value" and "the word token, the word is, a value":
# the word may stand in bold or in italics, and so may the value (The **password** is **x**). A backtick
# is not skipped behind the word: `password` `argument` is two pieces of code, not a name and its value.
_MD_BOLD = r"[*_]{0,3}"
_SEPARATOR = (r"(?:" + _Q + r")?\]?" + _MD_MARKS + r"[ \t]*(?::=|=>|[:=]|(?P<bar>\|))[ \t]*[*_]{0,3}[ \t]*")
# a word that names the kind of a credential may stand in front of the value: Authorization: Basic <value>
_SCHEME = r"(?:(?:Bearer|Basic|Token|Digest)[ \t]+)?"
# a value in quotes: everything up to the closing quote, six characters or more, no white space. The
# letters that a language puts in front of a string (b"...", r'...', f"...") and a backslash in front of
# the quote may stand before it. A value between two backticks is a value in quotes: that is how a value
# is written in Markdown.
# A bare value: the whole run of eight characters or more up to the next white space, quote, comma, semicolon
# or closing bracket; it does not begin with a second sign of an operator (==, =>, =~, ||). A word in
# braces may stand in front of the run and belongs to the value: {SSHA}..., {noop}... is how a directory
# and a framework write a stored password.
_QUOTED = (r"(?:[bBrRuUfF]{0,2}\\?\"" + _SCHEME + r"(?P<val>[^\s\"]{6,})\"|[bBrRuUfF]{0,2}\\?'" + _SCHEME +
           r"(?P<val2>[^\s']{6,})'|`" + _SCHEME + r"(?P<val3>[^\s`]{6,})`)")
_BARE_RUN = r"(?![=>~|])(?:\{[^\s{}\"'`]{1,16}\}[^\s\"'`,;)\]}]{4,}|[^\s\"'`,;)\]}]{8,})"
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
# After a word that names a secret and a few words of prose a bare value that is a number - with a unit of a
# count or a size, or a range of such numbers - is a count, not a secret: "token budget for context: 32k-128k".
PROSE_NUMBER = re.compile(r"[0-9][0-9.,]*(?:k|K|M|B|G|ms|s|%)?(?:[\-/~x][0-9][0-9.,]*(?:k|K|M|B|G|ms|s|%)?){0,4}")
# A value that is WHOLLY the name of a cipher, a hash or a way of signing names how a secret is made, not the secret:
# "Encryption key: AES-256-GCM", "Change the password hashing to argon2id", "signing_key: HMAC-SHA256". Such a name is
# fixed text, never random, so no secret hides behind this list; a value with anything more in it is judged as before
# (AES-256-GCM-<random>). A dot, a comma, a semicolon or a colon at its end is not counted.
ALGORITHM_VALUE = re.compile(
    r"(?:aes|camellia|aria|sm4)(?:[\-_]?(?:128|192|256))?(?:[\-_](?:gcm|cbc|ctr|ccm|ecb|ofb|cfb|xts|siv|ocb|kw))?"
    r"|x?chacha20(?:[\-_]poly1305)?|salsa20|rsa(?:[\-_](?:oaep|pss))?(?:[\-_]?(?:1024|2048|3072|4096|8192))?"
    r"|(?:hmac[\-_]?)?(?:sha[\-_]?(?:1|224|256|384|512)|sha3[\-_](?:224|256|384|512)|md5|blake2[bs]?|blake3)"
    r"|(?:hs|rs|es|ps)(?:256|384|512)|ed(?:25519|448)|x(?:25519|448)|ecdsa(?:[\-_]p?(?:256|384|521))?"
    r"|(?:secp|prime)(?:192|224|256|384|521)[rk]1|argon2(?:id|i|d)?|pbkdf2(?:[\-_](?:hmac[\-_])?sha(?:1|256|512))?"
    r"|bcrypt|scrypt", re.I)
_LOCAL_PART_CHARS = frozenset("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789._%+-")
# one folder or file name of a Windows path without a space, and one with spaces (Local LLMs, OneDrive -
# Personal, Documents and Settings). A name with spaces begins with a capital letter, a digit or a letter
# that is not ASCII, and a path separator must follow it: so the text after an escaped line end in a string
# ("%s:" + backslash + "n next line" + backslash + "t") is not taken for a folder.
_SEG = r"[\w.$\-]+"
# a field that a program fills in with the digits of a time: %02d, %d, %S, %02ld, %tT, %1$tH (printf and
# strftime in several languages: flags, a position, one to three letters), ${ss}, {ss}, {:02d}, {0:D2},
# {{ss}} (a template, str.format, a shell), $ss (a shell). Each alternative begins with a fixed character
# and has a bound on its length.
_TIME_FIELD = (r"(?:%[\-0-9.$]{0,6}[A-Za-z]{1,3}|\$\{[^{}\s]{0,32}\}|\{\{[^{}\s]{0,32}\}\}|\{[^{}\s]{0,32}\}"
               r"|\$[A-Za-z_][A-Za-z0-9_]{0,31})")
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
    # the same network path with forward slashes: two slashes, a host, a slash, a share. Windows, Python and
    # Git Bash take //host/share for \\host\share. Only where a string or a token BEGINS: at the start of a
    # line, after white space, a quote, a backtick, an equals sign, an opening bracket, a comma or an angle
    # bracket. So the slashes of a URL (a colon stands in front of them: https://host/x, s3://bucket/key) and a
    # comment of code (a space follows the slashes: // note) are no network path. The host begins with a
    # letter and has three characters or more, as above.
    ("net-path", "a network path written with forward slashes (//host/share)", re.compile(
        r"//(?<![^\s\"'`=(\[{,<>]//)(?P<host>[A-Za-z][A-Za-z0-9_.$\-]{2,})/(?P<share>[A-Za-z0-9$][A-Za-z0-9_.$\-]*)"),
     ("//",), None),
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
        r"|discord(?:app)?\.com/api/webhooks/[0-9]{8,}/[A-Za-z0-9_\-]{20,}"
        # the tokens of five more services, each by the fixed letters it begins with
        r"|glpat-(?<![A-Za-z0-9]glpat-)[A-Za-z0-9_\-]{20,}|npm_(?<![A-Za-z0-9]npm_)[A-Za-z0-9]{30,}"
        r"|pypi-(?<![A-Za-z0-9]pypi-)[A-Za-z0-9_\-]{50,}"
        r"|SG\.(?<![A-Za-z0-9]SG\.)[A-Za-z0-9_\-]{16,}\.[A-Za-z0-9_\-]{16,}"
        r"|[sr]k_live_(?<![A-Za-z0-9][sr]k_live_)[A-Za-z0-9]{16,}"),
     ("hf_", "sk-", "ghp_", "gho_", "ghs_", "ghu_", "github_pat_", "akia", "xox", "private key", "ssh-", "eyj",
      "aiza", "hooks.slack.com", "/api/webhooks/", "glpat-", "npm_", "pypi-", "sg.", "k_live_"), None),
    # a LONG value after a name that holds a keyword: no list of harmless names is asked here. A backtick
    # is a quote, and the stars of Markdown around the name or in front of the value are skipped.
    ("keyword-value", "a long value after a word such as token, key or password", re.compile(
        r"(?:" + _KEYWORDS + r")[\w\-]{0,%d}[\"'`*]{0,3}[ \t]*[:=][ \t]*\*{0,3}[ \t]*[\"'`]?" % _NAME_TAIL_MAX
        + _SCHEME + r"(?P<val>[A-Za-z0-9+/_\-]{24,}={0,2})", re.I),
     _KEYWORD_LITERALS, _KEYWORD_ANCHOR),
    # a value of ANY length after a name that holds a LONG keyword (DB_PASSWORD_PROD, credentials,
    # api_key_value) or ends with a SHORT one (db_pass, pw, PGPASS); keyword_name_is_harmless() has the
    # names that are let through ("tokenizer=...", "max_tokens=...", "password_hash=...").
    # The value stands in quotes (six characters or more) or bare (eight or more);
    # keyword_value_is_harmless() says which values are reported. The kind is still called
    # keyword-short: until 2026-12-09 the rule stopped at 23 characters.
    # A value in quotes may also be the first item of a list in brackets, as JSON and the flow style of
    # YAML write it ("passwords": ["VALUE", ...]); a list as YAML writes it in block style, one item per
    # line below the name, is read by yaml_list_items().
    ("keyword-short", "a value after a name that holds a word such as token, key, secret or password", re.compile(
        _KEYWORD_IN_NAME + _ANNOTATION + _SEPARATOR + r"(?:(?:\[[ \t]*)?" + _QUOTED + r"|" + _BARE + r")", re.I),
     _KEYWORD_NAME_LITERALS, _KEYWORD_NAME_ANCHOR),
    # a key named in two words with a space between them (API key, Private key, Encryption key: _KEY_SPACED), directly
    # followed by its separator - a colon, an equals sign or the bar of a table row, as above (also with the marks of
    # Markdown and the closing quote of a name: **API key:** VALUE, "API key": "VALUE"), or a dash, the word is or the
    # word was - and then a value: "API key: VALUE", "| API key | VALUE |", "The encryption key is VALUE". The value is
    # judged as after a name with a keyword: it must mix letters and digits, and not be a placeholder or a call.
    ("keyword-short", "a value after the name of a key written in two words (API key: VALUE)", re.compile(
        r"(?<![A-Za-z0-9_\-.])(?P<kw>" + _KEY_SPACED + r")s?(?![A-Za-z0-9_\-])(?:" + _SEPARATOR + r"|" + _MD_MARKS +
        r"[ \t]+(?:-|is|was|are|[\u2014\u2013])[ \t]+[*_]{0,3})(?:(?:\[[ \t]*)?" + _QUOTED + r"|" + _BARE + r")", re.I),
     ("key",), ("literals", _KEY_FIRST_LITERALS, None)),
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
    # the word password (or pwd, or the Russian word), a space and a value: bare (it mixes letters and
    # digits) or in quotes; the word "is" or "was" or a dash may stand between them (the password is VALUE,
    # password - VALUE)
    ("keyword-short", "a value after the word password and a space", re.compile(
        r"(?<![A-Za-z0-9_\-.])(?P<kw>password|passwd|passphrase|pwd|(?<!" + _RU_LETTER + ")" + _RU_P_WORD +
        "(?!" + _RU_LETTER + r"))" + _MD_BOLD + r"[ \t]+(?:(?:is|was|[\u2014\u2013\-])[ \t]+)?"
        + _MD_BOLD + r"(?:" + _QUOTED + r"|(?P<bare>" + _BARE_RUN + r"))", re.I),
     ("pass", "pwd", _RU_P), ("literals", ("pass", "pwd", _RU_P), None)),
    # a word that names a secret, then the word "is" or "was" or a long dash, then a value: "the tunnel token
    # is `VALUE`". The value is reported when it mixes letters and digits (the group mixed says so).
    ("keyword-short", "a value after a word such as token or secret and the word is", re.compile(
        r"(?<![A-Za-z0-9_\-.])(?P<kw>token|secret|api[_\- ]?key|access[_\- ]?key|passcode|credentials?"
        r"|(?<!" + _RU_LETTER + ")" + _RU_T_WORD + "(?!" + _RU_LETTER + r"))" + _MD_BOLD +
        r"[ \t]+(?:is|was|[\u2014\u2013])(?P<mixed>)[ \t]+" + _MD_BOLD + r"(?:" + _QUOTED + r"|(?P<bare>" + _BARE_RUN + r"))", re.I),
     ("token", "secret", "api", "access", "passcode", "credential", _RU_T),
     ("literals", ("token", "secret", "api", "access", "passcode", "credential", _RU_T), None)),
    # a word that names a secret, then ONE TO THREE WORDS or a note in brackets, then a colon, an equals sign, a
    # dash or the word is, then a value - how a note is written in prose and in Markdown: "password for the
    # server: VALUE", "DB password (prod): VALUE", "the token for the tunnel: VALUE", "Root password on the box -
    # VALUE", "The password of admin is VALUE", and the same in Russian. A word has at most 20 characters and holds
    # no colon, equals sign, quote, bracket, bar, comma or semicolon; the note in brackets has at most 30. Marks of
    # Markdown may stand around the word and in front of the value. White space must follow the separator: a colon
    # glued to the next word is the colon of an address or of a time ("token for https://..."). The value is
    # judged as after a name with a keyword: in quotes after a password word it is reported whatever it is made
    # of; else it must mix letters and digits, and not be a whole placeholder or a call. In this rule a bare value
    # with an equals sign in it is a setting, not a secret ("token limit: num_predict=-1"), and a number with the
    # unit of a count is a count (PROSE_NUMBER); check_text() knows the rule by its empty group prose. In a row of a
    # table the bar between two cells is the separator (| Password for admin | VALUE |), as in the rule above.
    # Every piece has a fixed bound, so the time stays linear.
    ("keyword-short", "a value after a word such as password or token, a few words and a colon", re.compile(
        r"(?<![A-Za-z0-9_\-.])(?P<kw>password|passwd|passphrase|pwd|passcode|token|secret|api[_\- ]?key"
        r"|access[_\- ]?key|credentials?|(?<!" + _RU_LETTER + ")(?:" + _RU_P_WORD + "|" + _RU_T_WORD + "|"
        + _RU_K_WORD + ")(?!" + _RU_LETTER + r"))(?![A-Za-z0-9_\-])" + _MD_BOLD +
        r"(?:(?:[ \t]+[^\s:=()\[\]{}<>\"'`|,;]{1,20}){1,3}(?:[ \t]*\([^()\r\n]{1,30}\))?"
        r"|[ \t]*\([^()\r\n]{1,30}\)(?:[ \t]+[^\s:=()\[\]{}<>\"'`|,;]{1,20}){0,3})"
        + _MD_MARKS + r"(?P<prose>)(?:[ \t]*(?::|=|[\u2014\u2013]|(?P<bar>\|))|[ \t]+(?:-|is|was)(?=[ \t]))[*_]{0,3}[ \t]+"
        + _MD_BOLD + r"(?:" + _QUOTED + r"|" + _BARE + r")", re.I),
     ("pass", "pwd", "token", "secret", "api", "access", "credential", _RU_P, _RU_T, _RU_K),
     ("literals", ("pass", "pwd", "token", "secret", "api", "access", "credential", _RU_P, _RU_T, _RU_K), None)),
    # a value behind a word that names a secret and the word to, with a verb that gives the secret its value: "Set the
    # password to VALUE", "Change the root password to `VALUE`", "Reset the token for the bot to VALUE" (the verb in
    # front, up to three words between it and the secret word and up to three between that word and to), and "The
    # password was changed to VALUE", "the token has been reset to VALUE" (the verb directly in front of to, up to three
    # words between the secret word and the verb). The verbs: set, change, reset, update, rotate, switch, and the Russian
    # verbs for change, set and reset with the Russian word for to (_TO_VERB, _TO_WORD). The value is judged as in the
    # rule above (the empty group prose): in quotes after a password word whatever it is made of; else it must mix
    # letters and digits, and a setting (an equals sign in it) or a count (32k-128k) is not reported.
    # The secret word may be part of a NAME, and the name may stand in backticks: "Set DB_PASSWORD to VALUE", "Set
    # `DB_PASSWORD` to `VALUE`", "the db_password was set to VALUE", "Set the dbPassword to VALUE" (_TO_NAME_HEAD,
    # _TO_NAME_TAIL, _TO_MARKS); a name that ends in a short secret word ("Set OPENAI_KEY to VALUE", "Set DB_PASS to
    # VALUE": _TO_SECRET), a password word glued to letters ("Set PGPASSWORD to VALUE"), and the signs of a variable
    # around the name ("Set $DB_PASSWORD to VALUE", "Set %DB_PASSWORD% to VALUE", "Set config['db_password'] to VALUE":
    # _TO_FRONT, _TO_BACK). The second rule begins where its name begins: its anchor walks back from the secret
    # word over the characters of a name, at most _TO_NAME_HEAD_MAX of them.
    ("keyword-short", "a value after the words set (change, reset ...) the password (token, key) to", re.compile(
        r"(?<![A-Za-z0-9_\-.])(?:" + _TO_VERB + r")(?![A-Za-z0-9_\-])[*_]{0,3}(?:[ \t]+" + _PROSE_WORD + r"){0,3}?[ \t]+"
        + _TO_MARKS + _TO_FRONT + _TO_NAME_HEAD + r"(?P<kw>" + _TO_SECRET + r")" + _TO_NAME_TAIL + _TO_BACK + _TO_MARKS +
        r"(?:[ \t]+" +
        _PROSE_WORD + r"){0,3}?[ \t]+" + _TO_WORD + r"[ \t]+(?P<prose>)" + _MD_BOLD + r"(?:" + _QUOTED + r"|" + _BARE +
        r")", re.I),
     _TO_SECRET_LITERALS, ("literals", _TO_VERB_LITERALS, None)),
    ("keyword-short", "a value after a word such as password or token and the words changed to (set to, reset to ...)",
     re.compile(
        r"(?<![A-Za-z0-9_\-.])" + _TO_NAME_HEAD + r"(?P<kw>" + _TO_SECRET + r")" + _TO_NAME_TAIL + _TO_BACK + _TO_MARKS +
        r"(?:[ \t]+" + _PROSE_WORD + r"){0,3}?[ \t]+[*_]{0,3}(?:" + _TO_VERB + r")[*_]{0,3}[ \t]+" + _TO_WORD +
        r"[ \t]+(?P<prose>)" + _MD_BOLD + r"(?:" + _QUOTED + r"|" + _BARE + r")", re.I),
     _TO_VERB_LITERALS, ("literals", _TO_SECRET_LITERALS, _TO_NAME_CHARS, _TO_NAME_HEAD_MAX)),
    # PowerShell makes a secure string of a password with ConvertTo-SecureString; the option -AsPlainText says
    # that the password stands in the script as plain text: ConvertTo-SecureString "VALUE" -AsPlainText -Force.
    # The value in quotes is reported whatever name it is given (also behind -String, and behind the options);
    # a variable or a placeholder is not. check_text() asks that -AsPlainText stands on the same line, near the
    # call (the empty group plain): without it the string is an encrypted one, not the password.
    ("keyword-short", "a password in plain text in a script (ConvertTo-SecureString \"...\" -AsPlainText)", re.compile(
        r"ConvertTo-SecureString(?P<plain>)(?:[ \t]+-(?:AsPlainText|Force|String)(?![A-Za-z0-9_\-])){0,3}[ \t]+"
        + _QUOTED, re.I),
     ("convertto-securestring",), ("literals", ("convertto-securestring",), None)),
    # a key in the query of a URL: ?key=VALUE, &key=VALUE. (?token=, ?api_key= and the like are names with
    # a keyword in them: the rules above find those.)
    ("keyword-short", "a value after ?key= or &key= in a URL", re.compile(
        r"[?&](?P<kw>key)=(?P<bare>[^\s\"'`&#,;)\]}]{8,})", re.I),
     ("?key=", "&key="), ("literals", ("?key=", "&key="), None)),
    # a line that carries a cookie: Cookie: name=VALUE (the same in Set-Cookie). The first pair is looked at.
    ("keyword-short", "a value in a Cookie line", re.compile(
        r"(?<![A-Za-z0-9_])(?P<kw>cookie):[ \t]*[A-Za-z0-9_.\-]{1,64}=(?P<bare>[^\s\"'`,;)\]}]{8,})", re.I),
     ("cookie:",), ("literals", ("cookie:",), None)),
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
    # user:password@host, and a long mixed name with no password (a token that is used as the user name).
    # The password may hold any sign but a slash, an @, a quote or white space.
    ("url-credentials", "a user name and a password, or a token, inside a URL", re.compile(
        r"://(?<=[A-Za-z0-9+.\-]://)(?P<user>[^\s/:@\"'<>]*)(?::(?P<pw>[^\s/@\"']+))?@(?=[A-Za-z0-9\[])"),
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
    # a time that is BUILT, and an offset written out directly behind it. The digits of the time are not in
    # the file - a format field stands in their place - but the offset is: "T10:%02d:%02d" and the offset,
    # "%H:%M:%S" and the offset, "{:02d}:{:02d}" and the offset, "HH:mm:ss" and the offset. The rules above
    # want digits in front of the offset and saw none of these. Two shapes: a colon, a field, the offset;
    # or a field, a colon, two digits (and once more a colon and two digits), the offset. A fraction of a
    # second, a space or an apostrophe may stand in front of the offset. Every piece has a fixed bound.
    ("tz-offset", "a time built from format fields, with a time-zone offset other than Z or +00:00", re.compile(
        r"(?::(?:" + _TIME_FIELD + r"|(?i:mm|ss)(?![A-Za-z0-9_]))|" + _TIME_FIELD + r":\d{2}(?::\d{2})?)"
        r"(?:[.,](?:\d{1,9}|[A-Za-z]{1,9}|" + _TIME_FIELD + r"))?[ ']?(?P<off>[+\-]\d{2}:?\d{2})(?![0-9:])"),
     (":",), None),
    # the whole time as ONE field, and the offset written out directly behind it: "%sT%s" and the offset,
    # "{date}T{time}" and the offset. A plus sign, two digits, a colon, two digits directly behind a field
    # is an offset. A minus sign is taken for one only when the letter T of a timestamp stands in front of
    # the field: a percent field, a minus sign and such digits are the end of a span more often than an offset.
    # Behind that T and a field the offset may also be written without its colon (four digits).
    ("tz-offset", "a time-zone offset other than +00:00 written out directly behind a format field", re.compile(
        _TIME_FIELD + r"(?P<off>\+\d{2}:\d{2})(?![0-9:])|T" + _TIME_FIELD + r"(?P<off2>[+\-]\d{2}:?\d{2})(?![0-9:])"),
     # (a match holds a colon, or it begins with the letter T and the first sign of a field)
     (":", "t%", "t{", "t$"), None),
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
    # White space INCLUDING line ends may stand on both sides of the colon: JSON written over lines
    # ("set":, a line end, "live") is the same head; so are the escapes of a line end, a tab and a carriage
    # return inside a string (backslash n, t, r). (A run of white space follows one word set and ends at the
    # colon or the quote: the time stays linear.)
    ("live-set", "the head of a live instance set (the field set with the value live)", re.compile(
        r"set(?<=[\"']set)\\?[\"'](?:[ \t\r\n]|\\[ntr])*:(?:[ \t\r\n]|\\[ntr])*\\?[\"']live(?=\\?[\"'])", re.I),
     ("live",), None),
    # the same field as YAML, TOML or an INI file writes it: at the start of a line (after spaces, or after
    # the hyphen of a list), the word set, a colon or an equals sign, the word live, and the line ends
    # there or goes on with a comma, a closing brace or a comment. The value may stand on a line of its
    # own below the name, indented (set:, a line end, "  live" - YAML reads that as one field), with empty
    # lines between. A line may also begin behind an escaped line end, as in a YAML text inside a string
    # ("benchmark: v2.0" + backslash + "nset: live"). The anchor: the pattern is tried where the run of
    # spaces, hyphens and quotes in front of a word set begins.
    ("live-set", "the head of a live instance set (the field set with the value live)", re.compile(
        r"(?:(?<![^\n])|(?<=\\n))[ \t]*(?:-[ \t]+)?[\"']?set[\"']?[ \t]*[:=][ \t]*"
        r"(?:(?:\r?\n[ \t]*)*\r?\n[ \t]+)?[\"']?live[\"']?[ \t]*(?=[,}#\r\n]|$|\\[nr])", re.I),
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
# What stands where a password or a key would stand. A placeholder is a WHOLE known shape, never a first
# character: a value that only BEGINS as a placeholder does - "$2b$12$..." (a hash as crypt writes it),
# "{SSHA}...", "#Kd8...", "*Kd8...", "(Kd8..." - is a value.
#   a field that a template, a shell or a build tool fills in (_PLACEHOLDER_FIELD):
#       <...>   ${{...}}   ${NAME}   $(...)   $env:NAME   $NAME in capitals (digits and _ allowed)
#       $name in letters only (also $cred.Password)   $1   %NAME%   %(name)s   %1   %s   {{...}}   {name}
#   a whole value in square or round brackets: [redacted], (none)
#   a row of one sign: ****, ####, xxxx, ....    a word between rows of stars: ***REMOVED***
#   one of the words of _PLACEHOLDER_WORDS
# A value that is made of such fields and of signs between them, with no letter and no digit outside the
# fields ({user}-{year}, ${USER}:${PASS}), is a placeholder too. Punctuation at the end of the value (a full
# stop, a closing bracket, the stars of Markdown) is not counted.
_PLACEHOLDER_WORDS = (r"none|null|true|false|redacted|changeme|change_me|example|placeholder|password|passwd|pass"
                      r"|pwd|pw|secret|token|unknown|n/a")
_PLACEHOLDER_FIELD = (r"<[^<>]*>|\$\{\{[^{}]*\}\}|\$\{[^{}]*\}|\$\([^()]*\)"
                      r"|\$(?i:env|script|global|local|using):[A-Za-z_][A-Za-z0-9_]*(?![A-Za-z0-9_])"
                      r"|\$[A-Z_][A-Z0-9_]*(?![A-Za-z0-9_])|\$[A-Za-z_]+(?:\.[A-Za-z_]+)*(?![A-Za-z0-9_])"
                      r"|\$[0-9](?![A-Za-z0-9_])|%[A-Za-z_][A-Za-z0-9_]*%|%\([A-Za-z_][A-Za-z0-9_]*\)[a-z]"
                      r"|%[0-9*]|%[A-Za-z](?![A-Za-z0-9_%])|\{\{[^{}]*\}\}|\{[^{}]*\}")
_PLACEHOLDER_FIELD_RX = re.compile(_PLACEHOLDER_FIELD)
_PLACEHOLDER_WHOLE = re.compile(r"(?:" + _PLACEHOLDER_FIELD + r"|\[[^\[\]]*\]|\([^()]*\)|\*+|#+|[xX]+|\.+"
                                r"|\*{2,}[A-Za-z_\-]+\*{2,}|(?i:" + _PLACEHOLDER_WORDS + r"))")
_PLACEHOLDER_TRAIL = ".,;:)]}|*_`"                # what may stand behind a placeholder and is not counted
PLACEHOLDER_MAX = 256                            # a longer value is no placeholder (and the test stays cheap)
# A placeholder in the shape of a token, as a setup guide shows one: the fixed letters that a token of a service begins
# with (those of the rule "a string shaped like a key or token"), then nothing but a row of ONE sign - x or X, a star,
# a zero or a dot: hf_xxxxxxxxxxxxxxxxxxxx, sk-xxxxxxxxxxxxxxxxxxxxxxxx, ghp_ and 36 x, AKIA and 16 X. The row may be
# split by an underscore, a hyphen or a dot (github_pat_xxxx_xxxx, SG.xxxx.xxxx), and one or two short words of small
# letters (with two digits at most) and a hyphen may stand in front of it (sk-proj-xxxx, sk-ant-api03-xxxx). A real
# token is random: it is never such a row. A row with any other character in it is no placeholder (hf_xxxx7).
_TOKEN_PLACEHOLDER = re.compile(
    r"(?:hf_|sk-|gh[posu]_|github_pat_|AKIA|xox[abprs]-|glpat-|npm_|pypi-|SG\.|[sr]k_live_|AIza)"
    r"(?:[a-z]{2,8}(?:[0-9]{2})?-){0,2}"
    r"(?:[xX]+(?:[_\-.][xX]+)*|\*+(?:[_\-.]\*+)*|0+(?:[_\-.]0+)*|\.+)")
# a bare value as it goes on behind a closing bracket, up to the next white space, quote, comma or semicolon
_BARE_REST = re.compile(r"[^\s\"'`,;]{0,80}")
# a bare value that is a call or an index: a bracket directly after a name, a dot or a closing bracket
_CALL_OR_INDEX = re.compile(r"[\w.\])][(\[]")
_CLOSING_BRACKET = {"(": ")", "[": "]", "{": "}"}


def value_is_placeholder(value):
    """True when the WHOLE value is a placeholder: one of the shapes listed above."""
    if not value or len(value) > PLACEHOLDER_MAX:
        return False
    v = value
    for _ in range(5):                            # the value, and the value without up to four signs at its end
        if _PLACEHOLDER_WHOLE.fullmatch(v) or _TOKEN_PLACEHOLDER.fullmatch(v):
            return True
        if len(v) < 2 or v[-1] not in _PLACEHOLDER_TRAIL:
            break
        v = v[:-1]
    rest = _PLACEHOLDER_FIELD_RX.sub("", value)
    return rest != value and not any(c.isalnum() for c in rest)


AFTER_VALUE_MAX = 200                            # how much of the line behind a bare value is looked at
TABLE_ROW_MAX = 1000                             # how far in front of a cell the bar that begins its row is looked for


def in_table_row(text, pos):
    """True when the line of `pos` begins with a bar, as a row of a Markdown table does (after spaces, or
    after the > of a quoted block). Only TABLE_ROW_MAX characters in front of pos are looked at - a bound,
    so that a file of one long line costs no more than its length; a cell further into its line than that
    is not taken for one."""
    a = text.rfind("\n", max(0, pos - TABLE_ROW_MAX), pos)
    if a < 0 and pos > TABLE_ROW_MAX:
        return False
    return text[a + 1:pos].lstrip(" \t>").startswith("|")


def plain_text_option_near(text, start, end):
    """True when the option -AsPlainText stands on the line of a call of ConvertTo-SecureString (the match from
    start to end): in the match itself, or within AFTER_VALUE_MAX characters in front of it or behind it - a
    bound, so that a long line costs no more than its length."""
    before = text[max(0, start - AFTER_VALUE_MAX):start].rpartition("\n")[2]
    behind = text[end:end + AFTER_VALUE_MAX].partition("\n")[0]
    return "-asplaintext" in (before + text[start:end] + behind).lower()


# A web address that begins with two slashes (it takes the scheme of the page: src="//cdn.host.net/lib.js") is no
# network path when it stands where HTML or CSS put an address - directly after src=, href=, srcset=, action=,
# poster=, cite= or data= (no space, as HTML writes an attribute), or after url( - AND its host has a dot and a
# top-level domain of letters. A host without a dot (two slashes, nas01, a slash, photos) stays a finding even there.
WEB_ADDRESS_BEFORE = re.compile(r"(?:(?<![A-Za-z0-9_\-])(?:src|href|srcset|action|poster|cite|data)=[\"']?"
                                r"|url\([ \t]*[\"']?)$", re.I)
WEB_HOST = re.compile(r"[A-Za-z0-9\-]\.[A-Za-z]{2,24}$")


def net_path_is_web_address(text, start, host):
    """True for //host/... in a place where HTML or CSS put an address, with a host that has a top-level
    domain: a web address, not a share."""
    return WEB_HOST.search(host) is not None and WEB_ADDRESS_BEFORE.search(text[max(0, start - 16):start]) is not None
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


def is_password_word(keyword):
    """A word after which a value in quotes is a password whatever it is made of."""
    low = keyword.lower()
    return low in PASSWORD_WORDS or low.startswith(_RU_P)


def bracket_left_open(value):
    """-> the closing bracket that a bare value still waits for, or None. The value begins with a bracket,
    and that bracket is not closed inside the value itself: "(Get-Thing2" waits for ")", "[a1" for "]".
    A stored password with its scheme in front ({noop} or {SSHA}, then the secret) waits for nothing: its
    brace is closed in front of the secret. A brace that stands later on the line then closes something
    else - the braces of a YAML mapping in flow style around the name and the value - and excuses nothing."""
    closing = _CLOSING_BRACKET.get(value[:1])
    if closing is None:
        return None
    depth = 0
    for c in value:
        if c == value[0]:
            depth += 1
        elif c == closing:
            depth -= 1
            if depth == 0:
                return None
    return closing


_SIGNS_AFTER_VALUE = "\"'`)]},;.:"


def algorithm_value_alone(after):
    """after: what follows a bare value on its line. A bare value ends at a comma, a semicolon or a closing bracket, so
    a value that BEGINS with the name of an algorithm could hide the rest of a secret behind it (AES-256-GCM,VALUE;
    AES-256-GCM VALUE). True when nothing of that kind follows: the line ends there, or only signs (a comma, a closing
    bracket or quote ...) stand between the name and the next white space, and the next word is no value - it does not
    mix letters and digits in eight characters or more, or it is itself the name of an algorithm ("AES-256-GCM, rotated
    every 90 days", "RS256 or ES256"). Only that one word is looked at: AES-256-GCM and VALUE is not found."""
    rest = after.rstrip("\r")
    glued = len(rest) - len(rest.lstrip(_SIGNS_AFTER_VALUE))
    if glued < len(rest) and not rest[glued].isspace():
        return False                              # a letter or a digit glued behind a sign: AES-256-GCM,VALUE
    word = rest[glued:].split(None, 1)[0] if rest[glued:].strip() else ""
    word = word.strip(_SIGNS_AFTER_VALUE + "([{")
    if len(word) < 8 or not (re.search(r"[A-Za-z]", word) and re.search(r"[0-9]", word)):
        return True
    return ALGORITHM_VALUE.fullmatch(word) is not None


def keyword_value_is_harmless(keyword, value, how, after=""):
    """how: "quoted" (the value stood in quotes or backticks), "bare" (it did not), "property" (bare, after
    /p:), "pair" (it must mix letters and digits to be reported: the second of two strings, ("name",
    "value"), or a value after "token is") or "password" (it stood where only a password can stand: after
    the user name of -u, or in a netrc line). after: what follows a bare value on its line.

    A placeholder is never reported: value_is_placeholder() says what one is - a whole known shape. A bare
    value ends in front of a closing bracket, so it is taken together with what follows it up to the next
    white space: "${DB_PASSWORD" and "}" are the placeholder ${DB_PASSWORD}.
    A value in quotes after a password word, and a value in a password place, is reported whatever it is
    made of - but not a row of digits in a password place (-u 1000:100000 names a user and a group). Every
    other value is reported when it mixes letters and digits. A bare value is code, not a value, when it is
    a call or an index (a bracket directly after a name: getpass.getpass(, tokens[0) or begins with a bracket
    that is still open at the end of the value and is closed later on its line ((Get-Thing2 x), [a1, b2]:
    bracket_left_open()); the value of /p: with an equals sign is a property of a build tool
    (/p:Name=Value). A value that is wholly the name of an algorithm (AES-256-GCM, argon2id) is not reported:
    ALGORITHM_VALUE - when it stands alone (algorithm_value_alone())."""
    full = value
    if how in ("bare", "property") and after:
        full = value + _BARE_REST.match(after).group(0)
    if value_is_placeholder(full):
        return True
    if ALGORITHM_VALUE.fullmatch(value.rstrip(".,;:")) and algorithm_value_alone(after):
        return True
    if how == "password":
        return value.isdigit()
    if how == "quoted" and is_password_word(keyword):
        return False
    if how in ("bare", "property"):
        if _CALL_OR_INDEX.search(value):
            return True
        closing = bracket_left_open(value)
        if closing is not None and closing in after:
            return True
    if how == "property" and "=" in value:
        return True
    return not (re.search(r"[A-Za-z]", value) and re.search(r"[0-9]", value))


def keyword_name_is_harmless(keyword, tail):
    """keyword: the LONG keyword that was found in a name; tail: what the name goes on with behind it.
    True for the few names that hold a keyword and name no secret: _TOKEN_TAIL_NO_SECRET and
    _TAIL_NO_SECRET say which, and why. The pieces behind a dot (_DOT_TAIL_WORDS: .prod, .v2) are not looked at:
    db.password_file.prod is a file name as password_file is."""
    tail = tail.partition(".")[0]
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
#    An entry whose reason begins with HISTORY_ONLY serves the HISTORY: a file as it was in an earlier commit,
#    which a check of the whole history (--rev of that commit; a first push to a new place) reads. The tree of
#    today does not hold its line, so the note "matched nothing" is not printed for it.
# --------------------------------------------------------------------------------------------
HISTORY_ONLY = "(history) "
_SHA256 = r"[0-9a-f]{64}"
_VERSION4 = r"[0-9]\.[0-9]\.[0-9]\.[0-9]"
_SET_LIVE = r"set\\?[\"'][ \t]*:[ \t]*\\?[\"']live"
ALLOW = [
    ("keyword-value", "gen_tests_all.py", _SHA256,
     "the SHA-256 of a frozen prompt; the word before it is the task id t24_tokenizer"),
    ("keyword-value", "selftest_coding_tests.py", _SHA256,
     "the same SHA-256 of the frozen prompt of t24_tokenizer"),
    ("keyword-short", "publish_gate.py", r"<name>-31b",
     "the head of the publish gate names a wrong refusal of its own: the word token, a colon and the name of a "
     "model with a digit in it. The example is written with a placeholder in the place of the name; a "
     "placeholder with letters and digits behind it is no whole placeholder, so the line has the shape of a "
     "finding. The entry is tied to that sentence",
     r"\(\"tok" + r"en: <name>-31b\"\)"),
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
    # ---- (2026-12-10) the history: two made-up self-test lines of this script as it was in commits 67ed5fa and
    #      a96ec38 (lines 2840 and 3282 there, 2843 and 3285). The rules of round 4 find them - the head of a live
    #      set behind an escaped line end, a network path with forward slashes - and every check of the whole
    #      history reads them. Today's script writes such lines in pieces. Each entry is tied to the path, to the
    #      matched text and to the WHOLE old line, so the same text in any other line or file stays a finding.
    #      (The patterns are put together from pieces, so that these lines are no findings themselves.)
    ("live-set", "repo_guard.py", r"se" + r"t: live",
     HISTORY_ONLY + "a made-up self-test line of this script as it was in commits 67ed5fa and a96ec38: the head of "
     "a live set as YAML inside a string, which the self-test had to find",
     r'^[ \t]*\("live-set", "benchmark: v2\.0\\nse' + r't: live\\nseed: x\\n"\),[ \t]*\r?$'),
    ("net-path", "repo_guard.py", r"/" + r"/gpubox/share",
     HISTORY_ONLY + "a made-up self-test line of this script as it was in commits 67ed5fa and a96ec38: a made-up "
     "host in a share as a URL, which the self-test had to find",
     r'^[ \t]*\("net-path", "mount smb:" \+ "/' + r'/gpubox/share/bench"\),[ \t]*\r?$'),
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


def is_guard_file(path):
    """The files of the guard itself: the script, the three hooks, the script that installs them. A commit
    that changes one of them is judged by its own new version, so run() says when one is among the files."""
    return path in ("repo_guard.py", "tools_repo/install_hooks.py") or path.startswith("tools_repo/hooks/")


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


# The block of RELEASED seasons that rotate.py --release will write into .gitignore (the design of retired
# seasons, 2026-12-09, question Q17): the lines that let the answers of a released season in stand between
# these two marks. In .gitignore the last line that matches a path wins, so the block must stand ABOVE the
# never-list at the end of the file: then a seed file, a kept copy, bytecode, a log or a credential below a
# released folder is still ignored. ignore_shape_problems() checks that; while the marks are not in the
# file there is nothing to check.
RELEASED_OPEN = "# >>> released seasons"
RELEASED_CLOSE = "# <<< released seasons"
NEVER_BLOCK_LINES = ("seed_live*", "*seed*.txt", "*.bak", "*.pyc", "*.log", ".env", "*.pem", "*.key", "id_rsa*",
                     "*token*.txt", ".netrc", ".git-credentials", "credential*.json", "cookies*.txt")


def released_block_problems(lines):
    """lines: the lines of a .gitignore. -> messages: the marks of the block of released seasons are there
    and the block does not stand above every line of NEVER_BLOCK_LINES (or the marks are not one pair)."""
    stripped = [ln.strip() for ln in lines]
    opens = [n for n, ln in enumerate(stripped, 1) if ln.startswith(RELEASED_OPEN)]
    closes = [n for n, ln in enumerate(stripped, 1) if ln == RELEASED_CLOSE]
    if not opens and not closes:
        return []
    if len(opens) != 1 or len(closes) != 1 or opens[0] > closes[0]:
        return ["the marks of the block of released seasons (%r, then %r) must stand in it once each, in this "
                "order" % (RELEASED_OPEN, RELEASED_CLOSE)]
    probs = []
    for need in NEVER_BLOCK_LINES:
        where = [n for n, ln in enumerate(stripped, 1) if ln == need]
        if not where or where[-1] < closes[0]:
            probs.append("line %d, the end of the block of released seasons, does not stand above the line %s of the "
                         "never-list%s: the never-list must come after the block, so that it wins over it"
                         % (closes[0], need, " (the file has no such line)" if not where else ""))
    return probs


def ignore_shape_problems(data):
    """The .gitignore at the top must keep its build: the first line ignores everything, and a line that
    lets something in names its top folder or file in full. Without that the ignore test proves nothing.
    A block of released seasons must stand above the never-list (released_block_problems).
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
    probs.extend(released_block_problems(lines))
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


# Where a word of a name written in camelCase begins and ends: a small letter followed by a capital
# (my|Word), and a run of capitals followed by a capital and a small letter (HTTP|Word, WORD|Here). The
# case of the letters decides here, so these pieces are matched with case (the flag (?-i:...)).
_CAMEL_START = r"(?-i:(?<=[a-z])(?=[A-Z])|(?<=[A-Z])(?=[A-Z][a-z]))"
_CAMEL_END = r"(?-i:(?<=[a-z])(?=[A-Z])|(?<=[A-Z])(?=[A-Z][a-z]))"


class Words(object):
    """A list of words to search for. A word made of letters, digits, '_' and '-' only is matched where no
    LETTER touches it: digits glued to it do not hide it (name2026, 7name). Nor does camelCase: a word
    also stands alone where a word of a camelCase name begins or ends (myNameHere, MYNAMEHere, NameHere) -
    the name is split there before the word is matched. Anything else is matched as it stands.
    finditer() gives (number of the entry, match)."""

    def __init__(self, words):
        self.items = []
        for i, w in enumerate(words, 1):
            e = re.escape(w)
            if re.fullmatch(r"[A-Za-z0-9_\-]+", w):
                e = (r"(?:(?<![A-Za-z])|" + _CAMEL_START + r")" + e + r"(?:(?![A-Za-z])|" + _CAMEL_END + r")")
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


NAMES_VARIABLE = "REPO_GUARD_MACHINE_NAMES"       # the way out for a contributor: see names_as_notes()
NAMES_HINT = ("note: %%d finding(s) above are names of THIS machine (your account, your computer). If such a name is "
              "an ordinary word of these files - and only then - give the same command again with the variable "
              "%s=note set: those names are then counted and reported as a note, and nothing else is "
              "checked less (README.md, \"Contributing safely\")" % NAMES_VARIABLE)


def names_as_notes(workstation, strict=False):
    """The way out for a contributor whose account name or computer name is an ordinary word of the files
    (an account called mark, a computer called bench): with the hooks installed every commit of such a file
    would be refused. With the variable REPO_GUARD_MACHINE_NAMES=note in the environment the names of the
    running machine are still searched for, but a place where one stands is counted and reported as a note,
    also where a commit or a push is checked - and the script says so in every run, so the hook does.

    The owner's checks are not made weaker by it. On the workstation - the seed file or the private word
    list is there (workstation: True) - the variable is NOT followed, and the script says that too: there a
    name of the machine is always a finding. With --strict (strict: True) it is not followed either.
    -> (True when the names are only counted, a line to print or None)."""
    value = os.environ.get(NAMES_VARIABLE, "").strip()
    if not value:
        return False, None
    if value.lower() != "note":
        return False, ("the variable %s is set to a value that is not understood (the one value it knows is: note). "
                       "It was NOT followed: a name of this machine is a finding" % NAMES_VARIABLE)
    if workstation:
        return False, ("the variable %s=note is set and was NOT followed: this is the workstation (the seed file "
                       "or the private word list is here), where a name of this machine is always a finding"
                       % NAMES_VARIABLE)
    if strict:
        return False, ("the variable %s=note is set and was NOT followed: with --strict a name of this machine is "
                       "always a finding" % NAMES_VARIABLE)
    return True, ("the variable %s=note is set: the names of this machine are searched for, counted and reported "
                  "as a note, NOT as findings, in this run. That is meant for a contributor whose account or "
                  "computer name is an ordinary word of the files; every other check is made as always"
                  % NAMES_VARIABLE)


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
            "identity_notes": 0, "logins": set(logins), "logins_used": 0}


# the kinds of the findings that are names of the running machine, and how a message names each
LOCAL_WHAT = (("user-name", "a user name of this machine"), ("machine-name", "the name of this machine"))
LOCAL_KINDS = tuple(kind for kind, _what in LOCAL_WHAT)


def is_workstation(private_list, needles, seed_present):
    """True on the machine that holds the live seed or the private word list: the owner's workstation, the
    place the published commits are made from. private_list: the path of the list that was read, or None;
    needles, seed_present: what read_seed() gave (needles is None when a seed file is there and cannot be
    used, and holds values when the live seed file or the file of retired seeds was read)."""
    return bool(private_list or seed_present or needles is None or needles)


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
def unused_exceptions_to_name(used, whole, with_commits):
    """-> the indexes of the exceptions that matched nothing and are named in a note: only when the whole tree was
    checked; an exception for commit messages only when commits were checked; never one that serves the history
    (its reason begins with HISTORY_ONLY: the tree of today does not hold its line)."""
    return [i for i, (_k, pat, _rx, why, _line_rx) in enumerate(ALLOW)
            if not used.get(i, 0) and whole and (pat != COMMIT_MESSAGE or with_commits)
            and not why.startswith(HISTORY_ONLY)]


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


RESCAN_FACTOR = 8                                 # see Rescan: the search may go back over this many times
RESCAN_FLOOR = 256                                # the length of a LINE, plus this many characters


class Rescan(object):
    """What check_text() tells find_matches() about the match it was given last: taken (it is a finding, or
    an exception let it through) or thrown away (a harmless name, a placeholder, a bar that is no bar of a
    table, a call ...).

    A match that is thrown away must not hide what stands inside it. "echo $token | NAME=VALUE" matched
    from the word token to the end of VALUE, the bar was no bar of a table, the match was dropped - and the
    search went on BEHIND it, so NAME=VALUE was never tried. The same with a harmless name in front
    (?max_tokens=100&NAME=VALUE) and with a call (token = get(NAME="VALUE")). So after a match that was
    thrown away the search goes on directly behind the place where that match BEGAN.

    The bound: going back costs time, and a hostile line (one word and an equals sign, a million times, no
    space) would make every match run to the end of the line. Each match that is thrown away is paid for
    with its length out of a budget of its LINE: RESCAN_FACTOR times the length of that line plus
    RESCAN_FLOOR. When the budget of a line is used up the search goes on behind the end of a match on that
    line, as it did before; the next line has a budget of its own. (Until 2026-12-10 the budget was one for the
    whole file, so earlier lines could use it up and a later NAME=VALUE behind a thrown-away match was passed.)
    On a line of L characters the search can go back at most L times, over at most L characters each time;
    so a line costs at most the smaller of L * L and RESCAN_FACTOR * L + RESCAN_FLOOR, which is never more than
    24 * L. The time stays linear in the length of the text, and an ordinary line never comes near the bound.
    The line of a match is found
    without going back over the text: matches come in order, so the search for its start only walks the text
    between the last line that was paid for and the match."""

    def __init__(self, text):
        self.text = text
        self.taken = True
        self.line_end = -1                        # where the line that is being paid for ends (-1: none yet)
        self.left = 0

    def resume(self, m):
        """Where the search goes on behind the match m."""
        if self.taken:
            return m.end()
        start = m.start()
        if start > self.line_end:                 # the first match thrown away on this line: its own budget
            a = self.text.rfind("\n", max(self.line_end, 0), start) + 1
            b = self.text.find("\n", start)
            self.line_end = len(self.text) if b < 0 else b
            self.left = RESCAN_FACTOR * (self.line_end - a) + RESCAN_FLOOR
        self.left -= m.end() - start
        return start + 1 if self.left >= 0 else m.end()


def matches_with_rescan(rx, starts, text, scan):
    """The matches of rx in text, one at a time; behind each the search goes on where scan.resume() says.
    starts: the places where a match can begin (in order), or None: every place."""
    if starts is None:
        pos = 0
        while True:
            m = rx.search(text, pos)
            if m is None:
                return
            yield m
            pos = max(scan.resume(m), m.start() + 1)
    else:
        end = -1
        for p in starts:
            if p < end:
                continue
            m = rx.match(text, p)
            if m:
                yield m
                end = max(scan.resume(m), p + 1)


def find_matches(rx, anchor, text, low, scan=None):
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

    As with finditer, a match that begins inside an earlier match is not looked for - unless scan is given
    (a Rescan): then the caller says of each match whether it was taken, and behind a match that was thrown
    away the search goes on directly behind its first character."""
    if anchor is None:
        return rx.finditer(text) if scan is None else matches_with_rescan(rx, None, text, scan)
    how, what, chars = anchor[:3]
    limit = anchor[3] if len(anchor) > 3 else None
    if how == "literals":
        if len(low) != len(text):                 # a letter whose lower case is two letters: positions differ
            return rx.finditer(text) if scan is None else matches_with_rescan(rx, None, text, scan)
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
    if scan is not None:
        return matches_with_rescan(rx, starts, text, scan)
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


class Spans(object):
    """The places in a text that the rules of one family have taken: pieces that do not overlap, kept in
    order, so that "does this piece touch one of them" is answered by a search in a sorted list and a file
    with very many findings costs no more than its length (a plain list was walked for every match)."""

    def __init__(self):
        self.starts = []
        self.ends = []

    def overlaps(self, a, b):
        i = bisect.bisect_left(self.starts, b)        # the pieces before i begin in front of b
        return i > 0 and self.ends[i - 1] > a         # the last of them is the only one that can reach past a

    def add(self, a, b):
        i = bisect.bisect_left(self.starts, a)
        self.starts.insert(i, a)
        self.ends.insert(i, b)


# The escapes with which JSON, YAML and the strings of a program may write any letter: a backslash, then u
# and four hex digits, U and eight, or x and two. The head of a live set can be written so ("set": "l" as
# an escape, then "ive"), and so can the fingerprint of one; check_text() tries the two live-set rules and
# the rule live-fingerprint once more on a copy of the text in which such escapes are decoded.
_LETTER_ESCAPE = re.compile(r"\\(?:u([0-9A-Fa-f]{4})|U([0-9A-Fa-f]{8})|x([0-9A-Fa-f]{2}))")
LIVE_RULES = [r for r in RULES if r[0] in ("live-set", "live-fingerprint")]


def _unescape_letter(m):
    """One escape -> the character it stands for. White space (also a line end written as an escape) becomes
    a space, so the decoded copy has the same lines as the text and a place keeps its line number."""
    code = int(m.group(1) or m.group(2) or m.group(3), 16)
    if code > 0x10FFFF:
        return m.group(0)
    c = chr(code)
    return " " if c.isspace() else c


def unescaped_copy(text):
    """-> the text with every such escape decoded, or None when it holds none."""
    if "\\" not in text or _LETTER_ESCAPE.search(text) is None:
        return None
    return _LETTER_ESCAPE.sub(_unescape_letter, text)


# A list below a name that holds a keyword, as YAML writes it in block style:
#     passwords:
#       - VALUE
# The line of the name holds nothing but the name, a colon and perhaps a comment (as a key of YAML: also
# after the hyphen of a list, or in quotes); the items follow, one per line, each after a hyphen, with empty
# lines and comment lines between them. Each item is judged as a value after that name would be.
_YAML_LIST_NAME = re.compile(r"^[ \t]*(?:-[ \t]+)?[\"']?[A-Za-z0-9_.\-]{0,%d}?" % _NAME_TAIL_MAX + _KEYWORD_IN_NAME
                             + r"[\"']?[ \t]*:[ \t]*(?:#[^\n]*)?\r?$", re.I | re.M)
_YAML_LIST_ITEM = re.compile(r"[ \t]*-[ \t]+(?:" + _QUOTED + r"|" + _BARE + r")")
_YAML_ITEM_LINE = re.compile(r"-(?:[ \t]|$)")
YAML_LIST_WHAT = "a value in a list (YAML) below a name that holds a word such as token, key, secret or password"


def yaml_list_items(text):
    """-> (the match of the name, the match of an item) for every item of every such list. A list ends at
    the first line that is neither an item nor empty nor a comment. An item that is itself the name of a
    list ("- passwords:") ends the walk too: that list is walked from its own name. So every line is walked
    once, and the time stays linear in the length of the text."""
    end_of_text = len(text)
    for name in _YAML_LIST_NAME.finditer(text):
        pos = name.end()
        while pos < end_of_text:
            nl = text.find("\n", pos)
            if nl < 0:
                break
            start = nl + 1
            end = text.find("\n", start)
            if end < 0:
                end = end_of_text
            line = text[start:end].strip()
            pos = end
            if not line or line.startswith("#"):
                continue
            if not _YAML_ITEM_LINE.match(line) or _YAML_LIST_NAME.match(text, start, end):
                break
            item = _YAML_LIST_ITEM.match(text, start, end)
            if item is not None:
                yield name, item


def check_text(path, text, ctx, used):
    """-> list of (line number, column, kind, message), in the order of the lines."""
    found = []
    low = lower_for_search(text)
    lines = Lines(text)
    user_spans = Spans()
    # Several rules of one family can match one place. A place is reported once: tz-offset - the first
    # rule that matches it decides; keyword and live-set - the first rule that reports it. (live-fingerprint
    # has one rule; its places are kept for the decoded copy below.)
    spans = {"tz-offset": Spans(), "keyword": Spans(), "live-set": Spans(), "live-fingerprint": Spans()}
    # for the decoded copy below: per kind of the live family, the lines with a REPORTED plain match, and per
    # line the texts of the plain matches that an exception let through
    reported = {"live-set": set(), "live-fingerprint": set()}
    let_through = {"live-set": {}, "live-fingerprint": {}}
    for kind, what, rx, literals, anchor in RULES:
        if literals is not None and not any(lit in low for lit in literals):
            continue
        family = "keyword" if kind in ("keyword-value", "keyword-short") else kind if kind in spans else None
        # In the keyword family a match that is thrown away below must not hide a name and a value that
        # stand inside it: the search then goes on behind its first character (Rescan).
        scan = Rescan(text) if family == "keyword" else None
        for m in find_matches(rx, anchor, text, low, scan):
            if scan is not None:
                scan.taken = False                        # until it is taken, below
            t = m.group(0)
            start = m.start()
            groups = m.groupdict()
            if family and spans[family].overlaps(start, m.end()):
                continue
            if kind == "user-path":
                name = m.group("name") or m.group("name2") or m.group("name3") or ""
                user_spans.add(start, m.end())
                if USER_PLACEHOLDER.match(name):
                    continue
            elif kind == "abs-path":
                if user_spans.overlaps(start, start + 1):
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
                if t.startswith("//") and net_path_is_web_address(text, start, host):
                    continue                              # src="//cdn.host.net/...", url(//fonts.host.com/...)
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
                spans[family].add(*m.span())
                t = groups.get("off") or groups.get("offh") or groups.get("off2") or ""
                if tz_is_harmless(t):
                    continue
            elif kind == "tz-name":
                if (groups.get("zone") or "x").strip().lower() in TZ_WORDS_OK:
                    continue                              # "the Standard Time", "Local Standard Time"
            elif kind == "site-domain":
                if m.group("host").lower() == PUBLIC_SITE:
                    continue
            elif kind == "token":
                if value_is_placeholder(t):
                    continue                              # hf_xxxxxxxxxxxxxxxxxxxx: a placeholder in the shape of a token
            elif kind == "keyword-value":
                t = m.group("val")
                if value_is_placeholder(t):
                    continue                              # a row of x, or sk-xxxx... (as above)
            elif kind == "keyword-short":
                keyword = groups.get("kw") or groups.get("kw2") or "password"
                quoted = groups.get("val") or groups.get("val2") or groups.get("val3")
                after = ""
                if quoted is not None:
                    # (a backslash at the end belongs to the closing quote of a string inside a string)
                    t, how = quoted.rstrip("\\"), "quoted"
                elif groups.get("xml") is not None:
                    t, how = groups["xml"], "quoted"          # the text of an element is closed in, as by quotes
                elif groups.get("pwbare") is not None:
                    t, how = groups["pwbare"], "password"
                else:
                    how = "property" if groups.get("property") is not None else "bare"
                    t = groups[how]
                    # what follows the value on its line (a bounded piece of it): keyword_value_is_harmless()
                    after = text[m.end(how):m.end(how) + AFTER_VALUE_MAX].partition("\n")[0]
                if groups.get("default") is not None or groups.get("mixed") is not None:
                    how = "pair"                              # see keyword_value_is_harmless()
                if groups.get("bar") is not None and not in_table_row(text, start):
                    # a bar that is no bar of a table row: a pipe, an "or". The match is thrown away, and
                    # the search goes on behind its first character: "echo $token | NAME=VALUE" (Rescan)
                    continue
                if groups.get("prose") is not None and how == "bare" and (
                        "=" in t or PROSE_NUMBER.fullmatch(t.rstrip(".,;:")) is not None):
                    continue                              # "token limit: num_predict=-1" (a setting), "... 32k-128k"
                if groups.get("plain") is not None and not plain_text_option_near(text, start, m.end()):
                    continue                              # ConvertTo-SecureString without -AsPlainText
                if groups.get("tail") is not None and keyword_name_is_harmless(keyword, groups["tail"]):
                    continue
                if how == "bare" and (groups.get("kw2") or "").lower() == "pass" and VERDICT_VALUE.fullmatch(t):
                    before = text[m.start("kw2") - 1:m.start("kw2")]
                    if not (before.isalnum() or before in ("_", "-", ".", "$")):
                        continue                          # "PASS: test_x" - the verdict of a test, not a password
                if keyword_value_is_harmless(keyword, t, how, after):
                    continue
            elif kind == "url-credentials":
                t = m.group("pw")
                if t is None:
                    # no password: a long name that mixes letters and digits is a token used as the user name
                    t = m.group("user")
                    if len(t) < 16 or not (re.search(r"[A-Za-z]", t) and re.search(r"[0-9]", t)):
                        continue
                if value_is_placeholder(t):
                    continue
            if family and kind != "tz-offset":
                spans[family].add(*m.span())
            if scan is not None:
                scan.taken = True
            if allowed(kind, path, t, used, lambda m=m: lines.line(m.start())):
                if kind in let_through:
                    let_through[kind].setdefault(lines.at(start)[0], set()).add(t)
                continue
            shown = "" if kind in SECRET_KINDS else " [%s]" % mask(t)
            n, col = lines.at(start)
            found.append((n, col, kind, what + shown))
            if kind in reported:
                reported[kind].add(n)
    # the head of a live set, or the fingerprint of one, written with escapes: the two live-set rules and the
    # rule live-fingerprint once more, on the decoded copy. It has the same lines as the text. A match of the
    # copy is not looked at again
    #   - on a line where the search above REPORTED a match of the same kind (the line is a finding already),
    #   - when its text is the text of a match of the same kind that an exception let through on that line
    #     above (a match without an escape is decoded to itself: it is that match, and it was counted once),
    #   - when it overlaps a match of the copy of the same kind that was looked at already (the two live-set
    #     rules match one head in two shapes; above, the first rule that matches a place decides too).
    # Until 2026-12-12 every line on which the search above had MATCHED the kind was skipped, also one where an
    # exception had let the match through: an allowed match (a made-up fingerprint of a selftest, the described
    # head of a README) hid a head or a fingerprint written with escapes elsewhere on the same line (a security
    # review of the integration of the external audit of 2026-12-11).
    # The copy is made whenever the text holds an escape (unescaped_copy() returns None when it holds none).
    # Until the external audit of 2026-12-11 (5.3) it was made only when the text held the word set or an
    # escape of its s, and only the live-set rules were tried on it: a head with another letter escaped (e, t,
    # a capital S, the long form backslash-U) and a fingerprint with an escaped letter were not found.
    dec = unescaped_copy(text)
    if dec is not None:
        dlow = lower_for_search(dec)
        if "live" in dlow:
            dlines = Lines(dec)
            dspans = {"live-set": Spans(), "live-fingerprint": Spans()}
            for kind, what, rx, _literals, anchor in LIVE_RULES:
                for m in find_matches(rx, anchor, dec, dlow):
                    if dspans[kind].overlaps(*m.span()):
                        continue
                    dspans[kind].add(*m.span())
                    n, col = dlines.at(m.start())
                    if n in reported[kind] or m.group(0) in let_through[kind].get(n, ()):
                        continue
                    if allowed(kind, path, m.group(0), used, lambda m=m: dlines.line(m.start())):
                        continue
                    reported[kind].add(n)
                    found.append((n, col, kind, what + ", written with escapes [%s]" % mask(m.group(0))))
    # a list (YAML, block style) below a name that holds a keyword: each item as a value after that name
    if "-" in text and any(lit in low for lit in _KEYWORD_NAME_LITERALS):
        for name, item in yaml_list_items(text):
            keyword = name.group("kw") or name.group("kw2")
            if name.group("tail") is not None and keyword_name_is_harmless(keyword, name.group("tail")):
                continue
            g = item.groupdict()
            which = next(k for k in ("val", "val2", "val3", "bare") if g.get(k) is not None)
            t = g[which]
            if which == "bare":
                how = "bare"
                after = text[item.end(which):item.end(which) + AFTER_VALUE_MAX].partition("\n")[0]
                if (keyword or "").lower() == "pass" and VERDICT_VALUE.fullmatch(t):
                    continue                              # a list of tests that passed, not of passwords
            else:
                t, how, after = t.rstrip("\\"), "quoted", ""
            if keyword_value_is_harmless(keyword, t, how, after) or spans["keyword"].overlaps(*item.span(which)):
                continue
            spans["keyword"].add(*item.span(which))
            if allowed("keyword-short", path, t, used, lambda item=item: lines.line(item.start())):
                continue
            n, col = lines.at(item.start(which))
            found.append((n, col, "keyword-short", YAML_LIST_WHAT))
    # the names of the running machine: its users and the machine itself. Where a commit can be made from
    # they are findings; in a plain run in a clone they are counted and reported as one note (run()).
    for (kind, what), words in zip(LOCAL_WHAT, (ctx["users"], ctx["machines"])):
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
    """-> the text of a file, or None when it is not a text file that can be checked. A zero byte ANYWHERE
    in the content makes it binary (unless a byte-order mark says UTF-16 or UTF-32): so binary data behind
    a long head of text - an archive behind a page of comments - is not read as text and passed. A content
    that is not valid UTF-8 (and has no such mark) is not read either: compressed data need not hold a
    zero byte, and read letter by letter in a one-byte encoding it would show no rule anything."""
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
        return None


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
            marked = data[:2] in _UTF16_MARKS or data[:4] in _UTF32_MARKS
            probs.append((0, 0, "binary", "not a text file: its content cannot be checked" if marked or b"\x00" in data
                          else "not UTF-8 (and not UTF-16 or UTF-32 with a byte-order mark): its content cannot be "
                               "checked. A text file in another encoding needs an entry of the kind binary in ALLOW"))
    else:
        probs.extend(check_text(path, text, ctx, used))
    return probs


def report(shown, probs, limit):
    for n, col, kind, msg in probs[:limit]:
        loc = shown if not n else ("%s:%d" % (shown, n) + (":%d" % col if col else ""))
        out("FAIL  %s  %s: %s" % (loc, kind, msg))
    if len(probs) > limit:
        out("FAIL  %s  ... and %d more in this file" % (shown, len(probs) - limit))


def requirement_problems(opts, needles, seed_state, seed_present, private_found, private_entries=None):
    """The findings that belong to no file. A seed file that is there and cannot be used is always one.
    With --require-seed a seed file that is not there is one; with --require-private a private word list
    that is not there is one, and so is a list that holds no entry that fails (private_entries: how many
    it holds) - an emptied list searches for nothing, as a seed file without a value does.
    -> list of messages."""
    probs = []
    if needles is None:
        probs.append("%s: %s" % ("/".join(SEED_REL), seed_state))
    elif opts["require_seed"] and not seed_present:
        probs.append("%s: --require-seed was given and the seed file is not here: the search for the seed's value "
                     "could not be made" % "/".join(SEED_REL))
    if opts["require_private"] and not private_found:
        probs.append("%s: --require-private was given and the private word list is not here: listed names could "
                     "not be searched for" % PRIVATE_LIST_NAME)
    elif opts["require_private"] and private_entries == 0:
        probs.append("%s: --require-private was given and the private word list holds no entry that fails (it is "
                     "empty, or holds only comments and note: lines): no listed name was searched for"
                     % PRIVATE_LIST_NAME)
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
    # files, and the reader commits nothing. A contributor whose account name is such a word can turn the
    # findings of a commit or a push into notes with a variable; on the workstation it is not followed.
    workstation = is_workstation(where, needles, seed_present)
    as_notes, said_names = names_as_notes(workstation, opts["strict"])
    local_fail = bool(opts["strict"] or workstation or (opts.get("names_fail") and not as_notes))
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
           " - counted, not a failure: the variable %s=note is set, and this is not the workstation" % NAMES_VARIABLE
           if as_notes and opts.get("names_fail") else
           " - counted, not a failure: no seed file and no private word list here, so this is not the "
           "workstation that commits (a failure with --staged, --pre-push and --strict)"))
    if said_names:
        out("repo_guard: %s" % said_names)
    failures = 0
    files_failed = 0
    names_found = 0                               # the findings that are names of the running machine
    total = 0
    used = {}
    hidden = set()                                # the paths whose names are findings and are not printed
    for msg in requirement_problems(opts, needles, seed_state, seed_present, bool(where), len(deny)) + list(extra):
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
            names_found += len([1 for _n, _col, kind, _msg in probs if kind in LOCAL_KINDS])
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
            names_found += len([1 for msg in probs if any(kind + ":" in msg or what in msg for kind, what in LOCAL_WHAT)])
            for msg in probs:
                out("FAIL  %s %s  %s" % (c["what"], c["id"][:10], msg))
    for n_ref, ref in enumerate(refs, 1):
        # the name of a branch or tag is published too. It is not printed: it may be the finding.
        probs = ["%s: %s" % (kind, msg) for _n, _col, kind, msg in check_text(REF_NAME, ref, ctx, used)]
        names_found += len([1 for msg in probs if msg.split(":")[0] in LOCAL_KINDS])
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
    for i in unused_exceptions_to_name(used, opts["whole"], commits is not None):
        k, pat = ALLOW[i][:2]
        out("note: exception %d (%s, %s) matched nothing - remove it if the reason is gone" % (i + 1, k, pat))
    for idx in sorted(ctx["notes"]):
        out("note: note entry %d of the private word list: %d place(s) in %d file(s)"
            % (idx, ctx["notes"][idx], len(ctx["note_files"][idx])))
    for kind, what in LOCAL_WHAT:
        if kind in ctx["local_notes"]:
            places, files = ctx["local_notes"][kind]
            out("note: %s stands in %d place(s) of %d file(s) (the name is not shown). That is no failure in "
                "this run%s" % (what, places, len(files),
                                ": the variable %s=note is set" % NAMES_VARIABLE if as_notes and opts.get("names_fail")
                                else "; it is one when a commit or a push is checked (--staged, --pre-push)"))
    if ctx["identity_notes"]:
        out("note: a name of this machine stands in the name or the address of a commit, %d time(s) (not shown). "
            "That is no failure in this run: the variable %s=note is set" % (ctx["identity_notes"], NAMES_VARIABLE))
    if names_found and not workstation and not said_names:
        out(NAMES_HINT % names_found)
    if ctx["logins_used"]:
        out("note: the login that a remote of this repository names on github.com was let through %d time(s) in "
            "the name or the address of a commit: it is public with the repository" % ctx["logins_used"])
    if opts.get("ignore_changed"):
        out("note: the .gitignore at the top is changed by what was checked here. That file decides what may enter: "
            "read its diff, line by line")
    if opts.get("guard_changed"):
        out("note: the guard itself is changed by what was checked here (repo_guard.py, a hook file or "
            "install_hooks.py). The hooks run the repo_guard.py of the working folder, so this change was judged "
            "by its own new version: read its diff")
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
            for words, what, local in ((ctx["deny"], "a word of the private word list", False),
                                       (ctx["users"], LOCAL_WHAT[0][1], True),
                                       (ctx["machines"], LOCAL_WHAT[1][1], True)):
                hits = [hit.span() for _i, hit in words.finditer(text, low)]
                let_through = [h for h in hits if any(a <= h[0] and h[1] <= b for a, b in public)]
                ctx["logins_used"] += len(let_through)
                if len(hits) > len(let_through):
                    if local and not ctx["local_fail"]:
                        # names_as_notes(): the contributor's own account name, counted and not refused
                        ctx["identity_notes"] += len(hits) - len(let_through)
                        continue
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
    deny, note, where = load_private(root, [git_dir(root), common])
    needles, seed_state, present = read_seed(root, common, main_worktree(root))
    workstation = is_workstation(where, needles, present)
    as_notes, said_names = names_as_notes(workstation)
    ctx = make_ctx(deny, note, machine_users(), False, machine_names(), not as_notes, public_logins(root))
    if said_names:
        out("repo_guard: %s" % said_names)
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
    if ctx["identity_notes"]:
        out("note: a name of this machine stands in the name or the address of the commit, %d time(s) (not shown). "
            "That is no failure in this run: the variable %s=note is set" % (ctx["identity_notes"], NAMES_VARIABLE))
    if probs:
        out("repo_guard: FAILED - a commit made now would carry a private name or address, or the time zone of "
            "this machine.")
        out(IDENTITY_HELP)
        names_found = len([1 for msg in probs if any(what in msg for _kind, what in LOCAL_WHAT)])
        if names_found and not workstation and not said_names:
            out(NAMES_HINT % names_found)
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


LS_REMOTE_TIMEOUT = 60                            # seconds the remote is given to say what it has


class RemoteNotAsked(Exception):
    """The remote could not be asked what it has. The text is written in this script and holds no data of
    the remote: no address, no name, nothing that git printed."""


def remote_address(root, remote, url):
    """The address a push goes to: the one git gave the hook (url); else the push address git has for
    the name `remote`; else `remote` itself (git push <address> names no remote)."""
    if url:
        return url
    rc, o, _e = git(["remote", "get-url", "--push", remote], root)
    lines = o.decode("utf-8", "replace").splitlines() if rc == 0 else []
    return lines[0].strip() if lines and lines[0].strip() else remote


def remote_known_commits(root, address):
    """What the remote ITSELF says it has: git ls-remote --refs <address>.
    -> (the commits that its branches and tags name and that this clone holds, how many refs it named).

    The remote-tracking refs of this clone (refs/remotes/<name>/*) are not asked. They say what this
    clone last saw at SOME address under that name: after "git remote set-url", and after the repository
    at the address was deleted and made anew, they still name the old commits - and a push to the new,
    empty place would be taken for a push of nothing new, while git sends the whole history.
    If the remote cannot be asked - no answer within LS_REMOTE_TIMEOUT seconds, an error, an answer that
    cannot be read - RemoteNotAsked is raised: the check cannot be made."""
    if not address or address.startswith("-"):
        raise RemoteNotAsked("the address of the remote cannot be used")
    try:
        # stderr is not read: it may hold the address, and a helper of git could keep the pipe open
        p = subprocess.run(["git", "-C", root, "ls-remote", "--refs", address], env=git_env(),
                           stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                           timeout=LS_REMOTE_TIMEOUT)
    except subprocess.TimeoutExpired:
        raise RemoteNotAsked("it did not answer within %d seconds" % LS_REMOTE_TIMEOUT)
    except OSError:
        raise RemoteNotAsked("git could not be started")
    if p.returncode != 0:
        raise RemoteNotAsked("git ls-remote ended with exit code %d" % p.returncode)
    ids = set()
    for ln in p.stdout.decode("utf-8", "replace").splitlines():
        m = re.match(r"([0-9a-f]{40,64})\t\S", ln)
        if not m:
            raise RemoteNotAsked("its answer cannot be read")
        ids.add(m.group(1))
    known = []
    if ids:
        # which of them does this clone hold? A tag is followed to its commit; an id that is not here, or
        # that names no commit, is answered with a line that ends in "missing".
        rc, o, _e = git(["cat-file", "--batch-check=%(objecttype) %(objectname)"], root,
                        data="".join(i + "^{commit}\n" for i in sorted(ids)).encode("ascii"))
        if rc != 0:
            raise RemoteNotAsked("git could not look up what the remote named")
        for ln in o.decode("utf-8", "replace").splitlines():
            m = re.fullmatch(r"commit ([0-9a-f]{40,64})", ln.strip())
            if m and m.group(1) not in known:
                known.append(m.group(1))
    return known, len(ids)


def pre_push_plan(root, lines, remote, url=None):
    """The lines git gives the hook pre-push ("<local ref> <local id> <remote ref> <remote id>") ->
    {"tips": the commits at the ends of the pushed branches and tags,
     "new": every commit that is new to the remote, oldest first,
     "sent": {tip: the new commits that are pushed with it},
     "tags": the annotated tags that are pushed (a tag of a tag: each of the chain),
     "refs": the names the branches and tags get on the remote,
     "asked": None, or what the remote said when it was asked (remote_known_commits)}.

    What is new to the remote? For a branch that the remote has already, git gives the hook the commit at
    its remote end: everything behind that commit is known. For a branch or tag that the remote calls NEW
    (and for one whose remote end this clone does not hold) the remote itself is asked what it has -
    remote_known_commits() - and only what it names counts as known. Without a remote (remote and url are
    both empty: a call by hand) every commit of the branch counts as new."""
    plan = {"tips": [], "new": [], "sent": {}, "tags": [], "refs": [], "asked": None}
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
        known = None
        if set(rid) != {"0"}:
            rc, _o, _e = git(["cat-file", "-e", rid + "^{commit}"], root)
            if rc == 0:
                known = [rid]
        if known is None:                             # a new branch, or the remote end is not known here
            known = []
            if remote or url:
                if plan["asked"] is None:
                    plan["asked"] = remote_known_commits(root, remote_address(root, remote, url))
                known = plan["asked"][0]
        rc, o, e = git(["rev-list", "--reverse", "--stdin"], root,
                       data=(lid + "\n" + "".join("^%s\n" % k for k in known)).encode("ascii"))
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


def pre_push(root, lines, remote, opts, url=None):
    """The whole check of the hook pre-push. lines: what git gives the hook on standard input; remote and
    url: the name and the address of the remote, as git gives them to the hook."""
    try:
        plan = pre_push_plan(root, lines, remote, url)
    except RemoteNotAsked as e:
        out("repo_guard: could not finish - a branch or tag of this push is new to the remote, and the remote "
            "could not be asked what it has already (git ls-remote --refs <its address>: %s)." % e)
        out("            Nothing was checked, and nothing may be pushed on this result. The remote-tracking refs "
            "of this clone are not asked in its place: they go stale when the address of a remote is changed.")
        out("            What to do: see that \"git ls-remote --refs <remote>\" answers from this folder (the "
            "network, the address, the login), then push again.")
        return 2
    if not plan["tips"]:
        out("repo_guard: nothing is sent by this push (no branch, or only deletions) - nothing to check")
        return 0
    out("repo_guard: this push sends %d branch or tag end(s), %d commit(s) that are new to the remote "
        "and %d annotated tag(s)" % (len(plan["tips"]), len(plan["new"]), len(plan["tags"])))
    if plan["asked"] is not None:
        out("repo_guard: a branch or tag of this push is new to the remote, so the remote itself was asked what it "
            "has (git ls-remote): it names %d branch(es) and tag(s); %d commit(s) that they name are in this clone "
            "and count as known" % (plan["asked"][1], len(plan["asked"][0])))
    changes = commit_changes(root, plan["new"])
    items, trees, links = pre_push_items(root, plan, changes)
    forced, extra, let_in = ignore_test_push(root, plan, changes, trees)
    flags = {}
    for path in sorted(forced):
        flag(flags, path, "ignored-file", IGNORED_MSG)
    for key in sorted(links):
        flag(flags, key, "link", LINK_MSG)
    brought = {path for cid in plan["new"] for path, _mode, _oid in changes[cid]}
    return run(root, items, GitReader(root),
               dict(opts, names_fail=True, ignore_changed=".gitignore" in brought,
                    guard_changed=any(is_guard_file(p) for p in brought)), flags=flags,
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
                ignore_changed=staged_only and ".gitignore" in paths,
                guard_changed=staged_only and any(is_guard_file(p) for p in paths))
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
                 "gen_okf.py", "known_models.txt", "retrunc_minicpm.ps1", "selftest_runners.ps1",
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
                  "v2/coding/tasks/c01.py", "wtf_tools/cpu_child.py", ".gitignore", "tests_reason3.json",
                  # released on 2026-12-10 by the owner's decision (was held back until then)
                  "SECURITY.md"]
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
            ("live-set", "benchmark: v2.0\n" + "set: live\nseed: x\n"),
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
            # ================ review round 3: what is new to the remote, and a note when the guard is changed
            # ---- (M2) A branch that the remote calls new: the remote itself is asked what it has. Here one
            # scratch remote has the whole history and one is empty, and the remote-tracking ref of this
            # clone names the end of the branch - as it does after "git remote set-url" to a new, empty place.
            remote_full, remote_empty = os.path.join(tmp, "remote_full.git"), os.path.join(tmp, "remote_empty.git")
            made = []
            for path in (remote_full, remote_empty):
                try:
                    made.append(subprocess.run(["git", "init", "-q", "--bare", path], env=genv, stdout=subprocess.PIPE,
                                               stderr=subprocess.PIPE).returncode)
                except OSError:
                    made.append(127)
            pushed = sgit(["push", "-q", "--no-verify", remote_full, "%s:refs/heads/main" % base])[0]
            sgit(["update-ref", "refs/remotes/origin/main", base])
            sgit(["update-ref", "refs/remotes/zzmoved/main", base])
            sgit(["config", "remote.zzmoved.url", remote_full])          # where it fetches from: the old place
            sgit(["config", "remote.zzmoved.pushurl", remote_empty])     # where a push goes: the new, empty place
            whole = len(sgit(["rev-list", base])[1].split())
            new_branch = ["refs/heads/main %s refs/heads/main %s" % (base, zeros)]
            if made != [0, 0] or pushed != 0 or whole < 5:
                expect(False, "the scratch remotes could not be made: the cases about a branch that is new to the remote were not run")
            else:
                rc, printed = quiet(pre_push, repo, new_branch, "origin", plain_opts, remote_full)
                expect(rc == 0 and " 0 commit(s) that are new" in printed and "the remote itself was asked" in printed
                       and "1 commit(s) that they name" in printed,
                       "--pre-push did not take as known what the remote itself names")
                rc, printed = quiet(pre_push, repo, new_branch, "origin", plain_opts, remote_empty)
                expect(rc == 1 and " %d commit(s) that are new" % whole in printed
                       and printed.count(" ignored-file:") == len(sneaked) and "not its last" in printed,
                       "--pre-push took the word of a remote-tracking ref for a branch that is new to the remote: the "
                       "whole history is sent to an empty repository and must be checked")
                rc, printed = quiet(pre_push, repo, new_branch, "zzmoved", plain_opts)
                expect(rc == 1 and " %d commit(s) that are new" % whole in printed,
                       "--pre-push did not ask the remote at the PUSH address of its name when no address was given "
                       "(the remote zzmoved fetches from the full repository and pushes to the empty one)")
                rc, printed = quiet(pre_push, repo, new_branch, "origin", plain_opts, os.path.join(tmp, "no_such_remote.git"))
                expect(rc == 2 and "could not be asked" in printed and "What to do" in printed and "no_such_remote" not in printed,
                       "--pre-push must end with exit code 2, and say what to do, when the remote cannot be asked")
                # the time limit: a remote that does not answer must not hold the push for ever. (The call of
                # git ls-remote is answered here in its place: with a time limit it runs out, without one it
                # comes back with nothing.)
                real_run = subprocess.run

                def silent_remote(cmd, **kw):
                    if "ls-remote" in cmd:
                        if kw.get("timeout"):
                            raise subprocess.TimeoutExpired(cmd, kw["timeout"])
                        return subprocess.CompletedProcess(cmd, 0, b"", b"")
                    return real_run(cmd, **kw)

                subprocess.run = silent_remote
                try:
                    rc, printed = quiet(pre_push, repo, new_branch, "origin", plain_opts, remote_empty)
                finally:
                    subprocess.run = real_run
                expect(rc == 2 and "did not answer within" in printed and "What to do" in printed,
                       "--pre-push must give the remote a time limit, and end with exit code 2 when it runs out")
                # the remote names one more branch, and this clone does not hold its commit: such an id is no
                # known commit here (git could not even list the pushed commits against it)
                def rgit(args, data=None):
                    p = subprocess.run(["git", "-C", remote_full] + args, input=data, env=genv, stdout=subprocess.PIPE,
                                       stderr=subprocess.PIPE)
                    return p.returncode, p.stdout.decode("utf-8", "replace").strip()

                empty_tree = rgit(["hash-object", "-w", "-t", "tree", "--stdin"], b"")[1]
                foreign = rgit(["commit-tree", empty_tree, "-m", "a commit that only the remote has"])[1]
                rc_ref = rgit(["update-ref", "refs/heads/elsewhere", foreign])[0]
                rc, printed = quiet(pre_push, repo, new_branch, "origin", plain_opts, remote_full)
                expect(rc_ref == 0 and rc == 0 and "it names 2 branch(es) and tag(s); 1 commit(s)" in printed
                       and " 0 commit(s) that are new" in printed,
                       "--pre-push must take as known only the commits the remote names that this clone holds")
                # a branch that the remote has already: git names its remote end, and no question is put
                rc, printed = quiet(pre_push, repo, ["refs/heads/main %s refs/heads/main %s" % (base, fourth)], "origin",
                                    plain_opts, os.path.join(tmp, "no_such_remote.git"))
                expect(rc == 0 and " 1 commit(s) that are new" in printed and "was asked" not in printed,
                       "--pre-push asked the remote although git named the remote end of the branch")
            # ---- (f) the guard itself among the checked files: a note, in --staged and in --pre-push
            rc, printed = quiet(check_index, repo, True, plain_opts)
            expect(rc == 0 and "note: the guard itself is changed" not in printed,
                   "the note about a changed guard was printed although no file of the guard is staged")
            stage(".gitignore", ignore_text + b"!/repo_guard.py\n!/tools_repo/hooks/pre-push\n!/tools_repo/install_hooks.py\n")
            for path in ("repo_guard.py", "tools_repo/hooks/pre-push", "tools_repo/install_hooks.py"):
                stage(path, b"# a changed file of the guard\n")
                rc, printed = quiet(check_index, repo, True, plain_opts)
                expect(rc == 0 and "note: the guard itself is changed" in printed,
                       "--staged did not say that a file of the guard is among the staged files: %s" % path)
                rc, printed = push(commit("a file of the guard is changed", base))
                expect(rc == 0 and "note: the guard itself is changed" in printed,
                       "--pre-push did not say that a commit of the push changes a file of the guard: %s" % path)
                sgit(["update-index", "--force-remove", path])
            stage(".gitignore", ignore_text)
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
            ("net-path", "mount smb:/" + "/gpubox/share/bench"),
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

    # ======================== the review of 2026-12-09 (round 3)
    # ---- (M1) A placeholder is a WHOLE known shape, never a first character; a value in backticks is a value
    #      in quotes; the marks of Markdown and the bar of a table row are skipped between a name and its value.
    #      First the twelve lines of the review, as they went through both hooks.
    P = "pass" + "word"
    odd_value = "Kd82" + "mXq7pLw"                               # eleven characters, letters and digits
    crypt_hash = "$2b$12$" + "N9qo8uLOickgx2ZMRZoMye" + "IjZAgcfl7p92ldGxad68LJZdL17lhWy"
    ssha = "{SSHA}" + "W6ph5Mm5Pz8GgiULbPgzG37mj9g="
    tick = "`"
    md = "docs/notes.md"
    for what, kind, line in (
            ("[1] a value in backticks after a name", "keyword-short",
             "- ssh login: " + tick + "admin" + tick + ", " + P + ": " + tick + short_value + tick),
            ("[2] a name in bold", "keyword-short", "**" + P.capitalize() + ":** " + short_value),
            ("[3] a value in bold", "keyword-short", "- " + P.capitalize() + ": **" + short_value + "**"),
            ("[4] a row of a table", "keyword-short", "| " + P + " | " + short_value + " |"),
            ("[5] the words password is and a value in backticks", "keyword-short",
             "The " + P + " is " + tick + short_value + tick + "."),
            ("[6] the words token is and a value in backticks", "keyword-short",
             "The tunnel token is " + tick + short_value + tick + "."),
            ("[7] a value in quotes that begins with a dollar sign", "keyword-short", P + " = " + q + "$" + short_value + q),
            ("[8] a password inside a URL that begins with a dollar sign", "url-credentials",
             "https://" + "admin:$MyPass" + "123456" + "@" + "example.net/api"),
            ("[9] a bare value that begins with #", "keyword-short", "DB_" + P.upper() + "=#" + odd_value),
            ("[10] a value in quotes that begins with a star", "keyword-short", P + ": " + q + "*" + odd_value + q),
            ("[11] a netrc line whose value begins with %", "keyword-short",
             "machine files.example.net login admin " + P + " %" + odd_value),
            ("[12] the option -u: the value begins with a round bracket", "keyword-short",
             "curl -u admin:(" + odd_value + " https://files.example.net/"),
            # (a) what real credentials look like: a hash as crypt writes it, a stored password with its scheme
            ("a crypt hash in quotes", "keyword-short", P + ": " + q + crypt_hash + q),
            ("a crypt hash without quotes", "keyword-short", P + ": " + crypt_hash),
            ("{SSHA} and a hash, in quotes", "keyword-short", P + " = " + q + ssha + q),
            ("{SSHA} and a hash, as a directory file writes it", "keyword-short", "user" + P.capitalize() + ": " + ssha),
            ("{noop} and a password, in quotes", "keyword-short", P + " = " + q + "{noop}MySecret123" + q),
            ("{noop} and a password, without quotes", "keyword-short", P + ": {noop}MySecret123"),
            # (b) Markdown, in more forms
            ("the name in bold, the colon outside", "keyword-short", "**" + P.capitalize() + "**: " + short_value),
            ("name and value as code", "keyword-short", tick + P + tick + ": " + tick + short_value + tick),
            ("a table row, name and value as code", "keyword-short",
             "| " + tick + P + tick + " | " + tick + short_value + tick + " |"),
            ("a table row, name and value in bold", "keyword-short", "| **" + P + "** | **" + short_value + "** |"),
            ("a table row without spaces", "keyword-short", "|" + P + "|" + short_value + "|"),
            ("a table row in a quoted block, a longer name", "keyword-short", "> | db_" + P + " | " + short_value + " |"),
            ("a name in italics", "keyword-short", "*" + P + "* = " + short_value),
            ("a bold name with a word in front", "keyword-short", "- **API token:** " + tick + "ab12cd34ef56" + tick),
            ("letters only, in backticks, after the words password is", "keyword-short",
             "The " + P + " is " + tick + "correcthorse" + tick + "."),
            ("a hyphen between the word password and its value", "keyword-short",
             "ssh login - admin, " + P + " - " + short_value),
            ("the word in bold, the word is, a value in backticks", "keyword-short",
             "- **" + P.capitalize() + "** is " + tick + short_value + tick),
            ("the word in bold, a hyphen, a bare value", "keyword-short", "- **" + P.capitalize() + "** - " + short_value),
            ("the word in bold and a value in backticks", "keyword-short", "**" + P.capitalize() + "** " + tick + short_value + tick),
            ("the word and the value in bold, the word is between them", "keyword-short",
             "The **" + P + "** is **" + short_value + "**"),
            ("the word token in bold, the word is, a value in bold and in backticks", "keyword-short",
             "The **token** is **" + tick + "ab12cd34ef56" + tick + "**"),
            ("the word token in italics, the word is, a bare value", "keyword-short", "the *token* is " + "ab12cd34ef56"),
            ("a long value of letters only in backticks", "keyword-value", "token: " + tick + "Zq" * 14 + tick)):
        got = check_text(md, line, ctx, {})
        tried.append(line)
        expect(kind in {k for _, _, k, _ in got}, "a secret of review round 3 was not found: %s" % what)
        expect(not any(short_value[:4] in msg or odd_value[:4] in msg or "N9qo" in msg or "W6ph" in msg
                       for _, _, _, msg in got), "a secret of review round 3 was shown: %s" % what)
    # each of the eight first characters, in each of five places: a value that only BEGINS like a placeholder
    for first_char in "<$%{[(*#":
        for form, kind, line in (
                ("in quotes", "keyword-short", P + " = " + q + first_char + odd_value + q),
                ("after NAME=", "keyword-short", "DB_" + P.upper() + "=" + first_char + odd_value),
                ("inside a URL", "url-credentials", "https://" + "admin:" + first_char + odd_value + "@" + "example.net/api"),
                ("after -u name:", "keyword-short", "curl -u admin:" + first_char + odd_value + " https://files.example.net/"),
                ("in a netrc line", "keyword-short", "machine files.example.net login admin " + P + " " + first_char + odd_value)):
            expect(kind in kinds(line, md), "a value that only begins like a placeholder was let through: %s %s"
                   % (first_char, form))
    # real placeholders, and ordinary lines of code and of Markdown: they must stay quiet
    for line in (P + " = " + q + "${DB_" + P.upper() + "}" + q, P + " = " + q + "$DB_" + P.upper() + q,
                 P + ": $DB_" + P.upper(), P + "=${DB_" + P.upper() + "}", "-" + P.capitalize() + " $env:DB_" + P.upper(),
                 P + " = " + q + "%DB_" + P.upper() + "%" + q, "DB_" + P.upper() + "=%DB_" + P.upper() + "%",
                 P + " = " + q + "<your-" + P + ">" + q, P + ": <" + P + ">", P + ": " + q + "{{vault_db_" + P + "}}" + q,
                 P + ": {{vault_db_" + P + "}}", P + ": {{ vault_db_" + P + " }}", "token: ${{secrets.API_TOKEN}}",
                 "token: ${{ secrets.API_TOKEN }}", P + " = " + q + "********" + q, P + ": ********",
                 P + ": ************", P + " = " + q + "########" + q, P + " = " + q + "xxxxxxxx" + q,
                 P + " = " + q + "........" + q, P + " = " + q + "[redacted]" + q, P + ": [redacted]",
                 P + " = " + q + "(none)" + q, P + " = " + q + "$(get_token)" + q, "token = $(get_token_value)",
                 P + " = " + q + "{" + P + "}" + q, P + "={username}_{year1234}", P + " = " + q + "%(" + P + ")s" + q,
                 P + " = " + q + "***REMOVED***" + q, P + " = " + q + "$cred.Pass" + "word" + q,
                 "pad_token = " + q + "<|endoftext|>" + q, "bos_token: " + q + "<|im_start|>" + q,
                 "mask_token = " + q + "[MASK]" + q, "eos_token = " + q + "</s>" + q, "| max_tokens | 4096 |",
                 "| " + P + " | " + tick + "<" + P + ">" + tick + " |", "| " + P + " | ******** |",
                 "| token | meaning of the field |", "**" + P.capitalize() + ":** " + tick + "<" + P + ">" + tick,
                 "**" + P.capitalize() + ":** <your-" + P + ">", "The " + P + " is " + tick + "<" + P + ">" + tick + ".",
                 "The token is " + tick + "<eos>" + tick + ".", "the token is required",
                 "The **" + P + "** is required", "the **token** is **optional**", "The **" + P + "** is " + tick + "<" + P + ">" + tick,
                 "- **" + P + "** - the " + P + " of the account", tick + "passwd" + tick + " " + tick + "--stdin" + tick,
                 "the *token* is **<eos>**",
                 "https://${GH_USER}:${GH_TOKEN}" + "@" + "github.com/x/y.git", "https://user:$TOKEN" + "@" + "example.net/",
                 "https://%s:%s" + "@" + "example.net/", "https://{user}:{" + P + "}" + "@" + "example.net/",
                 "curl -u " + q + "admin:${ADMIN_PW}" + q + " https://example.net/",
                 "curl -u admin:%" + P.upper() + "% https://example.net/",
                 "machine example.net login admin " + P + " <" + P + ">",
                 "machine example.net login admin " + P + " $NETRC_" + P.upper(),
                 "# a netrc line (login <name> " + P + " <value>)" + q, "tool --" + P + " " + q + "$DB_" + P.upper() + q,
                 P + " = os.environ[" + q + "DB_" + P.upper() + q + "]", "token = tokens[0]", "secret = sha256(pw1)",
                 "New-Thing -" + P.capitalize() + " (Get-Secret2 name)", P + "s = [pw1_value, pw2_value]",
                 "echo " + q + "$secret" + q + " | sha256sum | cut -d' ' -f1", "echo $token | base64url1 | tr -d x",
                 "x = token || fallback1_value"):
        res = kinds(line, md)
        expect(not res, "a placeholder or an ordinary line was reported (%s): %s" % (", ".join(sorted(res)), line[:28]))
    for value in ("<x>", "<your " + P + ">", "${NAME}", "${{ secrets.X }}", "$NAME", "$DB_PW2", "$name", "$cred.Name",
                  "$env:NAME1", "$(cmd)", "$1", "%NAME%", "%1", "%s", "%(name)s", "{{ x }}", "{name}", "{0}", "[x]",
                  "(x)", "****", "####", "xxxx", "XXXX", "....", "***REMOVED***", "changeme", "ChangeMe", "n/a",
                  "{user}-{year}", "${USER}:${PASS}", "%USER%_%PW%", "<" + P + ">.", "${NAME})", "changeme**"):
        expect(value_is_placeholder(value), "a whole placeholder was not known as one: %s" % value)
    for value in ("$" + short_value, "$2b$12$abc", "{SSHA}abc12", "{noop}abc", "#" + odd_value, "*" + odd_value,
                  "(" + odd_value, "[" + odd_value, "<" + odd_value, "%" + odd_value, "$name1", "$Name2x", "x1x", "",
                  "{user}-2026", "<a>b<c>", "$" * 300, "<" + "a" * 300 + ">"):
        expect(not value_is_placeholder(value), "a value that only begins like a placeholder was taken for one: %s"
               % value[:12])
    # a bar is a separator in a table row only: the line begins with a bar, and the cell is not far into it
    expect(in_table_row("a\n  | x | y |", 8) and in_table_row("> | x | y", 6) and not in_table_row("echo x | y", 9)
           and not in_table_row("| " + "x" * (TABLE_ROW_MAX + 5), TABLE_ROW_MAX + 3),
           "in_table_row() does not tell a row of a table from another line with a bar")
    # the time: bars, stars and backticks in long rows, and very many findings in one file
    t0 = time.time()
    kinds("| " + (P + " | ") * 20000 + "\n" + "*" * 100000 + P + "*" * 100000 + ": " + "*" * 100000 + "\n"
          + tick * 100000 + P + tick * 100000 + ": " + tick + "{" * 100000 + "\n" + (P + "=ab12cd34 ") * 20000, md)
    took = time.time() - t0
    expect(took < 20, "long rows of bars, stars and backticks, or very many findings, took %.0f s to check (they must "
           "take well under one)" % took)
    tried.pop()                                                # too long for the comparison below

    # ======================== the security review of the round-4 draft (2026-12-09): two ways past the new code
    # ---- (S1) A match that is thrown away must not hide what stands inside it. A bar outside a table row
    #      made the rule match from the word in front of the bar to the end of the value behind it; the match
    #      was dropped and the search went on behind its END. The same happened behind a harmless name and
    #      behind a call. Now the search goes on behind the first character of a match that is thrown away.
    longer = odd_value + "9"
    for what, line in (
            ("the line of the review: a pipe in front of NAME=VALUE", "echo $token | DB_" + P.upper() + "=" + odd_value + " x"),
            ("a pipe after the name of a variable", "printenv API_TOKEN | DB_" + P.upper() + "=" + odd_value + " psql"),
            ("a Markdown line with a bar that is no table", "- token | " + P + " = " + odd_value),
            ("a text line with a bar, the value in backticks", "The token | the " + P + ": " + tick + odd_value + tick + " (see below)"),
            ("a call behind a name with a keyword", "token = get(" + P + "=" + q + longer + q + ")"),
            ("a call behind the word auth", "auth = connect(" + P + "='" + longer + "')"),
            ("a harmless name in front, in the query of a URL", "https://host.example.com/api?max_tokens=100&" + P + "=" + longer),
            ("a name that ends in file in front", "token_file=/run/x&" + P + "=" + longer),
            ("a name that ends in path in front", "token_path=abc&secret=" + longer),
            ("an option with a harmless name in front", "--token-file=x&" + P + "=" + longer),
            ("a placeholder in front", "token=<token>&" + P + "=" + longer),
            ("a row of a table with a harmless cell in front", "| max_tokens | 4096 | " + P + " | " + longer + " |")):
        got = check_text(md, line, ctx, {})
        tried.append(line)
        expect("keyword-short" in {k for _, _, k, _ in got},
               "a secret behind a match that was thrown away was not found: %s" % what)
        expect(not any(odd_value[:4] in msg for _, _, _, msg in got), "a secret of the security review was shown: %s" % what)
    for line in ("token = get(name=" + q + "value1" + q + ")", "https://host.example.com/api?max_tokens=100&top_k=40",
                 "token_file=/run/x&mode=fast2", "tokens=${TOKENS}&" + P + "=${DB_" + P.upper() + "}",
                 "max_tokens=4096, token_budget_file=x1", "cat token.txt | wc -l | tee count1_file",
                 "| token | " + P + " | the meaning of both |"):
        res = kinds(line, md)
        expect(not res, "a harmless line next to a line of the security review was reported (%s): %s"
               % (", ".join(sorted(res)), line[:24]))
    # the bound of that search: a hostile line - one word and an equals sign, thousands of times, no space -
    # makes every match run to the end of the line. The search may go back a few times, not thousands.
    hostile = "token=" * 3000
    first_rule = [r for r in RULES if r[0] == "keyword-short"][0]
    bounded = True
    for with_anchor in (True, False):
        scan = Rescan(hostile)
        given = 0
        for _m in find_matches(first_rule[2], first_rule[4] if with_anchor else None, hostile, hostile, scan):
            scan.taken = False
            given += 1
        bounded = bounded and given <= 40
        expect(2 <= given <= 40, "on a hostile line the search went back %d times (a few times are wanted: the bound "
               "keeps the time linear)" % given)
    if bounded:                                                # (without the bound the next check would take hours)
        t0 = time.time()
        kinds("token=" * 100000 + "\n" + ("token=x&") * 100000, md)
        took = time.time() - t0
        expect(took < 20, "a hostile line of one word and an equals sign took %.0f s to check (it must take well "
               "under five)" % took)
    # ---- (S2) A value with a braced word in front ({noop}..., {SSHA}...) closes its brace itself. A brace that
    #      stands later on the line closes something else - the braces of YAML in flow style - and excuses nothing.
    for what, line in (
            ("the line of the review: YAML in flow style", "{" + P + ": {noop}MySecret123}"),
            ("the same with a second key behind it", "{" + P + ": {noop}MySecret123, user: admin}"),
            ("the same with the key in second place", "{user: admin, " + P + ": {noop}MySecret123}"),
            ("a hash with its scheme, in braces", "{user" + P.capitalize() + ": " + ssha + "}"),
            ("a list of mappings", "users: [{name: admin, " + P + ": {bcrypt}" + odd_value + "Abc}]"),
            ("round brackets and braces around it", "({" + P + "={noop}MySecret123})"),
            ("square brackets around it", "[" + P + "={noop}MySecret123]"),
            ("a call around it", "f(" + P + "={noop}MySecret123)"),
            ("a round bracket in front of the value, a brace behind it", "{" + P + ": (" + odd_value + "}"),
            ("a square bracket in front of the value, a round one behind it", "f(" + P + "=[" + odd_value + ")"),
            ("a brace in front of the value, a square bracket behind it", "[" + P + "={" + odd_value + "]")):
        got = check_text(md, line, ctx, {})
        tried.append(line)
        expect("keyword-short" in {k for _, _, k, _ in got},
               "a value with a bracket in front was taken for code whose bracket is closed later: %s" % what)
        expect(not any("MySe" in msg or odd_value[:4] in msg or "W6ph" in msg for _, _, _, msg in got),
               "a secret of the security review was shown: %s" % what)
    for line in ("New-Thing -" + P.capitalize() + " (Get-Secret2 name)", P + " = (prompt1_for_it or default2)",
                 "token = {name1: value2}", "secret = [x1 for x1 in range(3)]", "{" + P + ": {{vault1}}}",
                 "{" + P + ": ${DB_" + P.upper() + "}}", "{" + P + ": {" + P + "}}", P + "s = [pw1_value, pw2_value]"):
        res = kinds(line, md)
        expect(not res, "code in brackets, or a placeholder in braces, was reported (%s): %s"
               % (", ".join(sorted(res)), line[:24]))
    for value, wanted in (("(Get-Thing2", ")"), ("[a1", "]"), ("{a1", "}"), ("((a1)", ")"), ("{noop}x1", None),
                          ("{a}{b1", None), ("(a)b(c", None), ("abc1", None), ("", None)):
        expect(bracket_left_open(value) == wanted, "bracket_left_open() is wrong on %s" % value)

    # ---- (d) the Russian words, a key named in capitals, five more token shapes, ?key= in a URL, a cookie
    ru_pw = _RU_P + "\u044c"
    for kind, what, line in (
            ("keyword-short", "the Russian word for password and a colon", ru_pw + ": " + short_value),
            ("keyword-short", "the same word, letters only in quotes", ru_pw + " = " + q + "correcthorse" + q),
            ("keyword-short", "the same word and a space", ru_pw + " " + short_value),
            ("keyword-short", "the same word and a long dash", ru_pw + " \u2014 " + short_value),
            ("keyword-short", "the same word in another case", _RU_P.upper() + "\u042f: " + short_value),
            ("keyword-short", "the Russian word for token and a colon", _RU_T + ": " + "ab12cd34ef56"),
            ("keyword-short", "the same word and a long dash", _RU_T + " \u2014 " + tick + "ab12cd34ef56" + tick),
            ("keyword-short", "the Russian word for key", _RU_K + " = " + q + "ab12cd34ef56" + q),
            ("keyword-value", "a long value after the Russian word for key", _RU_K + ": " + "Zq" * 14),
            ("keyword-short", "a name in capitals that ends in _KEY", "OPENAI_KEY=" + "abcDEF123456" + "ghiJKL"),
            ("keyword-short", "the same in quotes", "HF_KEY = " + q + "abcDEF123456" + q),
            ("token", "the token shape glpat-", "use glp" + "at-" + "AbCdEf123456GhIjKlMn" + " for it"),
            ("token", "the token shape npm_", "set np" + "m_" + "a1B2c3D4e5F6g7H8i9J0k1L2m3N4o5P6q7R8"),
            ("token", "the token shape pypi-", "pyp" + "i-" + "AgEIcHlwaS5vcmc" + "A1b2C3d4E5f6G7h8I9j0" * 3),
            ("token", "the token shape SG.", "send with S" + "G." + "aBcDeFgHiJkLmNoPqRsT12" + "." + "aBcDeFgHiJkLmNoPqRsTuVwXyZ01234"),
            ("token", "the token shape sk_live_", "stripe sk_" + "live_" + "4eC39HqLyjWDarjtT1zdp7dc"),
            ("keyword-short", "?key= in a URL", "https://host.example.com/api?key=" + "Abc123Def456Ghi789"),
            ("keyword-short", "&key= in a URL", "https://host.example.com/api?v=2&key=" + "Abc123Def456Ghi789"),
            ("keyword-short", "a Cookie line", "Cookie: sessionid=" + "abc123def456ghi789jkl"),
            ("keyword-short", "a Set-Cookie line", "Set-Cookie: sid=" + "abc123def456ghi789jkl" + "; Path=/")):
        got = check_text(md, line, ctx, {})
        tried.append(line)
        expect(kind in {k for _, _, k, _ in got}, "a spelling of review round 3 was not found: %s" % what)
        expect(not any(short_value[:4] in msg or "abc1" in msg or "Abc1" in msg or "ab12" in msg for _, _, _, msg in got),
               "a secret of review round 3 was shown: %s" % what)
    ru_exception = "\u0438\u0441" + _RU_K + "\u0435\u043d\u0438\u0435"       # the word for exception: the word for key is inside
    for line in (ru_exception + ": " + "ab12cd34ef56", _RU_T + "\u043e\u0432: " + "ab12cd34ef56",
                 _RU_T + "\u0438\u0437\u0430\u0442\u043e\u0440 = bpe32k_v2", ru_pw + ": <" + P + ">",
                 "PRIMARY_KEYS = " + q + "id1234" + q, "sort_key = " + q + "id1234" + q, "CACHE_KEY = " + q + "results" + q,
                 "task_" + "live_" + "abcdefgh12345678", "MS" + "G." + "aBcDeFgHiJkLmNoPqRsT12" + "." + "aBcDeFgHiJkLmNoPqRsT12",
                 "pnp" + "m_" + "a1B2c3D4e5F6g7H8i9J0k1L2m3N4o5P6q7R8", "https://host.example.com/api?key=${API_KEY}",
                 "https://host.example.com/api?key=YOUR_API_KEY", "Cookie: <cookie>", "Set-Cookie: theme=dark; Path=/"):
        res = kinds(line, md)
        expect(not res, "a harmless line next to a spelling of review round 3 was reported (%s): %s"
               % (", ".join(sorted(res)), line[:24]))

    # ---- (a) a content that is neither UTF-8 nor UTF-16/32 with a mark: compressed data need not hold a zero byte
    #      (the made-up text is long enough for a checksum without a zero byte; a few variants are tried)
    packed = None
    for variant in range(200):
        rows = "".join("made-up row %d of the packed text\n" % (i * i + variant) for i in range(40))
        data = zlib.compress(("seed %s\n%s = %s%s%s\nthe zzprivate word\n%s" % (seed2, P, q, short_value, q, rows)).encode("ascii"))
        if b"\x00" not in data:
            packed = data
            break
    expect(packed is not None and decode(packed) is None, "compressed data without a zero byte was read as text")
    if packed is not None:
        probs = check_file("v2/coding/ref_public/zz_data.txt", packed, ctx, {}, needles2, ())
        expect([k for _, _, k, _ in probs] == ["binary"] and "not UTF-8" in probs[0][3],
               "compressed data without a zero byte under the name of a text file was not refused as binary")
    expect(decode(bytes(range(1, 256)) * 8) is None and decode("caf\u00e9\n".encode("latin-1")) is None,
           "a content that is not UTF-8 was read as text")
    expect(decode("caf\u00e9 \u043f\u0440\u0438\u0432\u0435\u0442\n".encode("utf-8")) is not None
           and decode(bytes([0xEF, 0xBB, 0xBF]) + b"plain\n") == "plain\n"
           and decode("\ufeffplain\n".encode("utf-16-le")) == "plain\n",
           "a text in UTF-8, or in UTF-16 with a mark, was not read as text")

    # ---- (b) below the three *_public folders only five extensions; a name that begins with results
    for p in ("v2/coding/ref_public/results_new.dat", "v2/coding/ref_public/rows.yaml", "v2/text/ref_public/a/b/data.csv",
              "v2/coding/wrong_public/c01/notes", "v2/coding/accept_public/x.py.dat", "v2/coding/ref_public/rows.PYX",
              "v2/agentic/ref_public/ag01/solution/pkg/data.xml", "results_new.dat", "results_new.yaml", "kept/results.py",
              "v2/coding/ref_public/results_rows.py", "results/a.py", "RESULTS_all.md", "docs/results"):
        expect(never_reason(p) is not None, "the never-list lets %s through" % p)
    for p in ("v2/coding/ref_public/c01.py", "v2/reasoning/ref_public/r01.sql", "v2/text/ref_public/README.md",
              "v2/text/ref_public/t01.txt", "v2/longctx_code/ref_public/l01.json", "v2/coding/wrong_public/c01/a.PY",
              "v2/agentic/ref_public/ag01/wrong/hardcode/pkg/mod.py", "summary_results.py", "docs/the_results.md",
              "v2/coding/ref_publication.dat"):
        expect(never_reason(p) is None, "the never-list stops %s" % p)

    # ---- (c) --require-private and a private list without an entry that fails
    need_list = {"require_seed": False, "require_private": True}
    probs = requirement_problems(need_list, {}, "", False, True, 0)
    expect(len(probs) == 1 and "holds no entry" in probs[0], "with --require-private a private list without an entry must fail")
    expect(not requirement_problems(need_list, {}, "", False, True, 3)
           and not requirement_problems({"require_seed": False, "require_private": False}, {}, "", False, True, 0),
           "a private list with entries, or an emptied one without --require-private, must not fail")
    tmp = tempfile.mkdtemp(prefix="repo_guard_selftest_")
    saved_env = os.environ.get("REPO_GUARD_PRIVATE")
    try:
        emptied = os.path.join(tmp, "emptied_list.txt")
        with open(emptied, "w", encoding="utf-8") as fh:
            fh.write("# every entry was taken out\nnote: zzcounted\n")
        os.environ["REPO_GUARD_PRIVATE"] = emptied
        for wanted, opts_now in ((1, need_list), (0, {"require_seed": False, "require_private": False})):
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                rc = run(tmp, [], FolderReader(tmp), dict(opts_now, strict=False, show_allowed=False, max=12, whole=False))
            expect(rc == wanted and ("holds no entry that fails" in buf.getvalue()) == bool(wanted),
                   "a run with an emptied private list: exit code %d was wanted" % wanted)
    finally:
        if saved_env is None:
            os.environ.pop("REPO_GUARD_PRIVATE", None)
        else:
            os.environ["REPO_GUARD_PRIVATE"] = saved_env
        shutil.rmtree(tmp, ignore_errors=True)

    # ======================== the release reviews of 2026-12-10: three more items
    # ---- (N1) an offset written out behind a time that is BUILT: format fields stand where its digits would.
    #      The made-up offsets are those of a far place; none is the offset of a machine of ours.
    far, far4 = "+13" + ":00", "+13" + "00"
    for what, line in (
            ("the literal of the review: T, hours, two percent fields", "stamp = " + q + "2026-12-07T10:%02d:%02d" + far + q + " % (m, s)"),
            ("three percent fields", q + "%04d-%02d-%02dT%02d:%02d:%02d" + far + q),
            ("a field for the hours only", q + "T%02d:00:00" + far + q),
            ("a field for the minutes only", "at 10:%02d" + far),
            ("a field, then two digits", "at %02d:30" + far),
            ("the fields of strftime", "time.strftime(" + q + "%Y-%m-%dT%H:%M:%S" + far + q + ")"),
            ("the fields of strftime, an offset of four digits", q + "%H:%M:%S" + far4 + q),
            ("the fields of strftime, a fraction", q + "%H:%M:%S.%f" + far + q),
            ("the fields of strftime, a space", q + "%H:%M:%S " + far + q),
            ("fields in braces", "f" + q + "{h:02d}:{m:02d}:{s:02d}" + far + q),
            ("empty braces", q + "{}:{}:{}" + far + q + ".format(h, m, s)"),
            ("a template", "T{{hh}}:{{mm}}:{{ss}}" + far),
            ("variables of a shell in braces", "echo " + q + "${hh}:${mm}-05" + ":00" + q),
            ("variables of a shell", "echo " + q + "$h:$m" + far + q),
            ("the letters of a date format", "Get-Date -Format " + q + "yyyy-MM-ddTHH:mm:ss" + far + q),
            ("the letters of a date format, a fraction", "HH:mm:ss.fff" + far),
            ("the letters in capitals, as a document writes them", "YYYY-MM-DDTHH:MM:SS" + far),
            ("the letters and an apostrophe", "HH:mm:ss'" + far + "'"),
            ("a field in braces for the hours only, then two digits", "at {h:02d}:30" + far),
            ("a variable in braces for the hours only, a minus sign", "${hh}:00:00-05" + ":00"),
            ("a field of a template for the hours only", "at {{hh}}:15" + far),
            ("the whole time as one percent field", q + "%sT%s" + far + q + " % (day, clock)"),
            ("the whole time as one field in braces", "f" + q + "{day}T{clock}" + far + q),
            ("the whole stamp as one variable of a shell", "echo " + q + "${stamp}" + far + q),
            ("one field after the letter T, a minus sign", q + "%sT%s-05" + ":00" + q),
            ("one field after the letter T, an offset of four digits", q + "{0}T{1}" + far4 + q),
            ("a percent field of two letters", "String.format(" + q + "%tT" + far + q + ", now)"),
            ("percent fields with a position", q + "%1$tH:%1$tM:%1$tS" + far + q),
            ("percent fields with a length letter", "printf(" + q + "%02ld:%02ld" + far + q + ", h, m)")):
        got = check_text("made/up.py", line, ctx, {})
        tried.append(line)
        expect([k for _, _, k, _ in got] == ["tz-offset"],
               "an offset behind a time built from format fields must be reported, and once: %s" % what)
    for line in (q + "%H:%M:%S+00" + ":00" + q, q + "%H:%M:%SZ" + q, q + "%H:%M:%S%z" + q, q + "%02d:%02d-%02d:%02d" + q,
                 q + "{}:{}+{}" + q, q + "%s:%d+1" + q, "HH:MM-HH:MM", "from HH:mm to HH:mm", q + "%d:%02d+99" + ":00" + q,
                 "x = {a}:{b} + 12", "ratio %d:%d", q + "{:02d}:{:02d}" + q, "key: ${VALUE}", "url: http://host:%d/path",
                 "T%02d:%02d:%02d", "s[i:j]+s[10:20]", "mm:ss elapsed", "a::b+12", q + "from %s-10" + ":30" + q,
                 q + "%s-12" + ":30" + q, q + "%sT%s+00" + ":00" + q, "x = {a}+{b}", q + "%d+10" + q, "${A}+${B}:00",
                 q + "{day}T{clock}Z" + q, "total: %d+12 items", q + "%s+1300 items" + q, "LIMIT %d-0100",
                 q + "%tT" + q, "T%s" + "+%s"):
        res = kinds(line, "made/up.py")
        expect(not res, "a harmless line with a format field was reported (%s): %s" % (", ".join(sorted(res)), line[:20]))
    t0 = time.time()
    kinds((":%02d" * 50000) + "\n" + ("%S:" * 50000) + "\n" + ("{" * 100000) + ":" + ("$" * 100000) + "\n"
          + ("%02d:00:" * 40000) + "\n" + (":ss." * 50000), "made/up.py")
    took = time.time() - t0
    expect(took < 20, "long rows of format fields took %.0f s to check (they must take well under one)" % took)
    tried.pop()                                                # too long for the comparison below

    # ---- (N2) the local file that names the copy target of a publication is on the never-list: a line
    #      "!/publish_target..." in .gitignore lets it past the ignore test, not past this list
    for p in ("publish_target.local.txt", "publish_target.txt", "publish_target_gpu.txt", "kept/publish_target.local.txt",
              "PUBLISH_TARGET.LOCAL.TXT", "publish_target.local.txt.old"):
        expect(never_reason(p) is not None, "the never-list lets %s through" % p)
    for p in ("publish.ps1", "publish_gate.py", "selftest_publish.ps1", "docs/publish_targets.md", "publish_target_check.py"):
        expect(never_reason(p) is None, "the never-list stops %s" % p)

    # ---- (N3) the way out for a contributor whose account or computer name is an ordinary word of the files:
    #      the variable REPO_GUARD_MACHINE_NAMES=note. It turns the findings of a commit or a push into notes,
    #      the script says that it is set - and on the workstation it is not followed.
    expect(is_workstation("x/list.txt", {}, False) and is_workstation(None, {}, True) and is_workstation(None, None, False)
           and is_workstation(None, {"exact": [b"1"]}, False) and not is_workstation(None, {}, False),
           "is_workstation() does not know the workstation by its seed file or its private word list")
    tmp = tempfile.mkdtemp(prefix="repo_guard_selftest_")
    saved_env = {k: os.environ.pop(k, None) for k in ("REPO_GUARD_PRIVATE", NAMES_VARIABLE)}
    saved_names = machine_users, machine_names
    try:
        globals()["machine_users"] = lambda: ["zzlocaluser"]
        globals()["machine_names"] = lambda: ["zzboxname"]
        with open(os.path.join(tmp, "notes.txt"), "wb") as fh:
            fh.write(b"the zzlocaluser of a bench is a mark on zzboxname\n")
        listed = os.path.join(tmp, "a_list.txt")
        with open(listed, "w", encoding="utf-8") as fh:
            fh.write("zzprivate\n")
        item = [("notes.txt", "notes.txt", "notes.txt")]
        base_opts = {"strict": False, "show_allowed": False, "max": 12, "whole": False, "require_seed": False,
                     "require_private": False}

        def names_run(value, names_fail=True, strict=False, private=None):
            for key, v in ((NAMES_VARIABLE, value), ("REPO_GUARD_PRIVATE", private)):
                if v is None:
                    os.environ.pop(key, None)
                else:
                    os.environ[key] = v
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                rc = run(tmp, item, FolderReader(tmp), dict(base_opts, names_fail=names_fail, strict=strict))
            return rc, buf.getvalue()

        rc, printed = names_run(None)
        expect(rc == 1 and " user-name:" in printed and " machine-name:" in printed and NAMES_VARIABLE + "=note" in printed
               and "2 finding(s) above are names of THIS machine" in printed,
               "where a commit is checked a name of the machine is a finding, and the way out must be named")
        rc, printed = names_run("note")
        expect(rc == 0 and " user-name:" not in printed and "is set: the names of this machine are searched for" in printed
               and "note: a user name of this machine stands in 1 place(s)" in printed
               and "note: the name of this machine stands in 1 place(s)" in printed
               and "zzlocaluser" not in printed and "zzboxname" not in printed,
               "with %s=note a name of the machine must be a note where a commit is checked, and the script must say "
               "that the variable is set" % NAMES_VARIABLE)
        rc, printed = names_run("NOTE ")
        expect(rc == 0, "the value of %s is read without regard to case and spaces" % NAMES_VARIABLE)
        rc, printed = names_run("note", private=listed)
        expect(rc == 1 and " user-name:" in printed and "was NOT followed: this is the workstation" in printed
               and "finding(s) above are names of THIS machine" not in printed,
               "on the workstation (the private word list is here) %s=note must not be followed" % NAMES_VARIABLE)
        rc, printed = names_run("note", strict=True)
        expect(rc == 1 and " user-name:" in printed and "was NOT followed: with --strict" in printed,
               "with --strict %s=note must not be followed" % NAMES_VARIABLE)
        for value in ("1", "off", "yes"):
            rc, printed = names_run(value)
            expect(rc == 1 and "is not understood" in printed, "a value of %s other than note must change nothing" % NAMES_VARIABLE)
        rc, printed = names_run("note", names_fail=False)
        expect(rc == 0 and "it is one when a commit or a push is checked" in printed,
               "a plain run in a clone must say that a name of the machine is a finding where a commit is checked")
        os.environ.pop("REPO_GUARD_PRIVATE", None)
        # the other checks are made as always: a listed word, a secret and a path are findings with the variable
        with open(os.path.join(tmp, "notes.txt"), "wb") as fh:
            fh.write(("made by zzlocaluser\n" + P + " = " + q + short_value + q + "\n").encode("ascii"))
        rc, printed = names_run("note")
        expect(rc == 1 and " keyword-short:" in printed and " user-name:" not in printed,
               "with %s=note every other finding must stay a finding" % NAMES_VARIABLE)
        # the identity of a commit: the contributor's login is often the account name of the machine
        own = "zzlocaluser <1234567+zzlocaluser" + NOREPLY_SUFFIX + "> 1796799927 +0000"
        fail_ctx = make_ctx([], [], ["zzlocaluser"], False, ["zzboxname"], True)
        soft_ctx = make_ctx(["zzprivate"], [], ["zzlocaluser"], False, ["zzboxname"], False)
        expect(len(identity_problems("author", own, fail_ctx)) == 2,
               "a user name of this machine in the name and the address of a commit must be two findings")
        expect(not identity_problems("author", own, soft_ctx) and soft_ctx["identity_notes"] == 2,
               "with %s=note the account name in the identity of a commit must be counted, not refused" % NAMES_VARIABLE)
        expect(len(identity_problems("author", "zzprivate <1234567+zzlocaluser" + NOREPLY_SUFFIX + "> 1796799927 +13" + "00",
                                     soft_ctx)) == 2,
               "with %s=note a listed word and an offset in the identity of a commit must stay findings" % NAMES_VARIABLE)
        # a plain run on the workstation: a name of the machine is a finding there in every mode
        rc, printed = names_run(None, names_fail=False, private=listed)
        expect(rc == 1 and " user-name:" in printed, "on the workstation a name of the machine must be a finding in a plain run")
        # --commit-identity itself, in a scratch repository: the account name is the name and the login of the author
        saved_env.update({k: os.environ.pop(k) for k in list(os.environ) if k.upper().startswith("GIT_")})
        own_mail = "1234567+zzlocaluser" + NOREPLY_SUFFIX
        os.environ.update({"GIT_AUTHOR_NAME": "zzlocaluser", "GIT_AUTHOR_EMAIL": own_mail, "GIT_AUTHOR_DATE": "1796799927 +0000",
                           "GIT_COMMITTER_NAME": "zzlocaluser", "GIT_COMMITTER_EMAIL": own_mail,
                           "GIT_COMMITTER_DATE": "1796799927 +0000"})
        for key in ("GIT_AUTHOR_NAME", "GIT_AUTHOR_EMAIL", "GIT_AUTHOR_DATE", "GIT_COMMITTER_NAME", "GIT_COMMITTER_EMAIL",
                    "GIT_COMMITTER_DATE"):
            saved_env.setdefault(key, None)
        id_repo = os.path.join(tmp, "identity")
        try:
            made = subprocess.run(["git", "init", "-q", id_repo], stdout=subprocess.PIPE, stderr=subprocess.PIPE).returncode
        except OSError:
            made = 127
        if made != 0:
            expect(False, "git could not be started: the cases about %s and the identity of a commit were not run" % NAMES_VARIABLE)
        else:
            def identity_run(value, private=None):
                for key, v in ((NAMES_VARIABLE, value), ("REPO_GUARD_PRIVATE", private)):
                    if v is None:
                        os.environ.pop(key, None)
                    else:
                        os.environ[key] = v
                buf = io.StringIO()
                with contextlib.redirect_stdout(buf):
                    rc = commit_identity(id_repo)
                return rc, buf.getvalue()

            rc, printed = identity_run(None)
            expect(rc == 1 and printed.count("holds a user name of this machine") == 4
                   and "4 finding(s) above are names of THIS machine" in printed and "zzlocaluser" not in printed,
                   "--commit-identity must refuse the account name of this machine in the identity of a commit, and name the way out")
            rc, printed = identity_run("note")
            expect(rc == 0 and "is set: the names of this machine are searched for" in printed
                   and "stands in the name or the address of the commit, 4 time(s)" in printed and "zzlocaluser" not in printed,
                   "with %s=note --commit-identity must count the account name, not refuse it, and say that the variable is set"
                   % NAMES_VARIABLE)
            rc, printed = identity_run("note", private=listed)
            expect(rc == 1 and "was NOT followed: this is the workstation" in printed
                   and printed.count("holds a user name of this machine") == 4 and "names of THIS machine" not in printed,
                   "on the workstation --commit-identity must not follow %s=note" % NAMES_VARIABLE)
    finally:
        globals()["machine_users"], globals()["machine_names"] = saved_names
        for key, v in saved_env.items():
            if v is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = v
        remove_tree(tmp)

    # ======================== the independent audit of commit 67ed5fa (2026-12-10), section 3
    # ---- (A1) the head of a live set over several lines, or written with escapes. JSON and YAML allow the value
    #      on the next line; JSON may write any letter as a backslash, u and four hex digits.
    esc = bs + "u"
    for what, path, text in (
            ("JSON over lines (the audit's case)", "x.json", "{" + q + "benchmark" + q + ": " + q + "v2.0" + q + ",\n  " + q + "set" + q + ":\n    " + q + "live" + q + "\n}"),
            ("YAML over lines (the audit's case)", "x.yaml", "benchmark: v2.0\n" + "set:\n  live\n"),
            ("the letter l as an escape (the audit's case)", "x.json", "{" + q + "set" + q + ": " + q + esc + "006cive" + q + "}"),
            ("every letter as an escape", "x.json", "{" + q + "set" + q + ": " + q + esc + "006c" + esc + "0069" + esc + "0076" + esc + "0065" + q + "}"),
            ("an escape in capitals", "x.json", "{" + q + "set" + q + ": " + q + esc + "006Cive" + q + "}"),
            ("the s of set as an escape", "x.json", "{" + q + esc + "0073et" + q + ": " + q + "live" + q + "}"),
            ("the quotes as escapes", "x.json", "{" + q + "set" + q + ": " + esc + "0022live" + esc + "0022}"),
            ("the colon on the next line", "x.json", "{" + q + "set" + q + "\n  : " + q + "live" + q + "}"),
            ("empty lines between", "x.json", "{" + q + "set" + q + ":\n\n\n   " + q + "live" + q + "}"),
            ("over lines and an escape", "x.json", "{" + q + "set" + q + ":\n  " + q + esc + "006cive" + q + "}"),
            ("JSON in a string, an escaped line end", "x.py", "H = " + q + "{" + bs + q + "set" + bs + q + ":" + bs + "n  " + bs + q + "live" + bs + q + "}" + q),
            ("YAML in a string with escaped line ends", "x.py", "Y = " + q + "benchmark: v2.0" + bs + "n" + "set: live" + bs + "n" + q),
            ("YAML, a quoted value with an escape", "x.yaml", "set: " + q + esc + "006cive" + q + "\n"),
            ("YAML over lines with CR LF", "x.yaml", "benchmark: v2.0\r\n" + "set:\r\n  live\r\n"),
            ("YAML over lines, quoted", "x.yaml", "'set':" + "\n    'live'\n"),
            ("a plain head on a line that has an escape elsewhere", "x.json", "{" + q + "set" + q + ": " + q + "live" + q + ", " + q + "n" + q + ": " + q + esc + "0041" + q + "}"),
            ("YAML in a string, the hex escape of Python", "x.py", "s = " + q + "benchmark: v2.0" + bs + "n" + "set: " + bs + "x6cive" + bs + "n" + q),
            # the external audit of 2026-12-11, 5.3: any letter of set may be the escaped one (the decoded copy was
            # made only when the text held the word set or an escape of its s)
            ("the e of set as an escape", "x.json", "{" + q + "s" + esc + "0065t" + q + ": " + q + "live" + q + "}"),
            ("the t of set as an escape", "x.json", "{" + q + "se" + esc + "0074" + q + ": " + q + "live" + q + "}"),
            ("a capital S as an escape", "x.json", "{" + q + esc + "0053et" + q + ": " + q + "live" + q + "}"),
            ("the s of set as the long escape", "x.json", "{" + q + bs + "U00000073et" + q + ": " + q + "live" + q + "}"),
            ("YAML in a string, a capital S as a hex escape", "x.py", "s = " + q + "benchmark: v2.0" + bs + "n" + bs + "x53et: live" + bs + "n" + q),
            ("YAML in a string, the e as a hex escape", "x.py", "s = " + q + "benchmark: v2.0" + bs + "n" + "s" + bs + "x65t: live" + bs + "n" + q)):
        got = check_text(path, text, ctx, {})
        tried.append(text)
        expect([k for _, _, k, _ in got] == ["live-set"], "the head of a live set must be found, once: %s" % what)
    # ... and the fingerprint of a live set with a letter or a digit written as an escape (5.3: the rule
    # live-fingerprint was never tried on the decoded copy). Plain, it is found once - not twice.
    for what, text in (("the l as an escape", "{" + q + "seed" + q + ": " + q + esc + "006cive-" + fingerprint[5:] + q + "}"),
                       ("a hex digit as an escape", "{" + q + "seed" + q + ": " + q + "live-" + esc + "00" + "%02x" % ord(fingerprint[5]) + fingerprint[6:] + q + "}"),
                       ("the hyphen as a hex escape", "s = " + q + "live" + bs + "x2d" + fingerprint[5:] + q),
                       ("plain, on a line that has an escape elsewhere", "{" + q + "seed" + q + ": " + q + fingerprint + q + ", " + q + "n" + q + ": " + q + esc + "0041" + q + "}")):
        got = check_text("x.json", text, ctx, {})
        tried.append(text)
        expect([k for _, _, k, _ in got] == ["live-fingerprint"], "the fingerprint of a live set must be found, once: %s (%s)" % (what, [k for _, _, k, _ in got]))
    fixture_esc = "x = " + q + esc + "006cive-" + "0123456789ab" + q
    expect(not check_text("v2/coding/selftest.py", fixture_esc, ctx, {}), "the fixture fingerprint of a v2 selftest, written with an escape, was reported")
    expect([k for _, _, k, _ in check_text("v2/coding/gen.py", fixture_esc, ctx, {})] == ["live-fingerprint"],
           "the fixture fingerprint written with an escape is reported outside the selftests (allowed only in them)")
    got = check_text("x.json", "{\n  " + q + "a" + q + ": 1,\n  " + q + "set" + q + ": " + q + esc + "006cive" + q + "\n}", ctx, {})
    expect([(n, k) for n, _, k, _ in got] == [(3, "live-set")], "a head written with escapes must be reported on its own line")
    for text in ("{" + q + "set" + q + ": " + q + "public" + q + "}", "set:\n  public\n", "{" + q + "set" + q + ": " + q + esc + "0070ublic" + q + "}",
                 "{" + q + "set" + q + ": " + q + "lively" + q + "}", "set:\n  - live\n  - public\n", "The set\nlive answers are kept apart.",
                 "{" + q + "subset" + q + ":\n " + q + "live" + q + "}", "set:\nlive: true\n", "set: public\nlive\n", "x = " + q + esc + "006cive" + q,
                 "set:\nlive\n", q + "set" + q + ", " + q + "live" + q,
                 # escapes that decode to no head and no fingerprint (5.3: the copy is now made for every escape)
                 "{" + q + "s" + esc + "0065t" + q + ": " + q + "public" + q + "}", "{" + q + esc + "0053ubset" + q + ":\n " + q + "live" + q + "}",
                 "x = " + q + esc + "006cive-" + "0123456789a" + q, "x = " + q + "live" + bs + "x2d" + "0123456789abc" + q,
                 "x = " + q + "a" + esc + "006cive-" + "0123456789ab" + q):
        res = kinds(text, "x.json")
        expect(not res, "a harmless line was reported as the head of a live set (%s): %r" % (", ".join(sorted(res)), text[:30]))

    # ---- (2026-12-12) a match that an exception lets through does not hide a head or a fingerprint written with
    #      escapes on the same line. Until then the decoded copy skipped every line on which the plain search had
    #      matched the kind, also when an exception had let that match through (a security review of the
    #      integration of the external audit of 2026-12-11). The made-up fingerprint below is named by no exception.
    other_fp = "live-" + "9d" * 6
    fixture_fp = "live-" + "0123456789ab"
    described = "  " + q + "set" + q + ": " + q + "live" + q + ",   (the seed is " + "live-<12 hex digits>" + ")"

    def allow_index(kind, pat, text):
        hits = [i for i, (k, p, rx, _why, _line_rx) in enumerate(ALLOW)
                if k == kind and p == pat and rx is not None and re.fullmatch(rx, text, re.I | re.S)]
        return hits[0] if len(hits) == 1 else None

    i_fixture = allow_index("live-fingerprint", "v2/*selftest*.py", fixture_fp)
    i_described = allow_index("live-set", "v2/README.md", "set" + q + ": " + q + "live")
    expect(i_fixture is not None and i_described is not None,
           "the exceptions of the made-up fingerprint of the v2 selftests and of the head described in v2/README.md are not found")
    for what, path, text, kind in (
            ("the made-up fingerprint of a v2 selftest, and a fingerprint with an escaped l", "v2/coding/selftest.py",
             "x = [" + q + fixture_fp + q + ", " + q + esc + "006cive-" + other_fp[5:] + q + "]", "live-fingerprint"),
            ("the made-up fingerprint of a v2 selftest, and a fingerprint with an escaped hex digit", "v2/text/selftest.py",
             "x = (" + q + fixture_fp + q + ", " + q + "live-" + bs + "x" + "%02x" % ord(other_fp[5]) + other_fp[6:] + q + ")", "live-fingerprint"),
            ("a fingerprint the coding README names on its own sentence, and a fingerprint with an escaped l", "v2/coding/README.md",
             "  `" + fingerprint + "` before). The generator drew it; see also " + q + esc + "006cive-" + other_fp[5:] + q, "live-fingerprint"),
            ("the head v2/README.md describes, and a head as YAML in a string with an escaped l", "v2/README.md",
             described + " s = " + q + "benchmark: v2.0" + bs + "nset: " + bs + "x6cive" + bs + "n" + q, "live-set"),
            ("the head v2/README.md describes, and a head as JSON over an escaped line end with an escaped l", "v2/README.md",
             described + " {" + q + "set" + q + ":" + bs + "n" + q + esc + "006cive" + q + "}", "live-set")):
        tried.append(text)
        got = check_text(path, text, ctx, {})
        expect([k for _, _, k, _ in got] == [kind],
               "a %s written with escapes must be found once on a line where an exception lets another match through: %s (%s)"
               % (kind, what, [k for _, _, k, _ in got]))
    # ... and what the exception lets through is not reported, and the exception is counted once: a match without
    # an escape is decoded to itself. (The second case is a head at the start of a line, which both live-set rules
    # match: the line-shaped match of the decoded copy is the same place, not a second head.)
    for what, path, text, idx in (
            ("the made-up fingerprint of a v2 selftest on a line with an escape elsewhere", "v2/coding/selftest.py",
             "x = [" + q + fixture_fp + q + ", " + q + esc + "0041" + q + "]", i_fixture),
            ("the head v2/README.md describes, at the start of a line with an escape elsewhere", "v2/README.md",
             described + " " + q + esc + "0041" + q, i_described),
            ("the made-up fingerprint of a v2 selftest twice, once with an escaped l", "v2/coding/selftest.py",
             "x = [" + q + fixture_fp + q + ", " + q + esc + "006cive-" + fixture_fp[5:] + q + "]", i_fixture)):
        tried.append(text)
        used = {}
        got = check_text(path, text, ctx, used)
        expect(not got and idx is not None and used.get(idx) == 1 and sum(used.values()) == 1,
               "what an exception lets through must not be reported, and the exception counted once: %s (%s, %s)"
               % (what, [k for _, _, k, _ in got], sorted(used.values())))

    # ---- (A3) a network path written with forward slashes, where a string or a token begins
    for what, line in (("in quotes (the audit's case)", "SHARE = " + q + "//my" + "server/private_share/data" + q),
                       ("after a space", "net use Z: " + "//my" + "server/share"),
                       ("at the start of a line", "//file" + "server7/backup/models"),
                       ("in single quotes", "p = '" + "//nas" + "-01/share'"),
                       ("after an equals sign", "path=" + "//my" + "server/data"),
                       ("after a bracket", "open(r" + q + "//my" + "server/share/x.txt" + q + ")")):
        expect("net-path" in kinds(line), "a network path with forward slashes was not found: %s" % what)
    for line in ("url = 'https://my" + "server/share'", "// comment here", "x = 1; //TODO fix this", "n = a //b",
                 "p = " + q + "//local" + "host/share" + q, "<script src=" + q + "//cdn.example.com/lib.js" + q + ">",
                 "file:///tmp/x/y", "s3://bucket/key/x", "half = n//2", "see //server/share in the usage line",
                 "x = y // z / w", "/// <reference path=" + q + "a.d.ts" + q + " />", "# //a/b"):
        res = kinds(line)
        expect(not res, "a harmless line with two slashes was reported (%s): %s" % (", ".join(sorted(res)), line[:24]))

    # ---- (A4) a secret in a list (YAML, block style) below a name that holds a keyword; a list in brackets
    for what, text in (("the audit's lines", "passwords:\n  - SuperSecretPass123\n"),
                       ("an item in quotes", "db_passwords:\n  - " + q + "Kd82mXq7pLw" + q + "\n"),
                       ("an item at the indentation of the name", "secrets:\n- Kd82mXq7pLw9\n"),
                       ("a comment line between", "api_keys:\n  # the first one\n  - Kd82mXq7pLw9\n"),
                       ("the second item, behind a placeholder", "passwords:\n  - <your password>\n  - Kd82mXq7pLw9\n"),
                       ("the name as an item of a list", "- passwords:\n    - Kd82mXq7pLw9\n"),
                       ("the name in quotes", q + "passwords" + q + ":\n  - Kd82mXq7pLw9\n"),
                       ("a comment behind the name", "passwords:   # keep these\n  - Kd82mXq7pLw9\n"),
                       ("an item behind a short one", "passwords:\n  - short\n  - Kd82mXq7pLw9\n"),
                       ("JSON: the first item of a list in brackets", q + "passwords" + q + ": [" + q + "SuperSecretPass123" + q + "]"),
                       ("YAML flow style: the first item in quotes", "passwords: [ '" + "Kd82mXq7pLw" + "', 'x' ]")):
        got = check_text("x.yaml", text, ctx, {})
        tried.append(text)
        expect([k for _, _, k, _ in got] == ["keyword-short"], "a secret in a list below a password name must be found, once: %s" % what)
    for text in ("passwords:\n  - <your password>\n  - ${PASS}\n", "passwords:\nother: Kd82mXq7pLw9\n",
                 "tokens:\n  - " + q + "</s>" + q + "\n  - " + q + "<|im_end|>" + q + "\n", "password_hashes:\n  - abc123def456ghi\n",
                 "passwords:\n  - changeme\n", "passwords: []\n- Kd82mXq7pLw9\n", "Passwords:\n\n- Use a long one.\n- Never reuse 1 twice.\n",
                 "pass:\n  - test_c12_config_parse\n  - t05_log_parse\n", "max_tokens:\n  - 4096\n", "password_fields = [" + q + "password" + q + ", " + q + "confirm" + q + "]"):
        res = kinds(text, "x.yaml")
        expect(not res, "a harmless list was reported (%s): %r" % (", ".join(sorted(res)), text[:30]))

    # ---- (A5) a listed word inside a name in camelCase: the name is split where its words begin
    for line in ("myZzprivateHere = 1", "ZzprivateHere = 1", "myZzprivate = 1", "myZZPRIVATEHere = 1", "theHTTPZzprivate"):
        expect("private-word" in kinds(line), "a listed word inside camelCase was not found: %s" % line)
    for line in ("myzzprivatehere = 1", "notzzprivately", "MYZZPRIVATEHERE"):
        expect("private-word" not in kinds(line), "a listed word was found where no camelCase word begins or ends: %s" % line)
    camel_users = make_ctx([], [], ["zzcamelusr"], False)
    expect(any(k == "user-name" for _, _, k, _ in check_text("x.py", "theZzcamelusrBox = 1", camel_users, {})),
           "the user name of this machine inside camelCase was not found")

    # ---- (A6) a folder wrong or accept at any depth under v2/, as ref/ - but not inside the three public folders
    for p in ("v2/coding/sub/wrong/x.py", "v2/coding/sub/accept/x.py", "v2/agentic/x/y/wrong/z.py", "v2/text/a/accept/b.json",
              "v2/WRONG/x.py", "v2/retired/s01/coding/wrong/x.py", "kept/v2/coding/deep/accept/x.py"):
        expect(never_reason(p) is not None, "the never-list lets %s through" % p)
    for p in ("v2/agentic/ref_public/ag01/wrong/hardcode/pkg/mod.py", "v2/coding/ref_public/a/accept/b.py",
              "v2/coding/wrong_public/x/wrong_answers.py", "v2/coding/tasks/wrong_answers.py", "docs/wrong/x.md",
              "v2/coding/accept_public/y/accept.py"):
        expect(never_reason(p) is None, "the never-list stops %s" % p)

    # ---- (A8) the design of retired seasons (question Q17): two safeguards for the exception that will come.
    #      (1) the block of released seasons in .gitignore must stand ABOVE the never-list, so that the
    #      never-list wins over it - tried on made-up texts; a file without the marks passes.
    never_block = list(NEVER_BLOCK_LINES) + ["*seed_live*", "*.bak*"]
    group = [RELEASED_OPEN + " (one group per season)", "# s01: released", "!/v2/retired/s01/FILES.json",
             "!/v2/retired/s01/coding/ref/**", RELEASED_CLOSE]
    for what, lines_, wanted in (
            ("no marks", ["*", "!/README.md"] + never_block, False),
            ("the block above the never-list", ["*", "!/README.md"] + group + never_block, False),
            ("the never-list above and below the block", ["*"] + never_block + group + never_block, False),
            ("the block below the never-list", ["*"] + never_block + group, True),
            ("the block between *.bak and *.log", ["*"] + never_block[:3] + group + never_block[3:], True),
            ("the block below the line *seed*.txt only", ["*", "*seed*.txt"] + group + [x for x in never_block if x != "*seed*.txt"], True),
            ("the block above, a credential line missing", ["*"] + group + [x for x in never_block if x != "*.pem"], True),
            ("the closing mark twice", ["*"] + group + never_block + [RELEASED_CLOSE], True),
            ("the closing mark only, below", ["*"] + never_block + [RELEASED_CLOSE], True),
            ("the marks in the wrong order", ["*", RELEASED_CLOSE, RELEASED_OPEN] + never_block, True)):
        probs = ignore_shape_problems(("\n".join(lines_) + "\n").encode("utf-8"))
        expect(bool(probs) == wanted, "the block of released seasons in .gitignore: %s must %s" % (what, "be a finding" if wanted else "pass"))
    if os.path.isfile(ignore_file):
        with open(ignore_file, "rb") as fh:
            expect(not released_block_problems(fh.read().decode("utf-8-sig", "replace").splitlines()),
                   "the .gitignore next to this script holds a block of released seasons that does not stand above its never-list")
    #      (2) a seed file of a retired season is refused even when SEASON.json says that its seed was published:
    #      the seed is published as a number in SEASON.json, the file seed_live.txt never enters
    season = "{" + q + "season" + q + ": " + q + "s01" + q + ", " + q + "published" + q + ": {" + q + "seed" + q + ": true, " + q + "answers" + q + ": true}}\n"
    expect(not check_file("v2/retired/s01/SEASON.json", season.encode("ascii"), ctx, {}, {}, ()),
           "a SEASON.json that says the seed was published must pass")
    for p in ("v2/retired/s01/seed_live.txt", "v2/retired/s01/coding/seed_live.txt", "v2/retired/s01/seed_live.txt.bak",
              "v2/retired/s01/old_seed.txt"):
        expect(any(k == "never-list" for _, _, k, _ in check_file(p, b"4815162342\n", ctx, {}, {}, ())),
               "%s must be refused, whatever SEASON.json says" % p)

    # ---- (A2) the hooks look for the seed file in the working folder AND in the main working folder of a linked
    #      worktree (the folder above the shared git directory). The end-to-end script runs them in a real worktree.
    hooks_dir = os.path.join(HERE, "tools_repo", "hooks")
    for hook in ("pre-commit", "pre-merge-commit", "pre-push"):
        hp = os.path.join(hooks_dir, hook)
        if os.path.isfile(hp):
            with open(hp, "r", encoding="utf-8") as fh:
                src = fh.read()
            expect('[ -f "$root/v2/seed_live.txt" ]' in src and '[ -f "$(dirname "$common")/v2/seed_live.txt" ]' in src
                   and '--require-seed --require-private' in src,
                   "the hook %s does not look for the seed file in the main working folder of a linked worktree" % hook)

    # ======================== the sceptic's verdict on round 4 (2026-12-10): prose, a PowerShell call, the budget of a
    #                          line, web addresses, and the history of this script
    # ---- (V1) a word that names a secret, then one to three words or a note in brackets, then a colon (or an
    #      equals sign, a dash, the word is), then the value: how a note is written in prose and in Markdown.
    def ru(*codes):
        return "".join(chr(c) for c in codes)
    ru_pw_cap = ru(0x41f) + ru_pw[1:]                                  # the Russian word for password, capital first
    ru_for, ru_of = ru(0x434, 0x43b, 0x44f), ru(0x43e, 0x442)          # "for", "of"
    ru_server, ru_router, ru_bot = ru(0x441, 0x435, 0x440, 0x432, 0x435, 0x440, 0x430), ru(0x440, 0x43e, 0x443, 0x442, 0x435, 0x440, 0x430), ru(0x431, 0x43e, 0x442, 0x430)
    ru_token = _RU_T
    V = odd_value + "9"
    T = "Rt5Wq3" + "eHy72nB9xZ"
    for what, path, line in (
            ("[1] password for the server", md, P + " for the server: " + V),
            ("[2] DB password (prod)", md, "DB " + P + " (prod): " + V),
            ("[3] the token for the tunnel", md, "the token for the tunnel: " + T),
            ("[4] Password for admin =", md, P.capitalize() + " for admin = " + V),
            ("[5] the same in Russian", md, ru_pw + " " + ru_for + " " + ru_server + ": " + V),
            ("[6] Password for user admin", md, P.capitalize() + " for user admin: " + V),
            ("[7] SSH password for a host", md, "SSH " + P + " for gpu-host: " + V),
            ("[8] Root password on the box - V", md, "Root " + P + " on the box - " + V),
            ("[9] Token (read-only)", md, "Token (read-only): " + T),
            ("[10] a list item, the value in backticks", md, "- " + P + " for wifi: " + tick + V + tick),
            ("[11] the name and the words in bold", md, "**" + P.capitalize() + " for admin:** " + V),
            ("[12] Russian, a capital letter, the word of", md, ru_pw_cap + " " + ru_of + " " + ru_router + ": " + V),
            ("[13] Russian, the word for token", md, ru_token + " " + ru_for + " " + ru_bot + ": " + T),
            ("the words and then the word is", md, "The " + P + " of admin is " + V),
            ("a long dash", md, P.capitalize() + " for the NAS " + chr(0x2014) + " " + V),
            ("a value in quotes after a password word: letters only", md, P + " for the tester: " + q + "abcdefgh" + q),
            ("a note in brackets, then words", md, "Token (old) for the bot: " + T),
            ("api key for the service", md, "api key for the service: " + T),
            ("secret of the webhook =", md, "Secret of the webhook = " + T),
            ("a comment in code", "x.py", "# " + P + " for the db: " + V),
            ("a bold name, then words", md, "**DB " + P + "** for prod: " + V),
            ("a row of a table: the words in the cell of the name", md, "| " + P.capitalize() + " for admin | " + V + " |"),
            ("a row of a table: a note in brackets", md, "| x | DB " + P + " (prod) | " + tick + V + tick + " |")):
        got = check_text(path, line, ctx, {})
        tried.append(line)
        expect([k for _, _, k, _ in got] == ["keyword-short"],
               "a value after a password word, a few words and a colon must be found, once: %s" % what)
        expect(not any(V[:4] in msg or T[:4] in msg or "abcd" in msg for _, _, _, msg in got),
               "a secret written in prose was shown: %s" % what)
    for line in ("token limit: 4096", P + " for the account: <your " + P + ">", "token limit: num_predict=-1",
                 "token budget per call: 8192", P.capitalize() + " reset flow: see below", "token count for the run: len(tokens)",
                 P + " for the demo: ${DEMO_" + P.upper() + "}", "token for the API: $env:HF_TOKEN",
                 "the token for the tunnel: (see the vault)", P + " for admin: ****", "Token (read-only): <token>",
                 "see the token for https://example.com/a1b2c3d4", "print(f" + q + P.capitalize() + " for {user}: {pw}" + q + ")",
                 "logger.info(" + q + "token for %s: %s" + q + ", name, tok)", "token usage per model: 1234",
                 "token budget for context: 32k-128k", "Token (per call): 4k/8k", P + " for the account: changeme",
                 "| " + P + " for admin | see the vault |", "the tokens per second: 45.2", "secret sauce: none",
                 "for token in tokens: print(token_x1)", "if secret is None: secret = make_secret2()",
                 "PASS: test_c12_config_parse",
                 "The token count is reported per suite: in_tokens, out_tokens", "| token budget per call | 32k-128k |",
                 "| Token (read-only) | 4096 |", "cat " + P + " for x | grep abc123def", "- token for x | " + odd_value):
        res = kinds(line, md)
        expect(not res, "a harmless line with a password word and a few words was reported (%s): %s"
               % (", ".join(sorted(res)), line[:30]))
    # ---- (V3) PowerShell: ConvertTo-SecureString "VALUE" -AsPlainText - the password stands in the script
    for what, line in (
            ("a variable with a keyword", "$" + P + " = ConvertTo-SecureString " + q + V + q + " -AsPlainText -Force"),
            ("inside an option -Password (...)", "New-LocalUser -Name svc -" + P.capitalize() + " (ConvertTo-SecureString " + q + V + q + " -AsPlainText -Force)"),
            ("after -String", "$secure" + P.capitalize() + " = ConvertTo-SecureString -String " + q + V + q + " -AsPlainText -Force"),
            ("in single quotes", "$pw = ConvertTo-SecureString '" + V + "' -AsPlainText -Force"),
            ("the options in front of the value", "$c = ConvertTo-SecureString -AsPlainText -Force -String " + q + V + q),
            ("no keyword at all", "$s = ConvertTo-SecureString " + q + V + q + " -AsPlainText -Force")):
        got = check_text("x.ps1", line, ctx, {})
        tried.append(line)
        expect("keyword-short" in {k for _, _, k, _ in got}, "a password in plain text in ConvertTo-SecureString was not found: %s" % what)
        expect(not any(V[:4] in msg for _, _, _, msg in got), "the password of ConvertTo-SecureString was shown: %s" % what)
    for line in ("$pw = ConvertTo-SecureString $env:ADMIN_PW -AsPlainText -Force",
                 "$pw = ConvertTo-SecureString " + q + "$env:ADMIN_PW" + q + " -AsPlainText -Force",
                 "$pw = ConvertTo-SecureString $plain -AsPlainText -Force", "$pw = Read-Host -AsSecureString",
                 "$enc = ConvertTo-SecureString " + q + "01000000d08c9ddf0115d111" + q,
                 "$pw = ConvertTo-SecureString " + q + "<your " + P + ">" + q + " -AsPlainText -Force"):
        res = kinds(line, "x.ps1")
        expect(not res, "a harmless call of ConvertTo-SecureString was reported (%s): %s" % (", ".join(sorted(res)), line[:30]))
    # ---- (V4) the budget of the search behind a thrown-away match is one for each LINE: earlier lines full of
    #      harmless names must not use it up for a later NAME=VALUE behind a pipe
    s1_line = "echo $token | DB_" + P.upper() + "=" + V + " x"
    for names, rows in ((24, 100), (32, 100), (24, 1000)):
        row = "https://api.example.com/v1/run?" + "&".join("max_tokens=%d" % (100 + i) for i in range(names))
        got = check_text("x.sh", "\n".join([row] * rows) + "\n" + s1_line + "\n", ctx, {})
        expect([(n, k) for n, _, k, _ in got] == [(rows + 1, "keyword-short")],
               "behind %d lines of %d harmless names the line of the security review was not found" % (rows, names))
    scan = Rescan("a\n" * 3)
    expect(scan.line_end == -1 and scan.left == 0, "a new Rescan has paid for no line yet")
    # ---- (V5) a web address that begins with two slashes where HTML or CSS put an address is no network path;
    #      a host without a dot there, and the same address in code, stay findings
    for line in ("<script src=" + q + "/" + "/cdn.jsdelivr.net/npm/chart.js" + q + "></script>",
                 "background: url(//fonts.googleapis.com/css2?family=Inter);",
                 "<link href='//fonts.googleapis.com/css2' rel=stylesheet>",
                 "@import url(" + q + "/" + "/fonts.googleapis.com/css2" + q + ");", "<a href=//cdn.jsdelivr.net/npm/x>x</a>"):
        res = kinds(line, "x.html")
        expect(not res, "a web address that begins with two slashes was reported (%s): %s" % (", ".join(sorted(res)), line[:30]))
    for what, line in (("src= with a host without a dot", "<img src=" + q + "//nas" + "01/photos/a.jpg" + q + ">"),
                       ("src = with spaces, as code writes it", "src = " + q + "//file" + "server.corp/share/x" + q),
                       ("data= of a host without a dot", "<object data=//file" + "server7/share/x>")):
        expect("net-path" in kinds(line, "x.html"), "a network path near a web attribute was not found: %s" % what)
    # ---- (V2) the history: two made-up self-test lines of this script as it was in commits 67ed5fa and a96ec38.
    #      Under the path repo_guard.py and in exactly that line they pass; anywhere else they are findings.
    old_live = "            (" + q + "live-set" + q + ", " + q + "benchmark: v2.0" + bs + "nse" + "t: live" + bs + "nseed: x" + bs + "n" + q + "),"
    old_net = "            (" + q + "net-path" + q + ", " + q + "mount smb:" + q + " + " + q + "/" + "/gpubox/share/bench" + q + "),"
    for what, line, kind in (("the old live-set line", old_live, "live-set"), ("the old net-path line", old_net, "net-path")):
        expect(not kinds(line + "\n", "repo_guard.py"), "%s of the history of this script was reported" % what)
        expect(kind in kinds(line + "\n", "tools/other.py"), "%s was let through under another path" % what)
        expect(kind in kinds("x = 1\n" + line.replace("bench", "bench2").replace("seed: x", "seed: y") + "\n", "repo_guard.py"),
               "%s with another value was let through under the path repo_guard.py" % what)
    expect(kinds("Y = " + q + "benchmark: v2.0" + bs + "nse" + "t: live" + bs + "n" + q + "\n", "repo_guard.py") == {"live-set"},
           "a head of a live set in another line of repo_guard.py was let through")
    history = [i for i, e in enumerate(ALLOW) if e[3].startswith(HISTORY_ONLY)]
    named = unused_exceptions_to_name({}, True, False)
    expect(len(history) == 2 and not set(history) & set(named) and 0 in named,
           "an exception that serves the history is named as unused, or an unused one of the tree is not named")
    expect(unused_exceptions_to_name({}, False, False) == [], "unused exceptions are named although the tree was not checked whole")

    # ======================== the sceptic's verdict on round 4, part 2 (2026-12-10): a key named in two words, the word
    #                          to, a placeholder in the shape of a token
    # ---- (K) a key named in two words with a space, directly followed by its separator
    for what, path, line in (
            ("API key: V", md, "API key: " + V),
            ("API key = V", md, "API key = " + V),
            ("API key: in quotes", md, "API key: " + q + V + q),
            ("**API key:** V", md, "**API key:** " + V),
            ("| API key | V |", md, "| API key | " + V + " |"),
            ("a list item, a product name, the value in backticks", md, "- OpenRouter API key: " + tick + V + tick),
            ("Cloudflare API key = V", md, "Cloudflare API key = " + V),
            ("Access key: V", md, "Access key: " + V),
            ("Encryption key: V", md, "Encryption key: " + V),
            ("Private key: V", md, "Private key: " + V),
            ("Master key: V", md, "Master key: " + V),
            ("License key: V", md, "License key: " + V),
            ("Session key: V", md, "Session key: " + V),
            ("Client key: V", md, "Client key: " + V),
            ("Signing key: V", md, "Signing key: " + V),
            ("HMAC key: V", md, "HMAC key: " + V),
            ("Consumer key: V", md, "Consumer key: " + V),
            ("Auth key: V", md, "Auth key: " + V),
            ("API key := V", md, "API key := " + V),
            ("API key - V", md, "API key - " + V),
            ("The encryption key is V", md, "The encryption key is " + V),
            ("The private key was V in backticks", md, "The private key was " + tick + V + tick),
            ("a name of two words in JSON", "x.json", q + "API key" + q + ": " + q + V + q),
            ("a tab between the two words", md, "API" + chr(9) + "key: " + V),
            ("API KEY in capitals", md, "API KEY: " + V),
            ("a table row, the value in backticks", md, "| x | Signing key | " + tick + V + tick + " |")):
        got = check_text(path, line, ctx, {})
        tried.append(line)
        expect([k for _, _, k, _ in got] == ["keyword-short"], "a key named in two words before its separator must be found, once: %s" % what)
        expect(not any(V[:4] in msg for _, _, _, msg in got), "the value after a key named in two words was shown: %s" % what)
    for line in ("API key: <your key>", "API key: ${API_KEY}", "API key: see the vault", "| API key | none |",
                 "the API key is in the environment variable", "API key: " + tick + "OPENAI_API_KEY" + tick + " (a variable)",
                 "Encryption key: AES-256", "API key: os.environ['OPENAI_API_KEY']", "token count: 512",
                 "| API key | " + tick + "$env:OPENAI_API_KEY" + tick + " |", "Primary key: id", "sort key: model_name",
                 "API key: required for the hosted models", "API key = $OPENAI_API_KEY", "api key: ****",
                 "| Session key | 32 bytes |", "monkey: " + V, "Turnkey: " + V,
                 "        r" + q + "|-----BEGIN [A-Z ]*PRIVATE KEY|ssh-(?:rsa|ed25519|dss) AAAA[A-Za-z0-9+/]{20,}" + q):
        res = kinds(line, md)
        expect(not res, "a harmless line with a key named in two words was reported (%s): %s" % (", ".join(sorted(res)), line[:30]))
    # ---- (T) a value behind a word that names a secret and the word to, with a verb that gives the secret its value
    ru_changed, ru_to = ru(0x43f, 0x43e, 0x43c, 0x435, 0x43d, 0x44f, 0x43b), ru(0x43d, 0x430)   # "changed", "to"
    for what, path, line in (
            ("Set the password to V before the run", md, "Set the " + P + " to " + V + " before the run."),
            ("Change the root password to V in backticks", md, "Change the root " + P + " to " + tick + V + tick + "."),
            ("The password was changed to V on the box", md, "The " + P + " was changed to " + V + " on the box."),
            ("Reset the token to V", md, "Reset the token to " + T),
            ("Russian: the password changed to V", md, ru_pw + " " + ru_changed + " " + ru_to + " " + V),
            ("Russian: changed the password to V", md, ru_changed + " " + ru_pw + " " + ru_to + " " + V),
            ("set the API key to V", md, "set the API key to " + V),
            ("Password changed to V", md, P.capitalize() + " changed to " + V),
            ("the password is set to a value of letters only, in quotes", md, "the " + P + " is set to " + q + "correcthorse" + q),
            ("The admin password has been reset to V", md, "The admin " + P + " has been reset to " + V + "."),
            ("Set the password for admin to V", md, "Set the " + P + " for admin to " + V),
            ("We changed the token to V in backticks", md, "We changed the token to " + tick + T + tick),
            ("Update the secret to V", md, "Update the secret to " + T),
            ("Rotate the access token to V", md, "Rotate the access token to " + T),
            ("the word in bold, the value in bold", md, "the **" + P + "** was changed to **" + V + "**"),
            ("capitals", md, "SET THE " + P.upper() + " TO " + V),
            ("the encryption key was set to V", md, "the encryption key was set to " + V),
            ("a comment in code", "x.py", "# set the db " + P + " to " + V)):
        got = check_text(path, line, ctx, {})
        tried.append(line)
        expect([k for _, _, k, _ in got] == ["keyword-short"], "a value after a secret word and the word to must be found, once: %s" % what)
        expect(not any(V[:4] in msg or T[:4] in msg or "corr" in msg for _, _, _, msg in got),
               "the value after the word to was shown: %s" % what)
    for line in ("set the timeout to 30", "Set the " + P + " policy to strict", P + " to the server", "set the token budget to 32k",
                 "token to 4096", "the " + P + " to <your " + P + ">", "Set the " + P + " to <your " + P + ">",
                 "Set the " + P + " to ${ADMIN_" + P.upper() + "}", "set the token budget to 32k-128k",
                 "Set the token limit to num_predict=4096", "Set the " + P + " to the one in the vault",
                 "Change the token to a new one", "set the max tokens to 4096", "Reset the " + P + " to its default.",
                 "Set the token to $HF_TOKEN", "set the token to " + tick + "os.environ['HF_TOKEN']" + tick,
                 "The token count was set to 512 for the run", "Set num_ctx in the token settings to 8192",
                 "changed the tokenizer to qwen2.5-coder", "the " + P + " was changed to a stronger one on 2026-12-01",
                 "set the API key to the value of OPENAI_API_KEY", "offset the token to x1y2z3w4v5", "the settings to x1y2z3w4v5",
                 "the token budget was set to 32k-128k", "the token limit was set to num_predict=4096",
                 "the obsession key: x1y2z3w4v5", "the designing key = x1y2z3w4v5"):
        res = kinds(line, md)
        expect(not res, "a harmless line with a secret word and the word to was reported (%s): %s" % (", ".join(sorted(res)), line[:30]))
    # ---- (P) a placeholder in the shape of a token is no token; a row with another character in it is
    for line in ("HF_TOKEN=hf_" + "x" * 20, "OPENAI_API_KEY=sk-" + "x" * 24, "GITHUB_TOKEN=ghp_" + "x" * 36,
                 "export HF_TOKEN=hf_" + "X" * 20, "AWS_ACCESS_KEY_ID=AKIA" + "X" * 16, "token: " + "x" * 28,
                 "ANTHROPIC_API_KEY=sk-ant-" + "api03-" + "x" * 40, "OPENAI_API_KEY=sk-proj-" + "x" * 30,
                 "GH_TOKEN=github_pat_" + "x" * 22 + "_" + "x" * 59, "NPM_TOKEN=npm_" + "0" * 36,
                 "Use a token such as " + tick + "hf_" + "x" * 34 + tick + ".", "SENDGRID_API_KEY=SG." + "x" * 22 + "." + "x" * 43,
                 "GITLAB_TOKEN=glpat-" + "x" * 20):
        res = kinds(line, "x.env")
        expect(not res, "a placeholder in the shape of a token was reported (%s): %s" % (", ".join(sorted(res)), line[:24]))
    for what, line in (("a digit at the end of the row", "HF_TOKEN=hf_" + "x" * 19 + "7"),
                       ("a token of letters and digits", "HF_TOKEN=hf_" + "Ab12" * 5),
                       ("a row of x and then letters and digits", "OPENAI_API_KEY=sk-" + "x" * 10 + V),
                       ("letters and digits and then a row of x", "GITHUB_TOKEN=ghp_" + "Ab12" * 3 + "x" * 24),
                       ("a word of nine letters in front of the row", "OPENAI_API_KEY=sk-" + "kdqmxqplw" + "-" + "x" * 24),
                       ("a row of two signs", "HF_TOKEN=hf_" + "x0" * 10)):
        expect("token" in kinds(line, "x.env"), "a token next to a row of one sign was taken for a placeholder: %s" % what)
    for value in ("hf_" + "x" * 20, "sk-" + "*" * 8, "ghp_" + "0" * 36, "sk-proj-" + "x" * 20, "SG." + "x" * 4 + "." + "x" * 4):
        expect(value_is_placeholder(value), "a placeholder in the shape of a token was not known as one: %s" % value)
    for value in ("hf_" + "x" * 19 + "7", "hf_" + "Ab12" * 5, "sk-" + "kdqmxqplw" + "-" + "x" * 8, "xx_" + "x" * 20):
        expect(not value_is_placeholder(value), "a value next to a row of x was taken for a placeholder: %s" % value)

    # ======================== the sceptic's verdict on round 4, part 3 (2026-12-10): a name that holds the secret word in
    #                          the rule of the word to, a key name with a dot, the name of an algorithm as the value
    # ---- (N) in the rule of the word to the secret word may be part of a name, and the name may stand in backticks
    up = P.upper()
    for what, path, line in (
            ("Set DB_PASSWORD to V", md, "Set DB_" + up + " to " + V),
            ("Set the DB_PASSWORD to V", md, "Set the DB_" + up + " to " + V),
            ("set db_password to V", md, "set db_" + P + " to " + V),
            ("Set OPENROUTER_API_KEY to V", md, "Set OPENROUTER_API" + "_KEY to " + V),
            ("Update GITHUB_TOKEN to V", md, "Update GITHUB_" + "TOKEN to " + T),
            ("Change ADMIN_PASSWORD to V", md, "Change ADMIN_" + up + " to " + V),
            ("DB_PASSWORD was changed to V", md, "DB_" + up + " was changed to " + V),
            ("the db_password was set to V", md, "the db_" + P + " was set to " + V),
            ("Set the dbPassword to V (a word glued in camelCase)", md, "Set the db" + P.capitalize() + " to " + V),
            ("Set `password` to `V`", md, "Set " + tick + P + tick + " to " + tick + V + tick),
            ("Set `DB_PASSWORD` to `V`", md, "Set " + tick + "DB_" + up + tick + " to " + tick + V + tick),
            ("`DB_PASSWORD` was changed to `V`", md, tick + "DB_" + up + tick + " was changed to " + tick + V + tick),
            ("Set **DB_PASSWORD** to V", md, "Set **DB_" + up + "** to " + V),
            ("Set the HF_TOKEN_PROD to V (a piece behind the word)", md, "Set the HF_" + "TOKEN_PROD to " + T),
            ("Set the passwordProd to V (camelCase behind the word)", md, "Set the " + P + "Prod to " + V),
            ("Set GitHubToken to V", md, "Set GitHub" + "Token to " + T),
            ("Set db.password to V", md, "Set db." + P + " to " + V),
            ("Set the openai.api.key to V", md, "Set the openai.api." + "key to " + V),
            ("the DB_PASSWORD has been reset to V", md, "the DB_" + up + " has been reset to " + V),
            ("a password name and a value of letters in quotes", md, "Set DB_" + up + " to " + q + "hunterhunter" + q),
            ("Rotate the STRIPE_SECRET_KEY to V", md, "Rotate the STRIPE_" + "SECRET_KEY to " + T),
            ("a comment of a shell script", "x.sh", "# set ADMIN_" + up + " to " + V),
            ("the longest name: three pieces of 20 and a word of 20 in camelCase in front of the word", md,
             "A" * 20 + "_" + "B" * 20 + "_" + "C" * 20 + "_" + "d" * 20 + P.capitalize() + " was changed to " + V)):
        got = check_text(path, line, ctx, {})
        tried.append(line)
        expect([k for _, _, k, _ in got] == ["keyword-short"], "a name with a secret word before the word to must be found, once: %s" % what)
        expect(not any(V[:4] in msg or T[:4] in msg or "hunt" in msg for _, _, _, msg in got),
               "the value after the word to was shown: %s" % what)
    for line in ("set the timeout to 30", "the API key is in the environment variable", "token count: 512",
                 "Set DB_" + up + "_FILE to /run/secrets/db2", "Set the " + P + "File to /run/secrets/db2",
                 "Set MAX_TOKENS to 4096", "Set max_tokens to 32k-128k", "Set the token_limit to 8192",
                 "Set HF_" + "TOKEN to ${HF_TOKEN}", "Set HF_" + "TOKEN to $HF_TOKEN_VALUE",
                 "Set DB_" + up + " to the value in the vault", "Set the " + P + "_hash to argon2id19",
                 "Set GITHUB_" + "TOKEN to secrets.GITHUB_TOKEN", "Set OPENAI_API" + "_KEY to <your-key>",
                 "Set the API_" + "KEY to os.environ['X2']", "Change the tokenizer to cl100k_base",
                 "Set the token.json file to the value of the run", "Set " + tick + "max_tokens" + tick + " to " + tick + "4096" + tick,
                 "Set the " + up + "_MIN_LENGTH to 12", "set mytoken to the new one", "Set TOKENIZERS_PARALLELISM to false",
                 "Set the non-" + "secret flag to a new one", "the " + P + "Hash was set to " + q + "x1y2z3w4v5" + q):
        res = kinds(line, md)
        expect(not res, "a harmless line with a name and the word to was reported (%s): %s" % (", ".join(sorted(res)), line[:30]))
    # ---- (D) a key name with a dot between its words, as Java properties, TOML and flattened YAML write it
    props = "app.properties"
    for what, path, line in (
            ("api.key=V", props, "api." + "key=" + V),
            ("openai.api.key=V", props, "openai.api." + "key=" + V),
            ("google.maps.api.key=V", props, "google.maps.api." + "key=" + V),
            ("app.encryption.key=V", props, "app.encryption." + "key=" + V),
            ("private.key=V", props, "private." + "key=" + V),
            ("aws.access.key=V", props, "aws.access." + "key=" + V),
            ("access.key: V (flattened YAML)", "x.yaml", "access." + "key: " + V),
            ("hmac.key = V", props, "hmac." + "key = " + V),
            ("client.key=V", props, "client." + "key=" + V),
            ("session.key=V", props, "session." + "key=" + V),
            ("a dotted key of TOML, the value in quotes", "x.toml", "signing." + "key = '" + V + "'"),
            ("a dotted name in JSON", "x.json", q + "api." + "key" + q + ": " + q + V + q)):
        got = check_text(path, line, ctx, {})
        tried.append(line)
        expect([k for _, _, k, _ in got] == ["keyword-short"], "a key name with a dot must be found, once: %s" % what)
        expect(not any(V[:4] in msg for _, _, _, msg in got), "the value after a key name with a dot was shown: %s" % what)
    expect("keyword-value" in kinds("openai.api." + "key=" + V * 3, props), "a long value after a key name with a dot was not found")
    for line, path in (("ssl_key_file: private.key", "x.yaml"), ("key_file = client.key", props),
                       ("client.key.path=/etc/ssl/client2.key", props), ("encryption.key.length=256", props),
                       ("session.key.ttl=3600", props), ("master.key: config/master.key", "x.yaml"),
                       ("api.key.header=X-Api-Key", props), ("private.key = ${PRIVATE_KEY}", props),
                       ("Copy client.key and client.crt to the box.", md), ("The api.key setting holds the key.", md)):
        res = kinds(line, path)
        expect(not res, "a harmless line with a key name with a dot was reported (%s): %s" % (", ".join(sorted(res)), line[:30]))
    # ---- (F) a value that is wholly the name of an algorithm is no secret; a value with anything more in it is judged
    for line, path in (("Encryption key: AES-256-GCM", md), ("Change the " + P + " hashing to argon2id", md),
                       ("Encryption key: ChaCha20-Poly1305", md), ("Signing key: HMAC-SHA256.", md),
                       ("encryption_key: aes-256-gcm", "x.yaml"), ("Set the " + P + " hashing to pbkdf2_sha256", md),
                       (P + "_algorithm = " + q + "argon2id" + q, "x.py"), ("| Encryption key | AES256-CBC |", md)):
        res = kinds(line, path)
        expect(not res, "the name of an algorithm was reported as a secret (%s): %s" % (", ".join(sorted(res)), line[:30]))
    for what, path, line in (("an algorithm name with a random tail", md, "Encryption " + "key: AES-256-GCM-" + V),
                             ("a random value that begins like an algorithm name", md, "Encryption " + "key: aes256" + V),
                             ("a password in quotes that begins with an algorithm name", "x.py",
                              P + " = " + q + "argon2id" + V + q)):
        expect("keyword-short" in kinds(line, path), "a value with the name of an algorithm in it was let through: %s" % what)
    for value in ("AES-256-GCM", "aes-128-cbc", "AES256", "ChaCha20-Poly1305", "XChaCha20", "HMAC-SHA256", "SHA-512",
                  "sha3-256", "argon2id", "pbkdf2_sha256", "bcrypt", "Ed25519", "RS256", "RSA-4096", "secp256k1", "blake2b"):
        expect(ALGORITHM_VALUE.fullmatch(value) is not None, "the name of an algorithm was not known as one: %s" % value)
    for value in ("AES-256-GCM-" + V, "aes" + V, "argon2id" + V, V, "sha256" + "deadbeef", "AES-256-GCMX"):
        expect(ALGORITHM_VALUE.fullmatch(value) is None, "a value was taken for the name of an algorithm: %s" % value[:12])
    # the rules of this part stay linear: long hostile rows for the name around the secret word (CPU time)
    t0 = time.process_time()
    kinds(("Set " + "ab_" * 30000 + up + " to x") + "\n" + ("ab_" * 60000) + "token was set to x" + "\n"
          + ("set the " + "db_" * 3 + "dbX" * 30000) + "\n" + ("Set the a_b_c_d" + up + " ") * 20000 + "\n"
          + ("db" + P.capitalize() + "ProdProd was ") * 30000 + "\n" + ("api.key." * 50000) + "\n"
          + (("x" * 19 + "_") * 3 + "y" * 19 + "Token ") * 20000 + "\n" + (tick * 3 + "DB_" + up + " ") * 30000, md)
    took = time.process_time() - t0
    expect(took < 20, "long rows for the rules of the verdict on round 4, part 3 took %.0f s of CPU time to check (they must "
           "take a few seconds)" % took)
    tried.pop()                                                # too long for the comparison of the anchors

    # ======================== the sceptic's verdict on round 4, part 4 (2026-12-10): secret as the first word of a key name
    #                          with a dot, a dot behind the secret word, more names in the rule of to, an algorithm name
    #                          in front of more
    # ---- (S) secret.key: secret is a first word of the names of keys with a dot too
    sk = "secret." + "key"
    for what, path, line in (
            ("secret.key=V", props, sk + "=" + V),
            ("jwt.secret.key=V", props, "jwt." + sk + "=" + V),
            ("aws.secret.key=V", props, "aws." + sk + "=" + V),
            ("spring.security.jwt.secret.key=V", props, "spring.security.jwt." + sk + "=" + V),
            ("a system property of Java on a command line", "run.sh", "java -Daws." + sk + "=" + V + " -jar app.jar"),
            ("jwt.secret.key: V (flattened YAML)", "x.yaml", "jwt." + sk + ": " + V),
            ("a dotted name with secret in JSON", "x.json", "{" + q + "jwt." + sk + q + ": " + q + V + q + "}"),
            ("HOCON (the setting of the Play Framework)", "application.conf", "play.http." + sk + " = " + q + V + q)):
        got = check_text(path, line, ctx, {})
        tried.append(line)
        expect([k for _, _, k, _ in got] == ["keyword-short"], "a key name with secret and a dot must be found, once: %s" % what)
        expect(not any(V[:4] in msg for _, _, _, msg in got), "the value after secret.key was shown: %s" % what)
    expect("keyword-short" in kinds("[jwt]\n" + sk + " = " + q + V + q, "x.toml"), "a dotted key secret.key of TOML was not found")
    expect("keyword-short" in kinds("jwt." + sk + "s:\n  - " + V, "x.yaml"), "a YAML list below jwt.secret.keys was not found")
    for line, path in ((sk + "=${SECRET_KEY}", props), (sk + ".file=keys/jwt2.pem", props),
                       ("play.http." + sk + " = " + q + "change" + "me" + q, "application.conf"),
                       (sk + ".path=/etc/keys/jwt2.pem", props), (sk + ".length=256", props),
                       ("The " + sk + " setting holds the key.", md), ("set the timeout to 30", md),
                       ("the API key is in the environment variable", md), ("token count: 512", md)):
        res = kinds(line, path)
        expect(not res, "a harmless line next to secret.key was reported (%s): %s" % (", ".join(sorted(res)), line[:30]))
    # ---- (W) a dot BEHIND the secret word: only before a word that names a place, a version or the value itself
    for what, path, line in (
            ("db.password.prod=V", props, "db." + P + ".prod=" + V),
            ("api.key.prod=V", props, "api." + "key.prod=" + V),
            ("openai.api.key.v2=V", props, "openai.api." + "key.v2=" + V),
            ("app.token.value=V", props, "app.token" + ".value=" + V),
            ("client.secret.value=V", props, "client.secret" + ".value=" + V),
            ("secret.key.base=V", props, sk + ".base=" + V),
            ("two words behind dots", props, "db." + P + ".prod.v2=" + V),
            ("db.password.staging: V (flattened YAML)", "x.yaml", "db." + P + ".staging: " + V)):
        got = check_text(path, line, ctx, {})
        tried.append(line)
        expect([k for _, _, k, _ in got] == ["keyword-short"], "a name with a dot behind the secret word must be found, once: %s" % what)
        expect(not any(V[:4] in msg for _, _, _, msg in got), "the value after a dotted name was shown: %s" % what)
    for line in ("token.issuer=auth2-server", "api." + "key.header.name=X-Api-" + "Key2", "secret.name=prod-db-creds2",
                 "token.ttl.prod=3600",
                 P + ".policy.min=12", "db." + P + ".prod=${DB_PASSWORD_PROD}", "api." + "key.prod.file=/run/secrets/key2",
                 "token.value.type=jwt", "db." + P + "_file.prod=/run/secrets/db2", "api.tokens.prod=32k2x",
                 "db." + P + ".production2=x1y2z3w4v5", "Use the token.prod file for the run.",
                 "token.endpoint=https://auth2.example.com/token"):
        res = kinds(line, props)
        expect(not res, "a harmless dotted name was reported (%s): %s" % (", ".join(sorted(res)), line[:30]))
    # ---- (O) the rule of to: a name that ends in a short secret word, a password word glued to letters, the signs of a
    #      variable around the name
    for what, line in (
            ("Set OPENAI_KEY to V", "Set OPENAI" + "_KEY to " + V),
            ("Set STRIPE_KEY to V", "Set STRIPE" + "_KEY to " + V),
            ("Set DB_PASS to V", "Set DB_" + "PASS to " + V),
            ("Set SMTP_PASS to V", "Set SMTP_" + "PASS to " + V),
            ("Set DB_PW to V", "Set DB_" + "PW to " + V),
            ("Set BASIC_AUTH to V", "Set BASIC_" + "AUTH to " + V),
            ("Set HF_KEY2 to V", "Set HF" + "_KEY2 to " + V),
            ("Set db.pass to V", "Set db." + "pass to " + V),
            ("OPENAI_KEY was changed to V", "OPENAI" + "_KEY was changed to " + V),
            ("Set $DB_PASSWORD to V", "Set $DB_" + up + " to " + V),
            ("Set %DB_PASSWORD% to V", "Set %DB_" + up + "% to " + V),
            ("Set ${DB_PASSWORD} to V", "Set ${DB_" + up + "} to " + V),
            ("Set $env:DB_PASSWORD to V", "Set $env:DB_" + up + " to " + V),
            ("Set config['db_password'] to V", "Set config['db_" + P + "'] to " + V),
            ("Set os.environ[\"DB_PASSWORD\"] to V", "Set os.environ[" + q + "DB_" + up + q + "] to " + V),
            ("Set `$DB_PASSWORD` to `V`", "Set " + tick + "$DB_" + up + tick + " to " + tick + V + tick),
            ("${DB_PASSWORD} was changed to V", "${DB_" + up + "} was changed to " + V),
            ("config['db_password'] was set to V", "config['db_" + P + "'] was set to " + V),
            ("Set dbpassword to V", "Set db" + P + " to " + V),
            ("Set the adminpassword to V", "Set the admin" + P + " to " + V),
            ("Set PGPASSWORD to V", "Set PG" + up + " to " + V),
            ("PGPASSWORD was changed to V", "PG" + up + " was changed to " + V)):
        got = check_text(md, line, ctx, {})
        tried.append(line)
        expect([k for _, _, k, _ in got] == ["keyword-short"], "a name before the word to must be found, once: %s" % what)
        expect(not any(V[:4] in msg for _, _, _, msg in got), "the value after the word to was shown: %s" % what)
    for line in ("Set the bypass to route53x", "Set the by-" + "pass to manual12", "Set MONKEY to banana2000",
                 "Set the sort_key to created_at2", "Set the passport to AB1234567", "Set $DB_" + up + " to $NEW_PASSWORD",
                 "Set %DB_" + up + "% to %NEW_PASSWORD%", "Set OPENAI" + "_KEY to ${OPENAI_KEY}",
                 "Set DB_" + "PASS_THROUGH to enabled2x", "Set the compiler pass to O2fast_mode",
                 "Set the " + P + "less login to enabled2", "Set OLD" + "PWD to /tmp/run2x",
                 "Set config['db_" + P + "_hash'] to argon2id19x", "Set $MAX_TOKENS to 4096", "Set HF" + "_KEY_PATH to /run/key2",
                 "set the timeout to 30", "the API key is in the environment variable", "token count: 512"):
        res = kinds(line, md)
        expect(not res, "a harmless line with a name and the word to was reported (%s): %s" % (", ".join(sorted(res)), line[:30]))
    # ---- (A) the name of an algorithm is harmless only when it stands alone
    for what, path, line in (("a value glued behind a comma", "x.yaml", "api_" + "key: AES-256-GCM," + V),
                             ("a value glued behind a semicolon", "x.yaml", "api_" + "key: AES-256-GCM;" + V),
                             ("a value as the next word", md, "Encryption " + "key: AES-256-GCM " + V),
                             ("letters glued behind a comma (they do not mix with digits)", "x.yaml",
                              "api_" + "key: AES-256-GCM," + "hunterhunter"),
                             ("a value behind a comma and a space", "x.yaml", "secret_" + "key: HMAC-SHA256, " + V)):
        expect("keyword-short" in kinds(line, path), "a value behind the name of an algorithm was let through: %s" % what)
    for line, path in (("Encryption key: AES-256-GCM with a 96-bit nonce", md),
                       ("Encryption key: AES-256-GCM, rotated every 90 days", md), ("(Encryption key: AES-256-GCM)", md),
                       ("encryption_key: aes-256-gcm  # the cipher", "x.yaml"), ("Signing key: HMAC-SHA256 or ES256", md),
                       ("Signing key: HMAC-SHA256, HMAC-SHA512", md)):
        res = kinds(line, path)
        expect(not res, "the name of an algorithm with harmless words behind it was reported (%s): %s" % (", ".join(sorted(res)), line[:30]))
    for after, alone in (("", True), ("\r", True), (")", True), (", rotated", True), ("  # the cipher", True),
                         (" or ES256", True), (" HMAC-SHA256", True), ("," + V, False), (";" + V, False), (" " + V, False),
                         (", " + V, False), (")" + V, False), (",hunter", False), (";x1", False)):
        expect(algorithm_value_alone(after) == alone, "algorithm_value_alone(%r) is not %s" % (after[:6], alone))
    # the rules of this part stay linear: long hostile rows (CPU time)
    t0 = time.process_time()
    kinds(("secret." * 50000 + "key=x") + "\n" + ("db." + P + ".prod.v2." * 30000) + "\n" + ("Set $" + "a_" * 30000 + "PASS to x")
          + "\n" + ("Set config['" * 20000) + "\n" + (("x" * 19 + P + " ") * 20000) + "\n" + ("api_key: AES-256-GCM, " * 30000)
          + "\n" + ("OPENAI_KEY KEY_KEY_ " * 20000) + "\n" + ("Set %" + "ab_" * 20 + "PW" + "% x " * 20000), md)
    took = time.process_time() - t0
    expect(took < 20, "long rows for the rules of the verdict on round 4, part 4 took %.0f s of CPU time to check (they must "
           "take a few seconds)" % took)
    tried.pop()                                                # too long for the comparison of the anchors

    # the three rules of the verdict on round 4, part 2 stay linear: long hostile rows (4 MB). The time is the CPU time of this process, so a
    # machine that is busy with other work does not make the check fail.
    t0 = time.process_time()
    kinds(("API key " * 30000) + "\n" + ("set the " + P + " a b c " * 3) * 20000 + "\n" + ((P + " was set ") * 30000) + "\n"
          + ("Set the token x y z to " * 30000) + "\n" + ("hf_" + "x" * 40 + " ") * 20000 + "\n" + ("set " + " " * 50) * 20000, md)
    took = time.process_time() - t0
    expect(took < 20, "long rows for the rules of the verdict on round 4, part 2 took %.0f s of CPU time to check (they must "
           "take a few seconds)" % took)
    tried.pop()                                                # too long for the comparison of the anchors

    # ---- the rules of this verdict stay linear: long hostile rows
    t0 = time.time()
    kinds((P + " a b: x1y2z3w4=") * 30000 + "\n" + ("token (x) for " * 30000) + "\n" + ("ConvertTo-SecureString -Force " * 20000)
          + "\n" + ("src=//a.bc/d " * 30000) + "\n" + ("echo $token | " * 30000) + "\n" + (P + " for x - " * 30000), md)
    took = time.time() - t0
    expect(took < 20, "long rows for the rules of the verdict on round 4 took %.0f s to check (they must take a few seconds)" % took)
    tried.pop()                                                # too long for the comparison of the anchors

    # ---- the new rules stay linear: long hostile rows for each of them
    t0 = time.time()
    kinds((q + "set" + q + ":" + " " * 7) * 30000 + "\n" + ("\n" * 50000) + (" set:" + "\n" * 3) * 20000 + "\n"
          + (esc + "0073") * 40000 + "\n" + ("//abc/" * 40000) + "\n" + ("passwords:\n" * 30000) + ("- x\n" * 30000)
          + ("- passwords:\n" * 20000) + ("aZzprivatE" * 30000), "made/up.yaml")
    took = time.time() - t0
    expect(took < 20, "long rows for the rules of the audit of 2026-12-10 took %.0f s to check (they must take a few seconds)" % took)
    tried.pop()                                                # too long for the comparison below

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
    remote_url = None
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
        elif a == "--remote-url" and i + 1 < len(argv):
            i += 1
            remote_url = argv[i]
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
        os.environ.pop(NAMES_VARIABLE, None)                  # the self-test plants the variable itself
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
            return pre_push(root, sys.stdin.read().splitlines(), remote, opts, remote_url)
        return check_index(root, mode == "staged", opts)
    except Exception as e:                                   # never a traceback with data in it
        out("repo_guard: could not finish (%s) - nothing may be committed on this result" % type(e).__name__)
        return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
