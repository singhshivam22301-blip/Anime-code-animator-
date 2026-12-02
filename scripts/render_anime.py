import json
import math
import os
import subprocess
from pathlib import Path
from PIL import Image, ImageDraw

WIDTH, HEIGHT = 1280, 720
SCALE = 2  # 2x supersampling for crisp anime linework
FPS = 24
DURATION_SEC = 4
TOTAL_FRAMES = FPS * DURATION_SEC

ROOT = Path(__file__).resolve().parent.parent
PALETTE = json.loads((ROOT / "assets" / "palette.json").read_text())


def hex_rgba(hex_str, alpha=255):
    h = hex_str.lstrip("#")
    return tuple(int(h[i:i+2], 16) for i in (0, 2, 4)) + (alpha,)


def draw_sky_and_clouds(draw, w, h, pan_x):
    for y in range(0, h, 4):
        t = y / h
        r1, g1, b1, _ = hex_rgba(PALETTE["sky_top"])
        r2, g2, b2, _ = hex_rgba(PALETTE["sky_bottom"])
        c = (
            int(r1 + (r2 - r1) * t),
            int(g1 + (g2 - g1) * t),
            int(b1 + (b2 - b1) * t),
            255,
        )
        draw.rectangle([0, y, w, y + 4], fill=c)

    cloud_col = hex_rgba(PALETTE["cloud"], 210)
    for cx, cy, rx, ry in [(320, 210, 260, 65), (920, 170, 320, 75), (1560, 250, 280, 60)]:
        x = (cx - pan_x * 0.15) % (w + 600) - 300
        draw.ellipse([x - rx, cy - ry, x + rx, cy + ry], fill=cloud_col)


