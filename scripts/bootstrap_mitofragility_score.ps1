Param(
    [string]$RepoUrl = 'https://github.com/NathanFiorellino/MitoFragilityScore.git',
    [string]$Branch = 'main',
    [string]$RefInfoPath = ''
)

$RepoRoot = Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path)
$MitoDir = Join-Path $RepoRoot 'MitoFragilityScore'

Write-Host "Root: $RepoRoot"
Write-Host "Target: $MitoDir"

if (-Not (Test-Path $MitoDir)) {
    Write-Host "Cloning MitoFragilityScore from $RepoUrl (branch $Branch)..."
    git clone --branch $Branch $RepoUrl $MitoDir
} elseif (-Not (Test-Path (Join-Path $MitoDir '.git'))) {
    Write-Error "Directory exists but is not a git repository: $MitoDir"
    exit 1
} else {
    Write-Host "MitoFragilityScore already exists. Verifying repository status..."
    Push-Location $MitoDir
    git remote -v | Select-Object -First 1
    git rev-parse --abbrev-ref HEAD
    Pop-Location
}

if ($RefInfoPath) {
    if (-Not (Test-Path $RefInfoPath)) {
        Write-Error "Reference file not found: $RefInfoPath"
        exit 1
    }
    $Target = Join-Path $MitoDir 'Sequences\reference_sequence_information.json'
    Copy-Item -Path $RefInfoPath -Destination $Target -Force
    Write-Host "Copied reference sequence information to $Target"
}

Write-Host "Bootstrap complete."
Write-Host "Run sbatch scripts/orchestrate_pipeline.slurm after verifying inputs."
