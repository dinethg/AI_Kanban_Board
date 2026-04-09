param()

$existing = docker ps -aq -f name=pm-app
if ($existing) {
    docker stop pm-app -t 0 | Out-Null
    docker rm -f pm-app | Out-Null
}
Write-Host "Container pm-app has been stopped and removed."
