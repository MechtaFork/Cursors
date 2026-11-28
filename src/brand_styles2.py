# Брендовая схема </>, ещё 5 стилей: объём (как напечатанный логотип), наклейка, тонкий, двойная линия, пиксели.
import sys, os, math, skia
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import brand as B
import brand_styles as BS

_g, _a = BS._solid_glyph, BS._solid_arrow

def extrude_glyph(c, path, s, ox, oy, w=2.6, o=1.15, g=None):
    # объём: «бок» тянется вниз-вправо тёмным переливом, сверху лицевая грань - как логотип на подставке
    side = skia.Paint(AntiAlias=True, Style=skia.Paint.kStroke_Style, StrokeWidth=(w + 0.8) * s,
                      StrokeCap=skia.Paint.kRound_Cap, StrokeJoin=skia.Paint.kRound_Join)
    side.setShader(B.grad(ox, oy, s)); side.setColorFilter(skia.ColorFilters.Blend(skia.Color4f(0, 0, 0, 0.45).toColor(), skia.BlendMode.kSrcATop))
    for i in range(6, 0, -1):
        c.save(); c.translate(0.28 * i * s, 0.38 * i * s); c.drawPath(path, side); c.restore()
    top = skia.Paint(AntiAlias=True, Style=skia.Paint.kStroke_Style, StrokeWidth=(w + 0.8) * s,
                     StrokeCap=skia.Paint.kRound_Cap, StrokeJoin=skia.Paint.kRound_Join)
    top.setShader(g or B.grad(ox, oy, s)); c.drawPath(path, top)
    h = skia.Paint(AntiAlias=True, Style=skia.Paint.kStroke_Style, StrokeWidth=0.5 * s, StrokeCap=skia.Paint.kRound_Cap,
                   StrokeJoin=skia.Paint.kRound_Join, Color=skia.Color4f(1, 1, 1, 0.55).toColor())
    c.save(); c.translate(-0.5 * s, -0.5 * s); c.drawPath(path, h); c.restore()

def extrude_arrow(c, s, ox, oy):
    path = B.P(B.ARROW, s, ox, oy, True); eff = skia.CornerPathEffect.Make(0.6 * s)
    side = skia.Paint(AntiAlias=True, PathEffect=eff); side.setShader(B.grad(ox, oy, s, (0, 19), (11, 2)))
    side.setColorFilter(skia.ColorFilters.Blend(skia.Color4f(0, 0, 0, 0.45).toColor(), skia.BlendMode.kSrcATop))
    for i in range(6, 0, -1):
        c.save(); c.translate(0.28 * i * s, 0.38 * i * s); c.drawPath(path, side); c.restore()
    top = skia.Paint(AntiAlias=True, PathEffect=eff); top.setShader(B.grad(ox, oy, s, (0, 19), (11, 2))); c.drawPath(path, top)
    h = skia.Paint(AntiAlias=True, Style=skia.Paint.kStroke_Style, StrokeWidth=0.7 * s, Color=skia.Color4f(1, 1, 1, 0.55).toColor(),
                   PathEffect=eff, StrokeJoin=skia.Paint.kRound_Join)
    c.drawPath(path, h)

# Белая кайма «наклейки» (Алексей 28.11 ночь: «толщину обводки уменьшить, бросается в глаза больше всех»): было 4,2 / 3,6
STICKER_RIM, STICKER_RIM_ARROW = 2.4, 2.2

def sticker_glyph(c, path, s, ox, oy, w=2.6, o=1.15, g=None):
    B.shadow(c, path, s, (w + STICKER_RIM) * s)
    k = skia.Paint(AntiAlias=True, Style=skia.Paint.kStroke_Style, StrokeWidth=(w + STICKER_RIM) * s,
                   StrokeCap=skia.Paint.kRound_Cap, StrokeJoin=skia.Paint.kRound_Join, Color=skia.ColorWHITE)
    c.drawPath(path, k)
    k.setStrokeWidth(w * s); k.setShader(g or B.grad(ox, oy, s)); c.drawPath(path, k)

def sticker_arrow(c, s, ox, oy):
    path = B.P(B.ARROW, s, ox, oy, True); eff = skia.CornerPathEffect.Make(0.6 * s)
    sh = skia.Paint(AntiAlias=True, Style=skia.Paint.kStrokeAndFill_Style, StrokeWidth=STICKER_RIM_ARROW * s, PathEffect=eff,
                    StrokeJoin=skia.Paint.kRound_Join, Color=skia.Color4f(0, 0, 0, 0.35).toColor())
    sh.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 1.0 * s))
    c.save(); c.translate(0.5 * s, 1.0 * s); c.drawPath(path, sh); c.restore()
    o = skia.Paint(AntiAlias=True, Style=skia.Paint.kStrokeAndFill_Style, StrokeWidth=STICKER_RIM_ARROW * s, PathEffect=eff,
                   StrokeJoin=skia.Paint.kRound_Join, Color=skia.ColorWHITE)
    c.drawPath(path, o)
    f = skia.Paint(AntiAlias=True, PathEffect=eff); f.setShader(B.grad(ox, oy, s, (0, 19), (11, 2))); c.drawPath(path, f)

def thin_glyph(c, path, s, ox, oy, w=2.6, o=1.15, g=None): _g(c, path, s, ox, oy, w=w * 0.55, o=0.7, g=g)

