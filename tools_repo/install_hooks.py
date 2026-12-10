# -*- coding: utf-8 -*-
"""install_hooks.py - copy the hooks of this repository into its git directory. Standard library only.

Git never commits the folder .git/hooks, and a clone does not get the hooks of the place it was
cloned from. So the three hooks are kept as ordinary files in tools_repo/hooks/, and this script
copies them to where git looks for them:

    pre-commit         before a commit: the identity and time zone of the commit, then
                       repo_guard.py on the staged files
    pre-merge-commit   the same, before the commit of a merge that needs no hand work
    pre-push           before a push: repo_guard.py on every file and on every commit that is sent

    python -B tools_repo/install_hooks.py            install (a hook that was there and differs is
                                                     kept next to the new one as <name>.replaced)
    python -B tools_repo/install_hooks.py --check    change nothing; say whether the installed hooks
                                                     are the committed ones
    option: --force    install also when git runs hooks from a folder OUTSIDE the git directory of
                       this repository (the setting core.hooksPath). Such a folder can be shared
                       by other repositories: each of them would get these hooks and refuse its
                       commits. Without --force the script stops there and writes nothing.

Exit code: 0 the hooks are installed and equal to the committed copies; 1 they are not;
2 the script could not do its work (no git repository here, a hook file is missing, or the hooks
folder lies outside the git directory and --force was not given).

The script writes into the hooks folder that git names and nowhere else.
"""
import os
import subprocess
import sys

HOOKS = ("pre-commit", "pre-merge-commit", "pre-push")
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SOURCE = os.path.join(HERE, "hooks")


def out(msg=""):
    sys.stdout.write(msg + "\n")


def git_says(*args):
    """What `git rev-parse <args>` prints in ROOT, or None."""
    try:
        p = subprocess.run(["git", "-C", ROOT, "rev-parse"] + list(args), stdout=subprocess.PIPE,
                           stderr=subprocess.PIPE)
    except OSError:
        return None
    text = p.stdout.decode("utf-8", "replace").strip()
    return text if p.returncode == 0 and text else None


def same(a, b):
    return os.path.normcase(os.path.realpath(a)) == os.path.normcase(os.path.realpath(b))


def hooks_folder():
    """-> (the folder git runs hooks from - it honours core.hooksPath -, True when that folder lies inside
    the git directory of this repository), or (None, False) when ROOT is not the top of a repository."""
    top = git_says("--show-toplevel")
    if top is None or not same(top, ROOT):
        return None, False
    path = git_says("--git-path", "hooks")
    common = git_says("--git-common-dir")            # the git directory that all worktrees share
    if path is None or common is None:
        return None, False
    target = os.path.normpath(os.path.join(ROOT, path))
    common = os.path.normcase(os.path.realpath(os.path.join(ROOT, common)))
    inside = os.path.normcase(os.path.realpath(target)).startswith(common.rstrip("\\/") + os.sep)
    return target, inside


def read(path):
    try:
        with open(path, "rb") as fh:
            return fh.read()
    except OSError:
        return None


def main(argv):
    check_only = False
    force = False
    for a in argv:
        if a == "--check":
            check_only = True
        elif a == "--force":
            force = True
        else:
            out(__doc__)
            return 2
    target, inside = hooks_folder()
    if target is None:
        out("install_hooks: %s is not the top folder of a git repository - nothing was done" % ROOT)
        return 2
    if not inside:
        out("install_hooks: git runs the hooks of this repository from a folder outside its git directory")
        out("               (the setting core.hooksPath): %s" % target)
        if not check_only and not force:
            out("               Other repositories may use that folder too. Each of them would get these hooks")
            out("               and refuse its commits, so nothing was written. Either take the setting away")
            out("               for this repository (git config --local --unset core.hooksPath; if it is a")
            out("               global setting: git config --local core.hooksPath .git/hooks) or, when the")
            out("               folder serves this repository alone, run the script again with --force.")
            return 2
    wanted = {}
    for name in HOOKS:
        data = read(os.path.join(SOURCE, name))
        if data is None:
            out("install_hooks: tools_repo/hooks/%s is missing - nothing was done" % name)
            return 2
        if b"\r" in data:
            out("install_hooks: tools_repo/hooks/%s has Windows line ends. The shell cannot run such a file." % name)
            out("               The repository stores files byte for byte (.gitattributes): check the file out again.")
            return 2
        if not data.startswith(b"#!/bin/sh\n"):
            out("install_hooks: tools_repo/hooks/%s does not begin with the line #!/bin/sh - nothing was done" % name)
            return 2
        wanted[name] = data
    differ = 0
    for name in HOOKS:
        dest = os.path.join(target, name)
        have = read(dest)
        if have == wanted[name]:
            out("install_hooks: %-17s is installed and equal to the committed copy" % name)
            continue
        if check_only:
            differ += 1
            out("install_hooks: %-17s %s" % (name, "is NOT installed" if have is None
                                             else "is installed and DIFFERS from the committed copy"))
            continue
        os.makedirs(target, exist_ok=True)
        if have is not None:
            with open(dest + ".replaced", "wb") as fh:
                fh.write(have)
        with open(dest, "wb") as fh:
            fh.write(wanted[name])
        try:
            os.chmod(dest, 0o755)
        except OSError:
            pass
        out("install_hooks: %-17s installed%s" % (name, "" if have is None
                                                  else " (the hook that was there is kept as %s.replaced)" % name))
    if check_only:
        if differ:
            out("install_hooks: %d of %d hooks are missing or differ. Run: python -B tools_repo/install_hooks.py"
                % (differ, len(HOOKS)))
            return 1
        return 0
    out("install_hooks: the hooks are in %s" % target)
    out("install_hooks: from now on a commit is refused unless its time zone is UTC. Make commits like this:")
    out("                   Git Bash:    TZ=UTC git commit ...")
    out("                   PowerShell:  $env:TZ = \"UTC\"; git commit ...")
    out("               and the e-mail address must be a GitHub no-reply address:")
    out("                   git config user.email \"<id>+<login>@users.noreply.github.com\"")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
