# Схемы «Mode 2.0» (Алексей 06.12: «курсоров не хватает в стиле 2.0»): те же формы концепта Windows 11 (scheme.py),
# но цвета и знак бренда 2.0 - глубокий тёмный бирюзовый, янтарь, светлый кремовый, розовый акцент (сайт MechtaFork и
# работы IconDeck 2.0), в кольце «Занят» - знак-развилка сайта (assets/mark.svg) вместо «A» 1.0.
import copy, math, skia
import scheme as S

# палитра 2.0 (IconDeckWorkshop/widgets/mf/brand.py и site.css)
DEEP, PANEL, TEAL_HI = (0x0C, 0x15, 0x17), (0x16, 0x29, 0x2D), (0x1C, 0x30, 0x36)
AMBER, CREAM_INK, PINK = (0xF2, 0xA9, 0x3B), (0xF4, 0xEF, 0xE6), (0xE8, 0x66, 0x8F)
CREAM, DARK_AMBER, NEAR_BLACK = (0xFD, 0xF9, 0xF2), (0x8F, 0x47, 0x00), (0x0F, 0x1A, 0x1C)
CREAM_LOW = (0xF1, 0xE8, 0xDA)          # низ градиента кремового тела (светлая)
# кольцо светлой: дуга - янтарь светлой темы сайта (--accent #b5620c), дорожка - низ кремового тела. Тёмный янтарь
# #8F4700 на тёмном окне - 2,1:1, кольцо светлой там читалось только кремовым обрывком дорожки
ARC_LIGHT = (0xB5, 0x62, 0x0C)
NO_PINK = (0xDE, 0x55, 0x80)            # «нельзя»: розовый сайта чуть темнее - к кремовой обводке 3,2:1 (#E8668F - 2,7)
AMBER_HI, AMBER_LOW = (0xF7, 0xBE, 0x5C), (0xE0, 0x93, 0x26)   # тело янтарной схемы

# Палитры. Знаки (?, развилка, булавка, кончик пера, точки) - акцент mark со своей обводкой mark_edge: «янтарь на тёмном»,
# как знак на сайте. Обводка знака - в пару акценту (янтарь - тёмная, тёмный янтарь - кремовая): иначе янтарный «?» с
# кремовой обводкой пропадал на белом окне (лист preview/mode2-variants-ring.png, 06.12). Кольцо «Занят» - тоже знак:
# дорожка и янтарная дуга с обводкой ring_edge (у тёмных - тёмная): с кремовой обводкой дуга на белом окне почти не
# видна (2:1), у Ember янтарная обводка сливалась с янтарной дугой; так кольцо - как кольца IconDeck 2.0.
LOOKS = {
    'Dark':  dict(top=TEAL_HI, bot=DEEP, edge=CREAM_INK, ow=0.85, mark=AMBER, mark_edge=DEEP, stripe=AMBER,
                  no=NO_PINK, no_edge=CREAM_INK, track=PANEL, arc=AMBER, ring_edge=DEEP, dark=True),
    'Light': dict(top=CREAM, bot=CREAM_LOW, edge=NEAR_BLACK, ow=1.1, mark=DARK_AMBER, mark_edge=CREAM, stripe=DARK_AMBER,
                  no=NO_PINK, no_edge=NEAR_BLACK, track=CREAM_LOW, arc=ARC_LIGHT,
                  ring_edge=NEAR_BLACK, dark=False),
    'Amber': dict(top=AMBER_HI, bot=AMBER_LOW, edge=NEAR_BLACK, ow=1.0, mark=AMBER, mark_edge=NEAR_BLACK, stripe=PANEL,
                  no=NO_PINK, no_edge=NEAR_BLACK, track=PANEL, arc=AMBER, ring_edge=NEAR_BLACK, dark=False),
    # у Ember «нельзя» с тёмной обводкой: розовый к янтарной обводке - 1,8:1, сливались
    'Ember': dict(top=TEAL_HI, bot=DEEP, edge=AMBER, ow=1.0, mark=AMBER, mark_edge=DEEP, stripe=AMBER,
                  no=NO_PINK, no_edge=DEEP, track=PANEL, arc=AMBER, ring_edge=DEEP, dark=True),
    'Rose':  dict(top=TEAL_HI, bot=DEEP, edge=CREAM_INK, ow=0.85, mark=PINK, mark_edge=DEEP, stripe=PINK,
                  no=NO_PINK, no_edge=CREAM_INK, track=PANEL, arc=PINK, ring_edge=DEEP, dark=True),
}


