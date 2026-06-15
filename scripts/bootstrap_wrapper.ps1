Param(
    [string]$DataRepoUrl = 'https://github.com/olegpecheneg/study',
    [string]$DataBranch = 'refactoring/dataprep-modularization',
    [string]$MitoRepoUrl = 'https://github.com/NathanFiorellino/MitoFragilityScore.git',
    [string]$MitoBranch = 'main'
)

$RepoRoot = Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path)
Set-Location $RepoRoot

if (-Not (Test-Path '.git')) {
    Write-Host 'Initializing root wrapper git repository...'
    git init | Out-Null
}

$gitmodules = @"
[submodule "DataPreparing"]
	path = DataPreparing
	url = $DataRepoUrl
	branch = $DataBranch

[submodule "MitoFragilityScore"]
	path = MitoFragilityScore
	url = $MitoRepoUrl
	branch = $MitoBranch
"@

Set-Content -Path '.gitmodules' -Value $gitmodules

if (-Not (Test-Path 'DataPreparing')) {
    Write-Host 'Cloning DataPreparing submodule...'
    git submodule add -b $DataBranch $DataRepoUrl DataPreparing
} else {
    if (Test-Path 'DataPreparing\.git' -PathType Any) {
            Write-Host 'Using existing DataPreparing repository.'
        git submodule init DataPreparing | Out-Null
        git add DataPreparing | Out-Null
    } else {
        Write-Error 'Existing DataPreparing path is not a git repository.'
        exit 1
    }
}

if (-Not (Test-Path 'MitoFragilityScore')) {
    Write-Host 'Cloning MitoFragilityScore submodule...'
    git submodule add -b $MitoBranch $MitoRepoUrl MitoFragilityScore
} else {
    if (Test-Path 'MitoFragilityScore\.git' -PathType Any) {
            Write-Host 'Using existing MitoFragilityScore repository.'
        git submodule init MitoFragilityScore | Out-Null
        git add MitoFragilityScore | Out-Null
    } else {
        Write-Error 'Existing MitoFragilityScore path is not a git repository.'
        exit 1
    }
}

git submodule update --init --recursive | Out-Null

$hasHead = (git rev-parse --verify HEAD 2>$null)
if (-Not $hasHead) {
    Write-Host 'Creating initial wrapper commit...'
    git add .gitmodules | Out-Null
    git commit -m 'Initialize root wrapper repository with DataPreparing and MitoFragilityScore submodules' | Out-Null
} else {
    Write-Host 'Root wrapper repository already initialized. Submodule state updated.'
}

Write-Host '`nWrapper repository is initialized.'
Write-Host 'Run `git submodule status` to verify submodule state.'
Write-Host 'Then run `sbatch scripts/orchestrate_pipeline.slurm` to execute the pipeline.'
