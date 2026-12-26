#!/usr/bin/env python3
"""
ai-framework setup
==================
Run once per machine from the ai-framework folder.
Re-run anytime — stale links are cleaned, broken links are fixed, new tools are detected.

    python setup.py

No flags needed. The script detects installed tools automatically.
"""

import hashlib
import json
import os
import platform
import shutil
import subprocess
import sys
import urllib.request
import zipfile
from pathlib import Path

IS_WIN = platform.system() == "Windows"

def _c(code, text):
    return text if IS_WIN else f"\033[{code}m{text}\033[0m"

def ok(msg):    print(_c("0;32", f"  OK   {msg}"))
def warn(msg):  print(_c("1;33", f"  WARN {msg}"))
def info(msg):  print(_c("0;36", f"       {msg}"))
def bold(msg):  print(_c("1",    msg))
def err(msg):   print(_c("0;31", f"  ERR  {msg}"))
def fail(msg):  print(_c("0;31", f"  FAIL {msg}")); return False

REPO = Path(__file__).resolve().parent
HOME = Path.home()

# Single source of truth for the framework version. Bump this and add a
# matching CHANGELOG.md entry together — README and --verify both read this.
FRAMEWORK_VERSION = "2.0.0"

OPENCODE_DIR     = HOME / ".config" / "opencode"
CLAUDE_DIR       = HOME / ".claude"
CODEX_DIR        = HOME / ".codex"
GEMINI_DIR       = HOME / ".gemini"
COPILOT_INTELLIJ = (
    Path(os.environ.get("LOCALAPPDATA", "")) / "github-copilot" / "intellij"
    if IS_WIN else None
)
if IS_WIN:
    VSCODE_SETTINGS = Path(os.environ.get("APPDATA", "")) / "Code" / "User" / "settings.json"
elif platform.system() == "Darwin":
    VSCODE_SETTINGS = HOME / "Library" / "Application Support" / "Code" / "User" / "settings.json"
else:
    VSCODE_SETTINGS = HOME / ".config" / "Code" / "User" / "settings.json"

INSTRUCTIONS = REPO / "instructions"
SKILLS       = REPO / "skills"
AGENTS       = REPO / "agents"
COMMANDS     = REPO / "commands"
HOOKS        = REPO / "hooks"
SCRIPTS      = REPO / "scripts"
HOOK_NAMES   = ("commit-msg", "pre-push")
RETIRED_HOOKS = ("build-verify.sh",)  # moved to scripts/build-verify.py (S.7); removed where an older install left it

# ── Tool detection ─────────────────────────────────────────────────────────────

def detect():
    return {
        "opencode":         bool(shutil.which("opencode") or OPENCODE_DIR.exists()),
        "claude":           bool(shutil.which("claude")   or CLAUDE_DIR.exists()),
        "codex":            bool(shutil.which("codex")    or CODEX_DIR.exists()),
        "gemini":           bool(shutil.which("gemini")   or GEMINI_DIR.exists()),
        "copilot_intellij": IS_WIN and COPILOT_INTELLIJ is not None and COPILOT_INTELLIJ.exists(),
        "copilot_vscode":   bool(shutil.which("code") or VSCODE_SETTINGS.exists()),
    }

# ── Link table ─────────────────────────────────────────────────────────────────

def build_links(det):
    links = []
    if det["opencode"]:
        links += [
            (OPENCODE_DIR / "opencode.json", REPO / "opencode.json", "file"),
            (OPENCODE_DIR / "config.json",   REPO / "execution" / "routing.json", "file"),
            (OPENCODE_DIR / "AGENTS.md",     REPO / "AGENTS.md",     "file"),
            (OPENCODE_DIR / "agents",        AGENTS,                  "dir"),
            (OPENCODE_DIR / "skills",        SKILLS,                  "dir"),
            (OPENCODE_DIR / "commands",      COMMANDS,                "dir"),
            (OPENCODE_DIR / "hooks",         HOOKS,                   "dir"),
            (OPENCODE_DIR / "scripts",       SCRIPTS,                 "dir"),
        ]
    if det["claude"]:
        links += [
            (CLAUDE_DIR / "CLAUDE.md",               INSTRUCTIONS / "CLAUDE.md", "file"),
            (CLAUDE_DIR / "AGENTS.md",               REPO / "AGENTS.md",         "file"),
            (CLAUDE_DIR / "agents",                  AGENTS,                      "dir"),
            (CLAUDE_DIR / "skills",                  SKILLS,                      "dir"),
            (CLAUDE_DIR / "commands",                COMMANDS,                    "dir"),
            (CLAUDE_DIR / "hooks",                   HOOKS,                       "dir"),
            (CLAUDE_DIR / "scripts",                 SCRIPTS,                     "dir"),
        ]
    if det["codex"]:
        links += [(CODEX_DIR / "AGENTS.md", REPO / "AGENTS.md", "file")]
    if det["gemini"]:
        links += [
            (GEMINI_DIR / "GEMINI.md", INSTRUCTIONS / "GEMINI.md", "file"),
            (GEMINI_DIR / "AGENTS.md", REPO / "AGENTS.md",           "file"),
            (GEMINI_DIR / "skills",    SKILLS,                      "dir"),
        ]
    if det["copilot_intellij"] and IS_WIN and COPILOT_INTELLIJ:
        links += [
            (COPILOT_INTELLIJ / "global-copilot-instructions.md",
             INSTRUCTIONS / "COPILOT.md",   "file"),
            (COPILOT_INTELLIJ / "global-agents-instructions.md",
             REPO / "AGENTS.md",             "file"),
            (COPILOT_INTELLIJ / "global-git-commit-instructions.md",
             INSTRUCTIONS / "GIT_COMMIT.md", "file"),
        ]
    return links

