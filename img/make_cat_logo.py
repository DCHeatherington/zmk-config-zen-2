from PIL import Image, ImageOps, ImageFilter, ImageDraw
from pathlib import Path

src = Path(
    r"C:\Users\donal\.cursor\projects\c-Users-donal-Documents-Repo-zmk-config-zen-2\assets"
    r"\icon-192-9a63e82e-ad09-4b6e-aaae-ac643bd9644f.jpg"
)
out = Path(__file__).resolve().parent
TARGET = (80, 38)
ASPECT = 80 / 38
FACE_CX = 86  # upper-ink centroid from analysis
# Shift crop window down slightly to include more muzzle (was top=0 backup)
TOP_OFFSET = 8

img = Image.open(src).convert("RGB")
w, h = img.size
gray = ImageOps.grayscale(img)
bw_src = gray.point(lambda p: 0 if p < 180 else 255)
print(f"source: {w}x{h}")


def face_crop(src_img, zoom, face_cx=FACE_CX, top_offset=0):
    """Center horizontally on face; optional top_offset nudges window down."""
    cw = min(w, int(round(w / zoom)))
    ch = int(round(cw / ASPECT))
    if ch > h:
        ch = h
        cw = int(round(ch * ASPECT))
    left = int(round(face_cx - cw / 2))
    left = max(0, min(w - cw, left))
    top = max(0, min(h - ch, top_offset))
    return src_img.crop((left, top, left + cw, top + ch)), (left, top, cw, ch)


def thicken(bw_l, radius=1):
    out_img = bw_l
    for _ in range(radius):
        out_img = out_img.filter(ImageFilter.MinFilter(3))
    return out_img


def to_logo(crop_l, thicken_r=0, resample=Image.Resampling.BOX, thr=128):
    g = crop_l
    if thicken_r:
        g = thicken(g, thicken_r)
    g2 = g.resize(TARGET, resample)
    return g2.point(lambda p: 255 if p > thr else 0, mode="1")


def up(bw, f=10):
    return ImageOps.colorize(
        bw.convert("L").resize((TARGET[0] * f, TARGET[1] * f), Image.Resampling.NEAREST),
        black="black",
        white="white",
    )


candidates = {
    "full_box": to_logo(bw_src, 0, Image.Resampling.BOX),
    "full_thick1": to_logo(bw_src, 1, Image.Resampling.BOX),
}

# Primary: same zoom as backup, window shifted down slightly
crop, geom = face_crop(bw_src, 1.65, top_offset=TOP_OFFSET)
print(f"primary crop: {geom} (top_offset={TOP_OFFSET})")
chosen_name = f"z1_65_down{TOP_OFFSET}"
chosen = to_logo(crop, 0, Image.Resampling.BOX)
candidates[chosen_name] = chosen
candidates["z1_65_box_backup_framing"] = to_logo(
    face_crop(bw_src, 1.65, top_offset=0)[0], 0, Image.Resampling.BOX
)

for z in (1.5, 1.65, 1.8):
    for off in (0, TOP_OFFSET, TOP_OFFSET + 3):
        c, g = face_crop(bw_src, z, top_offset=off)
        key = f"z{str(z).replace('.', '_')}_d{off}"
        candidates[key] = to_logo(c, 0, Image.Resampling.BOX)
        print(f"{key}: {g}")

chosen.save(out / "cat_logo_80x38.png")
up(chosen, 10).save(out / "cat_logo_1bit_preview.png")

names = list(candidates.keys())
cols = 3
rows = (len(names) + cols - 1) // cols
cell_w, cell_h = 800, 380
sheet = Image.new("RGB", (20 + cols * cell_w, 30 + rows * (cell_h + 28)), "white")
d = ImageDraw.Draw(sheet)
for i, name in enumerate(names):
    r, c = divmod(i, cols)
    x, y = 10 + c * cell_w, 28 + r * (cell_h + 28)
    sheet.paste(up(candidates[name], 10), (x, y))
    mark = " <<" if name == chosen_name else ""
    d.text((x, y - 16), f"{name}{mark}", fill="black")
    candidates[name].save(out / f"cat_logo_80x38_{name}.png")
sheet.save(out / "cat_logo_1bit_variants.png")

crop_rgb, geom = face_crop(img, 1.65, top_offset=TOP_OFFSET)
crop_rgb.resize((800, 380), Image.Resampling.NEAREST).save(
    out / "cat_logo_face_crop_preview.png"
)
print("chosen geom", geom)

sx = sy = 4
panel = Image.new("RGB", (80 * sx, 128 * sy), "white")
d = ImageDraw.Draw(panel)
d.rectangle([10 * sx, 4 * sy, 70 * sx, 18 * sy], outline="black", width=2)
d.rectangle([70 * sx, 8 * sy, 74 * sx, 14 * sy], fill="black")
d.rectangle([12 * sx, 6 * sy, 55 * sx, 16 * sy], fill="black")
d.ellipse([30 * sx, 28 * sy, 50 * sx, 48 * sy], outline="black", width=2)
d.text((28 * sx, 50 * sy), "BT 1", fill="black")
panel.paste(up(chosen, 4), (0, (128 - 38 - 5) * sy))
d.rectangle([0, 0, 80 * sx - 1, 128 * sy - 1], outline="#888", width=1)
panel.save(out / "cat_logo_display_mock.png")

combo = Image.new(
    "RGB",
    (20 + 800 + 20 + 800 + 20 + panel.width + 20, 50 + max(380, panel.height) + 20),
    "#ececec",
)
cd = ImageDraw.Draw(combo)
combo.paste(crop_rgb.resize((800, 380), Image.Resampling.NEAREST), (20, 40))
cd.text((20, 14), f"Face crop zoom 1.65, shifted down {TOP_OFFSET}px (backup = top=0)", fill="black")
combo.paste(up(chosen, 10), (840, 40))
cd.text((840, 14), f"1-bit 80x38 — {chosen_name} (10x)", fill="black")
combo.paste(panel, (1660, 40))
cd.text((1660, 14), "On 80x128 Zen panel (4x)", fill="black")
combo.save(out / "cat_logo_preview_combo.png")
print("primary", chosen_name)
