# Nova Pilot 0.11 — Setup Guide

**SC Copilot / 0.11 — VoiceAttack 2 • Windows**

## Overview

Nova Pilot 0.11 adds 74 player-spoken commands. Each command requests one short key press or chord, then an audible acknowledgment. There is no continuous steering, automatic following, aiming or firing. No AI model was trained on HCS or Spooner.

## Choose Your Setup

- **One computer:** VoiceAttack handles both speech and keys. Python and the Nova bridge are optional.
- **Two computers:** Use this guide on PC 2 first. Then follow the relay pages to send orders from the headset on PC 1.

## Single PC Setup

1. Extract Nova-Pilot-0.11.zip into a new folder. Open VoiceAttack 2. Note the current profile name so you can switch back. Keep HCS separate. Do not overwrite your existing profile or set the new profiles as global.
2. Open the profile menu beside the active profile and choose Import Profile. Select Nova-Pilot-Practice.vap. Save the imported profile and select Nova Pilot Practice. If you see an import error, leave your existing configuration intact.
3. With listening enabled, say "Practice Pilot ground step forward." Expect an event log entry for W and a spoken practice response. This profile contains no key presses. Repeat with "Practice Pilot space brake" and "Practice Pilot flight toggle gear."
4. Review the recognized phrases and the actual keys in your game. Only where permitted, import Nova-Pilot-Keys.vap separately and select Nova Pilot Keys. For a harmless keyboard check use an empty Notepad document and say "Pilot ground step forward." Expect W input, possibly repeated by Windows. Do not test other shortcuts in the editor.
5. Stop listening when switching windows. Direct VoiceAttack commands can reach the active application. Check the target before every order. The spoken prefix identifies your intention but cannot detect your seat or input context.

> **RSI restricts automation and macro software. Check the terms before use. This unofficial profile has not been tested in Windows VoiceAttack or in the live game.**

## Two-PC Relay Setup

PC 1 is the headset computer. PC 2 runs VoiceAttack and the game. Use a trusted private home network. This optional relay needs VoiceAttack available on both PCs and a Windows account permitted to run it. It does not change your game files.

### 1. Prepare Both PCs

Extract the ZIP on both computers. Press Windows + R, type cmd, then press Enter. Run `py -3.12 --version`. If missing, install Windows Python 3.12 x64 with pip and the Python launcher. Double-click 1-Setup.cmd on each computer. Wait for "Installation completed."

In Command Prompt run `ipconfig` on both computers. Note the IPv4 Address from the current Wi-Fi or Ethernet adapter. Ignore gateway and virtual adapters. Only allow firewall access on a trusted private network. Do not forward router ports.

### 2. Start PC 2 First

Select Nova Pilot Practice in VoiceAttack. Disable microphone listening on PC 2 to prevent duplicate recognition. Leave VoiceAttack running. Find its installation folder by right-clicking the shortcut and using Open file location. Copy the full path of the installed VoiceAttack.exe.

Open Pilot-Receiver.cmd. Paste the path. Press Enter for practice. Enter PC 2's IPv4 address, then PC 1's. Type ARM to allow only the named practice requests. Keep the temporary pairing code private. Leave this console running.

### 3. Connect PC 1

Open Pilot-Sender.cmd. Type PC 2's IPv4 address. Paste the entire pairing code with the trailing equals sign and press Enter. The code is hidden while you type. Look for "Pilot relay armed" and the path to Pilot-Inbox.txt. Leave this console open.

Run only one receiver on TCP 18742. Close the previous Nova Live relay first. The older 2-Receiver and 3-VoiceAttack launchers in this package are for the separate Scout reporting mode. They do not launch Pilot mode.

## Speak Here, Receive There

On PC 1 create an empty VoiceAttack profile named Pilot Sender. Do not select the Keys profile on PC 1 for this test. Select Edit Profile and New Command.

