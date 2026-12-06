# Законы выпуска (06.12, 2.0.0 «курсоры 2.0»): одна версия везде; что лежит в out/ после полной сборки
# (src/build.py out + src/ports.py out) - ровно то, что выкладывается: 5 zip, установщик со всеми 29 схемами, манифесты.
# Установщик не запускается (он пишет в реестр пользователя): что в нём, видно по журналу компилятора iscc.log.
import ctypes, hashlib, json, os, re, sys, zipfile
import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(ROOT, 'tools'))
from test_laws import KEYS, Bd, BR   # noqa: E402
import ports as P   # noqa: E402
import golden_v130 as G   # noqa: E402

V = Bd.VERSION
BASE = [n for *_, n in Bd.SCHEMES + Bd.PLAIN]
BRAND = [n for n, _, _ in BR.SCHEMES]
MODE2 = [n for *_, n in Bd.MODE2]
ALL = BASE + BRAND + MODE2
OUT = os.environ.get('CURSORS_OUT') or os.path.join(ROOT, 'out')
INST = os.path.join(OUT, 'installer')
EXE = os.path.join(INST, f'MechtaFork-Cursors-Setup-{V}.exe')
ZIPS = {'': BASE, '-Brand': BRAND, '-Mode2': MODE2}
need_out = pytest.mark.skipif(not os.path.exists(EXE), reason='нет полной сборки out/ с установщиком')


def read(rel):
    return open(os.path.join(ROOT, rel), encoding='utf-8').read()


# ---- закон: одна версия - код сборки, перенос, журнал изменений (выпущен, с датой), README; второй версии нет ----
def test_versions_agree():
    assert re.fullmatch(r'\d+\.\d+\.\d+', V)
    assert P.VERSION == V
    assert not hasattr(Bd, 'NEXT_VERSION')                      # 06.12: был второй источник правды
    log = read('CHANGELOG.md')
    head = re.search(r'^## (.+)$', log, re.M).group(1)
    assert re.fullmatch(rf'{re.escape(V)} - 2\d\d\d-\d\d-\d\d', head), head
    assert 'unreleased' not in log.lower().split('\n## ', 2)[1]
    assert Bd.HOWTO.format(name='X', ver=V).startswith(f'X {V} - MechtaFork Cursors (')
    for rel in ('README.md', 'README.ru.md'):
        t = read(rel)
        assert f'badge/status-{V}-' in t and f'releases/tag/v{V})' in t
        assert set(re.findall(r'MechtaFork-Cursors-[A-Za-z0-9]*-?(\d+\.\d+\.\d+)', t)) <= {V}, rel


# ---- закон: отпечаток 1.3.0 прощает в README.txt только номер версии в первой строке ----
def test_golden_readme_only_version():
    v130 = Bd.HOWTO.format(name='MechtaFork Classic Dark', ver='1.3.0').encode('utf-8-sig')
    now = Bd.HOWTO.format(name='MechtaFork Classic Dark', ver=V).encode('utf-8-sig')
    assert G.as_v130(now) == v130
    m2 = Bd.HOWTO.format(name='MechtaFork Mode 2.0 Dark', ver=V).encode('utf-8-sig')
    assert G.as_v130(m2).startswith('MechtaFork Mode 2.0 Dark 1.3.0 - '.encode('utf-8-sig'))   # «2.0» имени не трогает
    assert G.as_v130(now.replace(b'Install', b'Instal')) != v130                              # текст - не прощается


def exe_version(path):
    """FileVersion из ресурса VERSIONINFO (GetFileVersionInfoW - только чтение файла)."""
    v = ctypes.windll.version
    n = v.GetFileVersionInfoSizeW(path, None)
    buf = ctypes.create_string_buffer(n)
    assert v.GetFileVersionInfoW(path, 0, n, buf)
    p, ln = ctypes.c_void_p(), ctypes.c_uint()
    assert v.VerQueryValueW(buf, '\\', ctypes.byref(p), ctypes.byref(ln))
    ms, ls = ctypes.cast(p, ctypes.POINTER(ctypes.c_uint32))[2:4]
    return f'{ms >> 16}.{ms & 0xffff}.{ls >> 16}.{ls & 0xffff}'


