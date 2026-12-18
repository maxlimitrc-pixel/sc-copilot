# SC Copilot 0.3 research record

Reviewed December 18, 2026. This is independent software. No vendor
application, profile, paid voice, model, private social data or login
is included. No application was installed from either vendor.

## Spooner Systems

[Spooner Systems](https://systems.citizenspooner.com/) showed 0.1.65.
The Windows archive did not complete here. I read the public GitHub
README and LICENSE linked by the publisher, at the revision labeled
8547ba9. The README describes an invited beta. Its licence restricts
redistribution and use of its bundled assets. The project supplies a
viewer and social features. I found no documented public data feed for
importing its users or a party into this application.

| Observed feature | Data method described | SC Copilot implementation |
|---|---|---|
| Flight, vehicle, vitals, instrument panels | Game telemetry | Independent local stream readers, voice reports and inspector |
| Group membership, player status, squadrons | Opt-in server sessions | Two independently paired sensors on the home network |
| Group ships and crew | Pilot and party data | Separate PC labels even when ships match, no inferred owners |
| Contracts, progress and rewards | Live state plus separate reference data | Current mission fields only, no guessed rewards |
| Equipment, reputation and crafting | Logs, game data and manual input | Manual materials and blueprint checklist only |
| Refinery completion | Terminal OCR, logs and manual entry | Local time estimates entered by the user |
| Rock signatures, laser setup, cargo | Game files, OCR and calculations | No OCR or invented rock data. Existing marker tracking only |
| Bind search, controller profiles and clash detection | Local input configuration | No key file changes or imported control profiles |
| Parties, org operations, rank access and beacons | Social account and server | No connection to the vendor's social server |
| Attitude visualization | Estimated from flight information | No inferred pitch, roll, bearing to another player or ammunition |

Party location is build-dependent. A reported location label does not
supply a navigable path, precise coordinates or line of sight.

## HCS VoicePacks

- [Star Citizen product range](https://www.hcsvoicepacks.com/collections/star-citizen)
- [Event Horizon crew assignments](https://www.hcsvoicepacks.com/products/helix-star-citizen)
- [Ship voice and categories](https://www.hcsvoicepacks.com/products/mainframe-star-citizen)
- [Telemetry, routes and missions](https://www.hcsvoicepacks.com/products/event-horizon-plus)
- [Physical control integration](https://www.hcsvoicepacks.com/collections/star-citizen/products/streamdeck-connector)
- [Third-party policy](https://www.hcsvoicepacks.com/pages/commercial-third-party)

Public features evaluated include multi-voice stations, named responders,
spoken warnings, navigation, mission briefings, throttle and grouped
ship commands. The Star Citizen products use VoiceAttack. HCS requires
written permission for third-party integration. Purchasing a pack alone
does not provide that developer permission. This build uses original
commands, browser speech, optional local Q&A and editable voice aliases.
It never loads HCS files or calls VoiceAttack. No automatic routes,
throttle, docking, targeting or simulated key sequences are implemented.

## Data interface and limits

[Community API observations](https://github.com/Sokren/sc-telemetry-deck/blob/main/docs/api/game-telemetry-api.md)
and [field numbers and types](https://github.com/Sokren/sc-telemetry-deck/blob/main/schema/sc_extrait.proto)
informed the independent wire representation. The two schema files here
serve different roles. wire.proto is the numeric sensor decoder.
readings.proto supports the original lights and capabilities messages.
Field labels and enum descriptions are maintained separately in fields.json.
The CSV counts each repeated path once. The implementation limits each
repeated group to 64 entries and text fields to 180 characters. Unknown
fields, nonfinite or sentinel numbers and absent values are ignored.
A summary is a selection, not a second independent source. Events expire.
A frame can omit fields. A field surviving briefly in cache is not proof
of the current state. Public build notes report some PTU versions with no
active stream. Do not treat schema support as a working live connection.

[RSI terms](https://robertsspaceindustries.com/en/tos) apply separately.
No publisher approval is claimed. Leave optional control off if uncertain.
The user-provided SC Copilot PDF sections 6 and 7 remain the static
reference. They are not independently audited live prices or patch data.

## 0.4 knowledge and attribution

Coverage.csv lists all 16 requested source URLs and both user references.
Index totals count records, including multiple shop offers for a single
product. This is retrieval from a 2026-12-18 snapshot, not model training.
The 4.10.3-LIVE.13165946 Wiki API data and selected Erkul build 13220821
cards are distinct snapshots. No claim of full coverage or live accuracy.
The Wiki item endpoint returned 12,793 rows across 64 pages with 12,733
distinct UUIDs. Duplicates were removed. Some content is unreleased or
has multiple variants. The historical spreadsheets include only selected
factual entries and do not preserve graphical layouts, full instructions,
hidden sheets or embedded media. See the original workbooks for context.

- [Star Citizen Wiki contributors](https://starcitizen.tools/) and the
  [Star Citizen Wiki public game API](https://api.star-citizen.wiki/).
  Names, game facts and measurements selected, reformatted and grouped.
  Optional article introductions credit the individual page and contributors.
  [Wiki licensing](https://starcitizen.tools/Star_Citizen_Wiki:Copyrights).
- [UEX public API](https://uexcorp.space/api/documentation/). Values are
  community snapshots. No affiliation or live availability implied.
- [Mining head catalog](https://scminer.rocks/data/mining-heads),
  [Ore by location](https://scminer.rocks/data/ore-by-location),
  [PeaceFrog Rock Breaker](https://rockbreaker.peacefroggaming.com/),
  [Band Hopper](https://bandhopper.peacefroggaming.com/).
- ChrisGBG reference workbooks, including Wikelo component data credited
  to WayfinderDrax. The fourth workbook is Star Citizen Tools.
- Other sources and original links are provided per result and in Coverage.csv.

Personal evaluation build. No third-party accounts, HCS files, credentials,
vendor executables or ship models included. Check current permissions
and source licences before any public or commercial distribution.
