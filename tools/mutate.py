# Мутанты: каждый ломает одно место сборки, законы tests/ должны покраснеть.
#   uv run --no-project --with skia-python --with numpy --with "pillow>=11.3" --with pytest python -I tools/mutate.py
import os, subprocess, sys
sys.stdout.reconfigure(encoding='utf-8')
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
M2 = 'tests/test_mode2.py'
REL = 'tests/test_release.py'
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
    ('Plain с «A»', 'src/build.py', "st = make(alpha); st.ring_A = ring_a", "st = make(alpha)"),
    ('Plain меряется без «A»', 'src/build.py', "if alpha < 1.0 or not ring_a else st", "if alpha < 1.0 else st"),
    ('пиксели 48 от 32', 'src/build.py', "step = n // 32 if n % 32 == 0 else", "step = n // 32 if True else"),
    ('xcursor без премножения', 'src/ports.py', "rgb = (f[:, :, :3] * al + 127) // 255", "rgb = f[:, :, :3]"),
    ('xcursor без 24', 'src/ports.py', "XC_SIZES = [24, 32, 48, 64, 96, 128]", "XC_SIZES = [32, 48, 64, 96, 128]"),
    ('ссылка X11 в пустоту', 'src/ports.py', "add(f'{tid}/cursors/{alias}', link=main)", "add(f'{tid}/cursors/{alias}', link=alias)"),
    ('кадры .cape не столбиком', 'src/ports.py', "reps.append(tiff(np.vstack([i[3] for i in imgs])))", "reps.append(tiff(imgs[0][3]))"),
    ('CSS точка клика 2x', 'src/ports.py', "lines.append(f'  --mf-{key}: {u1} {hx} {hy}, {CSS[key]};')", "lines.append(f'  --mf-{key}: {u1} {hx * 2} {hy * 2}, {CSS[key]};')"),
    ('установщик: порядок значений', 'src/ports.py', "for k, r in enumerate(REG))", "for k, r in enumerate(REG[::-1]))"),
    # 30.11: README и install.inf (tests/test_docs.py); пятое поле - закон, который должен упасть
    ('RU README без площадки', 'README.ru.md', "| [npm](https://www.npmjs.com/package/mechtafork-cursors) | скоро: PNG + CSS для сайтов, пакет переезжает на новое имя |", "", 'test_readme_same_sites_in_both'),
    ('ссылка itch.io по http', 'README.md', "[itch.io](https://mechtafork", "[itch.io](http://mechtafork", 'test_readme_same_sites_in_both'),
    ('битая разметка ссылки', 'README.md', "[set](https://www.rw-designer.com/cursor-set/mechtafork-brand-acid)", "[set]((https://www.rw-designer.com/cursor-set/mechtafork-brand-acid)", 'test_readme_'),
    ('в README ссылка на Steam', 'README.md', "![All schemes](preview/compare-all-mousex.png)", "![All schemes](preview/compare-all-mousex.png) Mouse X: https://steam" + "community.com/sharedfiles/filedetails/?id=3847655207", 'test_no_steam_links'),
    ('список Мастерской уходит на GitHub', 'tools/publish.conf', "DROP_PATHS=(docs/mousex-workshop-ids.md)", "DROP_PATHS=()", 'test_no_steam_links'),
    ('версия README отстала', 'README.md', "badge/status-2.0.0-", "badge/status-1.3.0-", 'test_readme_version_matches_code'),
    ('значки в две строки', 'README.ru.md', " [![Built with Claude Code]", chr(10) + "[![Built with Claude Code]", 'test_readme_header_rules'),
    ('INF: папка не Cursors', 'src/build.py', 'CUR_DIR     = "Cursors' + chr(92) + '{name}"', 'CUR_DIR     = "Cursor' + chr(92) + '{name}"', 'test_inf_'),
    ('INF: не в папку Windows', 'src/build.py', 'Scheme.Cur = 10,"%CUR_DIR%"', 'Scheme.Cur = 11,"%CUR_DIR%"', 'test_inf_'),
    ('INF: файл не копируется', 'src/build.py', "files = NL.join(FILES[k] for k in order)", "files = NL.join(FILES[k] for k in order[1:])", 'test_inf_'),
    ('INF: имя схемы в реестре другое', 'src/build.py', 'Schemes","%SCHEME_NAME%"', 'Schemes","%CUR_DIR%"', 'test_inf_'),
    # 06.12 Mode 2.0: шестое поле - файл законов; гоняется только закон из пятого поля (-k), он и должен упасть
    ('Mode2: роль потеряна', 'src/mode2.py', "for title, key, _, hs in S.ROLES]", "for title, key, _, hs in S.ROLES[:-1]]",
     'test_mode2_all_roles_inf_and_version', M2),
    ('Mode2: в README.txt старая версия', 'src/build.py', "HOWTO.format(name=name, ver=VERSION)",
     "HOWTO.format(name=name, ver='1.3.0' if look else VERSION)", 'test_mode2_all_roles_inf_and_version', M2),
    ('Mode2: битый заголовок BMP', 'src/build.py', "hdr = struct.pack('<IiiHHIIiiII', 40,", "hdr = struct.pack('<IiiHHIIiiII', 41,",
     'test_mode2_windows_loads_every_file', M2),
    # у Mode 2.0 кадры с PNG и так влезают в предел - ломаем оба места: без PNG внутри и без обрезки размеров
    ('Mode2: кадр .ani без предела', 'src/build.py',
     ("PNG_FROM = 64   #", "if max(map(len, frames)) <= ANI_FRAME_MAX or len(ani_sizes) == 1: break"),
     ("PNG_FROM = 999   #", "break"), 'test_mode2_ani_frames_fit', M2),
    ('Mode2: точки клика переставлены', 'src/mode2.py', "ROLES = [(title, key, FNS[key], hs) for", "ROLES = [(title, key, FNS[key], hs[::-1]) for",
     'test_mode2_hotspots_and_edges', M2),
    ('Mode2: крупнее цели', 'src/build.py', "norm_k(fn, st_m, key, hs, TARGET[key], pixel)",
     "norm_k(fn, st_m, key, hs, TARGET[key] * (1.12 if look else 1), pixel)", 'test_mode2_sizes_like_old_schemes', M2),
    ('Mode2: обводка цвета тела', 'src/mode2.py', "edge=CREAM_INK, ow=0.85, mark=AMBER, mark_edge=DEEP",
     "edge=TEAL_HI, ow=0.85, mark=AMBER, mark_edge=DEEP", 'test_mode2_contrast_pairs', M2),
    ('Mode2: «?» без своей обводки', 'src/mode2.py', "    S.solid(c, st.marks(), q, s, flat(st.mark), corner=0)",
     "    S.solid(c, st, q, s, flat(st.mark), corner=0)", 'test_mode2_shape_visible_on_dark_and_light', M2),
    ('Mode2: развилка шире кольца', 'src/mode2.py', "FORK_H, FORK_W = 8.2, 1.5", "FORK_H, FORK_W = 10.4, 1.5",
     'test_mode2_fork_inside_busy_ring', M2),
    ('Mode2: кольцо без развилки', 'src/mode2.py', "    if st.ring_A and st.ring_mark == 'fork':", "    if False:",
     'test_mode2_fork_inside_busy_ring', M2),
    ('Mode2: диагонали наоборот', 'src/mode2.py', "'nwse': r_nwse, 'nesw': r_nesw", "'nwse': r_nesw, 'nesw': r_nwse",
     'test_mode2_mousex_skins', M2),
    ('старая Classic Dark изменилась', 'src/scheme.py', "self.edge = rgb((0xd4, 0xd4, 0xd9))", "self.edge = rgb((0xd4, 0xd4, 0xda))",
     'test_old_schemes_unchanged_fixture_build', M2),
    ('отпечаток с временем AVIF', 'tools/golden_v130.py', "b[i + 8:i + 8 + 2 * n] = bytes(2 * n)", "pass",
     'test_golden_digest_ignores_only_avif_time', M2),
    ('веб: точка в классе CSS', 'src/ports.py', "replace(' 2.0', '2')", "replace(' 2.0', ' 2.0')", 'test_web_id_and_ports', M2),
    ('установщик: всегда 24 схемы', 'src/ports.py', "en.PickDesc=All {count} schemes", "en.PickDesc=All 24 schemes",
     'test_web_id_and_ports', M2),
    ('Mode2: прозрачность забыта', 'src/mode2.py', "        if alpha < 1.0:   # прозрачное тело", "        if False:   # прозрачное тело",
     'test_style2_variant_branches', M2),
    # 06.12 выпуск 2.0.0: законы tests/test_release.py (out/ - полная сборка) и сборка установщика с Mode 2.0
    ('перенос отстал от сборки', 'src/ports.py', "VERSION = '2.0.0'", "VERSION = '1.9.0'", 'test_versions_agree', REL),
    ('CHANGELOG без даты выпуска', 'CHANGELOG.md', "## 2.0.0 - 2026-12-06", "## 2.0.0 - unreleased", 'test_versions_agree', REL),
    ('README без новой версии в ссылке', 'README.ru.md', "releases/tag/v2.0.0)", "releases/tag/v1.3.0)", 'test_versions_agree', REL),
    ('отпечаток 1.3.0 не прощает версию', 'tools/golden_v130.py', "    if path.endswith('README.txt'): data = as_v130(data)" + chr(10), "",
     'test_old_schemes_unchanged_fixture_build', M2),
    ('отпечаток прощает весь README', 'tools/golden_v130.py', "VER_LINE.sub(b' 1.3.0 - MechtaFork Cursors (', data, count=1)",
     "VER_LINE.sub(b' 1.3.0 - MechtaFork Cursors (', data, count=1).replace(b'Instal', b'Install').replace(b'Installl', b'Install')",
     'test_golden_readme_only_version', REL),
    ('установщик без Mode 2.0', 'src/ports.py', "if os.path.exists(os.path.join(out, n, 'install.inf')))",
     "if os.path.exists(os.path.join(out, n, 'install.inf')) and ' 2.0 ' not in n)", 'test_release_installer_all_schemes', REL),
    ('установщик: журнал ISCC тихий', 'src/ports.py', "subprocess.run([ISCC, iss],", "subprocess.run([ISCC, '/Q', iss],",
     'test_installer_compiles_with_mode2', M2),
    ('установщик: превью не у всех', 'src/ports.py', "        files.append(f'Source: \"preview{i}.bmp\"; Flags: dontcopy')",
     "        if i < 4: files.append(f'Source: \"preview{i}.bmp\"; Flags: dontcopy')", 'test_installer_compiles_with_mode2', M2),
    ('в коде схема, которой нет в zip', 'src/build.py', "('Rose', 1.0, 'MechtaFork Mode 2.0 Rose')",
     "('Rose', 1.0, 'MechtaFork Mode 2.0 Pink')", 'test_release_zips_exact', REL),
    ('RU README: Mode 2.0 без строки', 'README.ru.md', "| Mode 2.0 Rose | скоро |" + chr(10), "", 'test_readme_same_sites_in_both'),
    ('npm без пометки «скоро»', 'README.md', "| soon: PNG + CSS for websites,", "| PNG + CSS for websites,", 'test_readme_same_sites_in_both'),
    ('набор RW выложен, а в README «скоро»', 'docs/rw-designer-sets.md', "- https://www.rw-designer.com/cursor-set/mechtafork-brand-acid",
     "- https://www.rw-designer.com/cursor-set/mechtafork-brand-acid" + chr(10) + "- https://www.rw-designer.com/cursor-set/mechtafork-mode-2-0-rose",
     'test_readme_scheme_links_match_code_and_docs'),
]
NOPYC = os.path.join(os.environ.get('TEMP', ROOT), 'cursors-mutants-nopyc')   # пустая: с -B туда ничего не пишется
only = sys.argv[1] if len(sys.argv) > 1 else ''   # mode2 / release - только мутанты test_mode2.py / test_release.py, иначе часть названия
killed = total = 0
for title, rel, old, new, *rest in MUTANTS:
    expect, target = rest[:1], (rest[1] if len(rest) > 1 else None)
    if only and not (only == 'mode2' and target == M2) and not (only == 'release' and target == REL) and only not in title: continue
    total += 1
    p = os.path.join(ROOT, rel)
    src = open(p, encoding='utf-8', newline='').read()
    olds, news = (old, new) if isinstance(old, tuple) else ((old,), (new,))   # несколько мест одного файла
    mut = src
    for o, n in zip(olds, news):
        assert mut.count(o) == 1, (title, o)
        mut = mut.replace(o, n)
    try:
        open(p, 'w', encoding='utf-8', newline='').write(mut)
        args = [target, '-k', expect[0]] if target else ['-x', 'tests']
        # -B и пустой pycache_prefix: старый .pyc не подменяет мутанта (06.12: '2.0.0' -> '1.9.0' той же длины выжил)
        r = subprocess.run([sys.executable, '-I', '-B', '-X', 'pycache_prefix=' + NOPYC, '-m', 'pytest', '-q', '-p', 'no:cacheprovider', '-rf'] + args,
                           cwd=ROOT, capture_output=True, text=True)
    finally:
        open(p, 'w', encoding='utf-8', newline='').write(src)
    dead = r.returncode != 0 and all(f'::{e}' in r.stdout for e in expect)   # упал ровно нужный закон
    killed += dead
    print(('убит   ' if dead else 'ЖИВ    ') + title, flush=True)
print(f'{killed}/{total} убито')
sys.exit(0 if killed == total else 1)
