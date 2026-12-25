# Builder 05 report: HUD and audio

The HUD, sound and mouse-pointer handling are built and in Studio. In the lead's first playtest the round marquee, points, ammo, perk icons, power status and game-over table worked. I have no report yet on how it sounds.

The volume and game-over fixes from that playtest are now installed in Studio, in Edit mode. The place has not been saved since, and nothing has been playtested since.

## Changes after the first playtest
1. **Volumes.** Three sounds were above 3. All 53 keys are now at 3 or less, and asset ids are unchanged.

   | Key | Volume | Extra gain | Loudness against before |
   |---|---|---|---|
   | `ambience` | 6 -> 3 | none | **half** |
   | `distant_creak` | 5 -> 3 | 1.7 | same |
   | `door_open` | 6 -> 3 | 2 | same |

   `gain` is a new optional manifest field: the engine puts an `AudioFader` after that one sound. The creak and door are 3D and never pass through the shared bus, so the bus stays at 1.
2. **Game-over line.** It now reads "You reached round N". With no round data the line is blank.

**There is no cap at 3.** Roblox's docs give 0 to 10 for `AudioPlayer.Volume` and `AudioFader.Volume`, and the measured level rose in proportion up to 6. The old values worked as designed, so this change only made the wind quieter: peak 0.09 instead of 0.18 with the filter at 420 Hz.

**Done after this report (by the coordinator):** the halving came from a volume cap that does not exist, so `ambience` now has `gain = 2` in `src` and Studio, which restores the old level. The table above shows the state before that. The loudest wind (0.24) plus the loudest single gun (0.55) is 0.79, under the limiter's 0.89.

## Playtest steps
Do these once Studio loads assets without HTTP 403 errors. In this pass only 2 of 53 sounds loaded (`ambience`, `distant_organ`).

1. **Sounds load.** Start Play and wait 15 seconds. Run the snippet below with `execute_luau`, `datamodel_type` = Client. Pass: no "not loaded" lines.
2. **Wind level.** Run it again during an intermission, standing still. Expect an `Ambience` peak of about 0.10 to 0.24. Then listen: wind should be audible but behind everything else. If not, adjust `gain` on the `ambience` line.
3. **Guns are not flattened.** Hold down fire with the Rattler (behind the Wheel Yard Gate) while the snippet runs. Pass: the `Bus` and `Ambience` peaks add up to less than 0.89. Above that, the limiter is turning the guns down.
4. **Door.** Buy the Wheel Yard Gate (750 points) standing next to it. Pass: loud, not distorted, and fading as you walk away.
5. **Creak.** Stand still for a few minutes; a distant sound plays every 16 to 36 seconds and the creak is one of five. Pass: heard, but clearly far off.
6. **Zombie voices and boards.** Let several zombies reach one barricade. Pass: groans and board sounds overlap without cutting off.
7. **Game over.** Die in round 1: "You reached round 1". Die again in round 3: "You reached round 3".
8. **Mouse pointer.** Hidden while playing; shown in the Esc menu; shown and free to move on the game-over screen.
9. **Reload.** Start a reload and switch weapon. Pass: no "reload finished" sound. A full reload does play it.
10. **Full ammo.** Buy ammo with a full weapon. Pass: "You don't need that right now".

```lua
local root = game:GetService("SoundService").MM_Audio
local out, taps, n, t = {}, {}, 0, os.clock()
for _, name in { "Ambience", "Bus", "Limiter" } do
	local a = Instance.new("AudioAnalyzer") a.Parent = root
	local w = Instance.new("Wire") w.SourceInstance = root[name] w.TargetInstance = a w.Parent = a
	taps[name] = { a = a, peak = 0, sum = 0 }
end
while os.clock() - t < 10 do
	for _, v in taps do v.peak = math.max(v.peak, v.a.PeakLevel) v.sum += v.a.RmsLevel end
	n += 1 task.wait()
end
for name, v in taps do v.a:Destroy() table.insert(out, ("%s peak %.3f rms %.4f"):format(name, v.peak, v.sum / n)) end
for _, p in root.Voices:GetChildren() do if not p.IsReady then table.insert(out, "not loaded: " .. p.Name) end end
return table.concat(out, "\n")
```

The snippet only measures 2D sounds and wind. 3D sounds (door, zombies, other players) do not pass through these points.

**Decision for the lead: sound quality.** I used only audio published by the official Roblox account (creator id 1), as instructed. The large licensed effects library belongs to a different account, `ProSoundEffects` (id 7462895450), so I left it out. As a result the guns, zombie voices, wind, distant music and heartbeat are stand-ins: official Roblox sounds re-pitched or cropped, picked by name and waveform. If you allow `ProSoundEffects`, only ids and playback values in `AudioManifest` need to change.

