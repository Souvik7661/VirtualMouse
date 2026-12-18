#!/usr/bin/env bash
# ═══════════════════════════════════════════════════════════
#  JARVIS AI — Start Script
#  Launches backend engine + opens frontend dashboard
#  Usage: ./start.sh
# ═══════════════════════════════════════════════════════════

CYAN='\033[0;36m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m'

echo -e "${CYAN}"
echo "  ╔════════════════════════════════════╗"
echo "  ║   JARVIS AI — Starting Up          ║"
echo "  ╚════════════════════════════════════╝"
echo -e "${NC}"

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

# ── Launch Unified Ecosystem ────────────────────────────────
echo -e "${CYAN}Launching JARVIS AI Engine & Dashboard...${NC}"
cd "$ROOT_DIR/frontend"
npm run dev
