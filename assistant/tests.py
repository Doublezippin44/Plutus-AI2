import os
from types import SimpleNamespace
from unittest.mock import patch

import httpx
from django.contrib.auth import get_user_model
from django.test import SimpleTestCase, TestCase, override_settings
from openai import AuthenticationError, RateLimitError

from .models import ChatMessage
from .openai_client import AIProviderError, ask_openai


class GroqClientTests(SimpleTestCase):
    @patch.dict(os.environ, {"GROQ_API_KEY": ""})
    def test_missing_key_is_explicit(self):
        with self.assertRaises(AIProviderError) as raised:
            ask_openai("What is a stock?")
        self.assertEqual(raised.exception.code, "missing_api_key")

    @patch.dict(os.environ, {"GROQ_API_KEY": "test-not-real"}, clear=False)
    @patch("assistant.openai_client.OpenAI")
    def test_success(self, client_cls):
        client_cls.return_value.chat.completions.create.return_value = SimpleNamespace(
            choices=[SimpleNamespace(message=SimpleNamespace(content="  Hello  "))]
        )
        self.assertEqual(ask_openai("Hello"), "Hello")
        self.assertEqual(
            client_cls.call_args.kwargs["base_url"],
            "https://api.groq.com/openai/v1",
        )

    @patch.dict(os.environ, {"GROQ_API_KEY": "test-not-real"}, clear=False)
    @patch("assistant.openai_client.OpenAI")
    def test_revoked_key_is_safe(self, client_cls):
        response = httpx.Response(
            401, request=httpx.Request("POST", "https://api.groq.com/openai/v1/chat/completions")
        )
        client_cls.return_value.chat.completions.create.side_effect = AuthenticationError(
            "sensitive upstream detail", response=response, body={}
        )
        with self.assertRaises(AIProviderError) as raised:
            ask_openai("Hello")
        self.assertEqual(raised.exception.code, "invalid_api_key")
        self.assertNotIn("sensitive upstream detail", str(raised.exception))

    @patch.dict(os.environ, {"GROQ_API_KEY": "test-not-real"}, clear=False)
    @patch("assistant.openai_client.OpenAI")
    def test_rate_limit_is_distinct(self, client_cls):
        response = httpx.Response(
            429, request=httpx.Request("POST", "https://api.groq.com/openai/v1/chat/completions")
        )
        client_cls.return_value.chat.completions.create.side_effect = RateLimitError(
            "retry later", response=response, body={}
        )
        with self.assertRaises(AIProviderError) as raised:
            ask_openai("Hello")
        self.assertEqual(raised.exception.code, "rate_limited")
        self.assertEqual(raised.exception.status_code, 429)


class ChatEndpointTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(
            username="groq-test-user", password="test-password-for-tests"
        )
        self.client.force_login(self.user)

    @patch("assistant.views.ask_openai")
    def test_provider_failure_returns_error_without_saving_chat(self, mocked_ai):
        mocked_ai.side_effect = AIProviderError(
            "AI authentication failed.", code="invalid_api_key", status_code=503
        )
        response = self.client.post(
            "/api/assistant/chat/",
            data='{"message":"Hello"}',
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 503)
        self.assertEqual(response.json()["code"], "invalid_api_key")
        self.assertEqual(ChatMessage.objects.count(), 0)

    @patch("assistant.views.ask_openai")
    def test_login_required(self, mocked_ai):
        self.client.logout()
        response = self.client.post(
            "/api/assistant/chat/", data='{"message":"Hello"}', content_type="application/json",
        )
        self.assertIn(response.status_code, (401, 403))
        mocked_ai.assert_not_called()

    @override_settings(CHAT_MAX_MESSAGE_LENGTH=5)
    @patch("assistant.views.ask_openai")
    def test_rejects_invalid_messages_before_upstream_calls(self, mocked_ai):
        for payload in ('{"message":123}', '{"message":"      "}', '{"message":"123456"}', '[]'):
            with self.subTest(payload=payload):
                response = self.client.post(
                    "/api/assistant/chat/", data=payload, content_type="application/json",
                )
                self.assertEqual(response.status_code, 400)
        mocked_ai.assert_not_called()

    @override_settings(CHAT_REQUESTS_PER_MINUTE=1)
    @patch("assistant.views.ask_openai", return_value="Test response")
    @patch("assistant.views.timezone.now")
    def test_chat_limit_resets_and_is_per_account(self, mock_now, mocked_ai):
        from datetime import datetime, timezone

        def post():
            return self.client.post(
                "/api/assistant/chat/", data='{"message":"Hello"}', content_type="application/json",
            )

        mock_now.return_value = datetime(2026, 12, 8, 12, 0, 1, tzinfo=timezone.utc)
        self.assertEqual(post().status_code, 200)
        blocked = post()
        self.assertEqual(blocked.status_code, 429)
        self.assertEqual(blocked.json()["code"], "chat_rate_limited")
        self.assertEqual(blocked["Retry-After"], "59")
        second = get_user_model().objects.create_user(username="second-test-user")
        self.client.force_login(second)
        self.assertEqual(post().status_code, 200)
        self.client.force_login(self.user)
        mock_now.return_value = datetime(2026, 12, 8, 12, 1, 0, tzinfo=timezone.utc)
        self.assertEqual(post().status_code, 200)
        self.assertEqual(mocked_ai.call_count, 3)


class SnapshotRestoreTests(TestCase):
    def test_dry_run_counts_without_printing_identities_or_writing(self):
        import io
        import sqlite3
        from pathlib import Path
        from tempfile import TemporaryDirectory

        from django.core.management import call_command
        from django.core.management.base import CommandError

        with TemporaryDirectory() as temporary:
            source = Path(temporary) / "snapshot.sqlite3"
            with sqlite3.connect(source) as db:
                db.execute("CREATE TABLE auth_user (id INTEGER, username TEXT, is_active INTEGER, date_joined TEXT)")
                db.execute("INSERT INTO auth_user VALUES (1, 'fixture-name', 1, NULL)")
            out = io.StringIO()
            call_command("restore_snapshot_accounts", str(source), stdout=out)
            self.assertIn("1 account identities found", out.getvalue())
            self.assertNotIn("fixture-name", out.getvalue())
            with self.assertRaisesMessage(CommandError, "requires the designated private PostgreSQL target"):
                call_command("restore_snapshot_accounts", str(source), apply=True)
            self.assertFalse(get_user_model().objects.exists())
