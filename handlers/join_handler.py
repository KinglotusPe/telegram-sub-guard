import logging
from telethon import events, Button
from telethon.errors import MessageIdInvalidError, MessageDeleteForbiddenError
from utils.permissions import mute_user
from database import add_pending_user, get_pending_user, remove_pending_user
import config

logger = logging.getLogger(__name__)

async def handle_user_join(event: events.ChatAction.Event):
    """
    Handler disparado cuando uno o más usuarios entran al grupo.
    Aplica mute preventivo y envía el mensaje de bienvenida y verificación.
    """
    logger.info(f"ChatAction Event detectado en chat: {event.chat_id}")
    
    # Ignoramos el grupo principal aquí porque lo manejaremos con el handler RAW (para no duplicar)
    if event.chat_id == config.MAIN_GROUP_ID:
        return
        
    # 1. Ignorar si es un canal de difusión (broadcast) donde no se puede chatear.
    # Restringir a usuarios en canales mediante EditBannedRequest causa su expulsión en la API de Telegram.
    if event.is_channel and not event.is_group:
        logger.info(f"Ignorando unión en canal de difusión: {event.chat_id}")
        return

    # 2. Ignorar si el chat es un canal obligatorio/patrocinador configurado en la app.
    required_ids = []
    for ch in config.REQUIRED_CHANNELS:
        try:
            required_ids.append(int(ch))
        except ValueError:
            pass
            
    if event.chat_id in required_ids:
        logger.info(f"Ignorando unión en canal obligatorio patrocinado: {event.chat_id}")
        return
        
    # Verificamos si el evento es que alguien se unió al grupo
    if event.user_joined or event.user_added:
        # event.users puede traer a varios si se agregaron de golpe
        for user in event.users:
            if user.bot:
                continue # Ignorar otros bots
            
            user_id = user.id
            chat_id = event.chat_id
            first_name = getattr(user, 'first_name', 'Usuario')
            
            # 1. Aplicamos el silencio (mute) inmediato
            muted = await mute_user(event.client, chat_id, user_id)
            
            if muted:
                # 2. Preparamos el mensaje interactivo
                text = (
                    f"[{first_name}](tg://user?id={user_id}) 🚨🚨\n"
                    f"Has sido silenciado temporalmente.\n\n"
                    f"Para recuperar el permiso de escribir:\n"
                    f"1) Únete a todos los grupos/canales obligatorios.\n"
                    f"2) Pulsa Ya me Uni en este mismo mensaje.\n\n"
                    f"¿Dudas? Pulsa Cómo funciona para ver instrucciones detalladas."
                )
                
                buttons = [
                    [Button.url("Unirme a los grupos obligatorios", config.FOLDER_URL)],
                    [Button.inline("Ya me Uni desmutearme", data=f"verify_{user_id}")],
                    [Button.inline("Cómo funciona", data=f"help_{user_id}")]
                ]
                
                try:
                    try:
                        msg = await event.client.send_message(
                            chat_id,
                            text,
                            buttons=buttons,
                            reply_to=event.action_message.id if event.action_message else 1
                        )
                    except Exception as reply_err:
                        logger.warning(f"Error al enviar mensaje de bienvenida con reply_to a {user_id}, reintentando sin reply_to: {reply_err}")
                        msg = await event.client.send_message(
                            chat_id,
                            text,
                            buttons=buttons
                        )
                    await add_pending_user(user_id, chat_id, msg.id)
                    logger.info(f"Mensaje de bienvenida enviado a {user_id} y guardado en DB")
                except Exception as e:
                    logger.error(f"No se pudo enviar mensaje de bienvenida a {user_id}: {e}")
                    
    elif event.user_left:
        # Si el usuario se va del grupo, limpiamos su mensaje de bienvenida para no hacer spam
        user_id = event.user.id if event.user else event.user_id
        chat_id = event.chat_id
        
        pending_user = await get_pending_user(user_id)
        if pending_user:
            last_message_id = pending_user['last_message_id']
            if last_message_id:
                try:
                    await event.client.delete_messages(chat_id, last_message_id)
                    logger.info(f"Mensaje de bienvenida borrado porque {user_id} abandonó el grupo.")
                except (MessageIdInvalidError, MessageDeleteForbiddenError):
                    pass
            await remove_pending_user(user_id)

