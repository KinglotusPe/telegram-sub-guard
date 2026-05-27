import logging
import asyncio
from telethon import TelegramClient
import config

# Importamos la configuración validada y las variables
from config import API_ID, API_HASH, BOT_TOKEN

# Importamos los registradores de handlers
from handlers.join_handler import register_join_handler
from handlers.callback_handler import register_callback_handler
from handlers.private_handler import register_private_handler
from handlers.admin_handler import register_admin_handler
from handlers.escrow_handler import register_escrow_handler
from database import init_db
from tasks.reminders import reminder_loop

logger = logging.getLogger(__name__)

async def main():
    """
    Punto de entrada principal.
    Inicializa el cliente de Telethon y registra los controladores de eventos.
    """
    logger.info("Iniciando Bot Gatekeeper...")
    
    # Inicializamos el cliente. Se crea un archivo 'gatekeeper.session' localmente.
    client = TelegramClient('gatekeeper', API_ID, API_HASH)
    
    # Inicializamos la base de datos
    await init_db()
    
    # Registramos los handlers antes de arrancar
    register_join_handler(client)
    register_callback_handler(client)
    register_private_handler(client)
    register_admin_handler(client)
    register_escrow_handler(client)
    
    # Iniciamos sesión con el token del bot
    await client.start(bot_token=BOT_TOKEN)  # type: ignore
    
    try:
        await client.get_entity(int(config.MAIN_GROUP_ID))
        for ch in config.get_required_channels():
            try:
                entity_key = int(ch)
            except ValueError:
                entity_key = ch
            entity = await client.get_entity(entity_key)
            title = getattr(entity, 'title', str(ch))
            config.CHANNEL_TITLES[str(entity.id)] = title
            config.CHANNEL_TITLES[str(ch)] = title
        logger.info("Entidades y titulos cacheados correctamente en memoria.")
    except Exception as e:
        logger.warning(f"Advertencia al cachear entidades: {e}")
        
    logger.info("Bot conectado exitosamente. Escuchando eventos...")
    
    # Lanzamos el proceso en segundo plano para recordatorios
    asyncio.create_task(reminder_loop(client))
    
    # Mantenemos el bot corriendo hasta que se desconecte (ej. Ctrl+C)
    await client.run_until_disconnected()

if __name__ == '__main__':
    try:
        # En Python 3.7+ es asyncio.run()
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("Bot detenido manualmente.")
    except Exception as e:
        logger.error(f"Error fatal: {e}")
