import os
import unittest
from unittest.mock import patch

from app.core.settings import get_cors_origins, get_session_cookie_settings


class RuntimeSettingsTests(unittest.TestCase):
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
