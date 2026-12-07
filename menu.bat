@echo off
setlocal

:menu
cls
echo ==============================
echo   ASCII Video Maker Menu
echo ==============================
echo 1) Fit Mode (keep whole picture)
echo 2) Blur Mode (blurred background)
echo 3) Crop Mode (set pixel offset)
echo 4) Custom (enter args)
echo 5) Update from GitHub
echo 0) Exit
echo ==============================
set "choice="
set /p "choice=Select option: "

if "%choice%"=="1" goto fit
if "%choice%"=="2" goto blur
if "%choice%"=="3" goto crop
if "%choice%"=="4" goto custom
if "%choice%"=="5" goto update
if "%choice%"=="0" goto end
echo Invalid choice. Try again.
pause
goto menu

:fit
set "suffix=fit"
set "flags=--tall --tall-mode fit"
goto run

:blur
set "suffix=blur"
set "flags=--tall --tall-mode blur"
goto run

:crop
set "cropx="
set /p "cropx=Enter crop-x pixel value (e.g., 180, leave blank to center): "
set "suffix=crop"
if defined cropx (
    set "flags=--tall --tall-mode crop --crop-x %cropx%"
) else (
    set "flags=--tall --tall-mode crop"
)
goto run

:custom
set "flags="
set /p "flags=Enter custom arguments (e.g., --tall --tall-mode fit): "
set "suffix=custom"
goto run

:update
python "%~dp0run_menu.py" --update
pause
goto menu

:run
set "vid="
set /p "vid=Enter video file or URL (e.g., myvideo.mp4 or Pinterest link): "
if not defined vid goto menu
set "vid=%vid:"=%"
if not defined vid goto menu
echo ------------------------------
echo   Select Export (Auto-Graded)
echo ------------------------------
echo 1) Instagram Reels (1080p, no IG crush)
echo 2) 1080p High Bitrate (larger file)
echo 3) 1440p (1440x2560)
echo 4) 2160p / 4K (2160x3840)
echo ------------------------------
set "res=1"
set /p "res=Select option (1-4, default 1): "
set "qual=reels"
if "%res%"=="2" set "qual=1080p"
if "%res%"=="3" set "qual=1440p"
if "%res%"=="4" set "qual=2160p"
echo ------------------------------
echo   Select ASCII Size
echo ------------------------------
echo 1) Extra Bold (14x24 - giant code)
echo 2) Bold Code  (10x16 - coded look)
echo 3) Classic    (9x15  - medium code)
echo 4) Dense      (7x12  - sharp detailed ASCII)
echo 5) Fine       (5x9   - ultra-high detail)
echo ------------------------------
set "det=4"
set /p "det=Select option (1-5, default 4): "
set "detail=high"
if "%det%"=="1" set "detail=xl"
if "%det%"=="3" set "detail=normal"
if "%det%"=="4" set "detail=high"
if "%det%"=="5" set "detail=fine"
echo ------------------------------
echo   Select Code Style
echo ------------------------------
echo 1) Colored Code   (vibrant colors)
echo 2) Matrix Green   (terminal green)
echo 3) Cyber Cyan     (electric cyan)
echo 4) Retro Amber    (classic amber)
echo 5) White Terminal (monochrome)
echo 6) Teal ^& Orange  (dual-tone cinema)
echo 7) Ice ^& Violet   (dual-tone synth)
echo ------------------------------
set "sty=1"
set /p "sty=Select option (1-7, default 1): "
set "style=color"
if "%sty%"=="2" set "style=matrix"
if "%sty%"=="3" set "style=cyan"
if "%sty%"=="4" set "style=amber"
if "%sty%"=="5" set "style=mono"
if "%sty%"=="6" set "style=teal_orange"
if "%sty%"=="7" set "style=ice_violet"
echo ------------------------------
echo   Select Smoothness (FPS)
echo ------------------------------
echo 1) 30 fps   (Standard Reels)
echo 2) 60 fps   (Smooth 60fps, interpolated)
echo 3) 120 fps  (Ultra-Smooth 120fps, interpolated)
echo ------------------------------
set "fpsc=1"
set /p "fpsc=Select option (1-3, default 1): "
set "fps=30"
if "%fpsc%"=="2" set "fps=60"
if "%fpsc%"=="3" set "fps=120"
set "outdir=%~dp0ASCII Clips"
if not exist "%outdir%" mkdir "%outdir%"
python "%~dp0ascii_video.py" "%vid%" "%outdir%" --quality %qual% --detail %detail% --style %style% --fps %fps% %flags%
if errorlevel 1 (
    echo Failed to process "%vid%".
)
pause
goto menu

:end
echo Exiting menu.
endlocal
