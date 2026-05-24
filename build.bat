@echo off
chcp 65001 >nul
cd /d "%~dp0"

echo ============================================
echo   Dash 分布拟合工具 — PyInstaller 打包
echo ============================================

:: 检查 Python
python --version >nul 2>&1
if %ERRORLEVEL% neq 0 (
    echo [错误] 未找到 Python，请先安装 Python 3.10+
    pause
    exit /b 1
)

:: 创建虚拟环境
if not exist ".venv_pack" (
    echo [1/5] 创建虚拟环境...
    python -m venv .venv_pack
)

:: 激活虚拟环境
call .venv_pack\Scripts\activate.bat

:: 安装依赖
echo [2/5] 安装依赖...
pip install -r requirements.txt -q

:: 清理旧构建
echo [3/5] 清理旧构建...
if exist "build\" rmdir /s /q "build"
if exist "dist\" rmdir /s /q "dist"

:: PyInstaller 打包
echo [4/5] 打包为单文件 exe...
pyinstaller ^
    --onefile ^
    --noconsole ^
    --name "分布拟合工具" ^
    --add-data "models;models" ^
    --add-data "callbacks;callbacks" ^
    --add-data "layouts;layouts" ^
    --add-data "assets;assets" ^
    --add-data "config.py;." ^
    --add-data "utils.py;." ^
    --add-data "VERSION;." ^
    --add-data "test_weibull.csv;." ^
    --hidden-import "scipy.special._ufuncs_cxx" ^
    --hidden-import "scipy.special._ufuncs" ^
    --hidden-import "scipy.linalg._fblas" ^
    --hidden-import "scipy.linalg._flapack" ^
    --hidden-import "plotly.validators" ^
    --hidden-import "dash_bootstrap_components" ^
    --collect-all "plotly" ^
    --collect-all "dash" ^
    --collect-all "dash_bootstrap_components" ^
    --collect-all "kaleido" ^
    server.py

if %ERRORLEVEL% neq 0 (
    echo [失败] PyInstaller 打包失败
    pause
    exit /b 1
)

echo [5/5] 打包完成！
echo 输出文件: dist\分布拟合工具.exe
pause