# ── Stale link cleanup ─────────────────────────────────────────────────────────

def _scan_dirs():
    """The tool folders that may hold links into the repo."""
    extra = [COPILOT_INTELLIJ] if IS_WIN and COPILOT_INTELLIJ else []
    return [OPENCODE_DIR, CLAUDE_DIR, CODEX_DIR, GEMINI_DIR, *extra]

def _stale_links(current_targets):
    """Symlinks in the tool folders that point into the repo but not at a current target."""
    for folder in (d for d in _scan_dirs() if d.exists()):
        for item in (i for i in folder.iterdir() if i.is_symlink()):
            target = item.resolve()
            if target.is_relative_to(REPO) and str(target) not in current_targets:
                yield item

def _remove_stale(item):
    try:
        item.unlink()
        warn(f"removed stale link: {item.relative_to(HOME)}")
        return True
    except Exception as exc:
        warn(f"could not remove stale link {item}: {exc}")
        return False

def cleanup_stale(links):
    """Remove symlinks that point into the repo but aren't in the current link table."""
    bold("Checking for stale links...")
    current_targets = {str(t) for _, t, _ in links}
    stale_count = sum(_remove_stale(item) for item in _stale_links(current_targets))

    if stale_count == 0:
        ok("No stale links found")
    else:
        ok(f"Removed {stale_count} stale link(s)")

# ── Symlink helpers ────────────────────────────────────────────────────────────

def remove_existing(path):
    if not path.exists() and not path.is_symlink():
        return
    if path.is_symlink() or (IS_WIN and _is_junction(path)):
        path.unlink(missing_ok=True)
        return
    bak = path.with_suffix(path.suffix + ".bak")
    info(f"backing up {path.name} -> {bak.name}")
    if bak.exists():
        shutil.rmtree(bak) if bak.is_dir() else bak.unlink()
    path.rename(bak)

def _is_junction(path):
    try:
        import ctypes
        return bool(ctypes.windll.kernel32.GetFileAttributesW(str(path)) & 0x400)
    except Exception:
        return False

def _can_symlink_files():
    """Test whether file symlinks are allowed on this system."""
    test_src = REPO / ".symlink-test-src"
    test_lnk = REPO / ".symlink-test-lnk"
    try:
        test_src.write_text("x")
        test_lnk.symlink_to(test_src)
        return True
    except OSError:
        return False
    finally:
        test_src.unlink(missing_ok=True)
        test_lnk.unlink(missing_ok=True)

ACTION_REQUIRED = []  # (title, [detail lines]) — collected during the run, printed once at the end

def _need_action(title, *detail_lines):
    ACTION_REQUIRED.append((title, list(detail_lines)))

_FILE_SYMLINK_OK = None  # cached after first check
_copy_drift_found = [False]  # mutable cell so apply_links can flag it for the Action Required summary

def _file_hash(path):
    try:
        return hashlib.sha256(path.read_bytes()).hexdigest()
    except OSError:
        return None

def make_link(link, target, kind):
    global _FILE_SYMLINK_OK
    link.parent.mkdir(parents=True, exist_ok=True)
    remove_existing(link)

    if IS_WIN and kind == "dir":
        # Directory junctions work without Developer Mode or admin
        subprocess.run(["cmd", "/c", "mklink", "/J", str(link), str(target)],
                       check=True, capture_output=True)
        return

    if IS_WIN and kind == "file":
        # File symlinks need Developer Mode or admin — test once and fallback if not available.
        # We don't attempt to enable it ourselves; see the Action Required summary at the end.
        if _FILE_SYMLINK_OK is None:
            _FILE_SYMLINK_OK = _can_symlink_files()
        if not _FILE_SYMLINK_OK:
            # Fallback: copy the file instead
            shutil.copy2(target, link)
            info(f"copied (no symlink privilege): {link.name}")
            return

    link.symlink_to(target, target_is_directory=(kind == "dir"))