def thin_arrow(c, s, ox, oy):
    path = B.P(B.ARROW, s, ox, oy, True); eff = skia.CornerPathEffect.Make(0.6 * s)
    f = skia.Paint(AntiAlias=True, PathEffect=eff, Color=skia.Color4f(0.06, 0.05, 0.09, 0.85).toColor()); c.drawPath(path, f)
    k = skia.Paint(AntiAlias=True, Style=skia.Paint.kStroke_Style, StrokeWidth=1.1 * s, PathEffect=eff, StrokeJoin=skia.Paint.kRound_Join)
    k.setShader(B.grad(ox, oy, s, (0, 19), (11, 2))); c.drawPath(path, k)

def double_glyph(c, path, s, ox, oy, w=2.6, o=1.15, g=None):
    g = g or B.grad(ox, oy, s)
    k = skia.Paint(AntiAlias=True, Style=skia.Paint.kStroke_Style, StrokeWidth=(w + 2.4) * s,
                   StrokeCap=skia.Paint.kRound_Cap, StrokeJoin=skia.Paint.kRound_Join); k.setShader(g); c.drawPath(path, k)
    k2 = skia.Paint(k); k2.setShader(None) if False else None
    gap = skia.Paint(AntiAlias=True, Style=skia.Paint.kStroke_Style, StrokeWidth=(w + 1.0) * s,
                     StrokeCap=skia.Paint.kRound_Cap, StrokeJoin=skia.Paint.kRound_Join, Color=B.INK); c.drawPath(path, gap)
    inner = skia.Paint(AntiAlias=True, Style=skia.Paint.kStroke_Style, StrokeWidth=w * 0.45 * s,
                       StrokeCap=skia.Paint.kRound_Cap, StrokeJoin=skia.Paint.kRound_Join); inner.setShader(g); c.drawPath(path, inner)

def double_arrow(c, s, ox, oy):
    path = B.P(B.ARROW, s, ox, oy, True); eff = skia.CornerPathEffect.Make(0.6 * s)
    o = skia.Paint(AntiAlias=True, Style=skia.Paint.kStrokeAndFill_Style, StrokeWidth=2.6 * s, PathEffect=eff,
                   StrokeJoin=skia.Paint.kRound_Join); o.setShader(B.grad(ox, oy, s, (0, 19), (11, 2))); c.drawPath(path, o)
    i = skia.Paint(AntiAlias=True, Style=skia.Paint.kStrokeAndFill_Style, StrokeWidth=0.9 * s, PathEffect=eff,
                   StrokeJoin=skia.Paint.kRound_Join, Color=B.INK); c.drawPath(path, i)
    f = skia.Paint(AntiAlias=True, PathEffect=eff); f.setShader(B.grad(ox, oy, s, (0, 19), (11, 2)))
    c.save(); m = skia.Matrix(); b = path.getBounds(); c.translate(b.centerX(), b.centerY()); c.scale(0.62, 0.62)
    c.translate(-b.centerX(), -b.centerY()); c.drawPath(path, f); c.restore()

STYLES2 = [('Объём', extrude_glyph, extrude_arrow), ('Наклейка', sticker_glyph, sticker_arrow),
           ('Тонкий', thin_glyph, thin_arrow), ('Двойная линия', double_glyph, double_arrow)]

def pixel(fn, c, scale_px, x, y):
    # пиксели: рисуем в 32x32 без сглаживания и увеличиваем «ступеньками»
    surf = skia.Surface(32, 32); cc = surf.getCanvas(); cc.clear(skia.ColorTRANSPARENT)
    fn(cc, 1.0, 1.5, 1.5)
    img = surf.makeImageSnapshot()
    c.drawImageRect(img, skia.Rect.MakeXYWH(x, y, 32 * scale_px, 32 * scale_px), skia.SamplingOptions(skia.FilterMode.kNearest))

if __name__ == '__main__':
    out = sys.argv[1]; os.makedirs(out, exist_ok=True)
    ROLES = BS.ROLES
    CW, RH = 118, 118
    rows = STYLES2 + [('Пиксели', None, None)]
    W, H = 150 + len(ROLES) * CW, len(rows) * RH + 10
    for dark_bg in (True, False):
        surf = skia.Surface(W, H); c = surf.getCanvas()
        c.clear(skia.ColorSetRGB(0x16, 0x15, 0x1b) if dark_bg else skia.ColorSetRGB(0xee, 0xee, 0xf2))
        font = skia.Font(skia.Typeface('Segoe UI'), 14)
        tp = skia.Paint(AntiAlias=True, Color=skia.ColorSetRGB(0xe6, 0xe6, 0xe6) if dark_bg else skia.ColorSetRGB(0x22, 0x22, 0x28))
        for r, (name, g, a) in enumerate(rows):
            y0 = 5 + r * RH
            c.drawString(name, 10, y0 + RH / 2, font, tp)
            for i, (title, fn) in enumerate(ROLES):
                x0 = 140 + i * CW
                v = ((0x24, 0x2b) if dark_bg else (0xe2, 0xe8))[(i + r) % 2]
                c.drawRect(skia.Rect.MakeXYWH(x0, y0, CW - 4, RH - 4), skia.Paint(Color=skia.ColorSetRGB(v, v, v)))
                if g is None:
                    B.glyph, B.arrow = _g, _a
                    pixel(fn, c, 3, x0 + 6, y0 + 4)
                else:
                    B.glyph, B.arrow = g, a
                    fn(c, 3.1, x0 + 10, y0 + 8)
                    fn(c, 1.0, x0 + 84, y0 + 78)
        B.glyph, B.arrow = _g, _a
        surf.makeImageSnapshot().save(os.path.join(out, f'brand_styles2_{"dark" if dark_bg else "light"}.png'), skia.kPNG)
    print('ok')
