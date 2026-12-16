#!/usr/bin/env bash
set -euo pipefail

export PATH="${PATH:-/opt/homebrew/bin:/Users/david/.local/bin:/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin}"
case ":${PATH}:" in
    *":/Users/david/.local/bin:"*) ;;
    *) export PATH="${PATH}:/opt/homebrew/bin:/Users/david/.local/bin:/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin" ;;
esac

COPILOT_BIN="${COPILOT_BIN:-/Users/david/.local/bin/copilot}"
COPILOT_MODEL="${COPILOT_MODEL:-fusion}"
HARD_TIMEOUT_SECONDS="${HARD_TIMEOUT_SECONDS:-3000}"
GRACE_SECONDS="${GRACE_SECONDS:-30}"
TMPDIR_BASE="${TMPDIR_BASE:-/tmp}"

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"
HELPER_PYTHON="${BOLT_LOG_ROTATOR_PYTHON:-${REPO_ROOT}/.venv-ios/bin/python}"
if [[ ! -x "${HELPER_PYTHON}" ]]; then
    HELPER_PYTHON="python3"
fi

RESOLVED_PERSONA="custom"
PROMPT_PATH=""
if [[ -n "${NIGHTLY_PROMPT_FILE:-}" ]]; then
    PROMPT_PATH="${NIGHTLY_PROMPT_FILE}"
    if [[ -n "${NIGHTLY_PERSONA:-}" ]]; then
        RESOLVED_PERSONA="${NIGHTLY_PERSONA}"
    else
        case "$(basename "${PROMPT_PATH}")" in
            *scout*) RESOLVED_PERSONA="scout" ;;
            *bolt*) RESOLVED_PERSONA="bolt" ;;
            *) RESOLVED_PERSONA="custom" ;;
        esac
    fi
elif [[ -n "${NIGHTLY_PERSONA:-}" ]]; then
    case "${NIGHTLY_PERSONA}" in
        bolt|scout)
            RESOLVED_PERSONA="${NIGHTLY_PERSONA}"
            PROMPT_PATH="${REPO_ROOT}/docs/${RESOLVED_PERSONA}-prompt.md"
            ;;
        *)
            printf '[bolt-copilot-nightly] error: invalid NIGHTLY_PERSONA: %s\n' "${NIGHTLY_PERSONA}" >&2
            exit 1
            ;;
    esac
elif [[ "${NIGHTLY_PROMPT_MODE:-}" == "alternate" ]]; then
    RESOLVED_PERSONA="$(
        TZ="${TZ:-America/New_York}" "${HELPER_PYTHON}" -B -c '
from datetime import date, datetime
from zoneinfo import ZoneInfo
import os
d_str = os.environ.get("NIGHTLY_DATE", "").strip()
d = date.fromisoformat(d_str) if d_str else datetime.now(ZoneInfo(os.environ.get("TZ") or "America/New_York")).date()
print("bolt" if d.toordinal() % 2 == 0 else "scout")
'
    )"
    PROMPT_PATH="${REPO_ROOT}/docs/${RESOLVED_PERSONA}-prompt.md"
fi

if [[ -n "${PROMPT_PATH}" ]]; then
    if [[ ! -f "${PROMPT_PATH}" || ! -s "${PROMPT_PATH}" ]]; then
        printf '[bolt-copilot-nightly] error: prompt file missing or empty: %s\n' "${PROMPT_PATH}" >&2
        exit 1
    fi
    PROMPT="$(cat "${PROMPT_PATH}")"
else
    PROMPT="$(cat)"
fi

RUN_TMPDIR="$(mktemp -d "${TMPDIR_BASE%/}/bolt-copilot-XXXXXX")"
chmod 700 "${RUN_TMPDIR}"
export TMPDIR="${RUN_TMPDIR}"

WATCHDOG_FIRED_FILE="${RUN_TMPDIR}/.watchdog_fired"
WATCHDOG_PID=""
GRACE_PID=""
COPILOT_PID=""
SIGNAL_CAUGHT=""

