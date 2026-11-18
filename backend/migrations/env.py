import os

from alembic import context
from flask import current_app
from sqlalchemy import create_engine

from config import database_settings, validate_test_database_url


config = context.config
target_metadata = current_app.extensions['migrate'].db.metadata


def run_migrations_offline():
    migration_url = os.getenv('MIGRATION_DATABASE_URL')
    if migration_url:
        url, _options = database_settings(migration_url)
        if current_app.config.get('TESTING') or current_app.config.get('APP_ENV') in ('test', 'testing'):
            validate_test_database_url(url)
    else:
        url = current_app.extensions['migrate'].db.engine.url.render_as_string(hide_password=False)
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={'paramstyle': 'named'},
        compare_type=True,
        compare_server_default=False,
    )
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online():
    migration_url = os.getenv('MIGRATION_DATABASE_URL')
    dispose = False
    if migration_url:
        url, options = database_settings(migration_url)
        if current_app.config.get('TESTING') or current_app.config.get('APP_ENV') in ('test', 'testing'):
            validate_test_database_url(url)
        options.update(pool_size=1, max_overflow=0)
        connectable = create_engine(url, **options)
        dispose = True
    else:
        connectable = current_app.extensions['migrate'].db.engine
    try:
        with connectable.connect() as connection:
            context.configure(
                connection=connection,
                target_metadata=target_metadata,
                compare_type=True,
                compare_server_default=False,
                render_as_batch=False,
            )
            with context.begin_transaction():
                context.run_migrations()
    finally:
        if dispose:
            connectable.dispose()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
