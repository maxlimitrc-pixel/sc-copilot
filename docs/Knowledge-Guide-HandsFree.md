# SC Copilot 0.4 — Knowledge Guide (Hands-Free Edition)

*December 18, 2026 • Personal-use prototype*

## Start Nova Hands-Free

Press once per session after setup.

**Ctrl + Alt + N** — Wait for "Copilot ready." Then speak.

## One-Time Setup on Your Headset PC

1. Extract `SC-Copilot-0.4-HandsFree.zip` into a permanent folder you can write to. Leave about 100 MB free for the search index.
2. Install 64-bit Python 3.12 with the Windows `py` launcher. Set up English speech recognition, select your default microphone and headphones, and allow desktop apps to use the mic.
3. Double-click `Install-Nova-Hotkey.cmd` in the extracted folder. Look for the **SC Copilot Nova** shortcut on your desktop.

## Try a First Conversation

Press **Ctrl + Alt + N** before launching the game. The first launch builds the index. Leave the console running in the background. After the ready message, try these lines one at a time, waiting for each reply:

- "Nova, what is the cargo capacity of the Prospector?"
- "Nova, where can I rent it?"
- "Nova, repeat."
- "Nova, stop listening."

The last phrase closes the listener. While it runs, Windows continuously listens for speech. Begin each request with **Nova** or **Copilot**. Recognition can miss a request or activate by mistake.

This shortcut keeps Wiki and Ollama off. Nova answers questions and reads available reports. It does not control the ship.

## Voice Settings and Shortcuts

### Choose a Different Listening Mode

For the default hands-free setup, use page 1. To change lookup settings or use a key for each question, first say "Nova, stop listening." Then open `Flight-Voice.cmd` and choose one option.

- **Hands-free.** Type `WAKE` and press Enter. Start each request with Nova or Copilot.
- **Push-to-talk.** Press Enter at the mode prompt. Tap `Ctrl+Alt+F8` once per question, wait for the cue and speak without a wake word. You can release the keys immediately.

### Answer the Two Lookup Prompts

Press Enter twice to keep both options off. No paid API is required.

- **Wiki.** Enter `Y` to send unresolved questions and explicit Wiki requests to starcitizen.tools. This can include the subject from your last question. Avoid speaking private information.
- **Ollama.** Enter `Y` to use a local `llama3.1:8b` model if available. Summaries can introduce errors. For numbers, keep direct answers enabled by declining this option.

### Manage the Startup Shortcut

If nothing happens, try the shortcut before opening the game. You can also double-click `Nova.cmd` to start hands-free mode and see any errors.

To change the keys, right-click **SC Copilot Nova** on the desktop. Open Properties → Shortcut, select the shortcut key field, press your preferred combination and click Apply.

To remove the hotkey, delete the desktop shortcut. If you move the program folder, delete the old shortcut and run `Install-Nova-Hotkey.cmd` from the new folder.

## Ask Across Topics

In hands-free mode, start each phrase with **Nova** or **Copilot**. A slash separates requests. Wait for the answer before asking the next one.

- What is the DPS of Attrition five? / Where can I buy it?
- What quantum drive does the Polaris use? / Where can I buy it?
- What is the cargo capacity of the Prospector?
- Compare Gladius and Arrow.
- What is the maximum speed of the F7A Hornet Mark Two?
- Red Wind missions. / Next result. / Source.
- Omnisky III Cannon blueprint. / Where can I buy it?
- Wikelo Golem. The supplied Wikelo data is historical.
- Where is Daymar? / What can I mine on Daymar?
- Where can I sell raw Gold? / Value 32 SCU Gold.
- Where can I rent a Prospector?
- Scan 17140. / Where can I mine Quantainium in Stanton?
- Quantum travel within a system. / Gateway jump.
- Wiki piracy. Requires the online option. The Wiki returns a short article introduction, not necessarily a solution to a specific problem.

### Follow-Up Questions

A follow-up refers to one recent subject, not a complete conversation. Use exact variant names and repeat a noun if several things were named.

A top search match is not a guarantee. Use **Next result** or the browser's source filter for ambiguity. The assistant cannot know unreported stock, future patches, live enemy positions or what another player intends.

Say "Nova, clear subject" to start fresh or "Nova, source" to check a search result.

## Mining Examples

Say **Nova** before each spoken request in hands-free mode, including your reply if Nova asks for resistance.

### Rock Mass and Resistance

"Can my Helix one break a twelve thousand kilogram rock?"

The assistant should ask for base resistance. Say "Resistance 25 percent."

Or "Which heads can break a 12000 kg rock at 25 percent resistance?"

Include Prospector or MOLE to restrict standard head classes. Name one head and explicitly say adjusted resistance if the scan has already included that laser. Omit adjusted only for base resistance. A head's resistance modifier applies once. Avoid combining multiple numbers in one phrase except mass, head type and resistance.

### How the Estimate Works

The estimate uses one stock laser at optimal range, with no modules, gadgets or teamwork.

**Estimated ceiling in kg = 5 × maximum power × (1 − effective resistance ÷ 100)**

**Effective resistance = base resistance × (1 + head modifier ÷ 100)**

This is a calculator model, not a game-tested guarantee. The browser lists the candidates and source links. Size alone cannot prove a fit.

The 14 profiles include special Golem and Hyun equipment. The general comparison is not a shopping list for a particular ship. The separate SCMiner catalog can quote different solo limits. The query uses Wiki laser values and the PeaceFrog calculation, not those headline limits.

### Reading a Scan

Signature scans test 1–12 identical objects. Mixed clusters and overlapping signatures require visual verification. Abundance estimates are not coordinates or a guarantee of finding a deposit.

## Search and Maintenance

### Dashboard and Ship Reports

You can run this without the two-PC dashboard. For game readings start `Start.cmd` and pair the sensors separately as described in `START-HERE.txt`. Flight-Voice can read Fleet report, Main ship report, Alt medical report, Main mission report and Alt navigation report from that local session. Other report types are power, flight, shields and marker. Without the server these reports say offline. Flight-Voice does not send game inputs.

The original browser Talk feature and `Ctrl+Alt+F9` are separate. Avoid opening two listeners at the same time. Browser and voice sessions keep separate short-term context. Flight-Voice uses the Windows default speaker voice. Browser crew personalities remain available on the bridge.

### Search and Price Updates

Run `Demo.cmd` alone for a synthetic dashboard test. Type "Ask" before a question on the bridge. Expand **Knowledge base** for filters, a local model toggle, online fallback and evidence. Ask is always a read-only lookup. The browser's original action controls are separate.

Close the app and run `Refresh-Prices.cmd` periodically. This updates UEX terminal, item and ship price, commodity, rental and yield records only. UEX dates are source record modification dates. Markets may change and supply, demand, profit, cargo space and fees are not guaranteed. Value is gross, calculated using the highest matching stored sell price. No automatic scheduled updates. The other data is a bundled snapshot.

A new build should be extracted in its own folder. To repair a broken index, close the app and rename `SC-Index.sqlite`, then restart. This rebuilds from the ZIP snapshot and removes later price refreshes.

## Troubleshooting

If you hear no ready message, check the Windows sound devices, English recognizer and desktop microphone permissions. Close duplicate sessions. If a shortcut conflicts, restart and choose `WAKE`. Windows may miss fictional names or numbers. The terminal prints recognized questions.

To isolate a speech issue, open a terminal in this folder and run:

```
py -3 flight_voice.py --text
```

For the offline acceptance test run:

```
py -3 Verify-Knowledge.py
```