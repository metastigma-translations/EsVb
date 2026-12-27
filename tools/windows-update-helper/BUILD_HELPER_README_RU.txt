EsVb Windows Update Helper — актуальная ветка FMV
==================================================

Этот комплект предназначен для НОВЫХ сборок из актуальной ветки:
  feature/external-fmv-mp4

Он НЕ закреплён на старом commit 34ed232. Основной BAT сам получает текущий
origin/feature/external-fmv-mp4 и собирает ровно fetched HEAD. Ветка должна
содержать исправление миграции патчей e189a1f или более позднее.

В архиве ровно четыре файла:
  1. BUILD_ESVB_WITH_EXISTING_CACHE.bat
  2. BUILD_INDEXLESS_STELLA_WINDOWS.bat
  3. BUILD_INDEXLESS_STELLA_WINDOWS.ps1
  4. BUILD_HELPER_README_RU.txt

УСТАНОВКА И ЗАПУСК
------------------
1. Распакуйте эти четыре файла прямо поверх предыдущего helper в папке
   EsVb-Windows-x64 (рядом с EsVb.exe).
2. Положите Epica_Stella_(Japan).cue рядом с BAT-файлами.
3. Все файлы, указанные в строках FILE внутри CUE (BIN и другие треки),
   также должны лежать в этой же папке рядом с BAT.
4. Дважды щёлкните BUILD_ESVB_WITH_EXISTING_CACHE.bat.

Именно BUILD_ESVB_WITH_EXISTING_CACHE.bat является рекомендуемой точкой входа:
он обновляет существующий checkout на последний commit ветки и затем повторно
использует прежний Ninja/CMake cache.

BUILD_INDEXLESS_STELLA_WINDOWS.bat — запасной вариант сборки уже обновлённого
локального checkout без fetch. Используйте его только если SourceRoot уже
находится на feature/external-fmv-mp4 и содержит актуальный patch-migration fix.

ПОИСК И НАСТРОЙКА ПУТЕЙ
-------------------------
Helper не требует конкретной буквы диска, имени каталога или версии Python.

- SourceRoot ищется среди существующих checkout рядом с папкой portable-пакета.
  Если найдено несколько или ни одного, helper попросит указать существующий
  checkout (папка с .git и CMakeLists.txt).
- Ninja cache ищется среди непосредственных подпапок SourceRoot по CMakeCache.txt,
  build.ninja и CMAKE_HOME_DIRECTORY. При нескольких кандидатах можно выбрать
  нужный. Если cache не найден, helper попросит путь к уже существующему cache.
  Новый cache никогда не создаётся.
- CMake и Ninja берутся из CMakeCache либо PATH; каталоги компиляторов и линкера
  из cache добавляются в PATH.
- Python 3.11+ определяется через python.exe/python3.exe или launcher py.exe.
  При нестандартной установке задайте ESVB_PYTHON / -PythonPath.

Для автоматизированного запуска без вопросов можно задать:
  ESVB_SOURCE_ROOT — путь к существующему checkout;
  ESVB_BUILD_DIR   — путь к существующему Ninja cache;
  ESVB_PYTHON      — путь к python.exe либо py.exe.

Можно также передать параметры -SourceRoot, -BuildDirectory и -PythonPath.
Эти значения локальны для пользователя и не задают обязательную структуру проекта.

СОВМЕСТИМОСТЬ POWERSHELL
-------------------------
Поддерживается Windows PowerShell 5.1 и PowerShell 7. Успешный вывод
git fetch из stderr обрабатывается корректно; результат определяется exit code.
CI содержит отдельный регрессионный тест под Windows PowerShell 5.1.

ЧТО ДЕЛАЕТ HELPER
-----------------
- Проверяет, что SourceRoot — уже существующий Git checkout.
- Fetch-ит только feature/external-fmv-mp4 и fast-forward-ит текущую локальную
  feature-ветку до актуального remote HEAD. Рабочие root-файлы перед этим должны
  быть чистыми; локальные изменения внутри PSXRecomp submodule не сбрасываются.
- Проверяет обязательный migration fix e189a1f и точные существующие pins
  PSXRecomp / recomp-ui / rbengine. Submodule update/reset не выполняется.
- Проверяет исходный SLPS_014.65 по SHA-256 и наличие всех 37 main generated-C
  shards и четырёх static overlay shards. Если полный overlay-набор уже лежит
  в другом каталоге внутри generated, helper копирует dispatcher и четыре shard
  в generated\\overlays, не перемещая и не перезаписывая оригиналы. Если полного
  набора нет, helper сообщает об этом; генерировать закрытые игровые входы он не пытается.
- Проверяет CUE и наличие каждого FILE-трека в той же папке, где лежат BAT.
- Проверяет уже существующий CMakeCache.txt/build.ninja, его Ninja generator,
  Windows target, Release config и точное совпадение CMake source root.
- Запускает повторный CMake configure в существующем build-indexless-win64,
  чтобы CMake hooks применили/мигрировали overlay и external-FMV patches.
- Собирает target psx-runtime; сохраняет параметры компилятора/LTO из cache.
- Проверяет PE32+ AMD64 / Windows GUI и наличие MFPlat.dll + MFReadWrite.dll.
- Проверяет build-published EsVb.execution.json и mod catalog, привязывает
  execution sidecar к новому EXE, резервирует старый EsVb.exe и только после
  проверок копирует новую версию в портативную папку.
- Обновляет только mods/bundled; пользовательские mods/installed и state.toml
  не затрагиваются.
- Создаёт EsVb-Windows-x64-FMV-INDEXLESS.zip рядом с папкой EsVb-Windows-x64,
  проверяет содержимое архива и совпадение EXE SHA-256, создаёт .sha256.
- Сохраняет диагностические логи в _build_helper_logs.

ЧЕГО HELPER НЕ ДЕЛАЕТ
--------------------
- Не выполняет git reset, git clean, stash, rebase или принудительную замену
  локальных изменений.
- Не удаляет и не пересоздаёт build-indexless-win64, CMakeCache.txt, build.ninja
  или любой другой Ninja cache.
- Не клонирует второй SourceRoot и не обновляет/сбрасывает PSXRecomp submodule.
- Не удаляет и не пересоздаёт generated game C.
- Не удаляет существующий EsVb.exe до успешной сборки и проверки; старый EXE
  сохраняется как EsVb.exe.backup-ДАТА-ВРЕМЯ.
- Не включает CUE и файлы из FILE-строк в портативный ZIP.
- Не конвертирует MP4 и не проверяет реальное воспроизведение ролика в игре.

ВАЖНО
-----
Если cache отсутствует, CMake source root не совпадает, найдены локальные
изменения root-файлов, отсутствуют generated-C/submodules/CUE/BIN или проверка
EXE не пройдена — helper останавливается и сообщает причину. Он не пытается
«починить» ситуацию удалением кэша или созданием второго дерева исходников.

Логи:
  EsVb-Windows-x64\_build_helper_logs\

Новая сборка и ZIP появляются только после успешной проверки продукта.
