# WhatsApp Movie Bot

An independent WhatsApp movie and TV-series search bot powered by the official Meta WhatsApp Cloud API. It searches a MongoDB catalogue and replies with matching titles. It does not depend on, or modify, Nova Filter Bot.

## Features
- Official WhatsApp webhook verification and incoming text handling.
- Movie and TV-series title search in MongoDB.
- Configurable database, collection, and title fields.
- Cinema Premium WhatsApp result layout with poster image, title, IMDb rating, metadata, overview, and explicit quality-specific HTTP(S) links when present.
- Docker and Render-ready deployment.

## WhatsApp limitations
Private-chat messaging uses the standard WhatsApp Cloud API. WhatsApp group messaging is not generally available to every Cloud API account. Meta restricts Groups API access and eligibility. Group mode is disabled by default. Enable it only after Meta has granted the official Groups API capability and you have configured its required webhook and permissions. This project does not use unofficial WhatsApp Web automation.

The bot sends catalogue information and links only. It cannot transfer Telegram file IDs to WhatsApp.

## Meta setup
1. Configure a Meta developer app and add the WhatsApp product.
2. Set up a WhatsApp Business phone number; obtain the Phone Number ID and access token.
3. Set the webhook callback URL to https://YOUR-SERVICE.onrender.com/webhook.
4. Set the same WHATSAPP_VERIFY_TOKEN in Meta and your service environment.
5. Subscribe the webhook to the messages field.
6. For production, use an appropriate long-lived access token and follow Meta's template and 24-hour customer-service-window rules.

## MongoDB catalogue
Set MONGODB_URI to your Atlas connection string. For compatibility with the existing Nova Filter Bot configuration, FILES_DATABASE_URL is also accepted as a fallback. Defaults match the inspected Nova Filter Bot schema: database Cluster0, collection Files, fields file_name,caption,title,name. Set SECOND_MONGODB_URI (or SECOND_FILES_DATABASE_URL) if you also use a second files database.

Example document:
    {
      "file_name": "Interstellar (2014) 1080p",
      "title": "Interstellar",
      "year": 2014,
      "type": "movie",
      "poster": "https://example.com/poster.jpg",
      "imdb_rating": "8.7",
      "genre": "Adventure, Drama, Sci-Fi",
      "language": "English",
      "overview": "A short movie synopsis.",
      "qualities": {
        "480p": "https://example.com/authorized-480p-link",
        "720p": "https://example.com/authorized-720p-link"
      },
      "url": "https://example.com/legal-info-page"
    }

The service can read the same MongoDB catalogue as your Telegram bot if the database and schema match. It does not need the Telegram bot process running.

## Environment variables
Copy .env.example to .env locally.

Required: WHATSAPP_ACCESS_TOKEN, WHATSAPP_PHONE_NUMBER_ID, WHATSAPP_VERIFY_TOKEN, MONGODB_URI.

Optional: WHATSAPP_APP_SECRET, WHATSAPP_GRAPH_API_VERSION (default v23.0), SECOND_MONGODB_URI, MONGODB_DATABASE, MONGODB_COLLECTION, MONGODB_SEARCH_FIELDS, MAX_RESULTS (default 5), WHATSAPP_GROUPS_ENABLED (default false), PORT.

## Run locally
    python -m venv .venv
    # Windows: .venv\Scripts\activate
    # Linux/macOS: source .venv/bin/activate
    pip install -r requirements.txt
    uvicorn app.main:app --host 0.0.0.0 --port 8000

Health check: GET /
Webhook: GET/POST /webhook

## Deploy on Render
Create a Web Service from this repository. Choose Docker (Dockerfile is included) or Python. For Python use build command pip install -r requirements.txt and start command uvicorn app.main:app --host 0.0.0.0 --port $PORT. Add the required environment variables in Render, then configure Meta's callback URL.

Never commit .env, access tokens, app secrets, or MongoDB credentials.


## Cinema Premium result format
Search results are sent as a poster image followed by a formatted message containing the title, year, IMDb rating, genre/language/runtime, overview, and quality-specific links. Add an optional `poster` URL and `qualities` (or `download_links`) object to a catalogue document. Only explicit HTTP(S) quality URLs are displayed. Telegram file IDs are never converted into WhatsApp download links. If a document has no quality URLs, the bot says that direct quality links are not stored yet.
