#!/usr/bin/env bash
set -euo pipefail

LABEL="com.exvius-offline.bolt-nightly"
PLIST_PATH="${HOME}/Library/LaunchAgents/${LABEL}.plist"
DOMAIN="gui/$(id -u)"

if [[ ! -f "${PLIST_PATH}" ]]; then
    echo "Error: plist not found at ${PLIST_PATH}" >&2
    exit 1
fi

echo "Enabling ${DOMAIN}/${LABEL}..."
launchctl enable "${DOMAIN}/${LABEL}"

if launchctl list "${LABEL}" >/dev/null 2>&1; then
    echo "${LABEL} is already loaded."
else
    echo "Loading ${LABEL} into ${DOMAIN}..."
    launchctl bootstrap "${DOMAIN}" "${PLIST_PATH}"
fi

echo "Done. Current disabled state:"
launchctl print-disabled "${DOMAIN}" | grep "${LABEL}" || true
