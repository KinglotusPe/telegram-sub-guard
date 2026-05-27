import logging
from telethon import events
import config
from config import OWNER_IDS, update_folder_url, add_required_channel, remove_required_channel

logger = logging.getLogger(__name__)

async def handle_admin_command(event: events.NewMessage.Event):
    """
    Interpreta comandos administrativos. Solo los OWNER_IDS pueden ejecutarlos.
    """
    if event.sender_id not in OWNER_IDS:
        return # Ignorar silenciosamente
        
    text = event.raw_text.strip()
    
    if text.startswith("/setfolder "):
        new_url = text.split(" ", 1)[1].strip()
        update_folder_url(new_url)
        await event.reply(f"✅ Enlace de carpeta actualizado correctamente a:\n{new_url}")
        
    elif text.startswith("/addgrupo "):
        channel = text.split(" ", 1)[1].strip()
        add_required_channel(channel)
        await event.reply(f"✅ Grupo/Canal `{channel}` añadido a la lista obligatoria.")
        
    elif text.startswith("/rmgrupo "):
        channel = text.split(" ", 1)[1].strip()
        if channel in config.REQUIRED_CHANNELS:
            remove_required_channel(channel)
            await event.reply(f"✅ Grupo/Canal `{channel}` eliminado de la lista.")
        else:
            await event.reply(f"⚠️ El canal `{channel}` no estaba en la lista.")
            
    elif text == "/panel":
        channels_str = "\n".join([f"- `{ch}`" for ch in config.REQUIRED_CHANNELS]) if config.REQUIRED_CHANNELS else "Ninguno"
        msg = (
            f"🛠 **Panel de Administración**\n\n"
            f"🔗 **Enlace de Carpeta Actual:**\n{config.FOLDER_URL}\n\n"
            f"📋 **Grupos/Canales Obligatorios ({len(config.REQUIRED_CHANNELS)}):**\n{channels_str}\n\n"
            f"💡 **Comandos Disponibles:**\n"
            f"`/setfolder https://...`\n"
            f"`/addgrupo @username_o_ID`\n"
            f"`/rmgrupo @username_o_ID`"
        )
        await event.reply(msg)

def register_admin_handler(client):
    client.add_event_handler(handle_admin_command, events.NewMessage(pattern=r'^/(setfolder|addgrupo|rmgrupo|panel)'))
