# Сборка схем курсоров MechtaFork: .cur (6 размеров), .ani (Занят, Фоновый режим), install.inf, превью.
# Запуск: uv run --no-project --with skia-python --with numpy --with "pillow>=11.3" python -I src/build.py <папка вывода>
import os, sys, struct, zipfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import skia, numpy as np
from scheme import ROLES, Style
import mousex
import mode2

VERSION = '1.3.0'   # и в README (значок и раздел «Версия»)
NEXT_VERSION = '1.4.0'   # Mode 2.0 (06.12) - не выпущено; при выпуске VERSION = NEXT_VERSION

BRAND, STEAM_NICK = 'MechtaFork', 'MechtaFork'   # 05.12: дев-имя и игровой ник (Мастерская Steam)

SIZES = [256, 128, 96, 64, 48, 32]
PAD = 1.6            # запас под обводку слева/сверху (в единицах 32-px сетки)
FRAMES, RATE = 30, 2  # .ani: 30 кадров по 2/60 с = оборот за 1 с
ANI_FRAME_MAX = 65000  # байт на кадр .ani - с запасом до предела Windows (~70 КБ)

ARROWISH = {'arrow', 'help', 'working', 'link', 'pin', 'person'}   # растут от левого верхнего угла (place, fit)

# Выравнивание по виду (Алексей 28.11 ночь: «всё равно разных размеров, сравни все»): у каждой роли ОДИН размер во всех
# 21 схеме - наибольшая сторона рамки плотной части (альфа > 128, без мягкой тени и свечения) на холсте 128.
# Масштаб подбирается сборкой; роли «стрелка + значок» берут масштаб основной стрелки своей схемы - стрелка в них та же.
TARGET = {'arrow': 113, 'busy': 104, 'precision': 104, 'text': 86, 'pen': 88, 'unavailable': 96, 'ns': 106, 'we': 106,
          'nwse': 80, 'nesw': 80, 'move': 106, 'up': 104, 'link': 104}
# text 102 -> 86: Алексей 28.11 ночь «курсор у текста будто слишком высокий»
WITH_ARROW = {'help', 'working', 'pin', 'person'}   # + 'link' у брендовых (стрелка с плашкой </>, у базовых - рука)
CORE = 128
# Алексей 28.11 ночь: «с обводкой больше тех, которые без неё» - при одной рамке толстый контур с обводкой выглядит крупнее
# тонких линий (Neon, Thin, Glass). Поправка по «краске»: масштаб x (медиана площади роли по 21 схеме / площадь) ^ INK_GAMMA,
# в пределах INK_CLAMP. Площадь - пиксели альфы > INK_ALPHA на холсте 128 при размере TARGET.
INK_GAMMA, INK_CLAMP = 0.2, (0.9, 1.15)
INK_ALPHA = 100   # порог краски ниже CORE: прозрачное тело Gradient Clear Dark (альфа 115) - это краска, иначе его раздувало

# Размер меряется по тому, что ВИДНО на тёмном фоне (28.11 ночь, проверено в превью Mouse X и согласовано с Алексеем):
# тёмная обводка брендовых на его тёмном столе и в тёмном Mouse X пропадает, белая кайма наклейки, белая обводка
# базовых и светлый бок объёма видны - по непрозрачному силуэту они выходили крупнее. Видимый пиксель - светлее
# фона DARK_BG хотя бы на VISIBLE_DL (яркость 0-255 после наложения на фон).
DARK_BG, VISIBLE_DL = (40, 40, 48), 30

def visible(a):
    """Маска пикселей, заметных на тёмном фоне (a - BGRA без премножения)."""
    al = a[:, :, 3:4].astype(np.float32) / 255.0
    bg = np.array(DARK_BG[::-1], np.float32)          # BGR
    c = a[:, :, :3].astype(np.float32) * al + bg * (1 - al)
    lum = 0.0722 * c[:, :, 0] + 0.7152 * c[:, :, 1] + 0.2126 * c[:, :, 2]
    return lum - (0.0722 * bg[0] + 0.7152 * bg[1] + 0.2126 * bg[2]) > VISIBLE_DL

