# Прозрачные варианты (Алексей 28.11: «ещё нарисуй варианты прозрачные»): тело полупрозрачное, обводка непрозрачная.
# Курсор не умеет размывать фон под собой (это не окно), поэтому «стекло» - только прозрачность + блик.
import sys, os, skia
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import scheme as S
import brand as B

ROLES = [r for r in S.ROLES if r[1] in ('arrow', 'busy', 'text', 'link', 'we', 'move', 'unavailable')]

def with_alpha(st, a):
    """Тело стрелки/значков с прозрачностью a, обводка как есть."""
    st.fill_top = skia.ColorSetA(st.fill_top, int(255 * a))
    st.fill_bot = skia.ColorSetA(st.fill_bot, int(255 * a))
    return st

def bg_photo(c, x, y, w, h):
    # пёстрый фон, чтобы было видно прозрачность: полосы, текст, цветные пятна
    p = skia.Paint(); p.setShader(skia.GradientShader.MakeLinear([skia.Point(x, y), skia.Point(x + w, y + h)],
        [S.rgb((0x1d, 0x3b, 0x8a)), S.rgb((0xe0, 0x6a, 0x9c)), S.rgb((0xf5, 0xd0, 0x6a))]))
    c.drawRect(skia.Rect.MakeXYWH(x, y, w, h), p)
    k = skia.Paint(AntiAlias=True, Color=skia.Color4f(1, 1, 1, 0.55).toColor())
    for i in range(0, w, 28): c.drawRect(skia.Rect.MakeXYWH(x + i, y, 6, h), k)
    t = skia.Paint(AntiAlias=True, Color=skia.Color4f(0, 0, 0, 0.6).toColor())
    f = skia.Font(skia.Typeface('Segoe UI'), 11)
    for j in range(14, h, 22): c.drawString('Lorem ipsum MechtaFork <A/> 0123', x + 4, y + j, f, t)

ROWS = []
for dark in (True, False):
    for a in (0.75, 0.5, 0.3):
        ROWS.append((f'Classic {"тёмная" if dark else "светлая"}, тело {int(a * 100)} %', 'classic', dark, a))
for a in (0.7, 0.45):
    ROWS.append((f'Gradient тёмная, тело {int(a * 100)} %', 'gradient', True, a))

def draw_row(c, kind, dark, a, x0, y0, CW):
    for i, (title, key, fn, hs) in enumerate(ROLES):
        st = with_alpha(S.Style(dark, kind == 'gradient'), a)
        fn(c, st, 3.0, x0 + i * CW, y0 + 8)
        fn(c, st, 1.0, x0 + i * CW + 90, y0 + 14)
        fn(c, st, 1.5, x0 + i * CW + 86, y0 + 56)

if __name__ == '__main__':
    out = sys.argv[1]; os.makedirs(out, exist_ok=True)
    CW, RH = 150, 118
    W, H = 240 + len(ROLES) * CW, len(ROWS) * RH + 10
    surf = skia.Surface(W, H); c = surf.getCanvas(); c.clear(skia.ColorSetRGB(0x1c, 0x1b, 0x22))
    font = skia.Font(skia.Typeface('Segoe UI'), 13); tp = skia.Paint(AntiAlias=True, Color=skia.ColorSetRGB(0xe6, 0xe6, 0xe6))
    for r, (name, kind, dark, a) in enumerate(ROWS):
        y0 = 5 + r * RH
        c.drawString(name, 10, y0 + RH / 2, font, tp)
        bg_photo(c, 230, y0, W - 235, RH - 4)
        draw_row(c, kind, dark, a, 240, y0, CW)
    surf.makeImageSnapshot().save(os.path.join(out, 'transparent_variants.png'), skia.kPNG)
    print('ok')
