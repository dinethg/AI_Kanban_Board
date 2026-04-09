This folder contains start and stop scripts for Mac, PC, and Linux.

- `start-mac.sh` / `start-linux.sh`: build the Docker image (`pm-app`), remove any existing container, and run the new container on port 8000.
- `stop-mac.sh` / `stop-linux.sh`: stop and remove the `pm-app` container.
- `start-windows.ps1` / `stop-windows.ps1`: equivalent PowerShell helpers for Windows users.