# Брендовые схемы </> полными (17 ролей): 10 стилей в палитре логотипа + 5 палитр в сплошном стиле (Алексей 28.11: «2 надо»).
import os, sys, math, skia
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import brand as B
import brand_styles as BS
import brand_styles2 as BS2

LOGO = ((0xff, 0x5f, 0xa8), (0x8b, 0x5c, 0xf6), (0x4f, 0xc8, 0xf5))
PALETTES = {'Turquoise': ((0x2d, 0xe0, 0xc5), (0x1f, 0xa8, 0xc9), (0x3b, 0x6e, 0xf0)),
            'Pink Mint': ((0xff, 0x6f, 0xb5), (0xc9, 0x8b, 0xf0), (0x7c, 0xf0, 0xc8)),
            'Sunset': ((0xff, 0x5f, 0xa8), (0xff, 0x9a, 0x5c), (0xf7, 0xe0, 0x8a)),
            'Ice': ((0xe6, 0xf0, 0xff), (0x9f, 0xc8, 0xff), (0x5a, 0x8c, 0xff)),
            'Acid': ((0xb8, 0xff, 0x3c), (0x3c, 0xff, 0xa8), (0x3c, 0xd8, 0xff))}
STYLES = {'Solid': (BS._solid_glyph, BS._solid_arrow), 'Neon': (BS.neon_glyph, BS.neon_arrow),
          'Glass': (BS.glass_glyph, BS.glass_arrow), 'Flat': (BS.flat_glyph, BS.flat_arrow),
          'Chevron': (BS._solid_glyph, BS.chevron_arrow), 'Volume': (BS2.extrude_glyph, BS2.extrude_arrow),
          'Sticker': (BS2.sticker_glyph, BS2.sticker_arrow), 'Thin': (BS2.thin_glyph, BS2.thin_arrow),
          'Double': (BS2.double_glyph, BS2.double_arrow), 'Pixel': (BS._solid_glyph, BS._solid_arrow)}

# 15 схем: (имя, стиль, палитра)
SCHEMES = [(f'MechtaFork Brand {st}', st, LOGO) for st in STYLES] + \
          [(f'MechtaFork Brand {p}', 'Solid', PALETTES[p]) for p in PALETTES]

INK0 = B.INK
def apply(style, pal):
    """Глобальное состояние brand.py под схему (функции ролей берут стиль и палитру оттуда)."""
    B.glyph, B.arrow = STYLES[style]
    B.PINK, B.VIOLET, B.CYAN = pal
    B.INK = INK0

# ---- роли, которых не было на листах ----
def rotated(fn, ang, cx=11, cy=11):
    def f(c, s, ox, oy):
        c.save(); c.rotate(ang, ox + cx * s, oy + cy * s); fn(c, s, ox, oy); c.restore()
    return f

def role_pen(c, s, ox, oy):
    B.glyph(c, B.P([(5.2, 18.8), (18.5, 5.5)], s, ox, oy), s, ox, oy)                 # косая черта логотипа
    B.glyph(c, B.P([(1.6, 22.4), (4.6, 19.4)], s, ox, oy), s, ox, oy, w=1.3, o=0.9)   # кончик пера

def role_up(c, s, ox, oy):
    B.glyph(c, B.P([(5.6, 7.2), (11, 1.8), (16.4, 7.2)], s, ox, oy), s, ox, oy)        # шеврон остриём вверх
    B.glyph(c, B.P([(11, 3.2), (11, 21)], s, ox, oy), s, ox, oy, w=2.0)

def _mark_pin(c, s, cx, cy):
    p = skia.Paint(AntiAlias=True, Color=B.INK if sum(B.VIOLET) > 600 else skia.ColorWHITE)
    path = skia.Path(); path.addCircle(cx, cy - 0.9 * s, 2.0 * s)
    t = skia.Path(); t.moveTo(cx - 1.75 * s, cy - 0.2 * s); t.lineTo(cx, cy + 2.9 * s); t.lineTo(cx + 1.75 * s, cy - 0.2 * s); t.close()
    c.drawPath(skia.Op(path, t, skia.PathOp.kUnion_PathOp), p)
    h = skia.Paint(AntiAlias=True, Color=B.rgb(B.VIOLET)); c.drawCircle(cx, cy - 0.9 * s, 0.8 * s, h)

def role_pin(c, s, ox, oy):
    B.arrow(c, s, ox, oy)
    cx, cy = ox + 17.5 * s, oy + 17.5 * s
    B.badge(c, s, cx, cy, 5.0, B.rgb(B.VIOLET), lambda: _mark_pin(c, s, cx, cy))

def _mark_person(c, s, cx, cy):
    p = skia.Paint(AntiAlias=True, Color=B.INK if sum(B.CYAN) > 600 else skia.ColorWHITE)
    c.drawCircle(cx, cy - 1.5 * s, 1.5 * s, p)
    c.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(cx - 2.6 * s, cy + 0.4 * s, 5.2 * s, 2.9 * s), 1.4 * s, 1.4 * s), p)

def role_person(c, s, ox, oy):
    B.arrow(c, s, ox, oy)
    cx, cy = ox + 17.5 * s, oy + 17.5 * s
    B.badge(c, s, cx, cy, 5.0, B.rgb(B.CYAN), lambda: _mark_person(c, s, cx, cy))

def role_working(c, s, ox, oy, phase=0.0):
    B.arrow(c, s, ox, oy)
    B.role_busy(c, s * 0.5, ox + 12.5 * s, oy + 12.5 * s, phase)

def _wrap(fn, anim=False):
    if anim:
        return lambda c, st, s, ox, oy, phase=0.0: fn(c, s, ox, oy, math.radians(phase))
    return lambda c, st, s, ox, oy: fn(c, s, ox, oy)

# (название, ключ, функция, точка клика в 32-сетке) - порядок и ключи как у scheme.ROLES (строка схемы Windows)
ROLES = [('Обычный', 'arrow', _wrap(lambda c, s, ox, oy: B.arrow(c, s, ox, oy)), (0, 0)),
         ('Справка', 'help', _wrap(B.role_help), (0, 0)),
         ('Фоновый режим', 'working', _wrap(role_working, True), (0, 0)),
         ('Занят', 'busy', _wrap(B.role_busy, True), (11, 11)),
         ('Точный выбор', 'precision', _wrap(B.role_cross), (11, 11)),
         ('Текст', 'text', _wrap(B.role_text), (10, 11)),
         ('Рукописный ввод', 'pen', _wrap(role_pen), (1.6, 22.4)),
         ('Недоступно', 'unavailable', _wrap(B.role_no), (11, 11)),
         ('Верт. размер', 'ns', _wrap(rotated(B.role_resize, 90)), (11, 11)),
         ('Гориз. размер', 'we', _wrap(B.role_resize), (11, 11)),
         ('Диаг. 1', 'nwse', _wrap(rotated(B.role_resize, 45)), (11, 11)),
         ('Диаг. 2', 'nesw', _wrap(rotated(B.role_resize, -45)), (11, 11)),
         ('Перемещение', 'move', _wrap(B.role_move), (12, 12)),
         ('Альтернативный', 'up', _wrap(role_up), (11, 1.8)),
         ('Ссылка', 'link', _wrap(B.role_link), (0, 0)),
         ('Местоположение', 'pin', _wrap(role_pin), (0, 0)),
         ('Человек', 'person', _wrap(role_person), (0, 0))]
