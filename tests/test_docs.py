# Законы README и install.inf (30.11.2026, п. 13 плана Алексея).
# README: в обоих одни и те же площадки, ссылки правильного вида и совпадают с docs/, версия совпадает с кодом, шапка
# по правилам. install.inf: разбор файла (секции, строки, реестр, файлы) и проверка самим Windows через SetupAPI -
# SetupOpenInfFileW только читает INF, ничего не ставит и окон не показывает.
import os, re, sys, ctypes, zipfile
import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_laws import built, KEYS, Bd, BR   # noqa: F401  (built - фикстура)
import ports as P

BS = chr(92)


def read(rel):
    return open(os.path.join(ROOT, rel), encoding='utf-8').read()


EN, RU = read('README.md'), read('README.ru.md')
SECTION = {'en': '## Where to get it', 'ru': '## Где скачать'}
OLD_NAMES = [n for *_, n in Bd.SCHEMES] + [n for *_, n in Bd.PLAIN] + [n for n, _, _ in BR.SCHEMES]
MODE2_NAMES = [n for *_, n in Bd.MODE2]
ALL_NAMES = OLD_NAMES + MODE2_NAMES   # 2.0.0: 24 + 5
# площадки, где выпуск ещё не лежит (ячейка начинается с «скоро» / soon): winget ждёт модератора, npm - новый аккаунт
PENDING = {'winget'}   # npm вышел 06.12 (2.0.0, аккаунт mechtafork)
SOON = {'en': 'soon', 'ru': 'скоро'}

# площадка -> вид ссылки (целиком); обязательные - из задания Алексея
SITES = {
    'github': r'https://github\.com/MechtaFork/Cursors/releases/tag/v(\d+\.\d+\.\d+)',
    'itch': r'https://mechtafork\.itch\.io/mechtafork-cursors',
    'rw': r'https://www\.rw-designer\.com/cursor-set/mechtafork-[a-z0-9]+(-[a-z0-9]+)*',
    'deviantart': r'https://www\.deviantart\.com/mechtafork/art/\d+',
    'artstation': r'https://www\.artstation\.com/artwork/[A-Za-z0-9]+',
    'pling': r'https://www\.pling\.com/p/\d+',
    'npm': r'https://www\.npmjs\.com/package/mechtafork-cursors',
    'codepen': r'https://codepen\.io/[\w-]+/pen/[A-Za-z0-9]+',
    'scoop': r'https://github\.com/MechtaFork/scoop-bucket',
    'winget': r'https://github\.com/microsoft/winget-pkgs/pull/\d+',
    'gitlab': r'https://gitlab\.com/MechtaFork/Cursors',
}
REQUIRED = {'github', 'itch', 'deviantart', 'rw'}
# Алексей 04.12: с GitHub ссылок на Steam нет - скины Мастерской независимы, совпадают только названия.
# Слова склеены, чтобы сам этот файл не попадал под свой же закон.
STEAM = re.compile('steam' + r'community\.com|store\.' + 'steampowered')
LINK = re.compile(r'\[([^\]]*)\]\(([^)\s]+)\)')
IMG = re.compile(r'!\[([^\]]*)\]\(([^)\s]+)\)')


def site_of(url):
    hits = [k for k, rx in SITES.items() if re.fullmatch(rx, url)]
    assert len(hits) == 1, f'ссылка не по формату ни одной площадки: {url}'
    return hits[0]


def tables(text, lang):
    """Таблицы раздела «Где скачать»: [[строка = [ячейки]]], без шапки и разделителя."""
    s = text.index(SECTION[lang])
    e = text.find('\n## ', s + 3)
    body = text[s:e if e > 0 else len(text)]
    out, cur = [], []
    for line in body.splitlines() + ['']:
        if line.startswith('|'):
            cur.append([c.strip() for c in line.strip().strip('|').split('|')])
        elif cur:
            out.append(cur[2:]); cur = []
    return out


def site_rows(text, lang):
    rows = tables(text, lang)[0]
    res = []
    for cells in rows:
        m = LINK.match(cells[0])
        assert m, f'{lang}: в первой ячейке нет ссылки: {cells}'
        res.append((site_of(m.group(2)), m.group(2), cells[1]))
    return res


def scheme_rows(text, lang):
    """{схема: ссылка на набор RW-Designer или None - ячейка «скоро» (набор ещё не выложен)}."""
    res = {}
    for cells in tables(text, lang)[1]:
        assert len(cells) == 2, cells
        if cells[1] == SOON[lang]: rw = None
        else: (_, rw), = LINK.findall(cells[1])
        assert cells[0] not in res, f'{lang}: схема дважды: {cells[0]}'
        res[cells[0]] = rw
    return res


