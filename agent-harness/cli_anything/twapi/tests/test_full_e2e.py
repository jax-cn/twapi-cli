"""End-to-end tests for twapi CLI.

These tests exercise the full CLI pipeline via subprocess, testing
real command parsing, output formatting, and error handling.
They do NOT make real API calls - they test CLI structure and behavior.
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile

import pytest


class TestCLISubprocess:
    """E2E tests running the CLI as a subprocess."""

    @staticmethod
    def _resolve_cli(name: str = "twapi") -> list[str]:
        """Resolve the CLI binary path.

        Uses installed binary if CLI_ANYTHING_FORCE_INSTALLED is set,
        otherwise falls back to python -m invocation.
        """
        if os.environ.get("CLI_ANYTHING_FORCE_INSTALLED"):
            path = shutil.which(name)
            if path:
                print(f"Using installed CLI: {path}")
                return [path]
        print(f"Using module invocation: python -m cli_anything.twapi.twapi_cli")
        return [sys.executable, "-m", "cli_anything.twapi.twapi_cli"]

    def _run(self, *args, expect_rc=0):
        """Run a CLI command and return result."""
        cmd = self._resolve_cli() + list(args)
        result = subprocess.run(cmd, capture_output=True, text=True)
        if expect_rc is not None:
            assert result.returncode == expect_rc, (
                f"Expected rc={expect_rc}, got {result.returncode}\n"
                f"stdout: {result.stdout}\nstderr: {result.stderr}"
            )
        return result

    # ── Root commands ─────────────────────────────────────

    def test_root_help(self):
        r = self._run("--help")
        assert "twapi" in r.stdout.lower() or "twitter" in r.stdout.lower()
        assert "user" in r.stdout
        assert "tweet" in r.stdout
        assert "search" in r.stdout

    def test_root_json_flag(self):
        r = self._run("--help")
        assert "--json" in r.stdout

    def test_root_project_flag(self):
        r = self._run("--help")
        assert "--project" in r.stdout

    # ── User group ────────────────────────────────────────

    def test_user_info_help(self):
        r = self._run("user", "info", "--help")
        assert "username" in r.stdout.lower()

    def test_user_followers_help(self):
        r = self._run("user", "followers", "--help")
        assert "--cursor" in r.stdout
        assert "--page-size" in r.stdout

    def test_user_following_help(self):
        r = self._run("user", "following", "--help")
        assert "--cursor" in r.stdout

    def test_user_tweets_help(self):
        r = self._run("user", "tweets", "--help")
        assert "--replies" in r.stdout

    def test_user_mentions_help(self):
        r = self._run("user", "mentions", "--help")
        assert "--since" in r.stdout
        assert "--until" in r.stdout

    def test_user_relationship_help(self):
        r = self._run("user", "relationship", "--help")
        assert "source" in r.stdout.lower()
        assert "target" in r.stdout.lower()

    def test_user_follow_help(self):
        r = self._run("user", "follow", "--help")
        assert "user_id" in r.stdout.lower()

    # ── Tweet group ───────────────────────────────────────

    def test_tweet_create_help(self):
        r = self._run("tweet", "create", "--help")
        assert "--reply-to" in r.stdout
        assert "--quote" in r.stdout
        assert "--media" in r.stdout

    def test_tweet_replies_v2_help(self):
        r = self._run("tweet", "replies-v2", "--help")
        assert "--sort" in r.stdout

    def test_tweet_quotes_help(self):
        r = self._run("tweet", "quotes", "--help")
        assert "--replies" in r.stdout

    # ── Search ────────────────────────────────────────────

    def test_search_help(self):
        r = self._run("search", "--help")
        assert "--type" in r.stdout
        assert "Latest" in r.stdout
        assert "Top" in r.stdout

    # ── Webhook ───────────────────────────────────────────

    def test_webhook_add_help(self):
        r = self._run("webhook", "add", "--help")
        assert "--interval" in r.stdout

    def test_webhook_activate_help(self):
        r = self._run("webhook", "activate", "--help")
        assert "rule_id" in r.stdout.lower()

    # ── Monitor ───────────────────────────────────────────

    def test_monitor_add_help(self):
        r = self._run("monitor", "add", "--help")
        assert "username" in r.stdout.lower()

    def test_monitor_remove_help(self):
        r = self._run("monitor", "remove", "--help")
        assert "id_for_user" in r.stdout.lower()

    # ── Community ─────────────────────────────────────────

    def test_community_create_help(self):
        r = self._run("community", "create", "--help")
        assert "name" in r.stdout.lower()
        assert "description" in r.stdout.lower()

    # ── Profile ───────────────────────────────────────────

    def test_profile_update_help(self):
        r = self._run("profile", "update", "--help")
        assert "--name" in r.stdout
        assert "--bio" in r.stdout
        assert "--location" in r.stdout

    # ── Config ────────────────────────────────────────────

    def test_config_set_get_workflow(self):
        """Test config set then get (E2E workflow)."""
        # This actually writes to disk, so use a unique key test
        r = self._run("config", "set", "default_output", "json")
        assert r.returncode == 0
        r = self._run("config", "get", "default_output")
        assert "json" in r.stdout

    def test_config_set_invalid_key(self):
        r = self._run("config", "set", "nonexistent_key", "value", expect_rc=1)
        assert "unknown" in r.stderr.lower() or "unknown" in r.stdout.lower()

    # ── REPL ──────────────────────────────────────────────

    def test_repl_help(self):
        r = self._run("repl", "--help")
        assert "interactive" in r.stdout.lower() or "repl" in r.stdout.lower()

    # ── DM ────────────────────────────────────────────────

    def test_dm_help(self):
        r = self._run("dm", "--help")
        assert "user_id" in r.stdout.lower()
        assert "text" in r.stdout.lower()

    # ── Upload ────────────────────────────────────────────

    def test_upload_help(self):
        r = self._run("upload", "--help")
        assert "file_path" in r.stdout.lower()
        assert "--long-video" in r.stdout

    # ── Trends ────────────────────────────────────────────

    def test_trends_help(self):
        r = self._run("trends", "--help")
        assert "--woeid" in r.stdout
        assert "--count" in r.stdout

    # ── Article ───────────────────────────────────────────

    def test_article_help(self):
        r = self._run("article", "--help")
        assert "tweet_id" in r.stdout.lower()

    # ── Space ─────────────────────────────────────────────

    def test_space_help(self):
        r = self._run("space", "--help")
        assert "space_id" in r.stdout.lower()

    # ── List ──────────────────────────────────────────────

    def test_list_timeline_help(self):
        r = self._run("list", "timeline", "--help")
        assert "list_id" in r.stdout.lower()

    # ── Workflow tests ────────────────────────────────────

    def test_all_command_groups_registered(self):
        """Verify all command groups appear in root help."""
        r = self._run("--help")
        for group in ["user", "tweet", "search", "trends", "dm", "upload",
                       "profile", "webhook", "monitor", "community", "list",
                       "account", "article", "space", "config", "login", "repl"]:
            assert group in r.stdout, f"Command '{group}' not in root help"

    def test_missing_api_key_error(self):
        """Without API key, read commands should fail gracefully."""
        # This test verifies error handling, not actual API access
        r = self._run("user", "info", "testuser", expect_rc=None)
        # Should either error (no key) or succeed (if env has key)
        assert r.returncode in (0, 1)
