import pytest

from seed import _verify_demo_target, app


def test_demo_seed_refuses_test_and_production_modes(monkeypatch):
    monkeypatch.setitem(app.config, 'APP_ENV', 'production')
    monkeypatch.setenv('ALLOW_DEMO_SEED', 'true')
    with pytest.raises(RuntimeError, match='disabled in production'):
        _verify_demo_target()


def test_demo_seed_requires_explicit_target_match(monkeypatch):
    monkeypatch.setitem(app.config, 'APP_ENV', 'development')
    monkeypatch.setitem(app.config, 'SQLALCHEMY_DATABASE_URI', 'sqlite:///milkroute_dev.db')
    monkeypatch.setenv('ALLOW_DEMO_SEED', 'true')
    monkeypatch.setenv('DEMO_DATABASE_URL', 'sqlite:///another_database.db')
    with pytest.raises(RuntimeError, match='exactly match DATABASE_URL'):
        _verify_demo_target()


def test_demo_seed_allows_explicit_local_sqlite_target(monkeypatch):
    monkeypatch.setitem(app.config, 'APP_ENV', 'development')
    monkeypatch.setitem(app.config, 'SQLALCHEMY_DATABASE_URI', 'sqlite:///milkroute_dev.db')
    monkeypatch.setenv('ALLOW_DEMO_SEED', 'true')
    monkeypatch.setenv('DEMO_DATABASE_URL', 'sqlite:///milkroute_dev.db')
    _verify_demo_target()
