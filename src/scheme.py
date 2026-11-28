# Схема курсоров MechtaFork в духе Windows 11: 17 ролей, варианты dark/light.
# Акценты - перелив логотипа <A/> (розовый -> фиолетовый -> голубой) и косая черта.
import sys, os, math, skia

PINK, VIOLET, CYAN = (0xff, 0x5f, 0xa8), (0x8b, 0x5c, 0xf6), (0x3f, 0xc0, 0xf5)

def rgb(t, a=255): return skia.ColorSetARGB(a, *t)

class Style:
    def __init__(self, dark, brand=True, alpha=1.0):
        self.dark, self.brand, self.alpha = dark, brand, alpha
        self.ring_A = True   # «A» в кольце «Занят»; Алексей 29.11: схемы Plain - пустое кольцо (build.PLAIN)
        # цвета Windows 11 (акцент по умолчанию): синий загрузки и красный «нельзя»
        self.blue = rgb((0x4c, 0xc2, 0xff)) if dark else rgb((0x00, 0x67, 0xc0))
        self.red = rgb((0xe8, 0x3a, 0x3a)) if dark else rgb((0xc4, 0x2b, 0x1c))
        if dark:
            self.fill_top, self.fill_bot = rgb((0x2a, 0x28, 0x32)), rgb((0x0e, 0x0d, 0x12))
            self.edge = skia.ColorWHITE
        else:
            self.fill_top, self.fill_bot = rgb((0xff, 0xff, 0xff)), rgb((0xe6, 0xe8, 0xef))
            self.edge = rgb((0x14, 0x13, 0x18))
        self.ow = 1.25 if dark else 1.1   # обводка снаружи формы (в единицах 32-px курсора)
        if dark and not brand:
            self.ow = 0.85   # Алексей 28.11: у тёмной Classic вариант 3 (тоньше, белая)
            self.edge = rgb((0xd4, 0xd4, 0xd9))   # Алексей 28.11 ночь: «чуть серее белый в обводке»
        if alpha < 1.0:  # прозрачные схемы (Алексей 28.11): тело полупрозрачное, обводка непрозрачная
            self.fill_top = skia.ColorSetA(self.fill_top, int(255 * alpha))
            self.fill_bot = skia.ColorSetA(self.fill_bot, int(255 * alpha))

def accent(ox, oy, s, a=(0, 24), b=(24, 0)):
    return skia.GradientShader.MakeLinear(
        [skia.Point(ox + a[0] * s, oy + a[1] * s), skia.Point(ox + b[0] * s, oy + b[1] * s)],
        [rgb(PINK), rgb(VIOLET), rgb(CYAN)])

def acc(st, ox, oy, s, a=(0, 24), b=(24, 0), red=False):
    if st.brand: return accent(ox, oy, s, a, b)
    if red: return skia.GradientShader.MakeLinear([skia.Point(0, 0), skia.Point(1, 1)], [st.red, st.red])
    return body(st, ox, oy, s)   # как в Windows: значки тем же телом, что стрелка

def mark_A(c, st, s, ox, oy, x, y, size, color):
    f = skia.Font(skia.Typeface('Segoe UI', skia.FontStyle.Bold()), size * s)
    p = skia.Paint(AntiAlias=True, Color=color)
    c.drawString('A', ox + x * s, oy + y * s, f, p)

def body(st, ox, oy, s, y0=0, y1=24):
    return skia.GradientShader.MakeLinear([skia.Point(ox, oy + y0 * s), skia.Point(ox, oy + y1 * s)],
                                          [st.fill_top, st.fill_bot])

def poly(pts, s, ox, oy, close=True):
    p = skia.Path(); p.moveTo(ox + pts[0][0] * s, oy + pts[0][1] * s)
    for x, y in pts[1:]: p.lineTo(ox + x * s, oy + y * s)
    if close: p.close()
    return p

