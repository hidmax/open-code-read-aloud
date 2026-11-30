#!/usr/bin/env python3
# read-aloud.py — оверлей для озвучки ответов OpenCode (локально, офлайн).
# Плеер: одна кнопка Плей/Пауза и Стоп, навигация по ответам с мгновенным чтением,
# перемотка по прогрессу, скорость 0.6–1.4, выбор голоса, трей, настройки.
import collections
import json
import math
import os
import random
import re
import shutil
import sqlite3
import sys
import tempfile
import threading
import time
import wave
import tkinter as tk

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
HOME = os.path.expanduser("~")

CONFIG = os.path.join(SCRIPT_DIR, "read-aloud-config.json")
SKIP_CFG = os.path.join(SCRIPT_DIR, "skip-symbols.json")
ABBREV_FILE = os.path.join(SCRIPT_DIR, "abbreviations.json")
DB = os.path.join(HOME, ".local", "share", "opencode", "opencode.db")
ERROR_LOG = os.path.join(SCRIPT_DIR, "read-aloud-error.log")

DEFAULTS = {
    "speed_ru": 100,
    "speaker": "xenia",
    "language": "ru",
    "auto_read": False,
    "hotkey_read": "ctrl+alt+r",
    "hotkey_pause": "ctrl+alt+p",
    "hotkey_stop": "ctrl+alt+s",
}


def load_config() -> dict:
    try:
        with open(CONFIG, "r", encoding="utf-8") as f:
            return {**DEFAULTS, **json.load(f)}
    except Exception:
        return dict(DEFAULTS)


def save_config(cfg: dict) -> None:
    try:
        with open(CONFIG, "w", encoding="utf-8") as f:
            json.dump(cfg, f, ensure_ascii=False, indent=2)
    except Exception:
        pass


def load_abbreviations() -> dict:
    try:
        with open(ABBREV_FILE, "r", encoding="utf-8") as f:
            d = json.load(f)
        return {
            "ru": {str(k): str(v) for k, v in (d.get("ru") or {}).items()},
            "en": {str(k): str(v) for k, v in (d.get("en") or {}).items()},
        }
    except Exception:
        return {"ru": {}, "en": {}}


ABBREV = load_abbreviations()
URL_PLACEHOLDER = {"ru": "заглушка", "en": "placeholder"}
CODE_PLACEHOLDER = {"ru": "заглушка", "en": "placeholder"}


def load_symbol_rules() -> dict:
    try:
        with open(SKIP_CFG, "r", encoding="utf-8") as f:
            d = json.load(f)
        return {
            "skip_tables": bool(d.get("skip_tables", True)),
            "table_phrase": str(d.get("table_phrase", "Смотри таблицу")),
            "skip": [str(x) for x in d.get("skip", [])],
            "replace": {str(k): str(v) for k, v in d.get("replace", {}).items()},
        }
    except Exception:
        return {"skip_tables": True, "table_phrase": "Смотри таблицу", "skip": [], "replace": {}}


def apply_symbol_rules(text: str) -> str:
    rules = load_symbol_rules()
    if rules["skip_tables"]:
        phrase = rules["table_phrase"]
        text = re.sub(r"(?:[^\n]*\|[^\n]*\n?)+", f" {phrase}. ", text)
    for sym, word in rules["replace"].items():
        text = text.replace(sym, word)
    for sym in rules["skip"]:
        text = text.replace(sym, " ")
    return text


def normalize_numbers(text: str, lang: str = "ru") -> str:
    try:
        from num2words import num2words

        def repl(m):
            s = m.group(0)
            try:
                return num2words(int(s), lang=lang)
            except Exception:
                return s

        return re.sub(r"\b\d+\b", repl, text)
    except Exception:
        return text


def transliterate_latin(text: str) -> str:
    # латиница -> кириллица (фонетически), чтобы русская модель читала английский
    digraphs = [
        ("sh", "ш"), ("ch", "ч"), ("th", "с"), ("ph", "ф"), ("qu", "кв"),
        ("ck", "к"), ("oo", "у"), ("ee", "и"), ("ea", "и"), ("ai", "эй"),
        ("ay", "эй"), ("ou", "ау"), ("wh", "в"),
    ]
    singles = {
        'a': 'а', 'b': 'б', 'c': 'к', 'd': 'д', 'e': 'е', 'f': 'ф', 'g': 'г',
        'h': 'х', 'i': 'и', 'j': 'дж', 'k': 'к', 'l': 'л', 'm': 'м', 'n': 'н',
        'o': 'о', 'p': 'п', 'q': 'к', 'r': 'р', 's': 'с', 't': 'т', 'u': 'у',
        'v': 'в', 'w': 'в', 'x': 'кс', 'y': 'и', 'z': 'з',
    }
    out = []
    i = 0
    low = text.lower()
    while i < len(text):
        c = low[i]
        if 'a' <= c <= 'z':
            matched = False
            for d, r in digraphs:
                if low[i:i + len(d)] == d:
                    out.append(r)
                    i += len(d)
                    matched = True
                    break
            if not matched:
                out.append(singles.get(c, c))
                i += 1
        else:
            out.append(text[i])  # кириллица и пунктуация — как есть
            i += 1
    return "".join(out)


def normalize_decimals(text: str, lang: str = "ru") -> str:
    if lang != "ru":
        # для других языков вставляем "point", целые части дальше станут словами
        return re.sub(r"\b(\d+)\.(\d+)\b", r"\1 point \2", text)
    try:
        from num2words import num2words

        def repl(m):
            s = m.group(0)
            a, b = s.split(".")
            ai = int(a)
            if b == "5":
                if ai == 1:
                    return "полтора"
                return num2words(ai, lang="ru") + " с половиной"
            words = num2words(ai, lang="ru") + " целых " + num2words(int(b), lang="ru")
            words += " десятых" if len(b) == 1 else " сотых"
            return words

        return re.sub(r"\b\d+\.\d+\b", repl, text)
    except Exception:
        return text


def normalize_units(text: str) -> str:
    mapping = {
        "сек": "секунд", "мин": "минут", "час": "часов",
        "гб": "гигабайт", "мб": "мегабайт", "кб": "килобайт",
        "gb": "гигабайт", "mb": "мегабайт", "kb": "килобайт",
        "ггц": "гигагерц", "мгц": "мегагерц", "кгц": "килогерц",
    }
    for abbr, full in mapping.items():
        text = re.sub(r"\b" + abbr + r"\.?\b", full, text, flags=re.IGNORECASE)
    return text


def add_pauses(text: str) -> str:
    # заголовки (markdown #) -> отдельная строка (пауза после)
    text = re.sub(r"^#{1,6}\s*(.*)$", r"\1\n", text, flags=re.M)
    # пауза перед скобками и кавычками, сами символы убираем
    text = text.replace("(", "\n").replace(")", "")
    text = text.replace("«", "\n").replace("»", "")
    text = text.replace('"', "\n").replace("'", "")
    return text


def ensure_periods(text: str) -> str:
    lines = []
    for line in text.split("\n"):
        s = line.strip()
        if s and not re.search(r"[.!?…]$", s):
            s += "."
        lines.append(s)
    return "\n".join(lines)


