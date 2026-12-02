import unittest

from sqlalchemy import create_engine

from app.core.database import DatabaseConnection
from app.core.models import Base


class DatabaseConnectionTests(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine("sqlite://")
        Base.metadata.create_all(self.engine)

    def tearDown(self):
        self.engine.dispose()

    def test_positional_placeholders_return_mapping_rows(self):
        connection = DatabaseConnection(self.engine.connect())
        with connection:
            connection.execute(
                "INSERT INTO users (id, email, name, created_at) VALUES (?, %s, ?, ?)",
                ("user-1", "user@example.com", "Example User", 1.0),
            )

        row = connection.execute(
            "SELECT id, email, name FROM users WHERE id = ?", ("user-1",)
        ).fetchone()
        self.assertEqual(row["email"], "user@example.com")
        self.assertEqual(row["name"], "Example User")
        connection.close()

    def test_context_rolls_back_on_error(self):
        connection = DatabaseConnection(self.engine.connect())
        with self.assertRaisesRegex(RuntimeError, "rollback"):
            with connection:
                connection.execute(
                    "INSERT INTO users (id, email, name, created_at) VALUES (?, ?, ?, ?)",
                    ("user-2", "rollback@example.com", "Rollback", 2.0),
                )
                raise RuntimeError("rollback")

        count = connection.execute(
            "SELECT COUNT(*) AS count FROM users"
        ).fetchone()["count"]
        self.assertEqual(count, 0)
        connection.close()


if __name__ == "__main__":
    unittest.main()
