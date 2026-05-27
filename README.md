# 🤖 Bot Flow Peru — Gatekeeper

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.10%2B-3776AB?style=for-the-badge&logo=python&logoColor=white" alt="Python">
  <img src="https://img.shields.io/badge/Telethon-1.36-2CA5E0?style=for-the-badge&logo=telegram&logoColor=white" alt="Telethon">
  <img src="https://img.shields.io/badge/SQLite-Async-003B57?style=for-the-badge&logo=sqlite&logoColor=white" alt="SQLite">
  <img src="https://img.shields.io/badge/License-MIT-green?style=for-the-badge" alt="License">
</p>

Bot de Telegram construido con **Telethon** (API asíncrona) diseñado para gestionar el ingreso de usuarios a grupos/comunidades. Silencia automáticamente a los nuevos miembros hasta que se unan a todos los canales/grupos patrocinadores obligatorios, con sistema de recordatorios y auto-kick.

---

## 📋 Tabla de Contenidos

- [Características](#-características)
- [Arquitectura](#-arquitectura)
- [Requisitos Previos](#-requisitos-previos)
- [Instalación](#-instalación)
- [Configuración](#-configuración)
- [Uso](#-uso)
- [Comandos de Admin](#-comandos-de-admin)
- [Estructura del Proyecto](#-estructura-del-proyecto)
- [Seguridad](#-seguridad)
- [Contribuir](#-contribuir)
- [Licencia](#-licencia)

---

## ✨ Características

| Funcionalidad | Descripción |
|---|---|
| 🔇 **Auto-Mute** | Silencia automáticamente a nuevos miembros al unirse al grupo |
| ✅ **Verificación por Suscripción** | Desmutea solo cuando el usuario se une a todos los canales obligatorios |
| 🔔 **Recordatorios Automáticos** | Envía recordatorios cada 24h a usuarios que no se han verificado |
| ⏰ **Auto-Kick** | Expulsa usuarios que no se verifican tras un periodo configurable (por defecto 48h) |
| 🛡️ **Anti-Spam (Rate Limit)** | Previene abuso del botón de verificación con cooldown de 10 segundos |
| 🧹 **Limpieza Automática** | Borra mensajes de bienvenida cuando un usuario abandona el grupo |
| 📊 **Panel de Admin** | Panel en tiempo real con comandos para gestionar canales y configuración |
| 🔄 **Configuración Dinámica** | Añade/elimina canales obligatorios sin reiniciar el bot |
| 🤝 **Sistema Escrow** | Detecta palabras clave y recomienda usar intermediario en transacciones |
| 🔌 **Handler RAW** | Captura ultra-fiable de eventos de unión mediante `UpdateChannelParticipant` |

---

## 🏗️ Arquitectura

```
Telegram API (MTProto)
        │
        ▼
┌──────────────────┐
│   TelegramClient  │  ← Telethon (Sesión Persistente)
│   (gatekeeper)    │
└──────┬───────────┘
       │
       ├── handlers/
       │   ├── join_handler      → Detecta nuevos miembros + mute
       │   ├── callback_handler  → Botones inline (verificar/ayuda)
       │   ├── private_handler   → Filtra mensajes privados
       │   ├── admin_handler     → Comandos de administración
       │   └── escrow_handler    → Recomendación de intermediario
       │
       ├── tasks/
       │   └── reminders         → Loop de recordatorios + auto-kick
       │
       ├── utils/
       │   ├── permissions       → Mute / Unmute (ChatBannedRights)
       │   └── validators        → Verificación de membresía en canales
       │
       ├── database.py           → SQLite async (aiosqlite)
       └── config.py             → Gestión de configuración (.env)
```

---

## 📦 Requisitos Previos

- **Python 3.10+**
- Cuenta de Telegram con [credenciales de API](https://my.telegram.org)
- Un bot creado con [@BotFather](https://t.me/BotFather)
- El bot debe ser **administrador** del grupo con permisos para:
  - Restringir/silenciar miembros
  - Eliminar mensajes
  - Banear usuarios

---

## 🚀 Instalación

### 1. Clonar el repositorio

```bash
git clone https://github.com/TU_USUARIO/Bot_Flow_Peru.git
cd Bot_Flow_Peru
```

### 2. Crear entorno virtual (recomendado)

```bash
python -m venv venv

# Linux/macOS
source venv/bin/activate

# Windows
venv\Scripts\activate
```

### 3. Instalar dependencias

```bash
pip install -r requirements.txt
```

### 4. Configurar variables de entorno

```bash
cp .env.example .env
```

Edita el archivo `.env` con tus credenciales reales (ver sección [Configuración](#-configuración)).

---

## ⚙️ Configuración

Copia `.env.example` a `.env` y configura cada variable:

| Variable | Descripción | Ejemplo |
|---|---|---|
| `BOT_TOKEN` | Token del bot (de @BotFather) | `1234567890:ABCdef...` |
| `OWNER_ID` | ID(s) del/los admin(s) del bot (separados por coma) | `123456789,987654321` |
| `MAIN_GROUP_ID` | ID del grupo principal (formato `-100XXXX`) | `-1001234567890` |
| `API_ID` | ID de API de Telegram | `12345678` |
| `API_HASH` | Hash de API de Telegram | `abcdef1234567890...` |
| `REQUIRED_CHANNELS` | IDs o @usernames de canales obligatorios | `-100111,-100222` |
| `FOLDER_URL` | Link de carpeta con todos los canales | `https://t.me/addlist/...` |
| `AUTO_KICK_HOURS` | Horas antes del auto-kick (default: 48) | `48` |

### Obtener credenciales

1. **BOT_TOKEN**: Habla con [@BotFather](https://t.me/BotFather) → `/newbot`
2. **API_ID / API_HASH**: Ve a [my.telegram.org](https://my.telegram.org) → API Development Tools
3. **OWNER_ID**: Habla con [@userinfobot](https://t.me/userinfobot) en Telegram
4. **MAIN_GROUP_ID**: Añade [@RawDataBot](https://t.me/RawDataBot) al grupo temporalmente

---

## ▶️ Uso

```bash
python main.py
```

El bot iniciará sesión, cacheará las entidades de los canales y comenzará a escuchar eventos. La primera ejecución creará automáticamente el archivo `gatekeeper.session` y `gatekeeper.db`.

### Flujo de Usuario

```
Usuario se une al grupo
        │
        ▼
   Bot lo silencia (mute)
        │
        ▼
   Envía mensaje interactivo con botones:
   ┌──────────────────────────────┐
   │ [Unirme a los grupos]       │ → Link a carpeta
   │ [Ya me Uni desmutearme]     │ → Verificación
   │ [Cómo funciona]             │ → Instrucciones
   └──────────────────────────────┘
        │
        ├─ Si se verificó → Desmuteo ✅
        ├─ Si faltan canales → Muestra cuáles faltan ❌
        ├─ 24h sin verificar → Recordatorio 🔔
        └─ 48h sin verificar → Auto-kick 🚫
```

---

## 🛠️ Comandos de Admin

Estos comandos solo funcionan para los `OWNER_ID` configurados y se pueden ejecutar desde el chat privado del bot:

| Comando | Descripción |
|---|---|
| `/panel` | Muestra el panel de administración con la configuración actual |
| `/setfolder <URL>` | Actualiza el enlace de la carpeta de canales |
| `/addgrupo <@username o ID>` | Añade un canal/grupo a la lista obligatoria |
| `/rmgrupo <@username o ID>` | Elimina un canal/grupo de la lista obligatoria |

---

## 📁 Estructura del Proyecto

```
Bot_Flow_Peru/
├── main.py                  # Punto de entrada principal
├── config.py                # Gestión de configuración (.env)
├── database.py              # Capa de datos (SQLite async)
├── requirements.txt         # Dependencias del proyecto
├── .env.example             # Plantilla de variables de entorno
├── .gitignore               # Archivos excluidos de Git
│
├── handlers/                # Controladores de eventos de Telegram
│   ├── __init__.py
│   ├── join_handler.py      # Eventos de entrada/salida de usuarios
│   ├── callback_handler.py  # Botones inline (verificar, ayuda, volver)
│   ├── private_handler.py   # Filtro de mensajes privados
│   ├── admin_handler.py     # Comandos administrativos
│   └── escrow_handler.py    # Recomendación de intermediario
│
├── tasks/                   # Tareas en segundo plano
│   ├── __init__.py
│   └── reminders.py         # Loop de recordatorios y auto-kick
│
└── utils/                   # Utilidades compartidas
    ├── __init__.py
    ├── permissions.py       # Mute/Unmute via ChatBannedRights
    └── validators.py        # Verificación de membresía en canales
```

---

## 🔒 Seguridad

Este proyecto sigue principios **DevSecOps** desde su diseño:

- ✅ **Credenciales aisladas**: Todas las credenciales viven en `.env`, nunca en el código fuente
- ✅ **`.gitignore` robusto**: Excluye `.env`, sesiones de Telethon (`*.session`), base de datos y caché
- ✅ **Validación de entrada**: Se validan IDs y datos antes de procesarlos
- ✅ **Rate-Limiting**: Control anti-spam en el botón de verificación (10s cooldown)
- ✅ **Mute preventivo**: Los nuevos usuarios no pueden interactuar hasta verificarse
- ✅ **Permisos mínimos**: El handler privado bloquea mensajes de usuarios no autorizados
- ✅ **Limpieza de DB**: Se eliminan registros huérfanos para evitar bucles de error

> ⚠️ **NUNCA** subas el archivo `.env`, `*.session`, o `*.db` a un repositorio público.

---

## 🤝 Contribuir

1. Haz un **fork** del repositorio
2. Crea una rama para tu feature: `git checkout -b feature/mi-nueva-funcionalidad`
3. Haz commit de tus cambios: `git commit -m "feat: descripción del cambio"`
4. Haz push a la rama: `git push origin feature/mi-nueva-funcionalidad`
5. Abre un **Pull Request**

---

## 📄 Licencia

Este proyecto está bajo la licencia **MIT**. Consulta el archivo [LICENSE](LICENSE) para más detalles.

---

<p align="center">
  <b>Hecho con ❤️ para la comunidad de Telegram Perú</b>
</p>