def solid(c, st, path, s, shader=None, corner=0.45, shadow=True):
    """Заливка с обводкой снаружи (как у курсоров Windows) и мягкой тенью."""
    eff = skia.CornerPathEffect.Make(corner * s) if corner else None
    if eff:  # скруглённая форма как настоящий контур: по нему же вырез под тень и обводку
        rp = skia.Path(); skia.Paint(PathEffect=eff).getFillPath(path, rp); path = rp
    # Тень и обводка только СНАРУЖИ формы: при прозрачном теле внутри не должно просвечивать белое и серое (28.11)
    # Для непрозрачных - как раньше, без выреза (вырез со сглаживанием даёт тонкий шов по кромке).
    see_through = skia.ColorGetA(st.fill_top) < 255
    c.save()
    if see_through: c.clipPath(path, skia.ClipOp.kDifference, True)
    if shadow:
        sp = skia.Paint(AntiAlias=True, Style=skia.Paint.kStrokeAndFill_Style, StrokeWidth=2 * st.ow * s,
                        StrokeJoin=skia.Paint.kRound_Join, Color=skia.Color4f(0, 0, 0, 0.30 if st.dark else 0.24).toColor())
        sp.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 0.9 * s))
        c.save(); c.translate(0.45 * s, 1.0 * s); c.drawPath(path, sp); c.restore()
    o = skia.Paint(AntiAlias=True, Style=skia.Paint.kStrokeAndFill_Style, StrokeWidth=2 * st.ow * s,
                   StrokeJoin=skia.Paint.kRound_Join, Color=st.edge)
    c.drawPath(path, o)
    c.restore()
    f = skia.Paint(AntiAlias=True)
    f.setShader(shader or body(st, *path_origin(path), s))
    c.drawPath(path, f)

_origin = {}
def path_origin(path):
    b = path.getBounds(); return (b.left(), b.top())

def line(c, st, pts, s, ox, oy, w, shader=None, color=None):
    """Линия с обводкой: шире цветом обводки, потом сама линия."""
    p = poly(pts, s, ox, oy, close=False)
    k = skia.Paint(AntiAlias=True, Style=skia.Paint.kStroke_Style, StrokeWidth=(w + 2 * st.ow) * s,
                   StrokeCap=skia.Paint.kRound_Cap, StrokeJoin=skia.Paint.kRound_Join, Color=st.edge)
    c.save()
    if skia.ColorGetA(st.fill_top) < 255:  # прозрачная схема: обводка только снаружи линии
        inner = skia.Path(); skia.Paint(Style=skia.Paint.kStroke_Style, StrokeWidth=w * s, StrokeCap=skia.Paint.kRound_Cap,
                                        StrokeJoin=skia.Paint.kRound_Join).getFillPath(p, inner)
        c.clipPath(inner, skia.ClipOp.kDifference, True)
    c.drawPath(p, k); c.restore()
    k.setStrokeWidth(w * s)
    if shader: k.setShader(shader)
    else: k.setColor(color if color is not None else st.fill_bot)
    c.drawPath(p, k)

# ---------- формы ----------
# Пропорции штатной стрелки Windows: C:/Windows/Cursors/arrow.svg (y перевёрнут, остриё в 0,0). Алексей 28.11: «отошёл от формы».
ARROW = [(0, 0), (0, 15.79), (3.36, 12.51), (5.62, 17.14), (8.57, 15.65), (6.54, 11.53), (11.47, 11.53)]

# Концепт Windows 11 с картинки Алексея (28.11): стрелка-наконечник, хвоста нет, вырез снизу.
KITE = [(0, 0), (0.35, 16.6), (5.0, 12.2), (12.0, 11.6)]
KITE_ROUND = 1.7   # Алексей 28.11 ночь: «у стрелочки более кругленные края, как в оригинале» (было 0,9)
ARROW_K = 1.2   # 28.11 вечер: в Mouse X стрелка базовых крупнее остальных - 1,3 -> 1,2; Алексей 28.11: «базовый курсор прям маленький» - стрелка в 1,3 раза больше, обводка прежней толщины