terminate_tree() {
    local sig="$1"
    local pid="$2"
    kill "-${sig}" -- "-${pid}" 2>/dev/null || kill "-${sig}" "${pid}" 2>/dev/null || true
}

stop_helper_group() {
    local pid="$1"
    if [[ -n "${pid}" ]]; then
        terminate_tree TERM "${pid}"
        terminate_tree KILL "${pid}"
        wait "${pid}" 2>/dev/null || true
    fi
}

cleanup() {
    stop_helper_group "${WATCHDOG_PID}"
    WATCHDOG_PID=""
    stop_helper_group "${GRACE_PID}"
    GRACE_PID=""
    if [[ -n "${RUN_TMPDIR}" && -d "${RUN_TMPDIR}" ]]; then
        rm -rf "${RUN_TMPDIR}"
    fi
}

on_signal() {
    local sig="$1"
    SIGNAL_CAUGHT="${sig}"
    if [[ -n "${COPILOT_PID}" ]] && kill -0 "${COPILOT_PID}" 2>/dev/null; then
        printf '[bolt-copilot-nightly] %s received %s; forwarding to copilot (pid %s)\n' \
            "$(date -u '+%Y-%m-%dT%H:%M:%SZ')" "${sig}" "${COPILOT_PID}" >&2
        terminate_tree "${sig}" "${COPILOT_PID}"
        if [[ "${GRACE_SECONDS}" != "0" && -z "${GRACE_PID}" ]]; then
            set -m
            (
                sleep "${GRACE_SECONDS}" >/dev/null 2>&1 || exit 0
                if kill -0 "${COPILOT_PID}" 2>/dev/null; then
                    printf '[bolt-copilot-nightly] %s copilot (pid %s) still alive after %ss grace; sending SIGKILL\n' \
                        "$(date -u '+%Y-%m-%dT%H:%M:%SZ')" "${COPILOT_PID}" "${GRACE_SECONDS}" >&2
                    terminate_tree KILL "${COPILOT_PID}"
                fi
            ) >/dev/null &
            GRACE_PID=$!
            set +m
        elif [[ "${GRACE_SECONDS}" == "0" ]]; then
            terminate_tree KILL "${COPILOT_PID}"
        fi
    fi
}

trap cleanup EXIT
trap 'on_signal TERM' TERM
trap 'on_signal INT' INT

start_watchdog() {
    set -m
    (
        sleep "${HARD_TIMEOUT_SECONDS}" >/dev/null 2>&1 || exit 0
        if ! kill -0 "${COPILOT_PID}" 2>/dev/null; then
            exit 0
        fi
        printf '[bolt-copilot-nightly] %s hard timeout after %ss; terminating copilot (pid %s)\n' \
            "$(date -u '+%Y-%m-%dT%H:%M:%SZ')" "${HARD_TIMEOUT_SECONDS}" "${COPILOT_PID}" >&2
        : > "${WATCHDOG_FIRED_FILE}"
        terminate_tree TERM "${COPILOT_PID}"
        if [[ "${GRACE_SECONDS}" != "0" ]]; then
            sleep "${GRACE_SECONDS}" >/dev/null 2>&1 || exit 0
        fi
        if kill -0 "${COPILOT_PID}" 2>/dev/null; then
            printf '[bolt-copilot-nightly] %s copilot (pid %s) still alive after %ss grace; sending SIGKILL\n' \
                "$(date -u '+%Y-%m-%dT%H:%M:%SZ')" "${COPILOT_PID}" "${GRACE_SECONDS}" >&2
            terminate_tree KILL "${COPILOT_PID}"
        fi
    ) >/dev/null &
    WATCHDOG_PID=$!
    set +m
}

