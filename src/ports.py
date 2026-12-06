# Перенос готовых схем (.cur/.ani из build.py) на другие системы и установщик Windows (1.2.0, Алексей 29.11):
#   Linux - темы X11 (xcursor) с именами X11/CSS ссылками, .tar.gz на схему;
#   macOS - .cape для Mousecape; веб - PNG 32/64 + CSS; Windows - превью и сценарий Inno Setup (мастер с выбором схемы).
# Запуск после сборки: uv run --no-project --with numpy --with "pillow>=11.3" python -I src/ports.py <папка вывода build.py>
import io, os, sys, struct, tarfile, plistlib, hashlib, json
import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
VERSION = '2.0.0'   # = build.VERSION (закон test_versions_agree); ports не импортирует build - тот тянет skia
KEYS = ['arrow', 'help', 'working', 'busy', 'precision', 'text', 'pen', 'unavailable', 'ns', 'we', 'nwse', 'nesw',
        'move', 'up', 'link', 'pin', 'person']           # порядок строки схемы Windows (= scheme.ROLES)
FILES = {'arrow': 'Pointer.cur', 'help': 'Help.cur', 'working': 'Working.ani', 'busy': 'Busy.ani',
         'precision': 'Precision.cur', 'text': 'Text.cur', 'pen': 'Handwriting.cur', 'unavailable': 'Unavailable.cur',
         'ns': 'Vertical.cur', 'we': 'Horizontal.cur', 'nwse': 'Diagonal1.cur', 'nesw': 'Diagonal2.cur',
         'move': 'Move.cur', 'up': 'Alternate.cur', 'link': 'Link.cur', 'pin': 'Location.cur', 'person': 'Person.cur'}
# Имена значений HKCU\Control Panel\Cursors в том же порядке
REG = ['Arrow', 'Help', 'AppStarting', 'Wait', 'Crosshair', 'IBeam', 'NWPen', 'No', 'SizeNS', 'SizeWE', 'SizeNWSE',
       'SizeNESW', 'SizeAll', 'UpArrow', 'Hand', 'Pin', 'Person']


# ---------------- чтение своих .cur / .ani ----------------
def read_cur(data):
    """[(n, hx, hy, RGBA ndarray n x n)] от крупного к мелкому, как в файле."""
    _, typ, cnt = struct.unpack_from('<HHH', data, 0)
    if typ != 2: raise ValueError('не .cur')
    out = []
    for i in range(cnt):
        w, _, _, _, hx, hy, size, off = struct.unpack_from('<BBBBHHII', data, 6 + 16 * i)
        n, blob = w or 256, data[off:off + size]
        if blob[:4] == b'\x89PNG':
            a = np.array(Image.open(io.BytesIO(blob)).convert('RGBA'))
        else:   # размер - из заголовка BMP, не из записи (в 1.1.0 у Brand Pixel запись 48 держала картинку 32)
            n = struct.unpack_from('<i', blob, 4)[0]
            a = np.frombuffer(blob[40:40 + n * n * 4], np.uint8).reshape(n, n, 4)[::-1][:, :, [2, 1, 0, 3]]
        if a.shape[0] != n: n = a.shape[0]
        out.append((n, hx, hy, np.ascontiguousarray(a)))
    return out


def read_ani(data):
    """(кадры [read_cur], задержка кадра в мс)."""
    if data[:4] != b'RIFF' or data[8:12] != b'ACON': raise ValueError('не .ani')
    i = data.find(b'anih') + 8
    rate = struct.unpack_from('<9I', data, i)[7]
    frames, j = [], data.find(b'fram') + 4
    while j < len(data):
        tag, n = data[j:j + 4], struct.unpack_from('<I', data, j + 4)[0]
        if tag == b'icon': frames.append(read_cur(data[j + 8:j + 8 + n]))
        j += 8 + n + (n & 1)
    return frames, round(rate * 1000 / 60)


def load_role(scheme_dir, key):
    """(кадры, задержка мс): у статичных курсоров один кадр и задержка 0."""
    data = open(os.path.join(scheme_dir, FILES[key]), 'rb').read()
    return read_ani(data) if FILES[key].endswith('.ani') else ([read_cur(data)], 0)


