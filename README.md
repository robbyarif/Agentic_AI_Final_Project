# 🤖 FinMind × Grok/Groq — Multi-Agent Stock Debate System

A state-of-the-art multi-agent AI system for Taiwan stock market analysis built on **LangGraph**. Two legendary investment personas (**Cathie Wood** and **Michael Burry**) engage in a structured debate over real-time FinMind market data, overseen by a **Portfolio Manager** chairman who delivers the final verdict.

---

## ✨ Features

- **LangGraph StateGraph Workflow**: Visualizable, modular agent routing that handles technical analysis, contrarian feedback, supervisor reviews, and final decision synthesis.
- **Multi-Agent Persona-Driven Debate**:
  - **Cathie Wood (Technical & Momentum)**: Focuses on MA trends (5MA, 20MA), volume-price breakthroughs, and margin sentiment.
  - **Michael Burry (Contrarian & Fundamentals)**: Audits institutional flows, valuation metrics (PER/PBR), and revenue growth deceleration.
- **Supervisor/PM Arbitration**: Adjudicates the debate, audits data reliability (flagging discrepancies like flat 0% YoY revenue data or disproportionate flows), and generates the final decision report.
- **Human-in-the-Loop (HITL)**: Automatically detects deadlocks/lack of consensus and halts to prompt the user (via CLI input or a persistent Web UI modal) to render the final verdict.
- **Real-Time Taiwan Stock Data**: Integrates FinMind API to gather technicals, institutional investors, valuations, margin trading, revenue growth, and news.
- **Time-Travel Portfolio Ledger**: Simulate historical trading decisions on any historical date with a virtual 1M TWD portfolio ledger.
- **Modern Web Dashboard**: Sleek NiceGUI glassmorphism UI with live typescript/typewriter animations.

---

## 🚀 Quick Start

### 1. Install dependencies

```bash
pip install -r requirements.txt
```

### 2. Set up your API keys

```bash
cp .env.example .env
```

Then edit `.env` and fill in your API key:

- **Groq (recommended, free)**: Get a key at [console.groq.com](https://console.groq.com/). Keys start with `gsk_` — the system auto-detects Groq and uses `llama-3.3-70b-versatile`.
- **xAI Grok**: Get a key at [console.x.ai](https://console.x.ai/).
- **FinMind token** *(optional)*: Register at [finmindtrade.com](https://finmindtrade.com/) for higher API rate limits.

### 3. Run the system

**Web UI (recommended for demo):**
```bash
python gui.py
```
Then open [http://localhost:8080](http://localhost:8080) in your browser. 
*(If port `8080` is in use, modify the `port` argument in the `ui.run` call at the bottom of [gui.py](file:///home/robby/workspace/Agentic_AI_Final_Project/gui.py).)*

**CLI mode:**
```bash
python debate_system.py
```

---

## 📁 Project Structure & Core Architecture

```
agent-project/
├── debate_graph.py      # LangGraph StateGraph pipeline & state definition
├── debate_system.py     # Core CLI debate engine + CLI node callbacks
├── gui.py               # NiceGUI one-page web dashboard + Async node callbacks
├── prompts.py           # Specialized system prompts for the analysts & supervisor
├── requirements.txt     # Python dependencies
├── portfolio.json       # Virtual trading ledger (auto-created)
├── .env.example         # API key template — copy to .env and fill in
└── assets/              # Avatar images for the web UI
```

### Shared State Graph (`debate_graph.py`)

Both the CLI and GUI share the same LangGraph state workflow:

```mermaid
graph TD
    START --> tech_analyst[Technical Analyst Node]
    tech_analyst --> red_teamer[Red Teamer Node]
    red_teamer --> supervisor[Supervisor Node]
    supervisor --> router{Supervisor Router}
    router -- "CONTINUE_DEBATE: YES" --> tech_analyst
    router -- "CONTINUE_DEBATE: NO / MAX_ROUNDS" --> decision_synthesis[Decision Synthesis Node]
    decision_synthesis --> END
```

---

## 🎮 CLI vs. GUI Process Comparison

| Feature | CLI Mode (`debate_system.py`) | Web UI Mode (`gui.py`) |
| :--- | :--- | :--- |
| **Workflow Engine** | [debate_graph](file:///home/robby/workspace/Agentic_AI_Final_Project/debate_graph.py) | [debate_graph](file:///home/robby/workspace/Agentic_AI_Final_Project/debate_graph.py) |
| **Max Rounds** | Up to **5 rounds** (dynamic early-exit) | Fixed **2 rounds** (Pitch + Rebuttal) |
| **Supervisor Adjudication** | Reviews at the end of *every* round | Evaluates *once* at the end of Round 2 |
| **Agent Personas** | Standard financial roles | Cathie Wood 📈 vs. Michael Burry 💼 (concise responses) |
| **HITL Arbitration** | CLI prompt input (`1`/`2`/`3`) | Interactive persistent modal dialog |
| **Features** | Clean terminal ANSI color output | Data preview countdown, news links, ledger table |

---

## 📦 Requirements

```
nicegui
openai
python-dotenv
pandas
FinMind
langgraph
langchain_core
```
