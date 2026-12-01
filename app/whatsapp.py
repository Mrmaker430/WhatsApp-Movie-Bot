import httpx
from app import config

class WhatsAppError(RuntimeError):
    pass

def _messages_url():
    if not config.WHATSAPP_ACCESS_TOKEN or not config.WHATSAPP_PHONE_NUMBER_ID:
        raise WhatsAppError("WhatsApp API credentials are not configured")
    return (
        f"https://graph.facebook.com/{config.WHATSAPP_GRAPH_API_VERSION}/"
        f"{config.WHATSAPP_PHONE_NUMBER_ID}/messages"
    )

def _headers():
    return {"Authorization": f"Bearer {config.WHATSAPP_ACCESS_TOKEN}"}

async def _send(to: str, payload: dict) -> None:
    async with httpx.AsyncClient(timeout=20) as client:
        response = await client.post(_messages_url(), json=payload, headers=_headers())
    if response.is_error:
        raise WhatsAppError(f"WhatsApp API error {response.status_code}: {response.text[:500]}")

async def send_text(to: str, text: str, *, group: bool = False) -> None:
    if group and not config.WHATSAPP_GROUPS_ENABLED:
        raise WhatsAppError("WhatsApp group messaging is disabled")
    payload = {
        "messaging_product": "whatsapp",
        "recipient_type": "group" if group else "individual",
        "to": to,
        "type": "text",
        "text": {"preview_url": True, "body": text[:4096]},
    }
    await _send(to, payload)

async def send_image(to: str, image_url: str, caption: str = "", *, group: bool = False) -> None:
    if group and not config.WHATSAPP_GROUPS_ENABLED:
        raise WhatsAppError("WhatsApp group messaging is disabled")
    payload = {
        "messaging_product": "whatsapp",
        "recipient_type": "group" if group else "individual",
        "to": to,
        "type": "image",
        "image": {"link": image_url, "caption": caption[:1024]},
    }
    await _send(to, payload)
