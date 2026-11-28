# Лист всех 15 брендовых схем (17 ролей), для осмотра до сборки.
import sys, os, skia
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import brand_scheme as BR, scheme as S
import build
out = sys.argv[1]; os.makedirs(out, exist_ok=True)
CW, RH = 92, 96
W, H = 230 + len(BR.ROLES) * CW, len(BR.SCHEMES) * RH + 10
surf = skia.Surface(W, H); c = surf.getCanvas(); c.clear(skia.ColorSetRGB(0x16, 0x15, 0x1b))
font = skia.Font(skia.Typeface('Segoe UI'), 13); tp = skia.Paint(AntiAlias=True, Color=skia.ColorSetRGB(0xe6, 0xe6, 0xe6))
st = S.Style(True, True)
for r, (name, style, pal) in enumerate(BR.SCHEMES):
    BR.apply(style, pal)
    y0 = 5 + r * RH
    c.drawString(name.replace('MechtaFork ', ''), 10, y0 + RH / 2, font, tp)
    v = (0x22, 0x29)[r % 2]
    c.drawRect(skia.Rect.MakeXYWH(220, y0, W - 225, RH - 4), skia.Paint(Color=skia.ColorSetRGB(v, v, v)))
    for i, (title, key, fn, hs) in enumerate(BR.ROLES):
        a = build.render(fn, st, 64, pixel=(style == 'Pixel'))
        img = skia.Image.fromarray(a, colorType=skia.kBGRA_8888_ColorType, alphaType=skia.kUnpremul_AlphaType)
        c.drawImage(img, 226 + i * CW, y0 + 4)
        a2 = build.render(fn, st, 32, pixel=(style == 'Pixel'))
        img2 = skia.Image.fromarray(a2, colorType=skia.kBGRA_8888_ColorType, alphaType=skia.kUnpremul_AlphaType)
        c.drawImage(img2, 226 + i * CW + 58, y0 + 58)
surf.makeImageSnapshot().save(os.path.join(out, 'brand_all_15.png'), skia.kPNG)
print('ok')
