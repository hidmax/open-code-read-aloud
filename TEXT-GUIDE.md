# Как оформлять текст, чтобы озвучка была качественной
# How to write text so it reads well aloud

Инструкция для того, кто пишет/редактирует текст, который потом читает приложение.
<br>Guide for anyone writing or editing text that the app will read.

> Оригинальный текст в OpenCode **не меняется** — обрабатывается только копия для синтеза.
> <br>The original text in OpenCode is **not changed** — only the copy sent to TTS is processed.

---

## Русский

| Хочу, чтобы… | Пишу так |
|---|---|
| была пауза | перенос строки / пустая строка / заголовок |
| английский термин читался внятно | латиницей; сложное имя — кириллицей |
| число читалось словами | цифрами: `128`, `1.5`, `3.14` |
| единицы читались полностью | `МБ`, `ГБ`, `сек`, `мин` |
| таблицу не читали | таблица → «Смотри таблицу» (+ главное словами) |
| скобки/цитаты с паузой | `(текст)`, `«текст»` |
| не слышать символы | не писать лишние `* # \|` и эмодзи |

1. **Английские слова** — транслитерируются автоматически («Piper» → «пипер»). Если читается не так, напишите сразу кириллицей.
2. **Числа и дроби** — `100` → «сто», `1.5` → «полтора», `3.14` → «три целых четырнадцать сотых».
3. **Единицы** — `МБ` → «мегабайт», `сек` → «секунд» (только русский язык).
4. **Таблицы** — заменяются фразой «Смотри таблицу»; важное продублируйте словами.
5. **Абзацы** — один абзац = одна мысль; короткие строки читаются естественнее.
6. **Заголовки** — `# Заголовок` читается отдельной строкой с паузой.
7. **Скобки и кавычки** — содержимое читается после паузы, сами символы убираются.
8. **Символы** — `* # _ \|` и эмодзи удаляются; `& % № + /` заменяются словами.
9. **Списки** — маркеры `-` удаляются; нумерация `1.` читается словом «один».
10. **Длина** — предложения до ~140 символов звучат естественнее.

---

## English

| I want… | I write… |
|---|---|
| a pause | a line break / blank line / heading |
| a clear English term | Latin letters; a tricky name — write it out phonetically |
| numbers spoken as words | digits: `128`, `1.5`, `3.14` |
| full units | `MB`, `GB`, `sec`, `min` |
| tables skipped | a table → "See the table" (+ repeat key facts in prose) |
| parentheses/quotes with a pause | `(text)`, `"text"` |
| no symbol noise | avoid stray `* # \|` and emoji |

1. **English words** — transliterated automatically ("Piper" → "пипер"). If it sounds wrong, write it out phonetically in your language.
2. **Numbers & decimals** — `100` → "one hundred", `1.5` → "one point five".
3. **Units** — expanded on the Russian voice (`МБ` → "megabyte").
4. **Tables** — replaced by a phrase; duplicate important facts in prose.
5. **Paragraphs** — one idea per paragraph; short lines sound more natural.
6. **Headings** — `# Heading` is read on its own line with a pause.
7. **Parentheses & quotes** — content is read after a pause; the symbols are removed.
8. **Symbols** — `* # _ \|` and emoji are removed; `& % № + /` become words.
9. **Lists** — `-` markers are dropped; `1.` numbers are read as words.
10. **Length** — sentences up to ~140 characters sound better.
