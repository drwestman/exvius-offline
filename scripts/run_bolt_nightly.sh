#!/usr/bin/env bash
set -euo pipefail

export PATH="${PATH:-/opt/homebrew/bin:/Users/david/.local/bin:/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin}"
case ":${PATH}:" in
    *":/opt/homebrew/bin:"*) ;;
    *) export PATH="${PATH}:/opt/homebrew/bin:/Users/david/.local/bin:/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin" ;;
esac

CODEX_BIN="${CODEX_BIN:-/opt/homebrew/bin/codex}"
CODEX_MODEL="${CODEX_MODEL:-gpt-6-luna}"
CODEX_REASONING_EFFORT="${CODEX_REASONING_EFFORT:-max}"
CODEX_CD="${CODEX_CD:-/Users/david/Projects/exvius-offline}"
CODEX_OUTPUT_LAST_MESSAGE="${CODEX_OUTPUT_LAST_MESSAGE:-/Users/david/Library/Logs/Exvius Offline/Bolt/latest-summary.md}"
HARD_TIMEOUT_SECONDS="${HARD_TIMEOUT_SECONDS:-3000}"
GRACE_SECONDS="${GRACE_SECONDS:-30}"
TMPDIR_BASE="${TMPDIR_BASE:-/tmp}"

RUN_TMPDIR="$(mktemp -d "${TMPDIR_BASE%/}/bolt-codex-XXXXXX")"
chmod 700 "${RUN_TMPDIR}"
export TMPDIR="${RUN_TMPDIR}"

PROMPT_FILE="${RUN_TMPDIR}/prompt.md"
WATCHDOG_FIRED_FILE="${RUN_TMPDIR}/.watchdog_fired"
WATCHDOG_PID=""
GRACE_PID=""
CODEX_PID=""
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
    if [[ -n "${CODEX_PID}" ]] && kill -0 "${CODEX_PID}" 2>/dev/null; then
        printf '[bolt-nightly] %s received %s; forwarding to codex (pid %s)\n' \
            "$(date -u '+%Y-%m-%dT%H:%M:%SZ')" "${sig}" "${CODEX_PID}" >&2
        terminate_tree "${sig}" "${CODEX_PID}"
        if [[ "${GRACE_SECONDS}" != "0" && -z "${GRACE_PID}" ]]; then
            set -m
            (
                sleep "${GRACE_SECONDS}" >/dev/null 2>&1 || exit 0
                if kill -0 "${CODEX_PID}" 2>/dev/null; then
                    printf '[bolt-nightly] %s codex (pid %s) still alive after %ss grace; sending SIGKILL\n' \
                        "$(date -u '+%Y-%m-%dT%H:%M:%SZ')" "${CODEX_PID}" "${GRACE_SECONDS}" >&2
                    terminate_tree KILL "${CODEX_PID}"
                fi
            ) >/dev/null &
            GRACE_PID=$!
            set +m
        elif [[ "${GRACE_SECONDS}" == "0" ]]; then
            terminate_tree KILL "${CODEX_PID}"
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
        if ! kill -0 "${CODEX_PID}" 2>/dev/null; then
            exit 0
        fi
        printf '[bolt-nightly] %s hard timeout after %ss; terminating codex (pid %s)\n' \
            "$(date -u '+%Y-%m-%dT%H:%M:%SZ')" "${HARD_TIMEOUT_SECONDS}" "${CODEX_PID}" >&2
        : > "${WATCHDOG_FIRED_FILE}"
        terminate_tree TERM "${CODEX_PID}"
        if [[ "${GRACE_SECONDS}" != "0" ]]; then
            sleep "${GRACE_SECONDS}" >/dev/null 2>&1 || exit 0
        fi
        if kill -0 "${CODEX_PID}" 2>/dev/null; then
            printf '[bolt-nightly] %s codex (pid %s) still alive after %ss grace; sending SIGKILL\n' \
                "$(date -u '+%Y-%m-%dT%H:%M:%SZ')" "${CODEX_PID}" "${GRACE_SECONDS}" >&2
            terminate_tree KILL "${CODEX_PID}"
        fi
    ) >/dev/null &
    WATCHDOG_PID=$!
    set +m
}

cat > "${PROMPT_FILE}"
mkdir -p "$(dirname "${CODEX_OUTPUT_LAST_MESSAGE}")"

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
            printf '[bolt-nightly] error: invalid NIGHTLY_PERSONA: %s\n' "${NIGHTLY_PERSONA}" >&2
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
        printf '[bolt-nightly] error: prompt file missing or empty: %s\n' "${PROMPT_PATH}" >&2
        exit 1
    fi
    cat "${PROMPT_PATH}" > "${PROMPT_FILE}"
fi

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

START_EPOCH="$(date +%s)"
printf '=== [bolt-nightly] start=%s persona=%s model=%s reasoning_effort=%s hard_timeout=%ss ===\n' \
    "$(date '+%Y-%m-%dT%H:%M:%S%z')" "${RESOLVED_PERSONA}" "${CODEX_MODEL}" "${CODEX_REASONING_EFFORT}" "${HARD_TIMEOUT_SECONDS}"

set -m
"${CODEX_BIN}" \
    -m "${CODEX_MODEL}" \
    -c "model_reasoning_effort=\"${CODEX_REASONING_EFFORT}\"" \
    --ask-for-approval never \
    --sandbox workspace-write \
    exec \
    --cd "${CODEX_CD}" \
    --color never \
    --output-last-message "${CODEX_OUTPUT_LAST_MESSAGE}" \
    - < "${PROMPT_FILE}" &
CODEX_PID=$!
set +m

start_watchdog

EXIT_CODE=0
if wait "${CODEX_PID}"; then
    EXIT_CODE=0
else
    EXIT_CODE=$?
fi

if [[ -n "${SIGNAL_CAUGHT}" ]]; then
    while ! wait "${CODEX_PID}" 2>/dev/null; do
        if ! kill -0 "${CODEX_PID}" 2>/dev/null; then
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
printf '=== [bolt-nightly] end=%s persona=%s model=%s reasoning_effort=%s exit=%s elapsed=%ss ===\n' \
    "$(date '+%Y-%m-%dT%H:%M:%S%z')" "${RESOLVED_PERSONA}" "${CODEX_MODEL}" "${CODEX_REASONING_EFFORT}" "${EXIT_CODE}" "${ELAPSED}"

exit "${EXIT_CODE}"
