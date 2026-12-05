# Законы переноса (1.2.0): Linux xcursor, macOS .cape, веб CSS, установщик Inno Setup.
# Схемы собирает фикстура built из test_laws.py (conftest не нужен: импортируем её).
import os, sys, struct, io, tarfile, plistlib, re, shutil, subprocess
import numpy as np
import pytest
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_laws import built, cur_entries, ani_frames, KEYS, Bd   # noqa: F401  (built - фикстура)
import ports as P


def xc_parse(data):
    """[(номинал, w, h, xhot, yhot, задержка, ARGB-байты)] по оглавлению файла xcursor."""
    magic, hsize, ver, ntoc = struct.unpack_from('<4sIII', data, 0)
    assert magic == b'Xcur' and hsize == 16 and ntoc > 0
    out = []
    for i in range(ntoc):
        typ, sub, pos = struct.unpack_from('<III', data, 16 + 12 * i)
        assert typ == 0xfffd0002
        h = struct.unpack_from('<9I', data, pos)
        assert h[0] == 36 and h[1] == typ and h[2] == sub
        w, hh, xh, yh, delay = h[4:9]
        out.append((sub, w, hh, xh, yh, delay, data[pos + 36:pos + 36 + w * hh * 4]))
    return out


@pytest.fixture(scope='session')
def ported(built, tmp_path_factory):
    out, names = built
    for name in names:
        sd = os.path.join(out, name)
        P.linux_theme(sd, name, out)
        os.makedirs(os.path.join(out, 'macos'), exist_ok=True)
        open(os.path.join(out, 'macos', name + '.cape'), 'wb').write(P.cape_bytes(sd, name))
        P.web_scheme(sd, name, out)
    P.web_package(out, names)
    iss = P.installer_iss(out, names)
    return out, names, iss


# ---- закон: перенос читает ровно то, что пишет сборка (роли, имена файлов, порядок схемы Windows) ----
def test_ports_tables_match_build():
    assert P.KEYS == KEYS
    assert P.FILES == Bd.FILES
    assert len(P.REG) == len(KEYS) == 17
    assert set(P.XC_NAMES) == set(KEYS)


# ---- закон: чтение .cur даёт те же размеры и точки клика, что записаны в файле ----
def test_read_cur_matches_file(built):
    out, names = built
    for f in ('Pointer.cur', 'Text.cur', 'Link.cur'):
        data = open(os.path.join(out, names[0], f), 'rb').read()
        got = P.read_cur(data)
        exp = cur_entries(data)
        assert [(n, hx, hy) for n, hx, hy, _ in got] == [(n, hx, hy) for n, hx, hy, _ in exp]
        for n, _, _, a in got:
            assert a.shape == (n, n, 4) and a[:, :, 3].max() == 255
    frames, delay = P.read_ani(open(os.path.join(out, names[0], 'Busy.ani'), 'rb').read())
    assert len(frames) == Bd.FRAMES and delay == round(Bd.RATE * 1000 / 60)
    with pytest.raises(ValueError): P.read_cur(b'\0\0\1\0\0\0')
    with pytest.raises(ValueError): P.read_ani(b'RIFX....ACON')


# ---- закон: xcursor - размер 24 есть, анимация целиком, точка клика как у Windows (с поправкой масштаба) ----
def test_xcursor_sizes_frames_hotspots(ported):
    out, names, _ = ported
    for name in names:
        d = os.path.join(out, 'linux', name.replace(' ', '-'), 'cursors')
        for key in KEYS:
            imgs = xc_parse(open(os.path.join(d, P.XC_NAMES[key][0]), 'rb').read())
            subs = sorted({i[0] for i in imgs})
            assert 24 in subs and 32 in subs and 48 in subs, (name, key, subs)
            win = cur_entries(open(os.path.join(out, name, Bd.FILES[key]), 'rb').read()) if key not in (
                'busy', 'working') else cur_entries(ani_frames(open(os.path.join(out, name, Bd.FILES[key]), 'rb').read())[0])
            w32 = [e for e in win if e[0] == 32][0]
            for sub, w, h, xh, yh, delay, px in imgs:
                assert w == h == sub and xh < w and yh < h
                if sub == 32: assert (xh, yh) == (w32[1], w32[2]), (name, key)
                if sub == 24: assert abs(xh - w32[1] * 0.75) <= 1 and abs(yh - w32[2] * 0.75) <= 1
            per = [i for i in imgs if i[0] == 32]
            if key in ('busy', 'working'):
                assert len(per) == Bd.FRAMES and all(i[5] == round(Bd.RATE * 1000 / 60) for i in per)
                assert len({i[6] for i in per}) >= Bd.FRAMES // 2    # кадры разные - кольцо крутится (у двух дуг период пол-оборота)
            else:
                assert len(per) == 1 and per[0][5] == 0


