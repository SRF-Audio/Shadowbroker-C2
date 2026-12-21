root="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
set -a
. "$root/tooling/versions.env"
set +a
export PATH="${TOOLCHAIN_BIN:-$HOME/.local/bin}:$PATH"
bash "$root/tooling/bin/setup" --verify >/dev/null