# ── Apply links with verification ─────────────────────────────────────────────

def _label(link):
    try:
        return Path("~") / link.relative_to(HOME)
    except ValueError:
        return link

def _create_link(link, target, kind, errors, warnings):
    """Make one link; True when it was made."""
    if not target.exists():
        warnings.append(f"source missing — skipped: {target.relative_to(REPO)}")
        warn(f"SKIP {link.name} (source missing: {target.relative_to(REPO)})")
        return False
    label = _label(link)
    try:
        make_link(link, target, kind)
        ok(str(label))
        return True
    except Exception as exc:
        errors.append(f"{label} -> {target.relative_to(REPO)}: {exc}")
        err(f"FAIL {label} ({exc})")
        return False

def _verify_symlink(link, kind, errors):
    label, resolved = _label(link), link.resolve()
    if not resolved.exists():
        errors.append(f"broken symlink: {label} -> {resolved} (does not exist)")
        err(f"BROKEN {label}")
    elif kind == "file" and not resolved.is_file():
        errors.append(f"wrong type: {label} resolves to a directory, expected file")
        err(f"WRONG TYPE {label}")
    elif kind == "dir" and not resolved.is_dir():
        errors.append(f"wrong type: {label} resolves to a file, expected directory")
        err(f"WRONG TYPE {label}")
    else:
        ok(f"verified: {label}")

def _verify_copy(link, target, kind, warnings):
    """A copied file (Windows without symlink privilege) or a junction."""
    label = _label(link)
    if kind != "file":
        ok(f"verified (junction): {label}")
    elif target.exists() and _file_hash(target) != _file_hash(link):
        warnings.append(f"copied file out of date: {label}")
        warn(f"OUT OF DATE {label} — re-run setup.py to refresh")
        _copy_drift_found[0] = True
    else:
        ok(f"verified (copy): {label}")

def apply_links(links):
    """Create all links then verify every one resolves correctly."""
    errors   = []
    warnings = []

    # Phase 1 — create
    bold("Wiring symlinks...")
    done = sum([_create_link(*entry, errors, warnings) for entry in links])

    # Phase 2 — verify every created link resolves
    print()
    bold("Verifying links...")
    for link, target, kind in links:
        if link.is_symlink():
            _verify_symlink(link, kind, errors)
        elif link.exists():
            _verify_copy(link, target, kind, warnings)
        # otherwise it was skipped or failed, and phase 1 reported it

    return done, errors, warnings

# ── Verification summary ───────────────────────────────────────────────────────

def print_verification_summary(errors, warnings):
    print()
    if errors:
        bold(_c("0;31", f"=== {len(errors)} ERROR(S) — action required ==="))
        for e in errors:
            err(e)
        print()
        info("Common fixes:")
        info("  Broken symlink  → re-run setup.py (source file may have moved)")
        info("  Permission denied → on Windows, enable Developer Mode or run as admin")
        info("  Wrong type      → manually delete the stale file and re-run setup.py")
    else:
        bold(_c("0;32", "=== All links verified OK ==="))

    if warnings:
        print()
        bold(f"  {len(warnings)} warning(s):")
        for w in warnings:
            warn(f"  {w}")

    return len(errors) == 0

def print_action_required():
    """Print anything the developer needs to do themselves, in one place they can't miss.
    Nothing here blocks setup from finishing — the framework degrades gracefully
    without any of these; this just makes the tradeoff visible instead of silent."""
    print()
    bold("=" * 44)
    if not ACTION_REQUIRED:
        bold(_c("0;32", "Action required — none. Everything checked out."))
        return
    bold(_c("1;33", f"Action required — {len(ACTION_REQUIRED)} item(s)"))
    bold("=" * 44)
    for title, details in ACTION_REQUIRED:
        print()
        warn(title)
        for d in details:
            info(f"  {d}")

# ── VS Code global settings ────────────────────────────────────────────────────

VSCODE_CODE_KEY   = "github.copilot.chat.codeGeneration.instructions"
VSCODE_COMMIT_KEY = "github.copilot.chat.commitMessageGeneration.instructions"


def _vscode_wanted():
    """The two VS Code settings this script owns, as {key: [{"file": path}, ...]}."""
    return {
        VSCODE_CODE_KEY:   [{"file": str(REPO / "AGENTS.md")},
                            {"file": str(INSTRUCTIONS / "COPILOT.md")}],
        VSCODE_COMMIT_KEY: [{"file": str(INSTRUCTIONS / "GIT_COMMIT.md")}],
    }


def _norm_path(path):
    return os.path.normcase(os.path.normpath(path))