1. Set "When I say" to "Relay ground step forward". Add the action Write Text to a File. Enter this exact text including braces: `pilot ground step forward{NEWLINE}`
2. Browse to PC 1's Pilot-Inbox.txt. Choose Append text to file, keep token rendering enabled and save. Turn listening on. Say "Relay ground step forward." PC 1 should speak the request. Check PC 2's practice log and local reply to confirm that VoiceAttack ran the command.
3. Repeat for each desired phrase. Replace Pilot with Relay only in the spoken trigger. In the file text keep the full Pilot phrase followed by {NEWLINE}. For a single optional wildcard command use Relay* and the text: `pilot {CMD_AFTER}{NEWLINE}`. Verify recognition in practice. Wildcards can mishear speech.
4. Create the separate fixed phrase "Secure controls" writing `lock{NEWLINE}`. Test it. The receiver should lock until restart. It cannot stop other active profiles or manual controls. Close the PC 2 receiver to end the link immediately.
5. For the Keys profile, where authorized, restart PC 2's receiver, select Nova Pilot Keys, type KEYS instead of pressing Enter, re-enter addresses, type ARM and pair PC 1 again with the new code. Keep the game in front on PC 2. Wait at least two seconds between requests.

### Spoken Feedback

"Requested" confirms a launch request only. PC 2's own VoiceAttack reply is local. Verify the result on screen. With the wildcard, "Relay follow Alex" and "Relay attack all visible NPCs" generate spoken refusals on PC 1. No movement or weapon action is sent. If recognition fails entirely, the relay receives nothing and cannot reply.

## Check Your Keys and Resolve Conflicts

The independent ROMULANS controls dataset identifies its source as the Star Citizen defaultProfile.xml for 5.0.0-PTU.13248297. All 74 selected keys matched the corresponding keyboard entries in the supplied HCS snapshot. The OMC 4.10 reference supplies a secondary check for common keys. Neither establishes your active LIVE bindings.

Check Options > Keybindings > Advanced Controls Customization. Select keyboard and mouse, then inspect the appropriate section. If you already have a full game defaultProfile.xml, drag it onto Check-Defaults.cmd on a PC with Python 3.12. The Local folder receives filtered profiles and Changes.txt. Review skipped entries. A custom layout export may contain only overrides and is unsuitable here.

The phrases are original. HCS audio, commands and Spooner software are not embedded. Use their separate displays or logs for comparison. Pilot does not read telemetry, recognize a named party member, learn from play or choose movement from screen detections.

### If an Import or Test Fails

Use the CSV as a manual fallback. Create a blank profile. Add one exact phrase from the command tables. Add a single Press Key action with the listed keys. Divide milliseconds by 1,000 to get seconds. Add a Say action such as "Input requested." Save and test in isolation. Leave unfamiliar or conflicting commands disabled.

For no audio, check Windows default output, VoiceAttack speech settings and the log on each PC. If the relay fails, check the IP addresses, fresh pairing code, matching profile and file append option. An accepted launch can still fail when a phrase is missing.

Toggle commands can reverse an existing state. Releasing a key does not stop momentum. Keep hands on the controls. Use only a trusted local profile. The inbox holds plain text. To uninstall, close both consoles, switch to your original profile, remove only the Pilot profiles and delete the extracted folder.

## Command Tables

### On Foot and Interactions

| Voice Command | Key | Hold |
|---|---|---|
| Pilot ground step forward | W | 350 ms |
| Pilot ground step back | S | 350 ms |
| Pilot ground step left | A | 300 ms |
| Pilot ground step right | D | 300 ms |
| Pilot ground jump | SPACE | 90 ms |
| Pilot ground toggle crouch | C | 90 ms |
| Pilot ground go prone | LCTRL | 90 ms |
| Pilot ground lean left | Q | 650 ms |
| Pilot ground lean right | E | 650 ms |
| Pilot ground toggle flashlight | T | 90 ms |
| Pilot ground wipe visor | LALT+X | 90 ms |
| Pilot ground cycle camera | F4 | 90 ms |
| Pilot ground toggle mobi glass | F1 | 90 ms |
| Pilot ground open map | F2 | 90 ms |
| Pilot ground holster | R | 750 ms |
| Pilot ground reload | R | 90 ms |
| Pilot ground interact | F | 100 ms |
| Pilot ground hold interaction | F | 1200 ms |
| Pilot ground inventory | I | 90 ms |
| Pilot ground personal menu | LALT+F | 100 ms |
| Pilot ground leave seat | Y | 850 ms |

