from logging.config import fileConfig

from alembic import context
from sqlalchemy import create_engine, pool

from backend import config
from backend.models import Base

alembic_config = context.config
if alembic_config.config_file_name:
    fileConfig(alembic_config.config_file_name)
alembic_config.set_main_option("sqlalchemy.url", config.DATABASE_URL.replace("%", "%%"))
target_metadata = Base.metadata


def run_migrations_offline():
    context.configure(url=alembic_config.get_main_option("sqlalchemy.url"), target_metadata=target_metadata,
                      literal_binds=True, dialect_opts={"paramstyle": "named"})
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online():
    connectable = create_engine(config.DATABASE_URL, poolclass=pool.NullPool,
                                connect_args=config.DATABASE_CONNECT_ARGS)
    with connectable.connect() as connection:
        context.configure(connection=connection, target_metadata=target_metadata)
        with context.begin_transaction():
            context.run_migrations()
    connectable.dispose()


run_migrations_offline() if context.is_offline_mode() else run_migrations_online()