def _is_framework_entry(entry):
    """True for a settings entry whose file lies inside this framework checkout.

    Compared with a trailing separator, so a sibling such as <repo>-new is not a match.
    """
    path = entry.get("file") if isinstance(entry, dict) else None
    return isinstance(path, str) and _norm_path(path).startswith(_norm_path(REPO) + os.sep)


def _merge_entries(existing, wanted):
    """Keep the developer's own entries; the framework's (also a stale VSCODE.md one) are replaced."""
    own = [e for e in existing if not _is_framework_entry(e)] if isinstance(existing, list) else []
    return own + wanted


def _read_vscode_settings(path):
    """Return (settings, None), or (None, why not). A missing or empty file gives ({}, None)."""
    if not path.exists():
        return {}, None
    try:
        text = path.read_text(encoding="utf-8-sig")
        settings = json.loads(text) if text.strip() else {}
    except ValueError as exc:
        return None, str(exc)
    if not isinstance(settings, dict):
        return None, "the top level is not a JSON object"
    return settings, None


def _backup_once(path):
    """Copy settings.json to settings.json.ai-framework.bak unless that backup already exists."""
    bak = path.with_name(path.name + ".ai-framework.bak")
    if path.exists() and not bak.exists():
        shutil.copy2(path, bak)
        info(f"backup: {bak}")


def wire_vscode(det):
    if not det["copilot_vscode"]:
        return
    bold("Wiring VS Code Copilot...")
    wanted = _vscode_wanted()
    settings, problem = _read_vscode_settings(VSCODE_SETTINGS)
    if settings is None:
        warn(f"settings.json is not plain JSON ({problem}) - left untouched")
        info("VS Code allows comments there and this script does not rewrite such a file.")
        info("Add these two settings by hand:")
        info(json.dumps(wanted, indent=2))
        return
    merged = {key: _merge_entries(settings.get(key), value) for key, value in wanted.items()}
    if all(settings.get(key) == value for key, value in merged.items()):
        ok(f"{VSCODE_SETTINGS} (already configured)")
        return
    VSCODE_SETTINGS.parent.mkdir(parents=True, exist_ok=True)
    _backup_once(VSCODE_SETTINGS)
    settings.update(merged)
    VSCODE_SETTINGS.write_text(json.dumps(settings, indent=2, ensure_ascii=False), encoding="utf-8")
    ok(str(VSCODE_SETTINGS))

# ── Git template dir ───────────────────────────────────────────────────────────

def add_git_template():
    bold("Configuring git hooks...")
    hooks_src = REPO / "hooks"
    if not hooks_src.exists():
        warn("hooks/ directory not found — skipping git template")
        return
    template_dir = REPO / "git-template"
    try:
        template_hooks = template_dir / "hooks"
        template_hooks.mkdir(parents=True, exist_ok=True)
        # Plain copies, refreshed on every run. Hard links to hooks/ looked like one
        # source of truth but do not survive `git pull` (git writes a new file and
        # the link keeps the old bytes). The *.bak files that remove_existing() used
        # to leave here were copied into every new repo by `git init`: deleted.
        for stale in template_hooks.glob("*.bak"):
            stale.unlink()
        copied = 0
        for hook_name in HOOK_NAMES:
            src = hooks_src / hook_name
            if not src.exists():
                warn(f"hooks/{hook_name} not found - not included in template")
                continue
            dst = template_hooks / hook_name
            dst.unlink(missing_ok=True)
            shutil.copy2(src, dst)
            dst.chmod(dst.stat().st_mode | 0o111)
            copied += 1
        _remove_retired(template_hooks)
        subprocess.run(
            ["git", "config", "--global", "init.templateDir", str(template_dir)],
            check=True, capture_output=True
        )
        ok(f"git init.templateDir -> {template_dir} ({copied} hooks copied)")
        info("Git hooks will apply to every new clone automatically")
        info("Existing repos keep their old hooks: git init adds only missing hooks and never overwrites one")
        info("Install the hooks in an existing repo: python setup.py --install-hooks <repo>")
    except Exception as exc:
        warn(f"Could not set git templateDir: {exc}")

# --- Push gate wiring ---------------------------------------------------------

def _git_global(*args):
    """Run `git config --global <args>`; return (exit code, stdout)."""
    r = subprocess.run(["git", "config", "--global", *args], capture_output=True, text=True)
    return r.returncode, r.stdout.strip()

def _root_is_here(value):
    return Path(value).resolve() == REPO.resolve()

def set_framework_root():
    """Record this folder as aiFramework.root: the thin pre-push hook reads it to find the gate."""
    if (REPO / ".git").is_file():
        warn("running from a git worktree: aiFramework.root not recorded (run setup.py from the main checkout)")
        return
    code, _ = _git_global("aiFramework.root", REPO.as_posix())
    if code == 0:
        ok(f"git aiFramework.root -> {REPO.as_posix()}")
    else:
        warn("could not set git aiFramework.root: the pre-push hook blocks every push until it is set")

