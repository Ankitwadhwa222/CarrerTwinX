import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from app.core.database import load_env_file
from app.core.settings import get_cors_origins, get_session_cookie_settings


class RuntimeSettingsTests(unittest.TestCase):
    def test_backend_env_local_precedes_base_env_but_not_process_environment(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            project_dir = Path(temp_dir)
            backend_dir = project_dir / "backend"
            core_dir = backend_dir / "app" / "core"
            core_dir.mkdir(parents=True)
            fake_database_module = core_dir / "database.py"
            (backend_dir / ".env.local").write_text(
                "DATABASE_URL=postgresql://local.example.test/local_db\n"
                "CAREERTWIN_TEST_ENV=local\n",
                encoding="utf-8",
            )
            (backend_dir / ".env").write_text(
                "DATABASE_URL=postgresql://base.example.test/base_db\n"
                "CAREERTWIN_TEST_ENV=base\n",
                encoding="utf-8",
            )

            with patch("app.core.database.__file__", str(fake_database_module)):
                with patch.dict(os.environ, {}, clear=True):
                    load_env_file()
                    self.assertEqual(
                        os.environ["DATABASE_URL"],
                        "postgresql://local.example.test/local_db",
                    )
                    self.assertEqual(os.environ["CAREERTWIN_TEST_ENV"], "local")

                with patch.dict(
                    os.environ,
                    {"DATABASE_URL": "postgresql://process.example.test/process_db"},
                    clear=True,
                ):
                    load_env_file()
                    self.assertEqual(
                        os.environ["DATABASE_URL"],
                        "postgresql://process.example.test/process_db",
                    )

    def test_cookie_security_is_required_for_cross_site_cookie_mode(self):
        with patch.dict(
            os.environ,
            {
                "CAREERTWIN_COOKIE_SECURE": "false",
                "CAREERTWIN_COOKIE_SAMESITE": "none",
            },
            clear=False,
        ):
            with self.assertRaisesRegex(RuntimeError, "must be true"):
                get_session_cookie_settings()

        with patch.dict(
            os.environ,
            {
                "CAREERTWIN_COOKIE_SECURE": "true",
                "CAREERTWIN_COOKIE_SAMESITE": "none",
            },
            clear=False,
        ):
            self.assertEqual(get_session_cookie_settings(), (True, "none"))

    def test_cors_origins_are_normalized_and_empty_configuration_is_rejected(self):
        with patch.dict(
            os.environ,
            {"CAREERTWIN_CORS_ORIGINS": " https://app.example.test/ , https://admin.example.test "},
            clear=False,
        ):
            self.assertEqual(
                get_cors_origins(),
                ["https://app.example.test", "https://admin.example.test"],
            )

        with patch.dict(os.environ, {"CAREERTWIN_CORS_ORIGINS": " , "}, clear=False):
            with self.assertRaisesRegex(RuntimeError, "at least one allowed origin"):
                get_cors_origins()


if __name__ == "__main__":
    unittest.main()
