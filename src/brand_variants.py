# Варианты брендовой схемы <A/>: палитры и тип линии (сплошная / контур-неон). Лист для выбора.
import sys, os, skia
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import brand as B

PALETTES = [
    ('Логотип', (0xff, 0x5f, 0xa8), (0x8b, 0x5c, 0xf6), (0x4f, 0xc8, 0xf5)),
    ('Бирюза', (0x2d, 0xe0, 0xc5), (0x1f, 0xa8, 0xc9), (0x3b, 0x6e, 0xf0)),
    ('Розовый -> мята', (0xff, 0x6f, 0xb5), (0xc9, 0x8b, 0xf0), (0x7c, 0xf0, 0xc8)),
    ('Закат', (0xff, 0x5f, 0xa8), (0xff, 0x9a, 0x5c), (0xf7, 0xe0, 0x8a)),
    ('Лёд', (0xe6, 0xf0, 0xff), (0x9f, 0xc8, 0xff), (0x5a, 0x8c, 0xff)),
    ('Кислота', (0xb8, 0xff, 0x3c), (0x3c, 0xff, 0xa8), (0x3c, 0xd8, 0xff)),
]
ROLES = [r for r in B.ROLES if r[0] in ('Обычный', 'Ссылка', 'Занят', 'Текст', 'Недоступно', 'Переместить', 'Размер')]

def sheet(out, outline):
    CW, RH = 120, 120
    W, H = 150 + len(ROLES) * CW, len(PALETTES) * RH + 10
    surf = skia.Surface(W, H); c = surf.getCanvas(); c.clear(skia.ColorSetRGB(0x16, 0x15, 0x1b))
    font = skia.Font(skia.Typeface('Segoe UI'), 14); tp = skia.Paint(AntiAlias=True, Color=skia.ColorSetRGB(0xe6, 0xe6, 0xe6))
    for r, (name, a, b, cc) in enumerate(PALETTES):
        B.PINK, B.VIOLET, B.CYAN = a, b, cc
        if outline:  # «контур-неон»: тёмная середина, цвет только на кромке и свечение
            B.INK = skia.ColorSetRGB(0x0d, 0x0c, 0x12)
        y0 = 5 + r * RH
        c.drawString(name, 10, y0 + RH / 2, font, tp)
        for i, (title, fn) in enumerate(ROLES):
            x0 = 140 + i * CW
            bgp = skia.Paint(Color=skia.ColorSetRGB(0x24, 0x23, 0x2b) if (i + r) % 2 else skia.ColorSetRGB(0x2b, 0x2a, 0x33))
            c.drawRect(skia.Rect.MakeXYWH(x0, y0, CW - 4, RH - 4), bgp)
            fn(c, 3.2, x0 + 10, y0 + 8)
            fn(c, 1.0, x0 + 86, y0 + 78)
    surf.makeImageSnapshot().save(out, skia.kPNG)

if __name__ == '__main__':
    os.makedirs(sys.argv[1], exist_ok=True)
    sheet(os.path.join(sys.argv[1], 'brand_palettes.png'), False)
    print('ok')
