#!/usr/bin/env bash
set -e
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
echo ""; echo "  ======= FORGECAD PRO — Linux Installer ======="; echo ""
command -v python3 &>/dev/null || { echo "[ERROR] python3 not found"; exit 1; }
echo "[1/4] Python: $(python3 --version)"
echo "[2/4] Upgrading pip..."
python3 -m pip install --upgrade pip --quiet 2>/dev/null || python3 -m pip install --upgrade pip --break-system-packages --quiet 2>/dev/null || true
echo "[3/4] Installing cadquery, vtk, PyQt5 (may take 5 min)..."
install_pkg() { python3 -m pip install "$@" --quiet 2>/dev/null || python3 -m pip install "$@" --break-system-packages --quiet; }
install_pkg cadquery; install_pkg vtk; install_pkg PyQt5
echo "[4/4] Desktop entry..."
mkdir -p "$HOME/.local/share/applications"
cat > "$HOME/.local/share/applications/forgecad.desktop" << DT
[Desktop Entry]
Type=Application
Name=ForgeCAD Pro
Comment=Professional STEP/IGES CAD Workbench
Exec=bash -c "cd $SCRIPT_DIR && python3 forgecad.py"
Icon=applications-engineering
Terminal=false
Categories=Science;Engineering;
DT
chmod +x "$HOME/.local/share/applications/forgecad.desktop"
update-desktop-database "$HOME/.local/share/applications" 2>/dev/null || true
echo ""; echo "  === Done! Run: python3 forgecad.py ==="; echo ""
python3 "$SCRIPT_DIR/forgecad.py"
