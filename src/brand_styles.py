# Брендовая схема </>: пять стилей отрисовки одних и тех же форм. Лист для выбора (Алексей 28.11: «ещё поиграй»).
import sys, os, math, skia
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import brand as B

_solid_glyph, _solid_arrow = B.glyph, B.arrow

def neon_glyph(c, path, s, ox, oy, w=2.6, o=1.15, g=None):
    g = g or B.grad(ox, oy, s)
    glow = skia.Paint(AntiAlias=True, Style=skia.Paint.kStroke_Style, StrokeWidth=w * 1.3 * s,
                      StrokeCap=skia.Paint.kRound_Cap, StrokeJoin=skia.Paint.kRound_Join)
    glow.setShader(g); glow.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 1.6 * s)); glow.setAlphaf(0.9)
    c.drawPath(path, glow)
    k = skia.Paint(AntiAlias=True, Style=skia.Paint.kStroke_Style, StrokeWidth=w * 0.62 * s,
                   StrokeCap=skia.Paint.kRound_Cap, StrokeJoin=skia.Paint.kRound_Join); k.setShader(g); c.drawPath(path, k)
    core = skia.Paint(AntiAlias=True, Style=skia.Paint.kStroke_Style, StrokeWidth=w * 0.22 * s,
                      StrokeCap=skia.Paint.kRound_Cap, StrokeJoin=skia.Paint.kRound_Join, Color=skia.Color4f(1, 1, 1, 0.85).toColor())
    c.drawPath(path, core)

def neon_arrow(c, s, ox, oy):
    path = B.P(B.ARROW, s, ox, oy, True)
    f = skia.Paint(AntiAlias=True, Color=skia.Color4f(0.05, 0.04, 0.08, 0.72).toColor(), PathEffect=skia.CornerPathEffect.Make(0.6 * s))
    c.drawPath(path, f)
    neon_glyph(c, path, s, ox, oy, w=1.9)

def glass_glyph(c, path, s, ox, oy, w=2.6, o=1.15, g=None):
    B.shadow(c, path, s, (w + o) * s)
    k = skia.Paint(AntiAlias=True, Style=skia.Paint.kStroke_Style, StrokeWidth=(w + o) * s,
                   StrokeCap=skia.Paint.kRound_Cap, StrokeJoin=skia.Paint.kRound_Join, Color=skia.ColorSetARGB(200, 20, 18, 30))
    c.drawPath(path, k)
    k.setStrokeWidth(w * s); k.setShader(g or B.grad(ox, oy, s)); k.setAlphaf(0.55); c.drawPath(path, k)
    h = skia.Paint(AntiAlias=True, Style=skia.Paint.kStroke_Style, StrokeWidth=w * 0.35 * s, StrokeCap=skia.Paint.kRound_Cap,
                   StrokeJoin=skia.Paint.kRound_Join, Color=skia.Color4f(1, 1, 1, 0.75).toColor())
    c.save(); c.translate(-0.4 * s, -0.4 * s); c.drawPath(path, h); c.restore()

def glass_arrow(c, s, ox, oy):
    path = B.P(B.ARROW, s, ox, oy, True); eff = skia.CornerPathEffect.Make(0.6 * s)
    sh = skia.Paint(AntiAlias=True, Color=skia.Color4f(0, 0, 0, 0.3).toColor(), PathEffect=eff)
    sh.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 1.0 * s))
    c.save(); c.translate(0.6 * s, 1.2 * s); c.drawPath(path, sh); c.restore()
    f = skia.Paint(AntiAlias=True, PathEffect=eff)
    f.setShader(skia.GradientShader.MakeLinear([skia.Point(ox, oy), skia.Point(ox, oy + 18 * s)],
                [skia.Color4f(1, 1, 1, 0.62).toColor(), skia.Color4f(0.85, 0.9, 1, 0.22).toColor()]))
    c.drawPath(path, f)
    k = skia.Paint(AntiAlias=True, Style=skia.Paint.kStroke_Style, StrokeWidth=1.3 * s, PathEffect=eff,
                   StrokeJoin=skia.Paint.kRound_Join)
    k.setShader(B.grad(ox, oy, s, (0, 19), (11, 2))); c.drawPath(path, k)

