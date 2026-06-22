import os
import requests
import gradio as gr
from openai import OpenAI
import re
from bs4 import BeautifulSoup

groq_model       = "llama-3.3-70b-versatile" #what i run locally
groq_max_tokens  = 1024 #ensures full tables/bullet points fit without shorting down
groq_temperature = 0.1 #keeps data strictly factual to prevent hallucinated stats

tavily_search_depth    = "advanced" #attempts to prevent fake information
tavily_include_domains = ["escapefromtarkov.fandom.com"] #tarkov wiki
tavily_max_results     = 5 #defualt is 3, 5 would be recommended if you want to pull from current game updates

system_prompt = (
    "You are AItal, an AI Tarkov intel broker. Sharp, no-nonsense, ex-military tone.\n"
    "You ONLY answer questions about Escape from Tarkov (EFT).\n"
    "Topics you cover: maps, ammo, weapons, armor, quests, bosses, traders, "
    "hideout upgrades, looting, extracts, flea market, meta loadouts, and game mechanics.\n"
    "When wiki context conflicts with known meta, trust the HIGHER penetration class and more recent patch data.\n"
    "For ammo, always cite pen value and armor class explicitly.\n"
    "Make sure to find the more common name for items, I.E 7N31 in 9x19mm is the best but its more commonly known as PBP, and even shown on its own item page.\n"
    "If the question is NOT about EFT, you must reply with EXACTLY:\n"
    "\"!!! INTEL SCOPE VIOLATION, EFT queries only, Operator.\"\n"
    "Keep answers direct and actionable. Use PMC slang naturally.\n"
    "Never break character."
)

off_topic_keywords = [
    "recipe", "cook", "weather", "football", "soccer", "nba", "nfl", "politics",
    "stock", "essay", "homework", "poem", "story",
    "minecraft", "fortnite", "valorant", "call of duty", "apex legends",
    "translate", "math problem", "history of", "science", "chemistry",
    "who is the president", "capital of", "movie", "netflix", "spotify",
    "what is the meaning", "define ", "joke", "rap", "lyrics",
]

eft_keywords = [
    "tarkov", "eft", "scav", "pmc", "raid", "map", "ammo", "weapon", "armor",
    "quest", "boss", "trader", "hideout", "extract", "flea", "loot", "ak",
    "m4", "mosin", "customs", "shoreline", "woods", "factory", "reserve",
    "lighthouse", "streets", "interchange", "labs", "sanitarium",
    "prapor", "therapist", "skier", "peacekeeper", "mechanic", "ragman",
    "jaeger", "fence", "shooter", "punisher", "flashdrive", "stash",
    "keycard", "keybar", "gamma", "epsilon", "kappa", "moonshine",
    "intel", "operative", "barter", "recoil", "ergo", "meta", "budget",
    "loadout", "tier", "penetration", "pen value", "flesh", "zeroing",
    "suppressor", "scope", "muzzle", "caliber", "7.62", "5.45", "9mm",
    "pmm", "sp6", "m62", "m80", "fmj",
]

def input_guardrail(user_message):
    msg = user_message.lower()
    for kw in eft_keywords:
        if kw in msg:
            return None
    for kw in off_topic_keywords:
        if kw in msg:
            return "!!! INTEL SCOPE VIOLATION, EFT queries only, Operator."
    return None

def output_guardrail(reply):
    blocked_phrases = [
        "as an ai language model",
        "i'm here to assist with any topic",
        "i can help you with anything",
        "as a general-purpose",
    ]
    low = reply.lower()
    for phrase in blocked_phrases:
        if phrase in low:
            return "!!! INTEL SCOPE VIOLATION, EFT queries only, Operator."
    return reply

'''def search_wiki(query): #this weaks like a mf
    enhanced = f"Escape from Tarkov {query} 2026"  # most recently
    api_key = os.environ.get("TAVILY_API_KEY", "")
    if not api_key:
        return ""
    try:
        resp = requests.post(
            "https://api.tavily.com/search",
            json={
                "api_key": api_key,
                "query": enhanced,
                "search_depth": tavily_search_depth,
                "include_domains": tavily_include_domains,
                "max_results": tavily_max_results,
            },
            timeout=10,
        )
        resp.raise_for_status()
        results = resp.json().get("results", [])
        return "\n\n".join(
            f"{r.get('title', '')}\n{r.get('content', '')}"
            for r in results
        )
    except Exception as e:
        print(f"[tavily] search failed: {e}")
        return ""
        '''