def register_join_handler(client):
    """
    Registra el handler en el cliente.
    """
    # El handler normal maneja otros eventos si hace falta, pero excluye el grupo principal
    client.add_event_handler(handle_user_join, events.ChatAction)
    
    # Handler RAW de nivel ultra-bajo para no perder nunca a ningún usuario en el grupo principal
    from telethon.tl.types import UpdateChannelParticipant
    
    async def raw_join_handler(event):
        if not isinstance(event, UpdateChannelParticipant):
            return
            
        chat_id = int(f"-100{event.channel_id}")
        if chat_id != config.MAIN_GROUP_ID:
            return
            
        prev_p = getattr(event, 'prev_participant', None)
        new_p = getattr(event, 'new_participant', None)
        
        from telethon.tl.types import ChannelParticipantLeft
        
        # Determinar si estaba fuera del grupo ANTES del evento
        prev_is_out = (
            prev_p is None or 
            isinstance(prev_p, ChannelParticipantLeft) or 
            getattr(prev_p, 'left', False)
        )
        
        # Determinar si está fuera del grupo DESPUÉS del evento
        new_is_out = (
            new_p is None or 
            isinstance(new_p, ChannelParticipantLeft) or 
            getattr(new_p, 'left', False)
        )
        
        # Si antes estaba fuera y ahora está dentro = SE UNIÓ
        is_join = prev_is_out and not new_is_out
        
        # Si antes estaba dentro y ahora está fuera = SALIÓ
        is_leave = not prev_is_out and new_is_out
        
        # Si se unió verdaderamente (no es un cambio de permisos)
        if is_join:
            user_id = event.user_id
            logger.info(f"RAW Event: Usuario {user_id} detectado uniéndose.")
            try:
                user = await client.get_entity(user_id)
                if getattr(user, 'bot', False):
                    return
                first_name = getattr(user, 'first_name', 'Usuario')
                
                muted = await mute_user(client, chat_id, user_id)
                if muted:
                    text = (
                        f"[{first_name}](tg://user?id={user_id}) 🚨🚨\n"
                        f"Has sido silenciado temporalmente.\n\n"
                        f"Para recuperar el permiso de escribir:\n"
                        f"1) Únete a todos los grupos/canales obligatorios.\n"
                        f"2) Pulsa Ya me Uni en este mismo mensaje.\n\n"
                        f"¿Dudas? Pulsa Cómo funciona para ver instrucciones detalladas."
                    )
                    buttons = [
                        [Button.url("Unirme a los grupos obligatorios", config.FOLDER_URL)],
                        [Button.inline("Ya me Uni desmutearme", data=f"verify_{user_id}")],
                        [Button.inline("Cómo funciona", data=f"help_{user_id}")]
                    ]
                    
                    try:
                        msg = await client.send_message(
                            chat_id,
                            text,
                            buttons=buttons,
                            reply_to=1  # Forzar envío al tema # General (ID 1)
                        )
                    except Exception as reply_err:
                        logger.warning(f"Error al enviar mensaje RAW con reply_to=1 a {user_id}, reintentando sin reply_to: {reply_err}")
                        msg = await client.send_message(
                            chat_id,
                            text,
                            buttons=buttons
                        )
                    await add_pending_user(user_id, chat_id, msg.id)
                    logger.info(f"Mensaje de bienvenida enviado (RAW) a {user_id}")
            except Exception as e:
                logger.error(f"Error en RAW join para {user_id}: {e}")
                
        # Si salió verdaderamente
        elif is_leave:
            user_id = event.user_id
            pending_user = await get_pending_user(user_id)
            if pending_user:
                last_message_id = pending_user['last_message_id']
                if last_message_id:
                    try:
                        await client.delete_messages(chat_id, last_message_id)
                        logger.info(f"Mensaje borrado (RAW) porque {user_id} abandonó.")
                    except:
                        pass
                await remove_pending_user(user_id)

    client.add_event_handler(raw_join_handler, events.Raw(types=UpdateChannelParticipant))
