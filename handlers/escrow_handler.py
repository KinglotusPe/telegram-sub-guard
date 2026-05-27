import logging
import re
import re
from telethon import events
import config

logger = logging.getLogger(__name__)

# Expresión regular para detectar: /tratoadmin, o las palabras exactas "trato admin", "admin", "trato"
# \b significa límite de palabra, (?i) lo hace insensible a mayúsculas/minúsculas.
PATTERN = re.compile(r'(?i)(^/tratoadmin\b|\btrato admin\b|\badmin\b|\btrato\b)')

async def handle_escrow_recommendation(event: events.NewMessage.Event):
    """
    Detecta menciones a tratos o admins y envía una recomendación elegante
    para usar un intermediario. Solo funciona en grupos.
    """
    # Si es chat privado o no es el grupo principal, lo ignoramos
    if event.is_private or event.chat_id != config.MAIN_GROUP_ID:
        return
        
    mensaje_elegante = (
        "📢 𝙁𝙇𝙊𝙒𝙋𝙀𝙍𝙐 – 𝙏𝙍𝘼𝙏𝙊 𝘼𝘿𝙈𝙄𝙉𝙄𝙎𝙏𝙍𝘼𝙏𝙄𝙑𝙊\n\n"
        "📄 𝙏𝙍𝘼𝙏𝙊 𝘼𝘿𝙈𝙄𝙉𝙄𝙎𝙏𝙍𝘼𝙏𝙄𝙑𝙊 – 𝙂𝙪𝙞𝙖 𝙍𝙖𝙥𝙞𝙙𝙖 𝙮 𝙎𝙚𝙜𝙪𝙧𝙖:\n"
        "𝙀𝙨 𝙪𝙣 𝙞𝙣𝙩𝙚𝙧𝙢𝙚𝙙𝙞𝙖𝙧𝙞𝙤 𝙨𝙚𝙜𝙪𝙧𝙤 𝙚𝙣𝙩𝙧𝙚 𝙘𝙤𝙢𝙥𝙧𝙖𝙙𝙤𝙧 𝙮 𝙫𝙚𝙣𝙙𝙚𝙙𝙤𝙧 𝙥𝙖𝙧𝙖 𝙚𝙫𝙞𝙩𝙖𝙧 𝙚𝙨𝙩𝙖𝙛𝙖𝙨.\n\n"
        "🔐 𝙁𝙪𝙣𝙘𝙞𝙤𝙣𝙖 𝙖𝙨𝙞:\n\n"
        "1) 𝘾𝙤𝙣𝙩𝙖𝙘𝙩𝙖 𝙖 𝙪𝙣 𝙞𝙣𝙩𝙚𝙧𝙢𝙚𝙙𝙞𝙖𝙧𝙞𝙤 𝙖𝙪𝙩𝙤𝙧𝙞𝙯𝙖𝙙𝙤\n"
        "2) 𝘾𝙧𝙚𝙖 𝙪𝙣 𝙜𝙧𝙪𝙥𝙤 𝙘𝙤𝙣 𝙘𝙤𝙢𝙥𝙧𝙖𝙙𝙤𝙧, 𝙫𝙚𝙣𝙙𝙚𝙙𝙤𝙧 𝙚 𝙞𝙣𝙩𝙚𝙧𝙢𝙚𝙙𝙞𝙖𝙧𝙞𝙤\n"
        "3) 𝙎𝙚 𝙚𝙭𝙥𝙡𝙞𝙘𝙖𝙣 𝙡𝙤𝙨 𝙩𝙚𝙧𝙢𝙞𝙣𝙤𝙨\n"
        "4) 𝙀𝙡 𝙘𝙤𝙢𝙥𝙧𝙖𝙙𝙤𝙧 𝙥𝙖𝙜𝙖 𝙖𝙡 𝙞𝙣𝙩𝙚𝙧𝙢𝙚𝙙𝙞𝙖𝙧𝙞𝙤 (𝙚𝙟. 𝙔𝙖𝙥𝙚)\n"
        "5) 𝙎𝙞 𝙩𝙤𝙙𝙤 𝙚𝙨𝙩𝙖 𝙗𝙞𝙚𝙣, 𝙨𝙚 𝙡𝙞𝙗𝙚𝙧𝙖 𝙚𝙡 𝙥𝙖𝙜𝙤 𝙖𝙡 𝙫𝙚𝙣𝙙𝙚𝙙𝙤𝙧\n\n"
        "⚠️ 𝙎𝙞 𝙣𝙤 𝙨𝙚 𝙘𝙤𝙣𝙘𝙧𝙚𝙩𝙖 𝙡𝙖 𝙫𝙚𝙣𝙩𝙖, 𝙨𝙚 𝙙𝙚𝙫𝙪𝙚𝙡𝙫𝙚 𝙚𝙡 𝙙𝙞𝙣𝙚𝙧𝙤 𝙖𝙡 𝙘𝙤𝙢𝙥𝙧𝙖𝙙𝙤𝙧 𝙘𝙤𝙣 𝙪𝙣 10% 𝙙𝙚 𝙘𝙤𝙢𝙞𝙨𝙞𝙤𝙣.\n"
        "⏳ 𝙎𝙞 𝙣𝙖𝙙𝙞𝙚 𝙧𝙚𝙨𝙥𝙤𝙣𝙙𝙚, 𝙩𝙚𝙣 𝙥𝙖𝙘𝙞𝙚𝙣𝙘𝙞𝙖.\n\n"
        "👤 𝙄𝙣𝙩𝙚𝙧𝙢𝙚𝙙𝙞𝙖𝙧𝙞𝙤 𝙖𝙪𝙩𝙤𝙧𝙞𝙯𝙖𝙙𝙤:\n"
        "@TU_INTERMEDIARIO 🆔 TU_ID_INTERMEDIARIO\n\n"
        "💡 𝘾𝙤𝙣𝙨𝙚𝙟𝙤: 𝙐𝙨𝙖 𝙨𝙞𝙚𝙢𝙥𝙧𝙚 𝙚𝙡 𝙏𝙧𝙖𝙩𝙤 𝘼𝙙𝙢𝙞𝙣, 𝙞𝙣𝙘𝙡𝙪𝙨𝙤 𝙥𝙖𝙧𝙖 𝙘𝙤𝙢𝙥𝙧𝙖𝙨 𝙥𝙚𝙦𝙪𝙚𝙣𝙖𝙨.\n"
        "🔒 ¡𝙃𝙖𝙜𝙖𝙢𝙤𝙨 𝙙𝙚 𝙁𝙡𝙤𝙬𝙋𝙚𝙧𝙪 𝙪𝙣 𝙡𝙪𝙜𝙖𝙧 𝙢𝙖𝙨 𝙨𝙚𝙜𝙪𝙧𝙤 𝙥𝙖𝙧𝙖 𝙩𝙤𝙙𝙤𝙨!"
    )
    
    # Responder al usuario que detonó la palabra
    await event.reply(mensaje_elegante)
    logger.info(f"Mensaje de Trato Admin enviado en el grupo {event.chat_id}")

def register_escrow_handler(client):
    """
    Registra el handler en el cliente.
    """
    client.add_event_handler(handle_escrow_recommendation, events.NewMessage(pattern=PATTERN))