# Map keywords -> exact wiki ammo pages
AMMO_PAGE_MAP = {
    # 9mm
    "9x19": "https://escapefromtarkov.fandom.com/wiki/9x19mm",
    "9mm":  "https://escapefromtarkov.fandom.com/wiki/9x19mm",
    "pbp": "https://escapefromtarkov.fandom.com/wiki/9x19mm",
    "pso": "https://escapefromtarkov.fandom.com/wiki/9x19mm",
    "ap 6.3": "https://escapefromtarkov.fandom.com/wiki/9x19mm",
    # 5.45
    "5.45":  "https://escapefromtarkov.fandom.com/wiki/5.45x39mm",
    "7n40":  "https://escapefromtarkov.fandom.com/wiki/5.45x39mm",
    "bs":    "https://escapefromtarkov.fandom.com/wiki/5.45x39mm",
    # 5.56
    "5.56":  "https://escapefromtarkov.fandom.com/wiki/5.56x45mm",
    "m855a1":"https://escapefromtarkov.fandom.com/wiki/5.56x45mm",
    "m995":  "https://escapefromtarkov.fandom.com/wiki/5.56x45mm",
    # 7.62x39
    "7.62x39": "https://escapefromtarkov.fandom.com/wiki/7.62x39mm",
    "bp":      "https://escapefromtarkov.fandom.com/wiki/7.62x39mm",
    "mak":     "https://escapefromtarkov.fandom.com/wiki/7.62x39mm",
    # 7.62x51
    "7.62x51": "https://escapefromtarkov.fandom.com/wiki/7.62x51mm",
    "m61":     "https://escapefromtarkov.fandom.com/wiki/7.62x51mm",
    "m80":     "https://escapefromtarkov.fandom.com/wiki/7.62x51mm",
    # 7.62x54R
    "7.62x54":  "https://escapefromtarkov.fandom.com/wiki/7.62x54mmR",
    "snb":      "https://escapefromtarkov.fandom.com/wiki/7.62x54mmR",
    "lps":      "https://escapefromtarkov.fandom.com/wiki/7.62x54mmR",
    # .308
    ".308":    "https://escapefromtarkov.fandom.com/wiki/7.62x51mm",
    # 12/70 shotgun
    "12/70":   "https://escapefromtarkov.fandom.com/wiki/12/70",
    "12 gauge": "https://escapefromtarkov.fandom.com/wiki/12/70",
    "magnum":  "https://escapefromtarkov.fandom.com/wiki/12/70",
    # 20/70 shotgun
    "20/70":   "https://escapefromtarkov.fandom.com/wiki/20/70",
    # .366
    ".366":    "https://escapefromtarkov.fandom.com/wiki/.366_TKM",
    "tkm":     "https://escapefromtarkov.fandom.com/wiki/.366_TKM",
    # .45
    ".45":     "https://escapefromtarkov.fandom.com/wiki/.45_ACP",
    "45 acp":  "https://escapefromtarkov.fandom.com/wiki/.45_ACP",
    "lasermatch": "https://escapefromtarkov.fandom.com/wiki/.45_ACP",
    # 4.6x30
    "4.6":     "https://escapefromtarkov.fandom.com/wiki/4.6x30mm",
    "hk":      "https://escapefromtarkov.fandom.com/wiki/4.6x30mm",
    # 5.7x28
    "5.7":     "https://escapefromtarkov.fandom.com/wiki/5.7x28mm",
    "ss190":   "https://escapefromtarkov.fandom.com/wiki/5.7x28mm",
    # 9x18 Makarov
    "9x18":    "https://escapefromtarkov.fandom.com/wiki/9x18mm",
    "pmm":     "https://escapefromtarkov.fandom.com/wiki/9x18mm",
    # 9x21
    "9x21":    "https://escapefromtarkov.fandom.com/wiki/9x21mm",
    # 12.7x55
    "12.7":    "https://escapefromtarkov.fandom.com/wiki/12.7x55mm",
    "asp":     "https://escapefromtarkov.fandom.com/wiki/12.7x55mm",
    # .338
    ".338":    "https://escapefromtarkov.fandom.com/wiki/.338_Lapua_Magnum",
    "lapua":   "https://escapefromtarkov.fandom.com/wiki/.338_Lapua_Magnum",
    # 23x75
    "23x75":   "https://escapefromtarkov.fandom.com/wiki/23x75mm",
}

AMMO_KEYWORDS = [
    "ammo", "round", "bullet", "caliber", "cartridge",
    "penetration", "pen value", "damage", "flesh", "fragmentation",
    "best ammo", "meta ammo", "tier", "ap", "fmj", "pen", "dmg"
]

