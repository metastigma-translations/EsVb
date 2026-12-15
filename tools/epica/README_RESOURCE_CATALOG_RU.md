# Каталог ресурсов и текстур EPICA

## Проверенный состав

Оригинальный EPICA.BIN: 46 120 960 байт, SHA-256 `cc3ad5580d3705cf428abd9058a35ffab08f8f61a61d2399e48874c789b5236e`; 702 активные записи.

| Категория | Количество |
|---|---:|
| Все ресурсы | 702 |
| Внешний LZSS | 73 |
| Внутренний dynamic-header LZSS | 192 |
| ID с любым подтверждённым LZSS | 265 |
| Не классифицировано | 435 |
| TIM в runtime-представлении | 213 (104 4bpp, 109 8bpp) |
| Custom image-set ID176–214 | 39 |
| Root CLUT | 39 |
| Root tiles (4bpp) | 624 |
| P2 decoded blocks | 1 092 |
| P0 records / P1 groups / P1 tuples | 1 084 / 709 / 2 934 |
| Expanded P1 tuple visits / P2 refs | 4 510 / 1 318 |

ID9/10 — известные raw custom startup graphics, а не внешний LZSS: загрузчик игры использует 0x8001479C; структура разобрана в `docs/EPICA_STARTUP_GRAPHICS_ID_9_10.md`. Итого: 73 внешних + 192 внутренних = 265 ресурсов с подтверждённым LZSS. 435 записей остаются Open; не считать их доказанно несжатыми. Полный журнал семейств — `docs/EPICA_RESOURCE_CATALOG.md`, точная грамматика custom format — `docs/EPICA_GRAPHICS_IMAGE_SET_176_214.md`.

## Сборка инструментов

Из корня комплекта:

```bat
py -3 tools\epica\build_epica_texture_tool.py
```

Сборщик проверяет исходный Base64 ZIP по SHA-256/размеру/CRC и создаёт `epica_texture_tool.pyz` с отдельной проверкой SHA-256. В нём сохранены фиксы каталога, no-op импорта, runtime-геометрии текстур и превью. ID9/ID10 показываются в отчёте как исключённые TIM-сигнатуры, но не включаются в каталог стандартных TIM: runtime loader читает их как custom startup descriptors. Число внешних LZSS — 73. Исходный Python-модуль извлекается из того же проверенного ZIP, golden fixture Resource176 восстанавливается.

## Полный каталог

```bat
py -3 tools\epica\epica_tool.py unpack EPICA.BIN -o EPICA_work
py -3 tools\epica\unpack_resource_lzss.py --workdir EPICA_work --epica-tool tools\epica\epica_tool.py
py -3 tools\epica\epica_texture_tool.pyz prepare --workdir EPICA_work --epica-tool tools\epica\epica_tool.py
```

После `prepare` создаются:
- `EPICA_work/catalog/resource_catalog.csv/json` — все 702 ресурса, архивные offsets, stored/decoded sizes, два уровня LZSS, семейство, статус и графические counts.
- `texture_catalog.csv/json` — 213 стандартных TIM, точные image/CLUT offsets, bpp и geometry.
- `image_set_catalog.csv/json` — 39 P0/P1/P2 image sets с root ranges, P0/P1 counts, P2 offsets and references.
- `geometry_catalog.csv` — P0 records и P1 tuples; `p1_group_catalog.csv` — 709 groups.
- `graphics_catalog.csv/json` — 39 CLUT + 624 root tiles + 1 092 decoded P2 blocks.

## Экспорт и импорт стандартных TIM

```bat
py -3 tools\epica\epica_texture_tool.pyz export --workdir EPICA_work --outdir EPICA_TEXTURES
```

Экспортируются исходные `image_data.bin` и `clut_data.bin`, `metadata.json` и цветной `preview.png`. Файлы `indices.png` не создаются и не используются для импорта: редактируемое изображение — только точный бинарный блок `image_data.bin`, палитра — `clut_data.bin`. Это исключает ошибочную перекодировку полубайтных пикселей и соседних нибблов.

**Runtime-геометрия.** 102 TIM-заголовка имеют mode=1 (8bpp), но CLUT RECT шириной 48/64 VRAM words соответствует группам 16-цветных палитр и игровому 4bpp-сэмплированию. Дампере сохраняются исходные поля заголовка (`tim_header_bpp`/`tim_header_pixel_width`), а рабочие `bpp`/ширина каталога и превью выставляются в runtime-представление 4bpp (`image.w_words × 4`). Поэтому ID007 экспортируется как **256×200**, ID016 как **512×170**. Для ID007 превью использует палитру CBA `0x3F38` из resource offset `0x114`; для остальных коротких CLUT выбирается первая 16-цветная группа, пока конкретный runtime CBA не подтверждён.

