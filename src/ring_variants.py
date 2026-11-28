# «A» в кольцах «Занят» и «Фоновый режим» схемы Classic (Алексей 28.11: «в кружочках тоже подправить»).
import sys, os, math, skia
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import scheme as S

def ring_only(c, st, s, ox, oy, cx=12, cy=12, r=9.0, w=3.0, phase=0):
    S.ring(c, st, s, ox, oy, cx, cy, r, w, phase, 250)

def lam(c, st, s, ox, oy, cx, cy, h, color, bar=True, wline=1.5):
    # геометрическая «A»: «Λ» и перекладина, как у стрелки-«A» и логотипа
    k = skia.Paint(AntiAlias=True, Style=skia.Paint.kStroke_Style, StrokeWidth=wline * s, StrokeCap=skia.Paint.kRound_Cap,
                   StrokeJoin=skia.Paint.kRound_Join, Color=color)
    hw = h * 0.42
    c.drawPath(S.poly([(cx - hw, cy + h / 2), (cx, cy - h / 2), (cx + hw, cy + h / 2)], s, ox, oy, False), k)
    if bar: c.drawPath(S.poly([(cx - hw * 0.52, cy + h * 0.14), (cx + hw * 0.52, cy + h * 0.14)], s, ox, oy, False), k)

def mini_arrow(c, st, s, ox, oy, cx, cy, k=0.42):
    # маленькая стрелка-«A» (та же, что курсор) в центре кольца
    k = 0.5   # стрелка 12 x 16,6 -> 6 x 8,3 внутри кольца; центр рамки стрелки (6; 8,3)
    c.save(); c.translate(ox + (cx - 6.0 * k) * s, oy + (cy - 8.3 * k) * s); c.scale(k, k)
    sst = S.Style(st.dark, False); sst.ow = st.ow * 0.8
    S.arrow(c, sst, s, 0, 0); c.restore()

def font_A(c, st, s, ox, oy):
    ring_only(c, st, s, ox, oy)
    col = skia.ColorWHITE if st.dark else S.rgb((0x14, 0x13, 0x18))
    S.mark_A(c, st, s, ox, oy, 8.75, 15.6, 9.0, col)

def v1(c, st, s, ox, oy): font_A(c, st, s, ox, oy)
def v2(c, st, s, ox, oy):
    ring_only(c, st, s, ox, oy); lam(c, st, s, ox, oy, 12, 12, 8.0, skia.ColorWHITE if st.dark else S.rgb((0x14, 0x13, 0x18)))
def v3(c, st, s, ox, oy):
    ring_only(c, st, s, ox, oy); lam(c, st, s, ox, oy, 12, 12, 8.0, st.blue)
def v4(c, st, s, ox, oy):
    ring_only(c, st, s, ox, oy); mini_arrow(c, st, s, ox, oy, 12, 12)
def v5(c, st, s, ox, oy):
    # без буквы: кольцо и «Λ» сверху вместо засечки - буква «A» из самого кольца
    ring_only(c, st, s, ox, oy)
    lam(c, st, s, ox, oy, 12, 13.2, 6.0, skia.ColorWHITE if st.dark else S.rgb((0x14, 0x13, 0x18)), bar=True, wline=1.7)
def v6(c, st, s, ox, oy):
    ring_only(c, st, s, ox, oy)   # пустое кольцо, как в оригинале

def w_cur(c, st, s, ox, oy): S.r_working(c, st, s, ox, oy)
def w_lam(c, st, s, ox, oy):
    S.arrow(c, st, s, ox, oy); S.ring(c, st, s, ox, oy, 15.5, 16.5, 4.6, 1.9, 0, 250)
    lam(c, st, s, ox, oy, 15.5, 16.5, 4.0, skia.ColorWHITE if st.dark else S.rgb((0x14, 0x13, 0x18)), wline=1.0)

VARS = [('1. Сейчас: шрифт', v1, w_cur), ('2. Геом. «A» цветом обводки', v2, w_lam), ('3. Геом. «A» синим', v3, w_lam),
        ('4. Мини-стрелка-«A»', v4, w_cur), ('5. Тонкая «A»', v5, w_lam), ('6. Пустое (оригинал)', v6, w_cur)]

if __name__ == '__main__':
    out = sys.argv[1]; os.makedirs(out, exist_ok=True)
    CW, RH = 190, 150
    W, H = len(VARS) * CW + 10, 2 * RH + 40
    surf = skia.Surface(W, H); c = surf.getCanvas(); c.clear(skia.ColorSetRGB(0x1c, 0x1b, 0x22))
    font = skia.Font(skia.Typeface('Segoe UI'), 13); tp = skia.Paint(AntiAlias=True, Color=skia.ColorSetRGB(0xe6, 0xe6, 0xe6))
    for i, (name, fb, fw) in enumerate(VARS):
        x0 = 5 + i * CW
        c.drawString(name, x0 + 4, 24, font, tp)
        for r, dark in enumerate((True, False)):
            y0 = 36 + r * RH
            bg = skia.Paint(); bg.setShader(skia.GradientShader.MakeLinear([skia.Point(x0, y0), skia.Point(x0 + CW, y0 + RH)],
                [S.rgb((0x1a, 0x24, 0x4a)), S.rgb((0x37, 0x52, 0x9a))] if dark else [S.rgb((0x5a, 0x7b, 0xd7)), S.rgb((0xb0, 0xcc, 0xf5))]))
            c.drawRect(skia.Rect.MakeXYWH(x0, y0, CW - 6, RH - 6), bg)
            st = S.Style(dark, False)
            fb(c, st, 4.6, x0 + 6, y0 + 8)              # «Занят» крупно
            fb(c, st, 1.0, x0 + 122, y0 + 10)            # 32
            fb(c, st, 1.5, x0 + 140, y0 + 40)            # 48
            fw(c, st, 1.5, x0 + 118, y0 + 92)            # «Фоновый» 48
    surf.makeImageSnapshot().save(os.path.join(out, 'ring_variants.png'), skia.kPNG)
    print('ok')
