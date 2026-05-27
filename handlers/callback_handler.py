import logging
import time
from telethon import events
from utils.validators import verify_all_memberships
from utils.permissions import unmute_user
from database import remove_pending_user
import config

logger = logging.getLogger(__name__)

# Diccionario para controlar el spam de verificaciones (Rate-Limit)
LAST_VERIFY_ATTEMPTS = {}

async def handle_callback_query(event: events.CallbackQuery.Event):
    """
    Maneja el clic en los botones Inline
    """
    data = event.data.decode('utf-8')
    from telethon import Button
    
    if data.startswith("verify_") or data.startswith("help_") or data.startswith("back_"):
        action, target_user_id_str = data.split("_")
        target_user_id = int(target_user_id_str)
        clicker_user_id = event.sender_id
        
        # Validar que quien hace clic es el mismo al que se le pidió verificar
        if clicker_user_id != target_user_id:
            await event.answer("⚠️ Este botón no es para ti.", alert=True)
            return
            
        chat_id = event.chat_id
        
        if action == "verify":
            # 1. Control Anti-Spam (Rate Limit de 10 segundos)
            now = time.time()
            last_click = LAST_VERIFY_ATTEMPTS.get(target_user_id, 0)
            if now - last_click < 10:
                await event.answer("⏳ Por favor espera unos segundos antes de volver a verificar.", alert=True)
                return
            LAST_VERIFY_ATTEMPTS[target_user_id] = now
            
            is_verified, missing = await verify_all_memberships(event.client, target_user_id)
            
            if is_verified:
                unmuted = await unmute_user(event.client, chat_id, target_user_id)
                if unmuted:
                    await remove_pending_user(target_user_id)
                    await event.answer("✅ Verificación exitosa. ¡Ya puedes hablar!", alert=True)
                    try:
                        await event.edit("✅ Verificación exitosa. ¡Bienvenido y disfruta del grupo!", buttons=None)
                    except Exception as e:
                        logger.error(f"Error al editar mensaje: {e}")
                else:
                    await event.answer("❌ Ocurrió un error. Avisa a un administrador.", alert=True)
            else:
                # 2. Feedback detallado de canales/grupos faltantes
                missing_names = []
                for ch_id in missing:
                    # Intentar buscar en caché
                    name = config.CHANNEL_TITLES.get(str(ch_id))
                    if not name:
                        try:
                            # Si no está en caché, resolver entidad y guardar
                            entity_key = int(ch_id) if str(ch_id).replace('-','').isdigit() else ch_id
                            entity = await event.client.get_entity(entity_key)
                            name = getattr(entity, 'title', str(ch_id))
                            config.CHANNEL_TITLES[str(ch_id)] = name
                        except Exception:
                            name = str(ch_id)
                    missing_names.append(f"• {name}")
                
                missing_list = "\n".join(missing_names)
                await event.answer(f"❌ Aún no te has unido a los siguientes canales:\n\n{missing_list}", alert=True)
                
        elif action == "help":
            help_text = (
                f"¿Cómo funciona el desmuteo?\n\n"
                f"• Paso 1: Pulsa **Unirme a los grupos obligatorios** y suscríbete a todos.\n"
                f"• Paso 2: Regresa a este mensaje y pulsa **Ya me Uni desmutearme**.\n"
                f"• Paso 3: Si todavía falta alguno, el bot te avisará.\n\n"
                f"Consejo: Guarda este mensaje. Si lo pierdes, contacta a un administrador."
            )
            buttons = [
                [Button.url("Unirme a los grupos obligatorios", config.FOLDER_URL)],
                [Button.inline("Volver", data=f"back_{target_user_id}")]
            ]
            await event.edit(help_text, buttons=buttons)
            
        elif action == "back":
            from telethon.utils import get_display_name
            try:
                user = await event.client.get_entity(target_user_id)
                first_name = getattr(user, 'first_name', 'Usuario')
            except:
                first_name = "Usuario"
                
            back_text = (
                f"[{first_name}](tg://user?id={target_user_id}) 🚨🚨\n"
                f"Has sido silenciado temporalmente.\n\n"
                f"Para recuperar el permiso de escribir:\n"
                f"1) Únete a todos los grupos/canales obligatorios.\n"
                f"2) Pulsa Ya me Uni en este mismo mensaje.\n\n"
                f"¿Dudas? Pulsa Cómo funciona para ver instrucciones detalladas."
            )
            buttons = [
                [Button.url("Unirme a los grupos obligatorios", config.FOLDER_URL)],
                [Button.inline("Ya me Uni desmutearme", data=f"verify_{target_user_id}")],
                [Button.inline("Cómo funciona", data=f"help_{target_user_id}")]
            ]
            await event.edit(back_text, buttons=buttons)
            
def register_callback_handler(client):
    """
    Registra el handler en el cliente.
    """
    client.add_event_handler(handle_callback_query, events.CallbackQuery)
