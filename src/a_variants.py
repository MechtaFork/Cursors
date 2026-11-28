# «A» в стрелке схемы Classic: где стоит и каким цветом (Алексей 28.11: «подправить, подумать над расположением и цветом»).
import sys, os, math, skia
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import scheme as S

def arrow_base(c, st, s, ox, oy):
    S.arrow(c, st, s, ox, oy, slash=False)
    return S.poly(S.KITE, s, ox, oy)

def text_A(c, s, ox, oy, x, y, size, paint, ang=0.0):
    f = skia.Font(skia.Typeface('Segoe UI', skia.FontStyle.Bold()), size * s)
    c.save(); c.translate(ox + x * s, oy + y * s); c.rotate(ang)
    w = f.measureText('A'); c.drawString('A', -w / 2, size * 0.36 * s, f, paint); c.restore()

def edge_color(st): return st.edge
def logo_shader(ox, oy, s): return S.accent(ox, oy, s, (1, 15), (11, 3))

def v_gray(c, st, s, ox, oy):                         # как сейчас
    arrow_base(c, st, s, ox, oy)
    col = skia.Color4f(1, 1, 1, 0.42).toColor() if st.dark else skia.Color4f(0.08, 0.08, 0.1, 0.30).toColor()
    S.mark_A(c, st, s, ox, oy, 1.6, 11.2, 6.4, col)

def v_cut(c, st, s, ox, oy):                          # «A» цветом обводки, наклон по оси стрелки
    path = arrow_base(c, st, s, ox, oy)
    c.save(); c.clipPath(path, doAntiAlias=True)
    text_A(c, s, ox, oy, 4.6, 7.6, 7.0, skia.Paint(AntiAlias=True, Color=edge_color(st)), -30)
    c.restore()

def v_logo(c, st, s, ox, oy):                         # «A» переливом логотипа
    path = arrow_base(c, st, s, ox, oy)
    p = skia.Paint(AntiAlias=True); p.setShader(logo_shader(ox, oy, s))
    c.save(); c.clipPath(path, doAntiAlias=True); text_A(c, s, ox, oy, 4.6, 7.6, 7.0, p, -30); c.restore()

def crossbar(c, st, s, ox, oy, shader=None):
    # перекладина: стрелка-наконечник сама становится «A» (ноги - кромки, вырез - пространство между ногами)
    path = arrow_base(c, st, s, ox, oy)
    k = skia.Paint(AntiAlias=True, Style=skia.Paint.kStroke_Style, StrokeWidth=1.35 * s, StrokeCap=skia.Paint.kRound_Cap)
    if shader: k.setShader(shader)
    else: k.setColor(edge_color(st))
    c.save(); c.clipPath(path, doAntiAlias=True)
    c.drawPath(S.poly([(0.2, 9.7), (8.6, 7.1)], s, ox, oy, False), k)
    c.restore()

def v_bar(c, st, s, ox, oy): crossbar(c, st, s, ox, oy)
def v_bar_logo(c, st, s, ox, oy): crossbar(c, st, s, ox, oy, logo_shader(ox, oy, s))

def v_split(c, st, s, ox, oy):
    # «A» из выреза: вырез окрашен переливом (как «ноги» логотипа), перекладина цветом обводки
    path = arrow_base(c, st, s, ox, oy)
    k = skia.Paint(AntiAlias=True, Style=skia.Paint.kStroke_Style, StrokeWidth=1.0 * s, StrokeJoin=skia.Paint.kRound_Join)
    k.setShader(logo_shader(ox, oy, s))
    c.save(); c.clipPath(path, doAntiAlias=True)
    c.drawPath(S.poly([(0.9, 15.4), (1.0, 1.6), (10.6, 11.0)], s, ox, oy, False), k)
    c.restore()

def v_badge(c, st, s, ox, oy):                        # маленький значок у выреза
    arrow_base(c, st, s, ox, oy)
    cx, cy, r = ox + 9.6 * s, oy + 15.2 * s, 3.5 * s
    p = skia.Paint(AntiAlias=True, Color=st.edge); c.drawCircle(cx, cy, r + 0.9 * s, p)
    p.setShader(S.accent(ox, oy, s, (6, 19), (13, 11))); c.drawCircle(cx, cy, r, p)
    text_A(c, s, ox, oy, 9.6, 15.2, 5.0, skia.Paint(AntiAlias=True, Color=skia.ColorWHITE))

VARS = [('Сейчас: серая', v_gray), ('Цветом обводки', v_cut), ('Переливом', v_logo),
        ('Стрелка = «A»', v_bar), ('«A» переливом', v_bar_logo), ('Кромки переливом', v_split), ('Значок', v_badge)]

if __name__ == '__main__':
    out = sys.argv[1]; os.makedirs(out, exist_ok=True)
    CW, RH = 150, 150
    W, H = len(VARS) * CW + 10, 2 * RH + 40
    surf = skia.Surface(W, H); c = surf.getCanvas(); c.clear(skia.ColorSetRGB(0x1c, 0x1b, 0x22))
    font = skia.Font(skia.Typeface('Segoe UI'), 13); tp = skia.Paint(AntiAlias=True, Color=skia.ColorSetRGB(0xe6, 0xe6, 0xe6))
    for i, (name, fn) in enumerate(VARS):
        x0 = 5 + i * CW
        c.drawString(f'{i + 1}. {name}', x0 + 4, 24, font, tp)
        for r, dark in enumerate((True, False)):
            y0 = 36 + r * RH
            bg = skia.Paint(); bg.setShader(skia.GradientShader.MakeLinear([skia.Point(x0, y0), skia.Point(x0 + CW, y0 + RH)],
                [S.rgb((0x1a, 0x24, 0x4a)), S.rgb((0x37, 0x52, 0x9a))] if dark else [S.rgb((0x5a, 0x7b, 0xd7)), S.rgb((0xb0, 0xcc, 0xf5))]))
            c.drawRect(skia.Rect.MakeXYWH(x0, y0, CW - 6, RH - 6), bg)
            st = S.Style(dark, False)
            fn(c, st, 5.0, x0 + 10, y0 + 10)
            fn(c, st, 1.0, x0 + 106, y0 + 20)
            fn(c, st, 1.5, x0 + 102, y0 + 66)
    surf.makeImageSnapshot().save(os.path.join(out, 'a_variants.png'), skia.kPNG)
    print('ok')
