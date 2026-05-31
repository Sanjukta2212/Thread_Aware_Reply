# ThreadAwareReply

Reads a full Gmail thread, figures out what questions are unanswered, and drafts a reply that covers all of them.

---

## Situation

Replying to long email threads is slow. You have to scroll back, find what was asked, make sure you didn't miss anything, then write. This project automates that.

---

## Task

Build an agent that:
- reads the full thread (not just the last message)
- finds every unanswered question
- writes a reply that addresses each one
- scores itself on how well it did

---

## Action

### How it works

```
You open a Gmail thread
        │
        ▼
 Chrome Extension
 reads the thread
        │
        ▼
 Backend API (FastAPI)
 http://localhost:8000
        │
        ▼
 LangGraph Pipeline
 ┌──────────────────────────────────────────┐
 │                                          │
 │  1. read_thread                          │
 │     Formats messages as [YOU] / [THEM]   │
 │              │                           │
 │              ▼                           │
 │  2. extract_intent                       │
 │     LLM finds unanswered questions,      │
 │     topics, urgency                      │
 │              │                           │
 │              ▼                           │
 │  3. generate_reply                       │
 │     LLM writes a reply covering          │
 │     every question                       │
 │              │                           │
 │              ▼                           │
 │  4. verify_grounding                     │
 │     LLM checks which questions were      │
 │     actually answered → grounding score  │
 │                                          │
 └──────────────────────────────────────────┘
        │
        ▼
 Draft reply shown in Gmail
 with score + Insert button
```

### Example

**Thread:**
```
Priya: Can you send the Q3 report by Thursday?
       Also is the offsite venue confirmed?

You:   Hi Priya, will get back to you shortly.
```

**Generated reply:**
```
Hi Priya,

Q3 report is attached — sending by Thursday as requested.
Offsite venue is confirmed at Marriott.

Best,
Sanjukta
```

**Score:** `PASSED · grounding 1.0` (both questions answered)

---

### Project structure

```
3-ThreadAwareReply/
├── 3.1-Schemas/
│   ├── schemas.py          # Pydantic data models
│   └── schemas.ipynb       # Walkthrough of the models
├── 3.2-Agents/
│   └── agents.ipynb        # The 4 node functions
├── 3.3-Pipeline/
│   ├── pipeline.py         # LangGraph graph (importable)
│   └── pipeline.ipynb      # End-to-end demo
├── 3.4-Evaluation/
│   └── evaluation.ipynb    # Pipeline vs baseline comparison
├── backend/
│   ├── main.py             # FastAPI server
│   └── requirements.txt
├── extension/
│   ├── manifest.json       # Chrome extension config
│   ├── content.js          # Injects button into Gmail
│   ├── popup.html/js       # Settings popup
│   └── styles.css
└── requirements.txt
```

---

## Result

A Chrome extension button in Gmail that drafts a grounded reply in ~10 seconds.

```
┌─────────────────────────────────────────────────┐
│  ThreadAwareReply        PASSED · score 1.0  ✕  │
├─────────────────────────────────────────────────┤
│  Hi Priya,                                      │
│                                                 │
│  Q3 report attached, sending Thursday.          │
│  Offsite venue confirmed at Marriott.           │
│                                                 │
│  Best, Sanjukta                                 │
├─────────────────────────────────────────────────┤
│  [ Copy ]          [ Insert into reply ]        │
└─────────────────────────────────────────────────┘
```

---

## Setup

**1. Clone and configure**
```bash
cp .env.example .env
# Add your API keys to .env
```

**2. Install dependencies**
```bash
pip install -r requirements.txt
```

**3. Start the backend**
```bash
cd backend
pip install -r requirements.txt
uvicorn main:app --reload
```

**4. Load the Chrome extension**
- Go to `chrome://extensions`
- Enable Developer mode
- Click Load unpacked → select the `extension/` folder

**5. Use it**
- Open Gmail → open any thread
- Click **Generate Reply** (bottom-left)
- Edit the draft → click **Insert into reply**

---

## Requirements

- Python 3.9+
- OpenAI API key
- LangSmith API key (optional, for tracing)
- Chrome browser
