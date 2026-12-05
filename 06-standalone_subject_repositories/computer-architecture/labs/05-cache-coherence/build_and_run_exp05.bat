@echo off
setlocal
cd /d "%~dp0"

echo ==============================================================================
echo EXP-05 PURE C++ BUILD AND RUN
echo ==============================================================================

where g++ >nul 2>nul
if errorlevel 1 (
    echo ERROR: g++ was not found.
    echo Install a recent 64-bit MinGW-w64 compiler, reopen this terminal, and check:
    echo     g++ --version
    echo.
    echo Send a screenshot of this message if you need setup help.
    pause
    exit /b 1
)

g++ --version > exp05_build_information.txt 2>&1
echo Compiler command: >> exp05_build_information.txt
echo g++ -O3 -std=c++17 -pthread -march=native exp05_cache_coherence.cpp -o exp05_cache_coherence.exe >> exp05_build_information.txt

type exp05_build_information.txt
echo.
echo Compiling native C++ benchmark...
g++ -O3 -std=c++17 -pthread -march=native exp05_cache_coherence.cpp -o exp05_cache_coherence.exe
if errorlevel 1 (
    echo.
    echo COMPILATION FAILED. Keep this window open and send its screenshot.
    pause
    exit /b 1
)

echo Compilation: PASS
echo.
exp05_cache_coherence.exe
if errorlevel 1 (
    echo.
    echo EXPERIMENT FAILED. Send the complete terminal screenshot.
    pause
    exit /b 1
)

copy /y exp05_build_information.txt exp05_results\exp05_build_information.txt >nul
powershell -NoProfile -Command "Compress-Archive -Path '.\exp05_results\*' -DestinationPath '.\exp05_results.zip' -Force"
if errorlevel 1 (
    echo.
    echo Results are valid, but automatic ZIP creation failed.
    echo Manually compress the exp05_results folder and send it.
) else (
    echo.
    echo ==============================================================================
    echo FINAL FILE READY: exp05_results.zip
    echo ==============================================================================
)

echo Take the requested terminal screenshots before closing this window.
pause
