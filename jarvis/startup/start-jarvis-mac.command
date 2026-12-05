#!/bin/bash
# JARVIS - HealingTouch: wait for network, then morning report
echo "JARVIS: waiting 30 seconds for the network..."
sleep 30
cd "$(dirname "$0")/../.." || exit 1
export PATH="$HOME/.local/bin:/opt/homebrew/bin:/usr/local/bin:$PATH"
claude "/jarvis"
