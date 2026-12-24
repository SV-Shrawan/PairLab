import sqlite3
import unittest

from reviews import comparison


class ComparisonTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.addCleanup(self.db.close)
        self.db.execute("CREATE TABLE jobs(id INTEGER PRIMARY KEY, room, rev, src, state, result)")

    def add(self, rev, src, state="done", result="ok"):
        self.db.execute("INSERT INTO jobs VALUES(NULL,1,?,?,?,?)", (rev, src, state, result))

    def test_distinct_successful_versions(self):
        self.add(1, "old")
        self.add(1, "old")
        self.add(2, "draft", "running")
        self.assertEqual(comparison(self.db, 1)["versions"], [])
        self.add(3, "new")
        self.add(3, "new", result="latest")
        self.add(4, "failed", "error")
        versions = comparison(self.db, 1)["versions"]
        self.assertEqual([v["rev"] for v in versions], [1, 3])
        self.assertEqual(versions[1]["result"], "latest")

    def test_alignment(self):
        self.add(1, "a\nb\nc\nd")
        self.add(2, "b\nC\nd\ne")
        rows = comparison(self.db, 1)["rows"]
        self.assertEqual(rows[0], ["delete", 1, "a", None, ""])
        self.assertEqual(rows[2], ["replace", 3, "c", 2, "C"])
        self.assertEqual(rows[-1], ["insert", None, "", 4, "e"])

    def test_large_documents_keep_feedback(self):
        self.add(1, "a\n" * 1500)
        self.add(2, "b")
        self.assertIsNone(comparison(self.db, 1)["rows"])


if __name__ == "__main__":
    unittest.main()
