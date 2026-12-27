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
  - проверяет Vulkan SDK, загружает официальный LunarG SDK 1.4.370.0 при
    необходимости, проверяет SHA-256 установщика и устанавливает его в
    LocalAppData текущего пользователя через copy_only=1 (без UAC, прав
    администратора и изменения системного PATH. copy_only может оставить служебную
    запись installer в реестре. Проверяются
    Include\vulkan\vulkan.h и Bin\glslc.exe;
  - передаёт CMake -DPSX_ENABLE_VULKAN=ON и после сборки проверяет cache и
    наличие непустого vk_shaders_spv.h. Если Vulkan backend не скомпилирован,
    helper завершится ошибкой, а не назовёт software stub Vulkan-сборкой;
  - сохраняет текущий renderer в существующем game.toml и включает
    offer_vulkan=true, чтобы Vulkan можно было выбрать в настройках/launcher.
    По умолчанию renderer остаётся OpenGL: автоматическое переключение на
    экспериментальный Vulkan без визуального тестирования не выполняется;
  - собирает полноценный psx-runtime / EsVb.exe, проверяет AMD64 PE и
    Media Foundation imports, проверяет SHA-256 и только после этого
    устанавливает EXE;
  - при обновлении сохраняет backup старого EXE и user game.toml.

VULKAN SDK
----------
Закреплён официальный LunarG Vulkan SDK 1.4.370.0, Windows x64 installer:
https://sdk.lunarg.com/sdk/download/1.4.370.0/windows/vulkansdk-windows-X64-1.4.370.0.exe

Ожидаемый SHA-256 установщика:
05b984f7279c82b5e4cee9db326ade1f759230fa07a37f5f1f486f158f3a4102

Если подходящий SDK уже установлен и содержит headers + glslc, повторная
установка не выполняется. Если SDK отсутствует, проверенный установщик
распаковывается в %LOCALAPPDATA%\EsVbBuildTools\VulkanSDK\1.4.370.0 через
официальный copy_only=1. UAC и права администратора не нужны; системные PATH,
системный PATH не меняется; copy_only может оставить служебную запись installer в реестре. Переменные VULKAN_SDK и PATH
задаются только для процесса сборки. SDK installer сохраняется в локальном
кэше EsVbBuildTools и повторно используется после проверки SHA-256.

Важно: SDK предоставляет headers и инструменты сборки, но не устанавливает
Vulkan-драйвер GPU. Нужен Vulkan ICD/драйвер от производителя видеокарты.
Включение Vulkan backend и offer_vulkan не означает, что драйвер GPU на
конкретном ПК уже проверен или что игра должна запускаться на Vulkan по
умолчанию. Renderer selection сохраняется; после установки Vulkan доступен
как выбираемый backend в launcher/settings. OpenGL остаётся исходным default.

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

ВАЖНО
-----
Успешная генерация и компиляция подтверждают сборку executable и включение
Vulkan backend в бинарник, но не заменяют запуск игры и проверку FMV/графики на
реальном GPU-драйвере. Эти runtime-проверки выполняются отдельно.