def scaled(n, hx, hy, a, m):
    """Картинка размера m из n (премноженная альфа - без светлой каймы) и точка клика в её пикселях."""
    im = Image.fromarray(a, 'RGBA').convert('RGBa').resize((m, m), Image.LANCZOS).convert('RGBA')
    return m, min(m - 1, round(hx * m / n)), min(m - 1, round(hy * m / n)), np.array(im)


def by_size(frame, m):
    """Картинка размера m из кадра: своя, если есть, иначе уменьшенная из ближайшей крупной."""
    for n, hx, hy, a in frame:
        if n == m: return n, hx, hy, a
    big = min((e for e in frame if e[0] > m), key=lambda e: e[0], default=max(frame, key=lambda e: e[0]))
    return scaled(*big, m)


# ---------------- Linux: xcursor ----------------
XC_SIZES = [24, 32, 48, 64, 96, 128]   # 24 - размер по умолчанию в GNOME/KDE, уменьшаем из 48
XC_NAMES = {   # первое имя - файл, остальные - ссылки (имена X11, CSS и хэши, которые спрашивают Qt/GTK)
    'arrow': ['default', 'left_ptr', 'arrow', 'top_left_arrow', 'left_arrow'],
    'help': ['help', 'question_arrow', 'whats_this', 'left_ptr_help', '5c6cd98b3f3ebcb1f9c7f1c204630408',
             'd9ce0ab605698f320427677b458ad60b'],
    'working': ['progress', 'left_ptr_watch', 'half-busy', '3ecb610c1bf2410f44200f48c40d3599',
                '08e8e1c95fe2fc01f976f1e063a24ccd', '00000000000000020006000e7e9ffc3f'],
    'busy': ['wait', 'watch'],
    'precision': ['crosshair', 'cross', 'tcross', 'cross_reverse', 'diamond_cross'],
    'text': ['text', 'xterm', 'ibeam'],
    'pen': ['pencil', 'draft'],
    'unavailable': ['not-allowed', 'no-drop', 'forbidden', 'crossed_circle', 'circle', '03b6e0fcb3499374a867c041f52298f0'],
    'ns': ['ns-resize', 'n-resize', 's-resize', 'row-resize', 'sb_v_double_arrow', 'v_double_arrow', 'size_ver',
           'double_arrow', 'top_side', 'bottom_side', 'split_v', '00008160000006810000408080010102',
           '2870a09082c103050810ffdffffe0204'],
    'we': ['ew-resize', 'e-resize', 'w-resize', 'col-resize', 'sb_h_double_arrow', 'h_double_arrow', 'size_hor',
           'left_side', 'right_side', 'split_h', '028006030e0e7ebffc7f7070c0600140', '14fef782d02440884392942c11205230'],
    'nwse': ['nwse-resize', 'nw-resize', 'se-resize', 'size_fdiag', 'top_left_corner', 'bottom_right_corner',
             'c7088f0f3e6c8088236ef8e1e3e70000'],
    'nesw': ['nesw-resize', 'ne-resize', 'sw-resize', 'size_bdiag', 'top_right_corner', 'bottom_left_corner',
             'fcf1c3c7cd4491d801f1e1c78f100000'],
    'move': ['move', 'fleur', 'all-scroll', 'size_all', '4498f0e0c1937ffe01fd06f973665830',
             '9081237383d90e509aa00f00170e968f'],
    'up': ['up_arrow', 'center_ptr', 'sb_up_arrow'],
    'link': ['pointer', 'hand2', 'hand1', 'hand', 'pointing_hand', 'e29285e634086352946a0e7090d73106',
             '9d800788f1b08800ae810202380a0822'],
    'pin': ['mechtafork-location'],
    'person': ['mechtafork-person'],
}


def premul_argb(a):
    """RGBA -> байты ARGB с премноженной альфой, little-endian (B, G, R, A) - формат пикселей xcursor."""
    f = a.astype(np.uint32)
    al = f[:, :, 3:4]
    rgb = (f[:, :, :3] * al + 127) // 255
    return np.dstack([rgb[:, :, 2], rgb[:, :, 1], rgb[:, :, 0], f[:, :, 3]]).astype(np.uint8).tobytes()


