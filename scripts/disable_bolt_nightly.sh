#!/usr/bin/env bash
set -euo pipefail

LABEL="com.exvius-offline.bolt-nightly"
PLIST_PATH="${HOME}/Library/LaunchAgents/${LABEL}.plist"
DOMAIN="gui/$(id -u)"

if [[ ! -f "${PLIST_PATH}" ]]; then
    echo "Warning: plist not found at ${PLIST_PATH}" >&2
fi

echo "Disabling ${DOMAIN}/${LABEL}..."
launchctl disable "${DOMAIN}/${LABEL}"

if launchctl list "${LABEL}" >/dev/null 2>&1; then
    echo "Unloading ${LABEL} from ${DOMAIN}..."
    launchctl bootout "${DOMAIN}/${LABEL}"
else
    echo "${LABEL} is not currently loaded."
fi

echo "Done. Current disabled state:"
launchctl print-disabled "${DOMAIN}" | grep "${LABEL}" || true
