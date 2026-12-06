# Законы схем Mode 2.0 (06.12, Алексей: «курсоров не хватает в стиле 2.0») и закон «прежние 24 схемы не тронуты».
# Фикстура m2built собирает все схемы build.MODE2 так же, как build.main (медиана краски 21 схемы 1.x).
import ctypes, hashlib, io, json, os, re, sys
import numpy as np
import pytest
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(ROOT, 'tools'))
from test_laws import cur_entries, ani_frames, entry_rgba, _slash_share, KEYS, Bd, BR   # noqa: E402
from test_docs import check_inf, setupapi_check   # noqa: E402
import mode2 as M   # noqa: E402
import mousex   # noqa: E402
import scheme   # noqa: E402
import ports as P   # noqa: E402
import golden_v130 as G   # noqa: E402

NAMES = [n for *_, n in Bd.MODE2]
LIGHT_BG = (255, 255, 255)


@pytest.fixture(scope='session')
def ks():
    return Bd.scheme_ks()


@pytest.fixture(scope='session')
def m2built(ks, tmp_path_factory):
    out = str(tmp_path_factory.mktemp('m2'))
    Bd.build_mode2(out, Bd.ink_reference(ks))
    return out


def lum(c):
    def ch(v):
        v = v / 255.0
        return v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4
    r, g, b = (ch(v) for v in c[:3])
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(a, b):
    la, lb = sorted((lum(a), lum(b)))
    return (lb + 0.05) / (la + 0.05)


# ---- закон: 5 схем, каждая - 17 ролей в порядке строки схемы Windows, INF разбирает SetupAPI, версия выпуска ----
def test_mode2_all_roles_inf_and_version(m2built):
    assert len(NAMES) == len(set(NAMES)) and 4 <= len(NAMES) <= 6
    assert all(n.startswith('MechtaFork Mode 2.0 ') and n.isascii() for n in NAMES)   # путь в реестре/INF - латиница
    assert [k for _, k, _, _ in M.ROLES] == KEYS
    assert [hs for *_, hs in M.ROLES] == [hs for *_, hs in scheme.ROLES]               # та же геометрия, что у 1.x
    for name in NAMES:
        d = os.path.join(m2built, name)
        files = {fn: open(os.path.join(d, fn), 'rb').read() for fn in os.listdir(d)}
        assert {Bd.FILES[k] for k in KEYS} <= set(files)
        check_inf(files['install.inf'], name, files)
        assert files['install.inf'] == Bd.inf_text(name, KEYS).encode('utf-16')
        if sys.platform == 'win32': setupapi_check(os.path.join(d, 'install.inf'), name)
        assert files['README.txt'].decode('utf-8-sig').startswith(f'{name} {Bd.VERSION} - MechtaFork Cursors (')


# ---- закон: Windows открывает каждый файл 32-256 (LoadImageW) и целиком (LoadCursorFromFileW); дескрипторы освобождаются ----
@pytest.mark.skipif(sys.platform != 'win32', reason='LoadImageW - только Windows')
def test_mode2_windows_loads_every_file(m2built):
    from ctypes import wintypes
    u = ctypes.windll.user32
    u.LoadImageW.restype = wintypes.HANDLE
    u.LoadImageW.argtypes = [wintypes.HINSTANCE, wintypes.LPCWSTR, wintypes.UINT, ctypes.c_int, ctypes.c_int, wintypes.UINT]
    u.LoadCursorFromFileW.restype = wintypes.HANDLE
    u.LoadCursorFromFileW.argtypes = [wintypes.LPCWSTR]
    u.DestroyCursor.argtypes = [wintypes.HANDLE]
    n_files = 0
    for name in NAMES:
        for f in os.listdir(os.path.join(m2built, name)):
            if not f.endswith(('.cur', '.ani')): continue
            p = os.path.join(m2built, name, f); n_files += 1
            for n in (32, 48, 64, 96, 128, 256):
                h = u.LoadImageW(None, p, 2, n, n, 0x10)   # IMAGE_CURSOR, LR_LOADFROMFILE
                assert h, (name, f, n)
                assert u.DestroyCursor(h)
            h = u.LoadCursorFromFileW(p)
            assert h, (name, f)
            assert u.DestroyCursor(h)
    assert n_files == 17 * len(NAMES)


