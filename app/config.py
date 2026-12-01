import os
from dotenv import load_dotenv

load_dotenv()

def csv_env(name: str, default: str) -> list[str]:
    return [part.strip() for part in os.getenv(name, default).split(",") if part.strip()]

WHATSAPP_ACCESS_TOKEN = os.getenv("WHATSAPP_ACCESS_TOKEN", "")
WHATSAPP_PHONE_NUMBER_ID = os.getenv("WHATSAPP_PHONE_NUMBER_ID", "")
WHATSAPP_VERIFY_TOKEN = os.getenv("WHATSAPP_VERIFY_TOKEN", "")
WHATSAPP_APP_SECRET = os.getenv("WHATSAPP_APP_SECRET", "")
WHATSAPP_GRAPH_API_VERSION = os.getenv("WHATSAPP_GRAPH_API_VERSION", "v23.0")
MONGODB_URI = os.getenv("MONGODB_URI", os.getenv("FILES_DATABASE_URL", ""))
SECOND_MONGODB_URI = os.getenv("SECOND_MONGODB_URI", os.getenv("SECOND_FILES_DATABASE_URL", ""))
MONGODB_DATABASE = os.getenv("MONGODB_DATABASE", os.getenv("DATABASE_NAME", "Cluster0"))
MONGODB_COLLECTION = os.getenv("MONGODB_COLLECTION", os.getenv("COLLECTION_NAME", "Files"))
MONGODB_SEARCH_FIELDS = csv_env("MONGODB_SEARCH_FIELDS", "file_name,caption,title,name")
MAX_RESULTS = max(1, min(int(os.getenv("MAX_RESULTS", "5")), 10))
WHATSAPP_GROUPS_ENABLED = os.getenv("WHATSAPP_GROUPS_ENABLED", "false").lower() == "true"
PORT = int(os.getenv("PORT", "8000"))
