#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
ENV_FILE="${ROOT_DIR}/.env"

if [[ -f "${ENV_FILE}" ]]; then
  set -a
  # shellcheck disable=SC1090
  source "${ENV_FILE}"
  set +a
fi

CHROME_BIN="${CHROME_BIN:-/Applications/Google Chrome.app/Contents/MacOS/Google Chrome}"
CHROME_APP_NAME="${CHROME_APP_NAME:-Google Chrome}"
CDP_URL="${BOSS_CHROME_CDP_URL:-http://127.0.0.1:9222}"
CDP_PORT="${BOSS_CHROME_CDP_PORT:-}"
LOG_FILE="${BOSS_CHROME_CDP_LOG_FILE:-/tmp/bossjd-chrome-cdp.log}"
EXTRA_ARGS="${BOSS_CHROME_EXTRA_ARGS:-}"
USER_DATA_DIR="${BOSS_CHROME_USER_DATA_DIR:-}"
NO_PROXY_VALUE="${NO_PROXY:-${no_proxy:-}}"
CHROME_LAUNCH_MODE="${CHROME_LAUNCH_MODE:-auto}"

if [[ -z "${CDP_PORT}" ]]; then
  CDP_PORT="$(printf '%s' "${CDP_URL}" | sed -E 's#^http://[^:]+:([0-9]+)$#\1#')"
fi

if [[ -z "${CDP_PORT}" || "${CDP_PORT}" == "${CDP_URL}" ]]; then
  echo "无法从 BOSS_CHROME_CDP_URL 解析端口：${CDP_URL}" >&2
  echo "请设置例如：BOSS_CHROME_CDP_URL=http://127.0.0.1:9222" >&2
  exit 1
fi

if [[ ! -x "${CHROME_BIN}" ]]; then
  if [[ "${CHROME_LAUNCH_MODE}" != "open" ]]; then
    echo "找不到 Chrome 可执行文件：${CHROME_BIN}" >&2
    echo "如使用 Chrome for Testing / Chromium，请设置 CHROME_BIN=/your/path/to/chrome" >&2
    exit 1
  fi
fi

append_no_proxy() {
  local host="$1"
  if [[ -z "${NO_PROXY_VALUE}" ]]; then
    NO_PROXY_VALUE="${host}"
    return
  fi
  case ",${NO_PROXY_VALUE}," in
    *",${host},"*) ;;
    *) NO_PROXY_VALUE="${NO_PROXY_VALUE},${host}" ;;
  esac
}

append_no_proxy "127.0.0.1"
append_no_proxy "localhost"
export NO_PROXY="${NO_PROXY_VALUE}"
export no_proxy="${NO_PROXY_VALUE}"

if curl --noproxy '*' -fsS "${CDP_URL}/json/version" >/dev/null 2>&1; then
  echo "Chrome CDP 已可用：${CDP_URL}"
  echo "可直接执行：python -m src.run_collect"
  exit 0
fi

cat <<EOF
[bossJD] 准备启动 Chrome remote debugging
- Chrome: ${CHROME_BIN}
- CDP URL: ${CDP_URL}
- Log: ${LOG_FILE}

注意：
1. 若要复用你当前常用 Chrome 的登录态，请先完全退出所有 Chrome 进程后再运行本脚本；
2. 若 Chrome 仍在运行，macOS 可能不会把新的 --remote-debugging-port 参数应用到已存在实例；
3. 如想用独立调试 profile，可在 .env 中设置：
   BOSS_CHROME_USER_DATA_DIR=/absolute/path/to/chrome-profile
EOF

ARGS=(
  "--remote-debugging-port=${CDP_PORT}"
  "--remote-allow-origins=*"
  "--no-first-run"
  "--no-default-browser-check"
)

if [[ -n "${USER_DATA_DIR}" ]]; then
  ARGS+=("--user-data-dir=${USER_DATA_DIR}")
fi

if [[ -n "${EXTRA_ARGS}" ]]; then
  # shellcheck disable=SC2206
  EXTRA_ARR=(${EXTRA_ARGS})
  ARGS+=("${EXTRA_ARR[@]}")
fi

if [[ "${CHROME_LAUNCH_MODE}" == "auto" ]]; then
  if [[ "$(uname -s)" == "Darwin" ]]; then
    CHROME_LAUNCH_MODE="open"
  else
    CHROME_LAUNCH_MODE="bin"
  fi
fi

if [[ "${CHROME_LAUNCH_MODE}" == "open" ]]; then
  : >"${LOG_FILE}"
  open -na "${CHROME_APP_NAME}" --args "${ARGS[@]}" >>"${LOG_FILE}" 2>&1
  echo "已通过 macOS open -na 启动 Chrome App：${CHROME_APP_NAME}"
else
  nohup "${CHROME_BIN}" "${ARGS[@]}" >"${LOG_FILE}" 2>&1 &
  CHROME_PID=$!
  echo "已启动 Chrome 进程，PID=${CHROME_PID}"
fi

echo "等待 CDP 端口就绪..."

for _ in {1..20}; do
  if curl --noproxy '*' -fsS "${CDP_URL}/json/version" >/dev/null 2>&1; then
    echo "Chrome CDP 已就绪：${CDP_URL}"
    echo
    echo "下一步："
    echo "1. 在该 Chrome 中打开并登录 BOSS 直聘"
    echo "2. 回到项目执行：python -m src.run_collect"
    exit 0
  fi
  sleep 1
done

echo "Chrome 已启动，但 ${CDP_URL}/json/version 仍不可访问。" >&2
echo "请检查日志：${LOG_FILE}" >&2
exit 1
