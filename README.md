# [AI]TAL // TARKOV INTEL OPERATIVE

> A not very good AI chatbot for Escape from Tarkov items and quests.

![Python](https://img.shields.io/badge/python-3.10+-blue)
![Gradio](https://img.shields.io/badge/gradio-4.0+-orange)
![Model](https://img.shields.io/badge/model-llama--3.3--70b-green)

---

## What is this?

**AItal** is an EFT-only AI intel broker powered by [Groq](https://groq.com/) (llama-3.3-70b) with a Gradio frontend. Ask it about ammo pen values, quests, traders, maps, bosses, loadouts — it'll try its best. Results may vary. It has a militaristic personality and will tell you to get lost if you ask it anything that isn't Tarkov-related.

It scrapes the [Escape from Tarkov wiki](https://escapefromtarkov.fandom.com/wiki/) directly for ammo tables, and falls back to [Tavily](https://tavily.com/) search for everything else.

---

## Features

- **EFT-scoped only** — strict input/output guardrails block off-topic queries
- **Wiki ammo scraping** — pulls live ammo stat tables from the fandom wiki for caliber-specific questions (9x19, 5.45, 7.62, .338, and more)
- **Tavily fallback** — web search for quests, maps, traders, and anything not covered by direct scraping
- **In-character persona** — "AItal", ex-military tone, PMC slang, stays in character
- **Gradio UI** — dark terminal-style interface with a monospace font

---

## Requirements

- Python 3.10+
- A [Groq API key](https://console.groq.com/) (free tier works)
- A [Tavily API key](https://tavily.com/) (optional — ammo scraping works without it, but quest/map queries will be weaker)

---

## Setup

**1. Clone the repo**
```bash
git clone https://github.com/YOUR_USERNAME/YOUR_REPO_NAME.git
cd YOUR_REPO_NAME
```

**2. Install dependencies**
```bash
pip install -r requirements.txt
```

**3. Set your API keys**
```bash
export GROQ_API_KEY="your_groq_key_here"
export TAVILY_API_KEY="your_tavily_key_here"   # optional
```

**4. Run it**
```bash
python app.py
```

Then open `http://localhost:7860` in your browser.

---

## Configuration

You can tweak the following variables at the top of `app.py`:

| Variable | Default | Description |
|---|---|---|
| `groq_model` | `llama-3.3-70b-versatile` | Groq model to use |
| `groq_max_tokens` | `1024` | Max tokens per response |
| `groq_temperature` | `0.1` | Low = more factual, less hallucinated |
| `tavily_search_depth` | `advanced` | Tavily search quality |
| `tavily_max_results` | `5` | Number of search results to pull |

---

## Known Limitations

- It's not very good (see project description)
- Ammo data is only as current as the wiki — if the wiki hasn't been updated post-patch, neither has AItal
- The Tavily search was originally commented out at one point because it "leaks like a mf" — your mileage may vary
- Keyword-based guardrails are pretty easy to bypass if you try
- No memory between sessions

---

## License

Do whatever you want with it. It's a Tarkov chatbot.