def xcursor_bytes(frames, delay):
    """frames - кадры [(n, hx, hy, RGBA)], delay - мс на кадр (0 у статичных)."""
    chunks, top = [], max(e[0] for e in frames[0])
    for m in [m for m in XC_SIZES if m <= top]:   # крупнее своего самого большого - не растягиваем
        for fr in frames:
            n, hx, hy, a = by_size(fr, m)
            chunks.append((m, struct.pack('<9I', 36, 0xfffd0002, m, 1, n, n, hx, hy, delay) + premul_argb(a)))
    toc_end = 16 + 12 * len(chunks)
    head = struct.pack('<4sIII', b'Xcur', 16, 0x10000, len(chunks))
    toc, body, pos = b'', b'', toc_end
    for m, c in chunks:
        toc += struct.pack('<III', 0xfffd0002, m, pos)
        body += c; pos += len(c)
    return head + toc + body


def linux_theme(scheme_dir, name, out):
    """Тема X11 «name» в out/linux/<id>/ и архив out/linux/<id>.tar.gz (ссылки - символьные в архиве)."""
    tid = name.replace(' ', '-')
    d = os.path.join(out, 'linux', tid)
    os.makedirs(os.path.join(d, 'cursors'), exist_ok=True)
    index = (f'[Icon Theme]\nName={name}\nComment=MechtaFork Cursors {VERSION} - Windows 11 concept style, CC BY 4.0\n'
             f'Inherits=Adwaita\n')
    open(os.path.join(d, 'index.theme'), 'w', encoding='utf-8', newline='\n').write(index)
    files = {}
    for key in KEYS:
        frames, delay = load_role(scheme_dir, key)
        data = xcursor_bytes(frames, delay)
        main = XC_NAMES[key][0]
        open(os.path.join(d, 'cursors', main), 'wb').write(data)
        files[main] = data
    tgz = os.path.join(out, 'linux', tid + '.tar.gz')
    with tarfile.open(tgz, 'w:gz', format=tarfile.GNU_FORMAT) as tf:
        def add(arc, data=None, link=None):
            ti = tarfile.TarInfo(arc); ti.mtime = 0; ti.mode = 0o644; ti.uname = ti.gname = 'root'
            if link: ti.type, ti.linkname = tarfile.SYMTYPE, link; tf.addfile(ti)
            else: ti.size = len(data); tf.addfile(ti, io.BytesIO(data))
        add(f'{tid}/index.theme', index.encode())
        for key in KEYS:
            main = XC_NAMES[key][0]
            add(f'{tid}/cursors/{main}', files[main])
            for alias in XC_NAMES[key][1:]:
                add(f'{tid}/cursors/{alias}', link=main)
    return tgz


# ---------------- macOS: Mousecape .cape ----------------
MAC = {   # роль -> идентификаторы курсоров macOS (список Mousecape)
    'arrow': ['com.apple.coregraphics.Arrow'],
    'text': ['com.apple.coregraphics.IBeam', 'com.apple.coregraphics.IBeamXOR'],
    'busy': ['com.apple.coregraphics.Wait', 'com.apple.cursor.4'],
    'help': ['com.apple.cursor.40'],
    'precision': ['com.apple.cursor.7', 'com.apple.cursor.8'],
    'unavailable': ['com.apple.cursor.3'],
    'link': ['com.apple.cursor.13'],
    'ns': ['com.apple.cursor.23', 'com.apple.cursor.32'],
    'we': ['com.apple.cursor.19', 'com.apple.cursor.28'],
    'nwse': ['com.apple.cursor.34'],
    'nesw': ['com.apple.cursor.30'],
    'move': ['com.apple.coregraphics.Move', 'com.apple.cursor.39'],
}
MAC_PT = 32          # размер в точках; представления 1x и 2x
MAC_SCALES = [32, 64]


def tiff(a):
    b = io.BytesIO(); Image.fromarray(a, 'RGBA').save(b, format='TIFF', compression='tiff_lzw'); return b.getvalue()


