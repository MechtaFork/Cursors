<div align="center">

# MechtaFork Cursors

**Схемы курсоров Windows 11, нарисованные кодом: 9 базовых в стиле концепта Windows 11 и 15 брендовых `</>`. У каждого
курсора шесть размеров до 256 px, анимированные «Занят» и «Фоновый режим», установка одним `install.inf` и скины для
Mouse X.**

[English](README.md)

[![Status](https://img.shields.io/badge/status-1.2.0-brightgreen)](CHANGELOG.md) [![Release](https://img.shields.io/github/v/release/MechtaFork/Cursors)](https://github.com/MechtaFork/Cursors/releases/latest) [![Art: CC BY 4.0](https://img.shields.io/badge/art-CC_BY_4.0-lightgrey)](LICENSE-ART.md) [![Code: MIT](https://img.shields.io/badge/code-MIT-blue)](LICENSE) [![Python](https://img.shields.io/badge/Python-3776AB?logo=python&logoColor=white)](https://www.python.org/) [![Skia](https://img.shields.io/badge/skia--python-drawing-orange)](https://github.com/kyamagu/skia-python) [![Built with Claude Code](https://img.shields.io/badge/Built_with-Claude_Code-D97757?logo=claude&logoColor=white)](https://claude.com/claude-code)

</div>

Код, тесты и документацию написал Claude (Anthropic) в Claude Code; идеи, проверка и решения - Алексея.

![Все схемы](preview/compare-all-mousex.png)

## Схемы

**Базовые (выпуск 1.2.0)** - формы как в концепте курсоров Windows 11: стрелка-наконечник с вырезом, стрелки размера
треугольниками на тонкой ножке. Перекладина на стрелке делает её буквой «A», та же «A» - в кольце «Занят».

| Схема | Вид |
| --- | --- |
| Classic Dark | тёмное тело, светло-серая обводка, синий и красный Windows 11 |
| Classic Light | белое тело, тёмная обводка |
| Clear Light | Classic Light с телом, прозрачным на 25 % |
| Gradient Dark | тёмное тело, детали переливом розовый - фиолетовый - голубой |
| Gradient Light | светлое тело с переливом |
| Gradient Clear Dark | Gradient Dark с телом, прозрачным на 55 % |
| Classic Dark Plain, Classic Light Plain, Clear Light Plain | те же три схемы с пустым кольцом «Занят» (без «A»), с 1.1.0 |

**Брендовые `</>`** - отдельным архивом: 10 стилей в цветах логотипа (Solid, Neon, Glass, Flat, Chevron, Volume, Sticker,
Thin, Double, Pixel) и 5 палитр в стиле Solid (Turquoise, Pink Mint, Sunset, Ice, Acid).

В каждой схеме все 17 ролей Windows: обычный, справка, фоновый режим, занят, точный выбор, текст, рукописный ввод,
недоступно, четыре направления размера, перемещение, альтернативный, ссылка, местоположение и человек.

## Установка

**Windows, проще всего** (с 1.2.0): запустите `MechtaFork-Cursors-Setup-1.2.0.exe` из
[Releases](https://github.com/MechtaFork/Cursors/releases/latest). Ставит все 24 схемы для текущего пользователя (без прав
администратора), показывает превью и включает выбранную. Удаление - Параметры -> Приложения, курсоры Windows
возвращаются. Тихо: `/VERYSILENT /SCHEME="Classic Dark"`. Ещё `winget install MechtaFork.Cursors` и Scoop - когда
манифесты примут.

**Windows вручную:** скачайте архив из [Releases](https://github.com/MechtaFork/Cursors/releases/latest) и распакуйте.

1. Правый щелчок по `install.inf` в папке схемы -> **Установить** (в Windows 11 сначала **Показать дополнительные параметры**).
2. Параметры -> Bluetooth и устройства -> Мышь -> Дополнительные параметры мыши -> Указатели -> выбрать схему -> ОК.

Удалить: выбрать другую схему и нажать **Удалить**; папку `C:\Windows\Cursors\<схема>` тоже можно удалить.

**Linux** (X11 и Wayland - GNOME, KDE): распаковать тему из `MechtaFork-Cursors-linux-1.2.0.zip` в `~/.icons/`
(`tar xzf MechtaFork-Classic-Dark.tar.gz -C ~/.icons`) и выбрать в настройках курсора. Размеры 24-128 px, анимация
«Занят», имена курсоров X11 и CSS.

**macOS**: открыть `.cape` из `MechtaFork-Cursors-macos-1.2.0.zip` в [Mousecape](https://github.com/alexzielenski/Mousecape)
и применить. На настоящем Маке не проверено.

**Сайты**: `npm install mechtafork-cursors`, подключить `classic-dark.css` и поставить `class="alx-classic-dark"` на
`<body>` - PNG 1x/2x с верными точками клика; «Занят» там без анимации (браузеры курсоры не анимируют).

**Mouse X** (Steam): скопировать `MouseX/<схема>.curskin` в `Документы\MouseX` и нажать **Обновить** на вкладке «Сохранённые».

## Сборка

```
uv run --no-project --with skia-python --with numpy --with "pillow>=11.3" python -I src/build.py out
```

Все 24 схемы собираются в `out/` (около 3 минут), там же два архива и скины Mouse X в `out/MouseX`.

- `src/scheme.py` - базовые формы и 17 ролей;
- `src/brand.py`, `src/brand_styles*.py`, `src/brand_scheme.py` - брендовые знаки, стили и палитры;
- `src/build.py` - `.cur` (шесть размеров, от 64 px внутри PNG), `.ani` (30 кадров, оборот за секунду), `install.inf`;
- `src/mousex.py` - формат `.curskin` Mouse X (protobuf) и чтение его для тестов.

Размеры не на глаз, а по замеру: каждая роль масштабируется так, чтобы видимая на тёмном фоне часть была одного
размера во всех схемах, с небольшой поправкой на толщину линий. Кадр `.ani` больше ~70 КБ Windows не открывает, поэтому
крупные размеры убираются из анимации, пока каждый кадр не влезет.

## Тесты

```
uv run --no-project --with skia-python --with numpy --with "pillow>=11.3" --with pytest --with pytest-cov python -I -m pytest tests --cov=src
```

Законы: Windows открывает каждый файл на размерах 32-256; 17 ролей в порядке строки схемы Windows; каждый кадр `.ani` в
пределе; ничего не обрезано краем холста, точка клика лежит на рисунке; остриё стрелки - точка клика; каждая роль
попадает в свой размер; прозрачные схемы правда просвечивают; скин Mouse X читается обратно со всеми 13 ролями; сборка
дважды даёт те же байты.

## Лицензия

Картинки курсоров (`.cur`, `.ani`, `.curskin`, превью) - [CC BY 4.0](LICENSE-ART.md): можно делиться и менять, указав
MechtaFork. Код в `src/`, `tests/` и `tools/` - [MIT](LICENSE).