def arrow(c, st, s, ox, oy, slash=True):
    sk = s * ARROW_K
    path = poly(KITE, sk, ox, oy)
    solid(c, st, path, s, body(st, ox, oy, sk, 0, 17), corner=KITE_ROUND)
    if slash and not st.brand:  # Алексей 28.11, вариант 4: перекладина цветом обводки - стрелка-наконечник становится «A»
        k = skia.Paint(AntiAlias=True, Style=skia.Paint.kStroke_Style, StrokeWidth=1.35 * s, StrokeCap=skia.Paint.kRound_Cap,
                       Color=st.edge)
        c.save(); c.clipPath(path, doAntiAlias=True)
        c.drawPath(poly([(0.2, 9.7), (8.6, 7.1)], sk, ox, oy, False), k)
        c.restore()
    if slash and st.brand:  # перелив логотипа - тонкая полоса вдоль левой кромки внутри стрелки
        c.save(); c.clipPath(path, doAntiAlias=True)
        k = skia.Paint(AntiAlias=True, Style=skia.Paint.kStroke_Style, StrokeWidth=1.15 * s, StrokeCap=skia.Paint.kRound_Cap)
        k.setShader(accent(ox, oy, sk, (1, 15), (1, 2)))
        c.drawPath(poly([(1.2, 3.4), (1.25, 13.6)], sk, ox, oy, False), k)
        c.restore()

def ring(c, st, s, ox, oy, cx, cy, r, w, phase=0.0, sweep=250):
    rect = skia.Rect.MakeLTRB(ox + (cx - r) * s, oy + (cy - r) * s, ox + (cx + r) * s, oy + (cy + r) * s)
    full = skia.Path(); full.addOval(rect)
    k = skia.Paint(AntiAlias=True, Style=skia.Paint.kStroke_Style, StrokeWidth=(w + 2 * st.ow) * s, Color=st.edge)
    see = skia.ColorGetA(st.fill_top) < 255
    c.save()
    if see:  # прозрачная схема: дорожка кольца тоже прозрачная, обводка только снаружи
        inner = skia.Path(); skia.Paint(Style=skia.Paint.kStroke_Style, StrokeWidth=w * s).getFillPath(full, inner)
        c.clipPath(inner, skia.ClipOp.kDifference, True)
    c.drawPath(full, k); c.restore()
    k.setStrokeWidth(w * s); k.setColor(rgb((0x2a, 0x28, 0x32)) if st.dark else rgb((0xd9, 0xdb, 0xe3)))
    if see: k.setAlpha(skia.ColorGetA(st.fill_top))
    c.drawPath(full, k)
    k.setAlpha(255)
    arc = skia.Path(); arc.addArc(rect, phase - 90, sweep)
    k.setStrokeCap(skia.Paint.kRound_Cap)
    if st.brand:
        k.setShader(skia.GradientShader.MakeSweep(ox + cx * s, oy + cy * s, [rgb(CYAN), rgb(VIOLET), rgb(PINK), rgb(CYAN)]))
    else:
        k.setColor(st.blue)
    c.save(); c.rotate(phase, ox + cx * s, oy + cy * s)
    arc2 = skia.Path(); arc2.addArc(rect, -90, sweep); c.drawPath(arc2, k); c.restore()

def dbl(L, hw=1.0, hl=4.6, hh=3.6):
    return [(-L, 0), (-L + hl, -hh), (-L + hl, -hw), (L - hl, -hw), (L - hl, -hh), (L, 0), (L - hl, hh), (L - hl, hw),
            (-L + hl, hw), (-L + hl, hh)]

def rot(pts, ang, cx, cy):
    ca, sa = math.cos(ang), math.sin(ang)
    return [(cx + x * ca - y * sa, cy + x * sa + y * ca) for x, y in pts]

def rrect(x, y, w, h, r, s, ox, oy):
    p = skia.Path(); p.addRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(ox + x * s, oy + y * s, w * s, h * s), r * s, r * s)); return p

