# Мутанты: каждый ломает одно место сборки, законы tests/ должны покраснеть.
#   uv run --no-project --with skia-python --with numpy --with "pillow>=11.3" --with pytest python -I tools/mutate.py
import os, subprocess, sys
sys.stdout.reconfigure(encoding='utf-8')
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MUTANTS = [
    ('порядок INF наоборот', 'src/build.py', "order = [k for _, k, _, _ in roles]", "order = [k for _, k, _, _ in roles][::-1]"),
    ('точка клика мимо', 'src/build.py', "hx, hy = min(n - 1, round(hot[0] * s))", "hx, hy = min(n - 1, round(hot[0] * s) + n // 3)"),
    ('без подгонки под холст', 'src/build.py', "        if not sides: return k, org, hot", "        return k, org, hot"),
    ('анимация Mouse X как PNG', 'src/build.py', "int(1000 * RATE / 60)), 5", "int(1000 * RATE / 60)), 1"),
    ('прозрачность забыта', 'src/scheme.py', "        if alpha < 1.0:  # прозрачные", "        if False:  # прозрачные"),
    ('пределы краски наоборот', 'src/build.py', "return float(min(INK_CLAMP[1], max(INK_CLAMP[0],", "return float(max(INK_CLAMP[1], min(INK_CLAMP[0],"),
    ('кадр .ani потерян', 'src/build.py', "b''.join(chunk(b'icon', f) for f in frames_cur)", "b''.join(chunk(b'icon', f) for f in frames_cur[1:])"),
    ('BMP не перевёрнут', 'src/build.py', "xor = a[::-1].tobytes()", "xor = a.tobytes()"),
    ('видимость без фона', 'src/build.py', "> VISIBLE_DL", "> -1000"),
    ('размер без цели', 'src/build.py', "nk = k * target / m", "nk = k"),
    ('Plain с «A»', 'src/build.py', "st = Style(dark, brand, alpha); st.ring_A = ring_a", "st = Style(dark, brand, alpha)"),
    ('Plain меряется без «A»', 'src/build.py', "if alpha < 1.0 or not ring_a else st", "if alpha < 1.0 else st"),
    ('пиксели 48 от 32', 'src/build.py', "step = n // 32 if n % 32 == 0 else", "step = n // 32 if True else"),
    ('xcursor без премножения', 'src/ports.py', "rgb = (f[:, :, :3] * al + 127) // 255", "rgb = f[:, :, :3]"),
    ('xcursor без 24', 'src/ports.py', "XC_SIZES = [24, 32, 48, 64, 96, 128]", "XC_SIZES = [32, 48, 64, 96, 128]"),
    ('ссылка X11 в пустоту', 'src/ports.py', "add(f'{tid}/cursors/{alias}', link=main)", "add(f'{tid}/cursors/{alias}', link=alias)"),
    ('кадры .cape не столбиком', 'src/ports.py', "reps.append(tiff(np.vstack([i[3] for i in imgs])))", "reps.append(tiff(imgs[0][3]))"),
    ('CSS точка клика 2x', 'src/ports.py', "lines.append(f'  --mf-{key}: {u1} {hx} {hy}, {CSS[key]};')", "lines.append(f'  --mf-{key}: {u1} {hx * 2} {hy * 2}, {CSS[key]};')"),
    ('установщик: порядок значений', 'src/ports.py', "for k, r in enumerate(REG))", "for k, r in enumerate(REG[::-1]))"),
    # 30.11: README и install.inf (tests/test_docs.py); пятое поле - закон, который должен упасть
    ('RU README без площадки', 'README.ru.md', "| [npm](https://www.npmjs.com/package/mechtafork-cursors) | PNG + CSS для сайтов |", "", 'test_readme_same_sites_in_both'),
    ('ссылка itch.io по http', 'README.md', "[itch.io](https://mechtafork", "[itch.io](http://mechtafork", 'test_readme_same_sites_in_both'),
    ('битая разметка ссылки', 'README.md', "[set](https://www.rw-designer.com/cursor-set/mechtafork-brand-acid)", "[set]((https://www.rw-designer.com/cursor-set/mechtafork-brand-acid)", 'test_readme_'),
    ('в README ссылка на Steam', 'README.md', "![All schemes](preview/compare-all-mousex.png)", "![All schemes](preview/compare-all-mousex.png) Mouse X: https://steam" + "community.com/sharedfiles/filedetails/?id=3847655207", 'test_no_steam_links'),
    ('список Мастерской уходит на GitHub', 'tools/publish.conf', "DROP_PATHS=(docs/mousex-workshop-ids.md)", "DROP_PATHS=()", 'test_no_steam_links'),
    ('версия README отстала', 'README.md', "badge/status-1.3.0-", "badge/status-1.2.0-", 'test_readme_version_matches_code'),
    ('значки в две строки', 'README.ru.md', " [![Built with Claude Code]", chr(10) + "[![Built with Claude Code]", 'test_readme_header_rules'),
    ('INF: папка не Cursors', 'src/build.py', 'CUR_DIR     = "Cursors' + chr(92) + '{name}"', 'CUR_DIR     = "Cursor' + chr(92) + '{name}"', 'test_inf_'),
    ('INF: не в папку Windows', 'src/build.py', 'Scheme.Cur = 10,"%CUR_DIR%"', 'Scheme.Cur = 11,"%CUR_DIR%"', 'test_inf_'),
    ('INF: файл не копируется', 'src/build.py', "files = NL.join(FILES[k] for k in order)", "files = NL.join(FILES[k] for k in order[1:])", 'test_inf_'),
    ('INF: имя схемы в реестре другое', 'src/build.py', 'Schemes","%SCHEME_NAME%"', 'Schemes","%CUR_DIR%"', 'test_inf_'),
]
killed = 0
for title, rel, old, new, *expect in MUTANTS:
    p = os.path.join(ROOT, rel)
    src = open(p, encoding='utf-8', newline='').read()
    assert src.count(old) == 1, (title, old)
    try:
        open(p, 'w', encoding='utf-8', newline='').write(src.replace(old, new))
        r = subprocess.run([sys.executable, '-I', '-m', 'pytest', '-x', '-q', '-p', 'no:cacheprovider', '-rf', 'tests'],
                           cwd=ROOT, capture_output=True, text=True)
    finally:
        open(p, 'w', encoding='utf-8', newline='').write(src)
    dead = r.returncode != 0 and all(f'::{e}' in r.stdout for e in expect)   # упал ровно нужный закон
    killed += dead
    print(('убит   ' if dead else 'ЖИВ    ') + title, flush=True)
print(f'{killed}/{len(MUTANTS)} убито')
sys.exit(0 if killed == len(MUTANTS) else 1)
