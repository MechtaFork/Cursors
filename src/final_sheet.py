# Итоговый лист: все схемы, которые остаются (28.11). Каждая - строкой из 17 курсоров на фоне Windows 11.
import sys, os, skia
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import scheme as S
import transparent_variants as T

SCHEMES = [('Classic Dark', False, True, 1.0), ('Classic Light', False, False, 1.0),
           ('Gradient Dark', True, True, 1.0), ('Gradient Light', True, False, 1.0),
           ('Clear Light (тело 75 %)', False, False, 0.75), ('Gradient Clear Dark (тело 45 %)', True, True, 0.45)]
out = sys.argv[1]; os.makedirs(out, exist_ok=True)
CW, RH = 96, 120
W, H = 250 + len(S.ROLES) * CW, len(SCHEMES) * RH + 10
surf = skia.Surface(W, H); c = surf.getCanvas(); c.clear(skia.ColorSetRGB(0x1c, 0x1b, 0x22))
font = skia.Font(skia.Typeface('Segoe UI'), 14); tp = skia.Paint(AntiAlias=True, Color=skia.ColorSetRGB(0xe6, 0xe6, 0xe6))
for r, (name, brand, dark, a) in enumerate(SCHEMES):
    y0 = 5 + r * RH
    c.drawString(name, 10, y0 + RH / 2, font, tp)
    if a < 1.0: T.bg_photo(c, 240, y0, W - 245, RH - 4)
    else:
        bg = skia.Paint(); bg.setShader(skia.GradientShader.MakeLinear([skia.Point(240, y0), skia.Point(W, y0 + RH)],
            [S.rgb((0x1a, 0x24, 0x4a)), S.rgb((0x37, 0x52, 0x9a))] if dark else [S.rgb((0x5a, 0x7b, 0xd7)), S.rgb((0xc8, 0xd8, 0xf5))]))
        c.drawRect(skia.Rect.MakeXYWH(240, y0, W - 245, RH - 4), bg)
    st = S.Style(dark, brand, a)
    for i, (title, key, fn, hs) in enumerate(S.ROLES):
        x0 = 246 + i * CW
        fn(c, st, 2.0, x0, y0 + 8)        # 64 px
        fn(c, st, 1.0, x0 + 22, y0 + 72)  # 32 px
surf.makeImageSnapshot().save(os.path.join(out, 'FINAL-all-schemes.png'), skia.kPNG)
print('ok')