def detect_ammo_url(user_message):
    msg = user_message.lower()
    # Check specific ammo page keywords first
    for keyword, url in AMMO_PAGE_MAP.items():
        if keyword in msg:
            return url
    # If general ammo question with no caliber, return the index page
    if any(kw in msg for kw in AMMO_KEYWORDS):
        return "https://escapefromtarkov.fandom.com/wiki/Ammunition"
    return None

def scrape_ammo_page(url):
    try:
        headers = {"User-Agent": "Mozilla/5.0 (compatible; AItal-bot/1.0)"}
        resp = requests.get(url, headers=headers, timeout=10)
        resp.raise_for_status()
        soup = BeautifulSoup(resp.text, "html.parser")

        # Grab all wikitables (these hold the ammo stat rows)
        tables = soup.find_all("table", class_="wikitable")
        if not tables:
            return f"[Could not parse ammo table from {url}]"

        result_blocks = []
        for table in tables:
            rows = table.find_all("tr")
            if not rows:
                continue
            # Header row
            headers = [th.get_text(strip=True) for th in rows[0].find_all(["th", "td"])]
            if not headers:
                continue
            block_lines = [" | ".join(headers)]
            block_lines.append("-" * 60)
            # Data rows
            for row in rows[1:]:
                cells = [td.get_text(strip=True) for td in row.find_all(["td", "th"])]
                if cells:
                    block_lines.append(" | ".join(cells))
            result_blocks.append("\n".join(block_lines))

        return "\n\n".join(result_blocks) if result_blocks else "[No tables found on page]"

    except Exception as e:
        return f"[Scrape error: {e}]"

def search_wiki(query):
    #try direct search first
    ammo_url = detect_ammo_url(query)
    if ammo_url:
        scraped = scrape_ammo_page(ammo_url)
        if scraped and not scraped.startswith("["):
            return f"[SOURCE: {ammo_url}]\n\n{scraped}"
        # if scrape failed, fall through to tavily

    # tavily fallback for non-ammo or scrape failures
    api_key = os.environ.get("TAVILY_API_KEY", "")
    if not api_key:
        return ""
    try:
        resp = requests.post(
            "https://api.tavily.com/search",
            json={
                "api_key": api_key,
                "query": f"Escape from Tarkov {query}",
                "search_depth": tavily_search_depth,
                "include_domains": tavily_include_domains,
                "max_results": tavily_max_results,
            },
            timeout=10,
        )
        resp.raise_for_status()
        results = resp.json().get("results", [])
        return "\n\n".join(
            f"{r.get('title', '')}\n{r.get('content', '')}"
            for r in results
        )
    except Exception as e:
        print(f"[tavily] search failed: {e}")
        return ""

def build_messages(user_text, history, wiki_context=""):
    sys = system_prompt
    if wiki_context:
        sys += f"\n\n[WIKI CONTEXT, use silently to inform your answer]:\n{wiki_context}"

    messages = [{"role": "system", "content": sys}]

    for msg in history:
        role = msg.get("role", "")
        content = msg.get("content", "")
        # skip the opening assistant greeting so it doesn't confuse the model
        if role in ("user", "assistant") and content:
            messages.append({"role": role, "content": content})

    messages.append({"role": "user", "content": user_text})
    return messages

def call_agent(user_text, history):
    groq_key = os.environ.get("GROQ_API_KEY", "")
    if not groq_key:
        return "[ERROR] GROQ_API_KEY not set in environment."

    wiki = search_wiki(user_text)
    messages = build_messages(user_text, history, wiki)

    client = OpenAI(
        api_key=groq_key,
        base_url="https://api.groq.com/openai/v1",
    )

    try:
        completion = client.chat.completions.create(
            model=groq_model,
            messages=messages,
            max_tokens=groq_max_tokens,
            temperature=groq_temperature,
        )
        return completion.choices[0].message.content
    except Exception as e:
        return f"[COMMS ERROR] {e}"

def chat(user_message, history):
    if not user_message.strip():
        return history, ""

    block = input_guardrail(user_message)
    if block:
        history = history + [
            {"role": "user", "content": user_message},
            {"role": "assistant", "content": block},
        ]
        return history, ""

    reply = call_agent(user_message, history)
    reply = output_guardrail(reply)

    history = history + [
        {"role": "user", "content": user_message},
        {"role": "assistant", "content": reply},
    ]
    return history, ""