# ---- закон: пиксели xcursor - ARGB с премноженной альфой (прозрачное - чёрное, без каймы) ----
def test_xcursor_premultiplied():
    a = np.zeros((2, 2, 4), np.uint8)
    a[0, 0] = (255, 128, 0, 0); a[0, 1] = (200, 100, 50, 128); a[1, 0] = (10, 20, 30, 255)
    b = np.frombuffer(P.premul_argb(a), np.uint8).reshape(2, 2, 4)   # B, G, R, A
    assert tuple(b[0, 0]) == (0, 0, 0, 0)
    assert tuple(b[0, 1]) == (25, 50, 100, 128)
    assert tuple(b[1, 0]) == (30, 20, 10, 255)


# ---- закон: в архиве Linux есть главные имена X11/CSS, ссылки ведут на настоящие файлы ----
def test_linux_archive_names_and_links(ported):
    out, names, _ = ported
    need = {'default', 'left_ptr', 'pointer', 'hand2', 'text', 'xterm', 'wait', 'watch', 'progress', 'left_ptr_watch',
            'crosshair', 'not-allowed', 'help', 'ns-resize', 'ew-resize', 'nwse-resize', 'nesw-resize', 'move', 'fleur',
            'sb_v_double_arrow', 'sb_h_double_arrow', 'size_fdiag', 'size_bdiag', 'pencil'}
    for name in names:
        tid = name.replace(' ', '-')
        with tarfile.open(os.path.join(out, 'linux', tid + '.tar.gz')) as tf:
            m = {i.name: i for i in tf.getmembers()}
            assert f'{tid}/index.theme' in m
            idx = tf.extractfile(f'{tid}/index.theme').read().decode()
            assert f'Name={name}' in idx and '[Icon Theme]' in idx
            cur = {k.split('/')[-1]: v for k, v in m.items() if '/cursors/' in k}
            assert need <= set(cur), need - set(cur)
            for nm, ti in cur.items():
                if ti.issym():
                    assert ti.linkname in cur and cur[ti.linkname].isfile(), (nm, ti.linkname)
                else:
                    assert tf.extractfile(ti).read()[:4] == b'Xcur'
            assert len([1 for t in cur.values() if t.isfile()]) == 17


# ---- закон: .cape читается как plist, главные курсоры macOS есть, кадры столбиком, точка клика в пределах ----
def test_cape_cursors(ported):
    out, names, _ = ported
    for name in names:
        cape = plistlib.loads(open(os.path.join(out, 'macos', name + '.cape'), 'rb').read())
        assert cape['CapeName'] == name and cape['HiDPI'] is True and cape['MinimumVersion'] == 2.0
        cs = cape['Cursors']
        for ident in ('com.apple.coregraphics.Arrow', 'com.apple.coregraphics.IBeam', 'com.apple.coregraphics.Wait',
                      'com.apple.cursor.13', 'com.apple.cursor.3'):
            assert ident in cs, ident
        for ident, c in cs.items():
            assert 0 <= c['HotSpotX'] < c['PointsWide'] and 0 <= c['HotSpotY'] < c['PointsHigh']
            assert len(c['Representations']) == len(P.MAC_SCALES)
            for rep, m in zip(c['Representations'], P.MAC_SCALES):
                im = Image.open(io.BytesIO(rep))
                assert im.size == (m, m * c['FrameCount']) and im.mode == 'RGBA'
        assert cs['com.apple.coregraphics.Wait']['FrameCount'] == Bd.FRAMES
        assert abs(cs['com.apple.coregraphics.Wait']['FrameDuration'] - Bd.RATE / 60) < 1e-3   # с точностью до мс
        assert cs['com.apple.coregraphics.Arrow']['FrameCount'] == 1


