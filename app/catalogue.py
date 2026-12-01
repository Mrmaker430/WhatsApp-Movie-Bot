import re
from functools import lru_cache
from pymongo import MongoClient
from pymongo.errors import PyMongoError
from app import config

@lru_cache(maxsize=1)
def get_collection():
    if not config.MONGODB_URI:
        raise RuntimeError("MONGODB_URI is not configured")
    client = MongoClient(config.MONGODB_URI, serverSelectionTimeoutMS=8000)
    client.admin.command("ping")
    return client[config.MONGODB_DATABASE][config.MONGODB_COLLECTION]

def search_catalogue(query: str) -> list[dict]:
    query = query.strip()
    if len(query) < 2:
        return []
    pattern = re.compile(re.escape(query), re.IGNORECASE)
    criteria = [{field: pattern} for field in config.MONGODB_SEARCH_FIELDS]
    try:
        docs = list(get_collection().find({"$or": criteria}).limit(config.MAX_RESULTS))
    except PyMongoError as exc:
        raise RuntimeError("Could not query the MongoDB catalogue") from exc

    results = []
    for doc in docs:
        title = next((str(doc.get(k)).strip() for k in ("title", "file_name", "name") if doc.get(k)), "Untitled")
        item = {"title": title}
        for key in ("year", "type", "media_type", "overview", "poster", "url", "detail_url"):
            value = doc.get(key)
            if value is not None and isinstance(value, (str, int, float)):
                item[key] = str(value)
        results.append(item)
    return results
