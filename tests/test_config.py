from duck_code_academy import config


def test_database_url_uses_streamlit_secret_when_environment_is_missing(monkeypatch):
    monkeypatch.delenv("DATABASE_URL", raising=False)
    secret_url = "postgresql+psycopg://academy:secret@db.example.test:5432/academy"
    monkeypatch.setattr(
        config, "_streamlit_secret", lambda key: secret_url if key == "DATABASE_URL" else None
    )

    assert config.get_settings().database_url == secret_url


def test_database_url_environment_variable_takes_precedence(monkeypatch):
    environment_url = "postgresql+psycopg://local:secret@localhost:5432/academy"
    monkeypatch.setenv("DATABASE_URL", environment_url)
    monkeypatch.setattr(
        config,
        "_streamlit_secret",
        lambda _key: (_ for _ in ()).throw(AssertionError("secret should not be read")),
    )

    assert config.get_settings().database_url == environment_url
