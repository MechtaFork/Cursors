# Схема курсоров «MechtaFork»: детали логотипа <A/> - шевроны, косая черта, градиент розовый-фиолетовый-голубой.
import sys, os, math, skia

PINK, VIOLET, CYAN, YELLOW = (0xff, 0x5f, 0xa8), (0x8b, 0x5c, 0xf6), (0x4f, 0xc8, 0xf5), (0xf7, 0xe0, 0x8a)
INK = skia.ColorSetRGB(0x16, 0x12, 0x1e)

def rgb(t): return skia.ColorSetRGB(*t)

def grad(ox, oy, s, a=(0, 22), b=(14, 0)):
    # снизу-слева розовый -> фиолетовый -> голубой сверху-справа (как плавный перелив логотипа)
    return skia.GradientShader.MakeLinear(
        [skia.Point(ox + a[0] * s, oy + a[1] * s), skia.Point(ox + b[0] * s, oy + b[1] * s)],
        [rgb(PINK), rgb(VIOLET), rgb(CYAN)])

def shadow(c, path, s, stroke=None):
    p = skia.Paint(AntiAlias=True, Color=skia.Color4f(0, 0, 0, 0.38).toColor())
    p.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 1.0 * s))
    if stroke:
        p.setStyle(skia.Paint.kStroke_Style); p.setStrokeWidth(stroke); p.setStrokeCap(skia.Paint.kRound_Cap)
        p.setStrokeJoin(skia.Paint.kRound_Join)
    c.save(); c.translate(0.6 * s, 1.2 * s); c.drawPath(path, p); c.restore()

def glyph(c, path, s, ox, oy, w=2.6, o=1.15, g=None):
    """Линия бренда: тёмная кайма шире, сверху градиентная линия, сверху тонкий блик."""
    shadow(c, path, s, (w + 2 * o) * s)
    k = skia.Paint(AntiAlias=True, Style=skia.Paint.kStroke_Style, StrokeWidth=(w + 2 * o) * s,
                   StrokeCap=skia.Paint.kRound_Cap, StrokeJoin=skia.Paint.kRound_Join, Color=INK)
    c.drawPath(path, k)
    f = skia.Paint(k); f.setStrokeWidth(w * s); f.setShader(g or grad(ox, oy, s))
    c.drawPath(path, f)
    h = skia.Paint(AntiAlias=True, Style=skia.Paint.kStroke_Style, StrokeCap=skia.Paint.kRound_Cap, StrokeJoin=skia.Paint.kRound_Join); h.setStrokeWidth(0.55 * s); h.setColor(skia.Color4f(1, 1, 1, 0.45).toColor())
    c.save(); c.translate(-0.35 * s, -0.35 * s); c.drawPath(path, h); c.restore()

def P(pts, s, ox, oy, close=False):
    p = skia.Path(); p.moveTo(ox + pts[0][0] * s, oy + pts[0][1] * s)
    for x, y in pts[1:]: p.lineTo(ox + x * s, oy + y * s)
    if close: p.close()
    return p

ARROW = [(0, 0), (0, 17.2), (4.1, 13.4), (6.9, 19.6), (9.6, 18.4), (6.9, 12.3), (12.2, 12.3)]

def arrow(c, s, ox, oy):
    path = P(ARROW, s, ox, oy, True)
    eff = skia.CornerPathEffect.Make(0.6 * s)
    sh = skia.Paint(AntiAlias=True, Color=skia.Color4f(0, 0, 0, 0.4).toColor(), PathEffect=eff)
    sh.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 1.0 * s))
    c.save(); c.translate(0.7 * s, 1.3 * s); c.drawPath(path, sh); c.restore()
    fill = skia.Paint(AntiAlias=True, PathEffect=eff); fill.setShader(grad(ox, oy, s, (0, 19), (11, 2)))
    c.drawPath(path, fill)
    # косая черта логотипа - светлая полоса через хвост
    c.save(); c.clipPath(path, doAntiAlias=True)
    sl = skia.Paint(AntiAlias=True, Style=skia.Paint.kStroke_Style, StrokeWidth=1.3 * s,
                    Color=skia.Color4f(1, 1, 1, 0.55).toColor(), StrokeCap=skia.Paint.kRound_Cap)
    c.drawPath(P([(4.6, 19.5), (8.6, 10.5)], s, ox, oy), sl)
    hl = skia.Paint(AntiAlias=True, Style=skia.Paint.kStroke_Style, StrokeWidth=0.8 * s,
                    Color=skia.Color4f(1, 1, 1, 0.5).toColor())
    c.drawPath(P([(1.2, 2.6), (1.2, 13.8)], s, ox, oy), hl)
    c.restore()
    st = skia.Paint(AntiAlias=True, Style=skia.Paint.kStroke_Style, StrokeWidth=1.25 * s, Color=INK,
                    StrokeJoin=skia.Paint.kRound_Join, PathEffect=eff)
    c.drawPath(path, st)