def hand_path(s, ox, oy):
    parts = [rrect(8.6, 0.6, 4.3, 14.5, 2.15, s, ox, oy),
             rrect(12.5, 9.2, 4.1, 9.5, 2.05, s, ox, oy),
             rrect(16.3, 10.3, 3.9, 8.8, 1.95, s, ox, oy),
             rrect(19.9, 11.8, 3.6, 7.8, 1.8, s, ox, oy),
             rrect(8.6, 13.2, 15.0, 10.6, 4.4, s, ox, oy)]
    th = skia.Path(); th.addRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(ox + 3.0 * s, oy + 14.6 * s, 9.0 * s, 4.0 * s), 2 * s, 2 * s))
    m = skia.Matrix(); m.setRotate(38, ox + 8.5 * s, oy + 16.6 * s); th.transform(m)
    parts.append(th)
    acc = parts[0]
    for p in parts[1:]:
        acc = skia.Op(acc, p, skia.PathOp.kUnion_PathOp)
    return acc

def hand(c, st, s, ox, oy):
    solid(c, st, hand_path(s, ox, oy), s, body(st, ox, oy, s, 0, 24), corner=0)
    k = skia.Paint(AntiAlias=True, Style=skia.Paint.kStroke_Style, StrokeWidth=0.75 * s, StrokeCap=skia.Paint.kRound_Cap,
                   Color=st.edge)
    for x, y0, y1 in ((12.55, 11.4, 15.6), (16.35, 12.4, 16.2), (19.95, 13.8, 17.2)):
        c.drawPath(poly([(x, y0), (x, y1)], s, ox, oy, False), k)

def badge_pin(c, st, s, ox, oy, cx, cy):
    p = skia.Path(); p.addCircle(ox + cx * s, oy + (cy - 1.6) * s, 3.4 * s)
    t = poly([(cx - 2.6, cy - 0.4), (cx, cy + 4.2), (cx + 2.6, cy - 0.4)], s, ox, oy)
    p = skia.Op(p, t, skia.PathOp.kUnion_PathOp)
    solid(c, st, p, s, acc(st, ox, oy, s, (cx - 3, cy + 4), (cx + 3, cy - 5)), corner=0, shadow=False)
    d = skia.Paint(AntiAlias=True, Color=skia.ColorWHITE); c.drawCircle(ox + cx * s, oy + (cy - 1.6) * s, 1.25 * s, d)

def badge_person(c, st, s, ox, oy, cx, cy):
    p = skia.Path(); p.addCircle(ox + cx * s, oy + (cy - 2.4) * s, 2.1 * s)
    p.addRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(ox + (cx - 3.6) * s, oy + (cy + 0.2) * s, 7.2 * s, 4.6 * s), 3 * s, 3 * s))
    solid(c, st, p, s, acc(st, ox, oy, s, (cx - 4, cy + 5), (cx + 4, cy - 5)), corner=0, shadow=False)

# ---------- роли: (название, функция, точка клика) ----------
def r_arrow(c, st, s, ox, oy): arrow(c, st, s, ox, oy)
# Буквы нарисованы своими линиями (не глифы системного шрифта) - для выкладки под CC BY 4.0 (28.11).
def stroked(paths_pts, s, ox, oy, w, arcs=()):
    """Объединение толстых линий (и дуг) в одну залитую форму."""
    acc_p = None
    k = skia.Paint(Style=skia.Paint.kStroke_Style, StrokeWidth=w * s, StrokeCap=skia.Paint.kRound_Cap,
                   StrokeJoin=skia.Paint.kRound_Join)
    src = [poly(pts, s, ox, oy, False) for pts in paths_pts]
    for (cx, cy, r, a0, sw) in arcs:
        p = skia.Path(); p.addArc(skia.Rect.MakeLTRB(ox + (cx - r) * s, oy + (cy - r) * s, ox + (cx + r) * s, oy + (cy + r) * s), a0, sw)
        src.append(p)
    for p in src:
        f = skia.Path(); k.getFillPath(p, f)
        acc_p = f if acc_p is None else skia.Op(acc_p, f, skia.PathOp.kUnion_PathOp)
    return acc_p