def strip_code(text: str, lang: str = "ru") -> str:
    """Убирает код и HTML-разметку, заменяя их словом-заглушкой."""
    ph = CODE_PLACEHOLDER.get(lang, "placeholder")
    text = re.sub(r"```[\s\S]*?```", ph, text)                                   # блочный код
    text = re.sub(r"`[^`\n]+`", ph, text)                                       # инлайн-код
    text = re.sub(r"<(script|style|iframe)\b[^>]*>[\s\S]*?</\1>", ph, text,
                  flags=re.IGNORECASE)                                          # блоки script/style/iframe
    text = re.sub(r"</?[a-zA-Z][^>]*>", "", text)                               # остальные теги
    return text


def strip_urls(text: str, lang: str = "ru") -> str:
    """Убирает ссылки и e-mail, заменяя их словом-заглушкой."""
    ph = URL_PLACEHOLDER.get(lang, "placeholder")
    text = re.sub(r"\b(?:https?|ftp)://\S+", ph, text, flags=re.IGNORECASE)
    text = re.sub(r"\bwww\.\S+", ph, text, flags=re.IGNORECASE)
    text = re.sub(
        r"\b[\w-]+(?:\.[\w-]+)+\.(?:com|org|net|ru|io|dev|co|uk|de|fr|es|it|nl|ua|by|kz|ai|app|me|info|biz|xyz|pro|site|online)\b",
        ph, text, flags=re.IGNORECASE)
    text = re.sub(r"\b[\w.+-]+@[\w-]+\.[\w.-]+\b", ph, text)
    return text


def expand_abbreviations(text: str, lang: str = "ru") -> str:
    """Расшифровывает сокращения в полные слова (по словарю, регистрозависимо)."""
    abbr = ABBREV.get(lang) or {}
    if not abbr:
        return text
    # длинные первыми, чтобы «УК РФ» заменилось раньше «УК»
    for k in sorted(abbr, key=len, reverse=True):
        full = abbr[k]
        if "." in k:
            pat = re.compile(r"(?<![A-Za-zА-Яа-яЁё0-9])" + re.escape(k) + r"(?![A-Za-zА-Яа-яЁё0-9])")
        else:
            pat = re.compile(r"\b" + re.escape(k) + r"\b")
        text = pat.sub(full, text)
    return text


def prepare_text(text: str, lang: str = "ru") -> str:
    text = strip_code(text, lang)
    text = strip_urls(text, lang)
    text = apply_symbol_rules(text)
    text = add_pauses(text)
    text = normalize_decimals(text, lang)
    text = normalize_numbers(text, lang)
    if lang == "ru":
        text = normalize_units(text)
    text = expand_abbreviations(text, lang)
    text = re.sub(r"[\U0001F000-\U0001FAFF\u2600-\u27BF\uFE0F\u200D]", " ", text)
    text = re.sub(r"[✅✔✓☑•·]", " ", text)
    # схлопнуть пробелы, но сохранить переносы строк (каждый перенос = пауза)
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\s*\n+\s*", "\n", text)
    text = ensure_periods(text)
    return text.strip()


def lang_of(seg: str) -> str:
    cyr = sum(1 for c in seg if "\u0400" <= c <= "\u04FF")
    lat = sum(1 for c in seg if "a" <= c.lower() <= "z")
    return "ru" if cyr >= lat else "en"


def split_segments(text: str) -> list:
    out = []
    # каждый абзац/строка (перенос строки) = отдельный блок = гарантированная пауза
    for block in text.split("\n"):
        block = block.strip()
        if not block:
            continue
        parts = re.split(r"(?<=[.!?…])\s+", block)
        buf = ""
        for p in parts:
            p = p.strip()
            if not p:
                continue
            if buf and lang_of(buf) == lang_of(p) and len(buf) + len(p) < 400:
                buf += " " + p
            else:
                if buf:
                    out.append(buf)
                buf = p
        if buf:
            out.append(buf)
    return out


def last_assistant_text() -> str:
    con = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)
    try:
        cur = con.cursor()
        sid = cur.execute("SELECT id FROM session_v2 ORDER BY time_updated DESC LIMIT 1").fetchone()
        if not sid:
            return ""
        sid = sid[0]
        rows = cur.execute(
            "SELECT id, type FROM session_message WHERE session_id=? ORDER BY seq DESC",
            (sid,),
        ).fetchall()
        for mid, mtype in rows:
            if mtype != "assistant":
                continue
            parts = cur.execute(
                "SELECT data FROM session_part WHERE message_id=? AND type='text' ORDER BY ordinal",
                (mid,),
            ).fetchall()
            texts = []
            for (data,) in parts:
                try:
                    obj = json.loads(data or "{}")
                except Exception:
                    continue
                if isinstance(obj, dict) and obj.get("text"):
                    texts.append(obj["text"])
            if texts:
                return "\n".join(texts).strip()
        return ""
    finally:
        con.close()


def assistant_text_by_id(mid) -> str:
    con = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)
    try:
        cur = con.cursor()
        parts = cur.execute(
            "SELECT data FROM session_part WHERE message_id=? AND type='text' ORDER BY ordinal",
            (mid,),
        ).fetchall()
        texts = []
        for (data,) in parts:
            try:
                obj = json.loads(data or "{}")
            except Exception:
                continue
            if isinstance(obj, dict) and obj.get("text"):
                texts.append(obj["text"])
        return "\n".join(texts).strip()
    finally:
        con.close()


def list_assistant_messages() -> list:
    """Список (mid, text) всех ответов ассистента в текущей сессии, по порядку."""
    con = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)
    try:
        cur = con.cursor()
        sid = cur.execute("SELECT id FROM session_v2 ORDER BY time_updated DESC LIMIT 1").fetchone()
        if not sid:
            return []
        sid = sid[0]
        rows = cur.execute(
            "SELECT id FROM session_message WHERE session_id=? AND type='assistant' ORDER BY seq ASC",
            (sid,),
        ).fetchall()
        out = []
        for (mid,) in rows:
            parts = cur.execute(
                "SELECT data FROM session_part WHERE message_id=? AND type='text' ORDER BY ordinal",
                (mid,),
            ).fetchall()
            texts = []
            for (data,) in parts:
                try:
                    obj = json.loads(data or "{}")
                except Exception:
                    continue
                if isinstance(obj, dict) and obj.get("text"):
                    texts.append(obj["text"])
            t = "\n".join(texts).strip()
            if t:
                out.append((mid, t))
        return out
    finally:
        con.close()


_silero_models = {}
_silero_lock = threading.Lock()


def _get_silero(lang: str):
    with _silero_lock:
        if lang not in _silero_models:
            from silero import silero_tts
            m, _ = silero_tts(language=lang, speaker=LANGUAGES[lang]["model"])
            _silero_models[lang] = m
    return _silero_models[lang]


def synth_silero_wav(text: str, speaker: str, speed: int, lang: str) -> str:
    try:
        import torch
        import torchaudio
        import numpy as np
        model = _get_silero(lang)
        rate = LANGUAGES[lang]["rate"]
        audio = model.apply_tts(text=text, speaker=speaker, sample_rate=rate)
        spd = max(30, min(300, int(speed)))
        target = int(22050 * 100.0 / spd)
        audio = torchaudio.functional.resample(audio, rate, target)
        pcm = (audio.numpy().clip(-1.0, 1.0) * 32767).astype("int16")
        wav = os.path.join(tempfile.mkdtemp(prefix="ra-"), "out.wav")
        with wave.open(wav, "wb") as f:
            f.setnchannels(1)
            f.setsampwidth(2)
            f.setframerate(22050)
            f.writeframes(pcm.tobytes())
        return wav
    except Exception:
        return ""