def unset_framework_root():
    code, current = _git_global("--get", "aiFramework.root")
    if code == 0 and current and _root_is_here(current):
        _git_global("--unset", "aiFramework.root")
        ok("git config --global aiFramework.root unset")

def _remove_retired(folder):
    """Delete hook files that an earlier framework version installed and that no longer exist (S.7)."""
    for name in RETIRED_HOOKS:
        old = folder / name
        if old.exists():
            old.unlink()
            info(f"{name}: retired hook removed")


def _install_one_hook(src, dst):
    if dst.exists() and _file_hash(dst) == _file_hash(src):
        ok(f"{dst.name}: already up to date")
        return
    if dst.exists():
        bak = dst.with_name(dst.name + ".bak")
        if bak.exists():
            info(f"{dst.name}: replaced ({bak.name} already holds an earlier hook)")
        else:
            dst.rename(bak)
            info(f"{dst.name}: existing hook saved as {bak.name}")
    shutil.copy2(src, dst)
    dst.chmod(dst.stat().st_mode | 0o111)
    ok(f"{dst.name}: installed")

def _repo_hooks_dir(repo):
    """Return (hooks folder, None) for a repository root, or (None, why not)."""
    def git(*args):
        return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True)
    if not (repo / ".git").exists():
        return None, f"{repo} is not the root of a git repository"
    path = git("config", "--get", "core.hooksPath").stdout.strip()
    if path:
        return None, (f"core.hooksPath is set ({path}), so git ignores .git/hooks. "
                      "Add the hook through that hook manager (see skills/git-hooks).")
    out = git("rev-parse", "--git-path", "hooks").stdout.strip()
    if not out:
        return None, "git could not locate the hooks folder"
    return repo / out, None

def install_hooks(target):
    """--install-hooks <repo>: copy the framework hooks into one existing repository."""
    repo = Path(target).resolve()
    hooks_dir, problem = _repo_hooks_dir(repo)
    if problem:
        return fail(problem)
    bold(f"Installing git hooks into {repo}")
    hooks_dir.mkdir(parents=True, exist_ok=True)
    for name in HOOK_NAMES:
        _install_one_hook(HOOKS / name, hooks_dir / name)
    _remove_retired(hooks_dir)
    code, root = _git_global("--get", "aiFramework.root")
    if code != 0 or not root:
        warn("aiFramework.root is not set: pushes are blocked until 'python setup.py' runs in the framework folder")
    return True

def _hook_python():
    """The interpreter the pre-push hook will pick (same order), or None."""
    probe = "import sys; sys.exit(0 if sys.version_info[0] == 3 else 1)"
    for cmd in (["python"], ["py", "-3"], ["python3"]):
        try:
            if subprocess.run(cmd + ["-c", probe], capture_output=True, timeout=30).returncode == 0:
                return cmd
        except (OSError, subprocess.SubprocessError):
            continue
    return None

def _stale_hooks(folder):
    """Names of hooks in `folder` that are missing or differ from hooks/."""
    return [n for n in HOOK_NAMES if _file_hash(folder / n) != _file_hash(HOOKS / n)]

def _check_lizard(python):
    r = subprocess.run(python + ["-m", "lizard", "--version"], capture_output=True, text=True)
    if r.returncode == 0:
        ok(f"lizard {r.stdout.strip()} for {' '.join(python)}")
    else:
        warn(f"lizard is not installed for {' '.join(python)}: pip install lizard")

def _check_framework_root():
    code, root = _git_global("--get", "aiFramework.root")
    if code == 0 and root and _root_is_here(root):
        ok(f"git aiFramework.root -> {root}")
    elif code == 0 and root:
        warn(f"git aiFramework.root points at {root}, not at {REPO.as_posix()}")
    else:
        warn("git aiFramework.root is not set: hooks block every push; run 'python setup.py'")

def _check_hook_drift():
    places = [("git-template", REPO / "git-template" / "hooks", "python setup.py")]
    own = REPO / ".git" / "hooks"
    if own.is_dir():
        places.append(("this repository's .git/hooks", own, f"python setup.py --install-hooks {REPO}"))
    for label, folder, fix in places:
        stale = _stale_hooks(folder)
        if stale:
            warn(f"{label}: missing or out of date: {', '.join(stale)}")
            info(f"Fix: {fix}")
        else:
            ok(f"{label}: hooks up to date")

def check_hooks():
    bold("Push gate:")
    python = _hook_python()
    if python is None:
        warn("no working Python 3 for the pre-push hook (tried python, py -3, python3)")
        _need_action("pre-push hook cannot find Python",
                     "Put Python 3 on PATH, or pin one: export AI_FRAMEWORK_PYTHON=<path to python>")
    else:
        ok(f"hook interpreter: {' '.join(python)}")
        _check_lizard(python)
    if shutil.which("jscpd"):
        ok("jscpd found")
    else:
        warn("jscpd not found: static analysis skips duplication checks")
    _check_framework_root()
    _check_hook_drift()