A_IN_RING, A_STROKE = 0.82, 1.55   # Алексей 28.11 ночь: «А чуть уменьшить надо» - буква в кольце «Занят» меньше на 18 % (центр кольца 12,12)

def glyph_A(s, ox, oy, k=A_IN_RING):
    pts = [[(8.4, 16.2), (12, 7.6), (15.6, 16.2)], [(10.0, 13.0), (14.0, 13.0)]]
    pts = [[(12 + (x - 12) * k, 12 + (y - 12) * k) for x, y in seg] for seg in pts]
    return stroked(pts, s, ox, oy, A_STROKE)   # Алексей 28.11 ночь: «уменьшил А, но не шрифт - слилась» - линия тоньше (было 2,3)

def glyph_q(s, ox, oy):
    # «?»: дуга, хвостик вниз и точка
    p = stroked([[(15.6, 14.6), (15.6, 16.4)]], s, ox, oy, 2.2, arcs=[(15.6, 11.4, 2.9, 190, 250)])
    tail = stroked([[(17.9, 13.0), (15.6, 14.6)]], s, ox, oy, 2.2)
    dot = skia.Path(); dot.addCircle(ox + 15.6 * s, oy + 19.6 * s, 1.35 * s)
    return skia.Op(skia.Op(p, tail, skia.PathOp.kUnion_PathOp), dot, skia.PathOp.kUnion_PathOp)

Q_K, Q_SHIFT = 0.8, (1.2, 1.2)

def r_help(c, st, s, ox, oy):
    arrow(c, st, s, ox, oy)
    q = glyph_q(s, ox + 4.4 * s, oy + 3.0 * s)
    # Алексей 28.11 ночь: «вопросики слишком близко и слишком большие» - «?» меньше на Q_K и дальше от стрелки на Q_SHIFT
    b = q.getBounds(); cx, cy = b.centerX(), b.centerY()
    m = skia.Matrix(); m.setScale(Q_K, Q_K, cx, cy); m.postTranslate(Q_SHIFT[0] * s, Q_SHIFT[1] * s); q.transform(m)
    solid(c, st, q, s, acc(st, ox, oy, s, (16, 24), (23, 12)), corner=0)
def r_working(c, st, s, ox, oy, phase=0):
    arrow(c, st, s, ox, oy); ring(c, st, s, ox, oy, 19.6, 21.0, 4.3, 2.0, phase, 250)
def r_busy(c, st, s, ox, oy, phase=0):
    ring(c, st, s, ox, oy, 12, 12, 9.0, 3.0, phase, 250)
    if not st.brand and st.ring_A:
        # «A» как все значки: тело + обводка (белая «A» без обводки терялась на белом окне - 28.11)
        solid(c, st, glyph_A(s, ox, oy), s, body(st, ox, oy, s, 7, 17), corner=0, shadow=False)
def r_cross(c, st, s, ox, oy):
    for seg in (((12, 1.5), (12, 9)), ((12, 15), (12, 22.5)), ((1.5, 12), (9, 12)), ((15, 12), (22.5, 12))):
        line(c, st, list(seg), s, ox, oy, 1.3)
    d = skia.Paint(AntiAlias=True, Color=st.edge); c.drawCircle(ox + 12 * s, oy + 12 * s, 1.55 * s, d)
    d.setShader(acc(st, ox, oy, s, (10, 14), (14, 10))); c.drawCircle(ox + 12 * s, oy + 12 * s, 1.0 * s, d)
def r_text(c, st, s, ox, oy):
    line(c, st, [(9.2, 2), (14.8, 2)], s, ox, oy, 1.3)
    line(c, st, [(12, 2), (12, 22)], s, ox, oy, 1.4)
    line(c, st, [(9.2, 22), (14.8, 22)], s, ox, oy, 1.3)
