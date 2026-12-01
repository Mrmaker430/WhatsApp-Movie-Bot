import httpx
from app import config

class WhatsAppError(RuntimeError):
    pass

async def send_text(to: str, text: str, *, group: bool = False) -> None:
    if not config.WHATSAPP_ACCESS_TOKEN or not config.WHATSAPP_PHONE_NUMBER_ID:
        raise WhatsAppError("WhatsApp API credentials are not configured")
    if group and not config.WHATSAPP_GROUPS_ENABLED:
        raise WhatsAppError("WhatsApp group messaging is disabled")
    url = (
        f"https://graph.facebook.com/{config.WHATSAPP_GRAPH_API_VERSION}/"
        f"{config.WHATSAPP_PHONE_NUMBER_ID}/messages"
    )
    payload = {
        "messaging_product": "whatsapp",
        "recipient_type": "group" if group else "individual",
        "to": to,
        "type": "text",
        "text": {"preview_url": True, "body": text[:4096]},
    }
    headers = {"Authorization": f"Bearer {config.WHATSAPP_ACCESS_TOKEN}"}
    async with httpx.AsyncClient(timeout=20) as client:
        response = await client.post(url, json=payload, headers=headers)
    if response.is_error:
        raise WhatsAppError(f"WhatsApp API error {response.status_code}: {response.text[:500]}")
