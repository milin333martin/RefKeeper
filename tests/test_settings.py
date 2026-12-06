import os

from refkeeper import settings


def test_defaults_and_unknown_keys(tmp_path):
    (tmp_path / "settings.json").write_text('{"theme": "dark", "junk": 1}')
    prefs = settings.load(tmp_path)
    assert prefs["theme"] == "dark"
    assert prefs["ai_base_url"] == "https://api.openai.com/v1"
    assert "junk" not in prefs


def test_api_key_is_private_and_removable(tmp_path, monkeypatch):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    settings.save_api_key(tmp_path, " sk-secret ")
    assert settings.load_api_key(tmp_path) == "sk-secret"
    if os.name == "posix":
        assert (tmp_path / "api_key").stat().st_mode & 0o077 == 0
    settings.save_api_key(tmp_path, "")
    assert settings.load_api_key(tmp_path) == ""
    assert not (tmp_path / "api_key").exists()


def test_environment_variable_is_the_fallback(tmp_path, monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "sk-env")
    assert settings.load_api_key(tmp_path) == "sk-env"
    settings.save_api_key(tmp_path, "sk-saved")
    assert settings.load_api_key(tmp_path) == "sk-saved"
