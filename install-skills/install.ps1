# Installs 4 Claude Code skills into %USERPROFILE%\.claude\skills (Windows).
# Run in PowerShell:  powershell -ExecutionPolicy Bypass -File install.ps1
# Safe to run again: it updates folders that already exist.
$Skills = Join-Path $env:USERPROFILE ".claude\skills"
New-Item -ItemType Directory -Force -Path $Skills | Out-Null
function Has($c) { [bool](Get-Command $c -ErrorAction SilentlyContinue) }

if (-not (Has git)) { Write-Host "Git is missing. Run: winget install Git.Git  then open a new PowerShell and run this again."; exit 1 }

$repos = @(
  @("bangtutorial/bang-motion","bang-motion"),
  @("Alisa0808/vox-director","vox-director"),
  @("alchaincyf/huashu-art-motion","huashu-art-motion"),
  @("cloveric/claude-drawing-skill","claude-drawing")
)
foreach ($r in $repos) {
  $dir = Join-Path $Skills $r[1]
  if (Test-Path (Join-Path $dir ".git")) { Write-Host "Updating $($r[1])"; git -C $dir pull -q --ff-only }
  else { Write-Host "Installing $($r[1])"; git clone -q --depth 1 "https://github.com/$($r[0]).git" $dir }
}

Write-Host "`nPython packages (Claude Drawing, Vox Director captions)"
if (Has python) { python -m pip install --user -q -r (Join-Path $Skills "claude-drawing\requirements.txt") }
else { Write-Host "  Python missing - run: winget install Python.Python.3.12  then: python -m pip install numpy pillow" }

Write-Host "`nffmpeg (video export for Bang Motion, Vox Director, Huashu)"
if (Has ffmpeg) { Write-Host "  ok" } else { Write-Host "  missing - run: winget install Gyan.FFmpeg" }

Write-Host "`nuv + Chromium (Huashu Art Motion renderer)"
if (Has uv) { uv run --with playwright playwright install chromium }
else { Write-Host "  uv missing - run: winget install astral-sh.uv  then run this script again" }

Write-Host "`nDone. Skills are in $Skills"
Write-Host "Vox Director also needs an Atlas Cloud API key:  setx ATLASCLOUD_API_KEY ""sk-..."""
Write-Host "Restart your Claude office / Claude Code so it loads the new skills."