def draw_city_parallax(draw, w, h, pan_x):
    ink = hex_rgba(PALETTE["ink"])
    horizon_y = int(h * 0.62)

    # Far skyline
    far_col = hex_rgba(PALETTE["far_building"])
    for i, (bx, bw, bh) in enumerate([(180, 140, 320), (360, 110, 260), (1050, 150, 380), (1260, 180, 300)]):
        x = bx - pan_x * 0.3
        draw.rectangle([x, horizon_y - bh, x + bw, horizon_y], fill=far_col)

    # Midground street buildings (left & right)
    light = hex_rgba(PALETTE["mid_building_light"])
    shadow = hex_rgba(PALETTE["mid_building_shadow"])
    glass = hex_rgba(PALETTE["glass_tint"])

    left_buildings = [(0, 260, 620), (260, 170, 520)]
    for bx, bw, bh in left_buildings:
        x = bx - pan_x * 0.65
        draw.rectangle([x, horizon_y - bh, x + bw, horizon_y], fill=light, outline=ink, width=4)
        draw.rectangle([x + bw - 35, horizon_y - bh, x + bw, horizon_y], fill=shadow, outline=ink, width=3)
        for wy in range(horizon_y - bh + 45, horizon_y - 40, 65):
            draw.rectangle([x + 24, wy, x + bw - 55, wy + 36], fill=glass, outline=ink, width=3)

    right_buildings = [(w - 430, 180, 540), (w - 250, 280, 650)]
    for bx, bw, bh in right_buildings:
        x = bx - pan_x * 0.65
        draw.rectangle([x, horizon_y - bh, x + bw, horizon_y], fill=light, outline=ink, width=4)
        draw.rectangle([x, horizon_y - bh, x + 35, horizon_y], fill=shadow, outline=ink, width=3)
        for wy in range(horizon_y - bh + 45, horizon_y - 40, 65):
            draw.rectangle([x + 55, wy, x + bw - 24, wy + 36], fill=glass, outline=ink, width=3)

    # Road & crosswalk
    draw.rectangle([0, horizon_y, w, h], fill=hex_rgba(PALETTE["road"]), outline=ink, width=4)
    cw_col = hex_rgba(PALETTE["crosswalk"])
    for i in range(-1, 8):
        x0 = i * 260 + 80 - pan_x * 0.85
        poly = [(x0, h - 180), (x0 + 130, h - 180), (x0 + 175, h), (x0 - 45, h)]
        draw.polygon(poly, fill=cw_col)

    # Overhead power lines
    for y_off in [160, 225, 290]:
        draw.line([(0, y_off), (w // 2, y_off + 35), (w, y_off - 10)], fill=ink, width=4)


def draw_sakura_petals(draw, w, h, frame_idx):
    petal_col = hex_rgba(PALETTE["sakura"])
    ink = hex_rgba(PALETTE["ink"], 140)
    for i in range(18):
        px = (i * 157 + frame_idx * (6 + (i % 4))) % (w + 100) - 50
        py = (i * 97 + frame_idx * (5 + (i % 3)) + int(20 * math.sin(frame_idx * 0.1 + i))) % h
        draw.ellipse([px, py, px + 18, py + 11], fill=petal_col, outline=ink, width=2)


def draw_character(draw, cx, cy, char_frame):
    """Draws cel-shaded character on 2s (char_frame updates every 2 frames)."""
    ink = hex_rgba(PALETTE["ink"])
    breathe_y = math.sin(char_frame * 0.28) * 5
    hair_bob = math.sin((char_frame - 1) * 0.28) * 4
    is_blink = (char_frame % 36) in (33, 34)

    y = cy + breathe_y

    # Raglan torso (white center + blue sleeves)
    torso = [(cx - 115, y + 320), (cx - 95, y + 110), (cx + 95, y + 110), (cx + 115, y + 320)]
    draw.polygon(torso, fill=hex_rgba(PALETTE["shirt_white"]), outline=ink, width=6)
    draw.polygon([(cx + 55, y + 110), (cx + 95, y + 110), (cx + 115, y + 320), (cx + 68, y + 320)],
                 fill=hex_rgba(PALETTE["shirt_white_shadow"]))

    # Left & right blue sleeves
    l_sleeve = [(cx - 95, y + 110), (cx - 190, y + 250), (cx - 125, y + 275), (cx - 90, y + 175)]
    r_sleeve = [(cx + 95, y + 110), (cx + 190, y + 250), (cx + 125, y + 275), (cx + 90, y + 175)]
    draw.polygon(l_sleeve, fill=hex_rgba(PALETTE["shirt_blue"]), outline=ink, width=6)
    draw.polygon(r_sleeve, fill=hex_rgba(PALETTE["shirt_blue"]), outline=ink, width=6)

    # Neck + cel shadow
    draw.rectangle([cx - 28, y + 40, cx + 28, y + 120], fill=hex_rgba(PALETTE["skin"]), outline=ink, width=6)
    draw.polygon([(cx - 26, y + 42), (cx + 26, y + 42), (cx + 26, y + 82), (cx - 26, y + 66)],
                 fill=hex_rgba(PALETTE["skin_shadow"]))

    # Ears
    draw.ellipse([cx - 102, y - 35, cx - 58, y + 12], fill=hex_rgba(PALETTE["skin"]), outline=ink, width=6)
    draw.ellipse([cx + 58, y - 35, cx + 102, y + 12], fill=hex_rgba(PALETTE["skin"]), outline=ink, width=6)

    # Head
    head_poly = [
        (cx - 72, y - 90), (cx + 72, y - 90),
        (cx + 72, y + 10), (cx, y + 58), (cx - 72, y + 10)
    ]
    draw.polygon(head_poly, fill=hex_rgba(PALETTE["skin"]), outline=ink, width=6)

    # Subtle cheek blush
    blush = hex_rgba(PALETTE["blush"], 140)
    draw.ellipse([cx - 58, y + 4, cx - 26, y + 20], fill=blush)
    draw.ellipse([cx + 26, y + 4, cx + 58, y + 20], fill=blush)

    # Eyes & square glasses
    if is_blink:
        draw.line([(cx - 48, y - 22), (cx - 18, y - 22)], fill=ink, width=6)
        draw.line([(cx + 18, y - 22), (cx + 48, y - 22)], fill=ink, width=6)
    else:
        draw.ellipse([cx - 38, y - 34, cx - 22, y - 10], fill=ink)
        draw.ellipse([cx + 22, y - 34, cx + 38, y - 10], fill=ink)

    lens = hex_rgba(PALETTE["glasses_lens"], 110)
    frame = hex_rgba(PALETTE["glasses_frame"])
    draw.rectangle([cx - 64, y - 46, cx - 8, y - 2], fill=lens, outline=frame, width=7)
    draw.rectangle([cx + 8, y - 46, cx + 64, y - 2], fill=lens, outline=frame, width=7)
    draw.line([(cx - 8, y - 28), (cx + 8, y - 28)], fill=frame, width=7)

    # Nose & mouth
    draw.line([(cx, y + 6), (cx - 3, y + 14)], fill=ink, width=4)
    draw.line([(cx - 10, y + 32), (cx + 10, y + 32)], fill=ink, width=5)

    # Spiky black hair with secondary bounce
    hy = y + hair_bob
    hair_poly = [
        (cx - 85, hy - 25), (cx - 125, hy - 85), (cx - 80, hy - 105),
        (cx - 95, hy - 145), (cx - 25, hy - 165), (cx + 35, hy - 155),
        (cx + 95, hy - 185), (cx + 105, hy - 125), (cx + 135, hy - 95),
        (cx + 85, hy - 25), (cx + 55, hy - 65), (cx, hy - 52), (cx - 55, hy - 68)
    ]
    draw.polygon(hair_poly, fill=hex_rgba(PALETTE["hair"]), outline=ink, width=6)


def main():
    frames_dir = ROOT / "frames"
    frames_dir.mkdir(exist_ok=True)

    w, h = WIDTH * SCALE, HEIGHT * SCALE
    for f in range(TOTAL_FRAMES):
        img = Image.new("RGBA", (w, h))
        draw = ImageDraw.Draw(img)

        pan_x = f * 2.5  # Smooth camera pan on 1s
        char_frame = f // 2  # Character animated on 2s

        draw_sky_and_clouds(draw, w, h, pan_x)
        draw_city_parallax(draw, w, h, pan_x)
        draw_character(draw, w // 2, int(h * 0.62), char_frame)
        draw_sakura_petals(draw, w, h, f)

        final_img = img.resize((WIDTH, HEIGHT), Image.Resampling.LANCZOS).convert("RGB")
        final_img.save(frames_dir / f"frame_{f:04d}.png")

    out_mp4 = ROOT / "output.mp4"
    subprocess.run(
        [
            "ffmpeg", "-y",
            "-framerate", str(FPS),
            "-i", str(frames_dir / "frame_%04d.png"),
            "-c:v", "libx264",
            "-pix_fmt", "yuv420p",
            str(out_mp4),
        ],
        check=True,
    )
    print(f"Rendered {out_mp4}")


if __name__ == "__main__":
    main()