def core_size(a, diag=False):
    """Наибольшая сторона рамки видимой на тёмном фоне части рисунка, px; diag - диагональ рамки (стрелка: косой Chevron
    при той же стороне рамки выглядел крупнее обычной стрелки)."""
    ys, xs = np.where(visible(a))
    if not len(xs): return 0
    w, h = xs.max() - xs.min() + 1, ys.max() - ys.min() + 1
    return float(np.hypot(w, h)) if diag else max(w, h)

def norm_k(fn, st, key, hs, target, pixel=False):
    """(масштаб, площадь краски): плотная часть роли на холсте 128 имеет размер target."""
    k, ink = 1.0, 0
    for _ in range(6):
        org, _ = place(key, hs, k, 4.0)
        a = render_free(fn, st, k, org)
        m, ink = core_size(a, diag=(key == 'arrow')), int(visible(a).sum())
        if not m: break
        nk = k * target / m
        if abs(nk - k) < 0.002: break
        k = nk
    return k, ink

def render_free(fn, st, k, org, margin=16):
    """Как render(..., 128), но на холсте вдвое шире (поля margin единиц со всех сторон): замер не упирается в край.
    Тест 28.11 ночь: перо светлых схем при крупном масштабе уходило за край 128, замер видел обрубок и раздувал
    масштаб до 2,7 - курсор обрезало на 256."""
    s, n = 4.0, int(128 + 2 * margin * 4)
    surf = skia.Surface(skia.ImageInfo.Make(n, n, skia.kBGRA_8888_ColorType, skia.kPremul_AlphaType))
    c = surf.getCanvas(); c.clear(skia.ColorTRANSPARENT)
    fn(c, st, s * k, (org[0] + margin) * s, (org[1] + margin) * s)
    return surf.makeImageSnapshot().toarray(colorType=skia.kBGRA_8888_ColorType, alphaType=skia.kUnpremul_AlphaType)

def ink_factor(ink, ref):
    """Поправка масштаба по площади краски (см. INK_GAMMA)."""
    if not ink or not ref: return 1.0
    return float(min(INK_CLAMP[1], max(INK_CLAMP[0], (ref / ink) ** INK_GAMMA)))

def scheme_k(brand, dark, alpha, roles=None, pixel=False, brand_family=False):
    """{роль: (масштаб под TARGET, площадь краски)} - роли со своим размером (без «стрелка + значок»)."""
    roles = roles or ROLES; st = Style(dark, brand, 1.0)   # прозрачные меряются непрозрачным двойником (см. build_scheme)
    return {key: norm_k(fn, st, key, hs, TARGET[key], pixel) for _, key, fn, hs in roles
            if not (key in WITH_ARROW or (brand_family and key == 'link'))}

def clipped(a, lim=100):
    """Видимый пиксель на рамке холста - курсор обрезан краем."""
    al = a[:, :, 3]
    return max(al[0].max(), al[-1].max(), al[:, 0].max(), al[:, -1].max()) > lim

def fit(fn, st, key, hs, k, pixel=False, **kw):
    """Подбор места и масштаба без обрезки (28.11): стрелочным растёт отступ от угла, остальным чуть падает масштаб."""
    pad = PAD
    for _ in range(60):
        org, hot = place(key, hs, k, pad)
        sides = set()
        for n in (32, 128, 256):
            al = render(fn, st, n, pixel=pixel, k=k, origin=org, **kw)[:, :, 3]
            if al[0].max() > 100 or al[:, 0].max() > 100: sides.add('lt')       # сверху/слева
            if al[-1].max() > 100 or al[:, -1].max() > 100: sides.add('rb')     # снизу/справа
        if not sides: return k, org, hot
        # у стрелочных упор сверху/слева лечится отступом от угла, остальное - чуть меньшим масштабом
        if 'lt' in sides and (key in ARROWISH or key in ('pen', 'up')) and pad < 4.0: pad += 0.2
        else: k -= 0.02
        if k < 0.85: break
    return k, org, hot

