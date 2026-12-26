import unittest

from PIL import Image

from prepare import prepare


class PreparationTests(unittest.TestCase):
    def test_crop_and_denoise_are_independent(self):
        image = Image.new("RGB", (7, 6), "white")
        image.putpixel((3, 2), (0, 0, 0))
        crop = "2,1,6,4"
        self.assertEqual(prepare(image, crop).getpixel((1, 1)), (0, 0, 0))
        self.assertEqual(prepare(image, denoise=True).size, image.size)
        result = prepare(image, crop, True)
        self.assertEqual(result.size, (4, 3))
        self.assertEqual(result.getpixel((1, 1)), (255, 255, 255))
        self.assertEqual(image.getpixel((3, 2)), (0, 0, 0))

    def test_invalid_bounds(self):
        image = Image.new("RGB", (7, 6))
        for crop in ("", "1,2,3", "-1,1,3,4", "1,2,8,4", "0,0,2,7", "1,1,1,3", "1,3,2,1"):
            with self.subTest(crop=crop), self.assertRaises(ValueError):
                prepare(image, crop)