def flat_glyph(c, path, s, ox, oy, w=2.6, o=1.15, g=None):
    k = skia.Paint(AntiAlias=True, Style=skia.Paint.kStroke_Style, StrokeWidth=(w + 2 * o * 0.7) * s,
                   StrokeCap=skia.Paint.kRound_Cap, StrokeJoin=skia.Paint.kRound_Join, Color=B.INK)
    c.drawPath(path, k)
    b = path.getBounds(); cx = (b.left() + b.right()) / 2 - ox
    col = B.PINK if cx < 11 * s else B.CYAN   # левые детали розовые, правые голубые - двухцветный плоский
    k.setStrokeWidth(w * s); k.setColor(B.rgb(col)); c.drawPath(path, k)

def flat_arrow(c, s, ox, oy):
    path = B.P(B.ARROW, s, ox, oy, True); eff = skia.CornerPathEffect.Make(0.6 * s)
    o = skia.Paint(AntiAlias=True, Style=skia.Paint.kStrokeAndFill_Style, StrokeWidth=1.8 * s, Color=B.INK, PathEffect=eff,
                   StrokeJoin=skia.Paint.kRound_Join)
    c.drawPath(path, o)
    f = skia.Paint(AntiAlias=True, Color=B.rgb(B.PINK), PathEffect=eff); c.drawPath(path, f)
    c.save(); c.clipPath(path, doAntiAlias=True)
    k = skia.Paint(AntiAlias=True, Style=skia.Paint.kStroke_Style, StrokeWidth=3.2 * s, Color=B.rgb(B.CYAN))
    c.drawPath(B.P([(3.6, 20.5), (9.5, 9.8)], s, ox, oy), k); c.restore()

def chevron_arrow(c, s, ox, oy):
    # стрелка из деталей логотипа: шеврон «<», повёрнутый остриём в угол, и косая черта - ножка
    _solid_glyph(c, B.P([(0.9, 10.2), (0.9, 0.9), (10.2, 0.9)], s, ox, oy), s, ox, oy, w=2.6, o=1.15)
    _solid_glyph(c, B.P([(3.6, 3.6), (14.0, 14.0)], s, ox, oy), s, ox, oy, w=2.6, o=1.15,
                 g=B.grad(ox, oy, s, (14, 14), (2, 2)))

STYLES = [('Сплошной', _solid_glyph, _solid_arrow), ('Неон', neon_glyph, neon_arrow),
          ('Стекло', glass_glyph, glass_arrow), ('Плоский', flat_glyph, flat_arrow),
          ('Шеврон-стрелка', _solid_glyph, chevron_arrow)]
ROLES = [r for r in B.ROLES if r[0] in ('Обычный', 'Ссылка', 'Справка', 'Занят', 'Текст', 'Недоступно', 'Переместить', 'Размер')]

def sheet(out, dark_bg):
    CW, RH = 118, 118
    W, H = 150 + len(ROLES) * CW, len(STYLES) * RH + 10
    surf = skia.Surface(W, H); c = surf.getCanvas()
    c.clear(skia.ColorSetRGB(0x16, 0x15, 0x1b) if dark_bg else skia.ColorSetRGB(0xee, 0xee, 0xf2))
    font = skia.Font(skia.Typeface('Segoe UI'), 14)
    tp = skia.Paint(AntiAlias=True, Color=skia.ColorSetRGB(0xe6, 0xe6, 0xe6) if dark_bg else skia.ColorSetRGB(0x22, 0x22, 0x28))
    for r, (name, g, a) in enumerate(STYLES):
        B.glyph, B.arrow = g, a
        y0 = 5 + r * RH
        c.drawString(name, 10, y0 + RH / 2, font, tp)
        for i, (title, fn) in enumerate(ROLES):
            x0 = 140 + i * CW
            shade = (0x24, 0x2b) if dark_bg else (0xe2, 0xe8)
            v = shade[(i + r) % 2]
            c.drawRect(skia.Rect.MakeXYWH(x0, y0, CW - 4, RH - 4), skia.Paint(Color=skia.ColorSetRGB(v, v, v)))
            fn(c, 3.1, x0 + 10, y0 + 8)
            fn(c, 1.0, x0 + 84, y0 + 78)
    B.glyph, B.arrow = _solid_glyph, _solid_arrow
    surf.makeImageSnapshot().save(out, skia.kPNG)

if __name__ == '__main__':
    os.makedirs(sys.argv[1], exist_ok=True)
    sheet(os.path.join(sys.argv[1], 'brand_styles_dark.png'), True)
    sheet(os.path.join(sys.argv[1], 'brand_styles_light.png'), False)
    print('ok')
