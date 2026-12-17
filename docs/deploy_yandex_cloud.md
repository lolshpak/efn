# Deploying the service on a Yandex Cloud VM (Lab 06)

Commands run in **Git Bash** on your computer unless it says "on the VM". Replace `<user>` and `<ip>` with the VM username and public IP you record in step 2.

## 0. Check the cost first
Open **Billing** in Yandex Cloud. Note the grant amount (if any), its expiry date, and whether the account already uses paid consumption. If there is no grant and you don't accept the cost, do not create the VM: the service already runs locally (see README).

## 1. SSH key
```
test -f ~/.ssh/id_ed25519.pub && echo "public key found"
```
If it says nothing, create one (press Enter for the default file; if it asks to overwrite, answer `n`):
```
ssh-keygen -t ed25519 -C "efn-cloud"
cat ~/.ssh/id_ed25519.pub
```
Copy the single line that starts with `ssh-ed25519`. This is the **public** key. Never share `id_ed25519` (no `.pub`).

## 2. Create the VM (Compute Cloud -> Create virtual machine)
- Image: Ubuntu 24.04 LTS
- Boot disk: network SSD, 20 GB (10 GB minimum)
- Custom configuration: 2 vCPU, 4 GB RAM (do not pick more)
- Public IPv4 address: automatic
- Access: choose a username (for example `ubuntu`) and paste the public key line
Write down `<user>` and the public IP `<ip>`.

## 3. Open port 8000
The service listens on port 8000. In the VM's network settings or in **Virtual Private Cloud -> Security groups**, make sure the VM's security group has an **inbound** rule: protocol TCP, port 8000, source `0.0.0.0/0` (or your own IP with `/32`), and that port 22 (SSH) is allowed. This is the most common reason `/docs` does not open.

## 4. Connect
```
ssh <user>@<ip>
```
Accept the fingerprint only if the IP is your VM's.

## 5. Copy the project and start the service
In a **second** Git Bash window on your computer, in the folder that *contains* `efn`:
```
tar czf efn.tgz --exclude=efn/.venv --exclude=__pycache__ efn
scp efn.tgz <user>@<ip>:~/
```
Back in the SSH window (on the VM):
```
tar xzf efn.tgz
cd efn
bash deploy/setup_vm.sh
```
This installs Tesseract and the Python packages, runs the 7 tests, and starts the service in the background (it keeps running after you close SSH). It takes a few minutes. The last lines show the `/health` response.

## 6. Test from your own computer
Open `http://<ip>:8000/health` and `http://<ip>:8000/docs` in a browser (plain HTTP: upload only non-sensitive test images). Then, from the `efn` folder on your computer:
```
bash deploy/smoke_test.sh http://<ip>:8000
```
Expected: `req-vm-001` -> HTTP 200 with a prediction; `req-vm-002` (text file) -> HTTP 400 `reject_input`; `req-vm-003` (blurry) -> HTTP 200 `route_for_review`.

## 7. Bring the evidence back
```
scp <user>@<ip>:~/efn/reports/service_predictions.jsonl reports/service_predictions_vm.jsonl
```
It has one record per request with the checks, the action and `prediction_called`. Commit it. Then update the README lines "not deployed on a cloud VM" and slide 7, and write the VM's date and spec in `README.md`.

## 8. Stop it
On the VM: `sudo systemctl stop efn`. Then **stop or delete the VM in the console** if nobody will use it, so it stops costing money. Do not commit keys, `.env` or credentials.

## If something fails
| Symptom | Check |
| --- | --- |
| `ssh` times out | the VM is running, `<ip>` is right, port 22 is allowed |
| `Permission denied (publickey)` | `<user>` matches the VM, and you pasted the `.pub` line |
| `/health` does not open | port 8000 inbound rule (step 3); `sudo systemctl status efn` on the VM |
| setup dies during pip install | VM has 4 GB RAM and free disk (`df -h`) |
| service errors on a photo | `sudo journalctl -u efn -n 30` on the VM |