def cape_bytes(scheme_dir, name):
    cursors = {}
    for key, ids in MAC.items():
        frames, delay = load_role(scheme_dir, key)
        reps, hot = [], None
        for m in MAC_SCALES:
            imgs = [by_size(fr, m) for fr in frames]
            if hot is None: hot = (imgs[0][1] * MAC_PT / m, imgs[0][2] * MAC_PT / m)
            reps.append(tiff(np.vstack([i[3] for i in imgs])))   # анимация - кадры столбиком
        c = {'FrameCount': len(frames), 'FrameDuration': (delay / 1000.0) if len(frames) > 1 else 1.0,
             'HotSpotX': float(hot[0]), 'HotSpotY': float(hot[1]), 'PointsWide': float(MAC_PT),
             'PointsHigh': float(MAC_PT), 'Representations': reps}
        for i in ids: cursors[i] = c
    cape = {'Author': 'MechtaFork', 'CapeName': name, 'CapeVersion': 1.2, 'Cloud': False, 'Cursors': cursors,
            'HiDPI': True, 'Identifier': 'com.mechtafork.cursors.' + name.lower().replace(' ', '-'),
            'MinimumVersion': 2.0, 'Version': 2.0}
    return plistlib.dumps(cape, fmt=plistlib.FMT_XML, sort_keys=True)


# ---------------- веб: PNG + CSS ----------------
CSS = {'arrow': 'default', 'help': 'help', 'working': 'progress', 'busy': 'wait', 'precision': 'crosshair',
       'text': 'text', 'pen': 'crosshair', 'unavailable': 'not-allowed', 'ns': 'ns-resize', 'we': 'ew-resize',
       'nwse': 'nwse-resize', 'nesw': 'nesw-resize', 'move': 'move', 'up': 'default', 'link': 'pointer',
       'pin': 'pointer', 'person': 'pointer'}


def web_id(name):
    """Имя схемы для CSS и папок веба: «MechtaFork Classic Dark» -> classic-dark, «MechtaFork Mode 2.0 Dark» -> mode2-dark
    (точка в имени класса CSS ломает селектор .mf-mode-2.0-dark)."""
    return name.lower().replace('mechtafork ', '').replace(' 2.0', '2').replace(' ', '-')


def web_scheme(scheme_dir, name, out):
    """out/web/<id>/<роль>.png и @2x, out/web/<id>.css: переменные --mf-<роль> и класс .mf-<id> на весь сайт."""
    sid = web_id(name)
    d = os.path.join(out, 'web', sid); os.makedirs(d, exist_ok=True)
    lines = [f'/* MechtaFork Cursors {VERSION} - {name}. CC BY 4.0, https://github.com/MechtaFork/Cursors */',
             f'.mf-{sid} {{']
    for key in KEYS:
        frames, _ = load_role(scheme_dir, key)
        n1, hx, hy, a1 = by_size(frames[0], 32)
        n2, _, _, a2 = by_size(frames[0], 64)
        Image.fromarray(a1, 'RGBA').save(os.path.join(d, f'{key}.png'), optimize=True)
        Image.fromarray(a2, 'RGBA').save(os.path.join(d, f'{key}@2x.png'), optimize=True)
        u1, u2 = f'url("{sid}/{key}.png")', f'url("{sid}/{key}@2x.png")'
        lines.append(f'  --mf-{key}: {u1} {hx} {hy}, {CSS[key]};')
        lines.append(f'  --mf-{key}-hd: image-set({u1} 1x, {u2} 2x) {hx} {hy}, {CSS[key]};')
    lines += ['  cursor: var(--mf-arrow); cursor: var(--mf-arrow-hd);', '}',
              f'.mf-{sid} a, .mf-{sid} button, .mf-{sid} [role="button"], .mf-{sid} summary, .mf-{sid} label[for] '
              '{ cursor: var(--mf-link); cursor: var(--mf-link-hd); }',
              f'.mf-{sid} input:not([type]), .mf-{sid} input[type="text"], .mf-{sid} input[type="search"], '
              f'.mf-{sid} input[type="email"], .mf-{sid} input[type="password"], .mf-{sid} textarea, '
              f'.mf-{sid} [contenteditable="true"] {{ cursor: var(--mf-text); cursor: var(--mf-text-hd); }}',
              f'.mf-{sid} :disabled, .mf-{sid} [aria-disabled="true"] '
              '{ cursor: var(--mf-unavailable); cursor: var(--mf-unavailable-hd); }',
              f'.mf-{sid} [aria-busy="true"] {{ cursor: var(--mf-busy); cursor: var(--mf-busy-hd); }}', '']
    css = os.path.join(out, 'web', sid + '.css')
    open(css, 'w', encoding='utf-8', newline='\n').write('\n'.join(lines))
    return css


