@echo off
setlocal
cd /d "%~dp0..\.."
chcp 65001 >nul
set "PY=py -3"
py -3 --version >nul 2>nul
if errorlevel 1 set "PY=python"

if not exist "EPICA.BIN" (
  echo ERROR: нет исходного EPICA.BIN.
  goto :fail
)
if not exist "EPICA_work\manifest.json" (
  echo ERROR: нет подготовленного EPICA_work. Сначала выполни tools\epica\02_UNPACK_EPICA.bat.
  goto :fail
)
for %%D in (dumps_A dumps_B dumps_C dumps_D_lzss_nested) do (
  if not exist "%%D" (
    echo ERROR: нет %%D. Сначала выполни tools\japanese\04_DUMP_ALL_TEXT.bat.
    goto :fail
  )
)
for %%F in (
  tools\japanese\jp_text_tool.py
  tools\japanese\patch_ascii_compat.py
  tools\japanese\lzss_nested_text.py
  tools\epica\epica_tool.py
  tools\epica\unpack_resource_lzss.py
  tools\epica\merge_texture_workdirs.py
  tools\font\merge_ru_font.py
) do (
  if not exist "%%F" (
    echo ERROR: отсутствует %%F
    goto :fail
  )
)
for %%D in (EPICA_work_A EPICA_work_AB EPICA_work_ABC EPICA_work_ABCD) do (
  if exist "%%D" (
    echo ERROR: %%D уже существует; предыдущий промежуточный результат не будет затёрт.
    goto :fail
  )
)
if exist "EPICA_TRANSLATED.BIN" (
  echo ERROR: EPICA_TRANSLATED.BIN уже существует; переименуй старый результат.
  goto :fail
)
if exist "EPICA_work_TEXTURES_GRAPHICS" (
  echo ERROR: EPICA_work_TEXTURES_GRAPHICS уже существует; переименуй старую объединённую текстурную ветку.
  goto :fail
)
if exist "EPICA_FONT_BUILD_FAILED.txt" (
  echo ERROR: APPLY_RU_FONT.bat завершился с ошибкой. См. его окно и EPICA_FONT_BUILD_FAILED.txt.
  goto :fail
)
if not exist "EPICA_work_RU\ru_font_patch.json" if not exist "EPICA_FONT_BUILD_RUNNING.txt" (
  echo ERROR: сначала запусти tools\font\APPLY_RU_FONT.bat в отдельном окне.
  echo Запускай этот BAT сразу после него: текстовая сборка и шрифтовой патч пойдут параллельно.
  goto :fail
)

%PY% -c "import sys; raise SystemExit(0 if sys.version_info >= (3,9) else 1)"
if errorlevel 1 (
  echo ERROR: нужен Python 3.9 или новее.
  goto :fail
)

echo.
echo === Подготовка текстурной базы ===
set "HAS_TIM=0"
set "HAS_GRAPHICS=0"
set "TEXTURE_WORKDIR=EPICA_work"
if exist "EPICA_work_TEXTURES" (
  if not exist "EPICA_work_TEXTURES\manifest.json" (
    echo ERROR: EPICA_work_TEXTURES существует, но manifest.json отсутствует.
    goto :fail
  )
  set "HAS_TIM=1"
)
if exist "EPICA_work_GRAPHICS" (
  if not exist "EPICA_work_GRAPHICS\manifest.json" (
    echo ERROR: EPICA_work_GRAPHICS существует, но manifest.json отсутствует.
    goto :fail
  )
  set "HAS_GRAPHICS=1"
)
if "%HAS_TIM%%HAS_GRAPHICS%"=="11" goto :merge_both_textures
if "%HAS_TIM%%HAS_GRAPHICS%"=="10" goto :merge_tim_textures
if "%HAS_TIM%%HAS_GRAPHICS%"=="01" goto :merge_graphics_textures
echo Текстурные импорты не найдены; будет использован исходный EPICA_work.
goto :textures_ready

:merge_both_textures
echo Найдены обе ветки: standard TIM и custom P0/P1/P2.
%PY% "tools\epica\merge_texture_workdirs.py" --base-workdir "EPICA_work" --base-epica "EPICA.BIN" --tim-workdir "EPICA_work_TEXTURES" --graphics-workdir "EPICA_work_GRAPHICS" --output-workdir "EPICA_work_TEXTURES_GRAPHICS" --text-dump-dir "dumps_A" --text-dump-dir "dumps_B" --text-dump-dir "dumps_C" --text-dump-dir "dumps_D_lzss_nested"
if errorlevel 1 goto :fail
set "TEXTURE_WORKDIR=EPICA_work_TEXTURES_GRAPHICS"
goto :textures_ready

:merge_tim_textures
echo Найдена ветка стандартных TIM-текстур.
%PY% "tools\epica\merge_texture_workdirs.py" --base-workdir "EPICA_work" --base-epica "EPICA.BIN" --tim-workdir "EPICA_work_TEXTURES" --output-workdir "EPICA_work_TEXTURES_GRAPHICS" --text-dump-dir "dumps_A" --text-dump-dir "dumps_B" --text-dump-dir "dumps_C" --text-dump-dir "dumps_D_lzss_nested"
if errorlevel 1 goto :fail
set "TEXTURE_WORKDIR=EPICA_work_TEXTURES_GRAPHICS"
goto :textures_ready

