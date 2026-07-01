import requests

for url in ["http://127.0.0.1:8000/", "http://127.0.0.1:8000/health"]:
    try:
        r = requests.get(url, timeout=5)
        print(url, r.status_code, r.text)
    except Exception as exc:
        print(url, "ERROR", type(exc).__name__, exc)