def concat_wavs(files, out: str, gap_s: float = 0.4) -> bool:
    if not files:
        return False
    params = None
    with wave.open(files[0], "rb") as w:
        params = w.getparams()
    gap = b"\x00" * (int(params.framerate * gap_s) * params.nchannels * params.sampwidth)
    with wave.open(out, "wb") as wout:
        wout.setparams(params)
        for f in files:
            with wave.open(f, "rb") as w:
                wout.writeframes(w.readframes(w.getnframes()))
            wout.writeframes(gap)
    return True


def last_assistant_message_full():
    """Возвращает (id, text, completed) последнего текстового ответа ассистента."""
    con = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)
    try:
        cur = con.cursor()
        sid = cur.execute("SELECT id FROM session_v2 ORDER BY time_updated DESC LIMIT 1").fetchone()
        if not sid:
            return None, "", False
        sid = sid[0]
        rows = cur.execute(
            "SELECT id, type, data FROM session_message WHERE session_id=? ORDER BY seq DESC",
            (sid,),
        ).fetchall()
        for mid, mtype, data in rows:
            if mtype != "assistant":
                continue
            parts = cur.execute(
                "SELECT data FROM session_part WHERE message_id=? AND type='text' ORDER BY ordinal",
                (mid,),
            ).fetchall()
            texts = []
            for (d,) in parts:
                try:
                    obj = json.loads(d or "{}")
                except Exception:
                    continue
                if isinstance(obj, dict) and obj.get("text"):
                    texts.append(obj["text"])
            if texts:
                completed = False
                try:
                    obj = json.loads(data or "{}")
                    completed = bool(obj.get("time", {}).get("completed"))
                except Exception:
                    pass
                return mid, "\n".join(texts).strip(), completed
        return None, "", False
    finally:
        con.close()


BG_KEY = "#010101"
CARD = "#15161c"
CARD_LINE = "#2a2c36"
TRACK = "#2e3140"
RING = "#4a4e5f"
FG = "#e6e8ef"
SUB = "#8b8fa3"
MUTED = "#3c404e"
ICON = "#d9dce6"
ACCENT = "#f2832e"
FONT = ("Segoe UI", 10)
CARD_W = 172
CARD_PAD = 12
CARD_R = 16
SPEED_PAD = 8
SPEED_MIN = 60
SPEED_MAX = 140
SPEED_SNAP = 3
CTRL_CY = 26
WAVE_H = 30
WAVE_BARS = 26
LANGUAGES = {
    "ru": {"model": "v5_6_ru", "label": "Русский", "num": "ru", "rate": 24000,
           "speakers": ["xenia", "kseniya", "baya", "aidar", "eugene"], "default": "xenia"},
    "en": {"model": "v3_en", "label": "English", "num": "en", "rate": 48000,
           "speakers": ["en_0", "en_1", "en_9", "en_13", "en_22", "en_38", "en_52", "en_77",
                        "en_101", "en_117"], "default": "en_0"},
    "de": {"model": "v3_de", "label": "Deutsch", "num": "de", "rate": 48000,
           "speakers": ["bernd_ungerer", "eva_k", "friedrich", "hokuspokus", "karlsson"], "default": "eva_k"},
    "es": {"model": "v3_es", "label": "Español", "num": "es", "rate": 48000,
           "speakers": ["es_0", "es_1", "es_2"], "default": "es_0"},
    "fr": {"model": "v3_fr", "label": "Français", "num": "fr", "rate": 48000,
           "speakers": ["fr_0", "fr_1", "fr_2", "fr_3", "fr_4", "fr_5"], "default": "fr_0"},
    "ua": {"model": "v4_ua", "label": "Українська", "num": "uk", "rate": 48000,
           "speakers": ["mykyta"], "default": "mykyta"},
}


def fmt_time(sec: float) -> str:
    s = max(0, int(sec))
    return f"{s // 60:02d}:{s % 60:02d}"


def wav_duration(path: str) -> float:
    try:
        with wave.open(path, "rb") as f:
            return f.getnframes() / float(f.getframerate())
    except Exception:
        return 0.0


def rounded_rect(canvas, x1, y1, x2, y2, r, **kw):
    pts = [x1 + r, y1, x1 + r, y1, x2 - r, y1, x2 - r, y1, x2, y1, x2, y1 + r, x2, y1 + r,
           x2, y2 - r, x2, y2 - r, x2, y2, x2 - r, y2, x2 - r, y2, x1 + r, y2, x1 + r, y2,
           x1, y2, x1, y2 - r, x1, y2 - r, x1, y1 + r, x1, y1 + r, x1, y1, x1 + r, y1]
    return canvas.create_polygon(pts, smooth=True, **kw)