def badge(c, s, cx, cy, r, color, draw):
    p = skia.Paint(AntiAlias=True, Color=INK); c.drawCircle(cx, cy, (r + 1.0) * s, p)
    p.setColor(color); c.drawCircle(cx, cy, r * s, p); draw()

def role_arrow(c, s, ox, oy): arrow(c, s, ox, oy)

def role_help(c, s, ox, oy):
    arrow(c, s, ox, oy)
    cx, cy = ox + 17 * s, oy + 17 * s
    def q():
        f = skia.Font(skia.Typeface('Segoe UI', skia.FontStyle.Bold()), 7.5 * s)
        t = skia.Paint(AntiAlias=True, Color=skia.ColorWHITE)
        w = f.measureText('?'); c.drawString('?', cx - w / 2, cy + 2.7 * s, f, t)
    badge(c, s, cx, cy, 4.6, rgb(VIOLET), q)

def chev(cx, cy, r, ang, s, ox, oy, open_=0.62):
    # шеврон «<» с остриём в направлении ang (рад) - деталь логотипа
    tx, ty = cx + math.cos(ang) * r, cy + math.sin(ang) * r
    b1 = (cx + math.cos(ang + open_) * r * 0.45 + math.cos(ang) * r * 0.0, cy + math.sin(ang + open_) * r * 0.45)
    bx = math.cos(ang) * r * 0.55
    by = math.sin(ang) * r * 0.55
    a1 = (tx - math.cos(ang - 0.85) * 4.2, ty - math.sin(ang - 0.85) * 4.2)
    a2 = (tx - math.cos(ang + 0.85) * 4.2, ty - math.sin(ang + 0.85) * 4.2)
    return P([a1, (tx, ty), a2], s, ox, oy)

def role_busy(c, s, ox, oy, phase=0.0):
    # «< / >» логотипа: шевроны остриём наружу бегут по кругу, «/» в центре
    cx, cy, R = 11, 11, 8.4
    ring = skia.Path(); ring.addCircle(ox + cx * s, oy + cy * s, R * s)
    faint = skia.Paint(AntiAlias=True, Style=skia.Paint.kStroke_Style, StrokeWidth=1.1 * s,
                       Color=skia.ColorSetARGB(105, *VIOLET))
    c.drawPath(ring, faint)
    for k in (math.pi, 0.0):
        a = phase + k
        tx, ty = cx + math.cos(a) * (R + 1.6), cy + math.sin(a) * (R + 1.6)
        pts = [(tx - math.cos(a - 0.85) * 4.0, ty - math.sin(a - 0.85) * 4.0), (tx, ty),
               (tx - math.cos(a + 0.85) * 4.0, ty - math.sin(a + 0.85) * 4.0)]
        glyph(c, P(pts, s, ox, oy), s, ox, oy, w=2.2, o=1.0)
    glyph(c, P([(9.3, 15.0), (12.7, 7.0)], s, ox, oy), s, ox, oy, w=2.1, o=1.0)

def role_working(c, s, ox, oy):
    arrow(c, s, ox, oy)
    role_busy(c, s * 0.5, ox + 12.5 * s, oy + 12.5 * s, 0.0)

def role_text(c, s, ox, oy):
    g = grad(ox, oy, s, (10, 21), (10, 1))
    glyph(c, P([(7.6, 1.4), (12.4, 1.4)], s, ox, oy), s, ox, oy, w=1.5, o=0.9, g=g)
    glyph(c, P([(10, 1.6), (10, 20.4)], s, ox, oy), s, ox, oy, w=1.8, o=0.9, g=g)
    glyph(c, P([(7.6, 20.6), (12.4, 20.6)], s, ox, oy), s, ox, oy, w=1.5, o=0.9, g=g)

def role_no(c, s, ox, oy):
    ring = skia.Path(); ring.addCircle(ox + 11 * s, oy + 11 * s, 8.0 * s)
    glyph(c, ring, s, ox, oy, w=2.6, o=1.1)
    glyph(c, P([(7.6, 16.4), (14.4, 5.6)], s, ox, oy), s, ox, oy, w=2.6, o=1.1)  # косая черта логотипа

