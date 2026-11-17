"""Report migration-history availability without silently skipping new revisions."""
from pathlib import Path


BACKEND_DIR = Path(__file__).resolve().parents[1]
MIGRATION_DIR = BACKEND_DIR / 'migrations'


def main():
    revisions = sorted((MIGRATION_DIR / 'versions').glob('*.py')) if (MIGRATION_DIR / 'versions').exists() else []
    revisions = [path for path in revisions if path.name != '__init__.py']
    if revisions:
        raise SystemExit(
            'Alembic revisions were found, but no migration runner is configured. '
            'Add a reviewed migration upgrade/downgrade check before relying on this CI workflow.'
        )
    print('No Alembic revisions exist in this repository; the MySQL base schema is validated separately.')


if __name__ == '__main__':
    main()
