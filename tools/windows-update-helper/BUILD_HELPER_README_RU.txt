EsVb Windows Build Helper — fresh bootstrap + update
=======================================================

ТРЕБУЕТСЯ ТОЛЬКО ПОРТАТИВНАЯ ПАПКА EsVb-Windows-x64
-------------------------------------------------
Поместите эти четыре helper-файла рядом с EsVb.exe.
Положите Epica_Stella_(Japan).cue и все FILE-треки из CUE рядом с BAT.

Не требуется заранее иметь отдельный SourceRoot, CMakeCache.txt, build.ninja,
CMake, Ninja, Clang или Python 3.11+.

ЗАПУСК
------
Основной запуск:
  BUILD_ESVB_WITH_EXISTING_CACHE.bat

Он получает актуальную ветку feature/external-fmv-mp4 (fast-forward only),
а затем выполняет полный bootstrap/build.

Альтернативный запуск:
  BUILD_INDEXLESS_STELLA_WINDOWS.bat

Если соседний checkout уже существует — использует его без fetch, проверяет
required migration fix и запускает generate/build. Если checkout отсутствует —
автоматически клонирует актуальную ветку и pinned submodules.

АВТОМАТИЧЕСКАЯ СТРУКТУРА
-----------------------
Рядом с EsVb-Windows-x64 helper создаёт:
  EsVb-indexless-build-src\
    .git\
    psxrecomp\
    recomp-ui\
    inputs\
    generated\
    build-indexless-win64\

Это отдельный рабочий checkout. Он не помещается внутрь портативного ZIP.
Все пути вычисляются относительно расположения BAT; буква диска и имя
родительского каталога не имеют значения.

ЧТО ДЕЛАЕТ FRESH BUILD
----------------------
1. Проверяет Git for Windows.
2. Если SourceRoot отсутствует — клонирует feature/external-fmv-mp4 вместе
   со всеми pinned submodules.
3. При основном запуске обновляет checkout только fast-forward; git reset,
   git clean, stash и force checkout не выполняются.
4. Проверяет PSXRecomp / recomp-ui / rbengine pins.
5. Проверяет локальный inputs\SLPS_014.65, если он имеется в портативной
   папке. Если его нет, PSXRecomp извлекает boot EXE непосредственно из CUE/BIN.
6. Находит Python 3.11+. Если его нет, устанавливает из официального
   подписанного Python Software Foundation installer в user-local каталог.
7. Запускает psxrecomp_cli.py generate. Он собирает emitters и генерирует
   игровой C из локального диска.
8. Запускает psxrecomp_cli.py rebuild. Если cmake-clang-v1 отсутствует,
   PSXRecomp скачивает toolchain автоматически.
9. Если build-indexless-win64/CMakeCache.txt отсутствует, CMake создаёт
   совершенно новый Ninja Release cache. Повторный запуск использует его.
10. Проверяет PE32+ AMD64, Windows GUI и Media Foundation imports; создаёт
    резервную копию старого EsVb.exe; обновляет exe, execution sidecar и
    только mods/bundled. Пользовательские mods/installed и state.toml сохраняются.
11. Создаёт портативный ZIP без CUE/BIN.

STATIC OVERLAYS
---------------
Статические EPICA overlay C — optional. Если generated/overlays_static.c
отсутствует, CMake выдаёт предупреждение и использует dirty-RAM interpreter
для этих образов. Helper не подменяет отсутствующие overlays фиктивными C-файлами.

НАСТРОЙКИ (НЕ ОБЯЗАТЕЛЬНЫ)
--------------------------
ESVB_SOURCE_ROOT — другой путь для source checkout.
ESVB_BUILD_DIR   — другой путь для build directory.
ESVB_PYTHON      — конкретный python.exe / py.exe launcher.

Также доступны параметры -SourceRoot, -BuildDirectory, -PythonPath, -CueName.

БЕЗОПАСНОСТЬ
------------
- Cache не скачивается: CMake создаёт его из source + toolchain.
- Отсутствующий cache — штатный fresh-build сценарий.
- Существующие cache/source не удаляются.
- Если checkout не Git и папка не пуста, helper остановится, не очищая её.
- Если обнаружены пользовательские изменения source root или неправильный
  submodule pin, helper останавливается и ничего не сбрасывает.
- Старый EsVb.exe сохраняется как backup; новая версия публикуется только
  после проверки.
- CUE и треки не добавляются в выходной ZIP.

ЛОГИ
----
EsVb-Windows-x64\_build_helper_logs\
