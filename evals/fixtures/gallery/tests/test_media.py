import struct
import unittest

from gallery import AssetError, media


class MediaTests(unittest.TestCase):
    def test_image_gets_half_of_its_size(self):
        data = b"RIMG" + struct.pack(">HH", 4, 2) + bytes([10, 20, 0, 0, 30, 40, 0, 4])
        self.assertEqual(media.process(data), b"RIMG" + struct.pack(">HH", 2, 1) + bytes([25, 1]))

    def test_each_frame_of_a_video_gets_half_of_its_size(self):
        data = b"RVID" + struct.pack(">HHH", 2, 2, 3) + bytes([8] * 4 + [16] * 4 + [24] * 4)
        self.assertEqual(media.process(data), b"RVID" + struct.pack(">HHH", 1, 1, 3) + bytes([8, 16, 24]))

    def test_refuses_another_file(self):
        with self.assertRaisesRegex(AssetError, "not an image or a video"):
            media.kind(b"%PDF-1.7 and more")
        with self.assertRaisesRegex(AssetError, "damaged image"):
            media.kind(b"RIMG" + struct.pack(">HH", 4, 2) + b"short")
