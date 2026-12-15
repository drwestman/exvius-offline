#!/usr/bin/env bash
set -euo pipefail

LABEL="com.exvius-offline.bolt-copilot-nightly"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SOURCE_PLIST="${SCRIPT_DIR}/launchd/${LABEL}.plist"
PLIST_PATH="${HOME}/Library/LaunchAgents/${LABEL}.plist"
DOMAIN="gui/$(id -u)"

if [[ ! -f "${SOURCE_PLIST}" ]]; then
    echo "Error: tracked plist not found at ${SOURCE_PLIST}" >&2
    exit 1
fi

plutil -lint "${SOURCE_PLIST}" >/dev/null

mkdir -p "${HOME}/Library/LaunchAgents"
install -m 600 "${SOURCE_PLIST}" "${PLIST_PATH}"

if launchctl list "${LABEL}" >/dev/null 2>&1; then
    echo "Unloading ${LABEL} from ${DOMAIN}..."
    launchctl bootout "${DOMAIN}/${LABEL}"
fi

if launchctl print-disabled "${DOMAIN}" 2>/dev/null | grep -q "\"${LABEL}\" => disabled"; then
    echo "Installed plist to ${PLIST_PATH}; ${LABEL} is currently disabled — run ./scripts/manage_nightly_jobs.sh to enable."
    exit 0
fi

echo "Loading ${LABEL} into ${DOMAIN}..."
launchctl bootstrap "${DOMAIN}" "${PLIST_PATH}"

echo "Done. ${LABEL} reloaded."
