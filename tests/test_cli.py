from sqlalchemy import select
from sqlalchemy.orm import sessionmaker

from duck_code_academy import cli
from duck_code_academy.models import AdminUser
from duck_code_academy.security import verify_password


def test_admin_initialization_creates_two_distinct_accounts_atomically(
    session, monkeypatch, capsys
):
    factory = sessionmaker(bind=session.get_bind(), expire_on_commit=False)
    monkeypatch.setattr(cli, "make_session_factory", lambda: factory)
    answers = iter(
        [
            "Primary-test-password-081!",
            "Primary-test-password-081!",
            "Hassan-test-password-073!",
            "Hassan-test-password-073!",
        ]
    )
    monkeypatch.setattr(cli.getpass, "getpass", lambda _prompt: next(answers))

    cli.initialize_admins()

    users = list(session.scalars(select(AdminUser).order_by(AdminUser.username)))
    assert [user.full_name for user in users] == ["M.Aliyaan Shabbir", "M.Hassaan Shabbir"]
    assert users[0].password_hash != users[1].password_hash
    assert verify_password(users[0].password_hash, "Primary-test-password-081!")
    assert verify_password(users[1].password_hash, "Hassan-test-password-073!")

    monkeypatch.setattr(
        cli.getpass, "getpass", lambda _prompt: (_ for _ in ()).throw(AssertionError())
    )
    cli.initialize_admins()
    assert "already initialized" in capsys.readouterr().out