def role_move(c, s, ox, oy):
    cx, cy = 12, 12
    for a in (0, math.pi / 2, math.pi, 3 * math.pi / 2):
        tx, ty = cx + math.cos(a) * 10, cy + math.sin(a) * 10
        glyph(c, P([(tx - math.cos(a - 0.8) * 4, ty - math.sin(a - 0.8) * 4), (tx, ty),
                    (tx - math.cos(a + 0.8) * 4, ty - math.sin(a + 0.8) * 4)], s, ox, oy), s, ox, oy, w=2.2, o=1.0)
    d = skia.Paint(AntiAlias=True, Color=INK); c.drawCircle(ox + cx * s, oy + cy * s, 2.3 * s, d)
    d.setShader(grad(ox, oy, s)); c.drawCircle(ox + cx * s, oy + cy * s, 1.4 * s, d)

def role_resize(c, s, ox, oy):
    glyph(c, P([(5, 7), (1, 11), (5, 15)], s, ox, oy), s, ox, oy, w=2.3, o=1.0)
    glyph(c, P([(17, 7), (21, 11), (17, 15)], s, ox, oy), s, ox, oy, w=2.3, o=1.0)
    glyph(c, P([(2.5, 11), (19.5, 11)], s, ox, oy), s, ox, oy, w=1.5, o=0.9)

def role_cross(c, s, ox, oy):
    for seg in (((11, 1), (11, 8)), ((11, 14), (11, 21)), ((1, 11), (8, 11)), ((14, 11), (21, 11))):
        glyph(c, P(list(seg), s, ox, oy), s, ox, oy, w=1.4, o=0.85)
    d = skia.Paint(AntiAlias=True, Color=rgb(PINK)); c.drawCircle(ox + 11 * s, oy + 11 * s, 0.9 * s, d)

def role_link(c, s, ox, oy):
    # ссылка: стрелка + знак </> на плашке (вместо руки - узнаваемо и в духе логотипа)
    arrow(c, s, ox, oy)
    cx, cy = ox + 17.5 * s, oy + 17.5 * s
    def mark():
        k = skia.Paint(AntiAlias=True, Style=skia.Paint.kStroke_Style, StrokeWidth=1.25 * s,
                       StrokeCap=skia.Paint.kRound_Cap, StrokeJoin=skia.Paint.kRound_Join,
                       Color=INK if sum(PINK) > 600 else skia.ColorWHITE)  # светлая плашка - тёмный знак
        c.drawPath(P([(16.2, 15.6), (14.2, 17.5), (16.2, 19.4)], s, ox, oy), k)
        c.drawPath(P([(18.8, 15.6), (20.8, 17.5), (18.8, 19.4)], s, ox, oy), k)
        c.drawPath(P([(18.1, 15.2), (16.9, 19.8)], s, ox, oy), k)
    badge(c, s, cx, cy, 5.0, rgb(PINK), mark)

ROLES = [('Обычный', role_arrow), ('Ссылка', role_link), ('Справка', role_help), ('Фон', role_working),
         ('Занят', role_busy), ('Текст', role_text), ('Недоступно', role_no), ('Переместить', role_move),
         ('Размер', role_resize), ('Точность', role_cross)]

def checker(c, x, y, w, h, dark):
    a, b = (0x26, 0x2c) if dark else (0xf3, 0xe8)
    p = skia.Paint()
    for i in range(0, w, 10):
        for j in range(0, h, 10):
            v = a if (i // 10 + j // 10) % 2 else b
            p.setColor(skia.ColorSetRGB(v, v, v)); c.drawRect(skia.Rect.MakeXYWH(x + i, y + j, min(10, w - i), min(10, h - j)), p)

if __name__ == '__main__':
    OUT = sys.argv[1]; os.makedirs(OUT, exist_ok=True)
    CW, CH = 150, 175
    W, H = len(ROLES) * CW + 10, 2 * CH + 60
    surf = skia.Surface(W, H); c = surf.getCanvas(); c.clear(skia.ColorSetRGB(0x1c, 0x1a, 0x22))
    font = skia.Font(skia.Typeface('Segoe UI'), 15); small = skia.Font(skia.Typeface('Segoe UI'), 11)
    txt = skia.Paint(AntiAlias=True, Color=skia.ColorSetRGB(0xe0, 0xe0, 0xe0))
    for i, (title, fn) in enumerate(ROLES):
        x0 = 5 + i * CW
        c.drawString(title, x0 + 4, 24, font, txt)
        for row, dark in enumerate((True, False)):
            y0 = 36 + row * CH
            checker(c, x0, y0, CW - 6, CH - 8, dark)
            fn(c, 4.0, x0 + 8, y0 + 8)                    # x4
            fn(c, 1.0, x0 + 14, y0 + 112)                 # 32
            fn(c, 1.5, x0 + 56, y0 + 104)                 # 48
            fn(c, 2.0, x0 + 98 - 4, y0 + 96)              # 64
    surf.makeImageSnapshot().save(os.path.join(OUT, 'brand.png'), skia.kPNG)
    print('ok')
