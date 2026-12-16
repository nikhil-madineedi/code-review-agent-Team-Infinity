# CodeMind AI — An AI Code Review Agent That Learns Team Coding Standards

CodeMind AI is a full-stack code review assistant built with **React + Vite**, **FastAPI**, **Groq**, and **Hindsight Cloud**. Unlike stateless code reviewers that repeat the same unwanted comments on every submission, CodeMind AI maintains persistent team memory in Hindsight so it remembers team coding standards, accepted conventions, rejected suggestions, and recurring mistakes across reviews.

---

## Features

- **Dashboard**: View total code reviews, total issues identified, live Hindsight memory counts, recent reviews, and how the learning loop works.
- **Personalized Code Review**: Submit **Python, Java, JavaScript, C, or C++** code for a specific team/project. CodeMind AI recalls relevant memories and reflection insights from Hindsight before calling Groq.
- **Structured AI Findings**: Returns severity (`Critical`, `High`, `Medium`, `Low`), category, explanation, code snippet or line reference, suggested improvement, and reasoning—or explicitly confirms when no significant issues are found.
- **Developer Feedback Loop**: Mark each finding as **Accept**, **Reject**, **Not relevant**, or **Already handled** with an optional explanation. Feedback is retained in Hindsight to shape future reviews.
- **Team Coding Standards**: Add and update project-specific coding standards retained in Hindsight.
- **Memory Explorer**: Inspect stored Hindsight memories, reflection summaries, tags, and run semantic recall searches.
- **Review History**: Persist review metadata and past results in SQLite and reopen any previous review.
- **Honest Degraded-Memory Handling**: If Hindsight is unconfigured or unreachable, CodeMind AI shows an explicit warning/error and never fabricates memory saves or retrievals.

---

## Technology Stack

- **Frontend**: React, Vite, CSS, Fetch API
- **Backend**: Python, FastAPI, Uvicorn, Pydantic, Python dotenv
- **AI Reviewer**: Groq Python SDK (`groq`)
- **Persistent Agent Memory**: Hindsight Cloud Python Client (`hindsight-client`)
- **Application History Database**: SQLite (`sqlite3`)

---

## Folder Structure

```text
Dev-quest-teaminfinity/
├── .gitignore
├── README.md
├── backend/
│   ├── .env.example
│   ├── database.py
│   ├── feedback.py
│   ├── hindsight_memory.py
│   ├── main.py
│   ├── requirements.txt
│   ├── reviewer.py
│   └── schemas.py
└── frontend/
    ├── index.html
    ├── package.json
    ├── vite.config.js
    └── src/
        ├── App.jsx
        ├── index.css
        ├── main.jsx
        ├── components/
        │   ├── MemoryPanel.jsx
        │   ├── ReviewResults.jsx
        │   ├── SeverityBadge.jsx
        │   └── Sidebar.jsx
        ├── pages/
        │   ├── CodeReviewPage.jsx
        │   ├── DashboardPage.jsx
        │   ├── MemoryExplorerPage.jsx
        │   ├── ReviewHistoryPage.jsx
        │   └── TeamStandardsPage.jsx
        └── services/
            └── api.js
```

---

## Prerequisites

- **Python** 3.10+ (tested on Python 3.13.5)
- **Node.js** 18+ and **npm** (tested on Node v22.18.0 / npm 10.9.3)
- A **Groq API Key**
- A **Hindsight Cloud API Key** (or a running Hindsight server URL)

---

## Installation (Windows PowerShell)

### 1. Backend Setup

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

### 2. Frontend Setup

From the repository root:

```powershell
cd frontend
npm.cmd install
```

*(Using `npm.cmd` avoids Windows PowerShell `npm.ps1` script execution-policy blocks if `RemoteSigned` is not enabled.)*

---

## Environment Variable Setup

Copy `backend\.env.example` to `backend\.env`:

```powershell
Copy-Item backend\.env.example backend\.env
```

Edit `backend\.env` and fill in your credentials:

```env
GROQ_API_KEY=your_groq_api_key_here
GROQ_MODEL=llama-3.3-70b-versatile
HINDSIGHT_API_KEY=your_hindsight_api_key_here
HINDSIGHT_BASE_URL=https://api.hindsight.ai
HINDSIGHT_BANK_ID=
DATABASE_URL=sqlite:///./code_review.db
```

### Variable Reference

