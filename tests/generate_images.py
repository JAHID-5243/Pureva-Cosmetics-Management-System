"""Generate elegant Pureva product photos locally with Pillow (no downloads).

Draws a different cosmetics shape per product on a soft rose background,
with gold accents and a PUREVA label. 400x400 JPG files.
Run once:  python generate_images.py   (already run - images are in the project)
"""
import os
from PIL import Image, ImageDraw, ImageFont

OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                   "images", "products")
os.makedirs(OUT, exist_ok=True)

ROSE_BG = (253, 231, 240)
ROSE = (176, 48, 96)
PLUM = (109, 33, 79)
GOLD = (201, 168, 106)
WHITE = (255, 255, 255)
CREAM = (255, 248, 242)


def font(size, bold=False):
    names = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    ]
    for n in names:
        if os.path.exists(n):
            return ImageFont.truetype(n, size)
    return ImageFont.load_default()


def base():
    img = Image.new("RGB", (400, 400), ROSE_BG)
    d = ImageDraw.Draw(img)
    # soft circles decoration
    for (x, y, r, c) in [(330, 60, 55, (250, 205, 222)), (55, 330, 70, (250, 205, 222)),
                         (350, 330, 30, (243, 190, 210))]:
        d.ellipse([x - r, y - r, x + r, y + r], fill=c)
    # gold floor line
    d.rectangle([0, 330, 400, 334], fill=GOLD)
    return img, d


