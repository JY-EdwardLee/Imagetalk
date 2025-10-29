import asyncio
from logging.config import fileConfig
from pathlib import Path
import sys

from sqlalchemy import pool
from sqlalchemy.engine import Connection
from sqlalchemy.ext.asyncio import async_engine_from_config
from alembic import context
from pathlib import Path
import sys

# 프로젝트 루트를 Python path에 추가
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

# media 서비스의 모델들을 먼저 import하여 Base.metadata에 등록
# ============== media ==============
from media.models import *
from media.db.database import SQLALCHEMY_DATABASE_URL, Base as MediaBase
# ============== auth_service ==============
# auth_service의 Base와 config import
from auth_service.database.orm import Base as AuthBase
from auth_service.database import *
# ============== chat_service ==============
# chat 서비스의 모델들을 먼저 import하여 Base.metadata에 등록
# chat-consumer 디렉토리를 Python path에 추가 (하이픈 때문에 직접 import 불가)
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "chat" / "chat-consumer"))
from models import *
from db.database import Base as ChatBase

# ============== schedule_service ==============
# schedule 서비스의 모델들을 먼저 import하여 Base.metadata에 등록
# schedule-consumer 디렉토리를 Python path에 추가 (하이픈 때문에 직접 import 불가)
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "schedule" / "schedule-consumer"))
from models import *
from db.database import Base as ScheduleBase


# 두 서비스의 metadata 병합
from sqlalchemy import MetaData
combined_metadata = MetaData()

# media 서비스의 테이블들 추가
for table in MediaBase.metadata.tables.values():
    table.to_metadata(combined_metadata)

# auth_service의 테이블들 추가
for table in AuthBase.metadata.tables.values():
    table.to_metadata(combined_metadata)

# chat_service의 테이블들 추가
for table in ChatBase.metadata.tables.values():
    table.to_metadata(combined_metadata)

print(f"Combined metadata tables: {list(combined_metadata.tables.keys())}")

# target_metadata 설정 (병합된 metadata 사용)
target_metadata = combined_metadata

# this is the Alembic Config object, which provides
# access to the values within the .ini file in use.
config = context.config

# Interpret the config file for Python logging.
# This line sets up loggers basically.
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

# other values from the config, defined by the needs of env.py,
# can be acquired:
# my_important_option = config.get_main_option("my_important_option")
# ... etc.


def run_migrations_offline() -> None:
    """Run migrations in 'offline' mode.

    This configures the context with just a URL
    and not an Engine, though an Engine is acceptable
    here as well.  By skipping the Engine creation
    we don't even need a DBAPI to be ait vailable.

    Calls to context.execute() here emit the given string to the
    script output.

    """
    context.configure(
        url=SQLALCHEMY_DATABASE_URL,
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
    """In this scenario we need to create an Engine
    and associate a connection with the context.

    """
    # database.py에서 가져온 URL 사용
    configuration = config.get_section(config.config_ini_section, {})
    configuration["sqlalchemy.url"] = SQLALCHEMY_DATABASE_URL

    connectable = async_engine_from_config(
        configuration,
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )

    async with connectable.connect() as connection:
        await connection.run_sync(do_run_migrations)

    await connectable.dispose()


def run_migrations_online() -> None:
    """Run migrations in 'online' mode."""

    asyncio.run(run_async_migrations())


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
