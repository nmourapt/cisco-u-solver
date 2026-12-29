#!/usr/bin/env bash
# Install Playwright and a Chromium browser into ~/.cisco-u-solver/venv.
set -euo pipefail

HERE="$(cd "$(dirname "$0")" && pwd)"
STATE="${CISCO_U_HOME:-$HOME/.cisco-u-solver}"
VENV="$STATE/venv"
PY="${PYTHON:-python3}"

echo "Creating virtualenv in $VENV"
"$PY" -m venv "$VENV"
"$VENV/bin/python" -m pip install --quiet --upgrade pip
"$VENV/bin/python" -m pip install --quiet playwright

echo "Installing Chromium for Playwright (about 150 MB, one-off)"
install_browser() {
  if [ "$(uname -s)" = "Linux" ]; then
    "$VENV/bin/python" -m playwright install --with-deps chromium || \
      "$VENV/bin/python" -m playwright install chromium
  else
    "$VENV/bin/python" -m playwright install chromium
  fi
}

if ! install_browser; then
  if [ "$(uname -s)" = "Darwin" ]; then
    # Corporate TLS inspection (e.g. Cloudflare WARP) breaks Node's download
    # because Node does not read the macOS keychain. Build a CA bundle from the
    # system roots plus the System keychain and retry.
    CA="$STATE/ca-bundle.pem"
    echo "Browser download failed; retrying with CA bundle $CA"
    { cat /etc/ssl/cert.pem 2>/dev/null || true
      security find-certificate -a -p /Library/Keychains/System.keychain 2>/dev/null || true
    } > "$CA"
    NODE_EXTRA_CA_CERTS="$CA" install_browser
  else
    echo
    echo "Browser download failed. If you are behind TLS inspection, set NODE_EXTRA_CA_CERTS"
    echo "to your corporate CA bundle and re-run: NODE_EXTRA_CA_CERTS=/path/ca.pem $HERE/setup.sh"
    exit 1
  fi
fi

echo
echo "Done. Run the solver with:"
echo "  $HERE/cisco-u solve https://u.cisco.com/paths/<slug>"
