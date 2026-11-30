# OpenCode Read Aloud

Локальная озвучка ответов **OpenCode** — читает ответы ассистента вслух на **локальных моделях Silero**, полностью офлайн, без облаков.
<br>Local text-to-speech for **OpenCode** answers — reads the assistant's replies aloud with **local Silero models**, fully offline, no cloud.

> Решение «под ключ»: локальные нейросетевые модели (Silero) вместо облачных сервисов, умная подготовка текста, авто-чтение, перемотка и компактный оверлей-плеер.
> <br>Turnkey solution: local neural models (Silero) instead of cloud services, smart text preprocessing, auto-read, seeking, and a compact overlay player.
>
> **Спроектировано для агентов ИИ** — устанавливается, настраивается и управляется командами агенту через конфиг-файлы, без кнопок и меню.
> <br>**Designed for AI agents** — installed, configured, and controlled via agent commands and config files, no buttons or menus.

| Плеер · Player | Настройки · Settings | Выбор языка · Language | Выбор голоса · Voice |
|---|---|---|---|
| ![Плеер](docs/screenshot.png) | ![Настройки](docs/settings.png) | ![Язык](docs/language.png) | ![Голос](docs/voice.png) |

---

## Русский

### Что это
Мини-приложение (перетаскиваемое окно **поверх всех окон**) + фоновый наблюдатель, который следит за базой OpenCode и **автоматически читает вслух** каждый готовый ответ. **Голос — локальная модель Silero**: ничего не уходит в интернет, синтез идёт на вашем компьютере.

### Возможности
- **Спроектировано для агентов ИИ** — установка, настройка и управление командами агенту через конфиг-файлы, без кнопок и меню.
- **Движок Silero v5** — чёткий русский голос для модели ~141 МБ.
- **Транслитерация** — английские/латинские слова читаются русским голосом (любой язык с русским акцентом).
- **Выбор языка** — Русский, English, Deutsch, Español, Français, Українська. Голоса меняются под выбранный язык автоматически.
- **Выбор голоса** — выпадающий список (у русского 5 голосов, у английского 10 и т.д.).
- **Числа, дроби, единицы** в слова: `100` → «сто», `1.5` → «полтора», `128 МБ` → «сто двадцать восемь мегабайт».
- **Сокращения в слова** — `ФЗ` → «Федеральный закон», `ПК` → «персональный компьютер» (словарь `abbreviations.json`, 100+ сокращений).
- **Без мусора** — ссылки, e-mail, код и HTML-разметка заменяются словом «заглушка».
- **Таблицы** → фраза «Смотри таблицу».
- **Паузы** — по абзацам, заголовкам, перед скобками и кавычками.
- **Авто-чтение** — читает ответ, как только он готов.
- **Очередь чтения** — новые ответы встают в очередь.
- **Навигация** — кнопки ‹ ›, при переключении ответ читается сразу.
- **Перемотка** — клик/протяжка по полосе прогресса.
- **Управление** — одна кнопка ▶ (она же ⏸) и ⏹ Стоп.
- **Скорость** — ползунок 0.6–1.4 (ресемплинг, реально меняет темп).
- **Сворачивание в трей** — кнопка «—».
- **Настройки** — авто-чтение, язык и горячие клавиши (шестерёнка).
- **Горячие клавиши** — Ctrl+Alt+R / P / S (библиотека `keyboard`).
- **Фильтр символов** — `skip-symbols.json`.
- **Защита от повторного запуска** (мьютекс).

### Для агентов ИИ
Проект рассчитан на **автоматическую установку и управление нейросетевым агентом** — без кнопок и меню:

- **Установка** — две команды: `pip install -r requirements.txt` и `python read-aloud.py`.
- **Настройка** — все параметры в конфиг-файлах (`read-aloud-config.json`, `skip-symbols.json`, `abbreviations.json`): агент просто редактирует JSON.
- **Управление** — агент отвечает, приложение само читает ответ вслух (авто-чтение). Кнопки и горячие клавиши — только бонус для человека.

### Быстрый старт
```powershell
python -m pip install -r requirements.txt
python read-aloud.py
```
Модель нужного языка скачивается при первом использовании.

### Конфигурация
`read-aloud-config.json`:
```json
{
  "speed_ru": 100,          // скорость (60–140; 100 = 1.0)
  "speaker": "xenia",       // голос текущего языка
  "language": "ru",         // язык (ru/en/de/es/fr/ua)
  "auto_read": false,
  "hotkey_read": "ctrl+alt+r",
  "hotkey_pause": "ctrl+alt+p",
  "hotkey_stop": "ctrl+alt+s"
}
```

### Документация
- [`INSTALL.md`](INSTALL.md) — пошаговая установка (RU/EN).
- [`NOTES.md`](NOTES.md) — архитектура, рекомендации, лицензии (RU/EN).
- [`TEXT-GUIDE.md`](TEXT-GUIDE.md) — как оформлять текст для качественной озвучки (RU/EN).
- [`PROMOTION.md`](PROMOTION.md) — продвижение на GitHub: topics, описание, демо, каналы.