def r_pen(c, st, s, ox, oy):
    # перо по диагонали, остриё внизу слева (точка клика), кончик - перелив логотипа
    body_pts = rot([(4.2, -2.1), (19, -2.1), (21.4, 0), (19, 2.1), (4.2, 2.1)], -math.pi / 4, 2, 22)
    solid(c, st, poly(body_pts, s, ox, oy), s, body(st, ox, oy, s, 0, 24), corner=0.5)
    nib = rot([(0, 0), (4.4, -2.1), (4.4, 2.1)], -math.pi / 4, 2, 22)
    solid(c, st, poly(nib, s, ox, oy), s, acc(st, ox, oy, s, (2, 22), (6, 18)), corner=0.3, shadow=False)
def r_no(c, st, s, ox, oy):
    rect = skia.Rect.MakeLTRB(ox + 3 * s, oy + 3 * s, ox + 21 * s, oy + 21 * s)
    o = skia.Path(); o.addOval(rect)
    k = skia.Paint(AntiAlias=True, Style=skia.Paint.kStroke_Style, StrokeWidth=(3.0 + 2 * st.ow) * s, Color=st.edge)
    c.drawPath(o, k); c.drawPath(poly([(7, 17), (17, 7)], s, ox, oy, False), k)
    k.setStrokeWidth(3.0 * s); k.setShader(acc(st, ox, oy, s, (3, 21), (21, 3), red=True))
    c.drawPath(o, k); c.drawPath(poly([(7, 17), (17, 7)], s, ox, oy, False), k)
def tri(tip, ang, L=5.6, hw=4.0):
    tx, ty = tip; ca, sa = math.cos(ang), math.sin(ang)
    bx, by = tx - ca * L, ty - sa * L
    return [(tx, ty), (bx - sa * hw, by + ca * hw), (bx + sa * hw, by - ca * hw)]

def heads(c, st, s, ox, oy, angs, R=10.5, shaft=True, L=5.6, hw=4.0, dot=False):
    acc_p = None
    for a in angs:
        p = poly(tri((12 + math.cos(a) * R, 12 + math.sin(a) * R), a, L, hw), s, ox, oy)
        acc_p = p if acc_p is None else skia.Op(acc_p, p, skia.PathOp.kUnion_PathOp)
    if shaft:
        a = angs[0]; r0 = R - L + 0.4
        pts = [(12 + math.cos(a) * r0, 12 + math.sin(a) * r0), (12 - math.cos(a) * r0, 12 - math.sin(a) * r0)]
        k = skia.Paint(AntiAlias=True, Style=skia.Paint.kStroke_Style, StrokeWidth=1.5 * s, StrokeCap=skia.Paint.kButt_Cap)
        sh = skia.Path(); k.getFillPath(poly(pts, s, ox, oy, False), sh)
        acc_p = skia.Op(acc_p, sh, skia.PathOp.kUnion_PathOp)
    if dot:
        d = skia.Path(); d.addCircle(ox + 12 * s, oy + 12 * s, 1.7 * s)
        acc_p = skia.Op(acc_p, d, skia.PathOp.kUnion_PathOp)
    solid(c, st, acc_p, s, corner=0.7)

def r_ns(c, st, s, ox, oy): heads(c, st, s, ox, oy, (-math.pi / 2, math.pi / 2))
def r_we(c, st, s, ox, oy): heads(c, st, s, ox, oy, (math.pi, 0.0))
def r_nwse(c, st, s, ox, oy): heads(c, st, s, ox, oy, (-3 * math.pi / 4, math.pi / 4), R=10.0)
def r_nesw(c, st, s, ox, oy): heads(c, st, s, ox, oy, (-math.pi / 4, 3 * math.pi / 4), R=10.0)
def r_all(c, st, s, ox, oy):
    heads(c, st, s, ox, oy, (-math.pi / 2, 0.0, math.pi / 2, math.pi), R=11.0, shaft=False, L=5.0, hw=3.6, dot=True)
    if st.brand:
        d = skia.Paint(AntiAlias=True); d.setShader(accent(ox, oy, s, (10, 14), (14, 10)))
        c.drawCircle(ox + 12 * s, oy + 12 * s, 1.1 * s, d)
