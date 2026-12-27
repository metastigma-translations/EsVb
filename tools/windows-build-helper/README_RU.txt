EsVb — WINDOWS DOWNLOAD + FULL GENERATE/BUILD HELPER
====================================================

СОСТАВ КОМПЛЕКТА
----------------
  01_DOWNLOAD_ESVB_SOURCE_AND_TOOLS.bat
  02_GENERATE_GAME_C_AND_BUILD.bat
  ESVB_BUILD_HELPER.ps1
  validate_portable_toml.py
  extract_iso_file.py
  README_RU.txt
  SHA256SUMS.txt

КУДА РАСПАКОВАТЬ
----------------
Распакуй все файлы непосредственно в portable-папку GAME, рядом с тем местом,
где должен лежать EsVb.exe. Сам EsVb.exe для первой установки не требуется.

ВАЖНО — КАКОЙ HELPER РЕАЛЬНО ЗАПУСКАЕТСЯ
------------------------------------------
01_DOWNLOAD_ESVB_SOURCE_AND_TOOLS.bat запускает локальный helper как bootstrap.
После fast-forward он передаёт управление файлу из обновлённого checkout.
Если Git обновил сам исполняемый PS1 уже после загрузки его кода в PowerShell,
helper сравнивает SHA-256 файла на диске с SHA-256 при старте и перезапускает
обновлённую версию.

02_GENERATE_GAME_C_AND_BUILD.bat вообще не запускает локальную копию PS1 из GAME:
он напрямую запускает
EsVb-indexless-build-src\tools\windows-build-helper\ESVB_BUILD_HELPER.ps1.
Если этого файла нет, BAT останавливается и просит сначала выполнить этап 01;
отката к устаревшему локальному helper нет. В начале лога видны точный путь и
SHA-256 реально загруженного PS1.

Рядом с BAT-файлами должны находиться:
  Epica_Stella_(Japan).cue
  все BIN-файлы, перечисленные в FILE-строках CUE

CUE и BIN разрешено подключать NTFS-ссылками (symlink) из каталога с оригиналом.
Копировать многогигабайтные BIN в GAME не нужно. Важно, чтобы CUE и каждая BIN-
ссылка находились рядом с BAT и открывались в Windows. Если в CUE остались старые
абсолютные FILE-пути, helper попробует сопоставить их по имени с BIN-ссылками
рядом с BAT. Если одноимённой ссылки нет, сборка остановится с понятной ошибкой.

Не создавай вручную inputs, SourceRoot или build-каталоги. Helper создаёт их
рядом с GAME. Пользовательские файлы игры и исходный CUE/BIN не переписываются.

ЭТАП 1 — ПОЛУЧЕНИЕ ИСХОДНИКОВ И TOOLCHAIN
-----------------------------------------
Запусти 01_DOWNLOAD_ESVB_SOURCE_AND_TOOLS.bat.

Он:
  - выбирает CPython 3.11+ или устанавливает изолированный CPython 3.14.11
    в профиль текущего пользователя (подпись установщика проверяется);
  - клонирует ветку feature/external-fmv-mp4 репозитория EsVb с recursive
    submodules в соседний каталог EsVb-indexless-build-src;
  - при повторном запуске делает только fast-forward этой ветки — без reset,
    clean, stash, rebase или принудительной смены ветки;
  - проверяет закреплённые commit SHA PSXRecomp, recomp-ui и rbengine;
  - запускает production-linked тесты FMV-патчей: в том числе точный сценарий из
    лога владельца, когда игра сообщает SetLoc=55408, а первый A/V сектор фильма
    начинается с 55409; также проверяется канонизация LBA MDEC-источника и Vulkan
    presenter. При провале тестов сборка останавливается до генерации C и EXE;
  - читает CUE и BIN по логическим путям рядом с BAT, в том числе через symlink;
  - извлекает SLPS_014.65, EPICA.BIN и SYSTEM.CNF в source checkout и проверяет
    их SHA-256; исходные CUE/BIN остаются на месте;
  - подготавливает штатный cmake-clang-v1 toolchain и собирает emitters.

Git for Windows должен быть установлен и доступен в PATH.

ЭТАП 2 — ГЕНЕРАЦИЯ GAME C, OVERLAYS И СБОРКА EXE
------------------------------------------------
Запусти 02_GENERATE_GAME_C_AND_BUILD.bat.

Он:
  - сразу создаёт недостающие fmv_hd\55409, fmv_hd\69209 и fmv_hd\83009,
    а также fmv_hd\liste.txt и README.txt; существующие файлы/видео не затирает;
  - создаёт только временный CUE shim в source checkout. FILE-строки shim
    указывают на исходные BIN-файлы или symlink-пути внутри GAME. BIN не
    копируются, не hardlink-ятся и не измеряются через Get-Item.Length;
  - передаёт PSXRecomp локальный CUE из source checkout, поэтому Path.resolve()
    больше не подменяет --disc старым физическим путём CUE из другого компьютера;
  - генерирует проверенные function seeds, 37 main full-C shards и dispatcher;
  - извлекает и проверяет четыре EPICA overlay-образа, анализирует loader roots,
    готовит свежий overlay_captures.json и компилирует static overlays с --force;
    старые overlays_static.c не могут быть молча приняты за результат нового capture;
  - применяет узкий bounds guard к диагностике g_players[1] при
    PSX_MAX_PLAYERS=1; также устраняет три известные warning-строки Clang
    в закреплённом PSXRecomp submodule;
  - получает TinyCC 0.9.27 через зеркала и проверяет точный SHA-256
    34a721949a2583fdff725312da092fa0f5f1f284b702e6f811c6954714faabb2.
    При проблеме TLS допускается транспортный curl --insecure fallback, но
    архив принимается только при полном совпадении SHA-256;
  - проверяет или устанавливает официальный LunarG Vulkan SDK 1.4.370.0 в
    профиль текущего пользователя; installer принимается только при точном
    SHA-256 05b984f7279c82b5e4cee9db326ade1f759230fa07a37f5f1f486f158f3a4102;
  - передаёт CMake -DPSX_ENABLE_VULKAN=ON и останавливается, если после сборки
    не найдены реальный GLSLC_EXE, сгенерированный vk_shaders_spv.h и
    PSX_HAVE_VULKAN=1 в Ninja build graph (software stub не устанавливается);
  - сохраняет выбранный renderer в пользовательском game.toml; если renderer
    ещё не задан, исходным значением остаётся OpenGL. offer_vulkan выставляется
    в true, чтобы доступный Vulkan backend оставался выбираемым в меню;
  - создаёт отдельную потоковую копию PSXRecomp CLI в .cache; исходный pinned
    submodule не меняется. Строки CMake/Ninja для emitters и runtime выводятся
    во время выполнения, а не после завершения долгого процесса;
  - собирает полноценный psx-runtime / EsVb.exe, проверяет AMD64 PE и
    Media Foundation imports, проверяет SHA-256 и только после этого
    устанавливает EXE;
  - при обновлении сохраняет backup старого EXE и user game.toml.