def rw_slug(short):
    """Адрес набора на RW-Designer: mechtafork-classic-dark; Mode 2.0 - mechtafork-mode2-dark (06.12, точку адрес не берёт)."""
    return 'mechtafork-' + short.lower().replace('mode 2.0', 'mode2').replace(' ', '-')


def docs_rw():
    return set(re.findall(r'^- (https://\S+)$', read('docs/rw-designer-sets.md'), re.M))


# ---- закон: в обоих README один и тот же набор площадок с одними и теми же ссылками ----
def test_readme_same_sites_in_both():
    en, ru = site_rows(EN, 'en'), site_rows(RU, 'ru')
    assert [(s, u) for s, u, _ in en] == [(s, u) for s, u, _ in ru]
    sites = [s for s, _, _ in en]
    assert len(sites) == len(set(sites)), 'площадка дважды'
    assert REQUIRED <= set(sites)
    assert scheme_rows(EN, 'en') == scheme_rows(RU, 'ru')
    # отложенная площадка помечена в обоих («скоро» / soon), выложенные - без пометки
    for (s, _, en_txt), (_, _, ru_txt) in zip(en, ru):
        assert en_txt.startswith('soon') == ru_txt.startswith('скоро') == (s in PENDING), s


# ---- закон: ссылки по формату правильные - и в разделе, и во всём README ----
def test_readme_links_well_formed():
    n = 0
    for text in (EN, RU):
        for line in text.splitlines():
            imgs = IMG.findall(line)
            rest = IMG.sub('IMG', line)            # значок внутри ссылки: [![..](картинка)](ссылка)
            links = LINK.findall(rest)
            assert rest.count('](') == len(links), f'битая разметка ссылки: {line}'
            for label, url in imgs + links:
                n += 1
                assert label.strip(), url
                if url.startswith('http'):
                    assert url.startswith('https://'), url
                    assert re.fullmatch(r'https://[A-Za-z0-9.-]+\.[a-z]{2,}(/[^\s<>"]*)?', url), url
                else:   # ссылка внутри репо - файл есть
                    assert os.path.exists(os.path.join(ROOT, url.split('#')[0])), url
    assert n > 2 * (11 + 24)


# ---- закон: таблица схем - все 29 схем из кода, ссылки совпадают с docs/; где набора ещё нет - «скоро» ----
def test_readme_scheme_links_match_code_and_docs():
    rows = scheme_rows(EN, 'en')
    assert set(rows) == {n.removeprefix('MechtaFork ') for n in ALL_NAMES}
    rw = docs_rw()
    linked = {s: u for s, u in rows.items() if u}
    assert len(rw) == len(linked)   # ссылка в README есть ровно у выложенных наборов (они в docs/)
    for short in set(rows) - set(linked):   # «скоро» - только у схем, которых в docs/ ещё нет
        assert not any(u.endswith('/' + rw_slug(short)) for u in rw), short
    assert set(rows) - set(linked) <= {n.removeprefix('MechtaFork ') for n in MODE2_NAMES}
    for short, rw_url in linked.items():
        name = 'MechtaFork ' + short
        slug = rw_slug(short)   # 05.12 наборы RW-Designer пересозданы с адресами mechtafork-*
        assert site_of(rw_url) == 'rw' and rw_url == 'https://www.rw-designer.com/cursor-set/' + slug, name
        assert rw_url in rw, name
    # ссылки площадок в первой таблице ведут на одну из схем
    for s, url, _ in site_rows(EN, 'en'):
        if s == 'rw': assert url in rw


# ---- закон (Алексей 04.12): в публикуемых файлах нет ссылок на Steam; список скинов Мастерской - только в Gitea ----
def test_no_steam_links_in_published_files():
    import subprocess
    drop = re.search(r'^DROP_PATHS=\(([^)]*)\)', read('tools/publish.conf'), re.M)
    dropped = set(drop.group(1).split()) if drop else set()
    assert 'docs/mousex-workshop-ids.md' in dropped
    files = subprocess.run(['git', 'ls-files'], cwd=ROOT, capture_output=True, text=True, encoding='utf-8').stdout.split()
    assert 'README.md' in files
    for text in (EN, RU):
        assert not STEAM.search(text)
    bad = [f for f in files if f not in dropped and f.endswith(('.md', '.py', '.txt', '.json', '.html', '.conf', '.sh', '.inf'))
           and STEAM.search(read(f))]
    assert not bad, bad


