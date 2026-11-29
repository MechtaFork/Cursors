# Законы схем курсоров MechtaFork. Запуск:
#   uv run --no-project --with skia-python --with numpy --with "pillow>=11.3" --with pytest --with pytest-cov python -I -m pytest tests
# Собирают в tmp две схемы (базовую тёмную, прозрачную светлую) и одну брендовую - этого хватает, чтобы пройти все ветки
# сборки; полная сборка 21 схемы - src/build.py.
import os, sys, struct, io, ctypes
import numpy as np
import pytest

SRC = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'src')
sys.path.insert(0, SRC)
import build as Bd
import mousex
import scheme
import brand_scheme as BR
from PIL import Image

KEYS = [k for _, k, _, _ in scheme.ROLES]


@pytest.fixture(scope='session')
def built(tmp_path_factory):
    out = str(tmp_path_factory.mktemp('out'))
    names = []
    for brand, dark, alpha, name in (Bd.SCHEMES[0], Bd.SCHEMES[4]):   # Classic Dark, Clear Light
        Bd.build_scheme(out, brand, dark, alpha, name)
        names.append(name)
    name, style, pal = BR.SCHEMES[0]                                   # Brand Solid
    BR.apply(style, pal)
    Bd.build_scheme(out, True, True, 1.0, name, roles=BR.ROLES, brand_family=True)
    names.append(name)
    brand, dark, alpha, name = Bd.PLAIN[0]                             # Classic Dark Plain - без «A» в кольце
    Bd.build_scheme(out, brand, dark, alpha, name, ring_a=False)
    names.append(name)
    return out, names


def cur_entries(data):
    """Записи .cur: [(n, hx, hy, байты картинки)]."""
    _, typ, cnt = struct.unpack_from('<HHH', data, 0)
    assert typ == 2
    out = []
    for i in range(cnt):
        w, h, _, _, hx, hy, size, off = struct.unpack_from('<BBBBHHII', data, 6 + 16 * i)
        out.append((w or 256, hx, hy, data[off:off + size]))
    return out


def ani_frames(data):
    assert data[:4] == b'RIFF' and data[8:12] == b'ACON'
    frames, i = [], data.find(b'fram') + 4
    while i < len(data):
        tag, n = data[i:i + 4], struct.unpack_from('<I', data, i + 4)[0]
        if tag == b'icon': frames.append(data[i + 8:i + 8 + n])
        i += 8 + n + (n & 1)
    return frames


def entry_rgba(n, blob):
    if blob[:4] == b'\x89PNG':
        return np.array(Image.open(io.BytesIO(blob)).convert('RGBA'))
    a = np.frombuffer(blob[40:40 + n * n * 4], np.uint8).reshape(n, n, 4)[::-1]   # BMP снизу вверх, BGRA
    return a[:, :, [2, 1, 0, 3]]


# ---- закон: каждая схема - 17 файлов в порядке строки схемы Windows, install.inf их перечисляет ----
def test_scheme_has_all_roles_in_windows_order(built):
    out, names = built
    for name in names:
        files = os.listdir(os.path.join(out, name))
        assert {Bd.FILES[k] for k in KEYS} <= set(files)
        inf = open(os.path.join(out, name, 'install.inf'), encoding='utf-16').read()
        reg = [l for l in inf.splitlines() if l.startswith('HKCU')][0]
        order = [p.split(chr(92))[-1] for p in reg.split('"')[-2].split(',')]
        assert order == [Bd.FILES[k] for k in KEYS]          # Arrow, Help, AppStarting, Wait, ... Person
        assert '\r\n' in open(os.path.join(out, name, 'install.inf'), 'rb').read().decode('utf-16')   # INF - CRLF


# ---- закон: Windows открывает каждый файл на всех размерах 32-256 ----
@pytest.mark.skipif(sys.platform != 'win32', reason='LoadImageW - только Windows')
def test_windows_loads_every_file_at_every_size(built):
    from ctypes import wintypes
    u = ctypes.windll.user32
    u.LoadImageW.restype = wintypes.HANDLE
    u.LoadImageW.argtypes = [wintypes.HINSTANCE, wintypes.LPCWSTR, wintypes.UINT, ctypes.c_int, ctypes.c_int, wintypes.UINT]
    u.DestroyCursor.argtypes = [wintypes.HANDLE]
    out, names = built
    for name in names:
        for f in os.listdir(os.path.join(out, name)):
            if not f.endswith(('.cur', '.ani')): continue
            for n in (32, 48, 64, 96, 128, 256):
                h = u.LoadImageW(None, os.path.join(out, name, f), 2, n, n, 0x10)   # IMAGE_CURSOR, LR_LOADFROMFILE
                assert h, (name, f, n)
                u.DestroyCursor(h)   # без этого дескрипторы кончаются и следующие «не грузятся» (28.11)


