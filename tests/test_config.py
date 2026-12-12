import io
import os
import stat
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

from ai_cli import cli, config


class ConfigTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        root = Path(temp.name)
        self.profile = root / "profile"
        self.saved = self.profile / ".env"
        self.project = root / ".env"
        for context in (
            patch.dict(os.environ, clear=True),
            patch.multiple(config, USER_CONFIG_DIR=self.profile, USER_ENV_FILE=self.saved),
            patch.object(config, "_project_env_file", return_value=self.project),
            patch.object(config, "_interactive", return_value=False),
            redirect_stdout(io.StringIO()),
        ):
            context.__enter__()
            self.addCleanup(context.__exit__, None, None, None)

    def test_project_opt_in_and_precedence(self):
        config.save_key_to_user_config("saved")
        self.project.write_text(
            "OPENROUTER_API_KEY=project\nMODEL=project-model\nSYSTEM_PROMPT=project-prompt\nOTHER=ignored\n",
            encoding="utf-8",
        )
        default = config.load_settings([])
        self.assertEqual((default.api_key, default.model, default.system_prompt), ("saved", config.DEFAULT_MODEL, ""))
        opted_in = config.load_settings(["--project-env"])
        self.assertEqual((opted_in.api_key, opted_in.model, opted_in.system_prompt), ("project", "project-model", "project-prompt"))
        self.assertEqual(dict(os.environ), {})
        with patch.dict(os.environ, OPENROUTER_API_KEY="environment"):
            self.assertEqual(config.load_settings(["--project-env"]).api_key, "environment")
            self.assertEqual(config.load_settings(["--project-env", "--api-key", "flag"]).api_key, "flag")

    @unittest.skipUnless(os.name == "posix", "POSIX permission bits")
    def test_fresh_and_legacy_configs_are_private(self):
        config.save_key_to_user_config("saved")
        self.assertEqual(stat.S_IMODE(self.profile.stat().st_mode), 0o700)
        self.assertEqual(stat.S_IMODE(self.saved.stat().st_mode), 0o600)
        self.profile.chmod(0o755)
        self.saved.chmod(0o644)
        self.assertEqual(config.load_settings([]).api_key, "saved")
        self.assertEqual(stat.S_IMODE(self.profile.stat().st_mode), 0o700)
        self.assertEqual(stat.S_IMODE(self.saved.stat().st_mode), 0o600)

    def test_failed_replace_preserves_previous_config_and_cleans_temp_file(self):
        config.save_key_to_user_config("old")
        before = self.saved.read_bytes()
        with patch.object(Path, "replace", side_effect=PermissionError("denied")):
            with self.assertRaises(PermissionError):
                config.save_key_to_user_config("new")
        self.assertEqual(self.saved.read_bytes(), before)
        self.assertEqual(list(self.profile.iterdir()), [self.saved])

    def test_key_update_preserves_other_settings(self):
        self.profile.mkdir()
        self.saved.write_text("MODEL=chosen\nexport OPENROUTER_API_KEY=old\n", encoding="utf-8")
        config.save_key_to_user_config("new")
        self.assertEqual(self.saved.read_text(encoding="utf-8"), "MODEL=chosen\nOPENROUTER_API_KEY=new\n")

    def test_first_run_saves_then_reuses_key(self):
        with patch.object(config, "_interactive", return_value=True), patch.object(
            config, "_prompt_for_api_key", return_value="entered"
        ) as prompt:
            self.assertEqual(config.load_settings([]).api_key, "entered")
            self.assertEqual(config.load_settings([]).api_key, "entered")
        prompt.assert_called_once_with()

    def test_save_failure_keeps_key_for_current_session(self):
        with patch.object(config, "_interactive", return_value=True), patch.object(
            config, "_prompt_for_api_key", return_value="entered"
        ), patch.object(config, "save_key_to_user_config", side_effect=PermissionError("denied")):
            self.assertEqual(config.load_settings([]).api_key, "entered")
        self.assertFalse(self.saved.exists())

    def test_headless_missing_key_does_not_prompt_or_build_client(self):
        with patch.object(config, "_prompt_for_api_key") as prompt, patch.object(cli, "build_client") as client:
            self.assertEqual(cli.main([]), 1)
        prompt.assert_not_called()
        client.assert_not_called()