def place(key, hs, k, pad=PAD):
    """Где на холсте 32x32 стоит роль: (начало рисунка, точка клика) в единицах сетки.
    Стрелочные и перо - от левого верхнего угла (запас PAD); центральные - точкой клика в центр холста,
    стрелка вверх - по центру по горизонтали. Иначе крупные значки упирались в край (28.11: 295 обрезанных)."""
    if key in ARROWISH or key == 'pen':
        o = (pad, pad)
    elif key == 'up':
        o = (16 - hs[0] * k, pad)
    else:
        o = (16 - hs[0] * k, 16 - hs[1] * k)
    return o, (o[0] + hs[0] * k, o[1] + hs[1] * k)

def render(fn, st, n, pixel=False, k=1.0, origin=(PAD, PAD), **kw):
    if pixel and n > 32:  # стиль «Пиксели»: рисуем 32x32 без сглаживания и увеличиваем ступеньками
        # шаг ступеньки целый: от 32, а 48 (на 32 нацело не делится) - от 24 с шагом 2. Было 48 // 32 = 1 и срез [:48] -
        # в 1.1.0 размер 48 у Brand Pixel лежал картинкой 32x32 (Windows открывала, законы не видели; найдено 29.11)
        step = n // 32 if n % 32 == 0 else max(d for d in range(1, n // 24 + 1) if n % d == 0)
        small = render(fn, st, n // step, k=k, origin=origin, **kw)
        return np.ascontiguousarray(small.repeat(step, axis=0).repeat(step, axis=1))
    s = n / 32.0
    surf = skia.Surface(skia.ImageInfo.Make(n, n, skia.kBGRA_8888_ColorType, skia.kPremul_AlphaType))
    c = surf.getCanvas(); c.clear(skia.ColorTRANSPARENT)
    fn(c, st, s * k, origin[0] * s, origin[1] * s, **kw)
    img = surf.makeImageSnapshot()
    return img.toarray(colorType=skia.kBGRA_8888_ColorType, alphaType=skia.kUnpremul_AlphaType)

def bmp_entry(a):
    n = a.shape[0]
    hdr = struct.pack('<IiiHHIIiiII', 40, n, n * 2, 1, 32, 0, n * n * 4, 0, 0, 0, 0)
    xor = a[::-1].tobytes()                      # снизу вверх, BGRA без премножения
    row = ((n + 31) // 32) * 4
    andm = bytes(row * n)                        # прозрачность задаёт альфа
    return hdr + xor + andm

def png_entry(a):
    img = skia.Image.fromarray(a, colorType=skia.kBGRA_8888_ColorType, alphaType=skia.kUnpremul_AlphaType)
    return bytes(img.encodeToData(skia.kPNG, 100))

PNG_FROM = 64   # размеры от 64 px - PNG внутри .cur: без этого кадр .ani > ~70 КБ, и Windows его не открывает (проверено 28.11)

def cur_bytes(images, hot):
    """images: [(n, ndarray)]; hot - точка клика в единицах 32-сетки на холсте (после place)."""
    head = struct.pack('<HHH', 0, 2, len(images))
    entries, blobs, off = b'', b'', 6 + 16 * len(images)
    for n, a in images:
        data = png_entry(a) if n >= PNG_FROM else bmp_entry(a); s = n / 32.0
        hx, hy = min(n - 1, round(hot[0] * s)), min(n - 1, round(hot[1] * s))
        entries += struct.pack('<BBBBHHII', n % 256, n % 256, 0, 0, hx, hy, len(data), off)
        blobs += data; off += len(data)
    return head + entries + blobs

def ani_bytes(frames_cur):
    anih = struct.pack('<9I', 36, len(frames_cur), len(frames_cur), 0, 0, 0, 0, RATE, 1)
    def chunk(tag, data):
        pad = b'\0' if len(data) % 2 else b''
        return tag + struct.pack('<I', len(data)) + data + pad
    fram = b'fram' + b''.join(chunk(b'icon', f) for f in frames_cur)
    body = b'ACON' + chunk(b'anih', anih) + chunk(b'LIST', fram)
    return b'RIFF' + struct.pack('<I', len(body)) + body

FILES = {'arrow': 'Pointer.cur', 'help': 'Help.cur', 'working': 'Working.ani', 'busy': 'Busy.ani',
         'precision': 'Precision.cur', 'text': 'Text.cur', 'pen': 'Handwriting.cur', 'unavailable': 'Unavailable.cur',
         'ns': 'Vertical.cur', 'we': 'Horizontal.cur', 'nwse': 'Diagonal1.cur', 'nesw': 'Diagonal2.cur',
         'move': 'Move.cur', 'up': 'Alternate.cur', 'link': 'Link.cur', 'pin': 'Location.cur', 'person': 'Person.cur'}

INF = r'''; {name} - схема курсоров MechtaFork. Правый щелчок -> «Установить» (в Windows 11: «Показать дополнительные параметры»),
; затем Параметры -> Bluetooth и устройства -> Мышь -> Дополнительные параметры мыши -> Указатели -> Схема: «{name}».
[Version]
signature="$CHICAGO$"

[DefaultInstall]
CopyFiles = Scheme.Cur
AddReg    = Scheme.Reg

[DestinationDirs]
Scheme.Cur = 10,"%CUR_DIR%"

[Scheme.Reg]
HKCU,"Control Panel\Cursors\Schemes","%SCHEME_NAME%",,"{paths}"

[Scheme.Cur]
{files}

[Strings]
CUR_DIR     = "Cursors\{name}"
SCHEME_NAME = "{name}"
'''

def inf_text(name, order):
    """Текст install.inf схемы (CRLF): файлы и строка реестра - в порядке ролей order (= строка схемы Windows)."""
    BS, NL, CRLF = chr(92), chr(10), chr(13) + chr(10)
    paths = ','.join('%10%' + BS + '%CUR_DIR%' + BS + FILES[k] for k in order)
    files = NL.join(FILES[k] for k in order)
    return INF.format(name=name, paths=paths, files=files).replace(NL, CRLF)

SCHEMES = [  # (перелив, тёмная, прозрачность тела, имя) - итог Алексея 28.11
    (False, True, 1.0, 'MechtaFork Classic Dark'), (False, False, 1.0, 'MechtaFork Classic Light'),
    (True, True, 1.0, 'MechtaFork Gradient Dark'), (True, False, 1.0, 'MechtaFork Gradient Light'),
    (False, False, 0.75, 'MechtaFork Clear Light'), (True, True, 0.45, 'MechtaFork Gradient Clear Dark')]
# Алексей 29.11 (1.1.0): три классические схемы ещё и без «A» в кольце «Занят» - пустое кольцо, остальное как у пары.
# Отдельным списком: в медиану площади краски (ink_ref) не входят, размеры - как у пары с «A» (замер по st_m с «A»).
PLAIN = [(False, True, 1.0, 'MechtaFork Classic Dark Plain'), (False, False, 1.0, 'MechtaFork Classic Light Plain'),
         (False, False, 0.75, 'MechtaFork Clear Light Plain')]
# Алексей 06.12: «курсоров не хватает в стиле 2.0» - схемы Mode 2.0 (src/mode2.py): (палитра mode2.LOOKS, прозрачность, имя).
# Как PLAIN - в медиану краски не входят, поэтому 24 прежние схемы собираются побайтно как в 1.3.0 (закон test_mode2).
# Варианты и отвергнутое - preview/mode2-variants-*.png.
MODE2 = [('Dark', 1.0, 'MechtaFork Mode 2.0 Dark'), ('Light', 1.0, 'MechtaFork Mode 2.0 Light'),
         ('Amber', 1.0, 'MechtaFork Mode 2.0 Amber'), ('Ember', 1.0, 'MechtaFork Mode 2.0 Ember'),
         ('Rose', 1.0, 'MechtaFork Mode 2.0 Rose')]

HOWTO = """{name} {ver} - MechtaFork Cursors (CC BY 4.0, https://github.com/MechtaFork/Cursors)

RU. Установка: правый щелчок по install.inf -> «Установить» (Windows 11: сначала «Показать дополнительные параметры»).
Затем: Параметры -> Bluetooth и устройства -> Мышь -> Дополнительные параметры мыши -> Указатели -> Схема «{name}» -> ОК.
Удаление: выбрать другую схему и «Удалить»; папку C:/Windows/Cursors/{name} можно удалить.

EN. Install: right-click install.inf -> Install (Windows 11: "Show more options" first).
Then: Settings -> Bluetooth & devices -> Mouse -> Additional mouse settings -> Pointers -> Scheme "{name}" -> OK.
Uninstall: pick another scheme and press Delete; the folder C:/Windows/Cursors/{name} can be removed.
"""

def build_scheme(out, brand, dark, alpha, name, sizes=None, roles=None, pixel=False, brand_family=False, ink_ref=None,
                 kmap=None, ring_a=True, look=None, ver=None):
    """kmap - готовые {роль: (масштаб, площадь)}: брендовые стили берут масштаб «Сплошного» (см. main).
    look - палитра Mode 2.0 (mode2.LOOKS): стиль mode2.Style2 и роли mode2.ROLES; ver - версия в README.txt."""
    sizes = sizes or SIZES
    make = (lambda a: mode2.Style2(look, a)) if look else (lambda a: Style(dark, brand, a))
    roles = roles or (mode2.ROLES if look else ROLES)
    st = make(alpha); st.ring_A = ring_a
    # замер - непрозрачным двойником с «A» в кольце: прозрачные и Plain одного размера со своей парой
    st_m = make(1.0) if alpha < 1.0 or not ring_a else st
    d = os.path.join(out, name); os.makedirs(d, exist_ok=True)
    mx = []
    k_arrow, sizes_k = 1.0, {}
    for title, key, fn, hs in roles:
        inherit = key in WITH_ARROW or (brand_family and key == 'link')
        if inherit: k0 = k_arrow
        else:
            # Алексей 28.11 ночь: «у прозрачных вопросики слишком близко и слишком большие» - полупрозрачное тело почти не
            # видно на тёмном фоне, замер раздувал стрелку (и «?» вместе с ней). Прозрачные меряются непрозрачным двойником:
            # Clear Light = Classic Light, Gradient Clear Dark = Gradient Dark - размеры у пары одинаковые.
            k0, ink = kmap[key] if kmap else norm_k(fn, st_m, key, hs, TARGET[key], pixel)
            k0 *= ink_factor(ink, (ink_ref or {}).get(key))
        k, org, hot = fit(fn, st, key, hs, k0, pixel)
        if key == 'arrow': k_arrow = k
        sizes_k[key] = (k0, k)
        if key in ('busy', 'working'):
            arrs = [{n: render(fn, st, n, pixel=pixel, k=k, origin=org, phase=360.0 * i / FRAMES) for n in sizes}
                    for i in range(FRAMES)]
            ani_sizes = list(sizes)
            while True:  # кадр .ani больше ~70 КБ Windows не открывает (28.11): убираем крупные размеры, пока не влезет
                frames = [cur_bytes([(n, fr[n]) for n in ani_sizes], hot) for fr in arrs]
                if max(map(len, frames)) <= ANI_FRAME_MAX or len(ani_sizes) == 1: break
                ani_sizes = ani_sizes[1:]
            data = ani_bytes(frames)
            mxdata, kind = mousex.avif([fr[128] for fr in arrs], int(1000 * RATE / 60)), 5
        else:
            imgs = {n: render(fn, st, n, pixel=pixel, k=k, origin=org) for n in sizes}
            data = cur_bytes([(n, imgs[n]) for n in sizes], hot)
            mxdata, kind = mousex.png(imgs[128]), 1
        with open(os.path.join(d, FILES[key]), 'wb') as f: f.write(data)
        if key in mousex.ROLE:
            mx.append((mousex.ROLE[key], mxdata, kind, hot[0] / 32.0, hot[1] / 32.0))
    order = [k for _, k, _, _ in roles]   # порядок ролей = порядок строки схемы Windows
    NL, CRLF = chr(10), chr(13) + chr(10)
    with open(os.path.join(d, 'install.inf'), 'w', encoding='utf-16', newline='') as f:
        f.write(inf_text(name, order))
    with open(os.path.join(d, 'README.txt'), 'w', encoding='utf-8-sig', newline='') as f:
        f.write(HOWTO.format(name=name, ver=ver or VERSION).replace(NL, CRLF))
    mxd = os.path.join(out, 'MouseX', name); os.makedirs(mxd, exist_ok=True)
    with open(os.path.join(mxd, 'skin.curskin'), 'wb') as f: f.write(mousex.curskin(name, mx))
    # Мастерская Steam - под игровым ником (Алексей 04.12: «в стиме мой игровой ник, в других местах Мечта»); в zip не входит
    sname = name.replace(BRAND, STEAM_NICK); sd = os.path.join(out, 'MouseX-steam', sname); os.makedirs(sd, exist_ok=True)
    with open(os.path.join(sd, 'skin.curskin'), 'wb') as f: f.write(mousex.curskin(sname, mx))
    shrunk = {k: v for k, v in sizes_k.items() if v[1] < v[0] - 1e-6}
    if shrunk: print('  уменьшено из-за края:', {k: (round(a, 3), round(b, 3)) for k, (a, b) in shrunk.items()})
    return d

def pack(out, names, tag='', ver=None):
    z = os.path.join(out, f'MechtaFork-Cursors{tag}-{ver or VERSION}.zip')
    with zipfile.ZipFile(z, 'w', zipfile.ZIP_DEFLATED) as zf:
        for name in names:
            for fn in sorted(os.listdir(os.path.join(out, name))):
                zf.write(os.path.join(out, name, fn), f'{name}/{fn}')
            mx = os.path.join(out, 'MouseX', name, 'skin.curskin')   # скин Mouse X рядом (README: Documents/MouseX)
            if os.path.exists(mx): zf.write(mx, f'MouseX/{name}.curskin')
    return z

def scheme_ks():
    """{роль: (масштаб, площадь)} всех 21 схемы 1.x (6 базовых + 15 брендовых) - из них медиана краски ink_ref."""
    import brand_scheme as BR
    # Каждая схема меряется сама по своему силуэту. Общий скелет «Сплошного» (kmap) пробовали 28.11 ночь - объём и кайма
    # ложились сверху, и Алексей увидел «Volume и обводка крупнее».
    ks = [scheme_k(b, d, al) for b, d, al, _ in SCHEMES]
    for name, style, pal in BR.SCHEMES:
        BR.apply(style, pal)
        ks.append(scheme_k(True, True, 1.0, BR.ROLES, style == 'Pixel', True))
    return ks

def ink_reference(ks):
    import statistics
    return {k: statistics.median(i[k][1] for i in ks if k in i) for k in TARGET}

def build_mode2(out, ink_ref, looks=None):
    """Схемы Mode 2.0 (MODE2, или только палитры looks): размеры - по той же медиане краски 1.x, версия NEXT_VERSION."""
    dirs = []
    for look, alpha, name in MODE2:
        if looks and look not in looks: continue
        dirs.append(build_scheme(out, False, mode2.LOOKS[look]['dark'], alpha, name, ink_ref=ink_ref, look=look,
                                 ver=NEXT_VERSION))
    return dirs

def main(out, only=None):
    import brand_scheme as BR
    ink_ref = ink_reference(scheme_ks())
    if only in (None, 'base'):
        for (brand, dark, alpha, name), ring_a in [(s, True) for s in SCHEMES] + [(s, False) for s in PLAIN]:
            d = build_scheme(out, brand, dark, alpha, name, ink_ref=ink_ref, ring_a=ring_a)
            print(name, len(os.listdir(d)), 'files')
        print(pack(out, [n for *_, n in SCHEMES + PLAIN]))
    if only in (None, 'brand'):
        for name, style, pal in BR.SCHEMES:
            BR.apply(style, pal)
            d = build_scheme(out, True, True, 1.0, name, roles=BR.ROLES, pixel=(style == 'Pixel'), brand_family=True,
                             ink_ref=ink_ref)
            print(name, len(os.listdir(d)), 'files')
        print(pack(out, [n for n, _, _ in BR.SCHEMES], '-Brand'))
    if only in (None, 'mode2'):
        for d in build_mode2(out, ink_ref):
            print(os.path.basename(d), len(os.listdir(d)), 'files')
        print(pack(out, [n for *_, n in MODE2], '-Mode2', NEXT_VERSION))

if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else None)