# ---- закон: кадр .ani не больше предела (крупнее ~70 КБ Windows его не открывает) ----
def test_ani_frames_fit_windows_limit(built):
    out, names = built
    for name in names:
        for f in ('Busy.ani', 'Working.ani'):
            fr = ani_frames(open(os.path.join(out, name, f), 'rb').read())
            assert len(fr) == Bd.FRAMES
            assert max(map(len, fr)) <= 70_000   # предел Windows (28.11), не константа сборки


# ---- закон: ни один размер не обрезан краем холста; точка клика лежит на рисунке ----
def test_not_clipped_and_hotspot_on_drawing(built):
    out, names = built
    for name in names:
        for f in os.listdir(os.path.join(out, name)):
            if not f.endswith('.cur'): continue
            for n, hx, hy, blob in cur_entries(open(os.path.join(out, name, f), 'rb').read()):
                a = entry_rgba(n, blob)
                assert a.shape[:2] == (n, n)
                edge = max(a[0, :, 3].max(), a[-1, :, 3].max(), a[:, 0, 3].max(), a[:, -1, 3].max())
                assert edge <= 100, (name, f, n, 'обрезан краем')
                assert 0 <= hx < n and 0 <= hy < n
                r = max(2, n // 16)
                near = a[max(0, hy - r):hy + r + 1, max(0, hx - r):hx + r + 1, 3]
                assert near.max() > 100, (name, f, n, 'точка клика мимо рисунка')


# ---- закон: стрелка - остриём в точку клика (левый верхний угол рисунка) ----
def test_arrow_tip_is_hotspot(built):
    out, names = built
    for name in names:
        for n, hx, hy, blob in cur_entries(open(os.path.join(out, name, 'Pointer.cur'), 'rb').read()):
            ys, xs = np.where(entry_rgba(n, blob)[:, :, 3] > 128)
            assert abs(xs.min() - hx) <= max(2, n // 20) and abs(ys.min() - hy) <= max(2, n // 20), (name, n)


# ---- закон: размер роли - TARGET (видимая на тёмном фоне часть), во всех семействах одинаково ----
@pytest.mark.parametrize('key', ['arrow', 'busy', 'precision', 'text', 'pen', 'unavailable', 'ns', 'nwse', 'move', 'up', 'link'])
def test_role_size_hits_target(key):
    sizes = []
    for roles, st, fam in ((scheme.ROLES, scheme.Style(True, False), False), (BR.ROLES, scheme.Style(True, True), True)):
        if fam: BR.apply('Solid', BR.LOGO)
        if fam and key == 'link': continue                      # у брендовых «ссылка» - стрелка со значком
        _, _, fn, hs = [r for r in roles if r[1] == key][0]
        k, _ = Bd.norm_k(fn, st, key, hs, Bd.TARGET[key])
        org, _ = Bd.place(key, hs, k, 4.0)
        sizes.append(Bd.core_size(Bd.render_free(fn, st, k, org), diag=(key == 'arrow')))
    for m in sizes:
        assert abs(m - Bd.TARGET[key]) <= 2, (key, sizes)


def test_ink_factor_clamped():
    assert Bd.ink_factor(0, 100) == 1.0 and Bd.ink_factor(100, None) == 1.0
    assert Bd.ink_factor(1, 10 ** 9) == Bd.INK_CLAMP[1]
    assert Bd.ink_factor(10 ** 9, 1) == Bd.INK_CLAMP[0]
    assert abs(Bd.ink_factor(100, 100) - 1.0) < 1e-9


def test_visible_on_dark():
    a = np.zeros((4, 4, 4), np.uint8)
    a[0, 0] = (255, 255, 255, 255)      # белое - видно
    a[1, 1] = (20, 18, 24, 255)         # тёмная обводка - на тёмном фоне не видно
    a[2, 2] = (255, 255, 255, 10)       # почти прозрачное - не видно
    v = Bd.visible(a)
    assert v[0, 0] and not v[1, 1] and not v[2, 2]


# ---- закон: прозрачная схема - тело просвечивает, обводка нет ----
def test_clear_scheme_body_is_see_through(built):
    out, names = built
    n, _, _, blob = [e for e in cur_entries(open(os.path.join(out, names[1], 'Pointer.cur'), 'rb').read()) if e[0] == 128][0]
    a = entry_rgba(n, blob)[:, :, 3]
    semi = ((a > 150) & (a < 230)).sum()            # тело 75 % = альфа 191
    assert semi > 0.3 * (a > 20).sum(), 'тело не просвечивает'
    assert (a == 255).sum() > 0.1 * (a > 20).sum(), 'обводка должна быть непрозрачной'


# ---- закон: скин Mouse X - 13 ролей, тип картинки, точка клика внутри холста ----
def test_mousex_skin_roundtrip(built):
    out, names = built
    for name in names:
        data = open(os.path.join(out, 'MouseX', name, 'skin.curskin'), 'rb').read()
        nm, roles = mousex.parse(data)
        assert data.endswith(bytes([0x30, 0x01])), 'сглаживание 6: 1'
        assert bytes([0x20, 0x01]) not in data[-4:], 'поле 4: 1 - редактор Mouse X не откроет скин'
        assert nm == name
        assert sorted(r[0] for r in roles) == sorted(set(mousex.ROLE.values()))
        for role, kind, hx, hy, data in roles:
            assert kind == (5 if role in ('BUSY', 'WAIT') else 1)
            assert 0 <= hx <= 1 and 0 <= hy <= 1
            im = Image.open(io.BytesIO(data))
            assert im.size == (mousex.SIZE, mousex.SIZE)


# ---- закон: диагонали Mouse X по рисунку (Алексей 29.11: «наискосок перепутаны»). В Mouse X SIZE_FDIAGONAL - «/»
# (↗↙), SIZE_BDIAGONAL - «\» (↖↘): так в скине Мастерской 3742890741 - наоборот, чем Qt::SizeFDiagCursor ----
def _slash_share(png):
    """Доля непрозрачного в четвертях «/» (верх-право + низ-лево) от всех четвертей."""
    a = np.asarray(Image.open(io.BytesIO(png)).convert('RGBA'))[:, :, 3] > 40
    h, w = a.shape; tl, tr = a[:h // 2, :w // 2].sum(), a[:h // 2, w // 2:].sum()
    bl, br = a[h // 2:, :w // 2].sum(), a[h // 2:, w // 2:].sum()
    return (tr + bl) / max(1, tl + tr + bl + br)


def test_mousex_diagonals_match_mousex_convention(built):
    out, names = built
    assert mousex.ROLE['nesw'] == 'SIZE_FDIAGONAL' and mousex.ROLE['nwse'] == 'SIZE_BDIAGONAL'
    for name in names:
        _, roles = mousex.parse(open(os.path.join(out, 'MouseX', name, 'skin.curskin'), 'rb').read())
        img = {r[0]: r[4] for r in roles}
        assert _slash_share(img['SIZE_FDIAGONAL']) > 0.65, f'{name}: SIZE_FDIAGONAL не «/»'
        assert _slash_share(img['SIZE_BDIAGONAL']) < 0.35, f'{name}: SIZE_BDIAGONAL не «\\»'


# ---- закон: Plain - кольцо «Занят» пустое (нет «A»), размер и точка клика как у пары с «A» (Алексей 29.11) ----
def test_plain_busy_ring_empty_same_size_as_twin(built):
    out, names = built
    assert Bd.PLAIN[0][:3] == Bd.SCHEMES[0][:3] and Bd.PLAIN[0][3] == names[0] + ' Plain'
    def frames(name):
        fr = ani_frames(open(os.path.join(out, name, 'Busy.ani'), 'rb').read())
        return [{n: (hx, hy, entry_rgba(n, b)) for n, hx, hy, b in cur_entries(f)} for f in fr]
    twin, plain = frames(names[0]), frames(names[3])
    assert set(twin[0]) == set(plain[0])
    for i in (0, len(twin) // 2):
        for n in twin[i]:
            hx, hy, a = twin[i][n]; px, py, b = plain[i][n]
            assert (hx, hy) == (px, py), (n, 'точка клика')
            r = max(2, n // 8)
            assert a[hy - r:hy + r + 1, hx - r:hx + r + 1, 3].max() > 100, (n, 'у пары нет «A»')
            assert b[py - r:py + r + 1, px - r:px + r + 1, 3].max() < 20, (n, 'в кольце Plain что-то нарисовано')
            ya, xa = np.where(a[:, :, 3] > 128); yb, xb = np.where(b[:, :, 3] > 128)
            assert max(abs(xa.min() - xb.min()), abs(xa.max() - xb.max()), abs(ya.min() - yb.min()),
                       abs(ya.max() - yb.max())) <= 1, (n, 'кольцо Plain другого размера')
    # остальные роли - побайтно как у пары
    for f in ('Pointer.cur', 'Help.cur', 'Working.ani', 'Text.cur'):
        assert open(os.path.join(out, names[0], f), 'rb').read() == open(os.path.join(out, names[3], f), 'rb').read(), f


def test_plain_ring_measured_with_A(tmp_path):
    # с поправкой на краску (как в main): пустое кольцо краски меньше - мерь его без «A», и оно раздулось бы
    busy = [r for r in scheme.ROLES if r[1] == 'busy']
    _, _, fn, hs = busy[0]
    _, ink = Bd.norm_k(fn, scheme.Style(True, False), 'busy', hs, Bd.TARGET['busy'])
    boxes = []
    for ring_a in (True, False):
        Bd.build_scheme(str(tmp_path), False, True, 1.0, f'S{ring_a}', sizes=[128], roles=busy, ink_ref={'busy': ink},
                        ring_a=ring_a)
        n, _, _, blob = cur_entries(ani_frames(open(tmp_path / f'S{ring_a}' / 'Busy.ani', 'rb').read())[0])[0]
        ys, xs = np.where(entry_rgba(n, blob)[:, :, 3] > 128)
        boxes.append((xs.min(), xs.max(), ys.min(), ys.max()))
    assert max(abs(int(a) - int(b)) for a, b in zip(*boxes)) <= 1, boxes


def test_varint_and_parse_reject_unknown_wire():
    assert mousex._varint(0) == b'\x00' and mousex._varint(300) == b'\xac\x02'
    with pytest.raises(ValueError):
        mousex.parse(b'\x0b\x00')        # поле 1, тип 3 - такого в скине нет


# ---- закон: сборка детерминирована (те же байты при повторе) ----
def test_build_is_deterministic(built, tmp_path):
    out, names = built
    brand, dark, alpha, name = Bd.SCHEMES[0]
    Bd.build_scheme(str(tmp_path), brand, dark, alpha, name)
    for f in ('Pointer.cur', 'Busy.ani', 'install.inf'):
        assert open(os.path.join(out, name, f), 'rb').read() == open(os.path.join(tmp_path, name, f), 'rb').read()


def test_pack_zip_has_every_scheme(built):
    import zipfile
    out, names = built
    z = Bd.pack(out, names[:2], '-test')
    with zipfile.ZipFile(z) as zf:
        files = zf.namelist()
    assert {p.split('/')[0] for p in files} == set(names[:2]) | {'MouseX'}
    assert {f'MouseX/{n}.curskin' for n in names[:2]} <= set(files)


# ---- закон: каждый брендовый стиль и палитра рисует каждую роль (не пусто, не обрезано) ----
@pytest.mark.parametrize('name,style,pal', BR.SCHEMES)
def test_every_brand_style_draws_every_role(name, style, pal):
    BR.apply(style, pal)
    st = scheme.Style(True, True)
    for _, key, fn, hs in BR.ROLES:
        org, _ = Bd.place(key, hs, 1.0)
        kw = {'phase': 90.0} if key in ('busy', 'working') else {}
        a = Bd.render(fn, st, 64, pixel=(style == 'Pixel'), origin=org, **kw)
        assert (a[:, :, 3] > 128).sum() > 40, (name, key)


# ---- закон: картинка внутри .cur ровно того размера, что заявлен в записи (29.11: у Brand Pixel 48 лежал 32x32) ----
def entry_size(n, blob):
    if blob[:4] == b'\x89PNG':
        return Image.open(io.BytesIO(blob)).size
    w, h2 = struct.unpack_from('<ii', blob, 4)
    return (w, h2 // 2)


def test_entry_image_size_matches_declared(built):
    out, names = built
    for name in names:
        for f in os.listdir(os.path.join(out, name)):
            if not f.endswith(('.cur', '.ani')): continue
            data = open(os.path.join(out, name, f), 'rb').read()
            for blob in (ani_frames(data) if f.endswith('.ani') else [data]):
                for n, _, _, img in cur_entries(blob):
                    assert entry_size(n, img) == (n, n), (name, f, n, entry_size(n, img))


def test_pixel_style_renders_every_size_exactly():
    name, style, pal = [s for s in BR.SCHEMES if s[1] == 'Pixel'][0]
    BR.apply(style, pal)
    st = scheme.Style(True, True)
    _, key, fn, hs = BR.ROLES[0]
    org, _ = Bd.place(key, hs, 1.0)
    for n in Bd.SIZES:
        a = Bd.render(fn, st, n, pixel=True, origin=org)
        assert a.shape == (n, n, 4), (n, a.shape)
        assert (a[:, :, 3] > 128).sum() > n, n      # рисунок не пустой и не обрезан в угол
        step = n // 32 if n % 32 == 0 else 2         # «пиксели» - квадратами step x step, без сглаживания на стыках
        blocks = a.reshape(n // step, step, n // step, step, 4)
        assert (blocks == blocks[:, :1, :, :1]).all(), (n, step)
