import logging
from telethon import events
from config import OWNER_IDS

logger = logging.getLogger(__name__)

async def handle_private_message(event: events.NewMessage.Event):
    """
    Intercepta cualquier mensaje en el chat privado y lo ignora silenciosamente
    a menos que sea uno de los dueños del bot.
    """
    if event.sender_id in OWNER_IDS:
        return # Dejar pasar para que lo atrape el admin_handler
        
    logger.info(f"Mensaje privado ignorado del usuario {event.sender_id}")
    # Detenemos la propagación para que ningún otro handler (si se agregan en el futuro) lo procese.
    raise events.StopPropagation

def register_private_handler(client):
    """
    Registra el handler para bloquear mensajes privados.
    """
    # func=lambda e: e.is_private asegura que solo atrape chats privados (DMs)
    client.add_event_handler(handle_private_message, events.NewMessage(func=lambda e: e.is_private))
