import logging
from telethon import TelegramClient
from telethon.tl.types import ChatBannedRights
from telethon.tl.functions.channels import EditBannedRequest

logger = logging.getLogger(__name__)

async def mute_user(client: TelegramClient, chat_id: int, user_id: int) -> bool:
    """
    Silencia completamente a un usuario en un grupo.
    Aplica ChatBannedRights bloqueando el envío de mensajes.
    """
    try:
        # Definimos los derechos de restricción (True significa bloqueado)
        banned_rights = ChatBannedRights(
            until_date=None,  # Para siempre (o hasta que se libere)
            send_messages=True,
            send_media=True,
            send_stickers=True,
            send_gifs=True,
            send_games=True,
            send_inline=True,
            send_polls=True
        )
        
        await client(EditBannedRequest(
            channel=chat_id,
            participant=user_id,
            banned_rights=banned_rights
        ))
        logger.info(f"Usuario {user_id} muteado en chat {chat_id}")
        return True
    except Exception as e:
        logger.error(f"Error al mutear al usuario {user_id} en chat {chat_id}: {e}")
        return False

async def unmute_user(client: TelegramClient, chat_id: int, user_id: int) -> bool:
    """
    Restaura los permisos de escritura de un usuario en un grupo.
    Revoca todas las restricciones.
    """
    try:
        # Para liberar, ponemos False en lo que antes era True (o dejamos que herede del grupo)
        unbanned_rights = ChatBannedRights(
            until_date=None,
            send_messages=False,
            send_media=False,
            send_stickers=False,
            send_gifs=False,
            send_games=False,
            send_inline=False,
            send_polls=False
        )
        
        await client(EditBannedRequest(
            channel=chat_id,
            participant=user_id,
            banned_rights=unbanned_rights
        ))
        logger.info(f"Usuario {user_id} desmuteado en chat {chat_id}")
        return True
    except Exception as e:
        logger.error(f"Error al desmutear al usuario {user_id} en chat {chat_id}: {e}")
        return False