def uninstall_git_template():
    """Cleanly undo add_git_template(). Run this — not a manual `rmdir` —
    before deleting or moving the ai-framework folder. `git config
    init.templateDir` is a global, persistent setting: if git-template/ is
    removed but the config still points at it, EVERY future `git clone` or
    `git init` on this machine, on ANY project, prints
      warning: templates not found in <path>
    forever, whether or not that project has anything to do with
    ai-framework. This unsets the config (only if it's still pointing at
    our template dir — never touches it if you've since pointed
    init.templateDir elsewhere) and removes the folder.
    Already-cloned repos keep the hooks they have (see the note printed at the end).
    """
    bold("Removing git hook template...")
    template_dir = REPO / "git-template"
    current = subprocess.run(
        ["git", "config", "--global", "--get", "init.templateDir"],
        capture_output=True, text=True
    ).stdout.strip()
    if current and Path(current).resolve() == template_dir.resolve():
        subprocess.run(["git", "config", "--global", "--unset", "init.templateDir"], check=True)
        ok("git config --global init.templateDir unset")
    elif current:
        warn(f"init.templateDir points elsewhere ({current}) — left it alone")
    else:
        info("init.templateDir was not set — nothing to unset")
    if template_dir.exists():
        shutil.rmtree(template_dir)
        ok(f"removed {template_dir}")
    else:
        info(f"{template_dir} already gone")
    print()
    info("New `git clone`/`git init` on this machine will no longer install hooks.")
    unset_framework_root()
    info("Already-cloned repos keep their hooks. Repos with the thin pre-push hook block")
    info("every push until you run 'python setup.py' again or delete .git/hooks/pre-push there.")
    print()

# ── Code graph (graphify CLI) ─────────────────────────────────────────────────

GRAPHIFY_PACKAGE = "graphifyy"  # the PyPI name; the command it installs is `graphify`

def _graphify_version():
    """The first line of `graphify --version`, or None when the command is missing or fails."""
    exe = shutil.which("graphify")
    if exe is None:
        return None
    try:
        done = subprocess.run([exe, "--version"], capture_output=True, text=True, timeout=30)
    except (OSError, subprocess.SubprocessError):
        return None
    if done.returncode != 0:
        return None
    return done.stdout.strip() or None

def check_graphify():
    """Read-only: report the graphify CLI for --verify (DEC-030)."""
    bold("Code graph:")
    version = _graphify_version()
    if version:
        ok(version)
    else:
        warn("graphify CLI not found: run 'python setup.py' to install it")

def install_graphify():
    """Install the graphify CLI with uv when it is missing (DEC-030). The framework never runs `graphify install`."""
    bold("Code graph (graphify CLI):")
    version = _graphify_version()
    if version:
        ok(version)
        return
    uv = shutil.which("uv")
    if uv is None:
        warn("graphify is not installed and uv was not found")
        _need_action("graphify CLI is not installed",
                     "Install uv (https://docs.astral.sh/uv/), then run: uv tool install graphifyy",
                     "Or run: pipx install graphifyy")
        return
    try:
        done = subprocess.run([uv, "tool", "install", GRAPHIFY_PACKAGE], capture_output=True, text=True, timeout=600)
    except (OSError, subprocess.SubprocessError):
        done = None
    if done is not None and done.returncode == 0 and _graphify_version():
        ok("graphify installed with uv")
        return
    warn(f"uv tool install {GRAPHIFY_PACKAGE} did not give a working graphify command")
    _need_action("graphify CLI is not installed",
                 f"Run: uv tool install {GRAPHIFY_PACKAGE}, and make sure the uv tool folder is on PATH")

# ── OpenCode shell (DEC-044) ───────────────────────────────────────────────────
# With PowerShell, OpenCode runs a command containing a bare " -- " without any
# permission check. Git Bash is set in a machine-local file, because its path
# differs per machine; OpenCode merges it with the linked opencode.json.

def find_git_bash():
    """bash.exe of the installed Git for Windows, or None."""
    try:
        done = subprocess.run(["git", "--exec-path"], capture_output=True, text=True)
    except OSError:
        return None
    for folder in Path(done.stdout.strip()).parents:
        bash = folder / "bin" / "bash.exe"
        if bash.is_file():
            return bash
    return None

def _read_local_config(path):
    """The config as a dict, {} when the file is missing, None when it cannot be read as plain JSON."""
    if not path.exists():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return data if isinstance(data, dict) else None