# ---- закон: версия в README = версия в коде (build.VERSION для схем, ports.VERSION для установщика и пакетов) ----
def test_readme_version_matches_code():
    log = read('CHANGELOG.md')
    assert re.search(r'^## (\d+\.\d+\.\d+)', log, re.M).group(1) == Bd.VERSION
    for text, lang, word in ((EN, 'en', 'release'), (RU, 'ru', 'выпуск')):
        assert re.findall(r'badge/status-(\d+\.\d+\.\d+)-', text) == [Bd.VERSION]
        assert re.findall(rf'\({word} (\d+\.\d+\.\d+)\)', text) == [Bd.VERSION]
        gh = [u for s, u, _ in site_rows(text, lang) if s == 'github']
        assert gh == [f'https://github.com/MechtaFork/Cursors/releases/tag/v{Bd.VERSION}']
        for v in re.findall(r'MechtaFork-Cursors-(?:Setup|linux|macos)-(\d+\.\d+\.\d+)', text):
            assert v == P.VERSION
        assert re.search(r'MechtaFork-Cursors-Setup-\d', text)


# ---- закон: шапка по правилам - значки одной строкой с Built with Claude Code, пустая строка, авторство абзацем ----
def test_readme_header_rules():
    for text, author in ((EN, 'Code, tests and docs were written by Claude'),
                         (RU, 'Код, тесты и документацию написал Claude')):
        lines = text.splitlines()
        badges = [i for i, l in enumerate(lines) if '[![' in l]
        assert len(badges) == 1, 'значки не одной строкой'
        assert 'Built_with-Claude_Code' in lines[badges[0]]
        assert lines[badges[0] + 1] == ''
        a = [i for i, l in enumerate(lines) if l.startswith(author)]
        assert len(a) == 1 and a[0] > badges[0]
        assert lines[a[0] - 1] == '' and lines[a[0] + 1] == ''
        low = text.lower()
        for bad in ('ko-fi', 'kofi', '192.168.', 'c:' + BS + 'drive', '@gmail'):
            assert bad not in low, bad


# ======================= install.inf =======================
SECTIONS = ['Version', 'DefaultInstall', 'DestinationDirs', 'Scheme.Reg', 'Scheme.Cur', 'Strings']
# порядок строки схемы Windows (HKCU\Control Panel\Cursors\Schemes): Arrow, Help, AppStarting, Wait, Crosshair, IBeam,
# NWPen, No, SizeNS, SizeWE, SizeNWSE, SizeNESW, SizeAll, UpArrow, Hand, Pin, Person - записан здесь заново, не из кода
WIN_ORDER = ['arrow', 'help', 'working', 'busy', 'precision', 'text', 'pen', 'unavailable', 'ns', 'we', 'nwse', 'nesw',
             'move', 'up', 'link', 'pin', 'person']


def split_fields(line):
    """Поля строки INF через запятую; запятая внутри кавычек - часть поля."""
    out, cur, q = [], '', False
    for ch in line:
        if ch == '"': q = not q
        elif ch == ',' and not q: out.append(cur.strip()); cur = ''; continue
        cur += ch
    assert not q, f'незакрытая кавычка: {line}'
    out.append(cur.strip())
    return out


def unq(s):
    return s[1:-1] if len(s) >= 2 and s[0] == s[-1] == '"' else s


def parse_inf(raw):
    assert raw[:2] == b'\xff\xfe', 'INF не UTF-16 LE с BOM'
    text = raw.decode('utf-16')
    assert '\n' not in text.replace('\r\n', ''), 'строки INF не CRLF'
    secs, cur = {}, None
    for line in text.split('\r\n'):
        s = line.strip()
        if not s or s.startswith(';'): continue
        m = re.fullmatch(r'\[([^\]]+)\]', s)
        if m:
            assert m.group(1) not in secs, f'секция дважды: {m.group(1)}'
            cur = secs.setdefault(m.group(1), [])
            continue
        assert cur is not None, f'строка до первой секции: {s}'
        assert ';' not in s, f'комментарий/точка с запятой внутри строки: {s}'
        cur.append(s)
    return text, secs


def keyvals(lines):
    kv = {}
    for l in lines:
        k, _, v = l.partition('=')
        assert _, l
        assert k.strip() not in kv, l
        kv[k.strip()] = v.strip()
    return kv


