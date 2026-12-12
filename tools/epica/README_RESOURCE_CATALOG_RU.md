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
| Стандартные TIM | 213 (211 8bpp, 2 4bpp) |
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

Сборщик проверяет исходный Base64 ZIP по SHA-256/размеру/CRC, затем применяет проверенный каталоговый фикс и собирает новый `epica_texture_tool.pyz` с отдельной SHA-256-проверкой. ID9/ID10 остаются видимыми в отчёте как исключённые TIM-сигнатуры, но не попадают в стандартный TIM-каталог: runtime loader подтверждает их custom startup descriptor/data. Ожидаемое число внешних LZSS — 73, не 75. После этого извлекается Python-модуль и восстанавливается golden Resource176 fixture.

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

Экспортируются исходные image/CLUT blocks и PNG previews. PNG для 4/8bpp индексные; первая палитра используется только в preview, runtime CLUT selection ещё исследуется.

После редактирования импортируй изменённые TIM в отдельную ветку:
```bat
py -3 tools\epica\epica_texture_tool.pyz import --workdir EPICA_work --texture-dir EPICA_TEXTURES --output-workdir EPICA_work_TEXTURES
```
Импорт сохраняет исходный манифест и заменяет только same-size TIM image/CLUT blocks. Не упаковывай эту ветку отдельно, если требуется единая сборка с переводом и русским шрифтом.

## Экспорт custom P0/P1/P2

```bat
py -3 tools\epica\epica_texture_tool.pyz graphics-export --workdir EPICA_work --outdir EPICA_GRAPHICS
```

Каждый resource ID176–214 экспортируется как 16 root tiles, CLUT, 28 decoded P2 tiles и metadata. Root tiles — 24×24 4bpp; для них выдаются indexed PNG и preview с CLUT того же ресурса. P2 — raw `decoded_data.bin` ровно 288 байт; P2 colour depth/CBA/TPAGE пока Open, поэтому preview/PNG не создаются. P0/P1 geometry в catalogue есть, но экспорт только для чтения.

## Импорт custom graphics и единая сборка

```bat
py -3 tools\epica\epica_texture_tool.pyz graphics-import --workdir EPICA_work --graphics-dir EPICA_GRAPHICS --output-workdir EPICA_work_GRAPHICS
```

Проверяются original resource hashes и metadata identity. Root CLUT/root tiles заменяются без изменения размера. P2 import принимает decoded raw 288-byte block, кодирует его custom LZW-like способом и пересобирает 29 relative offsets, auxiliary size и total word count. Все 28 блоков после сборки повторно парсятся/декодируются. P0/P1 geometry остаётся read-only.

Для общей сборки оставь `EPICA_work_TEXTURES` и/или `EPICA_work_GRAPHICS` рядом с исходной `EPICA_work`. Обновлённый `tools\\windows\\05_INSERT_ALL_AND_PACK.bat`:
1. объединяет обе импортированные текстурные ветки с оригинальной рабочей базой;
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
