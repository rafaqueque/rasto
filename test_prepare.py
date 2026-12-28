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

    def test_rotate_clockwise_before_crop(self):
        image = Image.new("RGB", (5, 3), "white")
        image.putpixel((0, 0), (0, 0, 0))
        result = prepare(image, rotate=90)
        self.assertEqual(result.size, (3, 5))
        self.assertEqual(result.getpixel((2, 0)), (0, 0, 0))
        self.assertEqual(prepare(image, rotate=180).size, image.size)
        with self.assertRaises(ValueError):
            prepare(image, rotate=45)

    def test_invalid_bounds(self):
        image = Image.new("RGB", (7, 6))
        for crop in ("", "1,2,3", "-1,1,3,4", "1,2,8,4", "0,0,2,7", "1,1,1,3", "1,3,2,1"):
            with self.subTest(crop=crop), self.assertRaises(ValueError):
                prepare(image, crop)

    def test_auto_follows_tilted_margin_and_skips_heading(self):
        from PIL import ImageDraw
        image = Image.new("RGB", (240, 320), "white")
        draw = ImageDraw.Draw(image)
        draw.line((30, 0, 38, 319), fill="black", width=3)
        draw.line((40, 10, 230, 10), fill="black")
        for y in range(32, 320, 16):
            draw.line((0, y, 22, y), fill="black", width=2)
            draw.line((45, y, 230, y), fill="black", width=2)
        result = prepare(image, "auto")
        self.assertTrue(190 <= result.width <= 200)
        self.assertTrue(288 <= result.height < 310)
        mirrored = prepare(image.transpose(Image.Transpose.FLIP_LEFT_RIGHT), "auto")
        self.assertLessEqual(abs(mirrored.width - result.width), 3)

    def test_auto_keeps_ambiguous_scans(self):
        from PIL import ImageDraw
        image = Image.new("RGB", (200, 300), "white")
        draw = ImageDraw.Draw(image)
        for x in (None, 100, 198):
            if x is not None:
                draw.line((x, 0, x, 299), fill="black", width=3)
            self.assertEqual(prepare(image, "auto").tobytes(), image.tobytes())

    def test_retry_doubles_the_prepared_region_without_changing_it(self):
        from prepare import enlarged
        source = Image.new("RGB", (40, 30), "white")
        region = prepare(source, "5,5,35,25")
        self.assertEqual(enlarged(region).size, (60, 40))
        self.assertEqual(region.size, (30, 20))
        with self.assertRaises(ValueError):
            enlarged(Image.new("L", (2001, 2000)))