# ---- закон: веб - 17 ролей, PNG 32 и 64, точка клика внутри картинки, класс схемы ставит стрелку ----
def test_web_css_and_png(ported):
    out, names, _ = ported
    for name in names:
        sid = name.lower().replace('mechtafork ', '').replace(' ', '-')
        css = open(os.path.join(out, 'web', sid + '.css'), encoding='utf-8').read()
        for key in KEYS:
            m = re.search(rf'--mf-{key}: url\("{sid}/{key}\.png"\) (\d+) (\d+), ([a-z-]+);', css)
            assert m, (name, key)
            assert int(m.group(1)) < 32 and int(m.group(2)) < 32
            data = open(os.path.join(out, name, Bd.FILES[key]), 'rb').read()
            first = ani_frames(data)[0] if Bd.FILES[key].endswith('.ani') else data
            w32 = [e for e in cur_entries(first) if e[0] == 32][0]
            assert (int(m.group(1)), int(m.group(2))) == (w32[1], w32[2]), (name, key)   # та же точка, что у Windows
            assert f'--mf-{key}-hd: image-set(' in css
            assert Image.open(os.path.join(out, 'web', sid, f'{key}.png')).size == (32, 32)
            assert Image.open(os.path.join(out, 'web', sid, f'{key}@2x.png')).size == (64, 64)
        assert f'.mf-{sid} {{' in css and 'cursor: var(--mf-arrow)' in css
        assert css.count('{') == css.count('}')
    import json
    pkg = json.load(open(os.path.join(out, 'web', 'package.json')))
    assert pkg['name'] == 'mechtafork-cursors' and pkg['version'] == P.VERSION and pkg['license'] == 'CC-BY-4.0'


# ---- закон: сценарий установщика - все схемы, 17 файлов в каждой, строка схемы в порядке Windows ----
def test_installer_script(ported):
    out, names, iss = ported
    t = open(iss, encoding='utf-8-sig').read()
    assert 'PrivilegesRequired=lowest' in t and f'AppVersion={P.VERSION}' in t and 'AppId={{6F1B2C4E' in t
    for i, name in enumerate(names):
        src = re.findall(rf'Source: "\.\.\\{re.escape(name)}\\([A-Za-z0-9]+\.(?:cur|ani))"; DestDir: "{{app}}\\{re.escape(name)}"', t)
        assert src == [Bd.FILES[k] for k in KEYS], name
        reg = re.search(rf'ValueName: "{re.escape(name)}"; ValueData: "([^"]+)"', t).group(1)
        assert [p.split('\\')[-1] for p in reg.split(',')] == [Bd.FILES[k] for k in KEYS]
        assert f"Names[{i}] := '{name}';" in t
        assert os.path.exists(os.path.join(out, 'installer', f'preview{i}.bmp'))
    for k, r in enumerate(P.REG):
        assert f"    {k}: Result := '{r}';" in t
        assert f"    {k}: Result := '{Bd.FILES[KEYS[k]]}';" in t
    assert f'SCHEMES_N = {len(names)};' in t
    im = Image.open(os.path.join(out, 'installer', 'preview0.bmp'))
    assert im.format == 'BMP' and im.mode == 'RGB'


ISCC = os.path.join(os.environ.get('LOCALAPPDATA', ''), 'Programs', 'Inno Setup 6', 'ISCC.exe')


# ---- закон: Inno Setup собирает сценарий без ошибок (синтаксис [Code] проверяет компилятор) ----
@pytest.mark.skipif(not os.path.exists(ISCC), reason='нет Inno Setup')
def test_installer_compiles(ported):
    out, names, iss = ported
    r = subprocess.run([ISCC, '/Q', '/DDUMMY', iss], capture_output=True, text=True, cwd=os.path.dirname(iss),
                       creationflags=0x08000000)
    assert r.returncode == 0, r.stdout + r.stderr
    exe = os.path.join(os.path.dirname(iss), f'MechtaFork-Cursors-Setup-{P.VERSION}.exe')
    assert os.path.getsize(exe) > 100_000
    w, s = P.store_manifests(out, exe)
    # 05.12: путь в winget-pkgs - manifests/<первая буква издателя>/<издатель>/<пакет>/<версия> (после смены ника была «a»)
    parts = os.path.normpath(w).split(os.sep)
    assert parts[-5:] == ['manifests', 'm', 'MechtaFork', 'Cursors', P.VERSION], parts[-5:]
    inst = open(os.path.join(w, 'MechtaFork.Cursors.installer.yaml')).read()
    import hashlib
    sha = hashlib.sha256(open(exe, 'rb').read()).hexdigest().upper()
    assert f'InstallerSha256: {sha}' in inst and 'InstallerType: inno' in inst and 'Scope: user' in inst
    assert f'/v{P.VERSION}/' in inst
    import json
    sc = json.load(open(os.path.join(s, 'mechtafork-cursors.json')))
    assert sc['hash'] == sha.lower() and sc['version'] == P.VERSION
