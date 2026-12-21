#!/bin/bash
# Starts an agent session with the Floyd tools SDK loaded.
set -euo pipefail
export FLOYD_TTY_BRIDGE="4.0"
export FLOYD_TOOLS_AVAILABLE="1"

# install.sh puts the SDK at /usr/local/share/floyd/floyd-tools.sh; the
# repository also carries the source copy. An explicit FLOYD_TOOLS_SDK wins,
# then the installed path, then the checkout, then the legacy ~/.floyd path.
SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
for candidate in "${FLOYD_TOOLS_SDK:-}" /usr/local/share/floyd/floyd-tools.sh "$SCRIPT_DIR/extension/floyd-tools.sh" "$HOME/.floyd/floyd-tools.sh"; do
  if [ -n "$candidate" ] && [ -f "$candidate" ]; then
    export FLOYD_TOOLS_SDK="$candidate"
    break
  fi
done
if [ -z "${FLOYD_TOOLS_SDK:-}" ] || [ ! -f "$FLOYD_TOOLS_SDK" ]; then
  echo "Floyd tools SDK not found. Run ./install.sh first, or set FLOYD_TOOLS_SDK to floyd-tools.sh." >&2
  exit 1
fi

# shellcheck source=/dev/null
source "$FLOYD_TOOLS_SDK"

echo "Agent Bridge Active. Requesting Tom's analysis..."
response=$(floyd_analyze_page)

echo "Tom replied:"
echo "$response" | grep -o '"score":[^,]*' || echo "No score parsed."
