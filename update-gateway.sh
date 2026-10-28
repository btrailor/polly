#!/bin/bash
# Fully detached update script
# Uses disown to orphan this process from the gateway's process tree

LOG="/Users/brettgershon/.openclaw/workspace/main/update-gateway.log"

{
echo "=== Gateway Update Started: $(date) ==="
echo ""

# 1. Switch to compatible Node
echo "--- Step 1: Switching to Node v24.19.0 ---"
source ~/.nvm/nvm.sh
nvm use 24.19.0
echo "Node: $(node --version)"
echo "npm: $(npm --version)"
echo ""

# 2. Stop the gateway service
echo "--- Step 2: Stopping gateway service ---"
launchctl bootout gui/$(id -u) ~/Library/LaunchAgents/ai.openclaw.gateway.plist 2>&1
echo "bootout exit: $?"
sleep 3
if launchctl print gui/$(id -u)/ai.openclaw.gateway 2>&1 | grep -q "state = running"; then
    echo "WARNING: Gateway service still running, trying kill..."
    kill $(launchctl print gui/$(id -u)/ai.openclaw.gateway 2>&1 | grep -o 'pid = [0-9]*' | head -1 | awk '{print $3}') 2>/dev/null
    sleep 2
else
    echo "Gateway service stopped successfully"
fi
echo ""

# 3. Run the update
echo "--- Step 3: Running openclaw update --tag 2026.9.4 ---"
openclaw update --tag 2026.9.4 --yes 2>&1
UPDATE_EXIT=$?
echo "Update exit code: $UPDATE_EXIT"
echo ""

# 4. Run doctor --fix
echo "--- Step 4: Running openclaw doctor --fix ---"
openclaw doctor --fix 2>&1
DOCTOR_EXIT=$?
echo "Doctor exit code: $DOCTOR_EXIT"
echo ""

# 5. Restart the gateway service
echo "--- Step 5: Restarting gateway service ---"
launchctl bootstrap gui/$(id -u) ~/Library/LaunchAgents/ai.openclaw.gateway.plist 2>&1
echo "bootstrap exit: $?"
sleep 5
echo ""

# 6. Verify
echo "--- Step 6: Verifying ---"
openclaw status 2>&1
echo ""
echo "=== Update Complete: $(date) ==="
echo "Update exit: $UPDATE_EXIT | Doctor exit: $DOCTOR_EXIT"
} >> "$LOG" 2>&1