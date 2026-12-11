# Японский текст после внутренней LZSS-декомпрессии

## Диагностический CP932-дампер

dump_lzss_dialogue.py читает CP932-последовательности только после unpack_resource_lzss.py, ограничивает поиск декодированными сегментами и формирует JSON/TXT с hex/offset контекстом.

Пример для ID481–487:

    py -3 tools/japanese/dump_lzss_dialogue.py --workdir EPICA_work --output-dir dumps_D_lzss_dialogue --start 481 --end 487

Полный проход по 192 ресурсам:

    py -3 tools/japanese/dump_lzss_dialogue.py --workdir EPICA_work --output-dir dumps_D_lzss_dialogue --all-resource-lzss --context-bytes 12

Этот дамп диагностический. Он находит 16 349 CP932 text runs, но это не 16 349 независимых записей для вставки. Не редактируй его и не используй как таблицу inserter.

## Редактируемый структурированный дамп

Для редактирования используй tools/japanese/lzss_nested_text.py. Он вызывает существующие функции jp_text_tool.py 0.4.x: parse_nested_le32_le16_bank и build_nested_le32_le16_bank.

Команда создаёт dumps_D_lzss_nested со всеми 192 ресурсами и 4 220 pointer-записями:

    py -3 tools/japanese/lzss_nested_text.py dump --workdir EPICA_work --output-dir dumps_D_lzss_nested

Редактируй только translation. Не меняй text, source_sha256, outer_offsets, pointer_count, индекс/offset и прочие исходные поля. Вставка проверяет SHA исходного decoded-файла и неизменность метаданных перед сборкой.

Затем выполни lzss_nested_text.py insert: существующий builder пересчитает оба уровня указателей/границ, сохранит opaque сегменты, после чего epica_tool.py pack сожмёт изменённые ресурсы. 06_VERIFY_TRANSLATED.bat повторно распакует контейнер и проверит все 4 220 строк после обратного decode.
