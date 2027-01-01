<#
.SYNOPSIS
    同步安装 ModAutoRelease 技能到本机双用户技能目录，可选打包候选 ZIP 并校验逐文件 SHA-256。
.DESCRIPTION
    将 9.SRC/mod-auto-release 同步到：
      1) %USERPROFILE%\.dsh\skills\mod-auto-release
      2) %USERPROFILE%\.agents\skills\mod-auto-release
    清理目标目录中不再存在于源码的冗余文件（通过回收站），排除 __pycache__ 与 .pyc，
    并逐文件比对相对路径、字节数和 SHA-256。
#>

[CmdletBinding()]
param(
    [string]$ZipOutputPath = ""
)

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$ProjectRoot = Split-Path -Parent (Split-Path -Parent $ScriptDir)
$SourceDir = Join-Path $ProjectRoot "9.SRC\mod-auto-release"

if (-not (Test-Path -LiteralPath $SourceDir -PathType Container)) {
    throw "找不到技能源码目录：$SourceDir"
}

$Targets = @(
    (Join-Path $env:USERPROFILE ".dsh\skills\mod-auto-release"),
    (Join-Path $env:USERPROFILE ".agents\skills\mod-auto-release")
)

function Get-RelativeFileMap {
    param([string]$Root)
    $resolvedRoot = (Resolve-Path -LiteralPath $Root).Path
    $map = [ordered]@{}
    $files = Get-ChildItem -LiteralPath $resolvedRoot -Recurse -File |
        Where-Object {
            $_.FullName -notmatch '\\__pycache__\\' -and $_.Extension -ne '.pyc'
        } |
        Sort-Object { $_.FullName.Substring($resolvedRoot.Length + 1).Replace('\', '/').ToLowerInvariant() }
    foreach ($f in $files) {
        $rel = $f.FullName.Substring($resolvedRoot.Length + 1).Replace('\', '/')
        $hash = (Get-FileHash -LiteralPath $f.FullName -Algorithm SHA256).Hash
        $map[$rel] = [pscustomobject]@{
            RelativePath = $rel
            FullName     = $f.FullName
            Length       = $f.Length
            Sha256       = $hash
        }
    }
    return $map
}

function Remove-ToRecycleBin {
    param([string]$Path)
    Add-Type -AssemblyName Microsoft.VisualBasic
    if (Test-Path -LiteralPath $Path -PathType Leaf) {
        [Microsoft.VisualBasic.FileIO.FileSystem]::DeleteFile(
            $Path,
            [Microsoft.VisualBasic.FileIO.UIOption]::OnlyErrorDialogs,
            [Microsoft.VisualBasic.FileIO.RecycleOption]::SendToRecycleBin
        )
    } elseif (Test-Path -LiteralPath $Path -PathType Container) {
        [Microsoft.VisualBasic.FileIO.FileSystem]::DeleteDirectory(
            $Path,
            [Microsoft.VisualBasic.FileIO.UIOption]::OnlyErrorDialogs,
            [Microsoft.VisualBasic.FileIO.RecycleOption]::SendToRecycleBin
        )
    }
}

$sourceMap = Get-RelativeFileMap -Root $SourceDir
Write-Output ("源码目录：{0}（共 {1} 个文件）" -f $SourceDir, $sourceMap.Count)

foreach ($target in $Targets) {
    $parent = Split-Path -Parent $target
    if (-not (Test-Path -LiteralPath $parent -PathType Container)) {
        New-Item -ItemType Directory -Path $parent -Force | Out-Null
    }
    if (-not (Test-Path -LiteralPath $target -PathType Container)) {
        New-Item -ItemType Directory -Path $target -Force | Out-Null
    }

    # 将目标目录中不再属于源码的多余文件移入回收站
    $existingFiles = Get-ChildItem -LiteralPath $target -Recurse -File -ErrorAction SilentlyContinue
    foreach ($ef in $existingFiles) {
        $rel = $ef.FullName.Substring((Resolve-Path -LiteralPath $target).Path.Length + 1).Replace('\', '/')
        if (-not $sourceMap.Contains($rel)) {
            Write-Output ("移入回收站（目标多余文件）：{0}" -f $ef.FullName)
            Remove-ToRecycleBin -Path $ef.FullName
        }
    }

    # 复制全部源码文件
    foreach ($entry in $sourceMap.Values) {
        $dest = Join-Path $target ($entry.RelativePath.Replace('/', '\'))
        $destParent = Split-Path -Parent $dest
        if (-not (Test-Path -LiteralPath $destParent -PathType Container)) {
            New-Item -ItemType Directory -Path $destParent -Force | Out-Null
        }
        Copy-Item -LiteralPath $entry.FullName -Destination $dest -Force
    }

    # 校验逐文件哈希
    $targetMap = Get-RelativeFileMap -Root $target
    if ($targetMap.Count -ne $sourceMap.Count) {
        throw ("安装目录文件数不一致：{0}（期望 {1}，实际 {2}）" -f $target, $sourceMap.Count, $targetMap.Count)
    }
    foreach ($rel in $sourceMap.Keys) {
        if (-not $targetMap.Contains($rel)) {
            throw ("安装目录缺少文件：{0} -> {1}" -f $target, $rel)
        }
        if ($targetMap[$rel].Sha256 -ne $sourceMap[$rel].Sha256 -or $targetMap[$rel].Length -ne $sourceMap[$rel].Length) {
            throw ("安装目录文件哈希或大小不一致：{0} -> {1}" -f $target, $rel)
        }
    }
    Write-Output ("校验通过：{0}（{1} 个文件逐字节 SHA-256 一致）" -f $target, $targetMap.Count)
}

if ($ZipOutputPath) {
    $zipFull = [System.IO.Path]::GetFullPath($ZipOutputPath)
    if (Test-Path -LiteralPath $zipFull) {
        throw "压缩包目标已存在，拒绝覆盖：$zipFull"
    }
    $zipParent = Split-Path -Parent $zipFull
    if (-not (Test-Path -LiteralPath $zipParent -PathType Container)) {
        throw "压缩包父目录不存在：$zipParent"
    }

    Add-Type -AssemblyName System.IO.Compression
    Add-Type -AssemblyName System.IO.Compression.FileSystem
    $archive = [System.IO.Compression.ZipFile]::Open($zipFull, [System.IO.Compression.ZipArchiveMode]::Create)
    try {
        foreach ($entry in $sourceMap.Values) {
            $entryName = "mod-auto-release/" + $entry.RelativePath
            [System.IO.Compression.ZipFileExtensions]::CreateEntryFromFile(
                $archive,
                $entry.FullName,
                $entryName,
                [System.IO.Compression.CompressionLevel]::Optimal
            ) | Out-Null
        }
    } finally {
        $archive.Dispose()
    }

    # 核对压缩包条目与逐文件 SHA-256
    $verifyZip = [System.IO.Compression.ZipFile]::OpenRead($zipFull)
    try {
        $zipEntries = @($verifyZip.Entries | Where-Object { -not $_.FullName.EndsWith("/") })
        if ($zipEntries.Count -ne $sourceMap.Count) {
            throw ("压缩包文件数不一致：期望 {0}，实际 {1}" -f $sourceMap.Count, $zipEntries.Count)
        }
        $sha = [System.Security.Cryptography.SHA256]::Create()
        try {
            foreach ($ze in $zipEntries) {
                if (-not $ze.FullName.StartsWith("mod-auto-release/")) {
                    throw "压缩包条目根路径异常：$($ze.FullName)"
                }
                $rel = $ze.FullName.Substring("mod-auto-release/".Length)
                if (-not $sourceMap.Contains($rel)) {
                    throw "压缩包包含多余条目：$($ze.FullName)"
                }
                $stream = $ze.Open()
                try {
                    $hashBytes = $sha.ComputeHash($stream)
                } finally {
                    $stream.Dispose()
                }
                $hex = ([System.BitConverter]::ToString($hashBytes)).Replace("-", "")
                if ($hex -ne $sourceMap[$rel].Sha256 -or $ze.Length -ne $sourceMap[$rel].Length) {
                    throw "压缩包条目哈希或大小不一致：$($ze.FullName)"
                }
            }
        } finally {
            $sha.Dispose()
        }
    } finally {
        $verifyZip.Dispose()
    }

    $zipFile = Get-Item -LiteralPath $zipFull
    $zipHash = (Get-FileHash -LiteralPath $zipFull -Algorithm SHA256).Hash
    Write-Output ("压缩包校验通过：{0}（{1} 字节，SHA-256：{2}，{3} 个文件逐字节一致）" -f $zipFull, $zipFile.Length, $zipHash, $sourceMap.Count)
}