def _uses_bash(config):
    return str((config or {}).get("shell", "")).replace("\\", "/").lower().endswith("bash.exe")

def set_opencode_shell(det, write=True):
    """Make OpenCode on Windows run commands with Git Bash; write=False only reports."""
    if not (IS_WIN and det["opencode"]):
        return True
    bold("OpenCode shell:")
    path = OPENCODE_DIR / "opencode.jsonc"
    config = _read_local_config(path)
    if _uses_bash(config):
        ok(f"Git Bash is set in {path.name}")
        return True
    bash = find_git_bash()
    if write and bash and config is not None and "shell" not in config:
        path.parent.mkdir(parents=True, exist_ok=True)
        config["shell"] = bash.as_posix()
        path.write_text(json.dumps(config, indent=2) + "\n", encoding="utf-8")
        ok(f"set Git Bash in {path.name}; restart OpenCode")
        return True
    warn("OpenCode is not set to use Git Bash: some commands run without a permission check")
    _need_action("OpenCode does not use Git Bash",
                 f'Set "shell" to the full path of Git\'s bin/bash.exe in {path}',
                 "Then restart OpenCode.")
    return False

# ── PR/MR provider tooling ───────────────────────────────────────────────────

def check_pr_provider():
    """Report what's needed to open draft PRs/MRs automatically at the end of
    a task (AGENTS.md Check 4). Opening them is done by scripts/open-draft-pr.py
    (pure Python stdlib — no gh, curl, or other CLI required): GitLab uses
    git push options, GitHub and Azure DevOps use their REST APIs and need a
    token/PAT in the environment. If it isn't set, the framework still works —
    the script pushes the branch and prints a link to open the PR/MR manually."""
    bold("Checking PR/MR provider setup...")
    script = SCRIPTS / "open-draft-pr.py"
    if script.exists():
        ok("scripts/open-draft-pr.py found — draft PR/MR opener is available")
    else:
        warn("scripts/open-draft-pr.py missing from the framework repo")
        _need_action(
            "open-draft-pr.py not found",
            "Needed to open draft PRs/MRs automatically at the end of a task.",
            "Update your framework checkout, then: python setup.py --verify",
        )

    has_gh_token = bool(os.environ.get("GITHUB_TOKEN"))
    has_ado_pat = bool(os.environ.get("ADO_PAT"))
    if has_gh_token:
        ok("GITHUB_TOKEN is set — GitHub draft PRs can open automatically")
    else:
        info("GITHUB_TOKEN not set — only relevant if you work in GitHub repos.")
        info("  Set it (a PAT with 'repo' or 'pull_requests: write' scope) to")
        info("  let the framework open draft PRs automatically; without it,")
        info("  it still pushes and gives you a direct link to open one yourself.")
    if has_ado_pat:
        ok("ADO_PAT is set — Azure DevOps draft PRs can open automatically")
    else:
        info("ADO_PAT not set — only relevant if you work in Azure DevOps repos.")
        info("  Set it (a PAT with 'Code (Read & Write)' scope) to let the")
        info("  framework open draft PRs automatically; without it, it still")
        info("  pushes and gives you a direct link to open one yourself.")
    info("GitLab repos need no token here — draft MRs open via git push options.")
    return script.exists()

# ── --verify (read-only) ────────────────────────────────────────────────────────

def check_model_routing(det):
    """Read-only: the validator plus the model OpenCode resolves for every agent, against the profile (DEC-019)."""
    bold("Model routing:")
    if not det["opencode"] or not shutil.which("opencode"):
        warn("opencode not found on PATH - resolved models were not checked")
        return
    result = subprocess.run(
        [sys.executable, str(REPO / "tools" / "validate_framework.py"), str(REPO), "--resolved-models"],
        capture_output=True, text=True, encoding="utf-8", errors="replace",
    )
    if result.returncode == 0:
        ok("validator passes and OpenCode resolves the profile's model for every agent")
        return
    warn("model routing check failed:")
    lines = [line for line in (result.stdout + result.stderr).splitlines() if line.strip()]
    for line in lines[:15]:
        info(line)
    _need_action(
        "Model routing check failed",
        "Run: python tools/validate_framework.py --resolved-models",
        "If config.json is missing: python setup.py",
    )


def _report_links(links):
    bold("Symlink/copy status:")
    for link, target, kind in links:
        if not link.exists() and not link.is_symlink():
            warn(f"missing: {link.name} — run 'python setup.py' to install")
        elif link.is_symlink() or (IS_WIN and kind == "dir"):
            ok(f"linked: {link.name}")
        elif kind == "file" and target.exists():
            _report_copy(link, target)

def _report_copy(link, target):
    if _file_hash(target) == _file_hash(link):
        ok(f"copy up to date: {link.name}")
    else:
        warn(f"copy out of date: {link.name} — run 'python setup.py' to refresh")

