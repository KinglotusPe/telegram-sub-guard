import asyncio
import logging
from telethon import TelegramClient, Button
from telethon.errors import MessageIdInvalidError, MessageDeleteForbiddenError
from database import get_users_to_remind, update_reminder, get_expired_users, remove_pending_user
import config

logger = logging.getLogger(__name__)

async def reminder_loop(client: TelegramClient):
    """
    Bucle infinito que revisa la base de datos cada 30 minutos.
    Si encuentra usuarios expirados (ej. pasaron 48h), los expulsa.
    Si encuentra usuarios que necesitan recordatorio (pasaron 24h), les envía un mensaje.
    """
    logger.info("Bucle de recordatorios e inicio de auto-kick iniciado.")
    
    while True:
        try:
            # 1. Procesar usuarios expirados (Auto-Kick)
            expired_users = await get_expired_users(hours=config.AUTO_KICK_HOURS)
            for row in expired_users:
                user_id = row['user_id']
                chat_id = row['chat_id']
                last_message_id = row['last_message_id']
                
                # Seguridad: Solo aplicar auto-kick si es el grupo principal.
                # Previene expulsar usuarios de canales patrocinadores por registros residuales.
                if chat_id != config.MAIN_GROUP_ID:
                    logger.warning(f"Omitiendo auto-kick de usuario {user_id} en chat {chat_id} (no es el grupo principal).")
                    await remove_pending_user(user_id)
                    continue
                
                try:
                    logger.info(f"Usuario {user_id} supero las {config.AUTO_KICK_HOURS} horas sin verificar. Expulsando...")
                    # Intentamos expulsar del grupo (kick)
                    await client.kick_participant(chat_id, user_id)
                    logger.info(f"Usuario {user_id} expulsado exitosamente de {chat_id}")
                    
                    # Intentamos borrar el mensaje anterior de bienvenida para no saturar
                    if last_message_id:
                        try:
                            await client.delete_messages(chat_id, last_message_id)
                        except (MessageIdInvalidError, MessageDeleteForbiddenError):
                            pass
                    
                    # Remover de la base de datos
                    await remove_pending_user(user_id)
                except Exception as ex:
                    logger.error(f"No se pudo aplicar auto-kick al usuario {user_id} en {chat_id}: {ex}")
                    # Si la entidad no existe o no tenemos acceso, limpiamos la DB para evitar bucles infinitos de log
                    err_msg = str(ex).lower()
                    if "entity" in err_msg or "not found" in err_msg or "privileges" in err_msg or "permission" in err_msg:
                        await remove_pending_user(user_id)
                        logger.info(f"Usuario {user_id} removido de la base de datos por error insalvable de entidad/permisos.")
                
                await asyncio.sleep(1) # Pausa breve para evitar flood
                
            # 2. Procesar recordatorios normales (usuarios que llevan 24 horas)
            users_to_remind = await get_users_to_remind(hours=24)
            for row in users_to_remind:
                user_id = row['user_id']
                chat_id = row['chat_id']
                last_message_id = row['last_message_id']
                
                # Seguridad: Solo enviar recordatorios si es el grupo principal.
                if chat_id != config.MAIN_GROUP_ID:
                    logger.warning(f"Omitiendo recordatorio a usuario {user_id} en chat {chat_id} (no es el grupo principal).")
                    await remove_pending_user(user_id)
                    continue
                
                try:
                    # 1. Intentamos borrar el mensaje anterior para no hacer SPAM
                    if last_message_id:
                        try:
                            await client.delete_messages(chat_id, last_message_id)
                        except (MessageIdInvalidError, MessageDeleteForbiddenError):
                            pass # Si ya se borró o no se puede, lo ignoramos
                    
                    # 2. Obtenemos el nombre del usuario para etiquetarlo
                    try:
                        user_entity = await client.get_entity(user_id)
                        first_name = getattr(user_entity, 'first_name', 'Usuario')
                    except Exception:
                        first_name = "Usuario"
                        
                    # 3. Enviamos el nuevo recordatorio
                    text = (
                        f"🔔 [{first_name}](tg://user?id={user_id})\n"
                        f"Aún estás silenciado. Han pasado 24 horas y no te has unido a los grupos requeridos.\n\n"
                        f"Para poder escribir:\n"
                        f"1) Únete a la carpeta.\n"
                        f"2) Pulsa Ya me Uni desmutearme."
                    )
                    
                    buttons = [
                        [Button.url("Unirme a los grupos obligatorios", config.FOLDER_URL)],
                        [Button.inline("Ya me Uni desmutearme", data=f"verify_{user_id}")],
                        [Button.inline("Cómo funciona", data=f"help_{user_id}")]
                    ]
                    
                    try:
                        new_msg = await client.send_message(
                            chat_id, 
                            text, 
                            buttons=buttons,
                            reply_to=1 if chat_id == config.MAIN_GROUP_ID else None
                        )
                    except Exception as reply_err:
                        logger.warning(f"Error al enviar recordatorio con reply_to, reintentando sin reply: {reply_err}")
                        new_msg = await client.send_message(
                            chat_id, 
                            text, 
                            buttons=buttons
                        )
                    
                    # 4. Actualizamos la base de datos con el nuevo ID de mensaje y reiniciamos el reloj
                    await update_reminder(user_id, new_msg.id)
                    logger.info(f"Recordatorio enviado a {user_id} en {chat_id}")
                    
                except Exception as e:
                    logger.error(f"No se pudo enviar recordatorio a {user_id}: {e}")
                    # Si no tenemos permisos en ese chat o la entidad es inválida, limpiamos la DB
                    err_msg = str(e).lower()
                    if "entity" in err_msg or "not found" in err_msg or "privileges" in err_msg or "permission" in err_msg:
                        await remove_pending_user(user_id)
                        logger.info(f"Usuario {user_id} removido de la base de datos por error al enviar recordatorio.")
                
                # Pequeña pausa para no floodear la API si hay muchos
                await asyncio.sleep(2)
                
        except Exception as e:
            logger.error(f"Error en el bucle de recordatorios: {e}")
            
        # Esperamos 30 minutos antes de volver a revisar la base de datos
        await asyncio.sleep(1800)
