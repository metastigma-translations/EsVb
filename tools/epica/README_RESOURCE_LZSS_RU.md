# Внутренний LZSS ресурсов японского EPICA

После epica_tool.py unpack часть записей манифеста остаётся raw. Это означает только, что внешний слой EPICA не был декодирован известным preset; это не является доказательством несжатого содержимого ресурса.

## Правильный конвейер

1. Внешняя распаковка EPICA.BIN.
2. Внутренний LZSS decode:

       py -3 tools/epica/unpack_resource_lzss.py --workdir EPICA_work --epica-tool tools/epica/epica_tool.py

3. Дамп структурированных строк командой lzss_nested_text.py dump.
4. Редактирование поля translation.
5. lzss_nested_text.py insert вызывает существующий jp_text_tool.py builder build_nested_le32_le16_bank: он пересчитывает LE16-смещения строк, LE32-границы сегментов и сохраняет непрозрачные сегменты.
6. epica_tool.py pack сжимает изменённые decoded-ресурсы внутренним LZSS и собирает внешний контейнер.

Для оригинального японского EPICA.BIN динамическая проверка находит 192 внутренне сжатых ресурса. Все 192 проверены существующим nested LE32/LE16 parser'ом: 4 220 pointer-записей. Редактор выдаёт по одному UTF-8 JSON на ресурс.

## Команды

Дамп:

    py -3 tools\japanese\lzss_nested_text.py dump --workdir EPICA_work --output-dir dumps_D_lzss_nested

Вставка и пересчёт указателей/границ:

    py -3 tools\japanese\lzss_nested_text.py insert --workdir EPICA_work --dump-dir dumps_D_lzss_nested --output-workdir EPICA_work_D

Сжатие и сборка:

    py -3 tools\epica\epica_tool.py pack EPICA_work_D -o EPICA_TRANSLATED.BIN --base EPICA.BIN

После сборки распакуй контейнер, повторно выполни inner LZSS decode и проверь JSON-переводы:

    py -3 tools\epica\epica_tool.py unpack EPICA_TRANSLATED.BIN -o EPICA_TRANSLATED_check
    py -3 tools\epica\unpack_resource_lzss.py --workdir EPICA_TRANSLATED_check --epica-tool tools\epica\epica_tool.py
    py -3 tools\japanese\lzss_nested_text.py verify --workdir EPICA_TRANSLATED_check --dump-dir dumps_D_lzss_nested

Неизменённые ресурсы берутся из исходного контейнера побайтно. Изменённые ресурсы проверяются по динамическому заголовку, таблице сегментов и полному LZSS round-trip.

## Различие двух D-дампов

dumps_D_lzss_nested — редактируемый структурированный дамп: 4 220 записей, которые реально адресуются таблицами LE16 указателей во всех 192 ресурсах.

dumps_D_lzss_dialogue — только диагностические CP932-последовательности/фрагменты (16 349 runs). Не используй его как inserter: найденные фрагменты не являются эквивалентом записей pointer-таблицы.

Проверка переменной длины: удлинение первой строки ID482 прошло через существующий builder; он сдвинул следующую LE16-ссылку и последующие границы сегментов. После LZSS pack, внешней повторной распаковки и внутреннего decode текст совпал с translation JSON. Неподдержанные структуры должны приводить к ошибке проверки, а не к выпуску повреждённого файла.


## Русский текст и CP932

Внутренний inserter сохраняет существующий CP932 путь. Все 66 русских букв, включая Ё/ё, кодируются. Пунктуация проверяется тем же строгим кодеком: например, U+00AB/U+00BB (ёлочки) не кодируются CP932 и будут отклонены; не заменяй их произвольными байтами. Полный тест русской переменной строки в ID482 прошёл через pointer rebuild, inner LZSS compression и outer EPICA round-trip. Для фактического отображения остаётся отдельный патч пустых глифов ID5.


## Полный каталог ресурсов и стандартных TIM

`epica_tool.py` v1.1.1 содержит 73 подтверждённых внешних LZSS-профиля: 5/6, 7/8, 16, 176–214, все 27 чётных ID 422–474, 476/477. Все 27 pQES-контейнеров прошли проверку полного decode: распакованный заголовок имеет сигнатуру `pQES`, `u32(+8) × 4` совпадает с размером результата, сжатый вход потреблён полностью. Дополнительно подтверждены 18 профилей, ранее не включённых в список: 422–430 и 450–474 (чётные ID). ID9/10 исключены: startup-код использует raw-путь 0x8001479C, а не LZSS-путь 0x800148FC; см. `docs/EPICA_STARTUP_GRAPHICS_ID_9_10.md`. Второй слой содержит 192 подтверждённых dynamic-header LZSS ресурса. 265 ID имеют хотя бы один подтверждённый LZSS слой; 435 остальных остаются Open.

Команды:
```bat
py -3 tools\epica\epica_texture_tool.pyz prepare --workdir EPICA_work --epica-tool tools\epica\epica_tool.py
py -3 tools\epica\epica_texture_tool.pyz export --workdir EPICA_work --outdir EPICA_TEXTURES
```
`prepare` строит CSV/JSON для 702 ресурсов и 213 TIM. `export` сохраняет точные image/CLUT данные и индексные PNG. Same-size импорт в отдельный workdir описан в `tools/epica/README_RESOURCE_CATALOG_RU.md`.


## Custom graphics 176–214 и сборка P2-aware инструмента

`epica_texture_tool.pyz` содержит parser P0/P1/P2 и custom LZW-like decoder/encoder, отличный от LZSS. Перед первым использованием после Git clone:

```bat
py -3 tools\epica\build_epica_texture_tool.py
```

Сборщик проверяет SHA-256/размер/ZIP CRC бинарного пакета и golden fixture для ID176. Затем:

```bat
py -3 tools\epica\epica_texture_tool.pyz prepare --workdir EPICA_work --epica-tool tools\epica\epica_tool.py
py -3 tools\epica\epica_texture_tool.pyz graphics-export --workdir EPICA_work --outdir EPICA_GRAPHICS
py -3 tools\epica\epica_texture_tool.pyz graphics-import --workdir EPICA_work --graphics-dir EPICA_GRAPHICS --output-workdir EPICA_work_GRAPHICS
py -3 tools\epica\epica_tool.py pack EPICA_work_GRAPHICS -o EPICA_GRAPHICS.BIN --base EPICA.BIN
```

Экспорт содержит 39 root CLUTs, 624 root 4bpp tiles и 1 092 decoded P2 raw blocks по 288 байт. P2 bpp/CLUT/TPAGE открыт; не переводить P2 в PNG и не считать его 4bpp. P2 import возвращает custom LZW-кодировку и перестраивает таблицу из 29 offsets вместе с auxiliary/total size. P0/P1 geometry пока read-only.