:merge_graphics_textures
echo Найдена ветка custom P0/P1/P2 graphics.
%PY% "tools\epica\merge_texture_workdirs.py" --base-workdir "EPICA_work" --base-epica "EPICA.BIN" --graphics-workdir "EPICA_work_GRAPHICS" --output-workdir "EPICA_work_TEXTURES_GRAPHICS" --text-dump-dir "dumps_A" --text-dump-dir "dumps_B" --text-dump-dir "dumps_C" --text-dump-dir "dumps_D_lzss_nested"
if errorlevel 1 goto :fail
set "TEXTURE_WORKDIR=EPICA_work_TEXTURES_GRAPHICS"
goto :textures_ready

:textures_ready
echo Рабочая база: %TEXTURE_WORKDIR%
echo Исходный EPICA_work и отдельные текстурные ветки не изменяются.

echo.
echo === Установка 22 CP932 маркеров ===
%PY% "tools\japanese\patch_ascii_compat.py"
if errorlevel 1 goto :fail

echo.
echo === Вставка A: BE16 ID357-408 ===
%PY% "tools\japanese\jp_text_tool.py" insert-be16-range --workdir "%TEXTURE_WORKDIR%" --dump-dir "dumps_A" --output-workdir "EPICA_work_A" --start 357 --end 408
if errorlevel 1 goto :fail

echo.
echo === Вставка B: event ID120-175 ===
%PY% "tools\japanese\jp_text_tool.py" insert-event-be16-range --workdir "EPICA_work_A" --dump-dir "dumps_B" --output-workdir "EPICA_work_AB" --start 120 --end 175
if errorlevel 1 goto :fail

echo.
echo === Вставка C: nested LE32/LE16, 26 обычных ресурсов ===
%PY% "tools\japanese\jp_text_tool.py" insert-nested-le16-range --workdir "EPICA_work_AB" --dump-dir "dumps_C" --output-workdir "EPICA_work_ABC"
if errorlevel 1 goto :fail

echo.
echo === Вставка D: LE32/LE16 builder для 192 внутренних LZSS-ресурсов ===
%PY% "tools\japanese\lzss_nested_text.py" insert --workdir "EPICA_work_ABC" --dump-dir "dumps_D_lzss_nested" --output-workdir "EPICA_work_ABCD"
if errorlevel 1 goto :fail

echo.
echo === Ожидание готового русского ID5 от APPLY_RU_FONT.bat ===
set /a WAIT_COUNT=0
:wait_font_overlay
if exist "EPICA_FONT_BUILD_FAILED.txt" goto :font_failed
if exist "EPICA_work_RU\ru_font_patch.json" goto :font_overlay_ready
if not exist "EPICA_FONT_BUILD_RUNNING.txt" (
  echo ERROR: шрифтовой процесс не запущен или завершился без контрольного файла.
  echo Запусти APPLY_RU_FONT.bat первым; промежуточные текстовые каталоги сохранены.
  goto :fail
)
if %WAIT_COUNT% GEQ 900 (
  echo ERROR: шрифтовой патч не завершился за 30 минут.
  goto :fail
)
timeout /t 2 /nobreak >nul
set /a WAIT_COUNT+=1
goto :wait_font_overlay

:font_failed
echo ERROR: APPLY_RU_FONT.bat сообщил об ошибке. См. EPICA_FONT_BUILD_FAILED.txt.
goto :fail

:font_overlay_ready
if not exist "SLPS_014.65_RU" (
  echo ERROR: контрольный JSON ID5 есть, но SLPS_014.65_RU отсутствует.
  goto :fail
)
echo === Объединение перевода/текстур с русским ID5 ===
%PY% "tools\font\merge_ru_font.py" merge --base "EPICA.BIN" --original-workdir "EPICA_work" --translated-workdir "EPICA_work_ABCD" --font-workdir "EPICA_work_RU" --patched-exe "SLPS_014.65_RU"
if errorlevel 1 goto :fail

echo.
echo === Финальная упаковка EPICA с переводом, текстурами и ID5 ===
%PY% "tools\epica\epica_tool.py" pack "EPICA_work_ABCD" -o "EPICA_TRANSLATED.BIN" --base "EPICA.BIN" --event120-atomic-scroll
if errorlevel 1 goto :fail

echo.
echo ГОТОВО:
echo   EPICA_TRANSLATED.BIN — единый контейнер: перевод + импортированные текстуры + русский ID5.
echo   SLPS_014.65_RU       — EXE с расширенной таблицей метрик и ASCII-дефисом.
echo   EPICA_work_ABCD      — объединённое дерево ресурсов перед упаковкой.
echo.
echo Для полной проверки запусти 06_VERIFY_TRANSLATED.bat.
echo Оригинальный EPICA.BIN и SLPS_014.65 не изменялись.
pause
exit /b 0

:fail
echo.
echo ОШИБКА сборки. Исходный EPICA.BIN и SLPS_014.65 не изменялись.
echo Промежуточные каталоги сохранены; не удаляй их до выяснения ошибки.
pause
exit /b 1
