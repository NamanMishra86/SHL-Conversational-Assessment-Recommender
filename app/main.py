import os
import socket
from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, Field
from typing import List

try:
    from app.Recommender import SHLRecommender
except ModuleNotFoundError:  # pragma: no cover - supports running the file directly
    from Recommender import SHLRecommender

app = FastAPI(title="SHL Conversational Assessment Recommender")
recommender = SHLRecommender()


class Message(BaseModel):
    role: str = Field(..., pattern=r"^(user|assistant)$")
    content: str


class ChatRequest(BaseModel):
    messages: List[Message]


class Recommendation(BaseModel):
    name: str
    url: str
    test_type: str


class ChatResponse(BaseModel):
    reply: str
    recommendations: List[Recommendation]
    end_of_conversation: bool


@app.get("/", response_class=HTMLResponse)
def root() -> str:
    return """
    <!DOCTYPE html>
    <html lang=\"en\">
    <head>
        <meta charset=\"utf-8\" />
        <meta name=\"viewport\" content=\"width=device-width, initial-scale=1\" />
        <title>SHL Assessment Recommender</title>
        <style>
            body {
                font-family: "Segoe UI", Tahoma, Geneva, Verdana, sans-serif;
                margin: 0;
                background: linear-gradient(135deg, #f5f7ff 0%, #e0f2fe 100%);
                color: #16324f;
            }
            .card {
                max-width: 980px;
                margin: 40px auto;
                background: #ffffff;
                padding: 32px;
                border-radius: 22px;
                box-shadow: 0 18px 45px rgba(15, 23, 42, 0.14);
                border: 1px solid #dbeafe;
            }
            h1 {
                font-size: 2rem;
                margin-top: 0;
                margin-bottom: 10px;
                color: #0f4c81;
                font-family: Georgia, "Times New Roman", serif;
            }
            .pill {
                display: inline-block;
                background: linear-gradient(135deg, #2563eb, #0f766e);
                color: #ffffff;
                padding: 7px 13px;
                border-radius: 999px;
                font-weight: 700;
                margin-bottom: 12px;
                letter-spacing: 0.02em;
            }
            .intro {
                line-height: 1.7;
                color: #415a75;
                margin-bottom: 18px;
            }
            .grid {
                display: grid;
                grid-template-columns: 1fr 1fr;
                gap: 22px;
                margin-top: 20px;
            }
            .box {
                padding: 18px;
                border: 1px solid #dbeafe;
                border-radius: 14px;
                background: #f8fbff;
            }
            .section-title {
                display: block;
                margin-bottom: 10px;
                font-size: 1.02rem;
                color: #0f4c81;
            }
            textarea, button {
                width: 100%;
                padding: 12px;
                border-radius: 10px;
                border: 1px solid #93c5fd;
                margin-top: 10px;
                font-size: 1rem;
                box-sizing: border-box;
            }
            textarea {
                background: #ffffff;
                color: #16324f;
                min-height: 110px;
            }
            button {
                background: linear-gradient(135deg, #2563eb, #1d4ed8);
                color: #ffffff;
                font-weight: 700;
                cursor: pointer;
                border: none;
            }
            #result {
                white-space: pre-wrap;
                line-height: 1.6;
                color: #23415d;
                max-height: 280px;
                overflow-y: auto;
                padding-right: 6px;
            }
            a { color: #2563eb; }
            .recommendation {
                margin-top: 8px;
                padding: 10px 12px;
                border-radius: 10px;
                background: #eef6ff;
                border: 1px solid #dbeafe;
            }
            ul { padding-left: 20px; color: #415a75; }
            li { margin-bottom: 6px; }
            .prompt-list {
                display: flex;
                flex-wrap: wrap;
                gap: 10px;
                margin-top: 12px;
            }
            .prompt-chip {
                border: 1px solid #bfdbfe;
                background: linear-gradient(135deg, #ffffff, #f0f7ff);
                color: #1d4ed8;
                border-radius: 999px;
                padding: 9px 14px;
                cursor: pointer;
                font-size: 0.95rem;
                font-weight: 600;
                box-shadow: 0 4px 10px rgba(37, 99, 235, 0.08);
                transition: transform 0.2s ease, box-shadow 0.2s ease;
            }
            .prompt-chip:hover {
                background: linear-gradient(135deg, #eff6ff, #dbeafe);
                transform: translateY(-1px);
                box-shadow: 0 6px 14px rgba(37, 99, 235, 0.14);
            }
            .hint {
                font-size: 0.9rem;
                color: #5b728a;
                margin-top: 8px;
            }
            @media (max-width: 760px) { .grid { grid-template-columns: 1fr; } }
        </style>
    </head>
    <body>
        <div class=\"card\">
            <div class=\"pill\">SHL Labs • Conversational AI</div>
            <h1>SHL Assessment Recommender</h1>
            <p class=\"intro\">This experience helps hiring teams discover the right SHL assessments for roles such as software engineers, developers, analysts, managers, salespeople, customer service hires, and more.</p>
            <div class=\"grid\">
                <div class=\"box\">
                    <strong class=\"section-title\">Try the agent</strong>
                    <textarea id=\"prompt\" rows=\"5\">Hiring a Java developer with stakeholder skills</textarea>
                    <button onclick=\"runDemo()\">Ask the recommender</button>
                    <div class=\"hint\">Type your own request above, or choose one of the example prompts below.</div>
                </div>
                <div class=\"box\">
                    <strong class=\"section-title\">Live response</strong>
                    <div id=\"result\">Waiting for your request…</div>
                </div>
            </div>
            <div class=\"box\" style=\"margin-top:20px;\">
                <strong class=\"section-title\">Suggested prompts</strong>
                <p class=\"intro\" style=\"margin-top: 4px; margin-bottom: 8px;\">Choose a smart prompt below to start a more realistic hiring conversation.</p>
                <div class=\"prompt-list\">
                    <button class=\"prompt-chip\" type=\"button\" onclick=\"suggestPrompt('We are hiring a senior Java developer with strong stakeholder management and leadership potential for a global product team.')\">Senior Java developer with leadership</button>
                    <button class=\"prompt-chip\" type=\"button\" onclick=\"suggestPrompt('Recommend SHL assessments for a mid-level data analyst who needs strong problem-solving and communication skills.')\">Data analyst with communication focus</button>
                    <button class=\"prompt-chip\" type=\"button\" onclick=\"suggestPrompt('I need assessments for a sales manager who will lead a high-performing team and handle client pressure well.')\">Sales manager for high-pressure roles</button>
                    <button class=\"prompt-chip\" type=\"button\" onclick=\"suggestPrompt('Suggest a balanced mix of cognitive, personality, and situational assessments for a customer service team lead.')\">Customer service team lead</button>
                    <button class=\"prompt-chip\" type=\"button\" onclick=\"suggestPrompt('Help me evaluate a graduate software engineer who shows potential for rapid growth and collaboration.')\">Graduate software engineer</button>
                    <button class=\"prompt-chip\" type=\"button\" onclick=\"suggestPrompt('What SHL assessments are best for a project manager who needs decision-making and conflict-resolution ability?')\">Project manager assessment</button>
                    <button class=\"prompt-chip\" type=\"button\" onclick=\"suggestPrompt('We are hiring for retail operations and want assessments that identify resilience, adaptability, and customer focus.')\">Retail operations hiring</button>
                    <button class=\"prompt-chip\" type=\"button\" onclick=\"suggestPrompt('I want to compare personality and cognitive tests for a junior sales executive role before making a recommendation.')\">Compare assessments for sales</button>
                    <button class=\"prompt-chip\" type=\"button\" onclick=\"suggestPrompt('Recommend suitable assessments for an operations manager who needs leadership, planning, and analytical judgment.')\">Operations manager leadership</button>
                    <button class=\"prompt-chip\" type=\"button\" onclick=\"suggestPrompt('Suggest assessments for a developer role where teamwork, learning agility, and technical reasoning matter most.')\">Developer role with teamwork focus</button>
                    <button class=\"prompt-chip\" type=\"button\" onclick=\"suggestPrompt('Can you recommend SHL assessments for a candidate pool that includes both entry-level and experienced hires?')\">Mixed experience hiring pool</button>
                    <button class=\"prompt-chip\" type=\"button\" onclick=\"suggestPrompt('I need recommendations for a hiring manager who wants a strong balance of cognitive and behavioral insights for leadership roles.')\">Leadership hiring insights</button>
                </div>
            </div>
        </div>
        <script>
            function suggestPrompt(prompt) {
                document.getElementById('prompt').value = prompt;
            }

            async function runDemo() {
                const prompt = document.getElementById('prompt').value.trim();
                const result = document.getElementById('result');
                if (!prompt) {
                    result.innerHTML = 'Please type a prompt first.';
                    return;
                }
                result.innerHTML = 'Thinking…';
                try {
                    const response = await fetch('/chat', {
                        method: 'POST',
                        headers: { 'Content-Type': 'application/json' },
                        body: JSON.stringify({ messages: [{ role: 'user', content: prompt }] })
                    });
                    const data = await response.json();
                    const recs = (data.recommendations || []).map(item => `<div class=\"recommendation\"><strong>${item.name}</strong><br/><a href=\"${item.url}\" target=\"_blank\">${item.url}</a><br/>Type: ${item.test_type}</div>`).join('');
                    result.innerHTML = `<strong>Reply:</strong><br/>${data.reply}<br/><br/><strong>Recommendations:</strong><br/>${recs || 'None'}`;
                } catch (err) {
                    result.innerHTML = 'Request failed: ' + err;
                }
            }
        </script>
    </body>
    </html>
    """


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}


@app.get("/favicon.ico")
def favicon():
    from fastapi.responses import Response

    return Response(status_code=204)


@app.post("/chat", response_model=ChatResponse)
def chat(request: ChatRequest) -> ChatResponse:
    try:
        message_payloads = [
            message.model_dump() if hasattr(message, "model_dump") else {"role": message.role, "content": message.content}
            for message in request.messages
        ]
        reply, recommendations, end_of_conversation = recommender.next_reply(message_payloads)
        return ChatResponse(
            reply=reply,
            recommendations=[Recommendation(**item) for item in recommendations],
            end_of_conversation=end_of_conversation,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


def get_available_port(preferred_port: int) -> int:
    if preferred_port <= 0:
        return 0

    candidate = preferred_port
    while candidate <= 65535:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
            sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            try:
                sock.bind(("127.0.0.1", candidate))
                return candidate
            except OSError:
                candidate += 1

    raise RuntimeError("No free port available")


if __name__ == "__main__":
    import uvicorn

    host = os.getenv("HOST", "127.0.0.1")
    preferred_port = int(os.getenv("PORT", "8000"))
    port = get_available_port(preferred_port)
    print(f"Starting server on http://{host}:{port}")
    uvicorn.run(app, host=host, port=port)
