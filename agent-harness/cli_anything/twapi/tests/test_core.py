"""Unit tests for twapi CLI - no external API calls."""
import json
import os
import subprocess
import sys
from unittest.mock import patch, MagicMock

import pytest
from click.testing import CliRunner

from cli_anything.twapi.twapi_cli import cli

from cli_anything.twapi.core.config import load_config, save_config, get_api_key, CONFIG_FILE
from cli_anything.twapi.core.client import Client, APIError, BASE_URL
from cli_anything.twapi.utils.output import format_number, print_user, print_tweet


# ── Config tests ──────────────────────────────────────────

class TestConfig:
    def test_load_config_defaults(self, tmp_path, monkeypatch):
        monkeypatch.setattr("cli_anything.twapi.core.config.CONFIG_DIR", tmp_path)
        monkeypatch.setattr("cli_anything.twapi.core.config.CONFIG_FILE", tmp_path / "config.json")
        cfg = load_config()
        assert cfg["api_key"] == ""
        assert cfg["default_output"] == "text"

    def test_save_and_load_config(self, tmp_path, monkeypatch):
        monkeypatch.setattr("cli_anything.twapi.core.config.CONFIG_DIR", tmp_path)
        monkeypatch.setattr("cli_anything.twapi.core.config.CONFIG_FILE", tmp_path / "config.json")
        save_config({"api_key": "test123", "login_cookie": "", "proxy": "", "default_output": "json"})
        cfg = load_config()
        assert cfg["api_key"] == "test123"
        assert cfg["default_output"] == "json"

    def test_get_api_key_from_env(self, monkeypatch):
        monkeypatch.setenv("TWAPI_API_KEY", "env_key_123")
        assert get_api_key() == "env_key_123"


# ── Client tests ──────────────────────────────────────────

class TestClient:
    def test_client_sets_header(self):
        c = Client(api_key="test_key")
        assert c.session.headers.get("x-api-key") == "test_key"

    def test_auth_body(self):
        c = Client(api_key="k", login_cookie="cookie123", proxy="http://p:1234")
        body = c._auth_body({"tweet_id": "999"})
        assert body["login_cookies"] == "cookie123"
        assert body["proxy"] == "http://p:1234"
        assert body["tweet_id"] == "999"

    def test_handle_response_success(self):
        c = Client(api_key="k")
        mock_resp = MagicMock()
        mock_resp.status_code = 200
        mock_resp.json.return_value = {"status": "success", "data": {"id": "1"}}
        result = c._handle_response(mock_resp)
        assert result["status"] == "success"

    def test_handle_response_api_error(self):
        c = Client(api_key="k")
        mock_resp = MagicMock()
        mock_resp.status_code = 400
        mock_resp.json.return_value = {"error": 123, "message": "Bad request"}
        with pytest.raises(APIError) as exc_info:
            c._handle_response(mock_resp)
        assert exc_info.value.error_code == 123
        assert "Bad request" in exc_info.value.message

    def test_handle_response_status_error(self):
        c = Client(api_key="k")
        mock_resp = MagicMock()
        mock_resp.status_code = 200
        mock_resp.json.return_value = {"status": "error", "msg": "Not found"}
        with pytest.raises(APIError):
            c._handle_response(mock_resp)

    @patch("cli_anything.twapi.core.client.requests.Session")
    def test_get_user_info(self, mock_session_cls):
        mock_session = MagicMock()
        mock_resp = MagicMock()
        mock_resp.status_code = 200
        mock_resp.json.return_value = {
            "status": "success", "msg": "",
            "data": {"userName": "test", "name": "Test User", "followers": 100}
        }
        mock_session.get.return_value = mock_resp
        mock_session.headers = {}
        mock_session_cls.return_value = mock_session

        c = Client(api_key="key")
        c.session = mock_session
        result = c.get_user_info("test")
        assert result["data"]["userName"] == "test"
        mock_session.get.assert_called_once()

    @patch("cli_anything.twapi.core.client.requests.Session")
    def test_advanced_search(self, mock_session_cls):
        mock_session = MagicMock()
        mock_resp = MagicMock()
        mock_resp.status_code = 200
        mock_resp.json.return_value = {
            "tweets": [{"id": "1", "text": "hello"}],
            "has_next_page": False, "next_cursor": ""
        }
        mock_session.get.return_value = mock_resp
        mock_session.headers = {}
        mock_session_cls.return_value = mock_session

        c = Client(api_key="key")
        c.session = mock_session
        result = c.advanced_search("test query", "Latest")
        assert len(result["tweets"]) == 1

    @patch("cli_anything.twapi.core.client.requests.Session")
    def test_create_tweet(self, mock_session_cls):
        mock_session = MagicMock()
        mock_resp = MagicMock()
        mock_resp.status_code = 200
        mock_resp.json.return_value = {"tweet_id": "12345", "status": "success", "msg": ""}
        mock_session.post.return_value = mock_resp
        mock_session.headers = {}
        mock_session_cls.return_value = mock_session

        c = Client(api_key="key", login_cookie="cookie", proxy="http://p:1")
        c.session = mock_session
        result = c.create_tweet("Hello world!")
        assert result["tweet_id"] == "12345"
        call_args = mock_session.post.call_args
        body = call_args[1]["json"]
        assert body["tweet_text"] == "Hello world!"
        assert body["login_cookies"] == "cookie"


