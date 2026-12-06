# Отпечатки 24 схем выпуска 1.3.0 (tests/golden-1.3.0.json) - для закона «Mode 2.0 не тронул старые схемы».
#   release: sha256 каждого файла 24 папок выпуска (out/ сборки 1.3.0 от 05.12; пересборка кодом main 825b3ab 06.12 дала
#            те же байты .cur/.ani/install.inf/README.txt);
#   fixture: те же отпечатки четырёх схем, как их собирает фикстура tests (без поправки краски) - кодом main 825b3ab.
# Скин Mouse X: в AVIF анимации лежит время создания (mvhd/tkhd/mdhd) - его обнуляем перед отпечатком.
# README.txt схемы: первая строка «<схема> <версия> - MechtaFork Cursors» - версию выпуска (2.0.0 с 06.12) приводим к 1.3.0,
#   остальные байты README должны совпасть.
#   uv run --no-project --with skia-python --with numpy --with "pillow>=11.3" python -I tools/golden_v130.py <src main> <out 1.3.0> <tmp>
import hashlib, json, os, re, struct, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CURSOR_FILES = ('.cur', '.ani', '.inf', '.txt')


def no_avif_time(data):
    """Скин .curskin (или любой файл) с обнулёнными временами в коробках mvhd/tkhd/mdhd AVIF."""
    b = bytearray(data)
    for box in (b'mvhd', b'tkhd', b'mdhd'):
        i = b.find(box)
        while i != -1:
            ver = b[i + 4]
            n = 8 if ver == 1 else 4
            b[i + 8:i + 8 + 2 * n] = bytes(2 * n)     # creation_time, modification_time
            i = b.find(box, i + 1)
    return bytes(b)


VER_LINE = re.compile(rb' \d+\.\d+\.\d+ - MechtaFork Cursors \(')


def as_v130(data):
    """README.txt схемы с версией 1.3.0 вместо нынешней (только в первой строке, один раз)."""
    return VER_LINE.sub(b' 1.3.0 - MechtaFork Cursors (', data, count=1)


def digest(path):
    data = open(path, 'rb').read()
    if path.endswith('.curskin'): data = no_avif_time(data)
    if path.endswith('README.txt'): data = as_v130(data)
    return hashlib.sha256(data).hexdigest()


def scheme_digests(out, names):
    res = {}
    for name in names:
        d = os.path.join(out, name)
        for f in sorted(os.listdir(d)):
            if f.endswith(CURSOR_FILES): res[f'{name}/{f}'] = digest(os.path.join(d, f))
        res[f'MouseX/{name}/skin.curskin'] = digest(os.path.join(out, 'MouseX', name, 'skin.curskin'))
    return res


def fixture_build(out):
    """Как фикстура built в tests/test_laws.py: Classic Dark, Clear Light, Brand Solid, Classic Dark Plain."""
    import build as Bd, brand_scheme as BR
    names = []
    for brand, dark, alpha, name in (Bd.SCHEMES[0], Bd.SCHEMES[4]):
        Bd.build_scheme(out, brand, dark, alpha, name); names.append(name)
    name, style, pal = BR.SCHEMES[0]
    BR.apply(style, pal)
    Bd.build_scheme(out, True, True, 1.0, name, roles=BR.ROLES, brand_family=True); names.append(name)
    brand, dark, alpha, name = Bd.PLAIN[0]
    Bd.build_scheme(out, brand, dark, alpha, name, ring_a=False); names.append(name)
    return names


if __name__ == '__main__':
    src, rel, tmp = sys.argv[1:4]
    sys.path.insert(0, src)
    import build as Bd, brand_scheme as BR
    old = [n for *_, n in Bd.SCHEMES + Bd.PLAIN] + [n for n, _, _ in BR.SCHEMES]
    assert len(old) == 24
    golden = {'release': scheme_digests(rel, old), 'fixture': scheme_digests(tmp, fixture_build(tmp))}
    p = os.path.join(ROOT, 'tests', 'golden-1.3.0.json')
    open(p, 'w', encoding='utf-8', newline='\n').write(json.dumps(golden, indent=1, sort_keys=True) + '\n')
    print(p, len(golden['release']), len(golden['fixture']))
