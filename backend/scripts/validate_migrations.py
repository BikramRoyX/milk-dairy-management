"""Validate the checked-in Alembic revision graph without touching a database."""
from pathlib import Path

from alembic.config import Config
from alembic.script import ScriptDirectory


BACKEND_DIR = Path(__file__).resolve().parents[1]
MIGRATIONS_DIR = BACKEND_DIR / 'migrations'


def main():
    config = Config(str(MIGRATIONS_DIR / 'alembic.ini'))
    config.set_main_option('script_location', str(MIGRATIONS_DIR))
    scripts = ScriptDirectory.from_config(config)
    revisions = list(scripts.walk_revisions())
    heads = scripts.get_heads()
    if not revisions:
        raise SystemExit('No Alembic revisions found; refusing to treat the base schema as a migration.')
    if len(heads) != 1:
        raise SystemExit(f'Expected one Alembic head revision, found {len(heads)}: {heads}')
    print(f'Alembic graph is valid: {len(revisions)} revision(s), head {heads[0]}.')


if __name__ == '__main__':
    main()
