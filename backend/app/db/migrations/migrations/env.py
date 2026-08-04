"""
Alembic env.py
==============
YE FILE KYA KARTI HAI:
  Alembic ko batati hai:
  1. Database URL kahan se lena (settings se, .env file se)
  2. Kaunse models ko track karna hai (Base.metadata)
  3. Async mode mein kaise run karna hai

CONCEPT — Migration kya hoti hai?
  Socho: tumhare DB mein "tenders" table hai.
  Tumne TenderModel mein ek naya column add kiya: "deadline: str"
  
  Bina migration:
    Code ko naya column chahiye, DB mein hai nahi → ERROR
  
  Migration ke saath:
    "alembic revision --autogenerate -m 'add deadline to tenders'"
    → Alembic khud detect karta hai kya badla
    → Ek migration file banata hai: ALTER TABLE tenders ADD COLUMN deadline VARCHAR
    
    "alembic upgrade head"
    → Ye SQL chalaata hai → DB update ho jaata hai
    → Sab sync mein

  Ye git jaisa hai — har change tracked hota hai, rollback possible hai.
"""

import asyncio
from logging.config import fileConfig

from sqlalchemy import pool
from sqlalchemy.engine import Connection
from sqlalchemy.ext.asyncio import async_engine_from_config

from alembic import context

# Alembic config object — alembic.ini file se settings
config = context.config

# Logging setup
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

# ── IMPORTANT: Models import karo ─────────────────────────────────────────────
# Ye import ZAROORI hai taaki Alembic ko pata chale ki kaunsi tables track karni hain
# Bina is import ke: Alembic koi bhi table nahi dekhega
from app.db.database import Base
import app.db.models  # noqa: F401 — sirf import karo, use nahi karna

target_metadata = Base.metadata  # Alembic ye metadata dekhega changes ke liye

# ── DB URL .env se lena ───────────────────────────────────────────────────────
# Hardcode mat karo yahan — .env se lena safe hai
from app.config import settings
config.set_main_option("sqlalchemy.url", settings.database_url)


def run_migrations_offline() -> None:
    """
    'Offline' mode — SQL generate karo without DB connection.
    Useful for: production deployment scripts, CI/CD pipelines.
    """
    url = config.get_main_option("sqlalchemy.url")
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )
    with context.begin_transaction():
        context.run_migrations()


def do_run_migrations(connection: Connection) -> None:
    context.configure(connection=connection, target_metadata=target_metadata)
    with context.begin_transaction():
        context.run_migrations()


async def run_async_migrations() -> None:
    """
    'Online' mode — actual DB se connect karke migrations run karo.
    Tumhari app async hai, isliye async engine use karo.
    """
    connectable = async_engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,  # Migration ke liye connection pool nahi chahiye
    )

    async with connectable.connect() as connection:
        await connection.run_sync(do_run_migrations)

    await connectable.dispose()


def run_migrations_online() -> None:
    asyncio.run(run_async_migrations())


# Alembic decide karta hai kaunsa mode use karna hai
if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