class Style2:
    """Те же поля, что у scheme.Style (их читают solid/line/heads/hand), плюс цвета 2.0."""
    brand = False

    def __init__(self, look, alpha=1.0, arrow_mark='stripe', ring_mark='fork'):
        L = LOOKS[look]
        self.look, self.dark, self.alpha, self.ow = look, L['dark'], alpha, L['ow']
        self.colors = dict(L)
        self.ring_A = True                     # True - знак в кольце «Занят» (имя поля как у scheme.Style)
        self.arrow_mark, self.ring_mark = arrow_mark, ring_mark
        for k in ('edge', 'mark', 'mark_edge', 'stripe', 'no', 'no_edge', 'track', 'arc', 'ring_edge'):
            setattr(self, k, S.rgb(L[k]))
        self.fill_top, self.fill_bot = S.rgb(L['top']), S.rgb(L['bot'])
        if alpha < 1.0:   # прозрачное тело, обводка непрозрачная (как Clear у 1.0)
            self.fill_top = skia.ColorSetA(self.fill_top, int(255 * alpha))
            self.fill_bot = skia.ColorSetA(self.fill_bot, int(255 * alpha))

    def marks(self):
        """Стиль для знака: та же толщина, обводка mark_edge, тело непрозрачное (знак не просвечивает)."""
        m = copy.copy(self); m.edge = self.mark_edge
        m.fill_top, m.fill_bot = S.rgb(self.colors['top']), S.rgb(self.colors['bot'])
        return m


def flat(color):
    return skia.GradientShader.MakeLinear([skia.Point(0, 0), skia.Point(1, 1)], [color, color])


# ---------- знак-развилка сайта: assets/mark.svg 32x32 (ствол 16,29-16,17, зубцы к 7,6 и 25,6, точка r 2,2) ----------
FORK = [[(16, 29), (16, 17)], [(16, 17), (7, 6), (7, 3)], [(16, 17), (25, 6), (25, 3)]]
# высота знака в кольце (единицы 24-сетки, по линиям с толщиной) и толщина линии. 9,6 смотрелась крупнее, но зубцы
# с обводкой заходили на обводку кольца у светлой (до 7,07 при просвете 6,4), 8,6 - вплотную (6,28) - закон
# test_mode2_fork_inside_busy_ring: между обводками знака и кольца >= 0,2
FORK_H, FORK_W = 8.2, 1.5

def glyph_fork(s, ox, oy, h=FORK_H, w=FORK_W, cx=12.0, cy=12.0):
    k = (h - w) / (29.0 - 3.0)                       # линии по центру, толщина w сверху и снизу
    my = (3.0 + 29.0) / 2
    pts = [[(cx + (x - 16) * k, cy + (y - my) * k) for x, y in seg] for seg in FORK]
    p = S.stroked(pts, s, ox, oy, w)
    dot = skia.Path(); dot.addCircle(ox + cx * s, oy + (cy + (29 - my) * k) * s, w * 0.69 * s)   # 2,2 / 3,2
    return skia.Op(p, dot, skia.PathOp.kUnion_PathOp)


# ---------- кольцо ----------
def ring(c, st, s, ox, oy, cx, cy, r, w, phase=0.0, sweep=250):
    rect = skia.Rect.MakeLTRB(ox + (cx - r) * s, oy + (cy - r) * s, ox + (cx + r) * s, oy + (cy + r) * s)
    full = skia.Path(); full.addOval(rect)
    k = skia.Paint(AntiAlias=True, Style=skia.Paint.kStroke_Style, StrokeWidth=(w + 2 * st.ow) * s, Color=st.ring_edge)
    see = skia.ColorGetA(st.fill_top) < 255
    c.save()
    if see:
        inner = skia.Path(); skia.Paint(Style=skia.Paint.kStroke_Style, StrokeWidth=w * s).getFillPath(full, inner)
        c.clipPath(inner, skia.ClipOp.kDifference, True)
    c.drawPath(full, k); c.restore()
    k.setStrokeWidth(w * s); k.setColor(st.track)
    if see: k.setAlpha(skia.ColorGetA(st.fill_top))
    c.drawPath(full, k)
    k.setAlpha(255); k.setStrokeCap(skia.Paint.kRound_Cap); k.setColor(st.arc)
    c.save(); c.rotate(phase, ox + cx * s, oy + cy * s)
    arc = skia.Path(); arc.addArc(rect, -90, sweep); c.drawPath(arc, k); c.restore()


