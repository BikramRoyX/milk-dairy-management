"""Compare PostgreSQL catalog structure with SQLAlchemy model metadata."""
import os
import sys
from pathlib import Path

from sqlalchemy import create_engine, inspect
from sqlalchemy.engine import make_url
from sqlalchemy.types import TypeDecorator

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from config import normalize_database_url, validate_test_database_url
from extensions import db
import models  # noqa: F401 - register model metadata


def _columns_key(columns):
    return tuple(columns or ())


def main():
    raw_url = os.environ.get('TEST_DATABASE_URL', '')
    if not raw_url:
        raise SystemExit('TEST_DATABASE_URL is required; refusing to inspect another database.')
    validate_test_database_url(raw_url)
    url = make_url(normalize_database_url(raw_url))
    if url.get_backend_name() != 'postgresql':
        raise SystemExit('TEST_DATABASE_URL must use PostgreSQL for this schema check.')

    engine = create_engine(url, pool_pre_ping=True, connect_args={'prepare_threshold': None})
    try:
        inspector = inspect(engine)
        actual_tables = set(inspector.get_table_names()) - {'alembic_version'}
        expected_tables = set(db.metadata.tables)
        problems = []
        for name in sorted(expected_tables - actual_tables):
            problems.append(f'missing table: {name}')
        for name in sorted(actual_tables - expected_tables):
            problems.append(f'unexpected table: {name}')

        for name in sorted(expected_tables & actual_tables):
            table = db.metadata.tables[name]
            actual_columns = {item['name']: item for item in inspector.get_columns(name)}
            for column in sorted(set(table.columns.keys()) - set(actual_columns)):
                problems.append(f'{name}: missing column {column}')
            for column in sorted(set(actual_columns) - set(table.columns.keys())):
                problems.append(f'{name}: unexpected column {column}')
            for column_name in sorted(set(table.columns.keys()) & set(actual_columns)):
                expected_type = table.columns[column_name].type
                if isinstance(expected_type, TypeDecorator):
                    expected_type = expected_type.impl
                actual_type = actual_columns[column_name]['type']
                expected_sql = expected_type.compile(dialect=engine.dialect).upper()
                actual_sql = actual_type.compile(dialect=engine.dialect).upper()
                if expected_sql != actual_sql:
                    problems.append(f'{name}.{column_name}: expected type {expected_sql}, got {actual_sql}')

            actual_unique = {
                _columns_key(item.get('column_names'))
                for item in inspector.get_unique_constraints(name)
                if item.get('column_names')
            }
            actual_unique.update(
                _columns_key(item.get('column_names'))
                for item in inspector.get_indexes(name)
                if item.get('unique') and item.get('column_names')
            )
            expected_unique = {
                _columns_key(column.name for column in constraint.columns)
                for constraint in table.constraints
                if constraint.__class__.__name__ == 'UniqueConstraint'
            }
            expected_unique.update(
                _columns_key(index.columns.keys()) for index in table.indexes if index.unique
            )
            for columns in sorted(expected_unique - actual_unique):
                problems.append(f'{name}: missing unique constraint/index on {", ".join(columns)}')

            actual_foreign_keys = {
                (tuple(item['constrained_columns']), item['referred_table'], tuple(item['referred_columns']),
                 (item.get('options') or {}).get('ondelete', '').upper() or None)
                for item in inspector.get_foreign_keys(name)
            }
            expected_foreign_keys = set()
            for constraint in table.foreign_key_constraints:
                elements = list(constraint.elements)
                expected_foreign_keys.add((
                    tuple(element.parent.name for element in elements),
                    elements[0].column.table.name,
                    tuple(element.column.name for element in elements),
                    (constraint.ondelete or '').upper() or None,
                ))
            for foreign_key in sorted(expected_foreign_keys - actual_foreign_keys):
                local, target, remote, action = foreign_key
                problems.append(f'{name}: missing foreign key {local} -> {target}{remote} ondelete={action}')

            actual_checks = {item.get('name') for item in inspector.get_check_constraints(name)}
            expected_checks = {
                constraint.name for constraint in table.constraints
                if constraint.__class__.__name__ == 'CheckConstraint'
            }
            for constraint in sorted(expected_checks - actual_checks):
                problems.append(f'{name}: missing check constraint {constraint}')

            actual_indexes = {
                (item.get('name'), _columns_key(item.get('column_names')), bool(item.get('unique')))
                for item in inspector.get_indexes(name)
            }
            expected_indexes = {
                (index.name, _columns_key(index.columns.keys()), bool(index.unique))
                for index in table.indexes
            }
            for index in sorted(expected_indexes - actual_indexes):
                problems.append(f'{name}: missing index {index[0]} on {index[1]}')

        if problems:
            raise SystemExit('PostgreSQL schema does not match model metadata:\n- ' + '\n- '.join(problems))
        print(f'PostgreSQL schema matches SQLAlchemy metadata for {len(expected_tables)} tables.')
    finally:
        engine.dispose()


if __name__ == '__main__':
    main()
