# ============================================================
# 小智 ESP32 固件 OTA URL 修补脚本
# ============================================================

param(
    [Parameter(Mandatory=$true)]
    [string]`$NewIP,
    
    [string]`$OutputFile = "G:\PycharmProject\xiaozhi-esp32-ota-patch\固件\patched_firmware.bin"
)

`$FirmwarePath = "G:\PycharmProject\xiaozhi-esp32-ota-patch\固件\original\merged-binary.bin"

Write-Host "=============================================="
Write-Host "小智 ESP32 固件 OTA URL 修补工具"
Write-Host "=============================================="
Write-Host ""

# 读取固件
Write-Host "[1/4] 读取固件文件..."
`$bytes = [System.IO.File]::ReadAllBytes(`$FirmwarePath)
Write-Host "     固件大小: `$(`$bytes.Length) 字节"

# 转换为字符串
`$content = [System.Text.Encoding]::ASCII.GetString(`$bytes)

# 查找默认 OTA URL
`$oldUrl = "https://api.tenclass.net/xiaozhi/ota/"
`$newUrl = "http://`$(`$NewIP):8081/xiaozhi/ota/"

Write-Host "[2/4] 查找默认 OTA URL..."
`$index = `$content.IndexOf(`$oldUrl)
if (`$index -ge 0) {
    Write-Host "     找到 OTA URL 在位置: `$(`$index)"
    Write-Host "     原 URL: `$(`$oldUrl)"
    Write-Host "     新 URL: `$(`$newUrl)"
} else {
    Write-Host "     [错误] 未找到默认 OTA URL，固件可能已被修改或版本不匹配"
    exit 1
}

# 检查 URL 长度
if (`$newUrl.Length -ne `$oldUrl.Length) {
    Write-Host "     [警告] 新 URL 长度与原 URL 不同，可能导致固件损坏！"
    Write-Host "     原长度: `$(`$oldUrl.Length), 新长度: `$(`$newUrl.Length)"
    `$newUrl = `$newUrl.PadRight(`$oldUrl.Length, "`0")
    `$newUrl = `$newUrl.Substring(0, `$oldUrl.Length)
    Write-Host "     已填充/截断至相同长度"
}

# 替换 URL
Write-Host "[3/4] 修补固件..."
`$oldBytes = [System.Text.Encoding]::ASCII.GetBytes(`$oldUrl)
`$newBytes = [System.Text.Encoding]::ASCII.GetBytes(`$newUrl)
[Array]::Copy(`$newBytes, 0, `$bytes, `$index, `$oldBytes.Length)

# 保存修补后的固件
Write-Host "[4/4] 保存修补后的固件..."
`$outputDir = [System.IO.Path]::GetDirectoryName(`$OutputFile)
if (!(Test-Path `$outputDir)) {
    New-Item -ItemType Directory -Path `$outputDir -Force | Out-Null
}
[System.IO.File]::WriteAllBytes(`$OutputFile, `$bytes)
Write-Host "     保存到: `$(`$OutputFile)"

# 验证
`$verifyContent = [System.Text.Encoding]::ASCII.GetString(`$bytes)
if (`$verifyContent.Substring(`$index, `$newUrl.Length) -eq `$newUrl) {
    Write-Host ""
    Write-Host "=============================================="
    Write-Host "[成功] 固件修补完成！"
    Write-Host "=============================================="
    Write-Host ""
    Write-Host "修补后的固件: `$(`$OutputFile)"
    Write-Host ""
    Write-Host "下一步："
    Write-Host "1. 刷入 ESP32 设备"
    Write-Host "2. 确保 xiaozhi-hermes-bridge 的 ota_host 设置为 0.0.0.0"
    Write-Host "3. 启动 xiaozhi-hermes-bridge"
    Write-Host ""
} else {
    Write-Host "[错误] 验证失败"
    exit 1
}