- `GROQ_API_KEY`: Required for AI code analysis.
- `GROQ_MODEL`: Groq chat model name (defaults to `llama-3.3-70b-versatile` if left empty).
- `HINDSIGHT_API_KEY`: Required for Hindsight Cloud memory operations (`aretain`, `arecall`, `areflect`, `alist_memories`).
- `HINDSIGHT_BASE_URL`: Hindsight endpoint URL (e.g. `https://api.hindsight.ai` or your Hindsight Cloud / local server URL).
- `HINDSIGHT_BANK_ID`: Optional prefix/default bank identifier. When left empty, CodeMind AI generates a consistent bank ID per project (`codemind-<project-slug>`). When set, project banks use `<HINDSIGHT_BANK_ID>-<project-slug>` (or `<HINDSIGHT_BANK_ID>` for `default`).
- `DATABASE_URL`: Local SQLite database path for review history and application records (`sqlite:///./code_review.db`).

---

## How to Obtain and Configure API Keys

1. **Groq API Key**:
   - Sign in at [console.groq.com](https://console.groq.com/).
   - Navigate to **API Keys** and create a new secret key.
   - Paste it into `GROQ_API_KEY` in `backend\.env`.

2. **Hindsight Cloud API Key**:
   - Sign in to your Hindsight Cloud account (at [hindsight.ai](https://hindsight.ai/) or your Hindsight Cloud dashboard).
   - Create or copy an API key and confirm your instance's base URL (`HINDSIGHT_BASE_URL`).
   - Paste the key into `HINDSIGHT_API_KEY` in `backend\.env`.

---

## Running the Application (Windows PowerShell)

### Start the Backend (Terminal 1)

```powershell
cd backend
.\.venv\Scripts\uvicorn.exe main:app --reload --host 127.0.0.1 --port 8000
```

The FastAPI server will run at `http://127.0.0.1:8000` (interactive API docs at `http://127.0.0.1:8000/docs`).

### Start the Frontend (Terminal 2)

```powershell
cd frontend
npm.cmd run dev
```

Open the Vite URL shown in the terminal (default `http://localhost:5173`). Vite proxies `/api/*` requests directly to `http://127.0.0.1:8000`.

---

## How Hindsight Works in This Project

CodeMind AI uses the official `hindsight-client` async API inside FastAPI:

1. **Memory Bank per Team/Project (`acreate_bank`)**:
   Each project/team maps consistently to a Hindsight bank ID (such as `codemind-payment-api`).
2. **Recall (`arecall`)**:
   Before calling Groq, the backend queries Hindsight with the language, project name, and submitted code to retrieve relevant standards, accepted conventions, rejected suggestions, and recurring issues.
3. **Reflect (`areflect`)**:
   When memories are retrieved, Hindsight synthesizes patterns and distinguishes permanent team rules from one-off contextual feedback.
4. **Retain (`aretain`)**:
   When a developer adds/updates a Team Standard or submits feedback (`Accept`, `Reject`, `Not relevant`, `Already handled`) on an issue, CodeMind AI retains that structured memory with contextual tags in Hindsight.

---

## Example Memory-Learning Demonstration (Black Formatting Workflow)

1. Open **Code Review** in the UI, set **Project / Team Name** to `python-team`, and select **Python**.
2. Paste Python code that has minor spacing/formatting issues (for example, `if user_type=="vip":` and `return price*0.8`) alongside a real bug or SQL injection risk, and click **Submit for AI Review**.
3. On a formatting/PEP 8 whitespace suggestion, click **Reject**, enter:
   `We use Black formatting and do not want manual formatting suggestions.`
   and click **Save Feedback to Hindsight**.
4. Open **Memory Explorer** for `python-team` and click **Refresh All** to verify the rejected preference is stored in Hindsight.
5. Return to **Code Review**, keep **Project / Team Name** as `python-team`, and submit another Python snippet with similar formatting spacing.
6. Observe that:
   - The **Hindsight Memory Context** panel shows the retrieved Black-formatting preference and reflection summary passed to Groq.
   - Groq avoids repeating manual formatting suggestions while still catching genuine logic or security issues.

---

## Known Limitations

- **External API Credentials Required**: Live AI reviews require a valid `GROQ_API_KEY`, and persistent agent learning requires a valid `HINDSIGHT_API_KEY` and reachable `HINDSIGHT_BASE_URL`.
- **Single-User Hackathon Scope**: Authentication, role-based access control, and multi-user accounts are intentionally omitted to keep the application focused and simple.
- **Synchronous Review Request**: Large files or slow network responses wait for Hindsight recall/reflect and Groq completion within the HTTP request lifecycle.
- **SQLite Concurrency**: SQLite is used for lightweight local review history and is best suited for single-instance demos rather than high-concurrency production deployments.
