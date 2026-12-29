"""Render an original silent stage cue. See README.md for the frame map."""
from pathlib import Path
import argparse
import shutil
import subprocess
import sys

import moderngl as gl
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
W, H, FPS, FRAMES = 1920, 1080, 30, 270
S = 2  # Oversample the ink bounds before creating the text masks.
ROMAN = "BodoniModa-VariableFont_opsz,wght.ttf"
ITALIC = "BodoniModa-Italic-VariableFont_opsz,wght.ttf"
SANS = "Inter-Medium.ttf"


def lettering(args):
    """Layout from visible glyphs, so overhanging italic capitals stay centered."""
    def mask(text, font_path, size, spacing=0):
        font = ImageFont.truetype(font_path, size * S)
        if Path(font_path).name in {ROMAN, ITALIC}:
            font.set_variation_by_axes([500, 22])
        parts = list(text) if spacing else [text]
        advance = [font.getlength(t) + S * spacing for t in parts]
        im = Image.new('L', (int(sum(advance)) + size * 2 * S, size * 3 * S))
        d = ImageDraw.Draw(im)
        x = size * S
        for t, dx in zip(parts, advance):
            d.text((x, 2 * size * S), t, font=font, fill=255, anchor='ls')
            x += dx
        box = im.getbbox()
        if box is None:
            raise ValueError('Empty text')
        return im.crop(box), 2 * size * S - box[1]

    def card(words, sub, width, y, sub_y, small_size=34):
        out = Image.new('L', (W, H))
        parts = [mask(t, f, z, k) for t, f, z, k in words]
        gap = 45 * S
        # Align a shared baseline even if just one word contains a descender.
        baseline = max(top for _, top in parts)
        height = baseline + max(m.height - top for m, top in parts)
        row = Image.new('L', (sum(m.width for m, _ in parts) + gap*(len(parts)-1), height))
        x = 0
        for part, top in parts:
            row.paste(part, (x, baseline - top))
            x += part.width + gap
        for im, max_width, cy, max_height in [
            (row, width, y, 208), (mask(sub, args.sans, small_size, 11)[0], 100 if sub_y == 693 else 494, sub_y, 40)
        ]:
            scale = min(max_width/im.width, max_height/im.height, 1/S)
            im = im.resize((max(1, round(im.width*scale)), max(1, round(im.height*scale))), Image.Resampling.LANCZOS)
            out.paste(im, ((W-im.width)//2, cy-im.height//2))
        return out

    first, _, last = args.artist.strip().partition(' ')
    name = [(first, args.italic, 270, 0)]
    if last:
        name.append((last, args.roman, 270, 0))
    return Image.merge('RGB', [
        card([(args.show.upper(), args.roman, 237, 5)], "IN CONCERT", 1370, 561, 755),
        card([("NEXT ARTIST", args.roman, 175, 9)], args.number, 1150, 527, 693, 54),
        card(name, args.show.upper() + "   /   " + args.number, 1420, 558, 769),
    ])


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--artist", default="Aster Thread")
    p.add_argument("--show", default="TIDEGLASS")
    p.add_argument("--number", default="01")
    p.add_argument("--roman", default=ROMAN)
    p.add_argument("--italic", default=ITALIC)
    p.add_argument("--sans", default=SANS)
    p.add_argument("--out", type=Path, default=Path("render.mp4"))
    p.add_argument("--still", type=int, choices=range(FRAMES), metavar="0..269",
                   help="Render one PNG frame. Specify --out filename.png.")
    p.add_argument("--egl", action="store_true", help="Use the EGL backend on Linux.")
    p.add_argument("--force", action="store_true", help="Replace an existing output file.")
    args = p.parse_args()
    if args.out.exists() and not args.force:
        p.error("Choose a new --out file or pass --force to replace it.")
    if not args.show.strip() or not args.number.strip() or not args.artist.strip() or len(args.artist) > 36 or len(args.show) > 20 or len(args.number) > 4:
        p.error('Use a short display name, title and cue number.')
    if args.out.suffix.lower() != ('.png' if args.still is not None else '.mp4'):
        p.error('Use .png with --still, .mp4 otherwise.')
    try:
        masks_image = lettering(args)
    except OSError as exc:
        sys.exit(f"Could not load the fonts. Set --roman, --italic and --sans to local font files ({exc}).")
    ctx = gl.create_standalone_context(require=330, **({"backend": "egl"} if args.egl else {}))
    program = ctx.program(vertex_shader="""#version 330
        void main() {
            vec2 p=vec2(gl_VertexID==1 ? 3.0 : -1.0, gl_VertexID==2 ? 3.0 : -1.0);
            gl_Position=vec4(p,0.,1.);
        }""", fragment_shader=(HERE / 'glass.frag').read_text(encoding='utf-8'))
    frame = ctx.simple_framebuffer((W, H), components=4)
    frame.use()
    vao = ctx.vertex_array(program, [])
    masks = ctx.texture((W,H), 3, masks_image.tobytes())
    masks.repeat_x = masks.repeat_y = False
    masks.use(location=0)
    program["ink"].value = 0

    def render(i):
        program["frame"].value = float(i)
        vao.render(vertices=3)
        # The GLSL coordinate system intentionally puts the first row at the top.
        return frame.read(components=3, alignment=1)

    if args.still is not None:
        Image.frombytes("RGB", (W,H), render(args.still)).save(args.out)
        return
    if not shutil.which("ffmpeg"):
        sys.exit("Install FFmpeg with libx264 and put it on PATH.")
    command = [
        "ffmpeg", "-y" if args.force else "-n", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
        "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-an", "-map_metadata", "-1",
        "-vf", "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p",
        "-colorspace", "bt709", "-color_trc", "bt709", "-color_primaries", "bt709",
        "-c:v", "libx264", "-threads", "6", "-preset", "medium", "-crf", "16",
        "-movflags", "+faststart", str(args.out),
    ]
    with subprocess.Popen(command, stdin=subprocess.PIPE) as ffmpeg:
        for i in range(FRAMES):
            ffmpeg.stdin.write(render(i))
            if i % 30 == 29:
                print(f"{i+1}/{FRAMES}", flush=True)
        ffmpeg.stdin.close()
        if ffmpeg.wait():
            sys.exit("FFmpeg failed.")


if __name__ == '__main__':
    main()
