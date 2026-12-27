[CmdletBinding()]
param(
    [Parameter(Mandatory=$true)]
    [ValidateSet('Download','Build')]
    [string]$Mode,
    [string]$PackageRoot = '',
    [string]$DiscPath = ''
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$Branch = 'feature/external-fmv-mp4'
$RepoUrl = 'https://github.com/metastigma-translations/EsVb.git'
$ExpectedExeSha = 'c36a188db515e05cbd86a70b61e787276edfdbcc234e5783dffb7795ba24782a'
$ExpectedEpicaSha = 'cc3ad5580d3705cf428abd9058a35ffab08f8f61a61d2399e48874c789b5236e'
$ExpectedSystemCnfSha = 'fd8824d670a3d4585ef027e048e09286404903e8133268c2f34af34d10214bc8'
$ExpectedPsxRecomp = 'b55dd44151ba76cc5c2d8ba8ee32cec34e527300'
$ExpectedRecompUi = '027080943a8df2a54e3162dce42f722389a8aa29'
$ExpectedRbengine = '28a2a472986a7d692d0378a22e756b0936413507'
$PythonExe = ''
$PythonPrefix = @()

function Write-Step([string]$Message) {
    Write-Host ''
    Write-Host ('=> ' + $Message) -ForegroundColor Cyan
}
function Write-Ok([string]$Message) {
    Write-Host ('[OK] ' + $Message) -ForegroundColor Green
}
function Fail([string]$Message) { throw $Message }

function Invoke-NativeCommand {
    param(
        [Parameter(Mandatory=$true)][string]$FilePath,
        [Parameter(Mandatory=$true)][string[]]$Arguments,
        [switch]$Quiet
    )
    $savedPreference = $ErrorActionPreference
    $items = New-Object System.Collections.ArrayList
    $exitCode = 1
    try {
        # Windows PowerShell 5.1 wraps native stderr as ErrorRecord objects.
        # Keep stderr visible but decide success only by the real process code.
        $ErrorActionPreference = 'Continue'
        & $FilePath @Arguments 2>&1 | ForEach-Object {
            [void]$items.Add($_)
            if (-not $Quiet) { Write-Host ([string]$_) }
        }
        $exitCode = $LASTEXITCODE
    }
    finally { $ErrorActionPreference = $savedPreference }
    if ($null -eq $exitCode) { $exitCode = 1 }
    return [pscustomobject]@{ ExitCode=[int]$exitCode; Output=@($items.ToArray()) }
}

function Invoke-Checked {
    param([string]$FilePath,[string[]]$Arguments,[string]$Label)
    $r = Invoke-NativeCommand -FilePath $FilePath -Arguments $Arguments
    if ($r.ExitCode -ne 0) {
        Fail "$Label failed (exit $($r.ExitCode)). See the output immediately above."
    }
    return $r
}

function Get-Python {
    $launcher = Get-Command py.exe -ErrorAction SilentlyContinue
    if (-not $launcher) { $launcher = Get-Command py -ErrorAction SilentlyContinue }
    if ($launcher) {
        $r = Invoke-NativeCommand -FilePath $launcher.Source -Arguments @('-0p') -Quiet
        if ($r.ExitCode -eq 0) {
            $versions = @()
            foreach ($line in $r.Output) {
                $t = [string]$line
                if ($t -match '^\s*(?:-V:|-)(?<major>\d+)\.(?<minor>\d+)(?:-[^\s]+)?\s') {
                    $major = [int]$Matches['major']; $minor = [int]$Matches['minor']
                    if ($major -gt 3 -or ($major -eq 3 -and $minor -ge 11)) {
                        $versions += [pscustomobject]@{Major=$major;Minor=$minor}
                    }
                }
            }
            foreach ($v in @($versions | Sort-Object Major,Minor -Descending)) {
                $prefix = '-{0}.{1}' -f $v.Major,$v.Minor
                $probe = Invoke-NativeCommand -FilePath $launcher.Source -Arguments @($prefix,'--version') -Quiet
                if ($probe.ExitCode -eq 0 -and (($probe.Output -join ' ') -match 'Python\s+(\d+)\.(\d+)')) {
                    if ([int]$Matches[1] -gt 3 -or ([int]$Matches[1] -eq 3 -and [int]$Matches[2] -ge 11)) {
                        $script:PythonExe = $launcher.Source
                        $script:PythonPrefix = @($prefix)
                        Write-Ok ("Using " + (($probe.Output -join ' ').Trim()))
                        return
                    }
                }
            }
        }
    }

    $direct = Get-Command python.exe -ErrorAction SilentlyContinue
    if (-not $direct) { $direct = Get-Command python -ErrorAction SilentlyContinue }
    if ($direct) {
        $probe = Invoke-NativeCommand -FilePath $direct.Source -Arguments @('--version') -Quiet
        if ($probe.ExitCode -eq 0 -and (($probe.Output -join ' ') -match 'Python\s+(\d+)\.(\d+)')) {
            if ([int]$Matches[1] -gt 3 -or ([int]$Matches[1] -eq 3 -and [int]$Matches[2] -ge 11)) {
                $script:PythonExe = $direct.Source
                $script:PythonPrefix = @()
                Write-Ok ("Using " + (($probe.Output -join ' ').Trim()))
                return
            }
        }
    }

    # Install an isolated interpreter for this Windows user only. Existing
    # Python versions and the machine PATH are not changed.
    $version = '3.14.11'
    $localAppData = [Environment]::GetFolderPath([Environment+SpecialFolder]::LocalApplicationData)
    if ([string]::IsNullOrWhiteSpace($localAppData)) { Fail 'LOCALAPPDATA could not be resolved.' }
    $pythonHome = Join-Path $localAppData 'EsVbBuildTools\Python-3.14.11'
    $pythonExe = Join-Path $pythonHome 'python.exe'
    if (-not (Test-Path -LiteralPath $pythonExe -PathType Leaf)) {
        Write-Step 'Download and install isolated CPython 3.14.11'
        New-Item -ItemType Directory -Force -Path $pythonHome | Out-Null
        $installer = Join-Path ([IO.Path]::GetTempPath()) ('python-3.14.11-' + [guid]::NewGuid().ToString('N') + '.exe')
        try {
            [Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
            Invoke-WebRequest -Uri 'https://www.python.org/ftp/python/3.14.11/python-3.14.11-amd64.exe' -OutFile $installer -UseBasicParsing
            $sig = Get-AuthenticodeSignature -FilePath $installer
            if ($sig.Status -ne 'Valid' -or $sig.SignerCertificate.Subject -notmatch 'Python Software Foundation') {
                Fail 'Downloaded Python installer did not pass Python Software Foundation Authenticode validation.'
            }
            $installerArgs = @('/quiet','InstallAllUsers=0','Include_launcher=0','Include_pip=1','Include_test=0',
                      'PrependPath=0','Shortcuts=0','AssociateFiles=0',('TargetDir="{0}"' -f $pythonHome))
            $p = Start-Process -FilePath $installer -ArgumentList $installerArgs -Wait -PassThru
            if ($p.ExitCode -ne 0 -and $p.ExitCode -ne 3010) { Fail "Python installer failed with exit code $($p.ExitCode)." }
        }
        finally { Remove-Item -LiteralPath $installer -Force -ErrorAction SilentlyContinue }
    }
    if (-not (Test-Path -LiteralPath $pythonExe -PathType Leaf)) { Fail "Python bootstrap did not produce $pythonExe" }
    $script:PythonExe = $pythonExe
    $script:PythonPrefix = @()
    Write-Ok "Using isolated CPython $version"
}

function Invoke-Python([string[]]$Arguments,[string]$Label='Python command') {
    if ([string]::IsNullOrWhiteSpace($script:PythonExe)) { Fail 'Python has not been selected.' }
    $all = @($script:PythonPrefix) + @($Arguments)
    Invoke-Checked -FilePath $script:PythonExe -Arguments $all -Label $Label | Out-Null
}

function Get-Sha256([string]$Path) {
    return (Get-FileHash -LiteralPath $Path -Algorithm SHA256).Hash.ToLowerInvariant()
}

function Get-CueTracks([string]$Cue) {
    # Resolve FILE records through the visible package folder, not through the
    # physical target of a CUE symlink. This is essential when both CUE and BIN
    # are linked into GAME from a read-only archive/library directory.
    $text = [IO.File]::ReadAllText($Cue).TrimStart([char]0xFEFF)
    $matches = [regex]::Matches($text,'(?im)^\s*FILE\s+(?:"([^"]+)"|(\S+))\s+\S+')
    if ($matches.Count -eq 0) { Fail "No FILE entries found in CUE: $Cue" }
    $dir = [IO.Path]::GetFullPath((Split-Path -Parent $Cue))
    $packagePrefix = $script:PackageRoot.TrimEnd('\') + '\'
    $out = @()
    foreach ($m in $matches) {
        $name = if ($m.Groups[1].Success) { $m.Groups[1].Value } else { $m.Groups[2].Value }
        if ([IO.Path]::IsPathRooted($name)) {
            $candidate = [IO.Path]::GetFullPath($name)
            if (-not $candidate.StartsWith($packagePrefix,[StringComparison]::OrdinalIgnoreCase) -and
                -not $candidate.Equals($script:PackageRoot,[StringComparison]::OrdinalIgnoreCase)) {
                # Old CUEs sometimes retain an absolute FILE path from the
                # archive workstation. Rebind by filename to the sibling link.
                $local = [IO.Path]::GetFullPath((Join-Path $dir (Split-Path -Leaf $name)))
                if (Test-Path -LiteralPath $local -PathType Leaf) { $candidate = $local }
            }
            $path = $candidate
        } else {
            $path = [IO.Path]::GetFullPath((Join-Path $dir $name))
        }
        if (-not $path.StartsWith($packagePrefix,[StringComparison]::OrdinalIgnoreCase)) { Fail "CUE FILE must resolve to a file or symlink beside the BAT files; external source path is not portable: $path" }
        if (-not (Test-Path -LiteralPath $path -PathType Leaf)) { Fail "CUE track file is missing or its symlink target is unavailable: $path" }
        $out += $path
    }
    return @($out | Select-Object -Unique)
}

function Invoke-Git([string[]]$Arguments,[string]$Label='Git command') {
    Invoke-Checked -FilePath $script:GitExe -Arguments $Arguments -Label $Label | Out-Null
}

function Get-SubmoduleHead([string]$Path,[string]$Expected) {
    $full = Join-Path $script:SourceRoot $Path
    if (-not (Test-Path -LiteralPath $full -PathType Container)) { Fail "Required recursive submodule is missing: $Path. Re-run the download BAT; no reset/update was attempted." }
    $r = Invoke-NativeCommand -FilePath $script:GitExe -Arguments @('-C',$full,'rev-parse','HEAD') -Quiet
    if ($r.ExitCode -ne 0) { Fail "Cannot read submodule revision: $Path" }
    $actual = ([string]($r.Output | Select-Object -Last 1)).Trim()
    if ($actual -ne $Expected) { Fail "Submodule pin mismatch at $Path. Expected $Expected, found $actual. Nothing was reset or overwritten." }
    Write-Ok ("$Path pin $actual")
}

function Prepare-Source {
    $git = Get-Command git.exe -ErrorAction SilentlyContinue
    if (-not $git) { $git = Get-Command git -ErrorAction SilentlyContinue }
    if (-not $git) { Fail 'Git for Windows is required. Install Git for Windows, then re-run 01_DOWNLOAD_ESVB_SOURCE_AND_TOOLS.bat.' }
    $script:GitExe = $git.Source

    $parent = Split-Path -Parent $script:PackageRoot
    $script:SourceRoot = Join-Path $parent 'EsVb-indexless-build-src'
    Write-Host "Portable package : $script:PackageRoot"
    Write-Host "Source checkout  : $script:SourceRoot"

    if (-not (Test-Path -LiteralPath (Join-Path $script:SourceRoot '.git'))) {
        if (Test-Path -LiteralPath $script:SourceRoot) {
            Fail "The expected source folder exists but is not a Git checkout: $script:SourceRoot. It was not deleted or reused. Rename/move it yourself, then rerun the download BAT."
        }
        Write-Step 'Clone current EsVb source with all recursive submodules'
        Invoke-Git @('clone','--branch',$script:Branch,'--single-branch','--recurse-submodules',$script:RepoUrl,$script:SourceRoot) 'Recursive EsVb clone'
    }
    else {
        Write-Step 'Update existing adjacent source checkout (fast-forward only)'
        $status = Invoke-NativeCommand -FilePath $script:GitExe -Arguments @('-C',$script:SourceRoot,'status','--porcelain','--untracked-files=no','--ignore-submodules=all') -Quiet
        if ($status.ExitCode -ne 0) { Fail 'Could not inspect existing source checkout.' }
        if (-not [string]::IsNullOrWhiteSpace((@($status.Output) -join ''))) {
            Fail "Tracked EsVb root files have local modifications in $script:SourceRoot. I will not reset, clean, stash or overwrite them. Existing PSXRecomp submodule edits are ignored by this root check and preserved; the exact submodule commit is checked separately."
        }
        $branch = Invoke-NativeCommand -FilePath $script:GitExe -Arguments @('-C',$script:SourceRoot,'branch','--show-current') -Quiet
        $currentBranch = ([string]($branch.Output | Select-Object -Last 1)).Trim()
        if ($currentBranch -ne $script:Branch) {
            Fail "Existing source checkout is on '$currentBranch', expected '$script:Branch'. No branch switch was attempted."
        }
        Invoke-Git @('-C',$script:SourceRoot,'fetch','origin',$script:Branch) 'Fetch current EsVb branch'
        Invoke-Git @('-C',$script:SourceRoot,'merge','--ff-only',('origin/' + $script:Branch)) 'Fast-forward EsVb source'
    }

    $head = Invoke-NativeCommand -FilePath $script:GitExe -Arguments @('-C',$script:SourceRoot,'rev-parse','HEAD') -Quiet
    if ($head.ExitCode -ne 0) { Fail 'Could not read EsVb source revision.' }
    $script:SourceHead = ([string]($head.Output | Select-Object -Last 1)).Trim()
    Write-Ok "EsVb source revision $script:SourceHead"

    # A fresh recursive clone already has these gitlinks checked out. Existing
    # clones are verified, never force-updated, so local submodule edits survive.
    Get-SubmoduleHead 'psxrecomp' $script:ExpectedPsxRecomp
    Get-SubmoduleHead 'recomp-ui' $script:ExpectedRecompUi
    Get-SubmoduleHead 'psxrecomp\lib\retcomm-rbengine' $script:ExpectedRbengine

    # The end user supplies only the original CUE and its referenced BIN files
    # beside the BATs. All proprietary game inputs are extracted automatically
    # from that disc image into the adjacent source checkout.
    if ([string]::IsNullOrWhiteSpace($script:DiscPath)) {
        $script:DiscPath = Join-Path $script:PackageRoot 'Epica_Stella_(Japan).cue'
    }
    if (-not (Test-Path -LiteralPath $script:DiscPath -PathType Leaf)) {
        Fail "CUE must be placed beside the BAT files: $script:DiscPath"
    }
    $script:DiscPath = [IO.Path]::GetFullPath($script:DiscPath)
    $script:DiscFiles = @(Get-CueTracks $script:DiscPath)
    Write-Ok "CUE validated; $($script:DiscFiles.Count) referenced BIN/WAVE track file(s) exist beside the CUE"

    $sourceInputs = Join-Path $script:SourceRoot 'inputs'
    New-Item -ItemType Directory -Force -Path $sourceInputs | Out-Null
    $extractor = Join-Path $PSScriptRoot 'extract_iso_file.py'
    if (-not (Test-Path -LiteralPath $extractor -PathType Leaf)) { Fail "Missing helper file: $extractor" }

    # Extract the original PS-X EXE directly from the ISO. No inputs folder or
    # separately supplied SLPS_014.65 is required in the portable game folder.
    $sourceExe = Join-Path $sourceInputs 'SLPS_014.65'
    if (Test-Path -LiteralPath $sourceExe -PathType Leaf) {
        $exeHash = Get-Sha256 $sourceExe
        if ($exeHash -ne $script:ExpectedExeSha) { Fail "Existing source SLPS_014.65 is not the verified original ($exeHash). It was not overwritten." }
    } else {
        Write-Step 'Extract original SLPS_014.65 from the CUE/BIN image'
        Invoke-Python @($extractor,'--cue',$script:DiscPath,'--file','SLPS_014.65','--out',$sourceExe,'--sha256',$script:ExpectedExeSha) 'SLPS_014.65 extraction'
        $exeHash = Get-Sha256 $sourceExe
    }
    if ($exeHash -ne $script:ExpectedExeSha) { Fail "SLPS_014.65 SHA-256 mismatch after extraction: $exeHash" }
    Write-Ok "Original PS-X EXE extracted and verified ($exeHash)"

    $epica = Join-Path $sourceInputs 'EPICA.BIN'
    if (-not (Test-Path -LiteralPath $epica -PathType Leaf)) {
        Write-Step 'Extract verified EPICA.BIN from the original CUE/BIN data track'
        Invoke-Python @($extractor,'--cue',$script:DiscPath,'--file','EPICA.BIN','--out',$epica,'--sha256',$script:ExpectedEpicaSha) 'EPICA.BIN extraction'
    }
    $epicaHash = Get-Sha256 $epica
    if ($epicaHash -ne $script:ExpectedEpicaSha) { Fail "Source EPICA.BIN SHA-256 mismatch: $epicaHash" }
    Write-Ok "EPICA.BIN verified ($epicaHash)"

    # game.toml references a generated seed list. Build the matching original
    # SYSTEM.CNF from the same CUE so the first `generate` run has all verified
    # inputs and does not silently omit the 664 first-pass entry seeds.
    $systemCnf = Join-Path $sourceInputs 'SYSTEM.CNF'
    if (-not (Test-Path -LiteralPath $systemCnf -PathType Leaf)) {
        Write-Step 'Extract verified SYSTEM.CNF from the original CUE/BIN data track'
        Invoke-Python @($extractor,'--cue',$script:DiscPath,'--file','SYSTEM.CNF','--out',$systemCnf,'--sha256',$script:ExpectedSystemCnfSha) 'SYSTEM.CNF extraction'
    }
    $systemHash = Get-Sha256 $systemCnf
    if ($systemHash -ne $script:ExpectedSystemCnfSha) { Fail "SYSTEM.CNF SHA-256 mismatch: $systemHash" }
    Write-Ok "SYSTEM.CNF verified ($systemHash)"
}

function New-BuildDiscMirror {
    # Stage only a tiny CUE shim. BIN files remain in PackageRoot (including
    # user-created symlinks); the shim's FILE records point to those exact paths.
    $sourceCue = $script:DiscPath
    $sourceDir = [IO.Path]::GetFullPath((Split-Path -Parent $sourceCue)).TrimEnd('\')
    $packagePrefix = $script:PackageRoot.TrimEnd('\') + '\'
    $stageRoot = Join-Path $script:SourceRoot '.cache\esvb-build-disc'
    $ownerMarker = Join-Path $stageRoot '.esvb-helper-owned'
    if (Test-Path -LiteralPath $stageRoot -PathType Container) {
        if (-not (Test-Path -LiteralPath $ownerMarker -PathType Leaf)) { Fail "Refusing to replace unowned disc staging folder: $stageRoot" }
        Remove-Item -LiteralPath $stageRoot -Recurse -Force
    }
    New-Item -ItemType Directory -Force -Path $stageRoot | Out-Null
    [IO.File]::WriteAllText($ownerMarker,'EsVb helper-owned temporary CUE shim',[Text.Encoding]::ASCII)

    $cueText = [IO.File]::ReadAllText($sourceCue).TrimStart([char]0xFEFF)
    $filePattern = '(?im)^(?<prefix>[ \t]*FILE[ \t]+)(?:"(?<quoted>[^"]+)"|(?<plain>\S+))(?<suffix>[ \t]+\S+.*)$'
    $fileMatches = [regex]::Matches($cueText,$filePattern)
    if ($fileMatches.Count -eq 0) { Fail "No FILE entries found while preparing local CUE: $sourceCue" }
    $rewriter = [System.Text.RegularExpressions.MatchEvaluator]{
        param($match)
        $name = if ($match.Groups['quoted'].Success) { $match.Groups['quoted'].Value } else { $match.Groups['plain'].Value }
        if ([IO.Path]::IsPathRooted($name)) {
            $trackPath = [IO.Path]::GetFullPath($name)
            if (-not $trackPath.StartsWith($packagePrefix,[StringComparison]::OrdinalIgnoreCase) -and
                -not $trackPath.Equals($script:PackageRoot,[StringComparison]::OrdinalIgnoreCase)) {
                # Rebind stale absolute FILE paths from the original rip to the
                # matching sibling BIN symlink supplied with this portable kit.
                $local = [IO.Path]::GetFullPath((Join-Path $sourceDir (Split-Path -Leaf $name)))
                if (Test-Path -LiteralPath $local -PathType Leaf) { $trackPath = $local }
            }
        } else {
            $trackPath = [IO.Path]::GetFullPath((Join-Path $sourceDir $name))
        }
        if (-not $trackPath.StartsWith($packagePrefix,[StringComparison]::OrdinalIgnoreCase)) { Fail "CUE FILE tracks must resolve through files/symlinks beside the BAT files; refusing external path: $trackPath" }
        if (-not (Test-Path -LiteralPath $trackPath -PathType Leaf)) { Fail "CUE track file is missing or its link target is unavailable: $trackPath" }
        $stream = [IO.File]::OpenRead($trackPath)
        try { if ($stream.Length -le 0) { Fail "CUE track is empty: $trackPath" } } finally { $stream.Dispose() }
        return $match.Groups['prefix'].Value + '"' + $trackPath + '"' + $match.Groups['suffix'].Value
    }
    $buildCueText = [regex]::Replace($cueText,$filePattern,$rewriter)
    $buildCue = Join-Path $stageRoot (Split-Path -Leaf $sourceCue)
    [IO.File]::WriteAllText($buildCue,$buildCueText,[Text.UTF8Encoding]::new($false))
    $stagedTracks = @(Get-CueTracks $buildCue)
    if ($stagedTracks.Count -ne $script:DiscFiles.Count) { Fail "CUE shim validation mismatch: source tracks=$($script:DiscFiles.Count), staged FILE targets=$($stagedTracks.Count)." }
    $script:BuildDiscRoot = $stageRoot
    $script:BuildDiscPath = [IO.Path]::GetFullPath($buildCue)
    if (-not (Test-Path -LiteralPath $script:BuildDiscPath -PathType Leaf)) { Fail "Local build CUE was not created: $script:BuildDiscPath" }
    Write-Ok "Local CUE shim: $script:BuildDiscPath ($($stagedTracks.Count) original package-local BIN path(s) reused; no BIN copy or hardlink)"
}

function Patch-PlayerDiagnosticBounds {
    # PSX_MAX_PLAYERS is 1 for EsVb, but this upstream diagnostic format used
    # g_players[1] unconditionally. Keep the P2 field for multi-player builds;
    # emit -1 when the binary has only P1, avoiding a real out-of-bounds read.
    $main = Join-Path $script:SourceRoot 'psxrecomp\runtime\src\main.cpp'
    if (-not (Test-Path -LiteralPath $main -PathType Leaf)) { Fail "PSXRecomp runtime main.cpp missing: $main" }
    $source = [IO.File]::ReadAllText($main)
    $newline = if ($source.Contains("`r`n")) { "`r`n" } else { "`n" }
    $pattern = 'g_players\[0\]\.deadzone,\s*\r?\n\s*g_players\[1\]\.kind,'
    $foundMatches = [regex]::Matches($source,$pattern)
    if ($foundMatches.Count -eq 1) {
        $replacement = 'g_players[0].deadzone,' + $newline +
            '#if PSX_MAX_PLAYERS > 1' + $newline +
            '        g_players[1].kind,' + $newline +
            '#else' + $newline +
            '        -1,' + $newline +
            '#endif'
        $match = $foundMatches[0]
        $source = $source.Substring(0,$match.Index) + $replacement +
            $source.Substring($match.Index + $match.Length)
        if ($source -match '(?s)g_players\[0\]\.deadzone,\s*g_players\[1\]\.kind,') {
            Fail 'P2 bounds patch postcondition failed; direct g_players[1] diagnostic access remains.'
        }
        [IO.File]::WriteAllText($main,$source,[System.Text.UTF8Encoding]::new($false))
        Write-Ok 'Guarded P2 diagnostic access for PSX_MAX_PLAYERS=1'
        return
    }
    if ($foundMatches.Count -eq 0 -and $source -match '(?s)#if\s+PSX_MAX_PLAYERS\s*>\s*1.{0,160}g_players\[1\]\.kind') {
        Write-Ok 'P2 diagnostic access is already bounds-guarded'
        return
    }
    if ($foundMatches.Count -eq 0 -and $source -notmatch 'g_players\[1\]\.kind') {
        Write-Ok 'No unguarded P2 diagnostic access exists in this PSXRecomp revision'
        return
    }
    Fail "Could not safely apply the P2 bounds fix: expected one known diagnostic anchor, found $($foundMatches.Count). No other source was edited."
}

function Patch-CompilerWarningNoise {
    # These are narrow, semantics-preserving spelling fixes in the pinned
    # PSXRecomp source: Clang's recommended UDL token spacing and a nested
    # comment opener in documentation. Exact occurrence counts make the
    # operation fail closed if the pinned source ever changes unexpectedly.
    $framework = Join-Path $script:SourceRoot 'psxrecomp'
    $fixes = @(
        [pscustomobject]@{
            Path=(Join-Path $framework 'recompiler\lib\fmt\include\fmt\format.h')
            Old='operator"" _a'; New='operator""_a'; Count=1; Label='fmt UDL warning'
        },
        [pscustomobject]@{
            Path=(Join-Path $framework 'recompiler\lib\toml11\toml\literal.hpp')
            Old='operator"" _toml'; New='operator""_toml'; Count=2; Label='toml11 UDL warnings'
        },
        [pscustomobject]@{
            Path=(Join-Path $framework 'runtime\include\pgxp.h')
            Old='*x16/*y16'; New='x16 and y16'; Count=1; Label='PGXP nested-comment warning'
        }
    )
    foreach ($fix in $fixes) {
        if (-not (Test-Path -LiteralPath $fix.Path -PathType Leaf)) {
            Fail "Compiler warning source file missing: $($fix.Path)"
        }
        $content = [IO.File]::ReadAllText($fix.Path)
        $count = ([regex]::Matches($content,[regex]::Escape($fix.Old))).Count
        if ($count -eq $fix.Count) {
            $content = $content.Replace($fix.Old,$fix.New)
            [IO.File]::WriteAllText($fix.Path,$content,[System.Text.UTF8Encoding]::new($false))
            Write-Ok "Applied $($fix.Label) cleanup"
        } elseif ($count -eq 0 -and $content.Contains($fix.New)) {
            Write-Ok "$($fix.Label) already cleaned"
        } else {
            Fail "Refusing an unexpected $($fix.Label) source state: expected $($fix.Count) old anchor(s), found $count in $($fix.Path)"
        }
    }
}

function Ensure-TccOverlayArchive {
    # Keep normal TLS validation first. If old CA stores reject mirror
    # certificates, allow a transport-only fallback, never a hash bypass.
    $cache = Join-Path $script:SourceRoot '.cache\overlay-toolchain'
    New-Item -ItemType Directory -Force -Path $cache | Out-Null
    $archive = Join-Path $cache 'tcc-0.9.27-win64-bin.zip'
    $expected = '34a721949a2583fdff725312da092fa0f5f1f284b702e6f811c6954714faabb2'
    if (Test-Path -LiteralPath $archive -PathType Leaf) {
        if ((Get-Sha256 $archive) -eq $expected) { Write-Ok 'Verified cached TinyCC 0.9.27 archive'; return }
        Move-Item -LiteralPath $archive -Destination ($archive + '.invalid-' + (Get-Date -Format 'yyyyMMdd-HHmmss'))
    }
    [Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
    $urls = @(
        'https://debian.netcologne.de/savannah/tinycc/tcc-0.9.27-win64-bin.zip',
        'https://mirror.easyname.de/nongnu/tinycc/tcc-0.9.27-win64-bin.zip',
        'https://mirrors.fe.up.pt/pub/nongnu/tinycc/tcc-0.9.27-win64-bin.zip',
        'https://mirror.ossplanet.org/nongnu/tinycc/tcc-0.9.27-win64-bin.zip',
        'https://openbsd.c3sl.ufpr.br/savannah-nongnu/tinycc/tcc-0.9.27-win64-bin.zip',
        'https://download.savannah.gnu.org/releases/tinycc/tcc-0.9.27-win64-bin.zip'
    )
    $curl = Get-Command curl.exe -ErrorAction SilentlyContinue
    foreach ($insecure in @($false,$true)) {
        if ($insecure -and -not $curl) { break }
        foreach ($url in $urls) {
            $temp = Join-Path $cache ('tcc-download-' + [guid]::NewGuid().ToString('N') + '.zip')
            try {
                if ($insecure) { Write-Host 'TCC TLS fallback: certificate validation bypassed, exact SHA-256 still mandatory' -ForegroundColor Yellow }
                if ($curl) {
                    $args = @('--fail','--location','--silent','--show-error','--connect-timeout','20','--max-time','180','--retry','1','--output',$temp)
                    if ($insecure) { $args = @('--insecure') + $args }
                    $r = Invoke-NativeCommand -FilePath $curl.Source -Arguments ($args + @($url)) -Quiet
                    if ($r.ExitCode -ne 0) { throw "curl.exe failed (exit $($r.ExitCode)): $(@($r.Output) -join ' ')" }
                } else { Invoke-WebRequest -Uri $url -OutFile $temp -UseBasicParsing -TimeoutSec 180 }
                $actual = Get-Sha256 $temp
                if ($actual -ne $expected) { Write-Host "Rejected TCC mirror hash $actual" -ForegroundColor Yellow; continue }
                Move-Item -LiteralPath $temp -Destination $archive -Force
                Write-Ok "TinyCC 0.9.27 cached and SHA-256 verified ($actual)"
                return
            } catch { Write-Host "TCC mirror failed: $($_.Exception.Message)" -ForegroundColor Yellow }
            finally { Remove-Item -LiteralPath $temp -Force -ErrorAction SilentlyContinue }
        }
    }
    Fail "Could not obtain SHA-256-verified TinyCC 0.9.27 archive. No EXE was replaced. Expected SHA-256: $expected"
}

function Get-ValidVulkanSdkRoot([string]$Version) {
    $localAppData = [Environment]::GetFolderPath([Environment+SpecialFolder]::LocalApplicationData)
    $localSdk = $null
    if (-not [string]::IsNullOrWhiteSpace($localAppData)) {
        $localSdk = Join-Path $localAppData "EsVbBuildTools\VulkanSDK\$Version"
    }
    $candidates = @(
        $env:VULKAN_SDK,
        [Environment]::GetEnvironmentVariable('VULKAN_SDK','User'),
        [Environment]::GetEnvironmentVariable('VULKAN_SDK','Machine'),
        $localSdk,
        (Join-Path $env:SystemDrive "VulkanSDK\$Version")
    ) | Where-Object { -not [string]::IsNullOrWhiteSpace($_) } | Select-Object -Unique
    foreach ($candidate in $candidates) {
        $root = [IO.Path]::GetFullPath(([string]$candidate).Trim().Trim([char]34))
        $header = Join-Path $root 'Include\vulkan\vulkan.h'
        $glslc = Join-Path $root 'Bin\glslc.exe'
        if ((Test-Path -LiteralPath $header -PathType Leaf) -and (Test-Path -LiteralPath $glslc -PathType Leaf)) { return $root }
    }
    return $null
}

function Ensure-VulkanSdk {
    # Pinned LunarG Windows x64 SDK: exact official SHA-256 is required.
    $version = '1.4.370.0'
    $expected = '05b984f7279c82b5e4cee9db326ade1f759230fa07a37f5f1f486f158f3a4102'
    $sdk = Get-ValidVulkanSdkRoot $version
    if ($sdk) {
        $env:VULKAN_SDK = $sdk
        $env:VK_SDK_PATH = $sdk
        $env:PATH = (Join-Path $sdk 'Bin') + ';' + $env:PATH
        Write-Ok "Vulkan SDK verified: $sdk"
        return $sdk
    }

    Write-Step "Install official LunarG Vulkan SDK $version (headers + glslc)"
    $localAppData = [Environment]::GetFolderPath([Environment+SpecialFolder]::LocalApplicationData)
    if ([string]::IsNullOrWhiteSpace($localAppData)) { Fail 'LOCALAPPDATA could not be resolved for Vulkan SDK download cache.' }
    $cache = Join-Path $localAppData 'EsVbBuildTools\VulkanSDK'
    New-Item -ItemType Directory -Force -Path $cache | Out-Null
    $installer = Join-Path $cache "vulkansdk-windows-X64-$version.exe"
    if (Test-Path -LiteralPath $installer -PathType Leaf) {
        if ((Get-Sha256 $installer) -ne $expected) {
            Move-Item -LiteralPath $installer -Destination ($installer + '.invalid-' + (Get-Date -Format 'yyyyMMdd-HHmmss'))
        }
    }
    if (-not (Test-Path -LiteralPath $installer -PathType Leaf)) {
        $url = "https://sdk.lunarg.com/sdk/download/$version/windows/vulkansdk-windows-X64-$version.exe"
        $temp = $installer + '.download'
        Remove-Item -LiteralPath $temp -Force -ErrorAction SilentlyContinue
        $curl = Get-Command curl.exe -ErrorAction SilentlyContinue
        try {
            if ($curl) {
                $r = Invoke-NativeCommand -FilePath $curl.Source -Arguments @('--fail','--location','--silent','--show-error','--connect-timeout','30','--max-time','1800','--retry','2','--output',$temp,$url) -Quiet
                if ($r.ExitCode -ne 0) { throw "curl.exe failed (exit $($r.ExitCode)): $(@($r.Output) -join ' ')" }
            } else {
                [Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
                Invoke-WebRequest -Uri $url -OutFile $temp -UseBasicParsing -TimeoutSec 1800
            }
        } catch {
            if (-not $curl) { Fail "Vulkan SDK download failed with TLS validation enabled and curl.exe is unavailable: $($_.Exception.Message)" }
            Write-Host 'LunarG TLS validation failed; retrying only as transport fallback. Official SHA-256 remains mandatory.' -ForegroundColor Yellow
            Remove-Item -LiteralPath $temp -Force -ErrorAction SilentlyContinue
            $r = Invoke-NativeCommand -FilePath $curl.Source -Arguments @('--insecure','--fail','--location','--silent','--show-error','--connect-timeout','30','--max-time','1800','--retry','2','--output',$temp,$url) -Quiet
            if ($r.ExitCode -ne 0) { Fail "Vulkan SDK fallback download failed (exit $($r.ExitCode)): $(@($r.Output) -join ' ')" }
        }
        if (-not (Test-Path -LiteralPath $temp -PathType Leaf)) { Fail 'LunarG download did not produce an installer file.' }
        $actual = Get-Sha256 $temp
        if ($actual -ne $expected) {
            Remove-Item -LiteralPath $temp -Force -ErrorAction SilentlyContinue
            Fail "Vulkan SDK installer SHA-256 mismatch: got $actual, expected $expected. Installer was rejected."
        }
        Move-Item -LiteralPath $temp -Destination $installer -Force
        Write-Ok "Official LunarG Vulkan SDK installer verified ($actual)"
    } else { Write-Ok 'Reusing cached SHA-256-verified LunarG Vulkan SDK installer' }

    # Use LunarG's copy_only mode under the current user's LocalAppData.
    # copy_only avoids administrator/UAC prompts and machine PATH changes.
    # LunarG may still leave installer-maintenance metadata in the registry.
    $sdkInstallRoot = Join-Path $cache $version
    New-Item -ItemType Directory -Force -Path $sdkInstallRoot | Out-Null
    $installArgs = @('--root',('"' + $sdkInstallRoot + '"'),
        '--accept-licenses','--default-answer','--confirm-command','install','copy_only=1')
    try {
        $process = Start-Process -FilePath $installer -ArgumentList $installArgs -Wait -PassThru
    } catch {
        Fail "Vulkan SDK installation failed. Verified installer remains at $installer. Details: $($_.Exception.Message)"
    }
    if ($process.ExitCode -ne 0 -and $process.ExitCode -ne 3010) { Fail "LunarG Vulkan SDK installer failed with exit code $($process.ExitCode). Verified installer retained at $installer" }
    $sdk = Get-ValidVulkanSdkRoot $version
    if (-not $sdk) { Fail "Vulkan SDK installer completed but Include\vulkan\vulkan.h and Bin\glslc.exe were not found under $sdkInstallRoot." }
    $env:VULKAN_SDK = $sdk
    $env:VK_SDK_PATH = $sdk
    $env:PATH = (Join-Path $sdk 'Bin') + ';' + $env:PATH
    $probe = Invoke-NativeCommand -FilePath (Join-Path $sdk 'Bin\glslc.exe') -Arguments @('--version') -Quiet
    if ($probe.ExitCode -ne 0) { Fail "Vulkan glslc verification failed: $(@($probe.Output) -join ' ')" }
    Write-Ok "Vulkan SDK $version installed and verified: $sdk"
    return $sdk
}

function Get-GraphicsCMakeOption {
    # Recovery build: Vulkan is deliberately disabled until a real window /
    # swapchain / GPU-driver test passes on the target machine. This also makes
    # the pinned runtime force any saved Vulkan renderer choice back to OpenGL
    # before it creates the SDL window.
    Write-Ok 'Vulkan disabled for this recovery build; OpenGL remains the only selectable renderer.'
    return '-DPSX_ENABLE_VULKAN=OFF'
}

function Ensure-ToolchainAndEmitters {
    $cli = Join-Path $script:SourceRoot 'psxrecomp\psxrecomp_cli.py'
    if (-not (Test-Path -LiteralPath $cli -PathType Leaf)) { Fail "PSXRecomp CLI missing: $cli" }
    Write-Step 'Download/resolve cmake-clang-v1 toolchain into the source checkout'
    Invoke-Python @($cli,'ensure-toolchain','--project-root',$script:SourceRoot) 'Toolchain download/resolve'
    $toolchainBin = Join-Path $script:SourceRoot 'toolchain\latest\bin'
    if (Test-Path -LiteralPath $toolchainBin -PathType Container) {
        # Process-local only: this lets static overlay compilation find clang
        # and its companion linker/DLLs without editing the user's PATH.
        $env:Path = $toolchainBin + ';' + $env:Path
        Write-Ok "Using project toolchain: $toolchainBin"
    }
    Write-Step 'Build pinned PSXRecomp game and BIOS emitters'
    Invoke-Python @($cli,'ensure-emitters','--project-root',$script:SourceRoot) 'PSXRecomp emitter setup'
}

function Verify-MainGeneratedC {
    $generated = Join-Path $script:SourceRoot 'generated'
    $dispatcher = Join-Path $generated 'SLPS_014.65_dispatch.c'
    $shards = @(Get-ChildItem -LiteralPath $generated -Filter 'SLPS_014.65_full_*.c' -File -ErrorAction SilentlyContinue)
    if (-not (Test-Path -LiteralPath $dispatcher -PathType Leaf) -or $shards.Count -ne 37) {
        Fail "Main game C generation incomplete: expected dispatcher + 37 shards, found dispatcher=$([bool](Test-Path -LiteralPath $dispatcher)) shards=$($shards.Count)."
    }
    Write-Ok 'Main game C: dispatcher + 37 full-C shards'
}

function Generate-OverlayC {
    Write-Step 'Extract and validate the four EPICA code overlays'
    $extract = Join-Path $script:SourceRoot 'tools\port\extract_epica_overlays.py'
    $analyze = Join-Path $script:SourceRoot 'tools\port\analyze_epica_overlay_loads.py'
    $prepare = Join-Path $script:SourceRoot 'tools\port\prepare_epica_overlay_captures.py'
    foreach ($p in @($extract,$analyze,$prepare)) { if (-not (Test-Path -LiteralPath $p -PathType Leaf)) { Fail "Overlay generation tool missing: $p" } }
    $inputs = Join-Path $script:SourceRoot 'inputs'
    $overlays = Join-Path $inputs 'overlays'
    $overlayWork = Join-Path $overlays 'psxrecomp'
    Invoke-Python @($extract,'--epica',(Join-Path $inputs 'EPICA.BIN'),'--out',$overlays) 'EPICA overlay extraction'
    Invoke-Python @($analyze,'--exe',(Join-Path $inputs 'SLPS_014.65'),'--overlays',$overlays,'--out',$overlayWork) 'EPICA loader-root analysis'
    Invoke-Python @($prepare,'--manifest',(Join-Path $overlayWork 'loader_manifest.json'),'--overlays',$overlays,'--exe',(Join-Path $inputs 'SLPS_014.65'),'--out',(Join-Path $overlayWork 'overlay_captures.json')) 'PSXRecomp overlay-capture preparation'

    Write-Step 'Compile four static EPICA overlay C images'
    $framework = Join-Path $script:SourceRoot 'psxrecomp'
    $compile = Join-Path $framework 'tools\compile_overlays.py'
    $runtimeInclude = Join-Path $framework 'runtime\include'
    $config = Join-Path $script:SourceRoot 'game.toml'
    $capture = Join-Path $overlayWork 'overlay_captures.json'
    $recompilerCandidates = @(
        (Join-Path $framework 'recompiler\build\psxrecomp-game.exe'),
        (Join-Path $script:SourceRoot 'build-recompiler\psxrecomp-game.exe'),
        (Join-Path $framework 'recompiler\build\Release\psxrecomp-game.exe')
    )
    $emitter = $recompilerCandidates | Where-Object { Test-Path -LiteralPath $_ -PathType Leaf } | Select-Object -First 1
    if (-not $emitter) { Fail 'psxrecomp-game.exe was not found after ensure-emitters.' }
    $toolchainBin = Join-Path $script:SourceRoot 'toolchain\latest\bin'
    $clang = Join-Path $toolchainBin 'clang.exe'
    if (-not (Test-Path -LiteralPath $compile -PathType Leaf) -or -not (Test-Path -LiteralPath $clang -PathType Leaf)) {
        Fail "Static overlay compiler or clang is missing. Expected $compile and $clang"
    }
    $overlayOut = Join-Path $script:SourceRoot 'generated\overlays'
    New-Item -ItemType Directory -Force -Path $overlayOut | Out-Null
    Invoke-Python @($compile,'--captures',$capture,'--game-toml',$config,'--recompiler',$emitter,
        '--runtime-include',$runtimeInclude,'--project-root',$script:SourceRoot,'--out-dir',$overlayOut,
        '--static','--gcc',$clang,'--target-os','win','--jobs','2','--force') 'Static EPICA overlay C generation'
    $dispatcher = Join-Path $overlayOut 'overlays_static.c'
    $shards = @(Get-ChildItem -LiteralPath $overlayOut -Filter 'overlays_static_*.c' -File -ErrorAction SilentlyContinue)
    if (-not (Test-Path -LiteralPath $dispatcher -PathType Leaf) -or $shards.Count -lt 4) {
        Fail "Static overlay C generation incomplete: expected overlays_static.c and at least four shard files; found dispatcher=$([bool](Test-Path -LiteralPath $dispatcher)) shards=$($shards.Count)."
    }
    Write-Ok "Static EPICA overlays: dispatcher + $($shards.Count) C shard(s)"
}

function Test-Amd64Pe([string]$Path) {
    $stream = [IO.File]::OpenRead($Path)
    try {
        $reader = New-Object IO.BinaryReader($stream)
        $stream.Position = 0x3c
        $pe = $reader.ReadInt32()
        if ($pe -lt 0x40 -or $pe -gt ($stream.Length - 6)) { return $false }
        $stream.Position = $pe
        if ($reader.ReadUInt32() -ne 0x00004550) { return $false }
        return ($reader.ReadUInt16() -eq 0x8664)
    }
    finally { $stream.Dispose() }
}



function Convert-PeRvaToFileOffset([byte[]]$Bytes, [uint32]$Rva, [int]$SectionTableOffset, [int]$SectionCount, [uint32]$SizeOfHeaders) {
    if ($Rva -lt $SizeOfHeaders) { return [int]$Rva }
    for ($i = 0; $i -lt $SectionCount; $i++) {
        $section = $SectionTableOffset + ($i * 40)
        if ($section -lt 0 -or ($section + 40) -gt $Bytes.Length) { Fail 'Malformed PE section table while resolving an import RVA.' }
        $virtualSize = [BitConverter]::ToUInt32($Bytes, $section + 8)
        $virtualAddress = [BitConverter]::ToUInt32($Bytes, $section + 12)
        $rawSize = [BitConverter]::ToUInt32($Bytes, $section + 16)
        $rawPointer = [BitConverter]::ToUInt32($Bytes, $section + 20)
        $extent = [Math]::Max([double]$virtualSize, [double]$rawSize)
        if ([double]$Rva -ge [double]$virtualAddress -and [double]$Rva -lt ([double]$virtualAddress + $extent)) {
            $delta = [double]$Rva - [double]$virtualAddress
            if ($delta -ge $rawSize) { Fail 'PE import RVA points into an uninitialized section range.' }
            $offset = [double]$rawPointer + $delta
            if ($offset -lt 0 -or $offset -ge $Bytes.Length) { Fail 'PE import RVA resolves outside the file.' }
            return [int]$offset
        }
    }
    Fail ('PE import RVA 0x{0:X8} does not map to a file section.' -f $Rva)
}

function Get-PeImportedDllNames([string]$Path) {
    $bytes = [IO.File]::ReadAllBytes($Path)
    if ($bytes.Length -lt 0x100) { Fail "PE file is too small to contain headers: $Path" }
    $peOffset = [BitConverter]::ToInt32($bytes, 0x3c)
    if ($peOffset -lt 0x40 -or ($peOffset + 24) -gt $bytes.Length) { Fail "Invalid PE header offset: $Path" }
    if ([BitConverter]::ToUInt32($bytes, $peOffset) -ne 0x00004550) { Fail "Invalid PE signature: $Path" }
    $sectionCount = [BitConverter]::ToUInt16($bytes, $peOffset + 6)
    $optionalSize = [BitConverter]::ToUInt16($bytes, $peOffset + 20)
    $optionalOffset = $peOffset + 24
    if (($optionalOffset + $optionalSize) -gt $bytes.Length -or $optionalSize -lt 112) { Fail "Invalid PE optional header: $Path" }
    $magic = [BitConverter]::ToUInt16($bytes, $optionalOffset)
    if ($magic -eq 0x20b) { $directoryOffset = $optionalOffset + 112 }
    elseif ($magic -eq 0x10b) { $directoryOffset = $optionalOffset + 96 }
    else { Fail ('Unsupported PE optional header magic 0x{0:X4}: {1}' -f $magic, $Path) }
    if (($directoryOffset + 16) -gt ($optionalOffset + $optionalSize)) { Fail "PE data directory is truncated: $Path" }
    $importRva = [BitConverter]::ToUInt32($bytes, $directoryOffset + 8)
    $importSize = [BitConverter]::ToUInt32($bytes, $directoryOffset + 12)
    if ($importRva -eq 0 -or $importSize -eq 0) { return @() }
    $sizeOfHeaders = [BitConverter]::ToUInt32($bytes, $optionalOffset + 60)
    $sectionTable = $optionalOffset + $optionalSize
    $descriptorOffset = Convert-PeRvaToFileOffset $bytes $importRva $sectionTable $sectionCount $sizeOfHeaders
    $names = New-Object System.Collections.ArrayList
    $limit = [Math]::Min($bytes.Length, ($descriptorOffset + [int]$importSize + 20))
    $cursor = $descriptorOffset
    while (($cursor + 20) -le $limit) {
        $originalThunk = [BitConverter]::ToUInt32($bytes, $cursor)
        $timestamp = [BitConverter]::ToUInt32($bytes, $cursor + 4)
        $forwarder = [BitConverter]::ToUInt32($bytes, $cursor + 8)
        $nameRva = [BitConverter]::ToUInt32($bytes, $cursor + 12)
        $firstThunk = [BitConverter]::ToUInt32($bytes, $cursor + 16)
        if (($originalThunk -bor $timestamp -bor $forwarder -bor $nameRva -bor $firstThunk) -eq 0) { break }
        if ($nameRva -eq 0) { Fail "Malformed PE import descriptor without a DLL name: $Path" }
        $nameOffset = Convert-PeRvaToFileOffset $bytes $nameRva $sectionTable $sectionCount $sizeOfHeaders
        $end = $nameOffset
        while ($end -lt $bytes.Length -and $bytes[$end] -ne 0) { $end++ }
        if ($end -ge $bytes.Length) { Fail "Unterminated DLL import name in $Path" }
        $name = [Text.Encoding]::ASCII.GetString($bytes, $nameOffset, ($end - $nameOffset))
        if ([string]::IsNullOrWhiteSpace($name) -or $name -notmatch '(?i)\.dll$') { Fail "Invalid PE import name '$name' in $Path" }
        [void]$names.Add($name)
        $cursor += 20
    }
    return @($names | Sort-Object -Unique)
}

function Test-IsWindowsSystemDll([string]$Name) {
    if ($Name -match '^(?i:api-ms-win-|ext-ms-win-|api-ms-onecore-|api-ms-|ext-ms-)') { return $true }
    $systemRoot = $env:SystemRoot
    if ([string]::IsNullOrWhiteSpace($systemRoot)) { return $false }
    foreach ($folder in @('System32','SysWOW64')) {
        if (Test-Path -LiteralPath (Join-Path (Join-Path $systemRoot $folder) $Name) -PathType Leaf) { return $true }
    }
    return $false
}

function Find-RuntimeDependencySource([string]$Name, [string]$RuntimeRoot) {
    $toolchainRoot = Join-Path $script:SourceRoot 'toolchain\latest'
    $localToolsRoot = Join-Path ([Environment]::GetFolderPath([Environment+SpecialFolder]::LocalApplicationData)) 'EsVbBuildTools'
    $searchDirs = @(
        $RuntimeRoot,
        $script:PackageRoot,
        (Join-Path $toolchainRoot 'bin'),
        (Join-Path $toolchainRoot 'deps\bin'),
        (Join-Path $toolchainRoot 'deps'),
        (Join-Path $script:SourceRoot 'psxrecomp\recompiler\build')
    )
    if (-not [string]::IsNullOrWhiteSpace($env:VULKAN_SDK)) { $searchDirs += (Join-Path $env:VULKAN_SDK 'Bin') }
    foreach ($entry in @($env:PATH -split ';')) {
        $candidateDir = ([string]$entry).Trim().Trim([char]34)
        if ($candidateDir) { $searchDirs += $candidateDir }
    }
    $uniqueDirs = @($searchDirs | Where-Object { $_ -and (Test-Path -LiteralPath $_ -PathType Container) } | Select-Object -Unique)
    foreach ($directory in $uniqueDirs) {
        $candidate = Join-Path $directory $Name
        if (Test-Path -LiteralPath $candidate -PathType Leaf) {
            if (Test-Amd64Pe $candidate) { return [IO.Path]::GetFullPath($candidate) }
        }
    }
    $recursiveRoots = @($toolchainRoot,(Join-Path $script:SourceRoot 'psxrecomp\recompiler\build'),$localToolsRoot)
    foreach ($root in $recursiveRoots) {
        if (Test-Path -LiteralPath $root -PathType Container) {
            $found = Get-ChildItem -LiteralPath $root -Filter $Name -File -Recurse -ErrorAction SilentlyContinue
            foreach ($candidate in $found) {
                if (Test-Amd64Pe $candidate.FullName) { return $candidate.FullName }
            }
        }
    }
    return $null
}

function Complete-RuntimeDependencyClosure([string]$RuntimeRoot, [string[]]$InitialNames) {
    $pending = New-Object System.Collections.ArrayList
    foreach ($name in $InitialNames) { if (-not [string]::IsNullOrWhiteSpace([string]$name)) { [void]$pending.Add(([string]$name).Trim()) } }
    $seen = @{}
    $staged = New-Object System.Collections.ArrayList
    foreach ($name in (Get-PeImportedDllNames (Join-Path $RuntimeRoot 'EsVb.exe'))) { [void]$pending.Add($name) }
    while ($pending.Count -gt 0) {
        $name = [string]$pending[0]
        $pending.RemoveAt(0)
        if ([string]::IsNullOrWhiteSpace($name)) { continue }
        $name = [IO.Path]::GetFileName($name)
        if ($name -notmatch '(?i)\.dll$') { Fail "Unsafe PE import name in runtime dependency closure: $name" }
        if ($seen.ContainsKey($name)) { continue }
        $seen[$name] = $true
        if (Test-IsWindowsSystemDll $name) { continue }
        $destination = Join-Path $RuntimeRoot $name
        if (-not (Test-Path -LiteralPath $destination -PathType Leaf)) {
            $source = Find-RuntimeDependencySource $name $RuntimeRoot
            if (-not $source) { Fail "Unresolved non-system runtime import '$name'. The EXE cannot be packaged as a portable product; no installed EXE was replaced." }
            if (-not (Test-Amd64Pe $source)) { Fail "Runtime dependency '$name' is not an AMD64 PE file: $source" }
            Copy-Item -LiteralPath $source -Destination $destination
            Write-Ok "Staged imported runtime dependency: $name"
        } elseif (-not (Test-Amd64Pe $destination)) { Fail "Staged runtime dependency '$name' is not an AMD64 PE file: $destination" }
        [void]$staged.Add($name)
        foreach ($dependency in (Get-PeImportedDllNames $destination)) { [void]$pending.Add($dependency) }
    }
    $result = @($staged | Sort-Object -Unique)
    $manifest = Join-Path $RuntimeRoot 'runtime-dependencies.txt'
    if ($result.Count -gt 0) {
        [IO.File]::WriteAllText($manifest,(($result -join [Environment]::NewLine) + [Environment]::NewLine),[Text.Encoding]::ASCII)
    } else { [IO.File]::WriteAllText($manifest,'',[Text.Encoding]::ASCII) }
    Write-Ok ('Verified PE runtime dependency closure: ' + $(if ($result.Count -gt 0) { $result -join ', ' } else { 'no non-system imported DLLs (static runtime)' }))
    return $result
}
function Disable-PortableVulkanOffer([string]$ConfigPath) {
    if (-not (Test-Path -LiteralPath $ConfigPath -PathType Leaf)) { Fail "Cannot repair portable game config; file is missing: $ConfigPath" }
    $raw = [IO.File]::ReadAllText($ConfigPath)
    $newline = [Environment]::NewLine
    $lines = [regex]::Split($raw, "\r\n|\n|\r")
    if ($lines.Count -gt 0) { $lines[0] = $lines[0].TrimStart([char]0xFEFF) }

    # Merge repeated [video] sections produced by previous helper versions.
    # User settings are preserved; for repeated keys the last value wins.
    $preamble = New-Object System.Collections.ArrayList
    $sections = New-Object System.Collections.ArrayList
    $current = $null
    foreach ($line in $lines) {
        $headerMatch = [regex]::Match($line,'^\s*(?<open>\[{1,2})(?<name>[^\[\]]+)(?<close>\]{1,2})\s*(?:#.*)?
function Ensure-FmvHdLayout {
    $root = Join-Path $script:PackageRoot 'fmv_hd'
    New-Item -ItemType Directory -Force -Path $root | Out-Null
    $ids = @('55409','69209','83009')
    foreach ($id in $ids) { New-Item -ItemType Directory -Force -Path (Join-Path $root $id) | Out-Null }
    $list = Join-Path $root 'liste.txt'
    if (-not (Test-Path -LiteralPath $list -PathType Leaf)) {
        [IO.File]::WriteAllLines($list,$ids,[Text.Encoding]::ASCII)
        Write-Ok 'Created fmv_hd\liste.txt with the three built-in STELLA streams'
    } else {
        $existingIds = @([IO.File]::ReadAllLines($list) | ForEach-Object { ([string]$_).Trim() } | Where-Object { $_ })
        $missingIds = @($ids | Where-Object { $existingIds -notcontains $_ })
        if ($missingIds.Count -gt 0) {
            [IO.File]::AppendAllLines($list,$missingIds,[Text.Encoding]::ASCII)
            Write-Ok "Preserved fmv_hd\liste.txt and appended missing built-in entries: $($missingIds -join ', ')"
        } else { Write-Ok 'Preserved existing fmv_hd\liste.txt with all built-in entries' }
    }
    $readme = Join-Path $root 'README.txt'
    if (-not (Test-Path -LiteralPath $readme -PathType Leaf)) {
        $notes = @('EsVb external FMV directory layout','Keep liste.txt entries as the game LBA / folder names.','Put each replacement video at <LBA>\movie.mp4.','Created folders: 55409, 69209, 83009.','Existing videos and liste.txt are not overwritten by the build helper.')
        [IO.File]::WriteAllLines($readme,$notes,[Text.Encoding]::UTF8)
    }
    foreach ($id in $ids) { if (-not (Test-Path -LiteralPath (Join-Path $root $id) -PathType Container)) { Fail "FMV folder creation failed: $root\$id" } }
    Write-Ok "FMV layout ready: $root\liste.txt + $($ids.Count) subfolders"
}

function Verify-OpenGLRecoveryBuild([string]$BuildRoot) {
    $cache = Join-Path $BuildRoot 'CMakeCache.txt'
    if (-not (Test-Path -LiteralPath $cache -PathType Leaf)) { Fail "Graphics verification cannot find CMake cache: $cache" }
    $disabled = Select-String -LiteralPath $cache -Pattern '^PSX_ENABLE_VULKAN:BOOL=OFF$' | Select-Object -First 1
    if (-not $disabled) { Fail 'CMake cache does not have PSX_ENABLE_VULKAN=OFF; refusing to install this recovery build.' }
    Write-Ok 'OpenGL recovery build verified; Vulkan code path and SDL_WINDOW_VULKAN are disabled.'
}

function Test-PortableExeStartup([string]$Executable, [string]$WorkingDirectory) {
    if (-not (Test-Path -LiteralPath $Executable -PathType Leaf)) {
        Fail "Portable EXE startup test cannot find the executable: $Executable"
    }
    $savedPath = $env:PATH
    Push-Location -LiteralPath $WorkingDirectory
    try {
        # Only the package folder and Windows system directories are visible.
        # This prevents the build toolchain / Vulkan SDK / developer PATH from
        # hiding a missing DLL in the portable package.
        $env:PATH = @(
            $WorkingDirectory,
            (Join-Path $env:SystemRoot 'System32'),
            $env:SystemRoot
        ) -join ';'
        $result = Invoke-NativeCommand -FilePath $Executable -Arguments @('--help','--headless') -Quiet
    }
    finally {
        $env:PATH = $savedPath
        Pop-Location
    }
    $output = [string]::Join([Environment]::NewLine,@($result.Output))
    if ($result.ExitCode -ne 0) {
        Fail "Portable EsVb.exe failed its isolated Windows loader/startup smoke test (exit $($result.ExitCode)). The previous installed EXE has not been replaced. Output: $output"
    }
    foreach ($flag in @('--disc','--renderer','--help')) {
        if (-not $output.Contains($flag)) {
            Fail "Portable EsVb.exe started but --help output is incomplete (missing $flag). Output: $output"
        }
    }
    Write-Ok 'Portable EsVb.exe passed an isolated Windows loader test with no toolchain/SDK PATH entries.'
}

function Install-BuiltProduct([string]$BuildRoot) {
    $builtExe = Join-Path $BuildRoot 'EsVb.exe'
    if (-not (Test-Path -LiteralPath $builtExe -PathType Leaf)) {
        $found = @(Get-ChildItem -LiteralPath $BuildRoot -Filter 'EsVb.exe' -File -Recurse -ErrorAction SilentlyContinue)
        if ($found.Count -ne 1) { Fail "Cannot identify exactly one EsVb.exe under $BuildRoot (found $($found.Count))." }
        $builtExe = $found[0].FullName
    }
    if (-not (Test-Amd64Pe $builtExe)) { Fail "Build output is not a Windows AMD64 PE executable: $builtExe" }
    $bytes = [IO.File]::ReadAllBytes($builtExe)
    $ascii = [Text.Encoding]::ASCII.GetString($bytes).ToLowerInvariant()
    if (-not $ascii.Contains('mfplat.dll') -or -not $ascii.Contains('mfreadwrite.dll')) {
        Fail 'The built executable lacks expected Media Foundation imports MFPlat.dll / MFReadWrite.dll.'
    }
    $builtHash = Get-Sha256 $builtExe
    $tag = Get-Date -Format 'yyyyMMdd-HHmmss-fff'

    # The CMake staging target writes this manifest beside EsVb.exe every time
    # it is requested, even when Ninja reports no compilation/link work.
    $runtimeRoot = Split-Path -Parent $builtExe
    $runtimeManifest = Join-Path $runtimeRoot 'runtime-dependencies.txt'
    if (-not (Test-Path -LiteralPath $runtimeManifest -PathType Leaf)) {
        Fail "Runtime dependency manifest is missing: $runtimeManifest. Refusing to install an EXE whose portable DLL closure was not staged."
    }
    $runtimeDllNames = @(
        Get-Content -LiteralPath $runtimeManifest | ForEach-Object {
            $name = ([string]$_).Trim()
            if (-not [string]::IsNullOrWhiteSpace($name)) { $name }
        }
    )
    $runtimeDllNames = @($runtimeDllNames | Sort-Object -Unique)
    foreach ($name in $runtimeDllNames) {
        if ([IO.Path]::GetFileName($name) -ne $name -or $name -notmatch '(?i)\.dll$') {
            Fail "Unsafe runtime dependency entry in $runtimeManifest: $name"
        }
        $dll = Join-Path $runtimeRoot $name
        if (-not (Test-Path -LiteralPath $dll -PathType Leaf)) {
            Fail "Runtime DLL listed in $runtimeManifest is missing beside the built EXE: $dll"
        }
        if ((Get-Item -LiteralPath $dll).Length -le 0) {
            Fail "Runtime DLL is empty: $dll"
        }
    }
    $runtimeDllNames = @(Complete-RuntimeDependencyClosure -RuntimeRoot $runtimeRoot -InitialNames $runtimeDllNames)

    # Test the exact EXE + DLL set that will be installed in an isolated folder.
    # --help exits before touching saves, Mods, FMV assets or BIOS.
    $smokeRoot = Join-Path $script:PackageRoot ('.esvb-runtime-smoke-' + $tag)
    try {
        New-Item -ItemType Directory -Force -Path $smokeRoot | Out-Null
        $smokeExe = Join-Path $smokeRoot 'EsVb.exe'
        Copy-Item -LiteralPath $builtExe -Destination $smokeExe
        foreach ($name in $runtimeDllNames) {
            Copy-Item -LiteralPath (Join-Path $runtimeRoot $name) -Destination (Join-Path $smokeRoot $name)
        }
        Test-PortableExeStartup $smokeExe $smokeRoot
    }
    finally {
        if (Test-Path -LiteralPath $smokeRoot -PathType Container) {
            Remove-Item -LiteralPath $smokeRoot -Recurse -Force
        }
    }

    $releaseStage = Join-Path $script:SourceRoot ('build-indexless-release-stage-' + $tag)
    if (Test-Path -LiteralPath $releaseStage) { Fail "Release staging directory already exists: $releaseStage" }
    $stageTool = Join-Path $script:SourceRoot 'psxrecomp\tools\release_stage.py'
    Invoke-Python @($stageTool,'stage-execution','--binary',$builtExe) 'Execution-sidecar binding'
    $sidecar = [IO.Path]::ChangeExtension($builtExe,'.execution.json')
    if (-not (Test-Path -LiteralPath $sidecar -PathType Leaf)) { Fail "Build sidecar was not produced: $sidecar" }
    Invoke-Python @($stageTool,'stage-mods','--build-path',$BuildRoot,'--stage',$releaseStage,'--runtime-target','psx-runtime') 'Bundled Mods staging'
    $stagedBundled = Join-Path $releaseStage 'mods\bundled'
    if (-not (Test-Path -LiteralPath $stagedBundled -PathType Container)) { Fail 'Verified bundled Mods directory was not staged.' }

    $packageExe = Join-Path $script:PackageRoot 'EsVb.exe'
    $backupExe = $null
    if (Test-Path -LiteralPath $packageExe -PathType Leaf) {
        # Upgrade path: preserve an existing user build before replacing it.
        $backupExe = Join-Path $script:PackageRoot ("EsVb.exe.backup-$tag")
        Copy-Item -LiteralPath $packageExe -Destination $backupExe
        if ((Get-Sha256 $backupExe) -ne (Get-Sha256 $packageExe)) { Fail 'Old EXE backup verification failed; portable EXE not replaced.' }
        Write-Ok "Existing EsVb.exe backed up as $(Split-Path -Leaf $backupExe)"
    } else {
        # First-install path: the user only needs the original CUE/BIN. The
        # freshly built executable is installed directly into the package.
        Write-Ok 'No previous EsVb.exe found; installing the first generated build.'
    }

    # Back up and normalize the portable config before replacing the EXE.
    foreach ($name in @('EsVb.execution.json','game.toml')) {
        $existing = Join-Path $script:PackageRoot $name
        if (Test-Path -LiteralPath $existing -PathType Leaf) {
            Copy-Item -LiteralPath $existing -Destination (Join-Path $script:PackageRoot ($name + '.backup-' + $tag))
        }
    }
    $packageConfig = Join-Path $script:PackageRoot 'game.toml'
    if (-not (Test-Path -LiteralPath $packageConfig -PathType Leaf)) {
        Copy-Item -LiteralPath (Join-Path $script:SourceRoot 'game.toml') -Destination $packageConfig
    } else {
        Write-Ok 'Preserved user game.toml; duplicate [video] tables will be merged'
    }
    Disable-PortableVulkanOffer $packageConfig

    $modsRoot = Join-Path $script:PackageRoot 'mods'
    New-Item -ItemType Directory -Force -Path $modsRoot | Out-Null
    $bundledDest = Join-Path $modsRoot 'bundled'
    if (Test-Path -LiteralPath $bundledDest -PathType Container) {
        Move-Item -LiteralPath $bundledDest -Destination (Join-Path $script:PackageRoot ('mods-bundled.backup-' + $tag))
    }
    New-Item -ItemType Directory -Force -Path $bundledDest | Out-Null
    Get-ChildItem -LiteralPath $stagedBundled -Force | Copy-Item -Destination $bundledDest -Recurse -Force

    # Install every non-system runtime DLL resolved by CMake. Preserve a
    # differing pre-existing DLL before replacing it, just as we do for EXE.
    foreach ($name in $runtimeDllNames) {
        $sourceDll = Join-Path $runtimeRoot $name
        $destinationDll = Join-Path $script:PackageRoot $name
        $sourceHash = Get-Sha256 $sourceDll
        if (Test-Path -LiteralPath $destinationDll -PathType Leaf) {
            if ((Get-Sha256 $destinationDll) -ne $sourceHash) {
                $dllBackup = Join-Path $script:PackageRoot ($name + '.backup-' + $tag)
                Copy-Item -LiteralPath $destinationDll -Destination $dllBackup
                if ((Get-Sha256 $dllBackup) -ne (Get-Sha256 $destinationDll)) {
                    Fail "Runtime DLL backup verification failed: $destinationDll"
                }
                Write-Ok "Existing $name backed up as $(Split-Path -Leaf $dllBackup)"
                Copy-Item -LiteralPath $sourceDll -Destination $destinationDll -Force
            }
        } else {
            Copy-Item -LiteralPath $sourceDll -Destination $destinationDll
        }
        if ((Get-Sha256 $destinationDll) -ne $sourceHash) {
            Fail "Installed runtime DLL differs from the verified build output: $destinationDll"
        }
    }
    Copy-Item -LiteralPath $runtimeManifest -Destination (Join-Path $script:PackageRoot 'runtime-dependencies.txt') -Force
    Copy-Item -LiteralPath $builtExe -Destination $packageExe -Force
    Copy-Item -LiteralPath $sidecar -Destination (Join-Path $script:PackageRoot 'EsVb.execution.json') -Force
    Ensure-FmvHdLayout
    foreach ($folder in @('assets','bios','overlay_toolchain','licenses')) {
        $from = Join-Path $BuildRoot $folder
        if (Test-Path -LiteralPath $from -PathType Container) {
            $to = Join-Path $script:PackageRoot $folder
            New-Item -ItemType Directory -Force -Path $to | Out-Null
            Get-ChildItem -LiteralPath $from -Force | Copy-Item -Destination $to -Recurse -Force
        }
    }
    if ((Get-Sha256 $packageExe) -ne $builtHash) { Fail 'Installed portable EsVb.exe differs from the verified build output.' }

    @(
        'EsVb Windows x64 fresh generation/build',
        "EsVb branch: $script:Branch",
        "EsVb commit: $script:SourceHead",
        "PSXRecomp pin: $script:ExpectedPsxRecomp",
        "recomp-ui pin: $script:ExpectedRecompUi",
        "rbengine pin: $script:ExpectedRbengine",
        'Generated main game C: dispatcher + 37 shards',
        "Static overlay dispatcher: generated/overlays/overlays_static.c",
        "Executable SHA-256: $builtHash",
        'Graphics backend: OpenGL recovery build (Vulkan disabled pending verified GPU/window tests)',
        "Runtime DLL dependencies: $(if ($runtimeDllNames.Count -gt 0) { $runtimeDllNames -join ', ' } else { 'none (static runtime)' })",
        "Backup executable: $(if ($backupExe) { Split-Path -Leaf $backupExe } else { 'none (first install)' })",
        "CUE used: $(Split-Path -Leaf $script:DiscPath)",
        "Build CUE normalized under source checkout: $(Split-Path -Leaf $script:BuildDiscPath)",
        "Build date UTC: $([DateTime]::UtcNow.ToString('yyyy-MM-ddTHH:mm:ssZ'))"
    ) | Set-Content -LiteralPath (Join-Path $script:PackageRoot 'BUILD_SOURCE_REVISION.txt') -Encoding UTF8
    Write-Ok "Installed EsVb.exe ($builtHash)"
    if ($backupExe) { Write-Ok "Old executable backup: $backupExe" }
    Write-Host 'User saves, FMV media contents, mods/installed, Mods state and original CUE/BIN links remain in place; missing FMV folders are created without overwriting existing files.' -ForegroundColor Yellow
}

try {
    if ([string]::IsNullOrWhiteSpace($PackageRoot)) { $PackageRoot = $PSScriptRoot }
    $script:PackageRoot = [IO.Path]::GetFullPath($PackageRoot.Trim().Trim([char]'"'))
    if (-not (Test-Path -LiteralPath $script:PackageRoot -PathType Container)) { Fail "Portable package folder does not exist: $script:PackageRoot" }
    if ($Mode -eq 'Build') { Ensure-FmvHdLayout }
    $expectedCue = Join-Path $script:PackageRoot 'Epica_Stella_(Japan).cue'
    if ([string]::IsNullOrWhiteSpace($DiscPath)) { $DiscPath = $expectedCue }
    $script:DiscPath = [IO.Path]::GetFullPath($DiscPath.Trim().Trim([char]'"'))
    if ([IO.Path]::GetDirectoryName($script:DiscPath).TrimEnd('\') -ne $script:PackageRoot.TrimEnd('\')) {
        Fail 'The original CUE must be placed directly beside the BAT files. Absolute paths outside the portable folder are not accepted.'
    }

    Write-Host ''
    Write-Host 'EsVb Windows source download / generated-C build helper' -ForegroundColor White
    Write-Host "Mode          : $Mode"
    Write-Host "Portable root : $script:PackageRoot"
    Write-Host 'Paths         : derived from the BAT location; no machine-specific drive paths'
    Write-Host ''

    Get-Python
    Prepare-Source
    Patch-PlayerDiagnosticBounds
    Patch-CompilerWarningNoise
    Ensure-ToolchainAndEmitters

    if ($Mode -eq 'Download') {
        Write-Host ''
        Write-Host 'DOWNLOAD STAGE COMPLETE' -ForegroundColor Green
        Write-Host "Source checkout: $script:SourceRoot"
        Write-Host "Toolchain: $(Join-Path $script:SourceRoot 'toolchain\latest\bin')"
        Write-Host 'Next: run 02_GENERATE_GAME_C_AND_BUILD.bat.' -ForegroundColor Yellow
        exit 0
    }

    Ensure-FmvHdLayout
    New-BuildDiscMirror

    Write-Step 'Generate verified first-pass function seeds from original EXE + SYSTEM.CNF'
    $seedTool = Join-Path $script:SourceRoot 'tools\port\generate_seeds.py'
    Invoke-Python @($seedTool,'--exe',(Join-Path $script:SourceRoot 'inputs\SLPS_014.65'),
        '--cnf',(Join-Path $script:SourceRoot 'inputs\SYSTEM.CNF'),
        '--output',(Join-Path $script:SourceRoot 'seeds\ghidra_funcs.txt')) 'Function seed generation'

    Write-Step 'Generate main game C from the original CUE/BIN'
    $cli = Join-Path $script:SourceRoot 'psxrecomp\psxrecomp_cli.py'
    Write-Ok "PSXRecomp disc argument: $script:BuildDiscPath"
    Invoke-Python @($cli,'generate','--config',(Join-Path $script:SourceRoot 'game.toml'),
        '--project-root',$script:SourceRoot,('--disc=' + $script:BuildDiscPath)) 'Main game C generation'
    Verify-MainGeneratedC
    Generate-OverlayC

    Ensure-TccOverlayArchive
    $graphicsOption = Get-GraphicsCMakeOption

    Write-Step 'Configure/reuse the CMake cache and build full Windows EsVb'
    $buildRoot = Join-Path $script:SourceRoot 'build-indexless-win64'
    if (Test-Path -LiteralPath $buildRoot -PathType Container) {
        $oldVkHeaders = @(Get-ChildItem -LiteralPath $buildRoot -Filter 'vk_shaders_spv.h' -File -Recurse -ErrorAction SilentlyContinue)
        foreach ($oldVkHeader in $oldVkHeaders) {
            Remove-Item -LiteralPath $oldVkHeader.FullName -Force
        }
        if ($oldVkHeaders.Count -gt 0) { Write-Ok 'Removed only the generated SPIR-V header to force shader regeneration; CMake/Ninja cache retained' }
    }
    $cache = Join-Path $buildRoot 'CMakeCache.txt'
    if (Test-Path -LiteralPath $cache -PathType Leaf) {
        $cacheHome = Select-String -LiteralPath $cache -Pattern '^CMAKE_HOME_DIRECTORY:INTERNAL=' | Select-Object -First 1
        if ($cacheHome) {
            $cachedRoot = $cacheHome.Line.Substring('CMAKE_HOME_DIRECTORY:INTERNAL='.Length)
            if ([IO.Path]::GetFullPath($cachedRoot).TrimEnd('\') -ne $script:SourceRoot.TrimEnd('\')) {
                Fail "Existing CMake cache belongs to another source tree ($cachedRoot). It was not deleted or modified."
            }
        }
    }
    Invoke-Python @($cli,'rebuild','--config',(Join-Path $script:SourceRoot 'game.toml'),
        '--project-root',$script:SourceRoot,'--build-dir',$buildRoot,'--target','esvb-stage-runtime-dependencies',
        '--exe-basename','EsVb',('--disc=' + $script:BuildDiscPath),'--no-pgo',
        ('--cmake-extra=' + $graphicsOption)) 'Fresh/full Windows product build'

    Verify-OpenGLRecoveryBuild $buildRoot
    Install-BuiltProduct $buildRoot
    if ($script:BuildDiscRoot -and (Test-Path -LiteralPath $script:BuildDiscRoot -PathType Container)) {
        Remove-Item -LiteralPath $script:BuildDiscRoot -Recurse -Force
        Write-Ok 'Removed temporary local CUE-only staging; original linked BIN files were not copied or modified'
    }
    Write-Host ''
    Write-Host 'GENERATION AND BUILD SUCCESS' -ForegroundColor Green
    Write-Host "Source: $script:SourceRoot"
    Write-Host "Build cache: $buildRoot (created by CMake if it did not exist)"
    Write-Host "Portable game: $script:PackageRoot\EsVb.exe"
    Write-Host ''
}
catch {
    Write-Host ''
    Write-Host "ERROR: $($_.Exception.Message)" -ForegroundColor Red
    Write-Host 'No git reset/clean, Ninja-cache deletion, submodule reset or original CUE/BIN modification was performed.' -ForegroundColor Yellow
    exit 1
})
        if ($headerMatch.Success) {
            if ($current) { [void]$sections.Add($current) }
            $sectionName = $headerMatch.Groups['name'].Value.Trim().Trim('"')
            $isVideo = ($headerMatch.Groups['open'].Value -eq '[' -and $headerMatch.Groups['close'].Value -eq ']' -and $sectionName -ceq 'video')
            $current = [pscustomobject]@{
                Header = $line
                Name = $sectionName
                IsVideo = $isVideo
                Lines = (New-Object System.Collections.ArrayList)
            }
        } elseif ($current) {
            [void]$current.Lines.Add($line)
        } else {
            [void]$preamble.Add($line)
        }
    }
    if ($current) { [void]$sections.Add($current) }

    $videoSections = @($sections | Where-Object { $_.IsVideo })
    $mergedVideoLines = New-Object System.Collections.ArrayList
    $keySlots = @{}
    foreach ($section in $videoSections) {
        foreach ($line in $section.Lines) {
            $match = [regex]::Match([string]$line,'^\s*(?<key>[A-Za-z0-9_-]+)\s*=')
            if ($match.Success) {
                $key = $match.Groups['key'].Value
                $valueLine = if ($key -ceq 'offer_vulkan') { 'offer_vulkan = false' } else { [string]$line }
                if ($keySlots.ContainsKey($key)) {
                    $mergedVideoLines[[int]$keySlots[$key]] = $valueLine
                } else {
                    $keySlots[$key] = $mergedVideoLines.Count
                    [void]$mergedVideoLines.Add($valueLine)
                }
            } else {
                [void]$mergedVideoLines.Add([string]$line)
            }
        }
    }
    if ($keySlots.ContainsKey('offer_vulkan')) {
        $mergedVideoLines[[int]$keySlots['offer_vulkan']] = 'offer_vulkan = false'
    } else {
        [void]$mergedVideoLines.Add('offer_vulkan = false')
    }

    $output = New-Object System.Collections.ArrayList
    foreach ($line in $preamble) { [void]$output.Add([string]$line) }
    $videoWritten = $false
    foreach ($section in $sections) {
        if ($section.IsVideo) {
            if (-not $videoWritten) {
                [void]$output.Add($section.Header)
                foreach ($line in $mergedVideoLines) { [void]$output.Add([string]$line) }
                $videoWritten = $true
            }
            continue
        }
        [void]$output.Add($section.Header)
        foreach ($line in $section.Lines) { [void]$output.Add([string]$line) }
    }
    if (-not $videoWritten) {
        if ($output.Count -gt 0 -and [string]$output[$output.Count - 1] -ne '') { [void]$output.Add('') }
        [void]$output.Add('[video]')
        foreach ($line in $mergedVideoLines) { [void]$output.Add([string]$line) }
    }

    $normalized = [string]::Join($newline, [string[]]$output.ToArray()) + $newline
    [IO.File]::WriteAllText($ConfigPath,$normalized,[Text.UTF8Encoding]::new($false))

    # Use Python 3.11+ tomllib (already required by the helper) to validate the
    # exact package config before the newly built EXE is copied into GAME.
    $tomlCheck = 'import pathlib,sys,tomllib; tomllib.loads(pathlib.Path(sys.argv[1]).read_text(encoding="utf-8-sig")); print("TOML syntax OK")'
    Invoke-Python @('-c',$tomlCheck,$ConfigPath) 'Portable game.toml syntax verification'
    Write-Ok 'Portable game.toml repaired: exactly one [video] table; offer_vulkan=false; TOML parser validation passed.'
}

function Ensure-FmvHdLayout {
    $root = Join-Path $script:PackageRoot 'fmv_hd'
    New-Item -ItemType Directory -Force -Path $root | Out-Null
    $ids = @('55409','69209','83009')
    foreach ($id in $ids) { New-Item -ItemType Directory -Force -Path (Join-Path $root $id) | Out-Null }
    $list = Join-Path $root 'liste.txt'
    if (-not (Test-Path -LiteralPath $list -PathType Leaf)) {
        [IO.File]::WriteAllLines($list,$ids,[Text.Encoding]::ASCII)
        Write-Ok 'Created fmv_hd\liste.txt with the three built-in STELLA streams'
    } else {
        $existingIds = @([IO.File]::ReadAllLines($list) | ForEach-Object { ([string]$_).Trim() } | Where-Object { $_ })
        $missingIds = @($ids | Where-Object { $existingIds -notcontains $_ })
        if ($missingIds.Count -gt 0) {
            [IO.File]::AppendAllLines($list,$missingIds,[Text.Encoding]::ASCII)
            Write-Ok "Preserved fmv_hd\liste.txt and appended missing built-in entries: $($missingIds -join ', ')"
        } else { Write-Ok 'Preserved existing fmv_hd\liste.txt with all built-in entries' }
    }
    $readme = Join-Path $root 'README.txt'
    if (-not (Test-Path -LiteralPath $readme -PathType Leaf)) {
        $notes = @('EsVb external FMV directory layout','Keep liste.txt entries as the game LBA / folder names.','Put each replacement video at <LBA>\movie.mp4.','Created folders: 55409, 69209, 83009.','Existing videos and liste.txt are not overwritten by the build helper.')
        [IO.File]::WriteAllLines($readme,$notes,[Text.Encoding]::UTF8)
    }
    foreach ($id in $ids) { if (-not (Test-Path -LiteralPath (Join-Path $root $id) -PathType Container)) { Fail "FMV folder creation failed: $root\$id" } }
    Write-Ok "FMV layout ready: $root\liste.txt + $($ids.Count) subfolders"
}

function Verify-OpenGLRecoveryBuild([string]$BuildRoot) {
    $cache = Join-Path $BuildRoot 'CMakeCache.txt'
    if (-not (Test-Path -LiteralPath $cache -PathType Leaf)) { Fail "Graphics verification cannot find CMake cache: $cache" }
    $disabled = Select-String -LiteralPath $cache -Pattern '^PSX_ENABLE_VULKAN:BOOL=OFF$' | Select-Object -First 1
    if (-not $disabled) { Fail 'CMake cache does not have PSX_ENABLE_VULKAN=OFF; refusing to install this recovery build.' }
    Write-Ok 'OpenGL recovery build verified; Vulkan code path and SDL_WINDOW_VULKAN are disabled.'
}

function Test-PortableExeStartup([string]$Executable, [string]$WorkingDirectory) {
    if (-not (Test-Path -LiteralPath $Executable -PathType Leaf)) {
        Fail "Portable EXE startup test cannot find the executable: $Executable"
    }
    $savedPath = $env:PATH
    Push-Location -LiteralPath $WorkingDirectory
    try {
        # Only the package folder and Windows system directories are visible.
        # This prevents the build toolchain / Vulkan SDK / developer PATH from
        # hiding a missing DLL in the portable package.
        $env:PATH = @(
            $WorkingDirectory,
            (Join-Path $env:SystemRoot 'System32'),
            $env:SystemRoot
        ) -join ';'
        $result = Invoke-NativeCommand -FilePath $Executable -Arguments @('--help','--headless') -Quiet
    }
    finally {
        $env:PATH = $savedPath
        Pop-Location
    }
    $output = [string]::Join([Environment]::NewLine,@($result.Output))
    if ($result.ExitCode -ne 0) {
        Fail "Portable EsVb.exe failed its isolated Windows loader/startup smoke test (exit $($result.ExitCode)). The previous installed EXE has not been replaced. Output: $output"
    }
    foreach ($flag in @('--disc','--renderer','--help')) {
        if (-not $output.Contains($flag)) {
            Fail "Portable EsVb.exe started but --help output is incomplete (missing $flag). Output: $output"
        }
    }
    Write-Ok 'Portable EsVb.exe passed an isolated Windows loader test with no toolchain/SDK PATH entries.'
}

function Install-BuiltProduct([string]$BuildRoot) {
    $builtExe = Join-Path $BuildRoot 'EsVb.exe'
    if (-not (Test-Path -LiteralPath $builtExe -PathType Leaf)) {
        $found = @(Get-ChildItem -LiteralPath $BuildRoot -Filter 'EsVb.exe' -File -Recurse -ErrorAction SilentlyContinue)
        if ($found.Count -ne 1) { Fail "Cannot identify exactly one EsVb.exe under $BuildRoot (found $($found.Count))." }
        $builtExe = $found[0].FullName
    }
    if (-not (Test-Amd64Pe $builtExe)) { Fail "Build output is not a Windows AMD64 PE executable: $builtExe" }
    $bytes = [IO.File]::ReadAllBytes($builtExe)
    $ascii = [Text.Encoding]::ASCII.GetString($bytes).ToLowerInvariant()
    if (-not $ascii.Contains('mfplat.dll') -or -not $ascii.Contains('mfreadwrite.dll')) {
        Fail 'The built executable lacks expected Media Foundation imports MFPlat.dll / MFReadWrite.dll.'
    }
    $builtHash = Get-Sha256 $builtExe
    $tag = Get-Date -Format 'yyyyMMdd-HHmmss-fff'

    # The CMake staging target writes this manifest beside EsVb.exe every time
    # it is requested, even when Ninja reports no compilation/link work.
    $runtimeRoot = Split-Path -Parent $builtExe
    $runtimeManifest = Join-Path $runtimeRoot 'runtime-dependencies.txt'
    if (-not (Test-Path -LiteralPath $runtimeManifest -PathType Leaf)) {
        Fail "Runtime dependency manifest is missing: $runtimeManifest. Refusing to install an EXE whose portable DLL closure was not staged."
    }
    $runtimeDllNames = @(
        Get-Content -LiteralPath $runtimeManifest | ForEach-Object {
            $name = ([string]$_).Trim()
            if (-not [string]::IsNullOrWhiteSpace($name)) { $name }
        }
    )
    $runtimeDllNames = @($runtimeDllNames | Sort-Object -Unique)
    foreach ($name in $runtimeDllNames) {
        if ([IO.Path]::GetFileName($name) -ne $name -or $name -notmatch '(?i)\.dll$') {
            Fail "Unsafe runtime dependency entry in $runtimeManifest: $name"
        }
        $dll = Join-Path $runtimeRoot $name
        if (-not (Test-Path -LiteralPath $dll -PathType Leaf)) {
            Fail "Runtime DLL listed in $runtimeManifest is missing beside the built EXE: $dll"
        }
        if ((Get-Item -LiteralPath $dll).Length -le 0) {
            Fail "Runtime DLL is empty: $dll"
        }
    }
    $runtimeDllNames = @(Complete-RuntimeDependencyClosure -RuntimeRoot $runtimeRoot -InitialNames $runtimeDllNames)

    # Test the exact EXE + DLL set that will be installed in an isolated folder.
    # --help exits before touching saves, Mods, FMV assets or BIOS.
    $smokeRoot = Join-Path $script:PackageRoot ('.esvb-runtime-smoke-' + $tag)
    try {
        New-Item -ItemType Directory -Force -Path $smokeRoot | Out-Null
        $smokeExe = Join-Path $smokeRoot 'EsVb.exe'
        Copy-Item -LiteralPath $builtExe -Destination $smokeExe
        foreach ($name in $runtimeDllNames) {
            Copy-Item -LiteralPath (Join-Path $runtimeRoot $name) -Destination (Join-Path $smokeRoot $name)
        }
        Test-PortableExeStartup $smokeExe $smokeRoot
    }
    finally {
        if (Test-Path -LiteralPath $smokeRoot -PathType Container) {
            Remove-Item -LiteralPath $smokeRoot -Recurse -Force
        }
    }

    $releaseStage = Join-Path $script:SourceRoot ('build-indexless-release-stage-' + $tag)
    if (Test-Path -LiteralPath $releaseStage) { Fail "Release staging directory already exists: $releaseStage" }
    $stageTool = Join-Path $script:SourceRoot 'psxrecomp\tools\release_stage.py'
    Invoke-Python @($stageTool,'stage-execution','--binary',$builtExe) 'Execution-sidecar binding'
    $sidecar = [IO.Path]::ChangeExtension($builtExe,'.execution.json')
    if (-not (Test-Path -LiteralPath $sidecar -PathType Leaf)) { Fail "Build sidecar was not produced: $sidecar" }
    Invoke-Python @($stageTool,'stage-mods','--build-path',$BuildRoot,'--stage',$releaseStage,'--runtime-target','psx-runtime') 'Bundled Mods staging'
    $stagedBundled = Join-Path $releaseStage 'mods\bundled'
    if (-not (Test-Path -LiteralPath $stagedBundled -PathType Container)) { Fail 'Verified bundled Mods directory was not staged.' }

    $packageExe = Join-Path $script:PackageRoot 'EsVb.exe'
    $backupExe = $null
    if (Test-Path -LiteralPath $packageExe -PathType Leaf) {
        # Upgrade path: preserve an existing user build before replacing it.
        $backupExe = Join-Path $script:PackageRoot ("EsVb.exe.backup-$tag")
        Copy-Item -LiteralPath $packageExe -Destination $backupExe
        if ((Get-Sha256 $backupExe) -ne (Get-Sha256 $packageExe)) { Fail 'Old EXE backup verification failed; portable EXE not replaced.' }
        Write-Ok "Existing EsVb.exe backed up as $(Split-Path -Leaf $backupExe)"
    } else {
        # First-install path: the user only needs the original CUE/BIN. The
        # freshly built executable is installed directly into the package.
        Write-Ok 'No previous EsVb.exe found; installing the first generated build.'
    }

    # Preserve user configuration, saves, FMV media and installed Mods.
    foreach ($name in @('EsVb.execution.json','game.toml')) {
        $existing = Join-Path $script:PackageRoot $name
        if (Test-Path -LiteralPath $existing -PathType Leaf) {
            Copy-Item -LiteralPath $existing -Destination (Join-Path $script:PackageRoot ($name + '.backup-' + $tag))
        }
    }
    $modsRoot = Join-Path $script:PackageRoot 'mods'
    New-Item -ItemType Directory -Force -Path $modsRoot | Out-Null
    $bundledDest = Join-Path $modsRoot 'bundled'
    if (Test-Path -LiteralPath $bundledDest -PathType Container) {
        Move-Item -LiteralPath $bundledDest -Destination (Join-Path $script:PackageRoot ('mods-bundled.backup-' + $tag))
    }
    New-Item -ItemType Directory -Force -Path $bundledDest | Out-Null
    Get-ChildItem -LiteralPath $stagedBundled -Force | Copy-Item -Destination $bundledDest -Recurse -Force

    # Install every non-system runtime DLL resolved by CMake. Preserve a
    # differing pre-existing DLL before replacing it, just as we do for EXE.
    foreach ($name in $runtimeDllNames) {
        $sourceDll = Join-Path $runtimeRoot $name
        $destinationDll = Join-Path $script:PackageRoot $name
        $sourceHash = Get-Sha256 $sourceDll
        if (Test-Path -LiteralPath $destinationDll -PathType Leaf) {
            if ((Get-Sha256 $destinationDll) -ne $sourceHash) {
                $dllBackup = Join-Path $script:PackageRoot ($name + '.backup-' + $tag)
                Copy-Item -LiteralPath $destinationDll -Destination $dllBackup
                if ((Get-Sha256 $dllBackup) -ne (Get-Sha256 $destinationDll)) {
                    Fail "Runtime DLL backup verification failed: $destinationDll"
                }
                Write-Ok "Existing $name backed up as $(Split-Path -Leaf $dllBackup)"
                Copy-Item -LiteralPath $sourceDll -Destination $destinationDll -Force
            }
        } else {
            Copy-Item -LiteralPath $sourceDll -Destination $destinationDll
        }
        if ((Get-Sha256 $destinationDll) -ne $sourceHash) {
            Fail "Installed runtime DLL differs from the verified build output: $destinationDll"
        }
    }
    Copy-Item -LiteralPath $runtimeManifest -Destination (Join-Path $script:PackageRoot 'runtime-dependencies.txt') -Force
    Copy-Item -LiteralPath $builtExe -Destination $packageExe -Force
    Copy-Item -LiteralPath $sidecar -Destination (Join-Path $script:PackageRoot 'EsVb.execution.json') -Force
    $packageConfig = Join-Path $script:PackageRoot 'game.toml'
    if (-not (Test-Path -LiteralPath $packageConfig -PathType Leaf)) {
        Copy-Item -LiteralPath (Join-Path $script:SourceRoot 'game.toml') -Destination $packageConfig
    } else {
        Write-Ok 'Preserved the existing portable game.toml and its user settings'
    }
    Disable-PortableVulkanOffer $packageConfig
    Ensure-FmvHdLayout
    foreach ($folder in @('assets','bios','overlay_toolchain','licenses')) {
        $from = Join-Path $BuildRoot $folder
        if (Test-Path -LiteralPath $from -PathType Container) {
            $to = Join-Path $script:PackageRoot $folder
            New-Item -ItemType Directory -Force -Path $to | Out-Null
            Get-ChildItem -LiteralPath $from -Force | Copy-Item -Destination $to -Recurse -Force
        }
    }
    if ((Get-Sha256 $packageExe) -ne $builtHash) { Fail 'Installed portable EsVb.exe differs from the verified build output.' }

    @(
        'EsVb Windows x64 fresh generation/build',
        "EsVb branch: $script:Branch",
        "EsVb commit: $script:SourceHead",
        "PSXRecomp pin: $script:ExpectedPsxRecomp",
        "recomp-ui pin: $script:ExpectedRecompUi",
        "rbengine pin: $script:ExpectedRbengine",
        'Generated main game C: dispatcher + 37 shards',
        "Static overlay dispatcher: generated/overlays/overlays_static.c",
        "Executable SHA-256: $builtHash",
        'Graphics backend: OpenGL recovery build (Vulkan disabled pending verified GPU/window tests)',
        "Runtime DLL dependencies: $(if ($runtimeDllNames.Count -gt 0) { $runtimeDllNames -join ', ' } else { 'none (static runtime)' })",
        "Backup executable: $(if ($backupExe) { Split-Path -Leaf $backupExe } else { 'none (first install)' })",
        "CUE used: $(Split-Path -Leaf $script:DiscPath)",
        "Build CUE normalized under source checkout: $(Split-Path -Leaf $script:BuildDiscPath)",
        "Build date UTC: $([DateTime]::UtcNow.ToString('yyyy-MM-ddTHH:mm:ssZ'))"
    ) | Set-Content -LiteralPath (Join-Path $script:PackageRoot 'BUILD_SOURCE_REVISION.txt') -Encoding UTF8
    Write-Ok "Installed EsVb.exe ($builtHash)"
    if ($backupExe) { Write-Ok "Old executable backup: $backupExe" }
    Write-Host 'User saves, FMV media contents, mods/installed, Mods state and original CUE/BIN links remain in place; missing FMV folders are created without overwriting existing files.' -ForegroundColor Yellow
}

try {
    if ([string]::IsNullOrWhiteSpace($PackageRoot)) { $PackageRoot = $PSScriptRoot }
    $script:PackageRoot = [IO.Path]::GetFullPath($PackageRoot.Trim().Trim([char]'"'))
    if (-not (Test-Path -LiteralPath $script:PackageRoot -PathType Container)) { Fail "Portable package folder does not exist: $script:PackageRoot" }
    if ($Mode -eq 'Build') { Ensure-FmvHdLayout }
    $expectedCue = Join-Path $script:PackageRoot 'Epica_Stella_(Japan).cue'
    if ([string]::IsNullOrWhiteSpace($DiscPath)) { $DiscPath = $expectedCue }
    $script:DiscPath = [IO.Path]::GetFullPath($DiscPath.Trim().Trim([char]'"'))
    if ([IO.Path]::GetDirectoryName($script:DiscPath).TrimEnd('\') -ne $script:PackageRoot.TrimEnd('\')) {
        Fail 'The original CUE must be placed directly beside the BAT files. Absolute paths outside the portable folder are not accepted.'
    }

    Write-Host ''
    Write-Host 'EsVb Windows source download / generated-C build helper' -ForegroundColor White
    Write-Host "Mode          : $Mode"
    Write-Host "Portable root : $script:PackageRoot"
    Write-Host 'Paths         : derived from the BAT location; no machine-specific drive paths'
    Write-Host ''

    Get-Python
    Prepare-Source
    Patch-PlayerDiagnosticBounds
    Patch-CompilerWarningNoise
    Ensure-ToolchainAndEmitters

    if ($Mode -eq 'Download') {
        Write-Host ''
        Write-Host 'DOWNLOAD STAGE COMPLETE' -ForegroundColor Green
        Write-Host "Source checkout: $script:SourceRoot"
        Write-Host "Toolchain: $(Join-Path $script:SourceRoot 'toolchain\latest\bin')"
        Write-Host 'Next: run 02_GENERATE_GAME_C_AND_BUILD.bat.' -ForegroundColor Yellow
        exit 0
    }

    Ensure-FmvHdLayout
    New-BuildDiscMirror

    Write-Step 'Generate verified first-pass function seeds from original EXE + SYSTEM.CNF'
    $seedTool = Join-Path $script:SourceRoot 'tools\port\generate_seeds.py'
    Invoke-Python @($seedTool,'--exe',(Join-Path $script:SourceRoot 'inputs\SLPS_014.65'),
        '--cnf',(Join-Path $script:SourceRoot 'inputs\SYSTEM.CNF'),
        '--output',(Join-Path $script:SourceRoot 'seeds\ghidra_funcs.txt')) 'Function seed generation'

    Write-Step 'Generate main game C from the original CUE/BIN'
    $cli = Join-Path $script:SourceRoot 'psxrecomp\psxrecomp_cli.py'
    Write-Ok "PSXRecomp disc argument: $script:BuildDiscPath"
    Invoke-Python @($cli,'generate','--config',(Join-Path $script:SourceRoot 'game.toml'),
        '--project-root',$script:SourceRoot,('--disc=' + $script:BuildDiscPath)) 'Main game C generation'
    Verify-MainGeneratedC
    Generate-OverlayC

    Ensure-TccOverlayArchive
    $graphicsOption = Get-GraphicsCMakeOption

    Write-Step 'Configure/reuse the CMake cache and build full Windows EsVb'
    $buildRoot = Join-Path $script:SourceRoot 'build-indexless-win64'
    if (Test-Path -LiteralPath $buildRoot -PathType Container) {
        $oldVkHeaders = @(Get-ChildItem -LiteralPath $buildRoot -Filter 'vk_shaders_spv.h' -File -Recurse -ErrorAction SilentlyContinue)
        foreach ($oldVkHeader in $oldVkHeaders) {
            Remove-Item -LiteralPath $oldVkHeader.FullName -Force
        }
        if ($oldVkHeaders.Count -gt 0) { Write-Ok 'Removed only the generated SPIR-V header to force shader regeneration; CMake/Ninja cache retained' }
    }
    $cache = Join-Path $buildRoot 'CMakeCache.txt'
    if (Test-Path -LiteralPath $cache -PathType Leaf) {
        $cacheHome = Select-String -LiteralPath $cache -Pattern '^CMAKE_HOME_DIRECTORY:INTERNAL=' | Select-Object -First 1
        if ($cacheHome) {
            $cachedRoot = $cacheHome.Line.Substring('CMAKE_HOME_DIRECTORY:INTERNAL='.Length)
            if ([IO.Path]::GetFullPath($cachedRoot).TrimEnd('\') -ne $script:SourceRoot.TrimEnd('\')) {
                Fail "Existing CMake cache belongs to another source tree ($cachedRoot). It was not deleted or modified."
            }
        }
    }
    Invoke-Python @($cli,'rebuild','--config',(Join-Path $script:SourceRoot 'game.toml'),
        '--project-root',$script:SourceRoot,'--build-dir',$buildRoot,'--target','esvb-stage-runtime-dependencies',
        '--exe-basename','EsVb',('--disc=' + $script:BuildDiscPath),'--no-pgo',
        ('--cmake-extra=' + $graphicsOption)) 'Fresh/full Windows product build'

    Verify-OpenGLRecoveryBuild $buildRoot
    Install-BuiltProduct $buildRoot
    if ($script:BuildDiscRoot -and (Test-Path -LiteralPath $script:BuildDiscRoot -PathType Container)) {
        Remove-Item -LiteralPath $script:BuildDiscRoot -Recurse -Force
        Write-Ok 'Removed temporary local CUE-only staging; original linked BIN files were not copied or modified'
    }
    Write-Host ''
    Write-Host 'GENERATION AND BUILD SUCCESS' -ForegroundColor Green
    Write-Host "Source: $script:SourceRoot"
    Write-Host "Build cache: $buildRoot (created by CMake if it did not exist)"
    Write-Host "Portable game: $script:PackageRoot\EsVb.exe"
    Write-Host ''
}
catch {
    Write-Host ''
    Write-Host "ERROR: $($_.Exception.Message)" -ForegroundColor Red
    Write-Host 'No git reset/clean, Ninja-cache deletion, submodule reset or original CUE/BIN modification was performed.' -ForegroundColor Yellow
    exit 1
}