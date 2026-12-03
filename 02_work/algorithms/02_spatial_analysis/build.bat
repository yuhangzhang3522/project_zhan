@echo off
REM One-click build with MSVC x64. Change VCVARS if Visual Studio lives elsewhere.
setlocal
set VCVARS=D:\vs\VC\Auxiliary\Build\vcvars64.bat

if not exist "%VCVARS%" (
    echo [ERROR] vcvars64.bat not found: %VCVARS%
    echo Edit build.bat and set VCVARS to your local path.
    exit /b 1
)

call "%VCVARS%" >nul
if not exist build mkdir build

cl /nologo /utf-8 /std:c++17 /O2 /EHsc /W3 ^
   src\main.cpp src\csv.cpp src\shapefile.cpp src\stats.cpp src\ascii_grid.cpp ^
   /Fo:build\ /Fe:noise_analysis.exe
if errorlevel 1 (
    echo.
    echo [FAILED] compile error
    exit /b 1
)
echo.
echo [OK] built noise_analysis.exe
