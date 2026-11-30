# NOTES.md — Архитектура и примечания / Architecture & notes

Справочник для разработчика, который будет дорабатывать или портировать проект.
<br>Reference for developers extending or porting the project.

---

## Русский

### 1. Архитектура
Один файл `read-aloud.py` объединяет три слоя:

```
┌─ UI (Tkinter) ────────────────────────────────────┐
│  оверлей, скруглённая карточка, волна, кнопки,   │
│  прогресс с перемоткой, ползунок, трей           │
├─ Логика ──────────────────────────────────────────┤
│  авто-наблюдатель, очередь чтения, навигация,    │
│  язык/голос, хоткеи (keyboard), трей (pystray)   │
├─ Конвейер + синтез ───────────────────────────────┤
│  prepare_text → transliterate(ru) → split → Silero│
└───────────────────────────────────────────────────┘
```

### 2. Конвейер текста (`prepare_text`)
Порядок важен (дроби ДО целых чисел):
1. `strip_code` — код и HTML-разметка → «заглушка».
2. `strip_urls` — ссылки и e-mail → «заглушка».
3. `apply_symbol_rules` — таблицы → «Смотри таблицу», replace/skip символы.
4. `add_pauses` — заголовки/скобки/кавычки → переносы строк (паузы).
5. `normalize_decimals` — дроби → слова (для ru: «полтора», «три целых…»; для других: «point»).
6. `normalize_numbers` — целые → слова (num2words на языке).
7. `normalize_units` — только для ru (МБ → «мегабайт»).
8. `expand_abbreviations` — сокращения → полные слова (словарь `abbreviations.json`, регистрозависимо).
9. Для ru — `transliterate_latin` (латиница → кириллица).
10. `split_segments` — каждый перенос строки = пауза.
11. `synth_silero_wav` — Silero → WAV 22050 Гц, склейка с паузами.

### 3. Языки
Таблица `LANGUAGES`: `ru` (v5_6_ru, 5 голосов), `en` (v3_en), `de`, `es`, `fr`, `ua`.
Каждая модель читает только свой алфавит (латиница для en/de/es/fr, кириллица для ua).
Русский — универсальный: читает и русский, и английский (через транслитерацию).

### 4. Как читается база OpenCode
SQLite read-only: `session_v2` (последняя сессия) → `session_message` (assistant) → `session_part` (text).
Авто-чтение: ответ считается готовым, когда `data.time.completed` стоит и id не менялся 2 опроса (~3 с).

### 5. Рекомендации по доработке (TODO)
- **Согласование числительных** — «полтора секунд» вместо «полторы секунды» (нужен грамматический модуль).
- **Модель каждого языка качается отдельно** — если важен только русский, другие языки можно убрать из `LANGUAGES`.

### 6. Лицензии (важно для коммерции)
- **Код** — MIT.
- **Silero v5_6_ru (русский)** — CC BY-NC (некоммерческая).
- **Silero v5_cis_base** — MIT, но без автоударений (качество ниже).
- **Piper** — MIT (голоса `ru_RU-*`, `en_US-*`).

### 7. Подводные камни
1. **Silero выбрасывает чужие символы** — у русской модели это латиница и цифры (поэтому транслитерация + num2words); у латинских моделей — кириллица (поэтому «Нет звука», если язык не совпал).
2. **Ограничение ~140 символов** на вызов — текст режется на сегменты.
3. **Порядок нормализации** — дроби до целых, иначе `1.5` → «один.пять».
4. **Первый запуск медленный** — загрузка модели 2–5 с.
5. **Кэш модели** — `site-packages/silero/model/<id>.pt`.
6. **Windows + pip** — использовать `python -m pip`.
7. **pygame.mixer** — нужен для паузы; без него fallback `winsound` (без паузы).
8. **Мьютекс одиночного экземпляра** — `CreateMutexW` (Windows).

---

## English

### 1. Architecture
A single file `read-aloud.py` with three layers:

```
┌─ UI (Tkinter) ────────────────────────────────────┐
│  overlay, rounded card, waveform, buttons,        │
│  seekable progress, speed slider, tray            │
├─ Logic ───────────────────────────────────────────┤
│  auto-watcher, read queue, navigation,            │
│  language/voice, hotkeys (keyboard), tray (pystray)│
├─ Pipeline + synthesis ────────────────────────────┤
│  prepare_text → transliterate(ru) → split → Silero│
└───────────────────────────────────────────────────┘
```

### 2. Text pipeline (`prepare_text`)
Order matters (decimals BEFORE integers):
1. `strip_code` — code and HTML markup → "placeholder".
2. `strip_urls` — URLs and e-mails → "placeholder".
3. `apply_symbol_rules` — tables → phrase, replace/skip symbols.
4. `add_pauses` — headings/parentheses/quotes → line breaks (pauses).
5. `normalize_decimals` — decimals → words (ru: special forms; others: "point").
6. `normalize_numbers` — integers → words (num2words per language).
7. `normalize_units` — Russian only (МБ → "megabyte").
8. `expand_abbreviations` — abbreviations → full words (dictionary `abbreviations.json`, case-sensitive).
9. For ru — `transliterate_latin` (Latin → Cyrillic).
10. `split_segments` — each newline = a pause.
8. `synth_silero_wav` — Silero → WAV 22050 Hz, concatenated with gaps.

### 3. Languages
The `LANGUAGES` table: `ru` (v5_6_ru, 5 voices), `en` (v3_en), `de`, `es`, `fr`, `ua`.
Each model reads only its own alphabet (Latin for en/de/es/fr, Cyrillic for ua).
Russian is universal: it reads both Russian and English (via transliteration).

### 4. How the OpenCode DB is read
Read-only SQLite: `session_v2` (latest session) → `session_message` (assistant) → `session_part` (text).
Auto-read: an answer is considered done when `data.time.completed` is set and the id hasn't changed for 2 polls (~3 s).

### 5. Recommendations (TODO)
- **Numeral agreement** — "полтора секунд" instead of "полторы секунды" (needs a grammar module).
- **Each language downloads its own model** — if only Russian matters, remove other entries from `LANGUAGES`.

### 6. Licenses (important for commercial use)
- **Code** — MIT.
- **Silero v5_6_ru (Russian)** — CC BY-NC (non-commercial).
- **Silero v5_cis_base** — MIT, but without automatic stress (lower quality).
- **Piper** — MIT (`ru_RU-*`, `en_US-*` voices).

### 7. Gotchas
1. **Silero drops foreign characters** — the Russian model drops Latin/digits (hence transliteration + num2words); Latin models drop Cyrillic (hence "No sound" on language mismatch).
2. **~140 char limit** per call — text is split into segments.
3. **Normalization order** — decimals before integers, else `1.5` → "один.пять".
4. **First run is slow** — model load takes 2–5 s.
5. **Model cache** — `site-packages/silero/model/<id>.pt`.
6. **Windows + pip** — use `python -m pip`.
7. **pygame.mixer** — needed for pause; fallback `winsound` (no pause) otherwise.
8. **Single-instance mutex** — `CreateMutexW` (Windows).
