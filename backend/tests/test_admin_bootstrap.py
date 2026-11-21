from extensions import db
from models import User


def test_first_admin_can_be_created_through_interactive_cli(app, client):
    with app.app_context():
        User.query.filter_by(role='ADMIN').delete()
        db.session.commit()

    runner = app.test_cli_runner()
    result = runner.invoke(args=['create-admin'], input=(
        'Project Administrator\nadmin-bootstrap@test.com\n9999999999\n'
        'Dairy office\nNorth\nSecurePass123\nSecurePass123\n'
    ))

    assert result.exit_code == 0, result.output
    with app.app_context():
        admin = User.query.filter_by(email='admin-bootstrap@test.com').one()
        assert admin.role == 'ADMIN'
    response = client.post('/api/auth/login', json={
        'email': 'admin-bootstrap@test.com', 'password': 'SecurePass123', 'portal': 'ADMIN',
    })
    assert response.status_code == 200


def test_admin_bootstrap_refuses_to_create_another_first_admin(app):
    result = app.test_cli_runner().invoke(args=['create-admin'])
    assert result.exit_code != 0
    assert 'An administrator already exists' in result.output
