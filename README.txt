SC COPILOT 0.4   |   Two-computer setup and acceptance test
===========================================================

Read START-HERE.txt first. For a single-PC demo run Demo.cmd.
The steps below pair PC 2 with the command bridge. No game or RSI password is required. Use two Windows
PCs on a trusted home network. Extract the complete ZIP on each. Install
64-bit Python 3.12 with the py launcher and Tcl/Tk from python.org.
No installer or admin account needed for the app itself.

1    PC 1   /   Command
-----------------------
Close any older bridge console. Double-click Start.cmd. Type Y and Enter
for LAN mode. Leave that window open. Your browser should open at
http://127.0.0.1:8741 . Keep one command tab. Use Edge or Chrome.
Find the sensor pairing code and your home IPv4 address in the console.
For example, if the mirror link starts http://192.168.1.23:8741/ then
the address to enter on PC 2 is 192.168.1.23. Use ipconfig to check the
active Wi-Fi or Ethernet IPv4 address if several adapters appear.

2    PC 2   /   Demo
--------------------
Run Sensor.cmd. Type the PC 1 IPv4 address, then the sensor pairing code
(the separate code above the URL). Enter D. Look for Demo connected.
Optional mirror display on PC 2: open the complete printed PC 2 URL,
including its # suffix. Never enter the sensor code into the browser.
Single PC test: choose N in step 1 and press Enter at the IP prompt here.

3    PC 1   /   First orders
----------------------------
The sensor panel should say DEMO. Press Talk, pause for microphone startup
and say one order. You can also type and press Enter. Try these in order.

  Nova, ship report      Training ship, hull 94%, changing shield level
  Sera, medical report   Health 99%, pulse 70, oxygen 88%, seated
  Kai, marker report     Centre, demo
  Rex, ship lights on    Simulated only
  Battle stations        All simulated crew report at station
  Echo, follow me        Only Echo's drill label changes
  Stand down             Crew return to Ready

Close Sensor.cmd. Within about six seconds, the top panel should say
OFFLINE. A previous response in the crew log is historical. Ask again
for current readings. If the link fails, recheck the current code,
address, private network and TCP 8741 on PC 1. Avoid guest Wi-Fi isolation.
Do not disable your firewall. Restarting PC 1 generates new codes.

4    PC 2   /   Optional game sensors
-------------------------------------
Run Setup-Sensor.cmd once with internet access. It builds an isolated
.sensor folder and installs the Python packages used for telemetry and
vision. After setup, launch Star Citizen normally. Use a build that
exposes the local GameTelemetryService. Check the build's current notes
before changing settings. The linked community reference below describes
server.game.telemetry.enabled=1 in the channel's user.cfg for some PTU
builds. This varies by build. The app changes no game settings. Look for
GameTelemetryService registration in Game.log and spawn your character.
Do not expose the game's local port to the network.

Restart Sensor.cmd, enter address and code, then press Enter for live.
Press Enter again for read-only and N for no capture. Sit in a ship.
Ask for a ship report. Compare against the HUD. Dashes mean unknown,
including omitted zero values. Available fields expire independently
after 3 seconds plus network delay. The sensor reconnects automatically.
A sensor connection alone does not mean the game is sending data.

5    Optional screen marker
---------------------------
Restart Sensor.cmd in live mode, choose Y at the capture prompt and
switch to the game on your primary monitor within five seconds. A still
image opens. Drag a tight box around one distinct high-contrast HUD icon
or name label, avoiding changing distance text. Use a 10–400 pixel crop
in each dimension. Esc cancels. Keep the HUD at the same size.
Ask for a marker report. Left, centre and right describe screen position.
The score is image similarity, not identification probability. The
tracker can lose or confuse targets when the backdrop or scale changes.
Ambiguous means several similar patches. Lost means no strong match.
A black capture may require windowed mode. Restart to select a new icon.
The whole primary desktop is sampled locally during capture, including
other apps when you switch windows. No screenshots are saved or sent.
Close Sensor.cmd to stop. No steering, following or targeting occurs.

6    Optional individual lights commands
----------------------------------------
This experimental feature is off by default. Verify that your game build
and current RSI rules allow your intended use before opting in. The
existence of a callable action does not establish permission. If unsure,
use the demo only. No anti-cheat workaround or keyboard injection is used.

In live Sensor.cmd type LIGHTS at the permission prompt for that session.
Wait for a ship reading and the lights opt-in message. On PC 1 issue
"Ship lights on" or "Ship lights off". Each request checks the local
action list and tries the matching explicit action once. A game acceptance
is not visual confirmation. Check the HUD. If an order times out verify
before repeating. If unsupported, use manual controls. Close Sensor.cmd
to disarm. No other order changes the game. The crew drill and knowledge
features never move an alt or fill seats. Only run one sensor per role.

7    Voice, profiles and knowledge
-----------------------------------
Use an English speech pack and default recording device. Allow desktop
microphone access in Windows and use a headset. First test typed orders,
then Talk. Speech recognition runs through Windows PowerShell and
System.Speech. Audio on/off controls reply playback, not microphone access.
Optional global voice trigger: close Start.cmd and use Start-Hotkey.cmd
instead. Re-pair PC 2. Tap Ctrl+Alt+F9 once to request a listening turn
while the bridge tab stays open. Browser background throttling, sleeping
tabs and conflicting shortcuts may delay or block it. Use Talk if needed.
Spoken orders execute as recognized. Test with demo data before live use.

Select a card, open Edit selected crew member, change name, rank, style,
station or installed voice and save. Use unique single-word names. Avoid
command words. Use Add station for reserve roles. Saved profiles belong
to PC 1's browser. Drill state resets at reload. 12 stations are examples,
not 12 characters. Replies use style phrases and browser speech synthesis.

The local index works without a model. See Knowledge-Guide.txt for
standalone voice questions and optional Wiki or local Ollama lookup.
To use local summaries install Ollama on PC 1, then run
ollama pull llama3.1:8b
and enable the model option. Prices and calculations use direct lookup.

8    Privacy, scope and references
-----------------------------------
Trusted private LAN only. The host binds all interfaces in LAN mode.
Sensor exchanges use signatures and session codes. HTTP is unencrypted.
Anyone with the mirror URL can read status and recent orders. Never
forward ports, use public Wi-Fi or enter credentials. Close both consoles
when finished. Delete .sensor to remove sensor dependencies.
This separate prototype does not modify any repository or connect to RSI
accounts. Ship and actor fields use a custom protobuf field map based on
the community wire-format description. Commands and fields may change.

https://github.com/Sokren/sc-telemetry-deck/blob/main/docs/api/game-telemetry-api.md
https://github.com/Sokren/sc-telemetry-deck/blob/main/schema/sc_extrait.proto
https://robertsspaceindustries.com/en/tos