def r_up(c, st, s, ox, oy):
    p = poly(tri((12, 1.0), -math.pi / 2, 6.0, 4.2), s, ox, oy)
    k = skia.Paint(AntiAlias=True, Style=skia.Paint.kStroke_Style, StrokeWidth=1.6 * s)
    sh = skia.Path(); k.getFillPath(poly([(12, 6.6), (12, 23)], s, ox, oy, False), sh)
    solid(c, st, skia.Op(p, sh, skia.PathOp.kUnion_PathOp), s, corner=0.7)
def r_hand(c, st, s, ox, oy): hand(c, st, s, ox, oy)
def r_pin(c, st, s, ox, oy): hand(c, st, s, ox, oy); badge_pin(c, st, s, ox, oy, 24.5, 22.5)
def r_person(c, st, s, ox, oy): hand(c, st, s, ox, oy); badge_person(c, st, s, ox, oy, 24.5, 22.5)

ROLES = [('Обычный', 'arrow', r_arrow, (0, 0)), ('Справка', 'help', r_help, (0, 0)),
         ('Фоновый режим', 'working', r_working, (0, 0)), ('Занят', 'busy', r_busy, (12, 12)),
         ('Точный выбор', 'precision', r_cross, (12, 12)), ('Текст', 'text', r_text, (12, 12)),
         ('Рукописный ввод', 'pen', r_pen, (2, 22)), ('Недоступно', 'unavailable', r_no, (12, 12)),
         ('Верт. размер', 'ns', r_ns, (12, 12)), ('Гориз. размер', 'we', r_we, (12, 12)),
         ('Диаг. 1', 'nwse', r_nwse, (12, 12)), ('Диаг. 2', 'nesw', r_nesw, (12, 12)),
         ('Перемещение', 'move', r_all, (12, 12)), ('Альтернативный', 'up', r_up, (12, 1)),
         ('Ссылка', 'link', r_hand, (10.75, 0.6)), ('Местоположение', 'pin', r_pin, (10.75, 0.6)),
         ('Человек', 'person', r_person, (10.75, 0.6))]

if __name__ == '__main__':
    OUT = sys.argv[1]; os.makedirs(OUT, exist_ok=True)
    cols, CW, CH = 9, 150, 150
    brand = (sys.argv[2] != 'win') if len(sys.argv) > 2 else True
    for dark in (True, False):
        st = Style(dark, brand)
        rows = math.ceil(len(ROLES) / cols)
        W, H = cols * CW, rows * CH + 20
        surf = skia.Surface(W, H); c = surf.getCanvas()
        bg = skia.Paint(); bg.setShader(skia.GradientShader.MakeLinear([skia.Point(0, 0), skia.Point(W, H)],
            [rgb((0x3a, 0x5b, 0xc7)), rgb((0x8a, 0xb6, 0xf5))] if not dark else [rgb((0x1a, 0x24, 0x4a)), rgb((0x37, 0x52, 0x9a))]))
        c.drawPaint(bg)
        font = skia.Font(skia.Typeface('Segoe UI'), 12)
        tp = skia.Paint(AntiAlias=True, Color=skia.ColorWHITE)
        for i, (title, key, fn, hs) in enumerate(ROLES):
            x0, y0 = (i % cols) * CW, (i // cols) * CH + 10
            fn(c, st, 3.0, x0 + 14, y0 + 8)                 # x3 (96 px)
            fn(c, st, 1.0, x0 + 108, y0 + 20)              # 32
            fn(c, st, 1.5, x0 + 104, y0 + 62)              # 48
            c.drawString(title, x0 + 10, y0 + CH - 14, font, tp)
        surf.makeImageSnapshot().save(os.path.join(OUT, f'scheme_{"brand" if brand else "win"}_{"dark" if dark else "light"}.png'), skia.kPNG)
    print('ok')
