# Установка / Installation — OpenCode Read Aloud

Пошаговая инструкция для воспроизведения на любой машине Windows.
<br>Step-by-step guide to reproduce on any Windows machine.

---

## Русский

### 0. Что мы ставим
Однофайловое Python-приложение (Tkinter) с оверлей-окном, которое читает вслух последний ответ ассистента OpenCode. Работает локально, офлайн. Движок — Silero (русский + 5 других языков).

### 1. Требования
| Что | Значение |
|---|---|
| ОС | Windows 10/11 (x64) |
| Python | 3.10–3.12 |
| Процессор | с AVX2 (любой современный) |
| Видеокарта | не нужна (Silero работает на CPU) |
| ОЗУ | ~1,5 ГБ |
| Диск | ~250 МБ (torch) + ~141 МБ (русская модель) + по ~20–50 МБ на каждый доп. язык |

### 2. Получить файлы проекта
```
read-aloud.py            — основное приложение
read-aloud-config.json   — настройки (скорость, голос, язык, клавиши, авто)
skip-symbols.json        — фильтр символов и таблиц
requirements.txt         — зависимости Python
LICENSE                  — лицензия (код — MIT)
docs/screenshot.png      — скриншоты
README.md / INSTALL.md / NOTES.md / TEXT-GUIDE.md
```
Скопируйте в рабочую папку, например `C:\open-code-read-aloud\`. Пути к конфигу и базе определяются автоматически.

### 3. Установить зависимости
```powershell
python -m pip install --upgrade pip
python -m pip install -r requirements.txt        # CPU-сборка torch
# для GPU поставьте torch с индексом cu126 с сайта pytorch.org
```

### 4. Модель Silero
Скачивается **автоматически при первом использовании языка** (кэш — `site-packages/silero/model/`). Модель в репозиторий не входит.

### 5. Горячие клавиши
Библиотека `keyboard` (ставится вместе с остальным). Отдельные программы не нужны, иконок в трее не создаёт. Обычно работает без прав администратора; если хоткеи не срабатывают — запустите от имени администратора.

### 6. Пути
Определяются автоматически: конфиг — рядом со скриптом, база OpenCode — `~/.local/share/opencode/opencode.db`. Править вручную не нужно.

### 7. Запуск
```powershell
python read-aloud.py
```
Окно появится по центру экрана. Первый синтез на языке загрузит модель (~2–5 с), дальше — доли секунды.

### 8. Автозапуск и ярлык
Приложение защищено от повторного запуска (мьютекс). Ярлык на рабочий стол (без консоли, через `pythonw.exe`):
```powershell
$ws = New-Object -ComObject WScript.Shell
$lnk = $ws.CreateShortcut("$([Environment]::GetFolderPath('Desktop'))\Озвучка OpenCode.lnk")
$lnk.TargetPath = "C:\...\pythonw.exe"
$lnk.Arguments = '"C:\open-code-read-aloud\read-aloud.py"'
$lnk.Save()
```
Для автозапуска положите ярлык в `%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup\`.

### 9. Проверка
1. Запустить → окно «Готово».
2. Кнопка ▶ → голос читает ответ.
3. Шестерёнка → авто-чтение, язык, горячие клавиши.
4. Горячие клавиши работают, когда окно не в фокусе.

### 10. Диагностика
- Ничего не читается / окно не появляется — смотрите `read-aloud-error.log`.
- Модель не скачалась — проверьте `site-packages/silero/model/`.
- Хоткеи не работают — запустите от имени администратора.
- На Windows используйте `python -m pip`, а не голый `pip`.

---

## English

### 0. What you're installing
A single-file Python app (Tkinter) with an overlay window that reads aloud the latest OpenCode assistant answer. Runs locally, offline. Engine: Silero (Russian + 5 other languages).

### 1. Requirements
| Item | Value |
|---|---|
| OS | Windows 10/11 (x64) |
| Python | 3.10–3.12 |
| CPU | AVX2 (any modern CPU) |
| GPU | not required (Silero runs on CPU) |
| RAM | ~1.5 GB |
| Disk | ~250 MB (torch) + ~141 MB (Russian model) + ~20–50 MB per extra language |

### 2. Get the project files
```
read-aloud.py            — main app
read-aloud-config.json   — settings (speed, voice, language, hotkeys, auto)
skip-symbols.json        — symbol/table filter
requirements.txt         — Python dependencies
LICENSE                  — license (code — MIT)
docs/                    — screenshots
README.md / INSTALL.md / NOTES.md / TEXT-GUIDE.md
```
Copy them to a working folder, e.g. `C:\open-code-read-aloud\`. Config and database paths are auto-detected.

### 3. Install dependencies
```powershell
python -m pip install --upgrade pip
python -m pip install -r requirements.txt        # CPU torch build
# for GPU, install torch with the cu126 index from pytorch.org
```

### 4. Silero model
Downloaded **automatically on first use of each language** (cache: `site-packages/silero/model/`). The model is not bundled in this repo.

### 5. Hotkeys
Uses the `keyboard` library (installed with the rest). No extra programs, no tray icons. Usually works without admin rights; if hotkeys don't fire, run as administrator.

### 6. Paths
Auto-detected: config lives next to the script, the OpenCode database is at `~/.local/share/opencode/opencode.db`. No manual editing needed.

### 7. Run
```powershell
python read-aloud.py
```
The window appears centered. The first synthesis on a language loads its model (~2–5 s), after that it's fast.

### 8. Autostart & shortcut
The app has a single-instance guard (mutex). Desktop shortcut (no console, via `pythonw.exe`):
```powershell
$ws = New-Object -ComObject WScript.Shell
$lnk = $ws.CreateShortcut("$([Environment]::GetFolderPath('Desktop'))\OpenCode Read Aloud.lnk")
$lnk.TargetPath = "C:\...\pythonw.exe"
$lnk.Arguments = '"C:\open-code-read-aloud\read-aloud.py"'
$lnk.Save()
```
For autostart, place the shortcut in `%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup\`.

### 9. Verify
1. Run → window shows "Готово".
2. Press ▶ → the answer is spoken.
3. Gear icon → auto-read, language, hotkeys.
4. Hotkeys work even when the window is not focused.

### 10. Troubleshooting
- No sound / no window — check `read-aloud-error.log`.
- Model didn't download — check `site-packages/silero/model/`.
- Hotkeys don't work — run as administrator.
- On Windows use `python -m pip`, not bare `pip`.