## Checks and results
| # | Check | Result |
|---|---|---|
| 1 | Compile, all 14 scripts | Pass. Hash of each matches `src` |
| 2 | Unit tests on clones, stand-in harness | 18 passed, 0 failed, on the installed code |
| 3 | Contract check: what I read from 01-04, plus my own tree and duplicate names | 81 checks, 0 missing |
| 4 | Layout: 9 screen sizes x 5 states, for off-screen panels, overlaps, and text that is cut off or too small | 45 layouts, 0 problems. The longest line was tested with a 20-letter name |
| 5 | Real controllers against simulated players, cloned game state and events; other builders' pieces missing at first, then arriving late | 81 of 82 passed, no errors logged. The failure (reload key missing from the hint) came from my cloned input action; the live one gives "PRESS R TO RELOAD". Rerun on the installed code with 50 checks, including game over in rounds 1 and 3: 50 passed |
| 6 | Audio ids with `GetProductInfo` | 42 of 42 ids (53 keys) exist, are audio, are by Roblox (id 1), and match the manifest name |
| 7 | Audio engine into an analyzer, silently | All sounds loaded in this unpublished place; all 28 two-dimensional cues tested gave signal; limits of 4 zombie voices and 12 emitters hold; emitters follow moving zombies |
| 8 | 3D falloff (10-100 studs) | Peak 0.56 at 15 studs, 0.15 at 60, 0 at 200 |

Checks 1, 2, 4 and 5 were rerun on the installed code after the post-playtest fixes. Checks 3, 6 and 8 were not. For check 7 only the voice and emitter limits were rerun, with most sounds unable to load; the new faders are wired correctly, but the door and creak could not be measured.

**Screenshots looked at:** laptop (play, title, spectating, game over), phone (play, downed, game over), small phone (downed), portrait (play), tablet (play), 3440x1440 (play, title). Desktop 1920x1080, 3840x1080 and the 800x600 window were measured but not looked at. These were fixed-size preview frames, not real devices.

## Your three requests
- **Mouse pointer:** hidden while Alive, Downed or SelfReviving in locked first person. Shown for Spectating, GameOver and any open Roblox menu. Roblox's docs say to use `MouseIconEnabled`, and its camera scripts only touch `MouseBehavior`, so nothing competes for it. First person pins the mouse to the centre, so the game-over panel has an invisible `Modal` button that frees it. Only the show/hide rule is tested; the Edit camera is not first person.
- **Cancelled reload:** the "done" sound plays only if the reload time has passed; a cancel stops the reload sound.
- **Shotgun:** all hits from one blast give one marker and one set of sounds, using the best result.

## Bugs found and fixed
- The downed message overflowed its box with long player names.
- Portrait messages covered the crosshair.
- On phones, touch buttons overlapped panels, and the red edge stopped short of the screen edge.
- Nearby zombie and board sounds cut each other off.
- A stuck zombie that 01 removes would have played a death cry.
- 03 also sends `AlreadyOwned` for full ammo and `Busy` for the Second Act limit, so I reworded both messages.

## DEVIATIONS
1. `MM_HUD` is saved with `Enabled = false` so it does not cover other builders' views; the client turns it on.
2. Tests are in `ReplicatedStorage.MM_UI.Tests`, because I own no ServerStorage folder.
3. "Being revived" is a proximity hint ("<name> is close enough to help", within 12 studs). No builder publishes revive progress.
4. At runtime each client creates its audio players and 12 small invisible emitter parts under `SoundService.MM_Audio`.
5. Included the optional touch buttons.
6. The game-over line gives the round reached, not rounds survived as the brief says.
7. A fourth teammate or beyond is not shown (design maximum is 4 players).

## RISKS to playtest
1. Sound is audible and balanced. Listen to guns, groans and wind first.
2. The HUD appears at first spawn (`CharacterAutoLoads` is off) and survives respawns.
3. The pointer: hidden in play, back in the Esc menu, and free to move at game over.
4. Touch buttons work with 02's bindings and clear Roblox's own jump button and thumbstick.
5. Crosshair is centred on phones with a notch.
6. Two clients: teammate rows, downed markers, other players' shots in 3D.
7. Automatic fire: the SMG and LMG have four overlapping copies of each shot.
8. Default health bar, backpack and emotes are hidden; chat and player list remain.
9. `build/BuildHud.luau` was run once. Later tweaks were made to both the file and the live HUD, but I did not rebuild from the file to compare.

## Settings only the user can change
- `Workspace.PlayerScriptsUseInputActionSystem = Enabled` (section 13).
- Consider `StarterGui.ScreenOrientation` = landscape. It is on Sensor now; portrait works but is cramped.

## SoundService properties
`DefaultListenerLocation`: Default -> Camera. Nothing else changed.

