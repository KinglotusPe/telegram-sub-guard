import logging
from telethon import TelegramClient
from telethon.tl.functions.channels import GetParticipantRequest
from telethon.tl.types import ChannelParticipant, ChannelParticipantAdmin, ChannelParticipantCreator
import config

logger = logging.getLogger(__name__)

async def is_user_in_channel(client: TelegramClient, channel_id: str, user_id: int) -> bool:
    """
    Verifica si un usuario específico es miembro de un canal/grupo dado.
    """
    try:
        # Intentar convertir a int si es un ID numérico para que Telethon no lo interprete como string/username
        try:
            channel_entity = int(channel_id)
        except ValueError:
            channel_entity = channel_id
            
        participant = await client(GetParticipantRequest(channel=channel_entity, participant=user_id))
        
        # Si la consulta es exitosa y obtenemos el participante, significa que está dentro.
        # Podría ser un participante normal, admin o creador.
        if participant and hasattr(participant, 'participant'):
            return True
        return False
    except ValueError:
        # Usualmente ocurre si el canal no existe, no es accesible o el entity no se encuentra
        logger.warning(f"No se pudo acceder al canal {channel_id}. Puede que el bot no esté agregado allí o el ID/Username sea incorrecto.")
        return False
    except Exception as e:
        # El error telethon.errors.UserNotParticipantError (UserNotParticipantError) se dispara si el usuario NO es miembro
        if 'USER_NOT_PARTICIPANT' in str(e).upper():
            return False
        logger.error(f"Error al verificar membresía de {user_id} en {channel_id}: {e}")
        return False

async def verify_all_memberships(client: TelegramClient, user_id: int) -> tuple[bool, list[str]]:
    """
    Itera sobre la lista de canales obligatorios y verifica la membresía del usuario en cada uno.
    Retorna un booleano (True si está en todos) y una lista de los canales faltantes.
    """
    if not config.REQUIRED_CHANNELS:
        # Si no hay canales configurados, por defecto pasa.
        return True, []
        
    missing_channels = []
    
    for channel in config.REQUIRED_CHANNELS:
        is_member = await is_user_in_channel(client, channel, user_id)
        if not is_member:
            missing_channels.append(channel)
            
    all_joined = len(missing_channels) == 0
    return all_joined, missing_channels
