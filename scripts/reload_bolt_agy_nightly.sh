#!/usr/bin/env bash
set -euo pipefail

LABEL="com.exvius-offline.bolt-agy-nightly"
PLIST_PATH="${HOME}/Library/LaunchAgents/${LABEL}.plist"
DOMAIN="gui/$(id -u)"

if [[ ! -f "${PLIST_PATH}" ]]; then
    echo "Error: plist not found at ${PLIST_PATH}" >&2
    exit 1
fi

plutil -lint "${PLIST_PATH}" >/dev/null

if launchctl list "${LABEL}" >/dev/null 2>&1; then
    echo "Unloading ${LABEL} from ${DOMAIN}..."
    launchctl bootout "${DOMAIN}/${LABEL}"
fi

echo "Loading ${LABEL} into ${DOMAIN}..."
launchctl bootstrap "${DOMAIN}" "${PLIST_PATH}"

echo "Done. ${LABEL} reloaded."