def web_package(out, names):
    pkg = {'name': 'mechtafork-cursors', 'version': VERSION, 'description':
           f'Windows 11 concept style cursors for websites: {len(names)} schemes, 17 roles, PNG 1x/2x + CSS.',
           'license': 'CC-BY-4.0', 'homepage': 'https://github.com/MechtaFork/Cursors',
           'repository': {'type': 'git', 'url': 'https://github.com/MechtaFork/Cursors.git'},
           'keywords': ['cursor', 'cursors', 'css', 'windows-11', 'ui'], 'files': ['*.css', '*/*.png', 'README.md'],
           'style': 'classic-dark.css'}
    open(os.path.join(out, 'web', 'package.json'), 'w', encoding='utf-8', newline='\n').write(
        json.dumps(pkg, indent=2) + '\n')
    sids = [web_id(n) for n in names]
    readme = ['# MechtaFork Cursors for the web', '',
              'Link a scheme and put its class on `<body>` (or any block):', '',
              '```html', '<link rel="stylesheet" href="node_modules/mechtafork-cursors/classic-dark.css">',
              '<body class="mf-classic-dark">', '```', '',
              'Each scheme also defines CSS variables: `cursor: var(--mf-link-hd)` (1x/2x) or `var(--mf-link)`.',
              'Animated Busy/Working are static here (browsers do not animate cursors).', '',
              'Schemes: ' + ', '.join(f'`{s}`' for s in sids), '', 'License: CC BY 4.0 - MechtaFork.', '']
    open(os.path.join(out, 'web', 'README.md'), 'w', encoding='utf-8', newline='\n').write('\n'.join(readme))


# ---------------- Windows: превью и мастер Inno Setup ----------------
PREVIEW_KEYS = ['arrow', 'link', 'text', 'busy', 'help', 'move']
PV = 56   # размер курсора на превью


