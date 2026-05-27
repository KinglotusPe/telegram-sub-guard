import os
import logging
from dotenv import load_dotenv, set_key

# Configuración básica del logger
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

ENV_PATH = os.path.join(os.path.dirname(__file__), '.env')

# Cargar variables desde el archivo .env
load_dotenv(ENV_PATH)

# Variables de configuración extraídas del .env con validación básica
raw_token = os.getenv("BOT_TOKEN")
raw_id = os.getenv("API_ID")
raw_hash = os.getenv("API_HASH")

if not all([raw_token, raw_id, raw_hash]):
    logger.error("Faltan variables críticas en el archivo .env (BOT_TOKEN, API_ID, API_HASH)")
    exit(1)

BOT_TOKEN: str = str(raw_token)
API_ID: int = int(raw_id) if raw_id else 0
API_HASH: str = str(raw_hash)

def get_owner_ids():
    raw = os.getenv("OWNER_ID", "")
    ids = []
    if raw:
        for val in raw.split(","):
            val = val.strip()
            if val:
                try:
                    ids.append(int(val))
                except ValueError:
                    logger.warning(f"ID de dueño invalido en .env: {val}")
    return ids

OWNER_IDS = get_owner_ids()
OWNER_ID = OWNER_IDS[0] if OWNER_IDS else 0
MAIN_GROUP_ID = int(os.getenv("MAIN_GROUP_ID", "0"))
AUTO_KICK_HOURS = int(os.getenv("AUTO_KICK_HOURS", "48"))

# Caché en memoria para los títulos de los canales
CHANNEL_TITLES = {}

def get_required_channels():
    raw = os.getenv("REQUIRED_CHANNELS", "")
    if raw:
        return [ch.strip() for ch in raw.split(",") if ch.strip()]
    return []

# Variables globales dinámicas
REQUIRED_CHANNELS = get_required_channels()
FOLDER_URL = os.getenv("FOLDER_URL", "https://t.me/addlist/PON_TU_LINK_AQUI")

logger.info(f"Cargados {len(REQUIRED_CHANNELS)} canales requeridos. Owner: {OWNER_ID}")

# --- Funciones Dinámicas para actualizar ---
def update_folder_url(new_url: str):
    global FOLDER_URL
    FOLDER_URL = new_url
    set_key(ENV_PATH, "FOLDER_URL", new_url)
    os.environ["FOLDER_URL"] = new_url

def add_required_channel(channel: str):
    global REQUIRED_CHANNELS
    if channel not in REQUIRED_CHANNELS:
        REQUIRED_CHANNELS.append(channel)
        new_val = ",".join(REQUIRED_CHANNELS)
        set_key(ENV_PATH, "REQUIRED_CHANNELS", new_val)
        os.environ["REQUIRED_CHANNELS"] = new_val

def remove_required_channel(channel: str):
    global REQUIRED_CHANNELS
    if channel in REQUIRED_CHANNELS:
        REQUIRED_CHANNELS.remove(channel)
        new_val = ",".join(REQUIRED_CHANNELS)
        set_key(ENV_PATH, "REQUIRED_CHANNELS", new_val)
        os.environ["REQUIRED_CHANNELS"] = new_val
