# Листы вариантов Mode 2.0 (06.12): палитры, знак на стрелке, знак в кольце «Занят». Не входят в сборку.
#   uv run --no-project --with skia-python --with numpy python -I src/mode2_variants.py preview
import sys, os, skia
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import scheme as S
import mode2 as M

BGS = [((40, 40, 48), (235, 235, 240)), ((250, 250, 250), (40, 40, 48))]   # (фон, цвет подписи)
FONT = skia.Font(skia.Typeface('Segoe UI'), 15)
BOLD = skia.Font(skia.Typeface('Segoe UI', skia.FontStyle.Bold()), 18)


def text(c, s, x, y, col, f=FONT):
    c.drawString(s, x, y, f, skia.Paint(AntiAlias=True, Color=S.rgb(col)))


def sheet_looks(out):
    looks = [('Dark', 'Dark', 1.0), ('Light', 'Light', 1.0), ('Amber', 'Amber', 1.0), ('Ember (янтарная обводка)', 'Ember', 1.0),
             ('Rose (розовый акцент)', 'Rose', 1.0), ('Clear Dark (тело 55 %)', 'Dark', 0.55)]
    CW, RH, L = 78, 92, 250
    W, H = L + len(M.ROLES) * CW + 10, 50 + len(looks) * (2 * RH + 14)
    surf = skia.Surface(W, H); c = surf.getCanvas(); c.clear(S.rgb((24, 26, 30)))
    text(c, 'Mode 2.0 - палитры (все роли, 64 и 32 px, тёмный и светлый фон)', 10, 30, (235, 235, 240), BOLD)
    for r, (title, look, a) in enumerate(looks):
        st = M.Style2(look, a)
        for b, (bg, _) in enumerate(BGS):
            y0 = 50 + r * (2 * RH + 14) + b * RH
            c.drawRect(skia.Rect.MakeXYWH(L - 6, y0, W - L, RH - 2), skia.Paint(Color=S.rgb(bg)))
            if b == 0: text(c, f'{r + 1}. {title}', 10, y0 + RH, (235, 235, 240))
            for i, (_, key, fn, hs) in enumerate(M.ROLES):
                x0 = L + i * CW
                kw = {'phase': 60} if key in ('busy', 'working') else {}
                fn(c, st, 2.0, x0, y0 + 8, **kw)
                fn(c, st, 1.0, x0 + 46, y0 + 58, **kw)
    surf.makeImageSnapshot().save(os.path.join(out, 'mode2-variants-looks.png'), skia.kPNG)


def sheet_arrow(out):
    marks = [('нет', 'none'), ('полоса слева', 'stripe'), ('перекладина', 'bar'), ('кончик', 'tip'), ('кромка выреза', 'base')]
    looks = ['Dark', 'Light', 'Amber', 'Ember']
    CW, RH, L = 190, 130, 130
    W, H = L + len(marks) * CW, 50 + len(looks) * 2 * RH
    surf = skia.Surface(W, H); c = surf.getCanvas(); c.clear(S.rgb((24, 26, 30)))
    text(c, 'Mode 2.0 - знак на стрелке (96, 48, 32 px)', 10, 30, (235, 235, 240), BOLD)
    for j, (t, _) in enumerate(marks): text(c, f'{chr(65 + j)}. {t}', L + j * CW + 4, 46, (235, 235, 240))
    for r, look in enumerate(looks):
        for b, (bg, _) in enumerate(BGS):
            y0 = 54 + (2 * r + b) * RH
            c.drawRect(skia.Rect.MakeXYWH(L - 6, y0, W - L, RH - 4), skia.Paint(Color=S.rgb(bg)))
            if b == 0: text(c, look, 10, y0 + RH, (235, 235, 240))
            for j, (_, m) in enumerate(marks):
                st = M.Style2(look, arrow_mark=m)
                x0 = L + j * CW
                M.r_arrow(c, st, 3.0, x0 + 6, y0 + 8)
                M.r_arrow(c, st, 1.5, x0 + 100, y0 + 10)
                M.r_arrow(c, st, 1.0, x0 + 150, y0 + 10)
                M.r_help(c, st, 1.5, x0 + 100, y0 + 64)
    surf.makeImageSnapshot().save(os.path.join(out, 'mode2-variants-arrow.png'), skia.kPNG)


def sheet_ring(out):
    opts = [('развилка 8,6', 'fork', 8.6, 1.5), ('развилка 9,6', 'fork', 9.6, 1.5), ('развилка 10,4 тонкая', 'fork', 10.4, 1.3),
            ('точка', 'dot', 0, 0), ('пусто', 'none', 0, 0)]
    looks = ['Dark', 'Light', 'Amber', 'Ember']
    CW, RH, L = 200, 150, 110
    W, H = L + len(opts) * CW, 50 + len(looks) * 2 * RH
    surf = skia.Surface(W, H); c = surf.getCanvas(); c.clear(S.rgb((24, 26, 30)))
    text(c, 'Mode 2.0 - знак в кольце «Занят» (128, 48, 32 px) и «Фоновый режим»', 10, 30, (235, 235, 240), BOLD)
    for j, (t, *_) in enumerate(opts): text(c, f'{j + 1}. {t}', L + j * CW + 4, 46, (235, 235, 240))
    h0, w0 = M.FORK_H, M.FORK_W
    for r, look in enumerate(looks):
        for b, (bg, _) in enumerate(BGS):
            y0 = 54 + (2 * r + b) * RH
            c.drawRect(skia.Rect.MakeXYWH(L - 6, y0, W - L, RH - 4), skia.Paint(Color=S.rgb(bg)))
            if b == 0: text(c, look, 10, y0 + RH, (235, 235, 240))
            for j, (_, m, h, w) in enumerate(opts):
                if h: M.FORK_H, M.FORK_W = h, w
                st = M.Style2(look, ring_mark=m)
                x0 = L + j * CW
                M.r_busy(c, st, 5.0, x0 + 4, y0 + 8, phase=40)
                M.r_busy(c, st, 1.5, x0 + 132, y0 + 10, phase=40)
                M.r_busy(c, st, 1.0, x0 + 140, y0 + 56, phase=40)
                M.r_working(c, st, 1.5, x0 + 126, y0 + 84, phase=40)
                M.FORK_H, M.FORK_W = h0, w0
    surf.makeImageSnapshot().save(os.path.join(out, 'mode2-variants-ring.png'), skia.kPNG)


if __name__ == '__main__':
    out = sys.argv[1]; os.makedirs(out, exist_ok=True)
    sheet_looks(out); sheet_arrow(out); sheet_ring(out)
    print('ok')
