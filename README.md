# SHL Conversational Assessment Recommender

A refined FastAPI app that helps hiring teams discover the right SHL assessment products through natural, stateless conversations.

## 🚀 Highlights
- `GET /health` for readiness and monitoring
- `POST /chat` for guided, state-free recommendation flows
- Clarifies vague hiring prompts before suggesting assessments
- Adapts recommendations when users update role, seniority, or assessment goals
- Supports comparison of catalog items by name
- Rejects off-topic, legal, or prompt-injection requests

## 💡 Run locally in VS Code
1. Create and activate the Python environment
   ```bash
   python -m venv .venv
   .\.venv\Scripts\activate
   pip install -r requirements.txt
   ```
2. Start the service
   ```bash
   uvicorn app.main:app --host 127.0.0.1 --port 8000
   ```
3. Open the app
   - http://127.0.0.1:8000/
   - http://127.0.0.1:8000/health

> Use `127.0.0.1` or `localhost`; avoid `0.0.0.0` in browser URLs.

## ✨ Example request
```bash
curl -X POST http://127.0.0.1:8000/chat \
  -H "Content-Type: application/json" \
  -d '{"messages":[{"role":"user","content":"Hiring a Java developer with stakeholder skills"},{"role":"assistant","content":"Sure. What is their seniority?"},{"role":"user","content":"mid-level"}]}'
```

## 🧪 Run tests
```bash
pytest -q
```