#!/usr/bin/env bash
# One-shot setup on a fresh Ubuntu 24.04 VM. Run from the repository root:  bash deploy/setup_vm.sh
# Set SKIP_SERVICE=1 to skip installing the systemd service (used for testing).
set -euo pipefail
SUDO=""; [ "$(id -u)" -ne 0 ] && SUDO="sudo"

$SUDO apt-get update -y
$SUDO apt-get install -y python3-venv tesseract-ocr
tesseract --version | head -1

python3 -m venv .venv
. .venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt
python3 -m unittest tests/test_app.py tests/test_input_validation.py

if [ "${SKIP_SERVICE:-0}" = "1" ]; then
  echo "Setup done (service not installed). Start by hand:"
  echo "  .venv/bin/python -m uvicorn src.app:app --host 0.0.0.0 --port 8000"
  exit 0
fi

# Keep the service running after you close SSH and after a VM reboot.
UNIT=/etc/systemd/system/efn.service
$SUDO tee "$UNIT" >/dev/null <<UNITEOF
[Unit]
Description=Expiry date checker API
After=network.target

[Service]
User=$(id -un)
WorkingDirectory=$(pwd)
ExecStart=$(pwd)/.venv/bin/python -m uvicorn src.app:app --host 0.0.0.0 --port 8000
Restart=on-failure

[Install]
WantedBy=multi-user.target
UNITEOF
$SUDO systemctl daemon-reload
$SUDO systemctl enable --now efn.service
sleep 3
curl -s localhost:8000/health && echo
echo "Service is running. Logs: sudo journalctl -u efn -n 30   Stop: sudo systemctl stop efn"