### История создания
Всё началось вечером 28 ноября с готовых плагинов — сначала `opencode-smart-voice-notify`, затем `opencode-plugin-voice` — оба не заработали, поэтому решили писать своё решение с нуля. Для озвучки перебрали три движка:

| Движок | Итог |
|---|---|
| Piper | лёгкий (MIT), но слабый русский |
| Coqui XTTS v2 | отличный голос, но тяжёлый и некоммерческая лицензия |
| **Silero v5** | **победитель** — 141 МБ, чёткий русский, много языков, быстро на CPU |

Весь проект занял один вечер — **~5,5 часов**.

Код написан в OpenCode с помощью **DeepSeek v4 Pro** (плюс Claude Haiku 5.5). Итого **~1,07 млн токенов** и около **$7**.

### Лицензия
- **Код** — MIT (`LICENSE`).
- **Модель Silero v5** — CC BY-NC (некоммерческая), скачивается при первом запуске и не входит в репозиторий. Для коммерции используйте `v5_cis_base` (MIT) или Piper (MIT).

---

## English

### What it is
A small always-on-top overlay window + a background watcher that reads the OpenCode database and **automatically speaks each finished answer**. **The voice is a local Silero model**: nothing is sent over the network — synthesis runs on your machine.

### Features
- **Made for AI agents** — install, configure, and run via agent commands and config files, no buttons or menus.
- **Silero v5 engine** — a crisp Russian voice, ~141 MB model.
- **Transliteration** — English/Latin words are read by the Russian voice (any language with a Russian accent).
- **Language selection** — Russian, English, Deutsch, Español, Français, Українська. Voices update automatically per language.
- **Voice selection** — dropdown (5 voices for Russian, 10 for English, etc.).
- **Numbers, decimals, units** → words: `100` → "one hundred", `1.5` → "one point five", `128 MB` → "one hundred and twenty-eight megabytes".
- **Abbreviations expanded** — `ФЗ` → "Federal Law", `ПК` → "personal computer" (dictionary `abbreviations.json`, 100+ entries).
- **No noise** — URLs, e-mails, code and HTML markup are replaced with "placeholder".
- **Tables** → the phrase "See the table".
- **Pauses** — per paragraph, heading, before parentheses and quotes.
- **Auto-read** — reads an answer as soon as it is ready.
- **Read queue** — new answers are queued.
- **Navigation** — ‹ › buttons; switching answers starts reading immediately.
- **Seeking** — click/drag on the progress bar.
- **Controls** — one ▶ button (also ⏸) and ⏹ Stop.
- **Speed** — 0.6–1.4 slider (resampling, actually changes tempo).
- **Minimize to tray** — the «—» button.
- **Settings** — auto-read, language, and hotkeys (gear icon).
- **Hotkeys** — Ctrl+Alt+R / P / S (the `keyboard` library).
- **Symbol filter** — `skip-symbols.json`.
- **Single-instance guard** (mutex).

### For AI agents
The project is designed for **automatic installation and operation by an AI agent** — no buttons or menus:

- **Install** — two commands: `pip install -r requirements.txt` and `python read-aloud.py`.
- **Configure** — all settings live in config files (`read-aloud-config.json`, `skip-symbols.json`, `abbreviations.json`): the agent just edits JSON.
- **Operate** — the agent answers, the app reads the reply aloud (auto-read). Buttons and hotkeys are just a bonus for humans.

### Quick start
```powershell
python -m pip install -r requirements.txt
python read-aloud.py
```
The model for each language is downloaded on first use.

### Configuration
`read-aloud-config.json`:
```json
{
  "speed_ru": 100,
  "speaker": "xenia",
  "language": "ru",
  "auto_read": false,
  "hotkey_read": "ctrl+alt+r",
  "hotkey_pause": "ctrl+alt+p",
  "hotkey_stop": "ctrl+alt+s"
}
```

### Documentation
- [`INSTALL.md`](INSTALL.md) — step-by-step setup (RU/EN).
- [`NOTES.md`](NOTES.md) — architecture, recommendations, licenses (RU/EN).
- [`TEXT-GUIDE.md`](TEXT-GUIDE.md) — how to write text for good speech output (RU/EN).
- [`PROMOTION.md`](PROMOTION.md) — GitHub promotion: topics, description, demo, channels.

### History
It all started on the evening of November 28 with ready-made plugins — first `opencode-smart-voice-notify`, then `opencode-plugin-voice` — both failed to work, so we decided to build our own solution from scratch. For speech we tried three engines:

| Engine | Result |
|---|---|
| Piper | lightweight (MIT), but weak Russian |
| Coqui XTTS v2 | great voice, but heavy and non-commercial license |
| **Silero v5** | **winner** — 141 MB, crisp Russian, many languages, fast on CPU |

The whole project took one evening — **~5.5 hours**.

The code was written in OpenCode with **DeepSeek v4 Pro** (plus Claude Haiku 5.5). Total: **~1.07M tokens** and about **$7**.

### License
- **Code** — MIT (`LICENSE`).
- **Silero v5 model** — CC BY-NC (non-commercial), downloaded on first run, not bundled in this repo. For commercial use switch to `v5_cis_base` (MIT) or Piper (MIT).
