import asyncio
import hashlib
import hmac
import logging
from fastapi import FastAPI, Request, HTTPException
from fastapi.responses import PlainTextResponse
from app import config
from app.catalogue import search_catalogue
from app.whatsapp import send_text, send_image, WhatsAppError

logging.basicConfig(level=logging.INFO)
log = logging.getLogger("whatsapp-movie-bot")
app = FastAPI(title="WhatsApp Movie Bot", version="1.1.0")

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

def safe_url(value):
    return value if isinstance(value, str) and value.startswith(("https://", "http://")) else None

def format_movie(item: dict) -> str:
    title = item.get("title", "Untitled")
    year = item.get("year")
    heading = f"🎬 {title}" + (f" ({year})" if year else "")
    lines = [heading]
    rating = item.get("imdb_rating")
    if rating:
        lines.append(f"⭐ IMDb: {rating}/10")
    genre = item.get("genre")
    language = item.get("language")
    runtime = item.get("runtime")
    meta = [value for value in (genre, language, runtime) if value]
    if meta:
        lines.append(" | ".join(meta))
    overview = item.get("overview")
    if overview:
        lines.extend(["", overview[:700]])
    links = item.get("qualities") or {}
    if links:
        lines.extend(["", "📥 AVAILABLE DOWNLOADS"])
        for quality, url in links.items():
            lines.append(f"🎞️ {quality} — {url}")
    else:
        lines.extend(["", "📥 DOWNLOAD LINKS", "No direct quality links are stored for this title yet."])
    detail = safe_url(item.get("detail_url") or item.get("url"))
    if detail:
        lines.extend(["", f"More info: {detail}"])
    return "\n".join(lines)[:4096]

async def send_search_results(recipient: str, query: str, results: list[dict], *, group: bool = False):
    if not results:
        await send_text(recipient, f"🔎 No results found for: {query}\n\nTry another movie or series title.", group=group)
        return
    for item in results:
        poster = safe_url(item.get("poster"))
        if poster:
            caption = f"🎬 {item.get('title', 'Untitled')}"
            if item.get("year"):
                caption += f" ({item['year']})"
            await send_image(recipient, poster, caption[:1024], group=group)
        await send_text(recipient, format_movie(item), group=group)
    await send_text(recipient, "🔎 Search again by sending another movie or series title.", group=group)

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
        await send_text(recipient, reply, group=is_group)
        return
    try:
        results = await asyncio.to_thread(search_catalogue, text)
        await send_search_results(recipient, text, results, group=is_group)
    except Exception:
        log.exception("Catalogue search or WhatsApp reply failed")
        await send_text(recipient, "Sorry, search is temporarily unavailable. Please try again later.", group=is_group)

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
