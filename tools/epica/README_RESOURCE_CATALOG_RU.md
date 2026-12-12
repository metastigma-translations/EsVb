# Каталог ресурсов и текстур EPICA

## Проверенный состав

Оригинальный EPICA.BIN: 46 120 960 байт, SHA-256 `cc3ad5580d3705cf428abd9058a35ffab08f8f61a61d2399e48874c789b5236e`; 702 активные записи.

- 75 подтверждённых внешних LZSS-ресурсов.
- 192 подтверждённых внутренних dynamic-header LZSS-ресурса.
- 267 ID с любым доказанным LZSS-слоем.
- 213 стандартных TIM (211 8bpp, 2 4bpp).
- 435 пока не классифицированы: не считать их доказанно несжатыми.

Семейства, текущие форматы и оставшиеся вопросы перечислены в `docs/EPICA_RESOURCE_CATALOG.md` и `docs/EPICA_COMPRESSION_AUDIT_2026-12-12.md`.

## Полный каталог

Из корня комплекта:

```bat
py -3 tools\\epica\\epica_tool.py unpack EPICA.BIN -o EPICA_work
py -3 tools\\epica\\unpack_resource_lzss.py --workdir EPICA_work --epica-tool tools\\epica\\epica_tool.py
py -3 tools\\epica\\epica_texture_tool.pyz prepare --workdir EPICA_work --epica-tool tools\\epica\\epica_tool.py
```

Создаются:
- `EPICA_work/catalog/resource_catalog.csv/json` — все 702 ресурса, архивный offset, сохранённый и декодированный размер, внешний/внутренний codec, семейство, статус и найденные TIM.
- `EPICA_work/catalog/texture_catalog.csv/json` — все 213 стандартных TIM, их resource ID, offset, bpp, размеры, VRAM rectangle, CLUT/image ranges, SHA-256.

Для Windows автоматический запуск — `02_UNPACK_EPICA.bat`.

## Экспорт текстур

```bat
py -3 tools\\epica\\epica_texture_tool.pyz export --workdir EPICA_work --outdir EPICA_TEXTURES
```

Каждая текстура экспортируется в отдельную папку: `metadata.json`, точный `image_data.bin`, `clut_data.bin` при наличии, `indices.png` для 4/8bpp и `preview.png`. Preview использует первую доступную палитру TIM только для просмотра: фактический runtime CLUT ещё требует трассировки. Для indexed PNG нужен Pillow.

## Импорт и упаковка

```bat
py -3 tools\\epica\\epica_texture_tool.pyz import --workdir EPICA_work --texture-dir EPICA_TEXTURES --output-workdir EPICA_work_TEXTURED
py -3 tools\\epica\\epica_tool.py pack EPICA_work_TEXTURED -o EPICA_TEXTURED.BIN --base EPICA.BIN
```

Поддерживается только замена TIM image/CLUT блоков исходной длины. Проверяются SHA-256 ресурса, offset, геометрия, размер каждого блока и конфликт между изменёнными PNG/raw данными. Импорт пишет новый workdir. Packer пересжимает изменённые LZSS-ресурсы и использует исходные stored bytes для нетронутых записей.

## Фактический round-trip

Проверен оригинальный контейнер: изменены пиксели одного 4bpp TIM в ID8 и одного embedded 8bpp TIM в inner-LZSS ID481. После pack → unpack → inner decode совпали все 702 подготовленных ресурсных payloads; в контейнере изменились только ID8 и ID481. Оригинальный EPICA.BIN не изменён.

## Что дальше исследовать

- Custom graphics/image-set format IDs176–214.
- Startup descriptors/data IDs9/10.
- TIM-to-material and CLUT choice at runtime.
- Resource16 cell schema bytes +0/+1/+2.
- Other compression and nested containers among the remaining 435 IDs.