# ---- закон: установщик в out/ - все 29 схем по 17 файлов и превью каждой, версия выпуска, манифесты на этот файл ----
@need_out
def test_release_installer_all_schemes():
    names = P.schemes(OUT)
    assert names == sorted(ALL) and len(names) == 29
    iss = open(os.path.join(INST, 'MechtaFork-Cursors.iss'), encoding='utf-8-sig').read()
    assert iss == P.iss_text(names)                                   # сценарий - от нынешнего кода
    assert f'SCHEMES_N = {len(names)};' in iss and f'AppVersion={V}' in iss
    assert re.findall(r"Names\[\d+\] := '([^']+)';", iss) == names
    packed = P.iscc_packed(INST)
    want = [f'installer/preview{i}.bmp' for i in range(len(names))] + [f'{n}/{Bd.FILES[k]}' for n in names for k in KEYS]
    assert sorted(packed) == sorted(want), sorted(set(want) ^ set(packed))[:5]
    assert os.path.getmtime(os.path.join(INST, 'iscc.log')) >= os.path.getmtime(EXE) >= os.path.getmtime(
        os.path.join(INST, 'MechtaFork-Cursors.iss'))                # журнал - именно этой сборки .exe
    if sys.platform == 'win32': assert exe_version(EXE) == V + '.0'
    sha = hashlib.sha256(open(EXE, 'rb').read()).hexdigest()
    w = os.path.join(INST, 'winget', 'manifests', 'm', 'MechtaFork', 'Cursors')
    assert os.listdir(w) == [V]
    inst = open(os.path.join(w, V, 'MechtaFork.Cursors.installer.yaml')).read()
    assert f'InstallerSha256: {sha.upper()}' in inst and f'/releases/download/v{V}/{os.path.basename(EXE)}' in inst
    loc = open(os.path.join(w, V, 'MechtaFork.Cursors.locale.en-US.yaml')).read()
    assert '29 schemes' in loc
    sc = json.load(open(os.path.join(INST, 'scoop', 'mechtafork-cursors.json')))
    assert sc['version'] == V and sc['hash'] == sha and sc['url'].endswith(f'/v{V}/{os.path.basename(EXE)}')
    assert '29 schemes' in sc['description']
    pkg = json.load(open(os.path.join(OUT, 'web', 'package.json')))
    assert pkg['version'] == V and '29 schemes' in pkg['description']


# ---- закон: в out/ ровно 5 zip этой версии; в каждом ровно его схемы; скинов Steam и игрового ника нет нигде ----
@need_out
def test_release_zips_exact():
    zips = sorted(f for f in os.listdir(OUT) if f.endswith('.zip'))
    assert zips == sorted([f'MechtaFork-Cursors{t}-{V}.zip' for t in ZIPS] +
                          [f'MechtaFork-Cursors-{s}-{V}.zip' for s in ('linux', 'macos')])
    nick = re.compile(rb'alexal(esha|oysha)|a\x00l\x00e\x00x\x00a\x00l\x00', re.I)   # и в UTF-16 (install.inf)
    for tag, names in ZIPS.items():
        with zipfile.ZipFile(os.path.join(OUT, f'MechtaFork-Cursors{tag}-{V}.zip')) as zf:
            got = sorted(zf.namelist())
            want = sorted([f'{n}/{f}' for n in names for f in [Bd.FILES[k] for k in KEYS] + ['install.inf', 'README.txt']] +
                          [f'MouseX/{n}.curskin' for n in names])
            assert got == want, (tag, sorted(set(got) ^ set(want))[:5])
            for n in names:
                assert zf.read(f'{n}/README.txt').decode('utf-8-sig').startswith(f'{n} {V} - MechtaFork Cursors (')
            for m in got:
                assert not nick.search(m.encode()) and not nick.search(zf.read(m)), (tag, m)
    for sub, ext, ids in (('linux', '.tar.gz', [n.replace(' ', '-') for n in ALL]), ('macos', '.cape', ALL)):
        with zipfile.ZipFile(os.path.join(OUT, f'MechtaFork-Cursors-{sub}-{V}.zip')) as zf:
            assert sorted(zf.namelist()) == sorted(i + ext for i in ids), sub
            for m in zf.namelist(): assert not nick.search(zf.read(m)), (sub, m)