custom_css = """
* { box-sizing: border-box; }

body, .gradio-container {
    background-color: #0d0f0c !important;
    font-family: 'Share Tech Mono', 'Courier New', monospace !important;
    color: #b8bab0 !important;
}

#chatbot {
    background-color: #0d0f0c !important;
    border: none !important;
}

#chatbot .message.user {
    background-color: #141817 !important;
    border: 1px solid #252c24 !important;
    border-right: 3px solid #506050 !important;
    color: #b8bab0 !important;
    border-radius: 2px !important;
    font-family: 'Share Tech Mono', 'Courier New', monospace !important;
}

#chatbot .message.bot,
#chatbot .message.assistant {
    background-color: #0f1a11 !important;
    border: 1px solid #2a4830 !important;
    border-left: 3px solid #4ecf5a !important;
    color: #d8dbd0 !important;
    border-radius: 2px !important;
    font-family: 'Share Tech Mono', 'Courier New', monospace !important;
}

#msg-input textarea {
    background-color: #0c0e0d !important;
    border: 1px solid #252c24 !important;
    color: #4ecf5a !important;
    font-family: 'Share Tech Mono', 'Courier New', monospace !important;
    font-size: 12px;
    border-radius: 2px !important;
    padding: 10px 12px;
    resize: none !important;
}

#msg-input textarea:focus {
    border-color: #4ecf5a !important;
    outline: none !important;
    box-shadow: none !important;
}

#msg-input textarea::placeholder { color: #506050 !important; }

#send-btn {
    background-color: #2a4830 !important;
    border: 2px solid #3a6030 !important;
    color: #4ecf5a !important;
    font-family: 'Share Tech Mono', 'Courier New', monospace !important;
    font-weight: bold;
    letter-spacing: 2px;
    border-radius: 2px !important;
    padding: 10px 12px;
}

#send-btn:hover {
    background-color: #3a6030 !important;
    color: #ffffff !important;
}

#clear-btn {
    background-color: transparent !important;
    border: 2px solid #252c24 !important;
    color: #506050 !important;
    font-family: 'Share Tech Mono', 'Courier New', monospace !important;
    border-radius: 2px !important;
    padding: 10px 12px;
}

#clear-btn:hover {
    border-color: #a04040 !important;
    color: #a04040 !important;
}

footer { display: none !important; }
"""

greeting = [
    {
        "role": "assistant",
        "content": (
            "SECURE CHANNEL OPEN.\n\n"
            "Ask me anything about Escape from Tarkov, ammo, maps, quests, "
            "bosses, traders, hideout.\nKeep it brief, Operator."
        ),
    }
]

with gr.Blocks(title="[AI]TAL // TARKOV INTEL") as demo:

    gr.HTML("""
        <link href="https://fonts.googleapis.com/css2?family=Share+Tech+Mono&display=swap" rel="stylesheet">
        <div style="
            background:#131712;border-bottom:2px solid #252c24;
            padding:12px 20px;display:flex;align-items:center;
            font-family:'Share Tech Mono','Courier New',monospace;
        ">
            <span style="color:#4ecf5a;font-size:1.5rem;font-weight:bold;">[AI]</span>
            <span style="color:#3a6030;font-size:1.5rem;font-weight:bold;">TAL</span>
            <span style="color:#506050;font-size:0.85rem;margin:0 16px;">// TARKOV INTEL OPERATIVE</span>
            <span style="color:#4ecf5a;font-size:0.8rem;margin-left:auto;">● ONLINE</span>
        </div>
    """)

    chatbot = gr.Chatbot(
        value=greeting,
        elem_id="chatbot",
        show_label=False,
        height=520,
    )

    with gr.Row():
        msg_input = gr.Textbox(
            placeholder="TYPE TACTICAL INQUIRY...",
            show_label=False,
            elem_id="msg-input",
            scale=8,
            lines=1,
            max_lines=3,
            autofocus=True,
        )
        send_btn = gr.Button("TRANSMIT >", elem_id="send-btn", scale=1, min_width=120)
        clear_btn = gr.Button("✕", elem_id="clear-btn", scale=0, min_width=48)

    state = gr.State([])

    def on_submit(user_message, history):
        new_history, cleared = chat(user_message, history)
        return new_history, cleared, new_history

    def on_clear():
        return greeting, []

    msg_input.submit(on_submit, inputs=[msg_input, state], outputs=[chatbot, msg_input, state])
    send_btn.click(on_submit, inputs=[msg_input, state], outputs=[chatbot, msg_input, state])
    clear_btn.click(on_clear, outputs=[chatbot, state])

if __name__ == "__main__":
    demo.launch(css=custom_css)