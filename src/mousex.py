# Скин для Mouse X (Steam, app 4255580): файл skin.curskin.
# Формат разобран по скину из Мастерской (28.11): protobuf
#   1: skin { 1: имя; 4: роль { 1: имя роли (как Qt::CursorShape); 2: { 1: данные; 2: тип (1 PNG, 5 AVIF-анимация);
#                                3: { 1: x, 2: y - точка клика долей размера (float) } } } }
#   6: 1 - сглаживание (поле 4: 1 образца - «только чтение», см. curskin).
import io, struct
import numpy as np
from PIL import Image

SIZE = 128
# роль Windows -> роль Mouse X (в Qt нет пера, места и человека - они не переносятся)
ROLE = {'arrow': 'ARROW', 'help': 'WHATSTHIS', 'working': 'BUSY', 'busy': 'WAIT', 'precision': 'CROSS',
        'text': 'IBEAM', 'unavailable': 'FORBIDDEN', 'ns': 'SIZE_VERTICAL', 'we': 'SIZE_HORIZONTAL',
        'nwse': 'SIZE_BDIAGONAL', 'nesw': 'SIZE_FDIAGONAL', 'move': 'SIZE_ALL', 'link': 'POINTING_HAND'}
# Диагонали в Mouse X наоборот, чем в Qt: SIZE_FDIAGONAL - «/» (↗↙), SIZE_BDIAGONAL - «\» (↖↘). Проверено по скину
# Мастерской 3742890741 (29.11, Алексей: «наискосок перепутаны»); до 1.2.0 включительно было по Qt - перепутано.

def _varint(n):
    out = b''
    while True:
        b = n & 0x7f; n >>= 7
        if n: out += bytes([b | 0x80])
        else: return out + bytes([b])

def _bytes(field, data): return _varint(field << 3 | 2) + _varint(len(data)) + data
def _int(field, v): return _varint(field << 3) + _varint(v)
def _f32(field, v): return _varint(field << 3 | 5) + struct.pack('<f', v)

# 28.11 ночь проверено в превью Mouse X: точки в углах холста (альфа 4 и 32) размер не меняют - Mouse X поля
# не обрезает, картинка рисуется целым холстом. Разница в размерах на глаз - от видимости обводки на тёмном фоне.
def _pil(a):  # BGRA без премножения -> RGBA
    return Image.fromarray(np.ascontiguousarray(a[:, :, [2, 1, 0, 3]]), 'RGBA')

def png(a):
    b = io.BytesIO(); _pil(a).save(b, 'PNG', optimize=True); return b.getvalue()

def avif(frames, ms):
    ims = [_pil(a) for a in frames]
    b = io.BytesIO()
    ims[0].save(b, 'AVIF', save_all=True, append_images=ims[1:], duration=ms, loop=0, quality=90)
    return b.getvalue()

def entry(role, data, kind, hx, hy):
    hot = _f32(1, hx) + _f32(2, hy)
    img = _bytes(1, data) + _int(2, kind) + _bytes(3, hot)
    return _bytes(4, _bytes(1, role.encode()) + _bytes(2, img))

def curskin(name, items):
    """items: [(роль Mouse X, данные, тип, x, y)]"""
    body = _bytes(1, name.encode()) + b''.join(entry(*it) for it in items)
    # 6: 1 - «Сглаживание» включено. Поле 4: 1 из скина Мастерской НЕ ставить: с ним редактор Mouse X пишет
    # «Выбранный файл нельзя редактировать» и не даёт выложить скин в Мастерскую (28.11 ночь, проверено сохранением в редакторе).
    return _bytes(1, body) + _int(6, 1)

def parse(data):
    """Обратное чтение - для законов: [(роль, тип, x, y, длина данных)]."""
    def varint(b, i):
        r = sh = 0
        while True:
            x = b[i]; i += 1; r |= (x & 0x7f) << sh; sh += 7
            if x < 0x80: return r, i
    def fields(b):
        i, out = 0, []
        while i < len(b):
            k, i = varint(b, i); f, t = k >> 3, k & 7
            if t == 0: v, i = varint(b, i)
            elif t == 2: n, i = varint(b, i); v = b[i:i + n]; i += n
            elif t == 5: v = struct.unpack('<f', b[i:i + 4])[0]; i += 4
            else: raise ValueError('wire type %d' % t)
            out.append((f, v))
        return out
    top = fields(data); skin = dict(top)[1]
    name, roles = None, []
    for f, v in fields(skin):
        if f == 1: name = v.decode()
        if f == 4:
            e = dict(fields(v)); img = dict(fields(e[2])); hot = dict(fields(img[3]))
            roles.append((e[1].decode(), img[2], hot[1], hot[2], img[1]))
    return name, roles