def check_inf(raw, name, files_present=None):
    """Все законы одного install.inf. files_present - содержимое папки схемы {имя файла: байты} или None."""
    text, secs = parse_inf(raw)
    assert list(secs) == SECTIONS
    ver = keyvals(secs['Version'])
    assert unq(ver['signature']) in ('$CHICAGO$', '$Windows NT$')
    di = keyvals(secs['DefaultInstall'])
    assert set(di) == {'CopyFiles', 'AddReg'}
    dd = keyvals(secs['DestinationDirs'])
    for sec in di['CopyFiles'].split(','):
        assert sec.strip() in secs and sec.strip() in dd
    for sec in di['AddReg'].split(','):
        assert sec.strip() in secs
    strings = {k: unq(v) for k, v in keyvals(secs['Strings']).items()}
    assert dd['Scheme.Cur'] == '10,"%CUR_DIR%"'                  # %10% = C:\Windows
    # имя схемы: как папка, латиница без символов, которые ломают INF и строку реестра; точка - только в номере
    # версии между цифрами («Mode 2.0», 06.12): папка не кончается точкой, SetupAPI ниже разбирает такой INF
    assert len(name) <= 60 and re.fullmatch(r'[A-Za-z0-9 ]+(?:(?<=[0-9])\.[0-9][A-Za-z0-9 ]*)?', name), name
    assert strings == {'CUR_DIR': 'Cursors' + BS + name, 'SCHEME_NAME': name}
    for tok in re.findall(r'%([^%\s]*)%', text.split('[Strings]')[0]):
        assert tok == '10' or tok in strings, f'%{tok}% не определён в [Strings]'
    # реестр: одна строка REG_SZ со всеми 17 путями в порядке Windows
    (reg,) = secs['Scheme.Reg']
    f = split_fields(reg)
    assert len(f) == 5 and f[0] == 'HKCU' and f[3] == ''
    assert unq(f[1]) == 'Control Panel' + BS + 'Cursors' + BS + 'Schemes' and unq(f[2]) == '%SCHEME_NAME%'
    data = unq(f[4])
    assert '"' not in data
    paths = data.split(',')
    want = [Bd.FILES[k] for k in WIN_ORDER]
    assert paths == ['%10%' + BS + '%CUR_DIR%' + BS + fn for fn in want]
    assert len(set(want)) == 17
    # копируемые файлы - те же 17 в том же порядке, имена без пробелов, запятых и кавычек
    assert secs['Scheme.Cur'] == want
    for fn in want:
        assert re.fullmatch(r'[A-Za-z0-9]+\.(cur|ani)', fn), fn
    if files_present is not None:
        cursors = {k for k in files_present if k.lower().endswith(('.cur', '.ani'))}
        assert cursors == set(want), 'в папке лишние или не все курсоры'
        for fn in want:
            b = files_present[fn]
            assert (b[:4] == b'\x00\x00\x02\x00') if fn.endswith('.cur') else (b[:4] == b'RIFF' and b[8:12] == b'ACON'), fn
    return strings, paths


# ---- Windows сам: SetupAPI открывает INF (только чтение, без окон) и видит те же строки ----
class INFCONTEXT(ctypes.Structure):
    _fields_ = [('Inf', ctypes.c_void_p), ('CurrentInf', ctypes.c_void_p), ('Section', ctypes.c_uint),
                ('Line', ctypes.c_uint)]