В PS1 CLUT bit 15 — STP-флаг для blending на GPU, а не 50% PNG-alpha. Цвета с STP остаются непрозрачными в превью; только нулевое цветовое слово отображается прозрачным.

После редактирования импортируй изменённые TIM в отдельную ветку:
```bat
py -3 tools\epica\epica_texture_tool.pyz import --workdir EPICA_work --texture-dir EPICA_TEXTURES --output-workdir EPICA_work_TEXTURES
```
Импорт сохраняет исходный манифест и заменяет только same-size TIM image/CLUT blocks. Не упаковывай эту ветку отдельно, если требуется единая сборка с переводом и русским шрифтом.

## Экспорт custom P0/P1/P2

```bat
py -3 tools\epica\epica_texture_tool.pyz graphics-export --workdir EPICA_work --outdir EPICA_GRAPHICS
```

Каждый resource ID176–214 экспортируется как 16 root tiles, CLUT, 28 decoded P2 tiles и metadata. Для root tiles создаются точные `image_data.bin`/`clut_data.bin` и цветной `preview.png` 24×24 4bpp с CLUT ресурса; `indices.png` не создаётся. P2 — raw `decoded_data.bin` ровно 288 байт; P2 colour depth/CBA/TPAGE пока Open, поэтому визуальное PNG-превью не создаётся. P0/P1 geometry в catalogue есть, но экспорт только для чтения.

## Импорт custom graphics и единая сборка

```bat
py -3 tools\epica\epica_texture_tool.pyz graphics-import --workdir EPICA_work --graphics-dir EPICA_GRAPHICS --output-workdir EPICA_work_GRAPHICS
```

Проверяются original resource hashes и metadata identity. Root CLUT/root tiles заменяются без изменения размера. P2 import принимает decoded raw 288-byte block, кодирует его custom LZW-like способом и пересобирает 29 relative offsets, auxiliary size и total word count. Все 28 блоков после сборки повторно парсятся/декодируются. P0/P1 geometry остаётся read-only.

Для общей сборки оставь `EPICA_work_TEXTURES` и/или `EPICA_work_GRAPHICS` рядом с исходной `EPICA_work`. Обновлённый `tools\\windows\\05_INSERT_ALL_AND_PACK.bat`:
1. объединяет обе импортированные текстурные ветки с оригинальной рабочей базой; превью PNG не импортируются, изменения берутся только из бинарных `.bin` блоков;
2. проверяет пересечения текстурных изменений с ресурсами текстовых дампов;
3. вставляет A/B/C/D;
4. ждёт готовый overlay ID5 от параллельно запущенного `tools\\font\\APPLY_RU_FONT.bat`;
5. заменяет только ресурс 0005 и собирает один `EPICA_TRANSLATED.BIN`.

`merge_texture_workdirs.py` выполняет трёхстороннее слияние. Изменения разных байтов одного ресурса могут объединяться; конфликтующие изменения одного байта или ресурс переменной длины, изменённый одновременно в обеих ветках, блокируют слияние. Это намеренный отказ от небезопасной потери данных. После упаковки `06_VERIFY_TRANSLATED.bat` сверяет побайтно все 702 ресурса, включая TIM, P0/P1/P2 и ID5.

## Проверка на оригинальном EPICA

- 39 image-set ресурсов и все 1 092 P2 blocks строго парсятся; весь compressed input consumed.
- Все 1 092 original P2 streams после re-encode совпали с исходными compressed bytes.
- В ID176 были изменены root-tile pixels, одно CLUT word и один decoded P2 block. После graphics-import, EPICA pack, повторного unpack и внутреннего decode совпали все 702 resource payloads; изменился только ID176. Все 28 P2 tiles этого ID валидны после повторной упаковки.
- Original EPICA.BIN не изменён.

## Что остаётся открытым

1. P2 bpp/CBA/TPAGE и provenance draw-packet state.
2. Семантика P0 byte1 (helper pass count) и byte2 XOR modifier.
3. Higher-level meaning P1 tuple byte2 and byte3.
4. Mapping tile payloads на реальные объекты/сцены; не выдумывать имена по ID.
5. Собственный формат startup descriptors/data ID9/10.
6. Другие codec/container formats у оставшихся 435 Open ресурсов.

Шрифты, глифы, font atlases и переведённые строки не затрагивались.