VULKAN — BACKEND ВКЛЮЧЁН
------------------------
Для Windows helper проверяет или устанавливает официальный LunarG Vulkan SDK
1.4.370.0 в LocalAppData текущего пользователя. CMake собирает реальный backend
с PSX_ENABLE_VULKAN=ON; одного флага недостаточно, поэтому перед установкой EXE
helper дополнительно проверяет glslc, непустой embedded SPIR-V header и
PSX_HAVE_VULKAN=1 в Ninja build graph. Если любая проверка не пройдена, новый
EXE не устанавливается.

Vulkan загружается runtime через SDL Vulkan loader; SDK нужен на этапе сборки.
OpenGL остаётся начальным renderer только для новой конфигурации без заданного
renderer. Нормализация дублирующихся [video] таблиц не принудительно меняет
уже сохранённый renderer и выставляет offer_vulkan=true.
БЕЗОПАСНОСТЬ И СОХРАННОСТЬ ДАННЫХ
-------------------------------
- Оригинальные CUE/BIN, включая их symlink-структуру, не копируются и не меняются.
- Временный CUE shim содержит только FILE-пути к sibling-файлам/symlink в GAME;
  временная папка удаляется после успешной сборки. При ошибке остаётся для диагностики.
- Не выполняются git reset, git clean, stash, rebase и submodule update/reset.
- Tracked изменения в основном EsVb checkout приводят к остановке; они не затираются.
- Submodule commit SHA проверяются; локальные изменения в submodule не сбрасываются.
- Ninja/CMake cache не удаляется. Удаляется только старый сгенерированный
  vk_shaders_spv.h перед rebuild, чтобы CMake/Ninja заново скомпилировали SPIR-V.
- Static overlays пересобираются с --force после генерации новых captures.
- fmv_hd, saves, mods/installed, Mods state и пользовательские настройки
  сохраняются. Недостающие FMV-папки создаются, существующие не удаляются.
- mods/bundled обновляется отдельно; прежний каталог переименовывается в backup.
- При обновлении EsVb.exe сохраняется как EsVb.exe.backup-ДАТА-ВРЕМЯ.
  При первой установке старый EXE не нужен.
- Все пути вычисляются от расположения BAT. Абсолютные пути конкретного ПК
  к исходникам/диску не зашиты в комплект.

ПРОВЕРКА PORTABLE DLL
---------------------
Перед установкой helper читает PE Import Directory у EsVb.exe и у каждой
найденной DLL, рекурсивно собирает цепочку non-system imports и размещает
AMD64 DLL рядом с исполняемым файлом. Неразрешённая импортируемая DLL
останавливает установку до замены существующего EsVb.exe. Проверка не
полагается только на CMake TARGET_RUNTIME_DLLS и не считает пустой manifest
доказательством static linkage.

Loader smoke test запускается с PATH, ограниченным GAME и Windows System32.
Он загружает EXE и проверяет CLI, но не выполняет SDL_Init, создание окна,
swapchain или игровую сцену. Успешная сборка поэтому не объявляется доказанным
полноценным запуском; окно и реальный gameplay должны быть проверены отдельно.

## 2026-12-27 — Duplicate [video] table repair

The next launch trace reached `main()` and then failed while parsing the package `game.toml`: TOML reported `[video]` defined twice (lines 28 and 41). This is a configuration-format failure before SDL/window initialization, not a graphics-driver or Vulkan-loader failure.

The helper also creates an external streaming copy of the pinned PSXRecomp CLI in
the source checkout's .cache directory. It does not patch the tracked submodule,
so subsequent build runs continue to pass the exact submodule revision checks.
CMake configure/build output for both emitters and the final runtime is now
forwarded line-by-line to the BAT window instead of being buffered until exit.

The helper now merges every repeated top-level `[video]` table into the first one, preserving video keys (the last occurrence wins), sets `offer_vulkan = true`, preserves any existing `renderer` selection (adding `renderer = "opengl"` only when absent), and validates the resulting file with Python 3.11+ `tomllib` through the standalone `validate_portable_toml.py` script **before** copying the newly built EXE into GAME. The validator is passed to Python as a file path rather than as inline `python -c` source, avoiding Windows PowerShell native-argument quote stripping. The existing config is backed up before normalization. If TOML validation fails, installation stops before replacing the portable EXE.

The Windows build BAT now launches the authoritative helper directly from the adjacent source checkout; it no longer falls back to the stale GAME-side PowerShell copy.
