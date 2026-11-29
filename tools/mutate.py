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
    ('CSS точка клика 2x', 'src/ports.py', "lines.append(f'  --alx-{key}: {u1} {hx} {hy}, {CSS[key]};')", "lines.append(f'  --alx-{key}: {u1} {hx * 2} {hy * 2}, {CSS[key]};')"),
    ('установщик: порядок значений', 'src/ports.py', "for k, r in enumerate(REG))", "for k, r in enumerate(REG[::-1]))"),
]
killed = 0
for title, rel, old, new in MUTANTS:
    p = os.path.join(ROOT, rel)
    src = open(p, encoding='utf-8', newline='').read()
    assert src.count(old) == 1, (title, old)
    try:
        open(p, 'w', encoding='utf-8', newline='').write(src.replace(old, new))
        r = subprocess.run([sys.executable, '-I', '-m', 'pytest', '-x', '-q', '-p', 'no:cacheprovider', 'tests'],
                           cwd=ROOT, capture_output=True, text=True)
    finally:
        open(p, 'w', encoding='utf-8', newline='').write(src)
    dead = r.returncode != 0
    killed += dead
    print(('убит   ' if dead else 'ЖИВ    ') + title, flush=True)
print(f'{killed}/{len(MUTANTS)} убито')
sys.exit(0 if killed == len(MUTANTS) else 1)