def _report_template_dir():
    template_dir = REPO / "git-template"
    current = subprocess.run(
        ["git", "config", "--global", "--get", "init.templateDir"],
        capture_output=True, text=True
    ).stdout.strip()
    if current and Path(current).resolve() == template_dir.resolve() and not template_dir.exists():
        warn(f"git init.templateDir points at {template_dir}, which doesn't exist")
        info("Every 'git clone'/'git init' on this machine warns until this is fixed")
        info("Fix: 'python setup.py' to restore it, or 'python setup.py --uninstall' to remove the config")

def verify_only():
    """Read-only health check: no files are written, no links are touched.
    Lets a dev re-check status anytime (e.g. after setting GITHUB_TOKEN, or after IT
    enables Developer Mode) without re-running the full install."""
    print()
    bold("ai-framework verify")
    bold("=" * 44)
    info(f"version: {FRAMEWORK_VERSION}")
    print()

    det = detect()
    links = build_links(det)

    _report_links(links)
    print()

    check_model_routing(det)
    print()

    set_opencode_shell(det, write=False)
    print()

    check_pr_provider()
    print()

    check_hooks()
    print()

    check_graphify()
    print()

    _report_template_dir()
    print()

    print_action_required()
    print()

# ── Main ───────────────────────────────────────────────────────────────────────

def _run_option(argv):
    """Run --verify, --uninstall or --install-hooks; False for a normal setup."""
    if "--verify" in argv:
        verify_only()
    elif "--uninstall" in argv:
        uninstall_git_template()
    elif "--install-hooks" in argv:
        args = argv[argv.index("--install-hooks") + 1:]
        if len(args) != 1:
            sys.exit("usage: python setup.py --install-hooks <repo>")
        sys.exit(0 if install_hooks(args[0]) else 1)
    else:
        return False
    return True

def _print_detected(det):
    bold("Detected tools:")
    labels = {
        "opencode":         "OpenCode          [PRIMARY]",
        "claude":           "Claude Code",
        "codex":            "Codex CLI",
        "gemini":           "Gemini CLI",
        "copilot_intellij": "Copilot IntelliJ  (Windows)",
        "copilot_vscode":   "Copilot VS Code",
    }
    for key, label in labels.items():
        found  = det.get(key, False)
        status = _c("0;32", "found") if found else _c("0;90", "not found")
        print(f"     {label:<34} {status}")
    print()

def _collect_action_items():
    # Collect the remaining action items that only make sense after wiring
    if IS_WIN and _FILE_SYMLINK_OK is False:
        _need_action(
            "File symlinks not available on this machine",
            "Root config files were copied instead of linked — this is safe,",
            "but they won't auto-update on 'git pull' like the rest of the framework does.",
            "After every 'git pull': re-run 'python setup.py' to refresh them.",
            "To get live-linked files instead: ask IT to enable Developer Mode",
            "(Settings -> System -> For developers), then re-run setup.py.",
        )
    if _copy_drift_found[0]:
        _need_action(
            "Some copied files are out of date",
            "Re-run 'python setup.py' to refresh them (see OUT OF DATE lines above).",
        )

def main():
    if _run_option(sys.argv):
        return

    print()
    bold("ai-framework setup")
    bold("=" * 44)
    info(f"version: {FRAMEWORK_VERSION}")
    info(f"repo: {REPO}")
    print()

    det = detect()
    _print_detected(det)

    # Build the full link table first (needed for both cleanup and wiring)
    links = build_links(det)

    # 0. Clean stale links from previous installs
    cleanup_stale(links)
    print()

    # 1. Symlinks + verification
    done, errors, warnings = apply_links(links)
    all_ok = print_verification_summary(errors, warnings)
    print()

    set_opencode_shell(det)
    print()

    # 2. VS Code
    wire_vscode(det)
    print()

    # 3. Git hooks
    add_git_template()
    set_framework_root()
    print()

    # 4. PR/MR provider tooling (detect only — see check_pr_provider docstring)
    check_pr_provider()
    print()

    # 5. Code graph CLI (graphify, DEC-030)
    install_graphify()
    print()

    _collect_action_items()

    # Final summary
    bold("=" * 44)
    if all_ok:
        bold(_c("0;32", f"Setup complete — {done} links wired and verified."))
    else:
        bold(_c("0;31", f"Setup completed with {len(errors)} error(s) — see above."))
        bold(_c("0;31", "Fix the errors and re-run setup.py"))
    print()
    bold("Open any project folder in OpenCode or VS Code — framework is active.")
    info("To update: cd ai-framework && git pull && python setup.py")
    info("To re-check tool status without changing anything: python setup.py --verify")

    print_action_required()

    if not all_ok:
        sys.exit(1)
    print()

if __name__ == "__main__":
    main()