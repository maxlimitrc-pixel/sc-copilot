# Nova Pilot 0.11 — Setup Guide

**SC Copilot / 0.11 — VoiceAttack 2 • Windows**

## Overview

Nova Pilot 0.11 adds 74 player-spoken commands. Each command requests one short key press or chord, then an audible acknowledgment. There is no continuous steering, automatic following, aiming or firing. No AI model was trained on HCS or Spooner.

## Choose Your Setup

- **One computer:** VoiceAttack handles both speech and keys. Python and the Nova bridge are optional.
- **Two computers:** Use this guide on PC 2 first. Then follow the relay pages to send orders from the headset on PC 1.

## Single PC Setup

1. Extract Nova-Pilot-0.11.zip into a new folder. Open VoiceAttack 2. Note the current profile name so you can switch back.
2. Import Nova-Pilot-Practice.vap via profile menu. Select it.
3. Say "Practice Pilot ground step forward." Expect a log entry for W and spoken response. No key presses in this profile.
4. Import Nova-Pilot-Keys.vap separately for live key presses. Test with "Pilot ground step forward" in Notepad.
5. Stop listening when switching windows. Check the target before every order.

> **RSI restricts automation and macro software. Check the terms before use.**

## Two-PC Relay Setup

PC 1 = headset computer. PC 2 = VoiceAttack + game. Trusted private home network only.

1. Run 1-Setup.cmd on both PCs. Note IPv4 addresses from ipconfig.
2. PC 2: Select Nova Pilot Practice, disable mic listening. Open Pilot-Receiver.cmd, paste VoiceAttack.exe path, press Enter, enter IPs, type ARM.
3. PC 1: Open Pilot-Sender.cmd, enter PC 2 IP, paste pairing code. Look for "Pilot relay armed".

## Command Tables (74 total)

### On Foot (21 commands)
WASD movement, SPACE jump, C crouch, LCTRL prone, Q/E lean, T flashlight, LALT+X wipe visor, F4 camera, F1 mobiglass, F2 map, R holster/reload, F interact, I inventory, LALT+F menu, Y leave seat

### EVA (12 commands)
WASD thrust, SPACE rise, LCTRL descend, Q/E roll, X brake, Z freelook, SPACE push off, Y detach

### Flight (22 commands)
WASD thrust, SPACE rise, LCTRL descend, arrows yaw/pitch, Q/E roll, X brake, N gear, K vertical, LALT+N land, RALT+N loading, B master mode, C coupled, LALT+C cruise, RALT+R ready, Z freelook

### Systems + Turrets (19 commands)
F interact, F4 camera, L lights, TAB ping, V scan, RALT+L amplification, 9 hail, LALT+T unlock, 5/6/T/7 cycle targets, turret: E gyro, Q mouse mode, D/A next/prev, Y exit, C recenter, S position

Full details in Default-Controls.csv.

## Safety

- Read-only default. Type ARM or LIVE to enable.
- Lock until restart with "Secure controls" command.
- Refuses follow/attack/fly-to with spoken refusals.
- No auto-aim, no auto-follow, not continuous steering.
