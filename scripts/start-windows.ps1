param()

$scriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$repoRoot = Resolve-Path "$scriptDir\\.."
Set-Location $repoRoot

docker build -t pm-app .
$existing = docker ps -aq -f name=pm-app
if ($existing) {
    docker rm -f pm-app | Out-Null
}
docker run -d --name pm-app -p 8000:8000 --env-file "$repoRoot\\.env" pm-app | Out-Null
Write-Host "Container pm-app is running on http://localhost:8000"
