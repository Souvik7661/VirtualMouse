#!/usr/bin/env bash
# ═══════════════════════════════════════════════════════════
#  JARVIS AI — One-click Setup Script
#  Run this once to install all dependencies
#  Usage: chmod +x setup.sh && ./setup.sh
# ═══════════════════════════════════════════════════════════

set -e

CYAN='\033[0;36m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m'

echo -e "${CYAN}"
echo "  ╔═══════════════════════════════════════╗"
echo "  ║   JARVIS AI — Gesture Ecosystem       ║"
echo "  ║   Setup & Installation                ║"
echo "  ╚═══════════════════════════════════════╝"
echo -e "${NC}"

# ── Check Python ─────────────────────────────────────────
echo -e "${CYAN}[1/4] Checking Python...${NC}"
if ! command -v python3 &>/dev/null; then
  echo -e "${RED}✗ Python 3 not found. Install from https://python.org${NC}"
  exit 1
fi
PYVER=$(python3 --version)
echo -e "${GREEN}✓ $PYVER${NC}"

# ── Check Node ────────────────────────────────────────────
echo -e "${CYAN}[2/4] Checking Node.js...${NC}"
if ! command -v node &>/dev/null; then
  echo -e "${RED}✗ Node.js not found. Install from https://nodejs.org${NC}"
  exit 1
fi
NODEVER=$(node --version)
echo -e "${GREEN}✓ Node $NODEVER${NC}"

# ── Install Python deps ───────────────────────────────────
echo -e "${CYAN}[3/4] Installing Python dependencies...${NC}"
pip3 install \
  "mediapipe>=0.10.30" \
  "opencv-python" \
  "pyautogui" \
  "websockets" \
  "SpeechRecognition" \
  "pyttsx3" \
  "numpy" \
  "scikit-learn" \
  "pynput" \
  "requests" \
  "Pillow" \
  "python-dotenv" \
  "aiohttp" \
  "joblib" \
  2>&1 | grep -E "(Successfully|already|error)" || true

echo -e "${GREEN}✓ Python packages installed${NC}"

# ── Install Node deps ─────────────────────────────────────
echo -e "${CYAN}[4/4] Installing Node.js dependencies...${NC}"
cd frontend && npm install --silent
cd ..
echo -e "${GREEN}✓ Node packages installed${NC}"

# ── macOS permissions reminder ────────────────────────────
echo ""
echo -e "${YELLOW}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo -e "${YELLOW}  ⚠  macOS Permissions Required:${NC}"
echo -e "${YELLOW}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo -e "  ${CYAN}Camera${NC}       → System Settings → Privacy → Camera"
echo -e "  ${CYAN}Microphone${NC}   → System Settings → Privacy → Microphone"
echo -e "  ${CYAN}Accessibility${NC} → System Settings → Privacy → Accessibility"
echo -e "  (Grant access to Terminal or your Python app)"
echo ""
echo -e "${GREEN}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo -e "${GREEN}  ✓  Setup complete! Run JARVIS:${NC}"
echo -e "${GREEN}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo ""
echo -e "  ${CYAN}Step 1:${NC} cd backend && python3 main.py"
echo -e "  ${CYAN}Step 2:${NC} cd frontend && npm run dev"
echo ""
