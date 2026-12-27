# 📰 Daily News Snippets Web Application

A full-stack, real-time public daily news aggregator and AI-powered 60-second snippet summarization platform with Text-to-Speech (TTS) narration, instant topic filtering, bookmarking, and turn-key deployment configurations.

![Daily News Snippets](https://images.unsplash.com/photo-1504711434969-e33886168f5c?w=1200&auto=format&fit=crop&q=80)

---

## ✨ Features

- **⚡ 60-Second Snippets & 3 Key Takeaways**:
  - Automatically extracts and formats articles into concise briefings with structured bullet points (*"📌 What Happened"*, *"🔍 Key Details"*, *"💡 Why It Matters"*).
- **🌍 Multi-Source Public News Feeds**:
  - Live RSS/Atom feeds from world-class publishers: BBC News, NPR, TechCrunch, CNBC, MarketWatch, NASA, Nature, Ars Technica, and Medical News Today.
- **🔊 Audio Narration (TTS)**:
  - Built-in Text-to-Speech voice narrator with playback controls (play, pause, speed adjustment from 0.8x to 1.5x).
- **🔍 Instant Fuzzy Search & Topic Pills**:
  - Filter across categories (`World`, `Technology`, `Business`, `Science`, `Health`, `Entertainment`), or press `/` to instantly search headlines, publishers, and content.
- **🚨 Breaking News Marquee**:
  - Live animated breaking news ticker displaying urgent alerts and top developments.
- **🔖 Bookmarks & Read Later**:
  - Save articles locally and view them anytime under the Saved filter.
- **📤 Daily Digest Exporter**:
  - 1-click export of today's top news digest to formatted **Markdown (.md)** or **JSON** for newsletters, notes, or archiving.
- **✍️ Custom Snippet / URL Extractor**:
  - Paste any public news article URL for live extraction & summarization, or write custom editorial snippets directly.
- **🌙 Dark & Light Themes**:
  - Premium modern UI with glassmorphism, responsive mobile/desktop design, and system theme auto-detection.

---

## 🚀 Quick Start (Local)

### 1. Install Dependencies
```bash
python -m pip install -r requirements.txt
```

### 2. Run the App
- **Windows (Double-click or PowerShell)**:
  ```powershell
  .\run_app.bat
  # or
  .\run_app.ps1
  ```
- **Manual / Linux / macOS**:
  ```bash
  python -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
  ```

### 3. Open in Browser
Navigate to **[http://localhost:8000](http://localhost:8000)**.
Interactive API documentation is available at **[http://localhost:8000/docs](http://localhost:8000/docs)**.

---

## 🐳 Docker Deployment

### Run with Docker Compose
```bash
docker compose up --build -d
```
The application will be accessible at `http://localhost:8000`.

### Build & Run Docker Image Directly
```bash
docker build -t daily-news-snippets .
docker run -p 8000:8000 -e PORT=8000 daily-news-snippets
```

---

## ☁️ Cloud Deployment Options

### Option 1: Render.com (1-Click)
1. Push this repository to GitHub / GitLab.
2. In [Render Dashboard](https://dashboard.render.com), click **New +** -> **Web Service** or **Blueprint**.
3. Select your repository. The included `render.yaml` automatically configures:
   - **Environment**: Python
   - **Build Command**: `pip install -r requirements.txt`
   - **Start Command**: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`

### Option 2: Railway.app / Fly.io / Heroku
- **Railway**: Simply link your repo. The included `Procfile` is automatically detected.
- **Fly.io**: Run `fly launch` in the project root directory. It will detect the `Dockerfile` and deploy instantly.

---

## 🛠️ REST API Endpoints

| Method | Route | Description |
|---|---|---|
| `GET` | `/` | Web Application Single-Page UI |
| `GET` | `/api/snippets` | List snippets (filters: `category`, `q`, `bookmarked`, `breaking`, `limit`, `offset`) |
| `GET` | `/api/snippets/{id}` | Get detailed single snippet |
| `POST` | `/api/snippets/{id}/bookmark` | Toggle snippet bookmark status |
| `POST` | `/api/refresh` | Trigger background sync of all live RSS feeds |
| `POST` | `/api/snippets` | Create a custom news snippet with auto bullet points |
| `POST` | `/api/parse-url` | Extract & summarize snippet from public web URL |
| `GET` | `/api/categories` | Get category registry and metadata |
| `GET` | `/api/stats` | Get aggregate snippet stats & category distribution |
| `GET` | `/api/export` | Export daily digest as Markdown or JSON |
| `GET` | `/api/health` | Healthcheck & service status |

---

## 🧪 Running Tests

Execute the automated test suite:
```bash
python -m pytest tests/ -v
```

---

## 📁 Project Structure

```
daily_news_snippets/
├── app/
│   ├── config.py              # Feeds, categories and environment configuration
│   ├── database.py            # SQLite database schema, WAL mode, queries & bookmarks
│   ├── main.py                # FastAPI routes, lifecycle and static file mounting
│   ├── services/
│   │   ├── summarizer.py      # Bullet point extraction, 60s summary & reading time
│   │   ├── news_fetcher.py    # Async RSS/Atom feed parser and fallback seed data
│   │   └── scheduler.py       # Recurring background sync for hourly feed updates
│   └── static/
│       ├── index.html         # Responsive frontend application UI (Tailwind CSS)
│       ├── app.js             # Client state, TTS narration, search & modal handlers
│       ├── styles.css         # Theme tokens, custom animations & ticker marquee
│       └── manifest.json      # Progressive Web App (PWA) manifest
├── tests/
│   ├── test_api.py            # REST API integration & endpoint tests
│   └── test_summarizer.py     # Content parsing and bullet extraction unit tests
├── Dockerfile                 # Multi-stage production container image
├── docker-compose.yml         # Container compose definition
├── render.yaml                # Render.com Blueprint specification
├── Procfile                   # Cloud PaaS entrypoint
├── requirements.txt           # Python package requirements
├── run_app.bat                # Windows 1-click launcher
├── run_app.ps1                # PowerShell launcher
└── README.md                  # Documentation and deployment guide
```
