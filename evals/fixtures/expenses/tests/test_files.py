import unittest

from expenses import ValidationError
from expenses.files import content_type, safe_name


class FileTests(unittest.TestCase):
    def test_type_comes_from_the_content(self):
        self.assertEqual(content_type(b"\x89PNG\r\n\x1a\nrest"), "image/png")
        self.assertEqual(content_type(b"\xff\xd8\xffrest"), "image/jpeg")
        self.assertEqual(content_type(b"%PDF-1.7"), "application/pdf")

    def test_other_content(self):
        for data in (b"MZ program", b""):
            with self.subTest(data=data), self.assertRaisesRegex(ValidationError, "not a PNG, JPEG or PDF"):
                content_type(data)

    def test_safe_name(self):
        self.assertEqual(safe_name("../../etc/taxi März 3.pdf"), "taxi-M-rz-3.pdf")
        self.assertEqual(safe_name(r"C:\scans\taxi.pdf"), "taxi.pdf")
        with self.assertRaisesRegex(ValidationError, "no usable name"):
            safe_name("../")