START_EPOCH="$(date +%s)"
if [[ -n "${BOLT_LOG_DIR:-}" ]]; then
    LOG_ROTATOR_PYTHON="${HELPER_PYTHON}"
    mkdir -p "${BOLT_LOG_DIR}"
    chmod 700 "${BOLT_LOG_DIR}"
    PYTHONPATH="${REPO_ROOT}/source${PYTHONPATH:+:${PYTHONPATH}}" \
        "${LOG_ROTATOR_PYTHON}" -B -m exvius.nightly_log_rotation apply \
        --log-dir "${BOLT_LOG_DIR}" \
        --retention-days "${BOLT_LOG_RETENTION_DAYS:-14}" \
        --tz "${TZ:-America/New_York}" >/dev/null
    if [[ ! -e "${BOLT_LOG_DIR}/run.log" ]]; then
        : > "${BOLT_LOG_DIR}/run.log"
        chmod 600 "${BOLT_LOG_DIR}/run.log"
    fi
    if [[ ! -e "${BOLT_LOG_DIR}/error.log" ]]; then
        : > "${BOLT_LOG_DIR}/error.log"
        chmod 600 "${BOLT_LOG_DIR}/error.log"
    fi
    exec >> "${BOLT_LOG_DIR}/run.log" 2>> "${BOLT_LOG_DIR}/error.log"
fi
printf '=== [bolt-copilot-nightly] start=%s persona=%s model=%s hard_timeout=%ss ===\n' \
    "$(date '+%Y-%m-%dT%H:%M:%S%z')" "${RESOLVED_PERSONA}" "${COPILOT_MODEL}" "${HARD_TIMEOUT_SECONDS}"

COPILOT_EXTRA_ARGS=()
VENV_PYTHON="${COPILOT_VENV_PYTHON:-${REPO_ROOT}/.venv-ios/bin/python}"
if [[ -e "${VENV_PYTHON}" ]]; then
    RESOLVED_TOOLCHAIN_ROOT="$(
        "${HELPER_PYTHON}" -B -c '
import os, sys
repo_root = os.path.realpath(sys.argv[1])
py_path = os.path.realpath(sys.argv[2])
toolchain_root = os.path.dirname(os.path.dirname(py_path))
try:
    inside = os.path.commonpath([repo_root, toolchain_root]) == repo_root
except ValueError:
    inside = False
if not inside and os.path.isdir(toolchain_root):
    print(toolchain_root)
' "${REPO_ROOT}" "${VENV_PYTHON}"
    )"
    if [[ -n "${RESOLVED_TOOLCHAIN_ROOT}" ]]; then
        COPILOT_EXTRA_ARGS+=(--add-dir "${RESOLVED_TOOLCHAIN_ROOT}")
    fi
fi

set -m
"${COPILOT_BIN}" \
    --model "${COPILOT_MODEL}" \
    --sandbox \
    --allow-all-tools \
    --allow-all-paths \
    ${COPILOT_EXTRA_ARGS[@]+"${COPILOT_EXTRA_ARGS[@]}"} \
    --trust-folder \
    --no-ask-user \
    --no-color \
    --no-auto-update \
    --output-format text \
    -p "${PROMPT}" &
COPILOT_PID=$!
set +m

start_watchdog

EXIT_CODE=0
if wait "${COPILOT_PID}"; then
    EXIT_CODE=0
else
    EXIT_CODE=$?
fi

if [[ -n "${SIGNAL_CAUGHT}" ]]; then
    while ! wait "${COPILOT_PID}" 2>/dev/null; do
        if ! kill -0 "${COPILOT_PID}" 2>/dev/null; then
            break
        fi
    done
    if [[ "${SIGNAL_CAUGHT}" == "TERM" ]]; then
        EXIT_CODE=143
    elif [[ "${SIGNAL_CAUGHT}" == "INT" ]]; then
        EXIT_CODE=130
    fi
elif [[ -f "${WATCHDOG_FIRED_FILE}" && "${EXIT_CODE}" -eq 0 ]]; then
    EXIT_CODE=124
fi

END_EPOCH="$(date +%s)"
ELAPSED=$((END_EPOCH - START_EPOCH))
printf '=== [bolt-copilot-nightly] end=%s persona=%s model=%s exit=%s elapsed=%ss ===\n' \
    "$(date '+%Y-%m-%dT%H:%M:%S%z')" "${RESOLVED_PERSONA}" "${COPILOT_MODEL}" "${EXIT_CODE}" "${ELAPSED}"

exit "${EXIT_CODE}"