def rbtn(parent, text, command, w, h=26, fill=TRACK, fg=FG, hover="#3a3e4e", bg=CARD, align="center"):
    c = tk.Canvas(parent, width=w, height=h, bg=bg, highlightthickness=0, bd=0, cursor="hand2")
    shape = rounded_rect(c, 0, 0, w - 1, h - 1, min(10, h // 2), fill=fill, outline="")
    if align == "w":
        c.create_text(10, h // 2, text=text, anchor="w", fill=fg, font=FONT)
    else:
        c.create_text(w // 2, h // 2, text=text, fill=fg, font=FONT)
    c.bind("<Enter>", lambda e: c.itemconfig(shape, fill=hover))
    c.bind("<Leave>", lambda e: c.itemconfig(shape, fill=fill))
    c.bind("<Button-1>", lambda e: command())
    return c


def make_wave_heights() -> list:
    rnd = random.Random(7)
    n = WAVE_BARS
    out = []
    for i in range(n):
        c = (i - n * 0.55) / (n * 0.22)
        env = math.exp(-c * c)
        out.append(0.12 + 0.88 * env * (0.55 + 0.45 * rnd.random()))
    return out


class ReadAloudApp:
    def __init__(self):
        self.cfg = load_config()
        self.playing = False
        self.paused = False
        self.auto_read = bool(self.cfg.get("auto_read", False))
        self._last_read_id = None
        self._finish_timer = None
        self._wave_timer = None
        self._pg = None
        self._current_wav = None
        self._queue = collections.deque()
        self._reading = False
        self._current_id = None
        self._pos = -1
        self._tray = None
        self._keyboard = None
        self._settings_win = None
        self._total_s = 0.0
        self._elapsed = 0.0
        self._last_tick = None
        self._wave_heights = make_wave_heights()
        self._gen = 0
        self._loaded = False
        self._voice_win = None
        self._lang_win = None
        self._seek_pending = None

        try:
            import pygame
            pygame.mixer.init()
            self._pg = pygame
        except Exception:
            self._pg = None

        self.root = tk.Tk()
        self.root.overrideredirect(True)
        self.root.attributes("-topmost", True)
        self.root.configure(bg=BG_KEY)
        try:
            self.root.wm_attributes("-transparentcolor", BG_KEY)
        except Exception:
            pass
        self.auto_var = tk.BooleanVar(value=self.auto_read)

        self._build_ui()
        self._center_window()
        self._register_hotkeys()
        threading.Thread(target=self._auto_worker, daemon=True).start()
        self._setup_tray()

    # ---------- UI ----------
    def _build_ui(self):
        self.canvas = tk.Canvas(self.root, bg=BG_KEY, highlightthickness=0, bd=0)
        self.canvas.pack()
        self.card = tk.Frame(self.canvas, bg=CARD)
        self.canvas.create_window(CARD_PAD, CARD_PAD, window=self.card, anchor="nw")

        head = tk.Frame(self.card, bg=CARD)
        head.pack(fill="x")
        self.status = tk.Label(head, text="Готово", bg=CARD, fg=SUB, font=FONT, anchor="w")
        self.status.pack(side="left")
        rbtn(head, "✕", self.quit, 22, 22, hover="#f38ba8").pack(side="right")
        rbtn(head, "—", self._minimize_to_tray, 22, 22).pack(side="right", padx=(0, 4))

        self.wave = tk.Canvas(self.card, width=CARD_W, height=WAVE_H, bg=CARD, highlightthickness=0, bd=0)
        self.wave.pack(fill="x", pady=(4, 0))
        self._draw_wave(self._wave_heights)

        self.ctrl = tk.Canvas(self.card, width=CARD_W, height=CTRL_CY * 2, bg=CARD,
                              highlightthickness=0, bd=0)
        self.ctrl.pack(fill="x", pady=(6, 0))
        self._ctrl_btn("play", 60, 17, self.play_toggle, accent=True)
        self._ctrl_btn("stop", 112, 13, self.stop)
        self._render_play_icon()

        trow = tk.Frame(self.card, bg=CARD)
        trow.pack(fill="x", pady=(8, 3))
        self.t_now = tk.Label(trow, text="00:00", bg=CARD, fg=FG, font=FONT)
        self.t_now.pack(side="left")
        self.t_total = tk.Label(trow, text="00:00", bg=CARD, fg=SUB, font=FONT)
        self.t_total.pack(side="right")
        self.progress = tk.Canvas(self.card, width=CARD_W, height=10, bg=CARD, highlightthickness=0,
                                  bd=0, cursor="hand2")
        self.progress.pack(fill="x")
        self.progress.bind("<Button-1>", self._progress_press)
        self.progress.bind("<B1-Motion>", self._progress_press)
        self.progress.bind("<ButtonRelease-1>", self._progress_release)
        self._draw_progress(0.0)

        self._divider(8)
        tk.Label(self.card, text="Ответ", bg=CARD, fg=FG, font=FONT, anchor="w").pack(fill="x")
        nav = tk.Frame(self.card, bg=CARD)
        nav.pack(fill="x", pady=(4, 0))
        rbtn(nav, "‹", self.prev_answer, 26, 22).pack(side="left")
        rbtn(nav, "›", self.next_answer, 26, 22).pack(side="right")
        mid = tk.Frame(nav, bg=CARD)
        mid.pack(expand=True)
        self.nav_cur = tk.Label(mid, text="0", bg=CARD, fg=ACCENT, font=FONT)
        self.nav_cur.pack(side="left")
        self.nav_tot = tk.Label(mid, text=" / 0", bg=CARD, fg=SUB, font=FONT)
        self.nav_tot.pack(side="left")

        self._divider(6)
        srow = tk.Frame(self.card, bg=CARD)
        srow.pack(fill="x", pady=(4, 0))
        tk.Label(srow, text="Скорость", bg=CARD, fg=FG, font=FONT).pack(side="left")
        self.speed_lbl = tk.Label(srow, text="", bg=CARD, fg=FG, font=FONT)
        self.speed_lbl.pack(side="right")
        self.speed_c = tk.Canvas(self.card, width=CARD_W, height=16, bg=CARD, highlightthickness=0, bd=0)
        self.speed_c.pack(fill="x", pady=(2, 0))
        self.speed_c.bind("<Button-1>", self._speed_press)
        self.speed_c.bind("<B1-Motion>", self._speed_press)
        self.speed_c.bind("<ButtonRelease-1>", self._speed_release)
        self._draw_speed()

        self.voice_c = tk.Canvas(self.card, width=CARD_W, height=28, bg=CARD, highlightthickness=0,
                                 bd=0, cursor="hand2")
        self.voice_c.pack(fill="x", pady=(8, 0))
        self.voice_c.bind("<Button-1>", self._open_voice_menu)
        self._draw_voice()

        self.gear_c = tk.Canvas(self.card, width=CARD_W, height=20, bg=CARD, highlightthickness=0,
                                bd=0, cursor="hand2")
        self.gear_c.pack(fill="x", pady=(4, 0))
        self.gear_c.bind("<Button-1>", lambda e: self._open_settings())
        self._draw_gear()

        self.root.update_idletasks()
        cw = self.card.winfo_reqwidth() + 2 * CARD_PAD
        ch = self.card.winfo_reqheight() + 2 * CARD_PAD
        self.canvas.config(width=cw, height=ch)
        shape = rounded_rect(self.canvas, 1, 1, cw - 1, ch - 1, CARD_R, fill=CARD, outline=CARD_LINE, width=1)
        self.canvas.tag_lower(shape)
        self._bind_drag_tree(self.card, self.root, extra=(self.wave,))
        self.root.bind("<Button-1>", self._on_root_click, add="+")

    def _divider(self, pady):
        tk.Frame(self.card, bg=CARD_LINE, height=1).pack(fill="x", pady=pady)

    def _ctrl_btn(self, kind, cx, r, command, accent=False):
        c = self.ctrl
        c.create_oval(cx - r, CTRL_CY - r, cx + r, CTRL_CY + r, fill=CARD,
                      outline=ACCENT if accent else RING, width=2 if accent else 1, tags=(kind,))
        if kind == "stop":
            c.create_rectangle(cx - 5, CTRL_CY - 5, cx + 5, CTRL_CY + 5, outline=ICON, width=2, tags=(kind,))
        c.tag_bind(kind, "<Button-1>", lambda e: command())
        c.tag_bind(kind, "<Enter>", lambda e: c.config(cursor="hand2"))
        c.tag_bind(kind, "<Leave>", lambda e: c.config(cursor=""))

    def _render_play_icon(self):
        c = self.ctrl
        c.delete("pico")
        cx = 60
        if self._loaded and not self.paused:
            c.create_line(cx - 3, CTRL_CY - 7, cx - 3, CTRL_CY + 7, fill=ICON, width=2, tags=("pico", "play"))
            c.create_line(cx + 3, CTRL_CY - 7, cx + 3, CTRL_CY + 7, fill=ICON, width=2, tags=("pico", "play"))
        else:
            c.create_polygon(cx - 4, CTRL_CY - 7, cx + 6, CTRL_CY, cx - 4, CTRL_CY + 7, outline=ICON,
                             fill="", width=2, joinstyle="round", tags=("pico", "play"))

    def _draw_wave(self, heights):
        c = self.wave
        c.delete("all")
        H = WAVE_H
        step = CARD_W / WAVE_BARS
        color = SUB if (self._loaded and not self.paused) else MUTED
        for i, h in enumerate(heights):
            x = step * i + step / 2
            half = max(1.5, h * (H / 2 - 2))
            c.create_line(x, H / 2 - half, x, H / 2 + half, width=2, fill=color, capstyle="round")

    def _wave_animate(self):
        self._wave_timer = None
        if not self._loaded or self.paused:
            self._draw_wave(self._wave_heights)
            return
        self._draw_wave([0.05 + h * random.uniform(0.3, 1.0) for h in self._wave_heights])
        self._wave_timer = self.root.after(110, self._wave_animate)

    def _wave_start(self):
        if self._wave_timer is None:
            self._wave_animate()

    def _draw_progress(self, frac):
        c = self.progress
        c.delete("all")
        x1, x2 = 2, CARD_W - 2
        x = x1 + (x2 - x1) * max(0.0, min(1.0, frac))
        c.create_line(x1, 5, x2, 5, width=3, fill=TRACK, capstyle="round")
        if frac > 0:
            c.create_line(x1, 5, x, 5, width=3, fill=ACCENT, capstyle="round")

    def _progress_press(self, e):
        if not self._loaded or self._total_s <= 0:
            return
        frac = min(1.0, max(0.0, (e.x - 2) / float(CARD_W - 4)))
        self._seek_pending = frac * self._total_s
        self._draw_progress(frac)
        self.t_now.config(text=fmt_time(self._seek_pending))

    def _progress_release(self, e):
        if self._seek_pending is None:
            return
        target = self._seek_pending
        self._seek_pending = None
        self._seek_to(target)

    def _draw_speed(self):
        v = self._clamp_speed(self.cfg.get("speed_ru", 100))
        c = self.speed_c
        c.delete("all")
        y = 8
        frac = (v - SPEED_MIN) / float(SPEED_MAX - SPEED_MIN)
        x = SPEED_PAD + frac * (CARD_W - 2 * SPEED_PAD)
        mid = SPEED_PAD + (100 - SPEED_MIN) / float(SPEED_MAX - SPEED_MIN) * (CARD_W - 2 * SPEED_PAD)
        c.create_line(SPEED_PAD, y, CARD_W - SPEED_PAD, y, width=3, fill=TRACK, capstyle="round")
        c.create_line(SPEED_PAD, y, x, y, width=3, fill=ACCENT, capstyle="round")
        c.create_oval(mid - 1.5, y - 1.5, mid + 1.5, y + 1.5, fill=ICON, outline="")
        c.create_oval(x - 5, y - 5, x + 5, y + 5, fill=CARD, outline=ACCENT, width=2)
        self.speed_lbl.config(text=f"{v / 100:.1f}")

    def _speed_press(self, e):
        frac = min(1.0, max(0.0, (e.x - SPEED_PAD) / float(CARD_W - 2 * SPEED_PAD)))
        v = int(round(SPEED_MIN + frac * (SPEED_MAX - SPEED_MIN)))
        if abs(v - 100) <= SPEED_SNAP:
            v = 100
        self.cfg["speed_ru"] = v
        self._draw_speed()

    def _speed_release(self, e):
        save_config(self.cfg)

    def _draw_voice(self):
        c = self.voice_c
        c.delete("all")
        H = 28
        rounded_rect(c, 1, 1, CARD_W - 1, H - 1, 8, fill=CARD, outline="#3a3e4e", width=1)
        cx, cy = 13, H // 2
        c.create_rectangle(cx - 2, cy - 5, cx + 2, cy + 1, outline=ICON, width=1)
        c.create_arc(cx - 4, cy - 1, cx + 4, cy + 6, start=180, extent=180, style="arc", outline=ICON, width=1)
        c.create_line(cx, cy + 6, cx, cy + 8, fill=ICON, width=1)
        c.create_line(cx - 3, cy + 8, cx + 3, cy + 8, fill=ICON, width=1)
        c.create_text(28, cy, text="Голос", anchor="w", fill=FG, font=FONT)
        spk = self.cfg.get("speaker", LANGUAGES[self._lang()]["default"])
        c.create_text(CARD_W - 18, cy, text=self._speaker_label(spk), anchor="e", fill=SUB, font=FONT)
        c.create_line(CARD_W - 11, cy - 4, CARD_W - 8, cy, CARD_W - 11, cy + 4, fill=ICON, width=1,
                      capstyle="round", joinstyle="round")

    def _draw_gear(self):
        c = self.gear_c
        c.delete("all")
        cx, cy = CARD_W // 2, 10
        pts = []
        for k in range(8):
            base = k * math.pi / 4
            for ang, rad in ((-0.20, 4.2), (-0.11, 6.0), (0.11, 6.0), (0.20, 4.2)):
                a = base + ang
                pts += [cx + rad * math.cos(a), cy + rad * math.sin(a)]
        c.create_polygon(pts, outline=SUB, fill="", width=1, joinstyle="round")
        c.create_oval(cx - 2, cy - 2, cx + 2, cy + 2, outline=SUB, width=1)

    def _center_window(self):
        self.root.update_idletasks()
        w = self.canvas.winfo_reqwidth()
        h = self.canvas.winfo_reqheight()
        x = (self.root.winfo_screenwidth() - w) // 2
        y = (self.root.winfo_screenheight() - h) // 2
        self.root.geometry(f"{w}x{h}+{x}+{y}")

    def _bind_drag_tree(self, w, win, extra=()):
        state = {"x": 0, "y": 0}

        def start(e):
            state["x"], state["y"] = e.x_root, e.y_root

        def move(e):
            dx = e.x_root - state["x"]
            dy = e.y_root - state["y"]
            win.geometry(f"+{win.winfo_x() + dx}+{win.winfo_y() + dy}")
            state["x"], state["y"] = e.x_root, e.y_root

        def walk(x):
            if isinstance(x, (tk.Frame, tk.Label)) or x in extra:
                x.bind("<Button-1>", start, add="+")
                x.bind("<B1-Motion>", move, add="+")
            for ch in x.winfo_children():
                walk(ch)

        walk(w)

    def _clamp_speed(self, v):
        try:
            v = int(v)
        except Exception:
            return 100
        return max(SPEED_MIN, min(SPEED_MAX, v))

    def _set_status(self, text, color=SUB):
        try:
            self.status.config(text=text, fg=color)
        except Exception:
            pass

    def _open_card(self, x, y, build):
        win = tk.Toplevel(self.root)
        win.overrideredirect(True)
        win.attributes("-topmost", True)
        win.configure(bg=BG_KEY)
        try:
            win.wm_attributes("-transparentcolor", BG_KEY)
        except Exception:
            pass
        c = tk.Canvas(win, bg=BG_KEY, highlightthickness=0, bd=0)
        c.pack()
        body = tk.Frame(c, bg=CARD)
        c.create_window(CARD_PAD, CARD_PAD, window=body, anchor="nw")
        build(body)
        win.update_idletasks()
        cw = body.winfo_reqwidth() + 2 * CARD_PAD
        ch = body.winfo_reqheight() + 2 * CARD_PAD
        c.config(width=cw, height=ch)
        shape = rounded_rect(c, 1, 1, cw - 1, ch - 1, CARD_R, fill=CARD, outline=CARD_LINE, width=1)
        c.tag_lower(shape)
        win.geometry(f"+{x}+{y}")
        self._bind_drag_tree(body, win)
        return win

    def _on_root_click(self, e):
        if str(e.widget) == str(self.voice_c):
            return
        if self._voice_win is not None:
            self._close_voice()

    def _open_voice_menu(self, e=None):
        if self._voice_win is not None:
            self._close_voice()
            return
        x = self.voice_c.winfo_rootx() - CARD_PAD
        y = self.voice_c.winfo_rooty() + self.voice_c.winfo_height() + 4 - CARD_PAD
        cur = self.cfg.get("speaker", LANGUAGES[self._lang()]["default"])
        speakers = LANGUAGES[self._lang()]["speakers"]

        def build(body):
            for key in speakers:
                on = key == cur
                rbtn(body, ("✓  " if on else "") + self._speaker_label(key), lambda k=key: self._set_speaker(k),
                     CARD_W, 26, fill=TRACK if on else CARD, fg=ACCENT if on else FG,
                     hover=TRACK, align="w").pack(fill="x", pady=1)

        self._voice_win = self._open_card(x, y, build)

    def _close_voice(self):
        try:
            if self._voice_win is not None:
                self._voice_win.destroy()
        except Exception:
            pass
        self._voice_win = None

    def _set_speaker(self, key):
        self.cfg["speaker"] = key
        save_config(self.cfg)
        self._close_voice()
        self._draw_voice()

    def _lang(self):
        lang = self.cfg.get("language", "ru")
        return lang if lang in LANGUAGES else "ru"

    def _speaker_label(self, spk):
        return spk.capitalize() if self._lang() == "ru" else spk

    def _draw_lang_btn(self):
        c = getattr(self, "_lang_btn", None)
        if c is None:
            return
        c.delete("all")
        rounded_rect(c, 0, 0, 119, 25, 8, fill=TRACK, outline="")
        c.create_text(60, 13, text=LANGUAGES[self._lang()]["label"], fill=FG, font=FONT)

    def _open_lang_menu(self):
        if self._lang_win is not None:
            self._close_lang()
            return
        b = getattr(self, "_lang_btn", None)
        if b is None:
            return
        x = b.winfo_rootx() - CARD_PAD
        y = b.winfo_rooty() + b.winfo_height() + 4 - CARD_PAD
        cur = self._lang()

        def build(body):
            for key in LANGUAGES:
                on = key == cur
                rbtn(body, ("✓  " if on else "") + LANGUAGES[key]["label"], lambda k=key: self._set_language(k),
                     150, 26, fill=TRACK if on else CARD, fg=ACCENT if on else FG,
                     hover=TRACK, align="w").pack(fill="x", pady=1)

        self._lang_win = self._open_card(x, y, build)

    def _close_lang(self):
        try:
            if self._lang_win is not None:
                self._lang_win.destroy()
        except Exception:
            pass
        self._lang_win = None

    def _set_language(self, key):
        if key not in LANGUAGES:
            return
        self.cfg["language"] = key
        self.cfg["speaker"] = LANGUAGES[key]["default"]
        save_config(self.cfg)
        self._close_lang()
        self._draw_lang_btn()
        self._draw_voice()

    def _open_settings(self):
        if self._settings_win is not None:
            try:
                self._settings_win.lift()
                return
            except Exception:
                self._settings_win = None
        x = self.root.winfo_x() + self.root.winfo_width() + 10
        y = self.root.winfo_y()

        def build(body):
            head = tk.Frame(body, bg=CARD)
            head.pack(fill="x")
            tk.Label(head, text="Настройки", bg=CARD, fg=FG, font=FONT).pack(side="left")
            rbtn(head, "✕", self._close_settings, 22, 22, hover="#f38ba8").pack(side="right")

            row = tk.Frame(body, bg=CARD)
            row.pack(fill="x", pady=(10, 8))
            tk.Label(row, text="Авто-чтение новых", bg=CARD, fg=FG, font=FONT).pack(side="left")
            self._switch = tk.Canvas(row, width=34, height=18, bg=CARD, highlightthickness=0, bd=0,
                                     cursor="hand2")
            self._switch.pack(side="right")
            self._switch.bind("<Button-1>", lambda e: self._toggle_auto_switch())
            self._draw_switch()

            row2 = tk.Frame(body, bg=CARD)
            row2.pack(fill="x", pady=(0, 8))
            tk.Label(row2, text="Язык", bg=CARD, fg=FG, font=FONT).pack(side="left")
            self._lang_btn = tk.Canvas(row2, width=120, height=26, bg=CARD, highlightthickness=0, bd=0,
                                       cursor="hand2")
            self._lang_btn.pack(side="right")
            self._lang_btn.bind("<Button-1>", lambda e: self._open_lang_menu())
            self._draw_lang_btn()

            tk.Label(body, text="Горячие клавиши", bg=CARD, fg=SUB, font=FONT).pack(anchor="w", pady=(2, 4))
            self.hk_read_var = tk.StringVar(value=self.cfg["hotkey_read"])
            self.hk_pause_var = tk.StringVar(value=self.cfg["hotkey_pause"])
            self.hk_stop_var = tk.StringVar(value=self.cfg["hotkey_stop"])
            for label, var in (("Читать", self.hk_read_var), ("Пауза", self.hk_pause_var),
                               ("Стоп", self.hk_stop_var)):
                r = tk.Frame(body, bg=CARD)
                r.pack(fill="x", pady=2)
                tk.Label(r, text=label, bg=CARD, fg=FG, font=FONT, anchor="w").pack(side="left")
                self._entry_field(r, var).pack(side="right")

            self.hk_hint = tk.Label(body, text="", bg=CARD, fg=SUB, font=FONT, justify="left", anchor="w")
            self.hk_hint.pack(fill="x", pady=(8, 0))
            self._update_hotkey_hint()

            btns = tk.Frame(body, bg=CARD)
            btns.pack(fill="x", pady=(10, 0))
            rbtn(btns, "Применить", self._apply_hotkeys, 110, 28, fill=ACCENT, fg=CARD,
                 hover="#f5a060").pack(side="left")
            rbtn(btns, "Закрыть", self._close_settings, 90, 28).pack(side="right")

        self._settings_win = self._open_card(x, y, build)

    def _close_settings(self):
        try:
            if self._settings_win is not None:
                self._settings_win.destroy()
        except Exception:
            pass
        self._settings_win = None
        self._close_lang()

    def _entry_field(self, parent, var, w=112, h=24):
        c = tk.Canvas(parent, width=w, height=h, bg=CARD, highlightthickness=0, bd=0)
        rounded_rect(c, 0, 0, w - 1, h - 1, 8, fill=TRACK, outline="")
        e = tk.Entry(c, textvariable=var, bg=TRACK, fg=FG, insertbackground=FG, relief="flat",
                     bd=0, highlightthickness=0, justify="center", font=FONT, width=10)
        c.create_window(w // 2, h // 2, window=e)
        return c

    def _draw_switch(self):
        c = self._switch
        c.delete("all")
        on = bool(self.auto_var.get())
        rounded_rect(c, 0, 0, 33, 17, 8, fill=ACCENT if on else TRACK, outline="")
        cx = 25 if on else 9
        c.create_oval(cx - 6, 3, cx + 6, 15, fill=FG, outline="")

    def _toggle_auto_switch(self):
        self.auto_var.set(not self.auto_var.get())
        self._toggle_auto()
        self._draw_switch()

    def _update_hotkey_hint(self):
        hint = getattr(self, "hk_hint", None)
        if hint is None:
            return
        try:
            hint.config(text=f"Читать:  {self.cfg['hotkey_read']}\n"
                             f"Пауза:   {self.cfg['hotkey_pause']}\n"
                             f"Стоп:    {self.cfg['hotkey_stop']}")
        except Exception:
            pass

    def _toggle_auto(self):
        self.auto_read = self.auto_var.get()
        self._last_read_id = None
        self.cfg["auto_read"] = self.auto_read
        save_config(self.cfg)

    # ---------- hotkeys ----------
    def _register_hotkeys(self):
        try:
            import keyboard
            self._keyboard = keyboard
        except Exception:
            self._keyboard = None
        self._apply_hotkey_bindings()

    def _apply_hotkey_bindings(self):
        kb = self._keyboard
        if not kb:
            return
        try:
            kb.remove_all_hotkeys()
        except Exception:
            pass

        def bind(cfg_key, action):
            hk = self.cfg.get(cfg_key)
            if not hk:
                return
            try:
                kb.add_hotkey(hk, lambda a=action: self._dispatch_hotkey(a))
            except Exception:
                pass

        bind("hotkey_read", "read")
        bind("hotkey_pause", "pause")
        bind("hotkey_stop", "stop")

    def _dispatch_hotkey(self, action):
        def run():
            if action == "read":
                self.read_now()
            elif action == "pause":
                self.pause_toggle()
            elif action == "stop":
                self.stop()

        try:
            self.root.after(0, run)
        except Exception:
            pass

    def _apply_hotkeys(self):
        if not hasattr(self, "hk_read_var"):
            return
        self.cfg["hotkey_read"] = self.hk_read_var.get().strip()
        self.cfg["hotkey_pause"] = self.hk_pause_var.get().strip()
        self.cfg["hotkey_stop"] = self.hk_stop_var.get().strip()
        save_config(self.cfg)
        self._apply_hotkey_bindings()
        self._update_hotkey_hint()

    # ---------- tray ----------
    def _setup_tray(self):
        try:
            import pystray
            from PIL import Image, ImageDraw
        except Exception:
            self._tray = None
            return
        try:
            img = Image.new("RGB", (64, 64), (30, 30, 46))
            d = ImageDraw.Draw(img)
            d.ellipse((10, 10, 54, 54), fill=(137, 180, 250))
            d.rectangle((22, 27, 29, 37), fill=(30, 30, 46))
            d.rectangle((33, 21, 40, 43), fill=(30, 30, 46))
            d.rectangle((44, 27, 51, 37), fill=(30, 30, 46))
            menu = pystray.Menu(
                pystray.MenuItem("Показать", self._tray_show, default=True),
                pystray.Menu.SEPARATOR,
                pystray.MenuItem("Читать", self._tray_read),
                pystray.MenuItem("Пауза", self._tray_pause),
                pystray.MenuItem("Стоп", self._tray_stop),
                pystray.Menu.SEPARATOR,
                pystray.MenuItem("Выход", self._tray_quit),
            )
            self._tray = pystray.Icon("open_code_read_aloud", img, "OpenCode Read Aloud", menu)
            threading.Thread(target=self._tray.run, daemon=True).start()
        except Exception:
            self._tray = None

    def _tray_show(self, icon=None, item=None):
        self.root.after(0, self._restore)

    def _tray_read(self, icon=None, item=None):
        self.root.after(0, self.read_now)

    def _tray_pause(self, icon=None, item=None):
        self.root.after(0, self.pause_toggle)

    def _tray_stop(self, icon=None, item=None):
        self.root.after(0, self.stop)

    def _tray_quit(self, icon=None, item=None):
        self.root.after(0, self.quit)

    def _minimize_to_tray(self):
        try:
            self.root.withdraw()
            if self._settings_win is not None:
                self._settings_win.withdraw()
        except Exception:
            pass

    def _restore(self):
        try:
            self.root.deiconify()
            self.root.lift()
            self.root.attributes("-topmost", True)
            if self._settings_win is not None:
                self._settings_win.deiconify()
                self._settings_win.lift()
        except Exception:
            pass

    # ---------- reading ----------
    def _update_nav_status(self, total, pos):
        if total == 0:
            self.nav_cur.config(text="0")
            self.nav_tot.config(text=" / 0")
            return
        self.nav_cur.config(text=str(pos + 1))
        self.nav_tot.config(text=f" / {total}")

    def read_now(self):
        answers = list_assistant_messages()
        if not answers:
            self._update_nav_status(0, -1)
            return
        self._pos = len(answers) - 1
        self._update_nav_status(len(answers), self._pos)
        self._jump_to(answers[self._pos][0])

    def play_toggle(self):
        if not self.playing:
            self.read_now()
        else:
            self.pause_toggle()

    def prev_answer(self):
        self._step_answer(-1)

    def next_answer(self):
        self._step_answer(1)

    def _step_answer(self, delta):
        answers = list_assistant_messages()
        if not answers:
            return
        if not (0 <= self._pos < len(answers)):
            self._pos = len(answers) - 1
        self._pos = max(0, min(len(answers) - 1, self._pos + delta))
        self._update_nav_status(len(answers), self._pos)
        self._jump_to(answers[self._pos][0])

    def _auto_read(self, mid):
        answers = list_assistant_messages()
        self._pos = -1
        for i, (m, _t) in enumerate(answers):
            if m == mid:
                self._pos = i
                break
        if self._pos < 0:
            self._pos = len(answers) - 1 if answers else -1
        self._update_nav_status(len(answers), self._pos)
        if self.paused:
            # новое сообщение пришло, пока плеер на паузе — сразу возобновляем чтение
            self._jump_to(mid)
        else:
            self._request_read(mid)

    def _request_read(self, mid):
        if mid is None:
            return
        if self._reading:
            if mid != self._current_id and mid not in self._queue:
                self._queue.append(mid)
            return
        self._start_read(mid)

    def _jump_to(self, mid):
        if mid is None:
            return
        self._queue.clear()
        self._stop_audio()
        self._start_read(mid)

    def _start_read(self, mid):
        self._gen += 1
        gen = self._gen
        self._current_id = mid
        self._reading = True
        self.playing = True
        self.paused = False
        self._loaded = False
        self._set_status("Синтез…", ACCENT)
        self._render_play_icon()
        threading.Thread(target=self._synth_worker, args=(mid, gen), daemon=True).start()

    def _synth_worker(self, mid, gen):
        final = ""
        hint = ""
        try:
            raw = assistant_text_by_id(mid) if mid else last_assistant_text()
            lang = self._lang()
            text = prepare_text(raw, lang)
            if text:
                if lang == "ru":
                    text = transliterate_latin(text)  # латиница -> кириллица, чтобы Silero всё читал
                spk = self.cfg.get("speaker", LANGUAGES[lang]["default"])
                spd = self._clamp_speed(self.cfg.get("speed_ru", 100))
                wavs = []
                for seg in split_segments(text):
                    w = synth_silero_wav(seg, speaker=spk, speed=spd, lang=lang)
                    if w:
                        wavs.append(w)
                if wavs:
                    tmp = tempfile.mkdtemp(prefix="ra-")
                    final = os.path.join(tmp, "final.wav")
                    if not concat_wavs(wavs, final):
                        final = ""
                    for w in wavs:
                        shutil.rmtree(os.path.dirname(w), ignore_errors=True)
                else:
                    hint = f"Нет звука: текст не на языке «{LANGUAGES[lang]['label']}»"
        except Exception:
            final = ""
        try:
            if final:
                self.root.after(0, lambda: self._play(final, gen))
            else:
                self.root.after(0, lambda: self._finish_hint(hint))
        except Exception:
            pass

    def _finish_hint(self, hint):
        self._finish()
        if hint and not self._queue:
            self._set_status(hint, SUB)

    def _auto_worker(self):
        last_seen_id = None
        stable = 0
        while True:
            try:
                if not self.auto_read:
                    time.sleep(1.0)
                    last_seen_id = None
                    stable = 0
                    continue
                mid, _text, completed = last_assistant_message_full()
                if mid and completed:
                    if mid == last_seen_id:
                        stable += 1
                    else:
                        last_seen_id = mid
                        stable = 1
                    # ответ готов и не менялся 2 опроса (~3 с) — читаем
                    if stable >= 2 and mid != self._last_read_id:
                        self._last_read_id = mid
                        self.root.after(0, lambda m=mid: self._auto_read(m))
                else:
                    last_seen_id = None
                    stable = 0
            except Exception:
                pass
            time.sleep(1.5)

    def _play(self, wav, gen=None):
        if gen is not None and gen != self._gen:
            if wav:
                shutil.rmtree(os.path.dirname(wav), ignore_errors=True)
            return
        if not self.playing or not wav:
            self._finish()
            return
        self._current_wav = wav
        self._total_s = wav_duration(wav)
        self._elapsed = 0.0
        self._last_tick = None
        if self._pg:
            try:
                self._pg.mixer.music.load(wav)
                self._pg.mixer.music.play()
            except Exception:
                self._finish()
                return
        else:
            try:
                import winsound
                winsound.PlaySound(wav, winsound.SND_FILENAME | winsound.SND_ASYNC)
            except Exception:
                self._finish()
                return
        self._loaded = True
        self._set_status("Чтение…", ACCENT)
        self._update_progress()
        self._render_play_icon()
        self._poll_playback()
        self._wave_start()

    def _update_progress(self):
        now = time.monotonic()
        if self._last_tick is not None and not self.paused:
            self._elapsed += now - self._last_tick
        self._last_tick = now
        total = self._total_s or 0.0
        if total > 0:
            self._elapsed = min(self._elapsed, total)
        frac = self._elapsed / total if total > 0 else 0.0
        self._draw_progress(frac)
        self.t_now.config(text=fmt_time(self._elapsed))
        self.t_total.config(text=fmt_time(total))

    def _poll_playback(self):
        if not self.playing or self.paused:
            return
        if self._pg:
            try:
                if not self._pg.mixer.music.get_busy():
                    self._finish()
                    return
            except Exception:
                self._finish()
                return
        self._update_progress()
        self._finish_timer = self.root.after(200, self._poll_playback)

    def pause_toggle(self):
        if not self.playing or not self._loaded:
            return
        if not self._pg:
            self._set_status("Пауза недоступна без pygame", "#f38ba8")
            return
        try:
            if self.paused:
                self._pg.mixer.music.unpause()
                self.paused = False
                self._last_tick = None
                self._set_status("Чтение…", ACCENT)
                self._render_play_icon()
                self._poll_playback()
                self._wave_start()
            else:
                self._update_progress()
                self._pg.mixer.music.pause()
                self.paused = True
                self._set_status("Пауза", SUB)
                self._render_play_icon()
                self._draw_wave(self._wave_heights)
        except Exception:
            pass

    def _seek_to(self, sec):
        src = self._current_wav
        if not src or not self._pg or not self._loaded:
            return
        try:
            sec = max(0.0, min(sec, self._total_s - 0.05))
            with wave.open(src, "rb") as r:
                nch, sw, rate = r.getnchannels(), r.getsampwidth(), r.getframerate()
                start = int(sec * rate)
                r.setpos(start)
                frames = r.readframes(r.getnframes() - start)
            out = os.path.join(os.path.dirname(src), f"seek-{time.monotonic_ns()}.wav")
            with wave.open(out, "wb") as w:
                w.setnchannels(nch)
                w.setsampwidth(sw)
                w.setframerate(rate)
                w.writeframes(frames)
            self._pg.mixer.music.load(out)
            self._pg.mixer.music.play()
            if self.paused:
                self._pg.mixer.music.pause()
        except Exception:
            return
        self._elapsed = sec
        self._last_tick = None
        self._update_progress()

    def _stop_audio(self):
        self._gen += 1
        if self._pg:
            try:
                self._pg.mixer.music.stop()
            except Exception:
                pass
        else:
            try:
                import winsound
                winsound.PlaySound(None, winsound.SND_PURGE)
            except Exception:
                pass
        self._reset_playback()

    def _reset_playback(self):
        self.playing = False
        self.paused = False
        self._loaded = False
        self._reading = False
        if self._finish_timer is not None:
            try:
                self.root.after_cancel(self._finish_timer)
            except Exception:
                pass
            self._finish_timer = None
        if self._wave_timer is not None:
            try:
                self.root.after_cancel(self._wave_timer)
            except Exception:
                pass
            self._wave_timer = None
        self._draw_wave(self._wave_heights)
        self._render_play_icon()
        self._elapsed = 0.0
        self._last_tick = None
        self._draw_progress(0.0)
        self.t_now.config(text="00:00")
        self.t_total.config(text="00:00")
        if self._current_wav:
            shutil.rmtree(os.path.dirname(self._current_wav), ignore_errors=True)
            self._current_wav = None

    def _finish(self):
        self._reset_playback()
        if self._queue:
            nxt = self._queue.popleft()
            self.root.after(0, lambda m=nxt: self._start_read(m))
        else:
            self._set_status("Готово", SUB)

    def stop(self):
        self._queue.clear()
        if not self.playing:
            return
        self._stop_audio()
        self._set_status("Готово", SUB)

    def quit(self):
        self.stop()
        try:
            if self._keyboard:
                self._keyboard.unhook_all()
        except Exception:
            pass
        try:
            if self._tray:
                self._tray.stop()
        except Exception:
            pass
        try:
            self.root.destroy()
        except Exception:
            pass
        sys.exit(0)

    def run(self):
        self.root.mainloop()


_mutex_handle = None


def _single_instance() -> bool:
    global _mutex_handle
    try:
        import ctypes
        _mutex_handle = ctypes.windll.kernel32.CreateMutexW(None, False, "OpenCodeReadAloudApp")
        return ctypes.windll.kernel32.GetLastError() != 183  # 183 = ERROR_ALREADY_EXISTS
    except Exception:
        return True


if __name__ == "__main__":
    if not _single_instance():
        sys.exit(0)  # уже запущено — не открываем второй экземпляр
    try:
        ReadAloudApp().run()
    except Exception:
        try:
            import traceback
            with open(ERROR_LOG, "w", encoding="utf-8") as f:
                f.write(traceback.format_exc())
        except Exception:
            pass
        sys.exit(1)
