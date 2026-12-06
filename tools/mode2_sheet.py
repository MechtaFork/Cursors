# Листы осмотра Mode 2.0 (06.12) из готовых .cur/.ani папки out:
#   preview/mode2-collage.png - все роли новых схем на тёмном и светлом фоне (64 px), для показа;
#   preview/mode2-compare.png - новые рядом со старыми в настоящем размере 48 px, точка клика - красная точка,
#                               справа - видимый размер стрелки/«Занят»/руки на холсте 128 (как меряет build.core_size).
#   uv run --no-project --with skia-python --with numpy --with "pillow>=11.3" python -I tools/mode2_sheet.py <out> <preview>
import os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'src'))
import ports as P

FONT, BOLD = 'C:/Windows/Fonts/segoeui.ttf', 'C:/Windows/Fonts/segoeuib.ttf'
DARK, LIGHT = (40, 40, 48), (250, 250, 250)      # фон замера build.DARK_BG и белое окно
TEAL_BG = (15, 26, 28)                           # фон листа - сайт MechtaFork 2.0
INK, MUTED = (244, 239, 230), (147, 166, 163)
ROLE_EN = ['Normal', 'Help', 'Working', 'Busy', 'Precision', 'Text', 'Handwriting', 'Unavailable', 'Vertical',
           'Horizontal', 'Diagonal 1', 'Diagonal 2', 'Move', 'Alternate', 'Link', 'Location', 'Person']


def font(p, n): return ImageFont.truetype(p, n)


def frame_img(scheme_dir, key, m):
    frames, _ = P.load_role(scheme_dir, key)
    fr = frames[len(frames) // 3] if len(frames) > 1 else frames[0]
    return P.by_size(fr, m)


def collage(out, names, path, m=64):
    cell, lab, pad = m + 14, 190, 24
    W = lab + len(P.KEYS) * cell + 2 * pad
    band = cell + 6
    H = 120 + len(names) * (2 * band + 18) + pad
    im = Image.new('RGB', (W, H), TEAL_BG); d = ImageDraw.Draw(im)
    d.text((pad, 22), 'MechtaFork Cursors - Mode 2.0', font=font(BOLD, 34), fill=INK)
    d.text((pad, 70), '5 schemes  -  17 roles  -  32-256 px  -  animated busy and working  -  on a dark and a white window',
           font=font(FONT, 19), fill=MUTED)
    y = 116
    for name in names:
        d.text((pad, y + band - 14), name.replace('MechtaFork Mode 2.0 ', ''), font=font(BOLD, 24), fill=INK, anchor='lm')
        for b, bg in enumerate((DARK, LIGHT)):
            yb = y + b * band
            d.rounded_rectangle((lab, yb, W - pad, yb + band - 4), 10, fill=bg)
            for i, key in enumerate(P.KEYS):
                n, hx, hy, a = frame_img(os.path.join(out, name), key, m)
                c = Image.fromarray(a, 'RGBA')
                im.paste(c, (lab + 7 + i * cell, yb + 3), c)
        y += 2 * band + 18
    im.save(path, optimize=True)
    return path


def visible_size(a, diag=False):
    """Как build.core_size, но по RGBA: видимое на тёмном фоне DARK, порог 30 по яркости."""
    al = a[:, :, 3:4] / 255.0
    c = a[:, :, :3] * al + np.array(DARK) * (1 - al)
    lum = c @ np.array([0.2126, 0.7152, 0.0722])
    ys, xs = np.where(lum - np.dot(DARK, [0.2126, 0.7152, 0.0722]) > 30)
    if not len(xs): return 0
    w, h = xs.max() - xs.min() + 1, ys.max() - ys.min() + 1
    return round(float(np.hypot(w, h)) if diag else float(max(w, h)))


def compare(out, names, path, m=48):
    cell, lab, pad = m + 22, 230, 20
    keys = P.KEYS
    W = lab + len(keys) * cell + 300 + pad
    row = 2 * (m + 14) + 10
    H = 110 + len(names) * row + pad
    im = Image.new('RGB', (W, H), TEAL_BG); d = ImageDraw.Draw(im)
    d.text((pad, 18), 'Mode 2.0 next to the 1.x schemes - real size 48 px, red dot = hotspot', font=font(BOLD, 26), fill=INK)
    d.text((pad, 58), 'right: visible size on the dark window at 128 px (arrow by the box diagonal) - the same number '
           'means the same size', font=font(FONT, 17), fill=MUTED)
    tx = lab + len(keys) * cell + 14
    d.text((tx, 84), 'arrow   busy   link   text', font=font(BOLD, 16), fill=INK)
    y = 110
    for name in names:
        new = 'Mode 2.0' in name
        d.text((pad, y + row // 2 - 4), name.replace('MechtaFork ', ''), font=font(BOLD if new else FONT, 19),
               fill=(242, 169, 59) if new else INK, anchor='lm')
        for b, bg in enumerate((DARK, LIGHT)):
            yb = y + b * (m + 14)
            d.rectangle((lab, yb, lab + len(keys) * cell, yb + m + 12), fill=bg)
            for i, key in enumerate(keys):
                n, hx, hy, a = frame_img(os.path.join(out, name), key, m)
                c = Image.fromarray(a, 'RGBA'); x0, y0 = lab + 10 + i * cell, yb + 6
                im.paste(c, (x0, y0), c)
                d.ellipse((x0 + hx - 2, y0 + hy - 2, x0 + hx + 2, y0 + hy + 2), fill=(230, 30, 40))
        sz = [visible_size(frame_img(os.path.join(out, name), k, 128)[3], diag=(k == 'arrow')) for k in
              ('arrow', 'busy', 'link', 'text')]
        d.text((tx, y + row // 2), '     '.join(f'{v:3d}' for v in sz), font=font(FONT, 18), fill=INK, anchor='lm')
        y += row
    im.save(path, optimize=True)
    return path


def main(out, dst):
    os.makedirs(dst, exist_ok=True)
    names = P.schemes(out)
    new = [f'MechtaFork Mode 2.0 {n}' for n in ('Dark', 'Light', 'Amber', 'Ember', 'Rose')]
    new = [n for n in new if n in names]
    old = [f'MechtaFork {n}' for n in ('Classic Dark', 'Classic Light', 'Gradient Dark', 'Clear Light', 'Brand Solid',
                                       'Brand Sticker')]
    old = [n for n in old if n in names]
    print(collage(out, new, os.path.join(dst, 'mode2-collage.png')))
    print(compare(out, old + new, os.path.join(dst, 'mode2-compare.png')))


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
