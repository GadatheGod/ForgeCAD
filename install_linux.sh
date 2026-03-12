#!/usr/bin/env bash
set -e

echo ""
echo "  ============================================"
echo "   FORGECAD - 1-Click Installer (Linux)"
echo "  ============================================"
echo ""

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

# ── Check Python ─────────────────────────────────────────────────────────────
if ! command -v python3 &>/dev/null; then
    echo "[ERROR] python3 not found. Install with:"
    echo "        sudo apt install python3 python3-pip   (Debian/Ubuntu)"
    echo "        sudo dnf install python3               (Fedora)"
    exit 1
fi

PY_VER=$(python3 -c 'import sys; print(sys.version_info[:2] >= (3,9))')
if [ "$PY_VER" != "True" ]; then
    echo "[ERROR] Python 3.9+ required. Found: $(python3 --version)"
    exit 1
fi

echo "[1/4] Python OK: $(python3 --version)"

# ── pip ───────────────────────────────────────────────────────────────────────
echo "[2/4] Upgrading pip..."
python3 -m pip install --upgrade pip --quiet 2>/dev/null || \
python3 -m pip install --upgrade pip --break-system-packages --quiet 2>/dev/null || true

# ── Dependencies ──────────────────────────────────────────────────────────────
echo "[3/4] Installing dependencies (cadquery, vtk, PyQt5)..."
echo "       This may take 3-5 minutes on first run."

install_pkg() {
    python3 -m pip install "$@" --quiet 2>/dev/null || \
    python3 -m pip install "$@" --break-system-packages --quiet
}

install_pkg cadquery
install_pkg vtk
install_pkg PyQt5

echo "[4/4] Creating launcher and desktop entry..."

# ── Launcher script ───────────────────────────────────────────────────────────
LAUNCHER="$SCRIPT_DIR/forgecad_run.sh"
cat > "$LAUNCHER" << RUNSCRIPT
#!/usr/bin/env bash
cd "$SCRIPT_DIR"
python3 forgecad.py
RUNSCRIPT
chmod +x "$LAUNCHER"

# ── Desktop entry (freedesktop standard) ──────────────────────────────────────
DESKTOP_FILE="$HOME/.local/share/applications/forgecad.desktop"
mkdir -p "$HOME/.local/share/applications"
cat > "$DESKTOP_FILE" << DESKTOP
[Desktop Entry]
Type=Application
Name=ForgeCAD
Comment=Lightweight STEP/IGES CAD Tool
Exec=bash -c "cd $SCRIPT_DIR && python3 forgecad.py"
Icon=applications-engineering
Terminal=false
Categories=Science;Engineering;
DESKTOP

chmod +x "$DESKTOP_FILE"
update-desktop-database "$HOME/.local/share/applications" 2>/dev/null || true

echo ""
echo "  ============================================"
echo "   Installation complete!"
echo "   Desktop entry: ForgeCAD (in app launcher)"
echo "   Or run:  ./forgecad_run.sh"
echo "            python3 forgecad.py"
echo "  ============================================"
echo ""
echo "  Launching ForgeCAD..."
sleep 1
cd "$SCRIPT_DIR"
python3 forgecad.py
