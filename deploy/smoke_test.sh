#!/usr/bin/env bash
# Sends the Lab 06 demonstration requests to a running service.
# Usage (from the repository root, on ANY computer):  bash deploy/smoke_test.sh http://<public-ip>:8000
set -u
BASE="${1:?Usage: bash deploy/smoke_test.sh http://<public-ip>:8000}"
echo "health:"; curl -s --max-time 10 "$BASE/health"; echo
send() {  # $1=file  $2=request id  $3=what we expect
  code=$(curl -s -o /tmp/smoke_out.json -w "%{http_code}" --max-time 60 -F "file=@$1" -F "request_id=$2" "$BASE/predict")
  echo "$2  $1  -> HTTP $code   (expected: $3)"
  head -c 300 /tmp/smoke_out.json; echo; echo
}
send samples/good_date.jpg    req-vm-001 "200, prediction_called true"
send samples/not_an_image.txt req-vm-002 "400, reject_input, prediction_called false"
send samples/blurry_date.jpg  req-vm-003 "200, route_for_review, prediction_called false"
