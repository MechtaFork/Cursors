# Витрины для сайтов (ArtStation, Gumroad, WinCustomize, KDE Store): из готовых .cur/.ani папки out, подписи по-английски.
#   uv run --no-project --with numpy --with "pillow>=11.3" python -I tools/showcase.py <out> <папка превью>
import os, sys
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'src'))
import ports as P

FONT = 'C:/Windows/Fonts/segoeui.ttf'
BOLD = 'C:/Windows/Fonts/segoeuib.ttf'
BG_DARK, BG_LIGHT, INK = (24, 26, 34), (236, 238, 244), (230, 232, 240)


def font(p, n): return ImageFont.truetype(p, n)


def icon(scheme_dir, key, m):
    frames, _ = P.load_role(scheme_dir, key)
    fr = frames[len(frames) // 3] if len(frames) > 1 else frames[0]   # кадр анимации с заметной дугой
    return Image.fromarray(P.by_size(fr, m)[3], 'RGBA')


def grid(out, names, title, path, m=64, keys=P.KEYS):
    """Строка на схему: подпись + 17 ролей на полосе своего фона (тёмные - на тёмном, светлые - на светлом)."""
    cell, lab, pad = m + 14, 300, 28
    W = lab + len(keys) * cell + pad * 2
    H = 110 + len(names) * (cell + 10) + pad
    im = Image.new('RGB', (W, H), BG_DARK)
    d = ImageDraw.Draw(im)
    d.text((pad, 28), title, font=font(BOLD, 40), fill=INK)
    d.text((pad, 78), 'MechtaFork Cursors  -  17 roles, 32-256 px, animated  -  CC BY 4.0', font=font(FONT, 20),
           fill=(150, 156, 176))
    y = 110
    for name in names:
        light = 'Dark' in name    # тёмный курсор - на светлой полосе, светлый - на тёмной (как его и видно)
        bg = BG_LIGHT if light else (44, 47, 60)
        d.rounded_rectangle((pad, y, W - pad, y + cell), 12, fill=bg)
        d.text((pad + 18, y + cell // 2), name.replace('MechtaFork ', ''), font=font(FONT, 24),
               fill=(40, 42, 52) if light else INK, anchor='lm')
        for i, key in enumerate(keys):
            c = icon(os.path.join(out, name), key, m)
            im.paste(c, (lab + pad + i * cell + 7, y + 7), c)
        y += cell + 10
    im.save(path, optimize=True)
    return path


def hero(out, name, path):
    """Обложка: стрелка, рука, «Занят» и текст крупно на полосе фона + название."""
    W, H = 1600, 900
    im = Image.new('RGB', (W, H), BG_DARK)
    d = ImageDraw.Draw(im)
    for i in range(H):   # мягкий перелив фона
        t = i / H
        d.line([(0, i), (W, i)], fill=(int(28 + 30 * t), int(36 + 40 * t), int(74 + 80 * t)))
    keys = ['arrow', 'link', 'busy', 'text', 'help']
    slot = (W - 220) // len(keys)
    for i, key in enumerate(keys):   # по рамке рисунка, по центру своей ячейки
        c = icon(os.path.join(out, name), key, 256)
        c = c.crop(c.getbbox())
        im.paste(c, (110 + i * slot + (slot - c.width) // 2, 400 - c.height // 2), c)
    d.text((110, 90), 'MechtaFork Cursors', font=font(BOLD, 84), fill=(245, 246, 250))
    d.text((112, 640), '24 Windows 11 concept style schemes  -  17 roles  -  up to 256 px  -  animated',
           font=font(FONT, 34), fill=(205, 212, 235))
    d.text((112, 700), 'Free, CC BY 4.0  -  github.com/MechtaFork/Cursors', font=font(FONT, 30), fill=(160, 170, 205))
    im.save(path, optimize=True)
    return path


def thumb(out, name, path):
    """Квадратный значок (логотип KDE Store / Pling): фон обложки и четыре курсора 2x2, без текста - ничего не обрезано."""
    W = 600
    im = Image.new('RGB', (W, W), BG_DARK)
    d = ImageDraw.Draw(im)
    for i in range(W):
        t = i / W
        d.line([(0, i), (W, i)], fill=(int(28 + 30 * t), int(36 + 40 * t), int(74 + 80 * t)))
    for i, key in enumerate(['arrow', 'link', 'busy', 'text']):
        c = icon(os.path.join(out, name), key, 256)
        c = c.crop(c.getbbox())
        k = min(200 / c.width, 200 / c.height, 1)
        if k < 1:
            c = c.resize((round(c.width * k), round(c.height * k)), Image.LANCZOS)
        cx, cy = 165 + (i % 2) * 270, 165 + (i // 2) * 270
        im.paste(c, (cx - c.width // 2, cy - c.height // 2), c)
    im.save(path, optimize=True)
    return path


def main(out, dst):
    os.makedirs(dst, exist_ok=True)
    names = P.schemes(out)
    base = [n for n in names if 'Brand' not in n]
    brand = [n for n in names if 'Brand' in n]
    order = ['Classic Dark', 'Classic Light', 'Gradient Dark', 'Gradient Light', 'Clear Light', 'Gradient Clear Dark',
             'Classic Dark Plain', 'Classic Light Plain', 'Clear Light Plain']
    base.sort(key=lambda n: order.index(n.replace('MechtaFork ', '')) if n.replace('MechtaFork ', '') in order else 99)
    print(hero(out, 'MechtaFork Classic Dark', os.path.join(dst, 'showcase-cover.png')))
    print(thumb(out, 'MechtaFork Classic Dark', os.path.join(dst, 'showcase-thumb.png')))
    print(grid(out, base, 'Base schemes', os.path.join(dst, 'showcase-base.png')))
    print(grid(out, brand, 'Brand schemes', os.path.join(dst, 'showcase-brand.png'), m=56))


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
