import re
from functools import lru_cache
from pymongo import MongoClient
from pymongo.errors import PyMongoError
from app import config

@lru_cache(maxsize=1)
def get_collections():
    if not config.MONGODB_URI:
        raise RuntimeError("MONGODB_URI (or FILES_DATABASE_URL) is not configured")
    primary_client = MongoClient(config.MONGODB_URI, serverSelectionTimeoutMS=8000)
    primary_client.admin.command("ping")
    primary = primary_client[config.MONGODB_DATABASE][config.MONGODB_COLLECTION]
    secondary = None
    if config.SECOND_MONGODB_URI:
        secondary_client = MongoClient(config.SECOND_MONGODB_URI, serverSelectionTimeoutMS=8000)
        secondary_client.admin.command("ping")
        secondary = secondary_client[config.MONGODB_DATABASE][config.MONGODB_COLLECTION]
    return primary, secondary

def search_catalogue(query: str) -> list[dict]:
    query = query.strip()
    if len(query) < 2:
        return []
    pattern = re.compile(re.escape(query), re.IGNORECASE)
    criteria = [{field: pattern} for field in config.MONGODB_SEARCH_FIELDS]
    try:
        primary, secondary = get_collections()
        docs = list(primary.find({"$or": criteria}).limit(config.MAX_RESULTS))
        seen = {str(doc.get("_id")) for doc in docs}
        if secondary is not None and len(docs) < config.MAX_RESULTS:
            extra = secondary.find({"$or": criteria}).limit(config.MAX_RESULTS - len(docs))
            for doc in extra:
                key = str(doc.get("_id"))
                if key not in seen:
                    docs.append(doc)
                    seen.add(key)
    except PyMongoError as exc:
        raise RuntimeError("Could not query the MongoDB catalogue") from exc

    results = []
    for doc in docs[:config.MAX_RESULTS]:
        title = next((str(doc.get(k)).strip() for k in ("title", "file_name", "name") if doc.get(k)), "Untitled")
        item = {"title": title}
        for key in ("year", "type", "media_type", "overview", "poster", "url", "detail_url",
                    "imdb_rating", "imdb_id", "genre", "language", "runtime"):
            value = doc.get(key)
            if value is not None and isinstance(value, (str, int, float)):
                item[key] = str(value)
        # Accept explicit per-quality URLs only; never turn Telegram file IDs into download links.
        for key in ("qualities", "download_links"):
            value = doc.get(key)
            if isinstance(value, dict):
                item["qualities"] = {
                    str(quality): str(url) for quality, url in value.items()
                    if isinstance(url, str) and url.startswith(("https://", "http://"))
                }
                break
        results.append(item)
    return results