# ---------- стрелка ----------
def arrow(c, st, s, ox, oy):
    sk = s * S.ARROW_K
    path = S.poly(S.KITE, sk, ox, oy)
    S.solid(c, st, path, s, S.body(st, ox, oy, sk, 0, 17), corner=S.KITE_ROUND)
    m = st.arrow_mark
    if m == 'none': return
    c.save(); c.clipPath(path, doAntiAlias=True)
    k = skia.Paint(AntiAlias=True, Style=skia.Paint.kStroke_Style, StrokeCap=skia.Paint.kRound_Cap, Color=st.stripe)
    if m == 'stripe':     # янтарная полоса вдоль левой кромки - линия знака сайта
        k.setStrokeWidth(1.15 * s); c.drawPath(S.poly([(1.2, 3.4), (1.25, 13.6)], sk, ox, oy, False), k)
    elif m == 'bar':      # перекладина акцентом (как «A» 1.0, но цветом 2.0)
        k.setStrokeWidth(1.35 * s); c.drawPath(S.poly([(0.2, 9.7), (8.6, 7.1)], sk, ox, oy, False), k)
    elif m == 'tip':      # акцентный кончик у острия
        tip = S.poly([(0, 0), (0.1, 5.0), (3.6, 3.5)], sk, ox, oy)
        f = skia.Paint(AntiAlias=True, Color=st.stripe); c.drawPath(tip, f)
    elif m == 'base':     # акцентная кромка выреза снизу
        k.setStrokeWidth(1.2 * s); c.drawPath(S.poly([(0.35, 16.6), (5.0, 12.2), (12.0, 11.6)], sk, ox, oy, False), k)
    c.restore()


# ---------- роли ----------
def r_arrow(c, st, s, ox, oy): arrow(c, st, s, ox, oy)

def r_help(c, st, s, ox, oy):
    arrow(c, st, s, ox, oy)
    q = S.glyph_q(s, ox + 4.4 * s, oy + 3.0 * s)
    b = q.getBounds(); cx, cy = b.centerX(), b.centerY()
    m = skia.Matrix(); m.setScale(S.Q_K, S.Q_K, cx, cy); m.postTranslate(S.Q_SHIFT[0] * s, S.Q_SHIFT[1] * s); q.transform(m)
    S.solid(c, st.marks(), q, s, flat(st.mark), corner=0)

def r_working(c, st, s, ox, oy, phase=0):
    arrow(c, st, s, ox, oy); ring(c, st, s, ox, oy, 19.6, 21.0, 4.3, 2.0, phase, 250)

def r_busy(c, st, s, ox, oy, phase=0):
    ring(c, st, s, ox, oy, 12, 12, 9.0, 3.0, phase, 250)
    if st.ring_A and st.ring_mark == 'fork':
        S.solid(c, st.marks(), glyph_fork(s, ox, oy), s, flat(st.mark), corner=0, shadow=False)
    elif st.ring_A and st.ring_mark == 'dot':
        d = skia.Paint(AntiAlias=True, Color=st.mark_edge); c.drawCircle(ox + 12 * s, oy + 12 * s, (2.2 + st.ow) * s, d)
        d.setColor(st.mark); c.drawCircle(ox + 12 * s, oy + 12 * s, 2.2 * s, d)

def r_cross(c, st, s, ox, oy):
    for seg in (((12, 1.5), (12, 9)), ((12, 15), (12, 22.5)), ((1.5, 12), (9, 12)), ((15, 12), (22.5, 12))):
        S.line(c, st, list(seg), s, ox, oy, 1.3)
    d = skia.Paint(AntiAlias=True, Color=st.mark_edge); c.drawCircle(ox + 12 * s, oy + 12 * s, 1.55 * s, d)
    d.setColor(st.mark); c.drawCircle(ox + 12 * s, oy + 12 * s, 1.0 * s, d)

def r_text(c, st, s, ox, oy): S.r_text(c, st, s, ox, oy)

