@echo off
rem 在 Windows 上把本项目打包成单文件 exe。
rem 前提：已安装 Python 3.9+（勾选 "Add python.exe to PATH"）。

setlocal
cd /d "%~dp0"

echo [1/3] 安装依赖...
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python -m pip install pyinstaller
if errorlevel 1 goto :error

echo [2/3] 清理旧的构建产物...
if exist build rmdir /s /q build
if exist dist rmdir /s /q dist

echo [3/3] 打包 exe...
pyinstaller --noconfirm --onefile --windowed --name "DesensitizedUtil" app.py
if errorlevel 1 goto :error

echo.
echo 完成！exe 文件在 dist\DesensitizedUtil.exe
pause
exit /b 0

:error
echo.
echo 打包失败，请检查上面的错误信息。
pause
exit /b 1
