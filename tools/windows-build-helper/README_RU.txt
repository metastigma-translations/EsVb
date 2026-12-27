EsVb — WINDOWS DOWNLOAD + FULL GENERATE/BUILD HELPER
====================================================

СОСТАВ КОМПЛЕКТА
----------------
  01_DOWNLOAD_ESVB_SOURCE_AND_TOOLS.bat
  02_GENERATE_GAME_C_AND_BUILD.bat
  ESVB_BUILD_HELPER.ps1
  extract_iso_file.py
  README_RU.txt
  SHA256SUMS.txt

КУДА РАСПАКОВАТЬ
----------------
Распакуй все файлы непосредственно в portable-папку GAME, рядом с тем местом,
где должен лежать EsVb.exe. Сам EsVb.exe для первой установки не требуется.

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
  - в recovery-сборке передаёт CMake -DPSX_ENABLE_VULKAN=OFF и записывает
    offer_vulkan=false. Сохранённый renderer="vulkan" принудительно переводится
    закреплённым runtime на OpenGL ещё до создания SDL-окна;
  - не загружает Vulkan SDK в этом recovery-профиле. Возврат Vulkan запрещён,
    пока не исправлен fallback для SDL_WINDOW_VULKAN и не пройдена отдельная
    проверка окна, swapchain и реального GPU-драйвера;
  - собирает полноценный psx-runtime / EsVb.exe, проверяет AMD64 PE и
    Media Foundation imports, проверяет SHA-256 и только после этого
    устанавливает EXE;
  - при обновлении сохраняет backup старого EXE и user game.toml.

VULKAN — ВРЕМЕННО ОТКЛЮЧЁН
---------------------------
В текущем recovery-профиле Vulkan SDK не требуется и не устанавливается:
CMake получает PSX_ENABLE_VULKAN=OFF, а portable game.toml получает
offer_vulkan=false. Даже если пользовательские настройки ранее сохранили
renderer="vulkan", закреплённый runtime откатывает выбор на OpenGL до
SDL_CreateWindow, поэтому Vulkan-окно не создаётся.

Ранее подготовленный SDK cache в LocalAppData не удаляется. SDK и Vulkan
backend можно вернуть только отдельным изменением после исправления
SDL_WINDOW_VULKAN fallback и проверки реального окна/swapchain/GPU ICD.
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

The helper now merges every repeated top-level `[video]` table into the first one, preserving video keys (the last occurrence wins), forces `offer_vulkan = false` for the OpenGL recovery profile, and validates the resulting file with Python 3.11+ `tomllib` **before** copying the newly built EXE into GAME. The existing config is backed up before normalization. If TOML validation fails, installation stops before replacing the portable EXE.

The four-file replacement package keeps the two BAT files and `extract_iso_file.py` unchanged.