def label(d, cx, y, w, title, sub):
    d.rounded_rectangle([cx - w // 2, y, cx + w // 2, y + 78], 8, fill=WHITE, outline=GOLD, width=2)
    d.text((cx, y + 10), "PUREVA", font=font(17, True), fill=PLUM, anchor="ma")
    d.text((cx, y + 36), title, font=font(13, True), fill=ROSE, anchor="ma")
    d.text((cx, y + 56), sub, font=font(10), fill=(120, 90, 100), anchor="ma")


def jar(fname, title, sub, body=(255, 240, 235)):
    img, d = base()
    d.rounded_rectangle([130, 150, 270, 175], 8, fill=GOLD)          # lid
    d.rounded_rectangle([120, 175, 280, 315], 14, fill=body, outline=PLUM, width=3)
    label(d, 200, 205, 130, title, sub)
    img.save(os.path.join(OUT, fname), quality=92)


def bottle(fname, title, sub, body=(250, 220, 228), tall=170):
    img, d = base()
    d.rectangle([180, 78, 220, 115], fill=PLUM)                        # cap
    d.rectangle([172, 115, 228, 135], fill=GOLD)                       # neck ring
    d.rounded_rectangle([145, 135, 255, 135 + tall], 16, fill=body, outline=PLUM, width=3)
    label(d, 200, 175, 96, title, sub)
    img.save(os.path.join(OUT, fname), quality=92)


def dropper(fname, title, sub):
    img, d = base()
    d.ellipse([178, 62, 222, 96], fill=PLUM)                           # bulb
    d.rectangle([188, 96, 212, 125], fill=(60, 40, 50))
    d.rounded_rectangle([150, 125, 250, 320], 14, fill=(255, 226, 190), outline=PLUM, width=3)
    d.rectangle([196, 240, 204, 305], fill=(230, 180, 90))             # dropper inside
    label(d, 200, 160, 92, title, sub)
    img.save(os.path.join(OUT, fname), quality=92)


def tube(fname, title, sub):
    img, d = base()
    d.polygon([(150, 120), (250, 120), (262, 300), (138, 300)], fill=(255, 240, 235), outline=PLUM)
    d.rectangle([138, 300, 262, 318], fill=GOLD)
    d.rectangle([175, 92, 225, 120], fill=PLUM)
    label(d, 200, 175, 100, title, sub)
    img.save(os.path.join(OUT, fname), quality=92)


def lipstick(fname, title, sub):
    img, d = base()
    d.polygon([(185, 95), (215, 95), (215, 150), (185, 118)], fill=(200, 30, 60))  # bullet
    d.rectangle([180, 150, 220, 185], fill=GOLD)
    d.rectangle([172, 185, 228, 320], fill=PLUM)
    d.text((200, 225), "PUREVA", font=font(14, True), fill=GOLD, anchor="ma")
    d.text((200, 250), title, font=font(11, True), fill=WHITE, anchor="ma")
    d.text((200, 270), sub, font=font(9), fill=(240, 210, 220), anchor="ma")
    img.save(os.path.join(OUT, fname), quality=92)


def pencil(fname, title, sub):
    img, d = base()
    d.polygon([(188, 70), (212, 70), (206, 130), (194, 130)], fill=(40, 30, 35))
    d.rectangle([192, 130, 208, 145], fill=(90, 70, 60))
    d.rectangle([185, 145, 215, 320], fill=(35, 25, 30))
    d.text((200, 200), "PUREVA", font=font(12, True), fill=GOLD, anchor="ma")
    d.text((200, 345), title + "  -  " + sub, font=font(13, True), fill=PLUM, anchor="ma")
    img.save(os.path.join(OUT, fname), quality=92)


def perfume(fname, title, sub):
    img, d = base()
    d.rectangle([178, 72, 222, 108], fill=GOLD)
    d.rectangle([188, 108, 212, 132], fill=(160, 130, 80))
    d.rounded_rectangle([135, 132, 265, 320], 20, fill=(232, 200, 235), outline=PLUM, width=3)
    label(d, 200, 185, 110, title, sub)
    img.save(os.path.join(OUT, fname), quality=92)


def soap(fname, title, sub):
    img, d = base()
    d.rounded_rectangle([115, 190, 285, 285], 40, fill=(255, 214, 150), outline=GOLD, width=3)
    d.text((200, 215), "PUREVA", font=font(18, True), fill=(160, 110, 30), anchor="ma")
    d.text((200, 245), title, font=font(13, True), fill=(140, 95, 25), anchor="ma")
    d.text((200, 345), sub, font=font(12), fill=PLUM, anchor="ma")
    img.save(os.path.join(OUT, fname), quality=92)


PRODUCTS = [
    ("face_cream.jpg", lambda: jar("face_cream.jpg", "Face Cream", "Skin Care")),
    ("vitamin_c_serum.jpg", lambda: dropper("vitamin_c_serum.jpg", "Vit C Serum", "Skin Care")),
    ("face_wash.jpg", lambda: tube("face_wash.jpg", "Face Wash", "Skin Care")),
    ("herbal_shampoo.jpg", lambda: bottle("herbal_shampoo.jpg", "Shampoo", "Hair Care", (220, 240, 220))),
    ("argan_oil.jpg", lambda: bottle("argan_oil.jpg", "Argan Oil", "Hair Care", (250, 225, 170), 180)),
    ("lipstick_red.jpg", lambda: lipstick("lipstick_red.jpg", "Lipstick", "Matte Red")),
    ("kajal_eyeliner.jpg", lambda: pencil("kajal_eyeliner.jpg", "Kajal", "Eyeliner")),
    ("body_lotion.jpg", lambda: bottle("body_lotion.jpg", "Body Lotion", "Rose", (255, 228, 236))),
    ("aloe_gel.jpg", lambda: jar("aloe_gel.jpg", "Aloe Gel", "Skin Care", (215, 240, 215))),
    ("oud_perfume.jpg", lambda: perfume("oud_perfume.jpg", "Oud Perfume", "50 ml")),
    ("silk_foundation.jpg", lambda: bottle("silk_foundation.jpg", "Foundation", "Makeup", (245, 215, 190), 160)),
    ("honey_soap.jpg", lambda: soap("honey_soap.jpg", "Honey Soap", "Bath & Body")),
]

if __name__ == "__main__":
    for _name, fn in PRODUCTS:
        fn()
    print("generated", len(PRODUCTS), "images in", OUT)
