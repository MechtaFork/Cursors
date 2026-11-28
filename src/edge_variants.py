# Обводка тёмной Classic: толщина и яркость (Алексей 28.11: «уменьшить толщину белой обводки или не такой яркой»).
import sys, os, skia
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import scheme as S

VARS = [('1. Сейчас: 1,25 белая', 1.25, (255, 255, 255)), ('2. Тоньше: 1,0 белая', 1.0, (255, 255, 255)),
        ('3. Тоньше: 0,85 белая', 0.85, (255, 255, 255)), ('4. Мягче: 1,25 светло-серая', 1.25, (0xd2, 0xd3, 0xda)),
        ('5. Тоньше и мягче: 1,0 серая', 1.0, (0xd8, 0xd9, 0xe0)), ('6. 0,85 серая', 0.85, (0xc8, 0xc9, 0xd2))]
ROLES = [r for r in S.ROLES if r[1] in ('arrow', 'busy', 'text', 'link', 'we', 'move', 'unavailable')]

out = sys.argv[1]; os.makedirs(out, exist_ok=True)
CW, RH = 150, 120
W, H = 230 + len(ROLES) * CW, len(VARS) * RH * 2 + 10
surf = skia.Surface(W, H); c = surf.getCanvas(); c.clear(skia.ColorSetRGB(0x1c, 0x1b, 0x22))
font = skia.Font(skia.Typeface('Segoe UI'), 14); tp = skia.Paint(AntiAlias=True, Color=skia.ColorSetRGB(0xe6, 0xe6, 0xe6))
for r, (name, ow, col) in enumerate(VARS):
    for b, bgc in enumerate(((0x1a, 0x24, 0x4a, 0x37, 0x52, 0x9a), (0xf3, 0xf3, 0xf5, 0xdd, 0xe2, 0xec))):
        y0 = 5 + (r * 2 + b) * RH
        if b == 0: c.drawString(name, 10, y0 + RH, font, tp)
        bg = skia.Paint(); bg.setShader(skia.GradientShader.MakeLinear([skia.Point(220, y0), skia.Point(W, y0 + RH)],
            [S.rgb(bgc[:3]), S.rgb(bgc[3:])]))
        c.drawRect(skia.Rect.MakeXYWH(220, y0, W - 225, RH - 2), bg)
        st = S.Style(True, False); st.ow = ow; st.edge = S.rgb(col)
        for i, (title, key, fn, hs) in enumerate(ROLES):
            x0 = 230 + i * CW
            fn(c, st, 3.0, x0, y0 + 10)
            fn(c, st, 1.0, x0 + 90, y0 + 14)
            fn(c, st, 1.5, x0 + 86, y0 + 56)
surf.makeImageSnapshot().save(os.path.join(out, 'edge_variants.png'), skia.kPNG)
print('ok')
