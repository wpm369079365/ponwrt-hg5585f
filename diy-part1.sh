#!/usr/bin/env bash
# Runs inside the freshly cloned upstream source tree, AFTER feeds update/install.
# Job: keep the upstream HG5585F custom integration (extra packages + PON patches).
# The upstream build workflow calls scripts/customize.sh at this stage.
set -euo pipefail

echo "=== DIY-P1: apply upstream ponwrt customization ==="
if [ -f ./scripts/customize.sh ]; then
    chmod +x ./scripts/customize.sh
    bash ./scripts/customize.sh
else
    echo "WARNING: scripts/customize.sh not found in upstream source"
fi

echo "=== DIY-P1 done ==="
