#Requires -Version 5.1
<#
.SYNOPSIS
    关闭 分布拟合工具 的所有相关进程
.DESCRIPTION
    自动查找并终止:
    1. 打包版 exe (分布拟合工具.exe)
    2. 开发版 Python 服务器 (server.py / run.py)
    3. 监听本地端口的 Python 进程 (兜底)
#>

[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
$ErrorActionPreference = "SilentlyContinue"
$Host.UI.RawUI.WindowTitle = "关闭 分布拟合工具"

Clear-Host
Write-Host ""
Write-Host "=============================================="
Write-Host "       正在查找并关闭 分布拟合工具..."
Write-Host "=============================================="
Write-Host ""

$found = $false

# ============================================================
# 方式 1: 关闭打包后的 exe
# ============================================================
Write-Host "[1] 查找 分布拟合工具.exe ..."
$exeProc = Get-Process -Name "分布拟合工具" -ErrorAction SilentlyContinue
if ($exeProc) {
    Write-Host "    [发现] 分布拟合工具.exe (PID: $($exeProc.Id))"
    try {
        $exeProc.Kill()
        Write-Host "    [完成] 已关闭 分布拟合工具.exe"
        $found = $true
    } catch {
        Write-Host "    [失败] 无法关闭，请以管理员身份运行"
    }
} else {
    Write-Host "    (未找到)"
}

# ============================================================
# 方式 2: 查找 Python 开发服务器 (通过命令行匹配)
# ============================================================
Write-Host ""
Write-Host "[2] 查找 Python 开发服务器 ..."

$pyProcs = Get-CimInstance Win32_Process -Filter "name='python.exe' or name='pythonw.exe'" -ErrorAction SilentlyContinue |
    Where-Object {
        $cmd = $_.CommandLine
        $cmd -and (
            $cmd -match 'server\.py|run\.py'
        ) -and (
            $cmd -notmatch 'build\.bat|kill|pip\s+install|venv'
        )
    }

if ($pyProcs) {
    foreach ($p in $pyProcs) {
        $pid = $p.ProcessId
        Write-Host "    [发现] Python 进程 PID=$pid"
        try {
            Stop-Process -Id $pid -Force -ErrorAction Stop
            Write-Host "    [完成] 已关闭 Python PID=$pid"
            $found = $true
        } catch {
            Write-Host "    [失败] 无法关闭 PID=$pid，请以管理员身份运行"
        }
    }
} else {
    Write-Host "    (未找到)"
}

# ============================================================
# 方式 3: 兜底 — 查找监听 127.0.0.1 的 Python 进程
# ============================================================
if (-not $found) {
    Write-Host ""
    Write-Host "[3] 深度扫描监听端口的进程 ..."

    $listeningPids = Get-NetTCPConnection -LocalAddress 127.0.0.1 -State Listen -ErrorAction SilentlyContinue |
        Select-Object -ExpandProperty OwningProcess -Unique

    foreach ($pid in $listeningPids) {
        $proc = Get-Process -Id $pid -ErrorAction SilentlyContinue
        if ($proc -and $proc.ProcessName -match '^(python|分布拟合工具)') {
            Write-Host "    [发现] 监听进程: $($proc.ProcessName) (PID=$pid)"
            try {
                $proc.Kill()
                Write-Host "    [完成] 已关闭 PID=$pid"
                $found = $true
            } catch {
                Write-Host "    [失败] 无法关闭 PID=$pid"
            }
        }
    }
}

# ============================================================
# 结果汇总
# ============================================================
Write-Host ""
if (-not $found) {
    Write-Host "[提示] 未找到正在运行的分布拟合工具进程"
    Write-Host ""
    Write-Host "可能的原因:"
    Write-Host "  1. 程序未启动"
    Write-Host "  2. 程序已正常退出"
    Write-Host "  3. 权限不足 - 请右键以管理员身份运行"
} else {
    Write-Host "[全部完成] 分布拟合工具已关闭"
}
Write-Host ""
Write-Host "=============================================="
Write-Host "按 Enter 键退出..."
Read-Host
