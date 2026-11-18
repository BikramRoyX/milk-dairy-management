"""Compare the checked-in MySQL base schema with SQLAlchemy model metadata."""
import os
import sys
from pathlib import Path

# Running the CI command directly sets sys.path[0] to this scripts directory.
# Add the backend root so local modules such as extensions and models resolve.
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from sqlalchemy import create_engine, inspect
from sqlalchemy.engine import make_url
from sqlalchemy.schema import UniqueConstraint

from extensions import db
import models  # noqa: F401 - registers model tables in db.metadata


def main():
    database_url = os.environ.get('TEST_DATABASE_URL', '')
    if not database_url:
        raise SystemExit('TEST_DATABASE_URL is required; refusing to inspect another database.')

    url = make_url(database_url)
    if url.get_backend_name() not in ('mysql', 'mariadb'):
        raise SystemExit('TEST_DATABASE_URL must use MySQL; refusing to inspect a non-test database.')
    if url.host not in ('localhost', '127.0.0.1', '::1') or url.database != 'dairy':
        raise SystemExit('Only the disposable local MySQL database named dairy is allowed.')

    engine = create_engine(database_url, pool_pre_ping=True)
    try:
        inspector = inspect(engine)
        actual_tables = set(inspector.get_table_names())
        expected_tables = set(db.metadata.tables)
        problems = []
        for table_name in sorted(expected_tables - actual_tables):
            problems.append(f'missing table: {table_name}')
        for table_name in sorted(expected_tables & actual_tables):
            table = db.metadata.tables[table_name]
            actual_columns = {column['name'] for column in inspector.get_columns(table_name)}
            expected_columns = {column.name for column in table.columns}
            for column_name in sorted(expected_columns - actual_columns):
                problems.append(f'{table_name}: missing column {column_name}')
            actual_unique = {
                tuple(sorted(constraint['column_names']))
                for constraint in inspector.get_unique_constraints(table_name)
                if constraint.get('column_names')
            }
            actual_unique.update(
                tuple(sorted(index['column_names']))
                for index in inspector.get_indexes(table_name)
                if index.get('unique') and index.get('column_names')
            )
            expected_unique = {
                tuple(sorted(column.name for column in constraint.columns))
                for constraint in table.constraints
                if isinstance(constraint, UniqueConstraint)
            }
            for unique_columns in sorted(expected_unique - actual_unique):
                problems.append(f'{table_name}: missing unique constraint on {", ".join(unique_columns)}')
            actual_foreign_keys = {
                (tuple(foreign_key['constrained_columns']), foreign_key['referred_table'],
                 tuple(foreign_key['referred_columns']))
                for foreign_key in inspector.get_foreign_keys(table_name)
            }
            expected_foreign_keys = {
                ((column.name,), column.foreign_keys.copy().pop().column.table.name,
                 (column.foreign_keys.copy().pop().column.name,))
                for column in table.columns if column.foreign_keys
            }
            for local_columns, target_table, target_columns in sorted(expected_foreign_keys - actual_foreign_keys):
                problems.append(
                    f'{table_name}: missing foreign key {", ".join(local_columns)} -> '
                    f'{target_table}({", ".join(target_columns)})'
                )
        if problems:
            raise SystemExit('MySQL schema does not match SQLAlchemy models:\n- ' + '\n- '.join(problems))
        print(f'MySQL base schema matches SQLAlchemy metadata for {len(expected_tables)} tables.')
    finally:
        engine.dispose()


if __name__ == '__main__':
    main()