## Instances created
- `StarterGui.MM_HUD` (273 descendants): `Shade`, `Vignette`, `Touch` (`Fire`, `Aim`, `Reload`, `SwitchWeapon`, `Melee`, `Sprint`), and `Canvas` with `Marquee`, `Points`, `Perks`, `Ammo`, `Crosshair`, `HitMarker`, `Toasts`, `Downed`, `Spectate`, `TitleCard`, `GameOver`
- `ReplicatedStorage.MM_UI`: `AudioManifest`, `AudioLogic`, `AudioEngine`, `Format`, `HudLayout`, `HudView`, `Theme`, `DownedMarker` (BillboardGui), `Tests` (`Format_Test`, `AudioLogic_Test`, `PreviewHud`)
- `StarterPlayer.StarterPlayerScripts.MM_UIClient` with `Await`, `HudController`, `AudioController`
- `SoundService.MM_Audio`: `Output`, `Limiter`, `Bus`, `Ambience`, `Voices`, `Emitters`, `BusToLimiter`, `AmbienceToLimiter`, `LimiterToOutput`

## Files in `c:\Users\elirc\OneDrive\Pictures\robloxxombie\src\05-hud-audio\`
- `Theme.luau`, `Format.luau`, `HudLayout.luau`, `HudView.luau`, `AudioManifest.luau`, `AudioLogic.luau`, `AudioEngine.luau`
- `MM_UIClient\`: `init.client.luau`, `Await.luau`, `HudController.luau`, `AudioController.luau`
- `Tests\`: `Format_Test.luau`, `AudioLogic_Test.luau`, `PreviewHud.luau` (layout preview; usage is in its header)
- `build\`: `BuildHud.luau`, `BuildAudio.luau`
- `REPORT.md`

## Audio manifest
Every row passed: exists, audio, creator Roblox (id 1). `*` marks a stand-in. There are no silent slots. A sound that fails to load is skipped.

| Asset id | Name | Keys |
|---|---|---|
| 1516791621 | Rain Effect | ambience* |
| 15930255433 | Roblox_RetroFluteMusic_01 | distant_organ* |
| 16480577096 | Audio/Roblox_Pinball_8Bit_Tone_Loop_03 | distant_tune* |
| 16480570385 | Audio/Roblox_Pinball_Bumper_Low_Bells_05 | distant_bell, round_start_bell, game_over_bell |
| 365551881 | SlidingDoor | distant_creak*, door_open |
| 12222030 | HalloweenThunder.wav | distant_thunder, round_start |
| 13510352 | PiratePistolUse | gun_pistol*, gun_smg*, gun_lmg* |
| 3149249837 | Cannon_Explode | gun_rifle*, heartbeat* |
| 12222132 | Shoulder fired rocket.wav | gun_shotgun* |
| 12222170 | switch.wav | dry_fire |
| 13510737 | PiratePistolEquip | reload |
| 16480565620 | Audio/Roblox_Pinball_Flipper_Full_03 | reload_done |
| 17208323435 | Roblox GUI - Equip | weapon_switch |
| 28144268 | grimswipe1 | melee_swing_1 |
| 28144277 | grimswipe2 | melee_swing_2 |
| 10730819 | MaceNoise | melee_hit |
| 12222152 | splat.wav | hit_flesh |
| 16480549841 | Audio/Roblox_Pinball_Tiny_Button_Press_07 | hit_marker |
| 15675059323 | Roblox_UI_Bright_Click | hit_headshot |
| 16480570779 | Audio/Roblox_Pinball_Bumper_Low_Bells_03 | hit_kill |
| 12222242 | uuhhh.wav | zombie_groan_1*, zombie_death_1* |
| 12222058 | Kid saying Ouch.wav | zombie_groan_2*, zombie_death_2* |
| 79348298352567 | Official OOF Sound Effect | zombie_groan_3* |
| 9120031442 | Thunder With Lion Roar Searing Blast Growl 3 (SFX) | zombie_groan_4*, zombie_attack_1* |
| 96100733 | Craw5 | zombie_attack_2* |
| 10548112 | 2x4 Sound 2 | board_torn_1 |
| 17283613561 | Catapult Launch | board_torn_2 |
| 16211030 | CrossbowBoltThunk | board_repaired |
| 17283609606 | Catapult Load | door_latch |
| 16480560696 | Audio/Roblox_Pinball_Giant_Button_Press_02 | power_switch |
| 16480551414 | Audio/Roblox_Pinball_Startup_Mechanical_01 | power_startup |
| 162670150 | UFO Idle | power_hum |
| 16480549189 | Audio/Roblox_Pinball_Token_Insert_03 | purchase |
| 17208353912 | Roblox GUI - Negative | denied |
| 17208327798 | Roblox GUI - Aura | perk |
| 16480554151 | Audio/Roblox_Pinball_Scoreboard_Tally_Loop_01 | lucky_spin |
| 12222253 | victory.wav | lucky_result |
| 16480570609 | Audio/Roblox_Pinball_Bumper_Low_Bells_04 | round_end |
| 15675016548 | Roblox_UI_Piano_Hello | round_end_chord, game_over |
| 12222046 | hit.wav | player_hurt |
| 12221831 | bass.wav | downed |
| 17208361335 | Roblox GUI - Notification High | revived |
