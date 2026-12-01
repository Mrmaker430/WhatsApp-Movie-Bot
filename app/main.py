import asyncio
import hashlib
import hmac
import logging
from fastapi import FastAPI, Request, HTTPException
from fastapi.responses import PlainTextResponse
from app import config
from app.catalogue import search_catalogue
from app.whatsapp import send_text, WhatsAppError

logging.basicConfig(level=logging.INFO)
log = logging.getLogger("whatsapp-movie-bot")
app = FastAPI(title="WhatsApp Movie Bot", version="1.0.0")

@app.get("/")
async def health():
    return {"ok": True, "service": "WhatsApp Movie Bot"}

@app.get("/webhook", response_class=PlainTextResponse)
async def verify_webhook(request: Request):
    params = request.query_params
    if config.WHATSAPP_VERIFY_TOKEN and params.get("hub.mode") == "subscribe" and hmac.compare_digest(
        params.get("hub.verify_token", ""), config.WHATSAPP_VERIFY_TOKEN
    ):
        return params.get("hub.challenge", "")
    raise HTTPException(status_code=403, detail="Webhook verification failed")

def verify_signature(raw_body: bytes, signature: str) -> bool:
    if not config.WHATSAPP_APP_SECRET:
        return True
    if not signature.startswith("sha256="):
        return False
    expected = hmac.new(config.WHATSAPP_APP_SECRET.encode(), raw_body, hashlib.sha256).hexdigest()
    return hmac.compare_digest(signature[7:], expected)

def format_results(query: str, results: list[dict]) -> str:
    if not results:
        return f"🔎 No results found for: {query}\n\nTry another movie or series title."
    lines = [f"🎬 Results for: {query}", ""]
    for index, item in enumerate(results, 1):
        heading = f"{index}. {item['title']}"
        if item.get("year"):
            heading += f" ({item['year']})"
        kind = item.get("type") or item.get("media_type")
        if kind:
            heading += f" · {kind}"
        lines.append(heading)
        if item.get("overview"):
            lines.append(item["overview"][:220])
        link = item.get("detail_url") or item.get("url")
        if link and link.startswith(("https://", "http://")):
            lines.append(link)
        lines.append("")
    lines.append("Search again by sending another title.")
    return "\n".join(lines)[:4096]

async def handle_message(message: dict):
    if message.get("type") != "text":
        return
    text = (message.get("text") or {}).get("body", "").strip()
    if not text:
        return

    # Group mode is gated because Meta's official Groups API is eligibility-restricted.
    group_id = message.get("group_id")
    is_group = bool(group_id)
    if is_group and not config.WHATSAPP_GROUPS_ENABLED:
        log.info("Ignoring group message: group support is disabled")
        return
    recipient = group_id if is_group else message.get("from")
    if not recipient:
        return

    if text.lower() in {"/start", "start", "hi", "hello", "menu", "help"}:
        reply = (
            "🍿 Welcome to WhatsApp Movie Bot!\n\n"
            "Send a movie or TV-series name to search the catalogue.\n"
            "Example: Interstellar or Breaking Bad"
        )
    else:
        try:
            reply = format_results(text, await asyncio.to_thread(search_catalogue, text))
        except Exception:
            log.exception("Catalogue search failed")
            reply = "Sorry, search is temporarily unavailable. Please try again later."
    await send_text(recipient, reply, group=is_group)

@app.post("/webhook")
async def receive_webhook(request: Request):
    raw = await request.body()
    if not verify_signature(raw, request.headers.get("X-Hub-Signature-256", "")):
        raise HTTPException(status_code=401, detail="Invalid webhook signature")
    try:
        payload = await request.json()
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid JSON")

    if payload.get("object") != "whatsapp_business_account":
        return {"ok": True}
    for entry in payload.get("entry", []):
        for change in entry.get("changes", []):
            for message in change.get("value", {}).get("messages", []):
                try:
                    await handle_message(message)
                except WhatsAppError:
                    log.exception("Could not send WhatsApp reply")
                except Exception:
                    log.exception("Failed to process incoming WhatsApp message")
    return {"ok": True}