F depends on the object under the reticle. E can lean while held. Leave seat only works in a context that accepts Y.

### EVA and Surface Traversal

| Voice Command | Key | Hold |
|---|---|---|
| Pilot space forward | W | 300 ms |
| Pilot space backward | S | 300 ms |
| Pilot space slide left | A | 300 ms |
| Pilot space slide right | D | 300 ms |
| Pilot space rise | SPACE | 300 ms |
| Pilot space descend | LCTRL | 300 ms |
| Pilot space roll left | Q | 220 ms |
| Pilot space roll right | E | 220 ms |
| Pilot space brake | X | 900 ms |
| Pilot space free look | Z | 1500 ms |
| Pilot space push off | SPACE | 600 ms |
| Pilot space detach | Y | 100 ms |

Space is the EVA command prefix. Z enables freelook while held. It does not move the camera. Direction changes and braking depend on existing momentum.

### Flight and Cockpit Controls

| Voice Command | Key | Hold |
|---|---|---|
| Pilot flight thrust forward | W | 250 ms |
| Pilot flight reverse thrust | S | 250 ms |
| Pilot flight strafe left | A | 250 ms |
| Pilot flight strafe right | D | 250 ms |
| Pilot flight rise | SPACE | 250 ms |
| Pilot flight descend | LCTRL | 250 ms |
| Pilot flight yaw left | LEFT | 180 ms |
| Pilot flight yaw right | RIGHT | 180 ms |
| Pilot flight pitch up | DOWN | 180 ms |
| Pilot flight pitch down | UP | 180 ms |
| Pilot flight roll left | Q | 180 ms |
| Pilot flight roll right | E | 180 ms |
| Pilot flight brake | X | 900 ms |
| Pilot flight toggle gear | N | 90 ms |
| Pilot flight toggle vertical mode | K | 90 ms |
| Pilot flight request landing | LALT+N | 90 ms |
| Pilot flight request loading area | RALT+N | 90 ms |
| Pilot flight change master mode | B | 650 ms |
| Pilot flight toggle coupled mode | C | 90 ms |
| Pilot flight toggle cruise | LALT+C | 90 ms |
| Pilot flight flight ready | RALT+R | 100 ms |
| Pilot flight free look | Z | 1500 ms |

Pitch up uses Down Arrow in this snapshot. N toggles gear. Do not repeat a toggle until you check the actual state.

### Flight Systems and Turrets

| Voice Command | Key | Hold |
|---|---|---|
| Pilot flight hold interaction | F | 1100 ms |
| Pilot flight cycle camera | F4 | 90 ms |
| Pilot flight toggle lights | L | 100 ms |
| Pilot flight radar ping | TAB | 600 ms |
| Pilot flight toggle scan | V | 90 ms |
| Pilot flight toggle light amplification | RALT+L | 90 ms |
| Pilot flight hail target | 9 | 100 ms |
| Pilot flight unlock target | LALT+T | 90 ms |
| Pilot flight cycle hostiles | 5 | 90 ms |
| Pilot flight cycle friendlies | 6 | 90 ms |
| Pilot flight cycle visible | T | 90 ms |
| Pilot flight cycle all | 7 | 90 ms |
| Pilot turret toggle gyro | E | 90 ms |
| Pilot turret cycle mouse mode | Q | 90 ms |
| Pilot turret next remote | D | 90 ms |
| Pilot turret previous remote | A | 90 ms |
| Pilot turret exit remote | Y | 100 ms |
| Pilot turret recenter | C | 650 ms |
| Pilot turret change position | S | 90 ms |

Cycle hostiles uses the game's selection function. It cannot establish identity. Turret controls do not aim or fire.
