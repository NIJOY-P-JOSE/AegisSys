<div align="center">

# 🛡️ AegisSys

### *An Explainable Multi-Agent AI System for Intelligent Cybersecurity Assessment and Safe Threat Remediation Using LLMs*

<img src="https://readme-typing-svg.demolab.com?font=Fira+Code&size=22&duration=3000&pause=1000&color=00C7FF&center=true&vCenter=true&width=800&lines=AI-Powered+Cybersecurity+Assessment;Multi-Agent+Security+Analysis;Local+LLMs+%7C+RAG+%7C+LangGraph;Explainable+%26+Human-Controlled+Remediation" alt="Typing SVG" />

<br>

![Project Status](https://img.shields.io/badge/Status-In%20Development-orange?style=for-the-badge)
![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB?style=for-the-badge\&logo=python\&logoColor=white)
![LangGraph](https://img.shields.io/badge/LangGraph-Multi--Agent-1C3C3C?style=for-the-badge)
![Ollama](https://img.shields.io/badge/Ollama-Local%20LLM-black?style=for-the-badge)
![RAG](https://img.shields.io/badge/RAG-Knowledge%20Grounding-purple?style=for-the-badge)
![License](https://img.shields.io/badge/License-MIT-green?style=for-the-badge)

<br><br>

> **AI that can reason about cybersecurity — without taking control away from the user.**

</div>

---

## ⚡ What is AegisSys?

AegisSys is a **privacy-oriented, explainable multi-agent AI cybersecurity system** designed to help users understand and improve the security of their computers.

Instead of simply showing:

```text
⚠ SECURITY ISSUE DETECTED
```

AegisSys aims to explain:

```text
┌───────────────────────────────────────────────┐
│              🔍 SECURITY FINDING             │
├───────────────────────────────────────────────┤
│                                               │
│  ⚠ Firewall is disabled                      │
│                                               │
│  What happened?                               │
│  Your firewall is currently disabled.         │
│                                               │
│  Why does it matter?                          │
│  It may increase exposure to unwanted         │
│  network connections.                         │
│                                               │
│  Recommended action                           │
│  Enable the firewall.                         │
│                                               │
│  🔐 Safety: User approval required           │
│                                               │
└───────────────────────────────────────────────┘
```

The goal is to combine:

**🔍 Assessment + 🤖 AI Reasoning + 📚 RAG + 💡 Explainability + 🛡️ Safety + 👤 Human Control**

---

# 🧠 How Does It Work?

```mermaid
flowchart TD

    A["💻 User Computer"] --> B["🔍 Security Assessment"]

    B --> C["🤖 Multi-Agent System"]

    C --> D["🕵️ Threat Analysis"]
    C --> E["📊 Risk Analysis"]
    C --> F["📚 RAG / Knowledge"]
    C --> G["💡 Explainability"]

    D --> H["🧠 Remediation Planning"]
    E --> H
    F --> H
    G --> H

    H --> I["🛡️ Safety Validation"]

    I --> J{"👤 User Approval"}

    J -->|❌ Reject| K["No Changes"]
    J -->|✅ Approve| L["🔐 Trusted Execution"]

    L --> M["🔎 Verification"]

    M --> N["📋 Security Report"]
```

---

# 🕸️ The AegisSys Agent Network

AegisSys isn't designed around one giant AI agent.

Instead, specialized components handle different responsibilities.

```mermaid
graph LR

    A["🔍 Assessment"] --> B["🕵️ Threat Analysis"]

    B --> C["📊 Risk Analysis"]

    C --> D["💡 Explainability"]

    D --> E["📚 RAG"]

    E --> F["🧠 Remediation Planner"]

    F --> G["🛡️ Safety Validator"]

    G --> H["👤 Human Approval"]

    H --> I["⚙️ Trusted Execution"]

    I --> J["🔎 Verification"]

    J --> K["📋 Report"]
```

### 🤖 Core Components

| Component                  | Responsibility                                              |
| -------------------------- | ----------------------------------------------------------- |
| 🔍 **Security Assessment** | Collect security-related system information                 |
| 🕵️ **Threat Analysis**    | Analyze suspicious or insecure findings                     |
| 📊 **Risk Analysis**       | Determine potential risk and impact                         |
| 💡 **Explainability**      | Convert technical findings into understandable explanations |
| 📚 **RAG**                 | Retrieve relevant cybersecurity knowledge                   |
| 🧠 **Remediation Planner** | Generate structured remediation plans                       |
| 🛡️ **Safety Validator**   | Validate proposed system-changing actions                   |
| 👤 **Human-in-the-Loop**   | Give the user control over sensitive actions                |
| ⚙️ **Trusted Execution**   | Execute predefined safe operations                          |
| 🔎 **Verification**        | Confirm whether remediation succeeded                       |

---

# 🔐 The Most Important Rule

### 🚫 The LLM does NOT get direct system access.

This is one of the fundamental design principles of AegisSys.

```text
                 🤖 LLM
                   │
                   ▼
           Structured Plan
                   │
                   ▼
        ┌─────────────────────┐
        │ Trusted Action      │
        │ Registry            │
        └──────────┬──────────┘
                   │
                   ▼
          🛡️ Safety Validation
                   │
                   ▼
             👤 Approval
                   │
                   ▼
        ⚙️ Trusted Function
                   │
                   ▼
             💻 System
                   │
                   ▼
           🔎 Verification
```

This means the system does **not** simply take an LLM-generated command and execute it.

---

# 🧩 Technology Stack

<div align="center">

### 🧠 AI

![Python](https://img.shields.io/badge/Python-3776AB?style=flat-square\&logo=python\&logoColor=white)
![Ollama](https://img.shields.io/badge/Ollama-black?style=flat-square)
![LangGraph](https://img.shields.io/badge/LangGraph-1C3C3C?style=flat-square)
![RAG](https://img.shields.io/badge/RAG-purple?style=flat-square)

### 🔐 Cybersecurity

![Windows](https://img.shields.io/badge/Windows%20Security-0078D4?style=flat-square\&logo=windows\&logoColor=white)

### 🧰 Development

![Git](https://img.shields.io/badge/Git-F05032?style=flat-square\&logo=git\&logoColor=white)
![GitHub](https://img.shields.io/badge/GitHub-181717?style=flat-square\&logo=github\&logoColor=white)

</div>

---

# 🏗️ Project Architecture

```text
AegisSys/
│
├── 🧠 AI / Agents
│   ├── Security Assessment
│   ├── Threat Analysis
│   ├── Risk Analysis
│   ├── Explainability
│   ├── RAG
│   └── Remediation Planning
│
├── 🛡️ Safety
│   ├── Trusted Actions
│   ├── Safety Validation
│   ├── Human Approval
│   └── Verification
│
├── 💻 System
│   ├── Firewall
│   ├── Antivirus
│   ├── Processes
│   ├── Services
│   ├── Startup
│   └── Network
│
├── 🖥️ Interface
│   ├── Dashboard
│   ├── Findings
│   ├── Recommendations
│   └── Reports
│
├── 🧪 Testing
│   ├── Unit Tests
│   ├── Integration Tests
│   └── Safety Tests
│
└── 📚 Research
    ├── Architecture
    ├── Experiments
    └── Evaluation
```

---

# 🎯 What Can AegisSys Assess?

The planned assessment layer may investigate areas such as:

```text
🛡️ Firewall
🦠 Antivirus / Defender
⚙️ Running Processes
🚀 Startup Applications
🔧 System Services
🌐 Open Ports
🔌 USB Activity
🌍 Browser Security
🔑 Password / Security Policies
```

The exact scope will evolve during development and evaluation.

---

# 🧠 Local AI

AegisSys is designed around **local LLMs**.

```text
             💻 User Computer
                    │
                    ▼
             ┌──────────────┐
             │   AegisSys   │
             └──────┬───────┘
                    │
                    ▼
              🦙 Ollama
                    │
                    ▼
              🧠 Local LLM
                    │
                    ▼
             AI Reasoning
```

This architecture is intended to reduce unnecessary exposure of sensitive system information to external AI services.

---

# 📚 RAG Knowledge Layer

The AI should not depend entirely on its internal knowledge.

AegisSys will use a cybersecurity knowledge base to provide relevant information to the agents.

```mermaid
flowchart LR

    A["📚 Cybersecurity Knowledge"] --> B["🔎 Retrieval"]

    C["🔍 Security Finding"] --> B

    B --> D["📖 Relevant Context"]

    D --> E["🧠 Local LLM"]

    E --> F["💡 Grounded Explanation"]
```

---

# 👤 Human-in-the-Loop

AegisSys is designed so that the **user remains in control**.

```text
        🔍 Finding
             │
             ▼
     🧠 AI Recommendation
             │
             ▼
      🛡️ Safety Analysis
             │
             ▼
      ┌───────────────┐
      │ 👤 User       │
      │               │
      │ Approve?      │
      └───────┬───────┘
          │       │
       ❌ │       │ ✅
          ▼       ▼
       Cancel   Execute
                    │
                    ▼
               🔎 Verify
```

---

# 📊 Example User Experience

### Before

```text
❌ Firewall Disabled
```

### With AegisSys

```text
┌───────────────────────────────────────────────┐
│ 🛡️ Firewall Security                         │
│                                               │
│ Status: ⚠️ Attention Required                 │
│                                               │
│ ───────────────────────────────────────────── │
│                                               │
│ 🔍 Finding                                    │
│ Firewall protection is currently disabled.   │
│                                               │
│ 💡 Why does this matter?                      │
│ A firewall helps control unwanted network     │
│ connections to your computer.                 │
│                                               │
│ 📊 Risk                                       │
│ Potentially increased network exposure.      │
│                                               │
│ 🔧 Recommendation                             │
│ Enable the firewall.                          │
│                                               │
│ 🛡️ Safety                                    │
│ This action requires user approval.           │
│                                               │
│       [ View Details ]  [ Approve ]            │
│                                               │
└───────────────────────────────────────────────┘
```

---

# 🧪 Research Areas

AegisSys is both a software project and a research-oriented project.

### Areas we are investigating

* 🤖 Multi-agent cybersecurity workflows
* 🧠 Local LLM-based security assistance
* 📚 Retrieval-Augmented Generation
* 💡 Explainable AI for cybersecurity
* 👤 Human-in-the-loop security remediation
* 🛡️ Safe AI-assisted system modification
* 🔐 Trusted action execution
* 🔎 Post-remediation verification
* 📊 Agent evaluation
* 🧪 Safety evaluation

---

# 🚧 Project Roadmap

```text
Phase 01  ████████████████████  Foundation
Phase 02  ███████████████░░░░░  Security Assessment
Phase 03  ████████████░░░░░░░░  AI / Agents
Phase 04  ██████████░░░░░░░░░░  RAG + Explainability
Phase 05  ████████░░░░░░░░░░░░  Safety + Remediation
Phase 06  ██████░░░░░░░░░░░░░░  UI
Phase 07  ████░░░░░░░░░░░░░░░░  Testing & Evaluation
Phase 08  ██░░░░░░░░░░░░░░░░░░  Final Research
```

> 🚧 **AegisSys is currently under active development.**

---

# 📂 Repository

```text
AegisSys/
│
├── src/              → Application source code
├── tests/            → Automated tests
├── docs/             → Architecture & research
├── scripts/          → Development utilities
├── data/             → Local development data
│
├── README.md
├── pyproject.toml
├── .env.example
└── .gitignore
```

---

# 🚀 Development

Clone the repository:

```bash
git clone https://github.com/NIJOY-P-JOSE/AegisSys.git
cd AegisSys
```

Create a virtual environment:

```bash
python -m venv .venv
```

Activate on Windows:

```powershell
.venv\Scripts\Activate.ps1
```

From the repository root, install the backend and desktop dependencies in the same environment and launch the console.

```powershell
python -m pip install -e . -r frontend/requirements.txt
python frontend/main.py
```

### Live assessment and sample demo

The desktop opens on **Ask Aegis**. Type a short English question such as “virus guard working?”, “how much space C drive?” or “what apps running?”. Answers name the tool used. Ask “what that mean?” for a simpler explanation. **Try an example** followed by “fix it” opens the existing human review screen for a simulation. Chat stays in the current window. The app can answer common questions with built-in tools when Ollama is unavailable.

**Enable a firewall profile on this PC.** Run **Check my PC**. If a live result shows that a profile is disabled, select it and click **Review turning on this firewall**, or ask **turn on the Public firewall** for the Public profile. Inspect the profile and impact before clicking the button labeled **Turn on the … firewall on this PC**. Windows requires administrator permission. AegisSys does not elevate itself. It checks the effective setting again and records the outcome in Activity and My report. Example checks and the practice button remain simulations.

**See drive space.** Ask **space left on C drive?** for a horizontal bar comparing used and free space, with sizes and percentages for each.

Use Windows with Python 3.11–3.13. In **Checkup**, choose **Check my PC** to read Windows Firewall and Defender settings. **My results** opens automatically. Select an item to see what it means and what you can do. **Show technical details** reveals the source evidence.

To explore the workflow with a practice result:

1. Choose **Try an example**. The example has a disabled firewall profile.
2. In **My results**, choose **Preview a possible change**. Read its scope and impact, then **Try the simulation** or **Skip this change**.
3. Open **My report** to read the summary or save the full text report. **Activity** keeps the local history. Save the report before starting another check or closing the app.

Use the theme button at the bottom of the sidebar to switch between light and dark. The app remembers your choice. **Use local AI for explanations** uses Ollama with qwen2.5:3b. Built-in explanations are available when generation is unavailable or the option is turned off.

To run the automated suite from the activated environment:

```powershell
python -m pip install -e ".[dev]" -r frontend/requirements.txt
python -m pytest -q
```

---

# 🤝 Team Development

Development will follow a feature-branch workflow.

```text
                 main
                  │
                  ▼
               develop
            ┌─────┼─────┐
            ▼     ▼     ▼
         feature feature feature
            │     │     │
            └─────┼─────┘
                  ▼
             Pull Request
                  │
                  ▼
              Code Review
                  │
                  ▼
               develop
                  │
                  ▼
                 main
```

---

# 🗺️ Project Status

| Prototype area | Verified scope |
| --- | --- |
| Desktop assessment | Read-only Windows Firewall and Defender checks with evidence-linked findings |
| Explanation | Local reference retrieval and verified desktop generation with Ollama qwen2.5:3b. Bundled explanations cover unavailable models. |
| Approval and remediation | Registered proposals, human review, fresh precondition checks and simulated outcomes |
| Reporting | Current assessment preview, UTF-8 text export and persistent local audit history |
| Demo | Labeled sample evidence with repeatable approval and rejection paths |

---

# 👨‍💻 Contributors

<div align="center">

### AegisSys Team

**Built as a final-year academic & research project.**

</div>

---

# ⭐ Vision

AegisSys aims to make cybersecurity assistance:

```text
        🔍 Understandable
                +
        🧠 Intelligent
                +
        🔐 Safe
                +
        👤 User-Controlled
                +
        🛡️ Privacy-Oriented
```

### **AI should assist the user — not take control away from them.**

---

<div align="center">

**🛡️ AegisSys**

*Explain. Assess. Protect. Safely.*

</div>
