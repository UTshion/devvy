"""Which language the messages are in: Japanese or English.

    L("exit", "終了")

The first of these that names a language decides; anything but Japanese is
English:

  1. --lang ja | en        (`auto` moves on)
  2. the tool's own variable, DEVVY_LANG
  3. LC_ALL, LC_MESSAGES, LANG (LANGUAGE goes first, unless the locale is C)
  4. only when none of those is set: what the system is set to (the preferred
     languages of macOS, the display language of Windows, /etc/locale.conf or
     /etc/default/locale)

Until `choose` runs, messages are English. Stdlib only.
"""
from __future__ import annotations

import os
import re
import subprocess
import sys

LANG = "en"
CHOICES = ("auto", "ja", "en")


def L(en, ja):
    return ja if LANG == "ja" else en


def language_of(name):
    """`ja_JP.UTF-8`, `ja-JP`, `Japanese_Japan.932` → "ja"; "" / "auto" → None;
    everything else, `C` included → "en"."""
    name = (name or "").strip().lower()
    if name in ("", "auto"):
        return None
    return "ja" if re.match(r"ja([-_.@]|$)|japanese", name) else "en"


def environment_language(env):
    locale = env.get("LC_ALL") or env.get("LC_MESSAGES") or env.get("LANG") or ""
    if not locale:
        return None
    if re.match(r"(C|POSIX)([.@]|$)", locale):
        return "en"
    return language_of((env.get("LANGUAGE") or "").split(":")[0]) or language_of(locale)


def system_language():
    try:
        if sys.platform == "win32":
            import ctypes

            primary = ctypes.windll.kernel32.GetUserDefaultUILanguage() & 0x3FF
            return "ja" if primary == 0x11 else "en"
        if sys.platform == "darwin":
            p = subprocess.run(["defaults", "read", "-g", "AppleLanguages"],
                               capture_output=True, text=True, timeout=5)
            first = re.search(r"[A-Za-z][A-Za-z_-]*", p.stdout)
            return language_of(first.group()) if first else None
    except (OSError, AttributeError, ValueError, subprocess.SubprocessError):
        return None
    for path in ("/etc/locale.conf", "/etc/default/locale"):
        try:
            with open(path, encoding="utf-8", errors="replace") as f:
                m = re.search(r'^\s*(?:export\s+)?LANG=["\']?([^"\'\s]*)', f.read(), re.M)
        except OSError:
            continue
        if m and language_of(m.group(1)):
            return language_of(m.group(1))
    return None


def chosen_in(argv):
    """The value of --lang, read before click runs, so --help follows it too."""
    found = None
    for i, arg in enumerate(argv):
        if arg == "--":
            break
        if arg.startswith("--lang="):
            found = arg[len("--lang="):]
        elif arg == "--lang" and i + 1 < len(argv):
            found = argv[i + 1]
    return found if found in CHOICES else None


def choose(argv, variable, env=None):
    global LANG
    env = os.environ if env is None else env
    LANG = (language_of(chosen_in(argv)) or language_of(env.get(variable))
            or environment_language(env) or system_language() or "en")
    if LANG == "ja":
        for stream in (sys.stdout, sys.stderr):  # a pipe on a non-Japanese Windows is cp1252
            try:
                "日本語".encode(stream.encoding or "ascii")
            except (UnicodeEncodeError, LookupError):
                if hasattr(stream, "reconfigure"):
                    stream.reconfigure(encoding="utf-8")
    return LANG


# ── click in both languages ──────────────────────────────────────────────────

# click passes its own messages through gettext but ships no Japanese. These are
# the ones devvy can show; anything else stays English.
_CLICK = {
    "Usage:": "使い方:",
    "Options": "オプション",
    "Positional arguments": "引数",
    "Show this message and exit.": "このヘルプを表示して終了する",
    "Try '{command} {option}' for help.": "使い方は '{command} {option}' で確かめられます。",
    "Error: {message}": "エラー: {message}",
    "Aborted!": "中断しました。",
    "Invalid value: {message}": "値が正しくありません: {message}",
    "Invalid value for {param_hint}: {message}": "{param_hint} の値が正しくありません: {message}",
    "{value!r} is not a valid {number_type}.": "{value!r} は数字ではありません。",
    "{name} {filename!r} does not exist.": "{filename!r} がありません。",
    "No such option: {name}": "知らないオプションです: {name}",
    "No such option {name!r}.": "知らないオプションです: {name}",
    "{value!r} is not one of {choices}.": "{value!r} は指定できません（使える値: {choices}）。",
    "{value!r} is not {choice}.": "{value!r} は指定できません（使える値: {choice}）。",
    "Option {name!r} requires an argument.": "{name} には値が必要です。",
    "Got unexpected extra argument ({args})": "余分な引数があります（{args}）",
    "Got unexpected extra arguments ({args})": "余分な引数があります（{args}）",
}


def translate_click() -> None:
    import click

    def one(message):
        return L(message, _CLICK.get(message, message))

    def many(singular, plural, n):
        return one(singular if n == 1 else plural)

    for name in ("core", "decorators", "exceptions", "formatting", "parser", "termui", "types"):
        module = getattr(click, name, None)
        for attribute, replacement in (("_", one), ("ngettext", many)):
            if hasattr(module, attribute):
                setattr(module, attribute, replacement)
