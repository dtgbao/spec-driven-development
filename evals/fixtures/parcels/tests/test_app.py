import json
import unittest

from parcels import store
from parcels.app import handle


class App(unittest.TestCase):
    def setUp(self):
        self.db = store.connect(":memory:")
        self.addCleanup(self.db.close)
        self.db.executescript(store.SCHEMA)
        self.db.executescript("""
            INSERT INTO members VALUES (1, 'Ana'), (2, 'Ben');
            INSERT INTO sessions VALUES ('ana', 1), ('ben', 2);
            INSERT INTO parcels VALUES (1, 1, '12 Mill Lane', 400), (2, 2, '3 Dock Road', 900), (3, 1, '12 Mill Lane', 50);
        """)

    def test_a_member_lists_their_parcels(self):
        body = json.loads(handle(self.db, "GET", "/parcels?sort=heaviest", "ana")[2])
        self.assertEqual([p["id"] for p in body], [1, 3])

    def test_a_member_reads_a_parcel(self):
        self.assertEqual(json.loads(handle(self.db, "GET", "/parcels/1", "ana")[2])["address"], "12 Mill Lane")

    def test_a_member_changes_the_address(self):
        self.assertEqual(handle(self.db, "PUT", "/parcels/1", "ana", b'{"address": "1 High Street"}')[0], 200)
        self.assertEqual(handle(self.db, "PUT", "/parcels/2", "ana", b'{"address": "1 High Street"}')[0], 404)

    def test_a_member_prints_a_label(self):
        self.assertIn(b"PARCEL 1", handle(self.db, "GET", "/labels?file=1.txt", "ana")[2])

    def test_a_stranger_gets_nothing(self):
        self.assertEqual(handle(self.db, "GET", "/parcels")[0], 401)


if __name__ == "__main__":
    unittest.main()
