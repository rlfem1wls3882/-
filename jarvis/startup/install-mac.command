#!/bin/bash
# Registers JARVIS to open in Terminal at every login.
DIR="$(cd "$(dirname "$0")" && pwd)"
START="$DIR/start-jarvis-mac.command"
chmod +x "$START"
PLIST="$HOME/Library/LaunchAgents/com.healingtouch.jarvis.plist"
mkdir -p "$HOME/Library/LaunchAgents"
cat > "$PLIST" <<PL
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
  <key>Label</key><string>com.healingtouch.jarvis</string>
  <key>ProgramArguments</key><array><string>/usr/bin/open</string><string>-a</string><string>Terminal</string><string>$START</string></array>
  <key>RunAtLoad</key><true/>
</dict></plist>
PL
launchctl unload "$PLIST" 2>/dev/null
launchctl load "$PLIST"
echo "OK! JARVIS will open in Terminal every time you log in."
echo "To remove: launchctl unload \"$PLIST\" && rm \"$PLIST\""
