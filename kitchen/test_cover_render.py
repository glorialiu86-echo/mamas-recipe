from io import BytesIO
from unittest import TestCase

from PIL import Image

from kitchen.cover_render import render


def jpeg(image):
    buffer = BytesIO()
    image.save(buffer, "JPEG", quality=90)
    return buffer.getvalue()


def mask(box):
    image = Image.new("L", (192, 192))
    image.paste(255, box)
    return jpeg(image)


class CoverRenderTests(TestCase):
    def test_invalid_masks_leave_the_original_available(self):
        photo = jpeg(Image.new("RGB", (320, 240)))
        for data in (
            b"broken",
            jpeg(Image.new("L", (192, 191))),
            mask((0, 0, 192, 192)),
            mask((0, 0, 10, 192)),
            mask((0, 32, 120, 192)),
            mask((0, 0, 120, 173)),
        ):
            with self.subTest(length=len(data)):
                self.assertIsNone(render(photo, data))
        self.assertIsNone(render(b"broken", mask((0, 0, 90, 192))))

    def test_diagonal_subject_outline_and_lower_photo(self):
        photo = Image.new("RGB", (960, 720), "#003366")
        photo.paste("#963211", (0, 480, 960, 720))
        data = render(jpeg(photo), mask((32, 0, 160, 192)))
        self.assertLessEqual(len(data), 600000)
        with Image.open(BytesIO(data)) as cover:
            self.assertEqual(cover.format, "WEBP")
            self.assertEqual(cover.size, photo.size)
            self.assertEqual(cover.getpixel((480, 30))[3], 255)
            self.assertEqual(cover.getpixel((40, 140))[3], 0)
            self.assertEqual(cover.getpixel((920, 140))[3], 255)
            # Left boundary x=160 scales around x=480 to x=146.56 and x=152.
            self.assertGreater(min(cover.getpixel((149, 60))[:3]), 190)
            self.assertEqual(
                cover.getchannel("A").crop((0, 180, 960, 720)).getextrema(), (255, 255)
            )
            self.assertLess(
                max(abs(a - b) for a, b in zip(cover.getpixel((20, 510)), (150, 50, 17))), 8
            )

    def test_stickers_use_rightmost_free_slot_and_skip_occupied_slots(self):
        photo = jpeg(Image.new("RGB", (360, 480)))
        sizes = []
        for width in (60, 61, 62, 172):
            data = render(photo, mask((0, 0, width, 192)))
            self.assertLessEqual(len(data), 100000)
            with Image.open(BytesIO(data)) as cover:
                alpha = cover.getchannel("A")
                if width == 172:
                    self.assertIsNone(alpha.crop((330, 0, 360, 36)).getbbox())
                    continue
                self.assertIsNone(alpha.crop((190, 0, 305, 36)).getbbox())
                sizes.append(alpha.crop((306, 0, 342, 36)).histogram()[255])
        heart, rays, star = sizes
        self.assertGreater(rays, 30)
        self.assertGreater(star, rays)
        self.assertGreater(heart, star)