# ── Output tests ──────────────────────────────────────────

class TestOutput:
    def test_format_number(self):
        assert format_number(500) == "500"
        assert format_number(1500) == "1.5K"
        assert format_number(2_500_000) == "2.5M"
        assert format_number(None) == "0"

    def test_print_user(self, capsys):
        user = {"userName": "testuser", "name": "Test", "isBlueVerified": True,
                "followers": 1000, "following": 50}
        print_user(user)
        out = capsys.readouterr().out
        assert "@testuser" in out
        assert "1.0K" in out

    def test_print_tweet(self, capsys):
        tweet = {
            "author": {"userName": "poster"},
            "text": "Hello world",
            "id": "123",
            "createdAt": "2024-01-01",
            "likeCount": 42, "retweetCount": 5,
            "replyCount": 3, "viewCount": 1000,
        }
        print_tweet(tweet)
        out = capsys.readouterr().out
        assert "@poster" in out
        assert "Hello world" in out
        assert "42" in out


# ── CLI subprocess tests ──────────────────────────────────

class TestCLISubprocess:
    @staticmethod
    def _resolve_cli():
        if os.environ.get("CLI_ANYTHING_FORCE_INSTALLED"):
            import shutil
            path = shutil.which("twapi")
            if path:
                return [path]
        return [sys.executable, "-m", "cli_anything.twapi.twapi_cli"]

    def test_cli_help(self):
        cmd = self._resolve_cli() + ["--help"]
        result = subprocess.run(cmd, capture_output=True, text=True)
        assert result.returncode == 0
        assert "twapi" in result.stdout.lower() or "twitter" in result.stdout.lower()

    def test_cli_user_help(self):
        cmd = self._resolve_cli() + ["user", "--help"]
        result = subprocess.run(cmd, capture_output=True, text=True)
        assert result.returncode == 0
        assert "info" in result.stdout
        assert "followers" in result.stdout

    def test_cli_tweet_help(self):
        cmd = self._resolve_cli() + ["tweet", "--help"]
        result = subprocess.run(cmd, capture_output=True, text=True)
        assert result.returncode == 0
        assert "get" in result.stdout
        assert "create" in result.stdout

    def test_cli_search_help(self):
        cmd = self._resolve_cli() + ["search", "--help"]
        result = subprocess.run(cmd, capture_output=True, text=True)
        assert result.returncode == 0
        assert "query" in result.stdout.lower()

    def test_cli_webhook_help(self):
        cmd = self._resolve_cli() + ["webhook", "--help"]
        result = subprocess.run(cmd, capture_output=True, text=True)
        assert result.returncode == 0

    def test_cli_monitor_help(self):
        cmd = self._resolve_cli() + ["monitor", "--help"]
        result = subprocess.run(cmd, capture_output=True, text=True)
        assert result.returncode == 0

    def test_cli_community_help(self):
        cmd = self._resolve_cli() + ["community", "--help"]
        result = subprocess.run(cmd, capture_output=True, text=True)
        assert result.returncode == 0

    def test_cli_config_help(self):
        cmd = self._resolve_cli() + ["config", "--help"]
        result = subprocess.run(cmd, capture_output=True, text=True)
        assert result.returncode == 0
        assert "set" in result.stdout
        assert "get" in result.stdout

    def test_cli_profile_help(self):
        cmd = self._resolve_cli() + ["profile", "--help"]
        result = subprocess.run(cmd, capture_output=True, text=True)
        assert result.returncode == 0

    def test_cli_trends_help(self):
        cmd = self._resolve_cli() + ["trends", "--help"]
        result = subprocess.run(cmd, capture_output=True, text=True)
        assert result.returncode == 0
        assert "woeid" in result.stdout