# ---- закон: кадр .ani не больше 65000 байт (крупнее ~70 КБ Windows не открывает, 28.11) и 30 кадров ----
def test_mode2_ani_frames_fit(m2built):
    for name in NAMES:
        for f in ('Busy.ani', 'Working.ani'):
            fr = ani_frames(open(os.path.join(m2built, name, f), 'rb').read())
            assert len(fr) == Bd.FRAMES
            assert max(map(len, fr)) <= 65000, (name, f, max(map(len, fr)))


# ---- закон: не обрезано краем, точка клика на рисунке, стрелка - остриём в точку клика ----
def test_mode2_hotspots_and_edges(m2built):
    for name in NAMES:
        for f in os.listdir(os.path.join(m2built, name)):
            if not f.endswith('.cur'): continue
            for n, hx, hy, blob in cur_entries(open(os.path.join(m2built, name, f), 'rb').read()):
                a = entry_rgba(n, blob)
                assert a.shape[:2] == (n, n)
                assert max(a[0, :, 3].max(), a[-1, :, 3].max(), a[:, 0, 3].max(), a[:, -1, 3].max()) <= 100, (name, f, n)
                r = max(2, n // 16)
                assert a[max(0, hy - r):hy + r + 1, max(0, hx - r):hx + r + 1, 3].max() > 100, (name, f, n, 'мимо')
        for n, hx, hy, blob in cur_entries(open(os.path.join(m2built, name, 'Pointer.cur'), 'rb').read()):
            ys, xs = np.where(entry_rgba(n, blob)[:, :, 3] > 128)
            assert abs(xs.min() - hx) <= max(2, n // 20) and abs(ys.min() - hy) <= max(2, n // 20), (name, n)


# ---- закон: видимый размер каждой роли (на тёмном фоне, как меряет сборка) - в пределах 21 схемы 1.x ----
def final_size(fn, st, key, hs, k0, ink, ref):
    k = k0 * Bd.ink_factor(ink, ref)
    org, _ = Bd.place(key, hs, k, 4.0)
    return Bd.core_size(Bd.render_free(fn, st, k, org), diag=(key == 'arrow'))


def test_mode2_sizes_like_old_schemes(ks, m2built):
    ref = Bd.ink_reference(ks)
    old = {}   # роль -> видимые размеры 21 схемы 1.x
    for (b, d, _, _), kk in zip(Bd.SCHEMES, ks[:len(Bd.SCHEMES)]):
        st = scheme.Style(d, b, 1.0)   # прозрачные меряются непрозрачным двойником, как в scheme_k
        for _, key, fn, hs in scheme.ROLES:
            if key in kk: old.setdefault(key, []).append(final_size(fn, st, key, hs, *kk[key], ref.get(key)))
    for (name, style, pal), kk in zip(BR.SCHEMES, ks[len(Bd.SCHEMES):]):
        BR.apply(style, pal)
        st = scheme.Style(True, True)
        for _, key, fn, hs in BR.ROLES:
            if key in kk and style != 'Pixel': old.setdefault(key, []).append(final_size(fn, st, key, hs, *kk[key], ref.get(key)))
    for look, _, name in Bd.MODE2:
        st = M.Style2(look)
        for _, key, fn, hs in M.ROLES:
            if key not in Bd.TARGET: continue
            # масштаб - тот, что сборка записала в файл 128 px: меряем готовый .cur, а не формулу
            n, hx, hy, blob = [e for e in cur_entries(open(os.path.join(m2built, name, Bd.FILES[key]), 'rb').read()
                                                      if Bd.FILES[key].endswith('.cur') else
                                                      ani_frames(open(os.path.join(m2built, name, Bd.FILES[key]), 'rb').read())[0])
                               if e[0] == 128][0]
            a = entry_rgba(n, blob)[:, :, [2, 1, 0, 3]]   # BGRA, как у build.core_size
            got = Bd.core_size(np.ascontiguousarray(a), diag=(key == 'arrow'))
            lo, hi = min(old[key]), max(old[key])
            assert lo - 3 <= got <= hi + 3, (name, key, got, (lo, hi))


# ---- закон: контраст 2.0 - каждая пара «заливка + обводка» видна на тёмном и на белом окне (>= 3:1 у заливки или
# обводки), заливка отличима от своей обводки (>= 3:1), дуга кольца - от дорожки, знак - от обводки знака ----
PAIRS = [('top', 'edge'), ('bot', 'edge'), ('mark', 'mark_edge'), ('no', 'no_edge'), ('arc', 'track')]


@pytest.mark.parametrize('look', [l for l, _, _ in Bd.MODE2])
def test_mode2_contrast_pairs(look):
    L = M.LOOKS[look]
    for fill, edge in PAIRS:
        assert contrast(L[fill], L[edge]) >= 3, (look, fill, edge, round(contrast(L[fill], L[edge]), 2))
        for bg in (Bd.DARK_BG, LIGHT_BG):
            best = max(contrast(L[fill], bg), contrast(L[edge], bg))
            assert best >= 3, (look, fill, edge, bg, round(best, 2))
    # обводка стрелки - светлая на тёмной схеме, тёмная на светлой: как у Windows, видна на «своём» фоне
    edge_bg = Bd.DARK_BG if L['dark'] else LIGHT_BG
    assert contrast(L['edge'], edge_bg) >= 3, (look, 'обводка на своём фоне')


# ---- закон: форма каждой роли видна целиком и на тёмном, и на белом окне (по пикселям готового файла) ----
def visible_box(a, bg):
    """Рамка пикселей с контрастом к фону >= 3:1 (a - RGBA) и рамка непрозрачного силуэта."""
    al = a[:, :, 3:4] / 255.0
    c = a[:, :, :3] * al + np.array(bg) * (1 - al)
    def L(x):
        x = x / 255.0
        return np.where(x <= 0.03928, x / 12.92, ((x + 0.055) / 1.055) ** 2.4) @ np.array([0.2126, 0.7152, 0.0722])
    lb, lc = lum(bg), L(c)
    con = (np.maximum(lb, lc) + 0.05) / (np.minimum(lb, lc) + 0.05)
    ys, xs = np.where(con >= 3)
    sy, sx = np.where(a[:, :, 3] > 128)
    return (xs.min(), xs.max(), ys.min(), ys.max()), (sx.min(), sx.max(), sy.min(), sy.max())


def test_mode2_shape_visible_on_dark_and_light(m2built):
    for name in NAMES:
        for key in KEYS:
            frames, _ = P.load_role(os.path.join(m2built, name), key)
            a = P.by_size(frames[0], 128)[3].astype(np.float64)
            for bg in (Bd.DARK_BG, LIGHT_BG):
                (x0, x1, y0, y1), (sx0, sx1, sy0, sy1) = visible_box(a, bg)
                # пропасть может только обводка, не видная на этом фоне (светлая на белом, тёмная на тёмном): у 128 px
                # это до ~5 px с края; пропавший «?», значок или дуга кольца - 15 px и больше
                gap = max(x0 - sx0, sx1 - x1, y0 - sy0, sy1 - y1)
                assert gap <= 8, (name, key, bg, gap)


# ---- закон: развилка в кольце «Занят» - вся внутри кольца (с обводкой не касается дорожки) и нарисована ----
def test_mode2_fork_inside_busy_ring(m2built):
    s = 4.0
    for look, _, name in Bd.MODE2:
        st = M.Style2(look)
        p = M.glyph_fork(s, 0, 0)
        b = p.getBounds()
        surf = scheme.skia.Surface(24 * int(s), 24 * int(s))   # растр знака: дальняя закрашенная точка от центра
        surf.getCanvas().drawPath(p, scheme.skia.Paint(AntiAlias=True))
        ys, xs = np.where(surf.makeImageSnapshot().toarray()[:, :, 3] > 0)
        far = float(np.hypot((xs + 0.5) / s - 12, (ys + 0.5) / s - 12).max())
        inner = 9.0 - 3.0 / 2 - st.ow                     # кольцо r 9, линия 3, обводка снаружи и изнутри
        assert far + st.ow <= inner - 0.2, (look, round(far + st.ow, 2), inner)   # просвет между обводками
        assert b.height() / s > 7.5, 'развилка слишком мелкая'
        # в готовом «Занят» 128 px в центре кольца - цвет знака
        fr = ani_frames(open(os.path.join(m2built, name, 'Busy.ani'), 'rb').read())[0]
        n, hx, hy, blob = [e for e in cur_entries(fr) if e[0] == 128][0]
        a = entry_rgba(n, blob).astype(int)
        r = n // 10
        core = a[hy - r:hy + r, hx - r:hx + r]
        mark = np.array(st.colors['mark'])
        near = (np.abs(core[:, :, :3] - mark).sum(axis=2) < 40) & (core[:, :, 3] > 200)
        assert near.sum() > r * r * 0.3, (name, 'в кольце нет развилки')


# ---- закон: скин Mouse X - 13 ролей, диагонали по рисунку как в Mouse X (SIZE_FDIAGONAL = «/») ----
def test_mode2_mousex_skins(m2built):
    for name in NAMES:
        for sub, nm in (('MouseX', name), ('MouseX-steam', name.replace(Bd.BRAND, Bd.STEAM_NICK))):
            data = open(os.path.join(m2built, sub, nm, 'skin.curskin'), 'rb').read()
            got, roles = mousex.parse(data)
            assert got == nm and data.endswith(bytes([0x30, 0x01]))
            assert sorted(r[0] for r in roles) == sorted(set(mousex.ROLE.values()))
            img = {r[0]: r[4] for r in roles}
            for role, kind, hx, hy, _ in roles:
                assert kind == (5 if role in ('BUSY', 'WAIT') else 1) and 0 <= hx <= 1 and 0 <= hy <= 1
            assert _slash_share(img['SIZE_FDIAGONAL']) > 0.65, name
            assert _slash_share(img['SIZE_BDIAGONAL']) < 0.35, name
        # и в .cur: Diagonal1 (SizeNWSE) - «\», Diagonal2 (SizeNESW) - «/»
        for f, slash in (('Diagonal1.cur', False), ('Diagonal2.cur', True)):
            n, _, _, blob = [e for e in cur_entries(open(os.path.join(m2built, name, f), 'rb').read()) if e[0] == 128][0]
            b = io.BytesIO(); Image.fromarray(entry_rgba(n, blob), 'RGBA').save(b, 'PNG')
            share = _slash_share(b.getvalue())
            assert (share > 0.65) if slash else (share < 0.35), (name, f, share)


# ---- закон (06.12): Mode 2.0 не тронул прежние 24 схемы - те же байты, что у выпуска 1.3.0 ----
GOLDEN = json.load(open(os.path.join(HERE, 'golden-1.3.0.json'), encoding='utf-8'))


def test_old_schemes_unchanged_fixture_build(tmp_path):
    got = G.scheme_digests(str(tmp_path), G.fixture_build(str(tmp_path)))
    assert got.keys() == GOLDEN['fixture'].keys()
    bad = [k for k in got if got[k] != GOLDEN['fixture'][k]]
    assert not bad, bad


RELEASE_OUT = os.environ.get('CURSORS_OUT') or os.path.join(ROOT, 'out')   # папка полной сборки src/build.py
OLD = [n for *_, n in Bd.SCHEMES + Bd.PLAIN] + [n for n, _, _ in BR.SCHEMES]


@pytest.mark.skipif(not all(os.path.isdir(os.path.join(RELEASE_OUT, n)) for n in OLD), reason='нет полной сборки out/')
def test_old_schemes_unchanged_in_out():
    """Полная сборка src/build.py out (24 + Mode 2.0) - 24 прежние схемы побайтно как в выпуске 1.3.0."""
    got = G.scheme_digests(RELEASE_OUT, OLD)
    assert len(got) == len(GOLDEN['release']) == 24 * 20
    bad = [k for k in GOLDEN['release'] if got.get(k) != GOLDEN['release'][k]]
    assert not bad, bad[:5]


def test_golden_digest_ignores_only_avif_time():
    box = b'\x00\x00\x00\x78mvhd\x01\x00\x00\x00' + bytes(range(1, 17)) + b'tail'
    clean = G.no_avif_time(box)
    assert clean[:12] == box[:12] and clean[12:28] == bytes(16) and clean.endswith(b'tail')
    box0 = b'tkhd\x00\x00\x00\x00' + bytes(range(1, 9)) + b'rest'
    assert G.no_avif_time(box0) == b'tkhd\x00\x00\x00\x00' + bytes(8) + b'rest'
    assert G.no_avif_time(b'plain') == b'plain'


# ---- закон: перенос на веб/Linux/macOS - имя класса CSS без точки, прежние имена те же; число схем в текстах ----
def test_web_id_and_ports(m2built, tmp_path):
    assert P.web_id('MechtaFork Mode 2.0 Dark') == 'mode2-dark'
    assert P.web_id('MechtaFork Classic Dark Plain') == 'classic-dark-plain'
    for name in OLD: assert P.web_id(name) == name.lower().replace('mechtafork ', '').replace(' ', '-')
    out = str(tmp_path)
    name = NAMES[0]; sd = os.path.join(m2built, name)
    css = open(P.web_scheme(sd, name, out), encoding='utf-8').read()
    sid = P.web_id(name)
    assert re.fullmatch(r'[a-z0-9-]+', sid) and f'.mf-{sid} {{' in css
    assert os.path.exists(os.path.join(out, 'web', sid, 'busy@2x.png'))
    P.web_package(out, NAMES)
    pkg = json.load(open(os.path.join(out, 'web', 'package.json'), encoding='utf-8'))
    assert f'{len(NAMES)} schemes' in pkg['description']
    tgz = P.linux_theme(sd, name, out)
    assert os.path.getsize(tgz) > 10000
    assert b'MechtaFork Mode 2.0 Dark' in P.cape_bytes(sd, name)
    iss = open(P.installer_iss(m2built, NAMES), encoding='utf-8-sig').read()
    assert f'All {len(NAMES)} schemes' in iss and f'Ставятся все {len(NAMES)} схемы' in iss


# ---- ветки стиля 2.0, которых нет в выбранных схемах (листы вариантов): рисуют что-то и не падают ----
def test_style2_variant_branches():
    from build import render
    for mark in ('none', 'stripe', 'bar', 'tip', 'base'):
        st = M.Style2('Dark', arrow_mark=mark)
        assert (render(M.r_arrow, st, 64)[:, :, 3] > 128).sum() > 200, mark
    for ring_mark in ('fork', 'dot', 'none'):
        st = M.Style2('Light', ring_mark=ring_mark)
        a = render(M.r_busy, st, 64, origin=(4, 4), phase=30)
        centre = a[24:40, 24:40, 3]
        assert (centre.max() > 200) == (ring_mark != 'none'), ring_mark
    clear = M.Style2('Dark', 0.55)
    assert scheme.skia.ColorGetA(clear.fill_top) == int(255 * 0.55)
    m = clear.marks()
    assert m.edge == clear.mark_edge and scheme.skia.ColorGetA(m.fill_top) == 255
    a = render(M.r_working, clear, 64, phase=10)
    assert ((a[:, :, 3] > 100) & (a[:, :, 3] < 200)).sum() > 50   # тело и дорожка кольца просвечивают


# ---- закон (2.0.0): установщик собирается со схемами Mode 2.0 (точка и пробелы в путях) - по журналу ISCC в нём
# каждая схема целиком (17 файлов) и её превью; .exe не запускается ----
@pytest.mark.skipif(not os.path.exists(P.ISCC), reason='нет Inno Setup')
def test_installer_compiles_with_mode2(m2built):
    iss = P.installer_iss(m2built, NAMES)
    exe = P.compile_installer(iss)
    assert os.path.basename(exe) == f'MechtaFork-Cursors-Setup-{Bd.VERSION}.exe' and os.path.getsize(exe) > 100_000
    packed = P.iscc_packed(os.path.dirname(iss))
    want = [f'installer/preview{i}.bmp' for i in range(len(NAMES))] + [f'{n}/{Bd.FILES[k]}' for n in NAMES for k in KEYS]
    assert sorted(packed) == sorted(want), sorted(set(want) ^ set(packed))[:5]