def setupapi_check(path, name):
    from ctypes import wintypes as W
    api = ctypes.WinDLL('setupapi', use_last_error=True)
    api.SetupOpenInfFileW.restype = ctypes.c_void_p
    api.SetupOpenInfFileW.argtypes = [W.LPCWSTR, W.LPCWSTR, W.DWORD, ctypes.POINTER(ctypes.c_uint)]
    api.SetupCloseInfFile.argtypes = [ctypes.c_void_p]
    api.SetupGetLineCountW.argtypes = [ctypes.c_void_p, W.LPCWSTR]
    api.SetupGetLineCountW.restype = ctypes.c_long
    api.SetupFindFirstLineW.argtypes = [ctypes.c_void_p, W.LPCWSTR, W.LPCWSTR, ctypes.POINTER(INFCONTEXT)]
    api.SetupFindFirstLineW.restype = W.BOOL
    api.SetupGetStringFieldW.argtypes = [ctypes.POINTER(INFCONTEXT), W.DWORD, W.LPWSTR, W.DWORD, ctypes.POINTER(W.DWORD)]
    api.SetupGetStringFieldW.restype = W.BOOL
    api.SetupGetFieldCount.argtypes = [ctypes.POINTER(INFCONTEXT)]
    api.SetupGetFieldCount.restype = W.DWORD
    api.SetupGetTargetPathW.argtypes = [ctypes.c_void_p, ctypes.c_void_p, W.LPCWSTR, W.LPWSTR, W.DWORD,
                                        ctypes.POINTER(W.DWORD)]
    api.SetupGetTargetPathW.restype = W.BOOL
    err = ctypes.c_uint(0)
    h = api.SetupOpenInfFileW(path, None, 2, ctypes.byref(err))   # INF_STYLE_WIN4
    assert h not in (None, ctypes.c_void_p(-1).value), f'Windows не открыл INF, строка {err.value}'
    try:
        def field(sec, key, i):
            ctx = INFCONTEXT()
            assert api.SetupFindFirstLineW(h, sec, key, ctypes.byref(ctx)), (sec, key)
            buf = ctypes.create_unicode_buffer(8192)
            assert api.SetupGetStringFieldW(ctypes.byref(ctx), i, buf, 8192, None), (sec, key, i)
            return buf.value, api.SetupGetFieldCount(ctypes.byref(ctx))
        assert [api.SetupGetLineCountW(h, s) for s in SECTIONS[1:]] == [2, 1, 1, 17, 2]
        assert field('Strings', 'SCHEME_NAME', 1)[0] == name
        assert field('DefaultInstall', 'CopyFiles', 1)[0] == 'Scheme.Cur'
        assert field('DestinationDirs', 'Scheme.Cur', 1)[0] == '10'
        assert field('DestinationDirs', 'Scheme.Cur', 2)[0] == 'Cursors' + BS + name
        value, n = field('Scheme.Reg', None, 5)          # Windows подставил %SCHEME_NAME% и %CUR_DIR%
        assert n == 5
        assert field('Scheme.Reg', None, 3)[0] == name
        want = [Bd.FILES[k] for k in WIN_ORDER]
        assert [p.split(BS)[-1] for p in value.split(',')] == want
        assert all(BS + 'Cursors' + BS + name + BS in p for p in value.split(','))
        # куда Windows скопирует файлы: %10% = папка Windows, плюс Cursors\<схема>
        buf = ctypes.create_unicode_buffer(1024)
        assert api.SetupGetTargetPathW(h, None, 'Scheme.Cur', buf, 1024, None)
        win = ctypes.create_unicode_buffer(1024); ctypes.windll.kernel32.GetWindowsDirectoryW(win, 1024)
        assert buf.value.lower() == (win.value + BS + 'Cursors' + BS + name).lower()
    finally:
        api.SetupCloseInfFile(h)


def test_inf_role_order_is_windows_order():
    assert KEYS == WIN_ORDER
    assert [k for _, k, _, _ in BR.ROLES] == WIN_ORDER


@pytest.mark.parametrize('name', ALL_NAMES)
def test_inf_text_every_scheme(name, tmp_path):
    raw = Bd.inf_text(name, KEYS).encode('utf-16')
    check_inf(raw, name)
    if sys.platform == 'win32':
        p = tmp_path / 'install.inf'; p.write_bytes(raw)
        setupapi_check(str(p), name)


def test_inf_built_folders(built):
    out, names = built
    for name in names:
        d = os.path.join(out, name)
        files = {fn: open(os.path.join(d, fn), 'rb').read() for fn in os.listdir(d)}
        check_inf(files['install.inf'], name, files)
        assert files['install.inf'] == Bd.inf_text(name, KEYS).encode('utf-16')
        if sys.platform == 'win32':
            setupapi_check(os.path.join(d, 'install.inf'), name)


# ---- то, что ушло в выпуск: zip текущей версии в out/, если он собран (out/ не в git) ----
RELEASED = [os.path.join(ROOT, 'out', f'MechtaFork-Cursors{t}-{Bd.VERSION}.zip') for t in ('', '-Brand', '-Mode2')]


@pytest.mark.skipif(not all(map(os.path.exists, RELEASED)), reason='zip выпуска не собран в out/')
def test_inf_in_release_zips(tmp_path):
    seen = []
    for z in RELEASED:
        with zipfile.ZipFile(z) as zf:
            by = {}
            for n in zf.namelist():
                top, _, fn = n.partition('/')
                if top != 'MouseX': by.setdefault(top, {})[fn] = zf.read(n)
        for name, files in by.items():
            check_inf(files['install.inf'], name, files)
            if sys.platform == 'win32':
                p = tmp_path / (name.replace(' ', '_') + '.inf'); p.write_bytes(files['install.inf'])
                setupapi_check(str(p), name)
            seen.append(name)
    assert sorted(seen) == sorted(ALL_NAMES)