class TestSearchProvider:
    def test_default_search_keeps_twapi(self, monkeypatch):
        monkeypatch.setenv("BLIPBIRD_API_KEY", "other")
        with patch("cli_anything.twapi.twapi_cli.get_client") as client:
            client.return_value.advanced_search.return_value = {"tweets": []}
            result = CliRunner().invoke(cli, ["search", "demo"])
        assert result.exit_code == 0
        client.return_value.advanced_search.assert_called_once_with("demo", "Latest", "")

    @patch("cli_anything.twapi.core.client.requests.get")
    def test_search_uses_separate_key_and_cursor(self, get, monkeypatch):
        monkeypatch.setenv("BLIPBIRD_API_KEY", "search-only")
        page = {"tweets": [], "has_next_page": True, "next_cursor": "next"}
        get.return_value.status_code = 200
        get.return_value.json.return_value = page
        with patch("cli_anything.twapi.twapi_cli.get_client") as legacy:
            result = CliRunner().invoke(cli, [
                "--api-key", "old", "--json", "search", "demo", "--blipbird",
                "--type", "Top", "--cursor", "current",
            ])
        assert result.exit_code == 0
        assert json.loads(result.output) == page
        legacy.assert_not_called()
        get.assert_called_once_with(
            "https://api.blipbird.com/twitter/tweet/advanced_search",
            params={"query": "demo", "queryType": "Top", "cursor": "current"},
            headers={"x-api-key": "search-only"}, timeout=20, allow_redirects=False,
        )

    @patch("cli_anything.twapi.core.client.requests.get")
    def test_missing_key_never_uses_legacy_key(self, get, monkeypatch):
        monkeypatch.delenv("BLIPBIRD_API_KEY", raising=False)
        result = CliRunner().invoke(cli, ["--api-key", "old", "search", "demo", "--blipbird"])
        assert result.exit_code == 1
        assert "BLIPBIRD_API_KEY" in result.output
        get.assert_not_called()

    @pytest.mark.parametrize("status,body", [
        (302, {}), (429, {}), (200, {"status": "error"}), (200, {}),
    ])
    @patch("cli_anything.twapi.core.client.requests.get")
    def test_no_retry_or_fallback(self, get, monkeypatch, status, body):
        monkeypatch.setenv("BLIPBIRD_API_KEY", "search-only")
        get.return_value.status_code = status
        get.return_value.json.return_value = body
        with patch("cli_anything.twapi.twapi_cli.get_client") as legacy:
            result = CliRunner().invoke(cli, ["--json", "search", "demo", "--blipbird"])
        assert result.exit_code == 1
        assert json.loads(result.output)["error"]
        get.assert_called_once()
        legacy.assert_not_called()