def preview_bmp(scheme_dir, path):
    """Две полосы (светлый и тёмный фон) по 6 ролей - картинка для страницы выбора схемы (BMP 24 бит)."""
    W, H = len(PREVIEW_KEYS) * (PV + 8) + 8, 2 * (PV + 8) + 8
    im = Image.new('RGB', (W, H), (240, 240, 240))
    im.paste((44, 46, 56), (0, H // 2, W, H))
    for i, key in enumerate(PREVIEW_KEYS):
        frames, _ = load_role(scheme_dir, key)
        _, _, _, a = by_size(frames[0], 64)
        c = Image.fromarray(a, 'RGBA').resize((PV, PV), Image.LANCZOS)
        for row in (0, 1):
            im.paste(c, (8 + i * (PV + 8), 8 + row * (H // 2) - (4 if row else 0)), c)
    im.save(path, format='BMP')


ISS = r'''; MechtaFork Cursors {ver} - установщик (сгенерирован src/ports.py, не править руками)
[Setup]
AppId={{{{6F1B2C4E-9A7D-4E5B-8C3A-A1E5C0B7D2F4}}
AppName=MechtaFork Cursors
AppVersion={ver}
AppVerName=MechtaFork Cursors {ver}
AppPublisher=MechtaFork
AppPublisherURL=https://github.com/MechtaFork/Cursors
DefaultDirName={{localappdata}}\MechtaFork Cursors
DisableDirPage=yes
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
OutputDir=.
OutputBaseFilename=MechtaFork-Cursors-Setup-{ver}
Compression=lzma2/max
SolidCompression=yes
WizardStyle=modern
UninstallDisplayName=MechtaFork Cursors
VersionInfoVersion={ver}.0

[Languages]
Name: "en"; MessagesFile: "compiler:Default.isl"
Name: "ru"; MessagesFile: "compiler:Languages\Russian.isl"

[CustomMessages]
en.PickTitle=Cursor scheme
en.PickDesc=All {count} schemes are installed. Pick the one to turn on now.
en.Apply=Turn on the selected scheme now
ru.PickTitle=Схема курсоров
ru.PickDesc=Ставятся все {count} схемы. Выбери, какую включить сейчас.
ru.Apply=Включить выбранную схему сейчас

[Files]
{files}
[Registry]
{reg}
[Code]
const
  SPI_SETCURSORS = $57;
  SCHEMES_N = {count};
var
  Page: TWizardPage;
  List: TNewListBox;
  Pic: TBitmapImage;
  ApplyBox: TNewCheckBox;
  Names: array of String;

function SystemParametersInfo(uiAction, uiParam, pvParam, fWinIni: Cardinal): Boolean;
  external 'SystemParametersInfoW@user32.dll stdcall';

function RegNames(i: Integer): String;
begin
  case i of
{regnames}
  end;
end;

function FileOf(i: Integer): String;
begin
  case i of
{fileof}
  end;
end;

procedure ShowPreview(Sender: TObject);
var f: String;
begin
  if List.ItemIndex < 0 then exit;
  f := 'preview' + IntToStr(List.ItemIndex) + '.bmp';
  ExtractTemporaryFile(f);
  Pic.Bitmap.LoadFromFile(ExpandConstant('{{tmp}}\') + f);
end;

function PickedIndex(): Integer;
var want: String; i: Integer;
begin
  Result := 0;
  want := Lowercase(ExpandConstant('{{param:SCHEME|Classic Dark}}'));
  for i := 0 to SCHEMES_N - 1 do
    if (Lowercase(Names[i]) = want) or (Lowercase(Names[i]) = 'mechtafork ' + want) then Result := i;
end;

procedure InitializeWizard();
var i: Integer;
begin
  SetArrayLength(Names, SCHEMES_N);
{names}
  Page := CreateCustomPage(wpWelcome, CustomMessage('PickTitle'), CustomMessage('PickDesc'));
  List := TNewListBox.Create(Page);
  List.Parent := Page.Surface;
  List.SetBounds(0, 0, ScaleX(190), Page.SurfaceHeight - ScaleY(28));
  for i := 0 to SCHEMES_N - 1 do List.Items.Add(Copy(Names[i], 12, 100));
  List.OnClick := @ShowPreview;
  Pic := TBitmapImage.Create(Page);
  Pic.Parent := Page.Surface;
  Pic.SetBounds(ScaleX(200), 0, Page.SurfaceWidth - ScaleX(200), Page.SurfaceHeight - ScaleY(28));
  Pic.Stretch := True;
  Pic.BackColor := clWhite;
  ApplyBox := TNewCheckBox.Create(Page);
  ApplyBox.Parent := Page.Surface;
  ApplyBox.SetBounds(0, Page.SurfaceHeight - ScaleY(20), Page.SurfaceWidth, ScaleY(20));
  ApplyBox.Caption := CustomMessage('Apply');
  ApplyBox.Checked := not WizardSilent() or (ExpandConstant('{{param:NOAPPLY|0}}') = '0');
  List.ItemIndex := PickedIndex();
  ShowPreview(nil);
end;

procedure ApplyScheme(idx: Integer);
var k: Integer; dir: String;
begin
  dir := ExpandConstant('{{app}}\') + Names[idx] + '\';
  for k := 0 to 16 do
    RegWriteExpandStringValue(HKCU, 'Control Panel\Cursors', RegNames(k), dir + FileOf(k));
  RegWriteStringValue(HKCU, 'Control Panel\Cursors', '', Names[idx]);
  RegWriteDWordValue(HKCU, 'Control Panel\Cursors', 'Scheme Source', 1);
  SystemParametersInfo(SPI_SETCURSORS, 0, 0, 3);
end;

procedure CurStepChanged(CurStep: TSetupStep);
begin
  if (CurStep = ssPostInstall) and ApplyBox.Checked then ApplyScheme(List.ItemIndex);
end;

procedure CurUninstallStepChanged(CurUninstallStep: TUninstallStep);
var cur: String; k: Integer;
begin
  if CurUninstallStep <> usUninstall then exit;
  if RegQueryStringValue(HKCU, 'Control Panel\Cursors', '', cur) and ((Pos('MechtaFork', cur) = 1) or (Pos('MechtaFork', cur) = 1)) then
  begin
    for k := 0 to 16 do RegWriteStringValue(HKCU, 'Control Panel\Cursors', RegNames(k), '');
    RegWriteStringValue(HKCU, 'Control Panel\Cursors', '', '');
    RegWriteDWordValue(HKCU, 'Control Panel\Cursors', 'Scheme Source', 0);
    SystemParametersInfo(SPI_SETCURSORS, 0, 0, 3);
  end;
end;
'''


def iss_text(names):
    """Сценарий Inno Setup на схемы names (папки - соседи папки installer, превью previewN.bmp рядом со сценарием)."""
    files, reg, nm = [], [], []
    for i, name in enumerate(names):
        files.append(f'Source: "preview{i}.bmp"; Flags: dontcopy')
        for key in KEYS:
            files.append(f'Source: "..\\{name}\\{FILES[key]}"; DestDir: "{{app}}\\{name}"')
        paths = ','.join(f'{{app}}\\{name}\\{FILES[k]}' for k in KEYS)
        reg.append(f'Root: HKCU; Subkey: "Control Panel\\Cursors\\Schemes"; ValueType: expandsz; '
                   f'ValueName: "{name}"; ValueData: "{paths}"; Flags: uninsdeletevalue')
        nm.append(f"  Names[{i}] := '{name}';")
    regnames = '\n'.join(f"    {k}: Result := '{r}';" for k, r in enumerate(REG))
    fileof = '\n'.join(f"    {k}: Result := '{FILES[key]}';" for k, key in enumerate(KEYS))
    return ISS.format(ver=VERSION, files='\n'.join(files) + '\n', reg='\n'.join(reg) + '\n', count=len(names),
                      regnames=regnames, fileof=fileof, names='\n'.join(nm))


def installer_iss(out, names):
    """out/installer/MechtaFork-Cursors.iss + previewN.bmp; пути к схемам - относительно out."""
    d = os.path.join(out, 'installer'); os.makedirs(d, exist_ok=True)
    for i, name in enumerate(names):
        preview_bmp(os.path.join(out, name), os.path.join(d, f'preview{i}.bmp'))
    p = os.path.join(d, 'MechtaFork-Cursors.iss')
    open(p, 'w', encoding='utf-8-sig', newline='\r\n').write(iss_text(names))
    return p


ISCC = os.path.join(os.environ.get('LOCALAPPDATA', ''), 'Programs', 'Inno Setup 6', 'ISCC.exe')


def compile_installer(iss):
    """ISCC без окна; его вывод (строки «Compressing: <файл>» - что легло в установщик) - в iscc.log рядом. Путь к .exe."""
    import subprocess
    d = os.path.dirname(iss)
    r = subprocess.run([ISCC, iss], capture_output=True, text=True, cwd=d, creationflags=0x08000000)   # CREATE_NO_WINDOW
    open(os.path.join(d, 'iscc.log'), 'w', encoding='utf-8', newline='\n').write(r.stdout + r.stderr)
    if r.returncode: raise RuntimeError('ISCC: ' + (r.stdout + r.stderr)[-2000:])
    return os.path.join(d, f'MechtaFork-Cursors-Setup-{VERSION}.exe')


def iscc_packed(d):
    """Файлы, которые ISCC положил в установщик (по iscc.log в папке d): пути относительно папки над installer."""
    base = os.path.dirname(os.path.abspath(d))
    res = []
    for line in open(os.path.join(d, 'iscc.log'), encoding='utf-8'):
        line = line.strip()
        if line.startswith('Compressing: '):
            res.append(os.path.relpath(line[len('Compressing: '):], base).replace(os.sep, '/'))
    return res


def store_manifests(out, exe):
    """winget (3 файла) и Scoop по готовому установщику: адрес выпуска GitHub v<VERSION>, sha256 файла."""
    sha = hashlib.sha256(open(exe, 'rb').read()).hexdigest().upper()
    n = len(schemes(out))   # 24 в 1.3.0, с Mode 2.0 - 29
    url = f'https://github.com/MechtaFork/Cursors/releases/download/v{VERSION}/{os.path.basename(exe)}'
    w = os.path.join(out, 'installer', 'winget', 'manifests', 'm', 'MechtaFork', 'Cursors', VERSION)   # буква = первая буква издателя
    os.makedirs(w, exist_ok=True)
    head = f'PackageIdentifier: MechtaFork.Cursors\nPackageVersion: {VERSION}\n'
    open(os.path.join(w, 'MechtaFork.Cursors.yaml'), 'w', newline='\n').write(
        head + 'DefaultLocale: en-US\nManifestType: version\nManifestVersion: 1.6.0\n')
    open(os.path.join(w, 'MechtaFork.Cursors.installer.yaml'), 'w', newline='\n').write(
        head + 'InstallerType: inno\nScope: user\nInstallModes:\n- interactive\n- silent\nInstallers:\n'
        f'- Architecture: neutral\n  InstallerUrl: {url}\n  InstallerSha256: {sha}\n'
        'ManifestType: installer\nManifestVersion: 1.6.0\n')
    open(os.path.join(w, 'MechtaFork.Cursors.locale.en-US.yaml'), 'w', newline='\n').write(
        head + 'PackageLocale: en-US\nPublisher: MechtaFork\nPackageName: MechtaFork Cursors\nLicense: CC-BY-4.0\n'
        'PackageUrl: https://github.com/MechtaFork/Cursors\n'
        f'ShortDescription: Windows 11 concept style cursor schemes - {n} schemes, 17 roles, up to 256 px, animated.\n'
        'Tags:\n- cursors\n- customization\n- windows-11\nManifestType: defaultLocale\nManifestVersion: 1.6.0\n')
    scoop = {'version': VERSION, 'description': f'Windows 11 concept style cursor schemes ({n} schemes, 17 roles).',
             'homepage': 'https://github.com/MechtaFork/Cursors', 'license': 'CC-BY-4.0', 'url': url,
             'hash': sha.lower(),
             'installer': {'script': ['Start-Process "$dir\\$fname" -ArgumentList "/VERYSILENT","/SUPPRESSMSGBOXES"'
                                      ' -Wait']},
             'uninstaller': {'script': ['$u = "$env:LOCALAPPDATA\\MechtaFork Cursors\\unins000.exe"',
                                        'if (Test-Path $u) { Start-Process $u -ArgumentList "/VERYSILENT" -Wait }']}}
    s = os.path.join(out, 'installer', 'scoop'); os.makedirs(s, exist_ok=True)
    open(os.path.join(s, 'mechtafork-cursors.json'), 'w', newline='\n').write(json.dumps(scoop, indent=2) + '\n')
    return w, s


def schemes(out):
    return sorted(n for n in os.listdir(out) if os.path.exists(os.path.join(out, n, 'install.inf')))


def main(out):
    out = os.path.abspath(out)   # ISCC запускается из папки installer: относительный путь к .iss там не найдётся
    names = schemes(out)
    for name in names:
        sd = os.path.join(out, name)
        linux_theme(sd, name, out)
        mac = os.path.join(out, 'macos'); os.makedirs(mac, exist_ok=True)
        open(os.path.join(mac, name + '.cape'), 'wb').write(cape_bytes(sd, name))
        web_scheme(sd, name, out)
        print(name, 'ok')
    web_package(out, names)
    iss = installer_iss(out, names)
    if os.path.exists(ISCC):   # сборка установщика и манифестов winget/Scoop
        exe = compile_installer(iss)
        print(exe, store_manifests(out, exe))
    for sub in ('linux', 'macos'):   # архивы выпуска: все темы Linux одним zip, все .cape одним zip
        import zipfile
        z = os.path.join(out, f'MechtaFork-Cursors-{sub}-{VERSION}.zip')
        with zipfile.ZipFile(z, 'w', zipfile.ZIP_DEFLATED) as zf:
            for f in sorted(os.listdir(os.path.join(out, sub))):
                if f.endswith(('.tar.gz', '.cape')): zf.write(os.path.join(out, sub, f), f)
        print(z)


if __name__ == '__main__':
    main(sys.argv[1])
