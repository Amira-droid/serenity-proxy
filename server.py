import os, requests
from fastapi import FastAPI, Request, Header, HTTPException
from fastapi.middleware.cors import CORSMiddleware

VERIFY_FIREBASE = os.getenv("VERIFY_FIREBASE", "0") == "1"
OPENAI_KEY = os.environ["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"]           # required on server
APP_TOKEN = os.getenv("APP_TOKEN", "")              # optional shared token
FIREBASE_PROJECT_ID = os.getenv("serenityai-b1414", "")

def verify_firebase_id_token(bearer: str):
    if not VERIFY_FIREBASE:
        return None
    if not bearer or not bearer.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Missing bearer token")
    token = bearer.split(" ", 1)[1]
    try:
        from google.oauth2 import id_token
        from google.auth.transport import requests as greq
        info = id_token.verify_oauth2_token(token, greq.Request(), audience=None)
        proj = (info.get("firebase") or {}).get("project_id") or info.get("aud")
        if FIREBASE_PROJECT_ID and FIREBASE_PROJECT_ID not in (proj,):
            raise HTTPException(status_code=401, detail="Wrong Firebase project")
        return info
    except Exception as e:
        raise HTTPException(status_code=401, detail=f"Invalid Firebase token: {e}")

app = FastAPI()
app.add_middleware(CORSMiddleware,
    allow_origins=["*"], allow_credentials=True,
    allow_methods=["POST","OPTIONS"], allow_headers=["*"],
)

OPENAI_URL = "https://api.openai.com/v1/chat/completions"

@app.post("/chat")
async def chat(request: Request, authorization: str | None = Header(None), x_app_token: str | None = Header(None)):
    if APP_TOKEN and x_app_token != APP_TOKEN:
        raise HTTPException(status_code=401, detail="Unauthorized (token)")
    _ = verify_firebase_id_token(authorization)  # may raise

    payload = await request.json()
    payload.setdefault("model", os.getenv("OPENAI_MODEL", "gpt-4o-mini"))
    try:
        r = requests.post(OPENAI_URL,
                          headers={"Authorization": f"Bearer {OPENAI_KEY}", "Content-Type": "application/json"},
                          json=payload, timeout=25)
        return r.json(), r.status_code
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"Upstream error: {e}")
