"""One-shot generator for the ZeroHub brand icon (assets/icon.png + assets/icon.ico)."""

from PIL import Image, ImageDraw, ImageFilter

SIZE = 1024  # supersampled master size


def _rounded_square_mask(size: int, radius: float) -> Image.Image:
    mask = Image.new("L", (size, size), 0)
    d = ImageDraw.Draw(mask)
    d.rounded_rectangle([0, 0, size - 1, size - 1], radius=radius, fill=255)
    return mask


def _gradient_bg(size: int, top=(0x25, 0x2A, 0x41), bottom=(0x16, 0x19, 0x26)) -> Image.Image:
    img = Image.new("RGB", (size, size))
    d = ImageDraw.Draw(img)
    for y in range(size):
        t = y / max(size - 1, 1)
        r = round(top[0] + (bottom[0] - top[0]) * t)
        g = round(top[1] + (bottom[1] - top[1]) * t)
        b = round(top[2] + (bottom[2] - top[2]) * t)
        d.line([(0, y), (size, y)], fill=(r, g, b))
    return img


def _z_polygon(size: int):
    """Bold geometric Z as a single 8-vertex polygon, normalized to unit square."""
    pts_norm = [
        (0.26, 0.27), (0.74, 0.27), (0.74, 0.395),
        (0.47, 0.605), (0.74, 0.605), (0.74, 0.73),
        (0.26, 0.73), (0.26, 0.605),
    ]
    return [(x * size, y * size) for x, y in pts_norm]


def build_master() -> Image.Image:
    s = SIZE

    bg = _gradient_bg(s).convert("RGBA")

    # Thin light border inset from the edge
    border_w = max(int(s * 0.012), 2)
    inset = int(s * 0.035)
    d = ImageDraw.Draw(bg, "RGBA")
    d.rounded_rectangle(
        [inset, inset, s - 1 - inset, s - 1 - inset],
        radius=int(s * 0.20),
        outline=(255, 255, 255, 60),
        width=border_w,
    )

    z_pts = _z_polygon(s)

    # Neon glow: blue -> violet vertical gradient masked by the Z shape
    grad = Image.new("RGB", (1, s))
    for y in range(s):
        t = y / max(s - 1, 1)
        r = round(0x6C + (0x8B - 0x6C) * t)
        g = round(0x8E + (0x5C - 0x8E) * t)
        b = round(0xEF + (0xF6 - 0xEF) * t)
        grad.putpixel((0, y), (r, g, b))
    z_mask = Image.new("L", (s, s), 0)
    ImageDraw.Draw(z_mask).polygon(z_pts, fill=255)

    glow = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    glow.paste(grad.resize((s, s)), (0, 0), z_mask)

    # Two glow passes: wide soft halo + tight bright halo
    halo_wide = glow.filter(ImageFilter.GaussianBlur(radius=s * 0.035))
    halo_tight = glow.filter(ImageFilter.GaussianBlur(radius=s * 0.012))

    out = bg.convert("RGBA")
    out.alpha_composite(halo_wide)
    out.alpha_composite(halo_tight)
    out.alpha_composite(glow)  # crisp gradient Z on top

    # Clip everything to the rounded-square silhouette (transparent corners)
    mask = _rounded_square_mask(s, radius=int(s * 0.21))
    out.putalpha(mask)

    return out


def main():
    master = build_master()
    png = master.resize((256, 256), Image.LANCZOS)
    png.save("assets/icon.png")

    sizes = [16, 32, 48, 64, 128, 256]
    layers = [master.resize((sz, sz), Image.LANCZOS).convert("RGBA") for sz in sizes]
    png.save(
        "assets/icon.ico",
        format="ICO",
        append_images=layers[1:],
        sizes=[(sz, sz) for sz in sizes],
    )
    print("Wrote assets/icon.png and assets/icon.ico")


if __name__ == "__main__":
    main()