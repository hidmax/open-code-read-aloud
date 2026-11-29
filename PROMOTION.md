# Продвижение проекта / Project promotion

Как проект настроен для обнаружения на GitHub и что ещё стоит сделать.
<br>How the project is set up for GitHub discovery and what to do next.

---

## Русский

### 1. Topics (уже установлены на репозитории)
Выбраны только точные метки, без «спамных» общих:

| Topic | Почему |
|---|---|
| `text-to-speech`, `tts`, `speech-synthesis` | суть проекта — озвучка |
| `silero` | движок синтеза |
| `offline`, `local-first` | ключевое отличие — без облаков |
| `russian`, `english`, `multilingual` | языки |
| `opencode` | приложение, с которым работает |
| `pytorch` | техстек (Silero работает на torch) |
| `accessibility` | сценарий — читать ответы вслух |
| `ai-agents`, `agentic`, `automation`, `headless` | ключевое отличие — установка и управление агентом, без кнопок и меню |

### 2. Description (установлено)
> Offline TTS for OpenCode answers — local Silero voices, agent-driven, privacy-first · Офлайн-озвучка ответов OpenCode на локальных моделях Silero

Одна строка: **что делает + для кого + ключевое отличие** (офлайн, локальные модели, управление агентом).

### 3. README — что уже есть, что добавить
✅ Уже сделано: скриншоты, быстрый старт (`pip install -r requirements.txt`), установка, лицензия, блок «История создания», двуязычность (RU/EN).

⚠️ Стоит добавить для конверсии:
- **Аудио-демо** — 15–30 секунд звука (русский и английский голос), ссылка из README.
- **GIF интерфейса** — как плеер читает ответ (вместо/в дополнение к статичным скриншотам).
- **Страница примеров** — «русский технический текст», «английский», «смешанный RU/EN».

### 4. Демо
- Запишите 2 коротких аудио: русский и английский голос (можно прямо из приложения).
- Сделайте 5–10-секундный GIF: окно плеера + полоса прогресса во время чтения.
- Положите в `docs/` и вставьте ссылки в начало README.

### 5. Где продвигать
- **Reddit**: r/LocalLLaMA, r/selfhosted, r/MachineLearning — пост с демо, а не «поставьте звезду».
- **Telegram**-каналы по локальному AI / self-hosted.
- **Awesome-списки** по TTS, local AI, self-hosted tools.
- **GitHub Collections** и сообщества OpenCode (плагины/расширения).

### 6. Releases и контрибьюторы
- Публиковать **Releases** с changelog (готовые версии = проще запустить).
- Добавить **issue templates** (баг / фича) и пометить пару `good first issue`.
- Быстро отвечать на issues — это привлекает первых контрибьюторов.

### 7. Реалистичная цель
Не 1000 звёзд, а **20–50 реальных пользователей**, которые смогли запустить проект по README без помощи. Trending нельзя «купить» — он зависит от активности (stars, forks, commits, просмотры).

---

## English

### 1. Topics (already set on the repo)
Only accurate, non-spammy labels:

| Topic | Why |
|---|---|
| `text-to-speech`, `tts`, `speech-synthesis` | core purpose — speech |
| `silero` | the synthesis engine |
| `offline`, `local-first` | key differentiator — no cloud |
| `russian`, `english`, `multilingual` | languages |
| `opencode` | the app it integrates with |
| `pytorch` | tech stack (Silero runs on torch) |
| `accessibility` | use case — reading answers aloud |
| `ai-agents`, `agentic`, `automation`, `headless` | key differentiator — installed and operated by an agent, no buttons or menus |

### 2. Description (set)
> Offline TTS for OpenCode answers — local Silero voices, agent-driven, privacy-first · Офлайн-озвучка ответов OpenCode на локальных моделях Silero

One line: **what it does + who for + key differentiator** (offline, local models, agent-driven).

### 3. README — done vs. to add
✅ Done: screenshots, quick start (`pip install -r requirements.txt`), setup, license, "History" block, bilingual (RU/EN).

⚠️ Worth adding for conversion:
- **Audio demo** — 15–30 s of sound (Russian and English voices), linked from README.
- **UI GIF** — the player reading an answer (instead of/in addition to static screenshots).
- **Examples page** — "Russian technical text", "English", "mixed RU/EN".

### 4. Demo
- Record 2 short audio clips: Russian and English voices (right from the app).
- Make a 5–10 s GIF: the player window + progress bar while reading.
- Put them in `docs/` and link from the top of the README.

### 5. Where to promote
- **Reddit**: r/LocalLLaMA, r/selfhosted, r/MachineLearning — a post with a demo, not "please star".
- **Telegram** channels about local AI / self-hosted.
- **Awesome lists** for TTS, local AI, self-hosted tools.
- **GitHub Collections** and OpenCode communities (plugins/extensions).

### 6. Releases & contributors
- Publish **Releases** with a changelog (ready-made versions = easier to run).
- Add **issue templates** (bug / feature) and tag a couple of `good first issue`.
- Answer issues quickly — it attracts early contributors.

### 7. Realistic goal
Not 1000 stars, but **20–50 real users** who can run the project from the README without help. Trending can't be "bought" — it depends on activity (stars, forks, commits, views).
