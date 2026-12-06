@echo off
setlocal

:menu
cls
echo ==============================
echo   ASCII Video Maker Menu
echo ==============================
echo 1) Tall Stack (1080x1920) - recommended
echo 2) Fit Mode (keep whole picture)
echo 3) Blur Mode (blurred background)
echo 4) Crop Mode (set pixel offset)
echo 5) Custom (enter args)
echo 6) Update from GitHub
echo 0) Exit
echo ==============================
set "choice="
set /p "choice=Select option: "

if "%choice%"=="1" goto tall
if "%choice%"=="2" goto fit
if "%choice%"=="3" goto blur
if "%choice%"=="4" goto crop
if "%choice%"=="5" goto custom
if "%choice%"=="6" goto update
if "%choice%"=="0" goto end
echo Invalid choice. Try again.
pause
goto menu

:tall
set "suffix=tall"
set "flags=--tall --tall-mode stack"
goto run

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
set /p "flags=Enter custom arguments (e.g., --tall --tall-mode stack): "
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
echo   Select Resolution
echo ------------------------------
echo 1) 1080p (1080x1920)
echo 2) 1440p (1440x2560)
echo 3) 2160p / 4K (2160x3840)
echo ------------------------------
set "res=1"
set /p "res=Select option (1-3, default 1): "
set "qual=1080p"
if "%res%"=="2" set "qual=1440p"
if "%res%"=="3" set "qual=2160p"
echo ------------------------------
echo   Select ASCII Size
echo ------------------------------
echo 1) Bold Code    (10x18 - extra large code)
echo 2) Classic Code (8x14  - coded look)
echo 3) Crisp        (6x10  - medium + sharp)
echo 4) Fine         (5x9   - high detail)
echo 5) Ultra        (4x7   - tiny ASCII)
echo ------------------------------
set "det=2"
set /p "det=Select option (1-5, default 2): "
set "detail=normal"
if "%det%"=="1" set "detail=large"
if "%det%"=="3" set "detail=high"
if "%det%"=="4" set "detail=fine"
if "%det%"=="5" set "detail=ultra"
echo ------------------------------
echo   Select Code Style
echo ------------------------------
echo 1) Colored Code   (vibrant colors)
echo 2) Matrix Green   (terminal green)
echo 3) Cyber Cyan     (electric cyan)
echo 4) Retro Amber    (classic amber)
echo 5) White Terminal (monochrome)
echo ------------------------------
set "sty=1"
set /p "sty=Select option (1-5, default 1): "
set "style=color"
if "%sty%"=="2" set "style=matrix"
if "%sty%"=="3" set "style=cyan"
if "%sty%"=="4" set "style=amber"
if "%sty%"=="5" set "style=mono"
set "outdir=%~dp0ASCII Clips"
if not exist "%outdir%" mkdir "%outdir%"
python "%~dp0ascii_video.py" "%vid%" "%outdir%" --quality %qual% --detail %detail% --style %style% %flags%
if errorlevel 1 (
    echo Failed to process "%vid%".
)
pause
goto menu

:end
echo Exiting menu.
endlocal