def r_pen(c, st, s, ox, oy):
    body_pts = S.rot([(4.2, -2.1), (19, -2.1), (21.4, 0), (19, 2.1), (4.2, 2.1)], -math.pi / 4, 2, 22)
    S.solid(c, st, S.poly(body_pts, s, ox, oy), s, S.body(st, ox, oy, s, 0, 24), corner=0.5)
    nib = S.rot([(0, 0), (4.4, -2.1), (4.4, 2.1)], -math.pi / 4, 2, 22)
    S.solid(c, st.marks(), S.poly(nib, s, ox, oy), s, flat(st.mark), corner=0.3, shadow=False)

def r_no(c, st, s, ox, oy):
    rect = skia.Rect.MakeLTRB(ox + 3 * s, oy + 3 * s, ox + 21 * s, oy + 21 * s)
    o = skia.Path(); o.addOval(rect)
    k = skia.Paint(AntiAlias=True, Style=skia.Paint.kStroke_Style, StrokeWidth=(3.0 + 2 * st.ow) * s, Color=st.no_edge)
    c.drawPath(o, k); c.drawPath(S.poly([(7, 17), (17, 7)], s, ox, oy, False), k)
    k.setStrokeWidth(3.0 * s); k.setColor(st.no)
    c.drawPath(o, k); c.drawPath(S.poly([(7, 17), (17, 7)], s, ox, oy, False), k)

def r_ns(c, st, s, ox, oy): S.r_ns(c, st, s, ox, oy)
def r_we(c, st, s, ox, oy): S.r_we(c, st, s, ox, oy)
def r_nwse(c, st, s, ox, oy): S.r_nwse(c, st, s, ox, oy)
def r_nesw(c, st, s, ox, oy): S.r_nesw(c, st, s, ox, oy)

def r_all(c, st, s, ox, oy):
    S.heads(c, st, s, ox, oy, (-math.pi / 2, 0.0, math.pi / 2, math.pi), R=11.0, shaft=False, L=5.0, hw=3.6, dot=True)
    d = skia.Paint(AntiAlias=True, Color=st.mark_edge); c.drawCircle(ox + 12 * s, oy + 12 * s, 1.55 * s, d)
    d.setColor(st.mark); c.drawCircle(ox + 12 * s, oy + 12 * s, 1.0 * s, d)

def r_up(c, st, s, ox, oy): S.r_up(c, st, s, ox, oy)
def r_hand(c, st, s, ox, oy): S.hand(c, st, s, ox, oy)

def badge_pin(c, st, s, ox, oy, cx, cy):
    p = skia.Path(); p.addCircle(ox + cx * s, oy + (cy - 1.6) * s, 3.4 * s)
    t = S.poly([(cx - 2.6, cy - 0.4), (cx, cy + 4.2), (cx + 2.6, cy - 0.4)], s, ox, oy)
    S.solid(c, st.marks(), skia.Op(p, t, skia.PathOp.kUnion_PathOp), s, flat(st.mark), corner=0, shadow=False)
    d = skia.Paint(AntiAlias=True, Color=st.mark_edge); c.drawCircle(ox + cx * s, oy + (cy - 1.6) * s, 1.25 * s, d)

def badge_person(c, st, s, ox, oy, cx, cy):
    p = skia.Path(); p.addCircle(ox + cx * s, oy + (cy - 2.4) * s, 2.1 * s)
    p.addRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(ox + (cx - 3.6) * s, oy + (cy + 0.2) * s, 7.2 * s, 4.6 * s), 3 * s, 3 * s))
    S.solid(c, st.marks(), p, s, flat(st.mark), corner=0, shadow=False)

def r_pin(c, st, s, ox, oy): S.hand(c, st, s, ox, oy); badge_pin(c, st, s, ox, oy, 24.5, 22.5)
def r_person(c, st, s, ox, oy): S.hand(c, st, s, ox, oy); badge_person(c, st, s, ox, oy, 24.5, 22.5)

FNS = {'arrow': r_arrow, 'help': r_help, 'working': r_working, 'busy': r_busy, 'precision': r_cross, 'text': r_text,
       'pen': r_pen, 'unavailable': r_no, 'ns': r_ns, 'we': r_we, 'nwse': r_nwse, 'nesw': r_nesw, 'move': r_all,
       'up': r_up, 'link': r_hand, 'pin': r_pin, 'person': r_person}
# порядок, названия и точки клика - как у scheme.ROLES (строка схемы Windows, та же геометрия)
ROLES = [(title, key, FNS[key], hs) for title, key, _, hs in S.ROLES]
