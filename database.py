import aiosqlite
import logging
import time

logger = logging.getLogger(__name__)

DB_NAME = "gatekeeper.db"

async def init_db():
    """
    Inicializa la base de datos y crea la tabla y los índices si no existen.
    """
    async with aiosqlite.connect(DB_NAME) as db:
        await db.execute('''
            CREATE TABLE IF NOT EXISTS pending_users (
                user_id INTEGER PRIMARY KEY,
                chat_id INTEGER,
                joined_at INTEGER,
                last_reminder_at INTEGER,
                last_message_id INTEGER
            )
        ''')
        # Creación de índices para optimización de consultas
        await db.execute('CREATE INDEX IF NOT EXISTS idx_last_reminder ON pending_users(last_reminder_at)')
        await db.execute('CREATE INDEX IF NOT EXISTS idx_joined_at ON pending_users(joined_at)')
        await db.commit()
    logger.info("Base de datos de recordatorios e índices inicializados.")

async def add_pending_user(user_id: int, chat_id: int, message_id: int):
    """
    Añade o actualiza a un usuario en la tabla de pendientes.
    """
    current_time = int(time.time())
    async with aiosqlite.connect(DB_NAME) as db:
        await db.execute('''
            INSERT OR REPLACE INTO pending_users 
            (user_id, chat_id, joined_at, last_reminder_at, last_message_id) 
            VALUES (?, ?, ?, ?, ?)
        ''', (user_id, chat_id, current_time, current_time, message_id))
        await db.commit()

async def remove_pending_user(user_id: int):
    """
    Elimina a un usuario de la tabla cuando se verifica.
    """
    async with aiosqlite.connect(DB_NAME) as db:
        await db.execute('DELETE FROM pending_users WHERE user_id = ?', (user_id,))
        await db.commit()

async def update_reminder(user_id: int, new_message_id: int):
    """
    Actualiza la hora del último recordatorio y el nuevo ID de mensaje.
    """
    current_time = int(time.time())
    async with aiosqlite.connect(DB_NAME) as db:
        await db.execute('''
            UPDATE pending_users 
            SET last_reminder_at = ?, last_message_id = ? 
            WHERE user_id = ?
        ''', (current_time, new_message_id, user_id))
        await db.commit()

async def get_users_to_remind(hours: int = 24) -> list:
    """
    Obtiene los usuarios a los que no se les ha recordado en las últimas X horas.
    """
    threshold_time = int(time.time()) - (hours * 3600)
    async with aiosqlite.connect(DB_NAME) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute('''
            SELECT user_id, chat_id, last_message_id 
            FROM pending_users 
            WHERE last_reminder_at <= ?
        ''', (threshold_time,)) as cursor:
            return await cursor.fetchall()

async def get_pending_user(user_id: int):
    """
    Obtiene los datos de un usuario pendiente específico.
    """
    async with aiosqlite.connect(DB_NAME) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute('SELECT * FROM pending_users WHERE user_id = ?', (user_id,)) as cursor:
            return await cursor.fetchone()

async def get_expired_users(hours: int = 48) -> list:
    """
    Obtiene los usuarios que llevan más de X horas sin verificarse desde que se unieron.
    """
    threshold_time = int(time.time()) - (hours * 3600)
    async with aiosqlite.connect(DB_NAME) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute('''
            SELECT user_id, chat_id, last_message_id 
            FROM pending_users 
            WHERE joined_at <= ?
        ''', (threshold_time,)) as cursor:
            return await cursor.fetchall()
