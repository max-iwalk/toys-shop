@echo off
chcp 65001 >nul
echo =============================================
echo   小智 ESP32 固件刷机工具
echo =============================================
echo.
echo 请确保：
echo 1. 设备已通过 USB 连接电脑
echo 2. xiaozhi-hermes-bridge 已启动
echo 3. 设备处于下载模式
echo.
echo 按任意键继续...
pause >nul

set FLASH_FILE=G:\PycharmProject\xiaozhi-esp32-ota-patch\固件\patched_firmware.bin

if not exist "%FLASH_FILE%" (
    echo [错误] 固件文件不存在！
    echo 路径: %FLASH_FILE%
    pause
    exit /b 1
)

echo.
echo 正在刷入固件...
echo 固件: %FLASH_FILE%
echo.
echo 请在 ESP-Flasher 中：
echo 1. 选择 COM 端口
echo 2. 浏览选择上面的固件文件
echo 3. 设置波特率为 921600
echo 4. 点击 Flash 开始刷机
echo.
echo 或者运行以下命令（需要安装 esptool）：
echo python -m esptool --chip esp32s3 --port COM3 --baud 921600 write_flash 0x0 "%FLASH_FILE%"
echo.
echo 按任意键打开 ESP-Flasher 下载页面...
start https://github.com/EspressifApp/ESP-Flasher/releases
pause
