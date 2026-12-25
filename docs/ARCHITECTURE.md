# MIDNIGHT MIDWAY - architecture (v1)

Working title: **Midnight Midway**. Co-op (1-4 players), first-person, round-based zombie survival in an abandoned carnival at night. The feel is classic round-based zombies; every name, logo, model, sound and line of text is original. No Call of Duty / Activision / Treyarch names, maps, perk names, jingles, or ripped assets, and nothing that imitates their logos or characters.

This file is the contract between seven builders who cannot talk to each other. If you build to the names, types, tags and attributes here, the parts fit. If something here is wrong or impossible, keep the names, build the closest working thing, and report it under DEVIATIONS. Do not silently change an interface.

Section map: 0 standing rules, 1 scope, 2 ownership, 3 instance tree, 4 shared state (attributes), 5 module APIs, 6 remotes and events, 7 tags and fixture contracts, 8 config tables, 9 map layout with coordinates, 10 art swap contract, 11 performance budgets, 12 how work is checked, 13 settings only the user can change.

---

## 0. Standing rules (apply to everyone)

Environment
- Studio instance id `1697cb36-5a13-4ab5-976e-481297c2f740` ("Place1", Edit mode, never saved, never published). Tools are `mcp__Roblox_Studio__*`; some are deferred, load them with ToolSearch.
- Project folder: the folder that holds `docs`, `art`, `src` and `tools`.
- The PC is short on memory (about 1.7 GB free of 31 GB) and Studio runs on integrated graphics (AMD Radeon 880M). Integrated graphics is also the game's performance target (section 11).

Shared Studio
- ONE Studio instance is shared by five builders. Only one playtest can run at a time, so builders must NOT start or stop playtests (`start_stop_play` is off limits). Check work in Edit mode (section 12). The lead runs playtests at review.
- Do not call `save_place`, `open_place`, `close_place`, `insert_asset`, `open_cloud_invoke`, `upload_image`, `store_image`, `request_permission_change`, `subagent`, or any `generate_*` tool (they create permanent assets or change shared state).
- Write only inside what section 2 says you own. Never rename, move, re-parent, or delete another owner's instance. Shared service roots (ReplicatedStorage, ServerScriptService, ...) already exist; you add only your own named children.
- Create instances with find-or-create inside ONE non-yielding `execute_luau` chunk (so two builders can never race on the same name), and never create duplicate names under one parent.
- Keep Studio responsive: bulk creation in chunks of at most ~200 instances per call with a `task.wait()` between chunks; no whole-place scans (`workspace:GetDescendants()`); scope queries to your own folders or to one template folder at a time. End each editing call with `ChangeHistoryService:SetWaypoint("<what>")`.
- Keep any single command or check to about a minute where the result stays reliable; run independent light checks together in one call; do not skip checks to save time.

Hard limits
- No publishing, no uploads, no Open Cloud writes, no permission changes. Uploaded assets are permanent on the user's account and need the user's explicit OK. Blender output stays as `.blend`, `.glb`, `.json` and preview `.png` files in the project folder. Gameplay must work with part-built placeholders behind the swap points in section 10.
- Do not turn on Server Authority (`Workspace.AuthorityMode`) or any other setting Roblox's guidance says to ask the user about (section 13). v1 uses server-validated remotes. List any setting you recommend in your report.
- Do not delete the template's content. If something must move out of the way, park it in `ServerStorage.MM_Parked` (owner: builder 04 only) and record it. Other builders do not touch template content at all.
- Do not insert third-party Creator Store models that contain scripts. (Builders insert no Creator Store models at all; audio asset ids are covered in brief 05.)
- Never put the user's name, email, or project details into requests to outside services.
- Roblox APIs change. Every Studio builder calls `list_roblox_skills` and `get_best_practices` first and loads what fits. Already known to matter:
  - Input Action System (`InputContext` / `InputAction` / `InputBinding`) instead of ContextActionService / UserInputService events for gameplay input.
  - Audio API (`AudioPlayer`, `AudioEmitter`, `AudioListener`, `AudioDeviceOutput`, `Wire`; set `AudioPlayer.Asset`) for new audio, not `Sound`.
  - `Player.Presence == Enum.PlayerPresence.Connected` before a player enters gameplay (not `PlayerAdded`).
  - R15 avatars and rigs now have `AnimationConstraint` joints, not `Motor6D`. Never look for Motor6D, never write C0/C1, never move rig attachments. Find joints by class and attachments by `FindFirstChild(name, true)`.
  - `UserInputService.PreferredInput` (and `InputAction.PreferredBinding`) for prompts and glyphs, not TouchEnabled / LastInputType.
  - `ProximityPrompt` is the engine's interaction system; all "hold to buy / repair / revive" interactions use it (no custom interact remotes).

Code rules (Studio builders)
- Luau, `--!strict` where practical. A ModuleScript must have NO side effects at require time (no connections, no waits, no instance creation). Work starts in `Module.Start()` called from the owner's single bootstrap `Main` script. This is what lets modules be required in Edit mode for checks.
- Cross-owner access at runtime is only through what sections 4-7 define, reached with `WaitForChild(name, 10)`; if the other owner's piece is missing, warn once and degrade (do not error the whole script).
- Streaming is on. Client code must use `WaitForChild` and CollectionService added/removed signals, never assume a workspace instance exists.
- Backup: the place has never been saved. Write every script's source to `src/<your-number>-<name>/<ScriptName>.luau` in the project folder first, then push it to Studio. Map build code goes to `src/04-map/build/`. After a Studio crash this is the only copy.

---

## 1. Scope

In v1
- First-person only, R15, 1-4 players. Game auto-starts when the first player is ready; a wipe ends the game, shows the result, and restarts.
- Rounds with scaling zombie count, health and speed. Zombies spawn outside the fence, tear boards off barricades, climb in, chase and hit players.
- Points for hits, kills and repairs. Buyable: 2 doors, 4 wall weapons (and their ammo), the Lucky Dip random-weapon crate, 4 perk machines. A power switch gates three of the perks and the powered lights.
- 7 hitscan weapons, two weapon slots, reload, aim-down-sights, sprint, melee.
- Downed and revive; bleed-out to spectator; return at the next intermission.
- HUD, 2D and 3D audio, night lighting and fog.
- Blender: three zombie skins, seven weapon models, prop models, with previews. Not imported into Studio in v1 (import = upload = needs the user's OK).

Cut from v1 (do not build)
- Power-up drops, weapon upgrade machine, grenades, special rounds, wonder weapons, the crate changing location, zombies rising inside the map, crawling or shooting while downed.
- Data stores, leaderboards, monetization, lobby/matchmaking, chat features, cosmetics.
- Touch controls are optional stretch (brief 02 and 05); keyboard+mouse and gamepad are required.

---

## 2. Ownership

| # | Builder | Owns (writes nowhere else) |
|---|---------|----------------------------|
| 01 | core-rounds-zombies | `ReplicatedStorage.MM_Core`, `ServerScriptService.MM_Core`, `ServerStorage.MM_Core`, `StarterPlayer.StarterPlayerScripts.MM_CoreClient`, `Workspace.MM_Zombies`; attributes on zombie models; the `Boards` attribute on barricades (decrement only) |
| 02 | weapons-combat | `ReplicatedStorage.MM_Weapons`, `ServerScriptService.MM_Weapons`, `ServerStorage.MM_Weapons`, `StarterPlayer.StarterPlayerScripts.MM_WeaponsClient`, `Workspace.MM_Fx`; StarterPlayer properties; Player attributes `Weapon1`, `Weapon2`, `ActiveSlot`; `Humanoid.WalkSpeed` / `JumpHeight` on player characters |
| 03 | economy-interactables | `ReplicatedStorage.MM_Economy`, `ServerScriptService.MM_Economy`, `ServerStorage.MM_Economy`, `StarterPlayer.StarterPlayerScripts.MM_EconomyClient`, `StarterPlayer.StarterCharacterScripts.Health`; `Players.CharacterAutoLoads`; Player attributes `Points`, `LifeState`, `DownedEndsAt`, `Perk_*`, `Kills`, `Headshots`, `Downs`, `Revives`; all ProximityPrompts; runtime attributes `Open` (doors) and `Boards` (increment and reset); show/hide of board, door-blocker, lid and lever parts |
| 04 | map-lighting | `Workspace.MM_Map`, `ServerScriptService.MM_Map`, `ServerStorage.MM_Parked`, every `Lighting` property and child, collision-group registration; the only builder allowed to touch template content (park, disable, tag) |
| 05 | hud-audio | `StarterGui.MM_HUD`, `ReplicatedStorage.MM_UI`, `StarterPlayer.StarterPlayerScripts.MM_UIClient`, `SoundService` properties and children |
| 06 | blender-zombies | `art/zombies/**` in the project folder. No Studio access. |
| 07 | blender-weapons-props | `art/weapons/**` and `art/props/**` in the project folder. No Studio access. |

Also: each Studio builder owns `src/<number>-<name>/` in the project folder. The lead owns `docs/` and `tools/`. Nobody edits `tools/run-blender.sh` or `tools/blender_wrap.py`. Nobody changes Workspace properties (Gravity 140, StreamingEnabled, AuthorityMode, ...).

---

## 3. Instance tree

Names are exact. `[n]` = owner. Everything listed is created in Edit mode so it exists before any playtest.

```
ReplicatedStorage
  MM_Core [01] (Folder)
    State (Configuration)                 -- attributes, section 4.1
    RoundConfig (ModuleScript)            -- pure functions + constants, section 8.1
    ZombieConfig (ModuleScript)           -- section 8.2
  MM_Weapons [02] (Folder)
    WeaponConfig (ModuleScript)           -- section 8.3
    ClientState (Configuration)           -- client-local attributes, section 4.4
    Inputs (Folder)
      PlayContext (InputContext)          -- actions, section 6.3
    Remotes (Folder)                      -- Fire, Reload, Switch, Melee, Sync, ShotFx, HitConfirm (section 6.1)
    ClientEvents (Folder)
      WeaponEvent (BindableEvent)         -- section 6.4
    Assets (Folder)
      <weaponId> (Model) x7               -- placeholder weapon models, swap point (section 10.2)
  MM_Economy [03] (Folder)
    State (Configuration)                 -- attributes, section 4.2
    EconomyConfig (ModuleScript)          -- section 8.4
    Remotes (Folder)
      Notify (RemoteEvent)                -- section 6.2
  MM_UI [05] (Folder)
    AudioManifest (ModuleScript)          -- key -> asset id table
    (client modules)

ServerScriptService
  MM_Core [01] (Folder)
    Main (Script), GameService, SpawnDirector, ZombieService, ZombieAI, ZombieVisuals (ModuleScripts)
  MM_Weapons [02] (Folder)
    Main (Script), WeaponService (ModuleScript), (helpers)
  MM_Economy [03] (Folder)
    Main (Script), Points, PlayerLife, Barricades, Doors, WallBuys, LuckyDip, Perks, Power (ModuleScripts)
  MM_Map [04] (Folder)
    MapRuntime (Script)                   -- collision groups, powered lights

ServerStorage
  MM_Core [01] (Folder)
    Signals (Folder)
      ZombieHit (BindableEvent)           -- section 6.5
    Assets (Folder)
      ZombieTemplate (Model)              -- placeholder R15 rig, section 10.1
      ZombieSkins (Folder)                -- empty in v1; swap point
    Tests (Folder)
  MM_Weapons [02] (Folder)   Tests (Folder)
  MM_Economy [03] (Folder)   Tests (Folder)
  MM_Parked [04] (Folder)                 -- parked template content

StarterPlayer
  (properties) [02]                        -- section 8.3 "Player movement"
  StarterPlayerScripts
    MM_CoreClient [01] (LocalScript)       -- optional zombie client polish
    MM_WeaponsClient [02] (LocalScript + child ModuleScripts)
    MM_EconomyClient [03] (LocalScript)
    MM_UIClient [05] (LocalScript + child ModuleScripts)
  StarterCharacterScripts
    Health [03] (Script)                   -- replaces Roblox's default regen script

StarterGui
  MM_HUD [05] (ScreenGui)

Workspace
  MM_Map [04] (Folder)                     -- section 7 and 9
    Barricades, ZombieSpawns, Doors, WallBuys, Perks, PlayerSpawns, Partitions, Blockers, Lights, Dressing (Folders)
    LuckyDip (Model), PowerSwitch (Model), SpectatorCam (Part)
  MM_Zombies [01] (Folder)                 -- live zombies only
  MM_Fx [02] (Folder)                      -- server-visible effects if any (third-person weapon models live on characters)

Lighting [04], SoundService [05]
```

---

## 4. Shared state (attributes)

State is published as attributes and read by anyone; each attribute has exactly one writer. Readers use `GetAttribute` + `GetAttributeChangedSignal`. This is the main coupling mechanism: it needs no cross-owner requires and replicates to clients for free.

### 4.1 `ReplicatedStorage.MM_Core.State` (writer: 01)

| Attribute | Type | Meaning |
|-----------|------|---------|
| `Phase` | string | `"Waiting"` (nobody in game), `"Intermission"`, `"InRound"`, `"GameOver"` |
| `Round` | number | 0 until the first round starts |
| `GameId` | number | starts 0; +1 every time a new game begins. **Everyone resets their per-game state when this changes.** |
| `ZombiesAlive` | number | live zombies |
| `ZombiesRemaining` | number | alive + still to spawn this round |
| `PhaseEndsAt` | number | `workspace:GetServerTimeNow()` time when Intermission/GameOver ends, else 0 |

Flow (01 drives it):
1. `Waiting` until at least one player has a non-nil `LifeState` (03 sets it once `Presence == Connected`).
2. New game: `GameId += 1`, `Round = 0`, then `Phase = "Intermission"` (first intermission 12 s, later ones 10 s). Set `GameId` before `Phase`.
3. `Round += 1`, `Phase = "InRound"`. Before spawning, wait (max 15 s) until some player is `"Alive"`.
4. Round ends when `ZombiesRemaining == 0` -> back to 2's Intermission step without changing GameId.
5. Wipe: while `InRound`, no player has `LifeState` `"Alive"` or `"SelfReviving"` for 1 continuous second -> `Phase = "GameOver"` for 12 s, zombies stop and are removed, then a new game (step 2). If no players remain -> `Waiting`.

### 4.2 `ReplicatedStorage.MM_Economy.State` (writer: 03)

| Attribute | Type | Meaning |
|-----------|------|---------|
| `PowerOn` | boolean | false at game start |
| `Zone_Midway` | boolean | always true |
| `Zone_WheelYard` | boolean | true once `Door_WheelYard` is open |
| `Zone_BackLot` | boolean | true once `Door_BackLot` is open |

If this instance is missing, readers treat Midway as open and everything else as closed/off.

### 4.3 Player attributes

| Attribute | Type | Writer | Meaning |
|-----------|------|--------|---------|
| `LifeState` | string or nil | 03 | nil = not ready yet; `"Alive"`, `"Downed"`, `"SelfReviving"` (solo perk revive in progress), `"Spectating"` |
| `DownedEndsAt` | number | 03 | server time of bleed-out while Downed, else 0 |
| `Points` | number | 03 | current points |
| `Kills`, `Headshots`, `Downs`, `Revives` | number | 03 | per-game stats |
| `Perk_SecondAct`, `Perk_StrongmanTonic`, `Perk_JitterFizz`, `Perk_BarkersBrew` | boolean | 03 | owned perks |
| `Weapon1`, `Weapon2` | string | 02 | weapon ids, `""` = empty slot |
| `ActiveSlot` | number | 02 | 1 or 2 |

Rules that follow from these:
- Zombies (01) target and damage only players whose `LifeState == "Alive"`.
- Zombies damage players with `humanoid:TakeDamage(n)` on the character's Humanoid, nothing else. 03 guarantees the character never actually dies: health reaching 0 becomes Downed (section 5.3).
- 02 disables firing, reloading, melee and the viewmodel, and sets movement speed to 0, whenever the local player's `LifeState ~= "Alive"`; the server rejects weapon remotes in that state.
- 02 reads `Perk_JitterFizz` (reload time x0.5) and `Perk_BarkersBrew` (fire interval x0.75) on the server when timing reloads and validating fire rate, and on the client for feel.
- 02 resets a player to the starter loadout when `GameId` changes and when that player's `LifeState` goes `"Spectating"` -> `"Alive"`.

### 4.4 `ReplicatedStorage.MM_Weapons.ClientState` (writer: 02's client, locally only)

Client-set attributes do not replicate; each client has its own values. The HUD (05) reads them.

| Attribute | Type |
|-----------|------|
| `WeaponId`, `WeaponName` | string |
| `Mag`, `MagSize`, `Reserve` | number |
| `Reloading`, `Aiming`, `Sprinting` | boolean |
| `SpreadDegrees` | number (current hip spread, for the crosshair) |

### 4.5 Zombie model attributes (writer: 01)

`ZombieType` (`"Walker"`), `Variant` (1-3), `State` (`"Spawning"`, `"ToBarricade"`, `"Breaching"`, `"Chasing"`, `"Attacking"`, `"Dead"`), `BarricadeId` (string). Tag `MM_Zombie` while alive; removed at death.

### 4.6 Fixture attributes changed at runtime

- Barricade `Boards` (number 0..`MaxBoards`): 01 decrements when a zombie tears a board; 03 increments on repair and sets it back to `MaxBoards` on `GameId` change. Server-side only, single-threaded, so no race.
- Door `Open` (boolean): 03.

---

## 5. Module APIs

Only these cross owner lines. Dependency direction: 02 requires 01's `ZombieService`; 03 requires 02's `WeaponService`; 01 requires nobody. No cycles.

### 5.1 `ServerScriptService.MM_Core.ZombieService` (01)

```lua
export type DamageInfo = {
    weaponId: string,        -- "melee" for melee
    headshot: boolean,
    melee: boolean,
    hitPart: BasePart?,
    hitPosition: Vector3?,
}
export type DamageResult = { applied: boolean, killed: boolean, healthLeft: number }

function ZombieService.Start(): ()
-- amount is the final damage (caller has already applied head multiplier).
-- Returns applied=false if zombie is not a live zombie. Fires Signals.ZombieHit when applied.
function ZombieService.Damage(zombie: Model, amount: number, attacker: Player?, info: DamageInfo): DamageResult
-- Any descendant of a live zombie -> that zombie model, else nil.
function ZombieService.GetZombieFromPart(part: Instance): Model?
function ZombieService.GetAlive(): { Model }
function ZombieService.KillAll(): ()
```

### 5.2 `ServerScriptService.MM_Weapons.WeaponService` (02)

```lua
function WeaponService.Start(): ()
-- Puts the weapon in an empty slot, else replaces the active slot; full ammo; switches to it.
-- false + reason if the id is unknown, the player has no character, or already holds it.
function WeaponService.GiveWeapon(player: Player, weaponId: string): (boolean, string?)
function WeaponService.HasWeapon(player: Player, weaponId: string): boolean
-- weaponId nil = every weapon held. false if nothing was refilled.
function WeaponService.RefillAmmo(player: Player, weaponId: string?): boolean
function WeaponService.GetLoadout(player: Player): { slots: { string }, active: number }
function WeaponService.ResetLoadout(player: Player): ()   -- starter weapon only
```

### 5.3 `ServerScriptService.MM_Economy` (03) - used by 03 itself; listed so others know the behaviour

```lua
-- Points
function Points.Get(player: Player): number
function Points.Add(player: Player, amount: number, reason: string): ()
function Points.TrySpend(player: Player, amount: number, reason: string): boolean

-- PlayerLife guarantees:
--  * Players.CharacterAutoLoads = false; characters are loaded by PlayerLife at PlayerSpawn points.
--  * A player gets LifeState only after Presence == Connected.
--  * Character parts are in collision group MM_Player.
--  * Health 100 (250 with Strongman Tonic). No damage for 5 s -> regenerate to full over ~2 s.
--  * Health <= 0 never kills: the player becomes "Downed" (or "SelfReviving"), perks are lost.
--  * Downed: bleed-out after 30 s -> "Spectating" (character removed). Revive = teammate holds the prompt 3 s
--    (1.5 s if the reviver has Second Act). Revived players get 2 s of damage immunity.
--  * On every Phase change to "Intermission": Downed players are revived, Spectating players respawn Alive.
--  * On GameId change: everyone respawns Alive with EconomyConfig.StartPoints and no perks.
function PlayerLife.GetState(player: Player): string?
```

---

## 6. Remotes, input and events

### 6.1 `ReplicatedStorage.MM_Weapons.Remotes` (02). Server checks are mandatory.

| Name | Dir | Payload | Server checks |
|------|-----|---------|---------------|
| `Fire` (RemoteEvent) | C->S | `{ weaponId: string, origin: Vector3, shots: { { dir: Vector3, part: BasePart?, pos: Vector3? } } }` | types and sizes of every field; `LifeState == "Alive"`; weaponId is the active weapon; mag > 0 (then decrement by 1 per trigger pull); fire interval respected (allow 15% early); not reloading; `#shots == Pellets`; origin within 12 studs of the character's head; each `dir` is unit-length and within spread tolerance of the first; if `part` is given it must belong to a live zombie (`ZombieService.GetZombieFromPart`), `pos` within 10 studs of that part, within weapon range of origin, and a server raycast origin->pos against the static world (zombies and characters excluded) must not be blocked. Then `ZombieService.Damage`. |
| `Reload` (RemoteEvent) | C->S | `weaponId: string` | Alive; active weapon; mag not full; reserve > 0; not already reloading. Server owns the timer (ReloadTime x perk), then moves ammo. |
| `Switch` (RemoteEvent) | C->S | `slot: number` | Alive; slot is 1 or 2 and not empty; cancels a reload. |
| `Melee` (RemoteEvent) | C->S | `target: Model?` | Alive; cooldown 0.7 s; target is a live zombie within 7.5 studs of the character and within 70 degrees of its facing, with nothing between them that would stop a bullet (`BulletCast.swingReaches`, the same cast as `Fire`; through narrow gaps between boards a swing may miss where a careful shot gets through). Then `ZombieService.Damage` with `melee = true`. |
| `Sync` (RemoteEvent) | S->owner | `{ slots: { { id: string, mag: number, reserve: number } }, active: number, reloadEndsAt: number }` | sent after give, refill, reload, switch, reset, and whenever the server rejects a shot |
| `ShotFx` (RemoteEvent) | S->other clients | `shooter: Player, weaponId: string, origin: Vector3, ends: { Vector3 }` | - |
| `HitConfirm` (RemoteEvent) | S->shooter | `{ { pos: Vector3, headshot: boolean, killed: boolean } }` | - |

Rate limit every C->S remote per player (drop, do not kick, when over 30 calls/s).

### 6.2 `ReplicatedStorage.MM_Economy.Remotes.Notify` (03), S->C only

`Notify:FireClient(player, kind, data)` or `FireAllClients(kind, data)`.

| kind | data | to |
|------|------|----|
| `"Denied"` | `{ reason: "NotEnoughPoints" \| "NoPower" \| "AlreadyOwned" \| "Busy" \| "NotAlive", cost: number? }` | buyer |
| `"Purchased"` | `{ what: "Door" \| "Weapon" \| "Ammo" \| "Perk" \| "LuckyDip", id: string, cost: number }` | buyer |
| `"LuckyDipResult"` | `{ weaponId: string }` | buyer |
| `"PerkGained"` / `"PerksLost"` | `{ perkId: string }` / `{}` | that player |
| `"PowerOn"` | `{ by: Player }` | all |
| `"DoorOpened"` | `{ doorId: string, by: Player }` | all |
| `"PlayerDowned"` / `"PlayerRevived"` / `"PlayerBledOut"` | `{ player: Player, by: Player? }` | all |

There are no client->server economy remotes. Every purchase, repair and revive is a `ProximityPrompt.Triggered` handled on the server, which re-checks: player `LifeState == "Alive"`, distance from the character to the prompt's part <= `MaxActivationDistance + 4`, points, and fixture state.

ProximityPrompt settings (03 creates them at runtime under each fixture's `PromptPart`): `KeyboardKeyCode = F`, `GamepadKeyCode = ButtonX`, `RequiresLineOfSight = false`, `MaxActivationDistance = 9`, `Exclusivity = OnePerButton`, default style. `ActionText` is the verb ("Open gate"), `ObjectText` is the price ("750 points").

### 6.3 Input (02): `ReplicatedStorage.MM_Weapons.Inputs.PlayContext`

`InputContext`, `Priority = 2000`, `Sink = true`, created in Edit mode with these Bool `InputAction` children, each with a `KeyboardBinding` and `GamepadBinding` (`InputBinding`):

| Action | Keyboard/mouse | Gamepad |
|--------|----------------|---------|
| `Fire` | MouseLeftButton | ButtonR2 |
| `Aim` | MouseRightButton | ButtonL2 |
| `Reload` | R | ButtonB |
| `SwitchWeapon` | Q | ButtonY |
| `Melee` | V | ButtonR3 |
| `Sprint` | LeftShift | ButtonL3 |

Interact is F / ButtonX through ProximityPrompt, so no action for it. Optional touch (stretch): if `PlayerGui.MM_HUD.Touch` contains GuiButtons named exactly like the actions, 02 adds a `TouchBinding` at runtime with `UIButton` set to that button. Other builders read `InputAction.PreferredBinding` for glyphs but never connect gameplay to these actions.

### 6.4 `ReplicatedStorage.MM_Weapons.ClientEvents.WeaponEvent` (BindableEvent, fired by 02's client, client-side only)

`WeaponEvent:Fire(name: string, data: table)`. Consumers (05) must ignore unknown names.

| name | data |
|------|------|
| `"Fire"` | `{ weaponId: string }` (local player's shot) |
| `"RemoteFire"` | `{ weaponId: string, player: Player, position: Vector3 }` (someone else's shot) |
| `"DryFire"` | `{ weaponId: string }` |
| `"ReloadStart"` / `"ReloadEnd"` | `{ weaponId: string, duration: number? }` |
| `"Equip"` | `{ weaponId: string }` |
| `"Melee"` | `{ hit: boolean }` |
| `"Hit"` | `{ headshot: boolean, killed: boolean, position: Vector3 }` (server-confirmed) |

### 6.5 `ServerStorage.MM_Core.Signals.ZombieHit` (BindableEvent, fired by 01)

`ZombieHit:Fire(attacker: Player?, zombie: Model, info: DamageInfo, result: DamageResult)` after every applied `ZombieService.Damage`. 03 listens to award points and stats. (Tables passed through BindableEvents are copied; treat as read-only data.)

Things observed without any event: round changes (`State.Round`), zombie spawn/death (tag `MM_Zombie` added/removed), zombie attack (`State` attribute becomes `"Attacking"`), board torn or repaired (`Boards` changes), local damage (own `Humanoid.Health` drops), points gained (own `Points` delta), power (`PowerOn`).

---

## 7. Tags and fixture contracts

Builder 04 builds the fixtures; 01 and 03 bind behaviour to them by tag at runtime. Nobody hardcodes map coordinates in gameplay code. Every fixture is a Model with `ModelStreamingMode = Persistent`, parented directly under its folder in `Workspace.MM_Map`.

Common children of every fixture Model:
- `Root` - PrimaryPart. Part 1x1x1, Anchored, Transparency 1, CanCollide false, CanQuery false, CanTouch false. Position: on the ground at the fixture's centre. `Root.CFrame.LookVector` = the fixture's FRONT (defined per fixture below).
- `PromptPart` - Part 1x1x1, Anchored, Transparency 1, CanCollide/CanQuery/CanTouch false, about 3.5 studs above the ground where the player's eyes are when using it. 03 parents ProximityPrompts here.
- `Visual` - Model holding all visible placeholder parts (Anchored). The Blender swap replaces the contents of `Visual` only (section 10.3).

| Tag | On | Attributes (set by 04 in Edit) | Extra children |
|-----|----|-------------------------------|----------------|
| `MM_Barricade` | Model in `Barricades`, named `Barricade_<Id>` | `BarricadeId` (string), `Zone` (string), `MaxBoards` = 6, `Boards` = 6 | `Root` LookVector points INTO the play area. `Root` has Attachments `Inside` at local (0, 0, -5) and `Outside` at local (0, 0, 4), both on the ground plane. `Boards` (Folder): `Board1`..`Board6`, Parts across the opening, Anchored, CanCollide true, group Default. `PlayerClip`: invisible Part filling the opening, CanCollide true, CanQuery false, collision group `MM_PlayerClip`. `Visual` = the frame around the opening. Clear opening: 7 wide, 7 tall. `PromptPart` 2.5 studs inside the opening. |
| `MM_ZombieSpawn` | Part in `ZombieSpawns`, named `ZSpawn_<BarricadeId>_<n>` | `BarricadeId`, `Zone` | Invisible, non-colliding, CanQuery false. Centre 3 studs above walkable ground, outside the fence. A zombie must be able to walk a straight unobstructed line from it to its barricade's `Outside` attachment. Two per barricade. |
| `MM_Door` | Model in `Doors`, named `Door_<Zone>` | `DoorId` (string), `UnlocksZone` (string), `Cost` (number), `DisplayName` (string), `Open` = false | `Blocker` (Model): every part that blocks the way. 03 opens the door by setting each BasePart under `Blocker` to CanCollide false, CanQuery false, Transparency 1 (and restores on reset). `Visual` = static frame. `PromptPart` in the middle of the opening; usable from both sides. Opening 12 wide. |
| `MM_WallBuy` | Model in `WallBuys`, named `WallBuy_<weaponId>` | `WeaponId` | `Root` LookVector points at the buyer (out from the wall). `Visual` = a 5 x 3 chalkboard sign with the weapon name and price. |
| `MM_PerkMachine` | Model in `Perks`, named `Perk_<PerkId>` | `PerkId` | Front faces the buyer. `Visual` = 4 W x 7.5 H x 3 D cabinet in the perk's colour, containing a Part `Glow` tagged `MM_Powered`. |
| `MM_LuckyDip` | Model `LuckyDip` | `Cost` = 950 | Front faces the buyer. `Visual` = 6 W x 3 H x 3 D crate with a separate Part `Lid` (03 tilts it open). `Root` has Attachment `DisplayPoint` at local (0, 4.5, 0). |
| `MM_PowerSwitch` | Model `PowerSwitch` | - | Front faces the user. `Visual` contains a Part `Lever` (03 tilts it). |
| `MM_PlayerSpawn` | Part in `PlayerSpawns`, named `PlayerSpawn<n>` | `Index` 1..4 | Invisible, non-colliding. Centre 3 studs above ground. LookVector = facing at spawn. |
| `MM_SpectatorCam` | Part `SpectatorCam` | - | Invisible. Its CFrame is the spectator camera view (high over the Midway, looking down at it). |
| `MM_Powered` | any Light, or any BasePart, under `MM_Map` (and template lights 04 chooses) | optional `OnColor` (Color3) on parts | 04's `MapRuntime` turns these on when `PowerOn` is true: `Light.Enabled = true`; parts become Material Neon (and `OnColor`). Off at game start and on reset. |

Collision groups (04 registers them in Edit mode; `MapRuntime` re-registers idempotently at server start; others assign by name inside `pcall`):

| Group | Assigned by | Collides with |
|-------|-------------|---------------|
| `MM_Player` | 03, all player character parts | Default, MM_Zombie, MM_PlayerClip. Not MM_Player. |
| `MM_Zombie` | 01, all zombie parts | Default, MM_Player. Not MM_Zombie, not MM_PlayerClip. |
| `MM_PlayerClip` | 04, invisible player-only walls | MM_Player only. |

Bullets: 02's raycasts must pass through anything with `CanQuery = false`. 04 sets `CanQuery = false` on every invisible wall (PlayerClip, perimeter clip) so players can shoot zombies outside the fence. Solid invisible blockers that must also stop zombies and the navmesh (the Big Top fill) stay in group Default with CanCollide true and CanQuery false.

Zombie route (01): spawn at a `MM_ZombieSpawn` whose `Zone` is open -> walk straight to its barricade's `Outside` -> if `Boards > 0`, tear one board every `BoardTearTime` (at most 2 zombies tear at one barricade; others wait behind) -> when `Boards == 0` walk straight to `Inside` -> then chase players with PathfindingService. Board parts block zombies physically while present (03 makes Board<i> visible and collidable for i <= Boards).

---

## 8. Config tables

Each lives in its owner's ModuleScript and is copied here so everyone agrees. Owners may tune values marked (tunable) but not names or shapes.

### 8.1 `MM_Core.RoundConfig` (01)

```lua
RoundConfig.FirstIntermission = 12
RoundConfig.Intermission = 10
RoundConfig.GameOverTime = 12
RoundConfig.HardMaxAlive = 18
function RoundConfig.zombieHealth(round: number): number
    -- 100 + 80*(round-1) for round <= 10; after that x1.1 per round, rounded.  r1=100 r5=420 r10=820 r11=902
function RoundConfig.zombieTotal(round: number, players: number): number
    -- floor((6 + 2.5*round) * (1 + 0.5*(players-1))), capped at 120.  solo: r1=8 r5=18 r10=31
function RoundConfig.maxAlive(players: number): number
    -- min(HardMaxAlive, 10 + 2*players)  -> 12, 14, 16, 18
function RoundConfig.spawnInterval(round: number): number
    -- max(0.6, 2.2 - 0.12*round) seconds between spawns
function RoundConfig.speedTier(round: number, roll: number): string
    -- roll in [0,1). "Sprint" if round >= 8 and roll < min(0.4, (round-7)*0.08);
    -- else "Run" if roll < clamp((round-2)*0.15, 0, 0.9); else "Walk"
```

### 8.2 `MM_Core.ZombieConfig` (01)

```lua
ZombieConfig.Speeds = { Walk = 7, Run = 13, Sprint = 17 }      -- player walk 14, sprint 20
ZombieConfig.AttackRange = 4.5
ZombieConfig.AttackDamage = 34          -- changed from 50 after the first playtest: three hits from 100 health
ZombieConfig.MinDownSeconds = 1.5       -- fastest possible time from full health to down; HitGrace is calculated from it
ZombieConfig.AttackWindup = 0.35
ZombieConfig.AttackCooldown = 1.2
ZombieConfig.BoardTearTime = 1.6
ZombieConfig.MaxTearersPerBarricade = 2
ZombieConfig.RepathInterval = 0.6          -- per zombie, staggered
ZombieConfig.StuckSeconds = 8              -- no progress -> remove and re-queue
ZombieConfig.CorpseSeconds = 1.5
ZombieConfig.Variants = 3
ZombieConfig.Animations = {                -- UNVERIFIED ids; 01 verifies in Edit, lead verifies in playtest
    Walk = "rbxassetid://616168032", Run = "rbxassetid://616163682", Idle = "rbxassetid://616158929", -- Run: the config uses the walk clip 616168032 until 616163682 loads on clients (HTTP 403)
    Attack = "rbxassetid://522635514",
    FallbackWalk = "rbxassetid://507777826", FallbackRun = "rbxassetid://507767714", FallbackIdle = "rbxassetid://507766388",
}
```

**Hits from dogs and bosses.** Every melee enemy goes through `HitTurns`. The rules and a code example are in `src/01-core/REPORT.md`. Decided by the coordinator:
- Dogs queue like zombies (`Ask`). A boss does not queue: when its wind-up starts, it calls `Reserve` for its target and everyone else in the slam area. Queuing in a crowd left it with about 4 slams a minute instead of 13.
- The two hardest hits that can reach one player must total under 100: at most 65 for a boss next to zombies, or 49 each if two such attackers can meet.
- Boss wind-ups last at least 1.7 s. Every enemy is stepped every server step.


### 8.3 `MM_Weapons.WeaponConfig` (02)

```lua
export type WeaponDef = {
    Id: string, Name: string, Class: "Pistol"|"Rifle"|"SMG"|"Shotgun"|"LMG",
    Damage: number, HeadMultiplier: number, Pellets: number,
    RPM: number, Auto: boolean, MagSize: number, ReserveMax: number, ReloadTime: number,
    HipSpread: number, AimSpread: number,   -- degrees
    Range: number,                          -- studs
    Cost: number?,                          -- wall price; ammo costs half, rounded up to 50
    InLuckyDip: boolean, Length: number,    -- model length in studs
}
WeaponConfig.Starter = "ticket_puncher"
WeaponConfig.Melee = { Damage = 120, Cooldown = 0.7, Range = 6.5 }
WeaponConfig.Weapons = { [id] = WeaponDef }
```

| Id | Name | Class | Dmg | Head x | Pellets | RPM | Auto | Mag | Reserve | Reload s | Hip / Aim deg | Range | Cost | Lucky Dip | Length |
|----|------|-------|-----|--------|---------|-----|------|-----|---------|----------|---------------|-------|------|-----------|--------|
| `ticket_puncher` | Ticket Puncher | Pistol | 25 | 2.0 | 1 | 300 | no | 8 | 80 | 1.5 | 1.2 / 0.3 | 300 | - (starter) | no | 1.4 |
| `midway_carbine` | Midway Carbine | Rifle | 60 | 2.5 | 1 | 240 | no | 10 | 100 | 2.2 | 1.5 / 0.15 | 400 | 600 | yes | 4.0 |
| `rattler_smg` | Rattler | SMG | 28 | 1.8 | 1 | 720 | yes | 32 | 192 | 2.0 | 2.5 / 0.8 | 220 | 1000 | yes | 2.6 |
| `ringmaster_12` | Ringmaster 12 | Shotgun | 30 | 1.2 | 8 | 70 | no | 6 | 48 | 3.0 | 5.0 / 3.5 | 70 | 1200 | yes | 3.8 |
| `coaster_ar` | Coaster AR | Rifle | 40 | 2.0 | 1 | 600 | yes | 30 | 210 | 2.4 | 2.0 / 0.4 | 350 | 1500 | yes | 3.6 |
| `high_striker` | High Striker | Pistol | 200 | 2.0 | 1 | 110 | no | 6 | 60 | 2.8 | 1.5 / 0.2 | 300 | - | yes | 1.8 |
| `calliope_lmg` | Calliope | LMG | 45 | 2.0 | 1 | 520 | yes | 80 | 320 | 5.0 | 3.0 / 1.2 | 350 | - | yes | 4.4 |

Player movement (02 sets StarterPlayer properties in Edit and drives speed at runtime): `CameraMode = LockFirstPerson`, `EnableMouseLockOption = false`, `CharacterWalkSpeed = 14`, `CharacterUseJumpPower = false`, `CharacterJumpHeight = 4.5`. Speeds: walk 14, sprint 20 (forward only, cancels on fire/aim/reload), aiming 8, not Alive 0.

### 8.4 `MM_Economy.EconomyConfig` (03)

```lua
EconomyConfig.StartPoints = 500
EconomyConfig.Points = { Hit = 10, Kill = 50, HeadshotKill = 90, MeleeKill = 120, Repair = 10 }
EconomyConfig.RepairPointsCapPerRound = 50          -- per player
EconomyConfig.LuckyDip = { Cost = 950, SpinTime = 4, PickupTime = 10 }   -- weapon pool = WeaponConfig entries with InLuckyDip, minus what the buyer holds
EconomyConfig.Life = { MaxHealth = 100, RegenDelay = 5, BleedOut = 30, ReviveTime = 3, SelfReviveTime = 6, ReviveImmunity = 2 }
EconomyConfig.Perks = {
    SecondAct      = { Name = "Second Act Soda",  Cost = 1500, SoloCost = 500, NeedsPower = false, Color = Color3.fromRGB(40, 190, 180) },
    StrongmanTonic = { Name = "Strongman Tonic",  Cost = 2500, NeedsPower = true,  Color = Color3.fromRGB(200, 40, 40) },
    JitterFizz     = { Name = "Jitter Fizz",      Cost = 3000, NeedsPower = true,  Color = Color3.fromRGB(190, 210, 40) },
    BarkersBrew    = { Name = "Barker's Brew",    Cost = 2000, NeedsPower = true,  Color = Color3.fromRGB(230, 130, 30) },
}
```

Perk effects: Second Act = revive others in half the time; when playing solo, going down starts a 6 s self-revive (`LifeState = "SelfReviving"`, zombies ignore the player) and consumes the perk, at most 3 buys per game. Strongman Tonic = max health 250. Jitter Fizz = reload time x0.5. Barker's Brew = fire interval x0.75. All perks are lost when downed. Doors: Wheel Yard 750, Back Lot 1000 (the door's `Cost` attribute is authoritative).

---

## 9. Map layout (real coordinates)

The template is a carnival on an island. The playable area is the sunken fenced plaza: ground is Terrain at y = 9.2-10.5, enclosed by a ring of `OB_Fence_15_a` models (16 long, tops at y = 16) at y = 12 under `Workspace.Architectural.Fence`. Axes used below: "west" = -X, "east" = +X, "north" = -Z, "south" = +Z.

Landmarks (measured)
- Template `SpawnLocation` (-305, 9.2, 58), size 12x1x12. Kept.
- Ball platform (wooden stage): centre (-363, 11, 73), radius 24.5, top y = 12.5, rope rail, one stair at (-337, 12, 67), ramp at (-393, 10, 70). Walkable.
- Big Top: one MeshPart `OB_Bigtop_fabric_a`, centre (-335, 28, -9), footprint roughly x -396..-284, z -58..46. Closed tent, but its collision is hollow in places and **PathfindingService currently routes over its roof**. It must be sealed (below).
- Lighthouse slide: x -438..-402, z 0..40, entry arch at (-410, 18, 31).
- Booths (11 x 13 x 9): (-439, 16, 113), (-381, 16, 129), (-382, 16, 26).
- Carousel: centre (-339, 142), base radius ~25, canopy radius 35 above y = 20.
- Ferris wheel supports: x -432..-396, z 120..156.
- Welcome arch and ramp top (the big ramp descends west from here): arch at x = -450, z 47..87; ramp deck `rampTop` at x < -448, top y ~ 6-10.
- East stairs `OB_Stair_Stone_a` at (-252, 15, 112): runs along X from the plaza (x = -268, y 10.3) up to the village (x = -236, y 21); opening onto the plaza is z 105..119.
- Fence ring vertices (centres, clockwise from the west): (-444,1) (-438,-11) (-426,-19) (-414,-28) (-406,-40) (-397,-52) (-387,-63) (-374,-71) (-360,-73) (-345,-73) (-331,-70) (-317,-65) (-307,-55) (-301,-41) (-293,-29) (-285,-16) (-282,-2) (-285,13) (-288,27) (-285,41) (-282,56) (-279,70) | gap | (-269,94) (-260,103) | stairs | (-260,122) (-273,129) (-296,137) (-304,144) (-306,159) (-314,171) (-327,179) (-340,185) (-355,188) (-369,185) (-384,182) (-398,180) (-412,174) (-426,168) (-438,160) (-447,148) (-450,134) (-453,120) (-453,109) | open west side z 4..109 with a few fences from the nested fence folders and the arch |.

Zones

| Zone | Area | Notes |
|------|------|-------|
| `Midway` (start) | x -448..-268, z 20..106, plus the south-east corner x -304..-268, z 106..137 | spawn, the stage, welcome arch, east stairs |
| `WheelYard` | south of the partition: z 106..188, x -453..-304 | carousel, Ferris wheel, Lucky Dip |
| `BackLot` | north-west: the triangle between the lighthouse, the north-west fence and the tent (x -444..-392, z -52..14) plus the alley behind the tent (x -392..-308, z -72..-44) | power switch at the far end |

New structure (04 builds; "target" positions may move up to 6 studs to fit the ground and props, names never change; 04 reports final values)

| Item | Target | Detail |
|------|--------|--------|
| `Partitions/Partition_South` | polyline (-452,106) -> (-304,106) -> (-304,137) | weathered hoarding, 12 tall, 1.5 thick, ends meet the fence ring |
| `Doors/Door_WheelYard` | (-304, 10, 121), passage along X | in the x = -304 leg; `Cost` 750, `UnlocksZone` "WheelYard", DisplayName "Wheel Yard Gate" |
| `Partitions/Partition_BackLot` | (-448,20) -> (-437,18) | west fence line to the lighthouse wall |
| `Doors/Door_BackLot` | (-396, 9.6, 14), passage along Z | fills the 16-stud gap between the lighthouse (x = -403) and the tent rim (x = -389); `Cost` 1000, `UnlocksZone` "BackLot", DisplayName "Back Lot Gate" |
| `Blockers/BigTop` | tent footprint | solid invisible fill so neither players nor the navmesh can enter or cross the tent |
| `Blockers/Perimeter` | whole fence ring + closures | invisible `MM_PlayerClip` wall to y = 40; visible closures (hoarding, wagons, crates) for the open west side z 4..47 and z 88..109, the nook gap (-282,77)..(-269,86), and around the arch |

Barricades (each replaces one fence segment or fills one opening; the replaced fence model is parked, not deleted)

| Id | Zone | Target (x, ground y, z) | Inside direction | Zombie spawns (x, ground y, z) |
|----|------|-------------------------|------------------|--------------------------------|
| `M1` Main Gate | Midway | (-446, 9.8, 68) under the arch | +X | (-470, 6.8, 60), (-472, 6.3, 76) on the ramp deck |
| `M2` Stair Gate | Midway | (-268, 10.3, 112) at the foot of the east stairs | -X | (-244, 19.4, 110), (-238, 21.5, 116) at the top of the stairs |
| `M3` West Fence | Midway | (-448, 11.5, 34) | +X | (-466, 12.4, 30), (-466, 12.4, 40) |
| `W1` South Fence | WheelYard | (-355, 10.3, 188) fence #(-355,188) | -Z | (-360, 9.2, 200), (-374, 9.2, 198) |
| `W2` East Fence | WheelYard | (-304, 10, 144) fence #(-304,144) | -X | (-286, 9.2, 150), (-282, 9.2, 142) |
| `W3` Wheel Fence | WheelYard | (-450, 10, 134) fence #(-450,134) | +X | (-468, 7.7, 130), (-468, 7.7, 138) |
| `B1` Alley Fence | BackLot | (-345, 9.4, -73) fence #(-345,-73) | +Z | (-350, 9.4, -84), (-362, 9.2, -82) |
| `B2` Corner Fence | BackLot | (-426, 10, -19) fence #(-426,-19), yaw 23 deg | toward (+0.39, 0, +0.92) | (-446, 9.9, -28), (-452, 9.9, -14) |

Other fixtures

| Item | Zone | Target (x, ground y, z) | Front faces |
|------|------|-------------------------|-------------|
| `PlayerSpawn1..4` | Midway | (-312, 10, 50), (-298, 10, 50), (-312, 10, 66), (-298, 10, 66) | -X (toward the stage) |
| `WallBuy_midway_carbine` | Midway | (-284, 10, 62) against the east fence | -X |
| `WallBuy_ringmaster_12` | Midway | (-350, 10, 105) on the north face of Partition_South | -Z |
| `WallBuy_rattler_smg` | WheelYard | (-410, 10, 107.5) on the south face of Partition_South | +Z |
| `WallBuy_coaster_ar` | BackLot | (-370, 9.3, -46) free-standing by the tent | -Z |
| `Perk_SecondAct` | Midway | (-290, 10, 80) | -X |
| `Perk_StrongmanTonic` | WheelYard | (-345, 11, 176) back to the south fence | -Z |
| `Perk_JitterFizz` | BackLot | (-420, 9.2, -8) back to the lighthouse | -Z |
| `Perk_BarkersBrew` | BackLot | (-352, 9.8, -67) back to the north fence | +Z |
| `LuckyDip` | WheelYard | (-378, 9.6, 140) behind the booth | +Z |
| `PowerSwitch` | BackLot | (-314, 9.3, -58) on a generator shed at the alley's east end | -X |
| `SpectatorCam` | - | about (-300, 70, 130) looking at (-360, 10, 70) | - |

Template content 04 changes (recorded with attributes, see brief 04): the three ball-minigame scripts are disabled (`ServerScriptService.ListenForReset`, `ServerScriptService.ProcessTargetHit`, `ReplicatedStorage.ListenForTargetHit`); fence models under barricades are parked; lighting values are changed with the originals saved as attributes. `ServerScriptService.AddAtRuntime` stays (it adds far-out world-edge blockers).

---

## 10. Placeholder-to-Blender swap contract

Nothing from Blender enters Studio in v1. The game runs on placeholders that have the same names, sizes, pivots and facing as the Blender models, so that a later import (with the user's OK) is a visual swap with no code change.

Blender pipeline (installed and tested by the coordinator)
- Blender 5.3.1, Microsoft Store build. Its `blender.exe` cannot be started directly (access denied) and the launcher discards stdout, so art builders MUST use the tested runner from the Bash tool:
  `tools/run-blender.sh <timeout-seconds> <script.py> <log-file> [script args...]`
  It runs headless with factory settings, writes prints and tracebacks to the log file (a successful script ends the log with `SCRIPT_OK`), and returns exit 0 on success, 3 on a Python error, 124 on timeout, 75 if another run held the lock for 300 s. Script args arrive as `sys.argv[2:]`. It allows one Blender at a time, so the two art builders take turns automatically. Neither art builder edits the runner or `tools/blender_wrap.py`.
- Render previews with **CYCLES on the CPU only** (`cycles.device = "CPU"`, low samples, small images). EEVEE hung for over 4 minutes and WORKBENCH hit a 20 s limit on this PC; use neither.
- GLB export works. Starting Blender takes about 28 s per run while an export takes under 1 s, so each run should do several things (build, export, render several angles or models). Keep one run to about a minute and split longer renders into separate runs.
- Memory is tight (about 1.7 GB free): scenes and textures stay light, all geometry procedural, no downloads.
- Files: `art/zombies/{scripts,logs,blend,glb,previews}` (06); `art/weapons/...` and `art/props/...` with the same subfolders (07).

Shared conventions
- Blender scene: unit scale 1.0, **1 Blender unit = 1 stud**. Do not convert to metres. (A glTF in "metres" arrives in Studio at 1 m = 1 stud, so this lands at the right size.)
- Blender axes: **+Z up, +Y forward** (the way a zombie faces, a muzzle points, or the usable front of a prop points), +X = the model's right. glTF export with +Y up. This maps Blender (x, y, z) to Roblox (x, z, -y), so Blender +Y forward becomes Roblox -Z = `LookVector`. Each sidecar JSON records one asymmetric feature to verify this at import.
- Studio's importer re-centres each mesh's pivot on its bounding box and usually drops empties. So positions that matter (attachments, part placement) are carried by the **sidecar JSON** in Roblox axes and studs, and by the parts' assembled positions, not by object origins.
- Per-mesh limit in Roblox is 20,000 triangles; our budgets are far lower (below). Triangulated, watertight, no n-gons, one material per mesh object, at most one small texture per asset (palette or atlas, embedded in the GLB).

### 10.1 Zombie

Placeholder (01): `ServerStorage.MM_Core.Assets.ZombieTemplate`, an R15 rig made with `Players:CreateHumanoidModelFromDescription(HumanoidDescription, Enum.HumanoidRigType.R15)` (measured: 15 MeshParts + HumanoidRootPart, 15 `AnimationConstraint` joints, 4.0 W x 5.18 H x 1.16 D, HipHeight 2.19), tinted per variant, remove its `Animate` LocalScript. Animations are played on its Animator, so the skin needs no skeleton.

Swap point (01): `ZombieVisuals.Apply(rig: Model, variant: number)`. If `ServerStorage.MM_Core.Assets.ZombieSkins["Variant" .. variant]` exists (a Model of 15 MeshParts named like the R15 parts, assembled in rest pose), it clones each MeshPart, welds it to the same-named rig part keeping the assembled offset, and sets the rig part's Transparency to 1. Otherwise the placeholder look stays. Hit detection always uses the rig parts.

Blender zombie (06): 15 separate mesh objects named exactly `Head`, `UpperTorso`, `LowerTorso`, `LeftUpperArm`, `LeftLowerArm`, `LeftHand`, `RightUpperArm`, `RightLowerArm`, `RightHand`, `LeftUpperLeg`, `LeftLowerLeg`, `LeftFoot`, `RightUpperLeg`, `RightLowerLeg`, `RightFoot`. Rest pose: standing, arms straight down, feet on Blender z = 0, centred on x = y = 0, facing +Y. Each object must enclose the matching rig box below within +-25% per axis and overlap its neighbours by ~0.1 at joints with rounded caps (the parts rotate rigidly about the joints).

R15 rig boxes in **Blender coordinates** (centre x, centre y, centre z; size x, y, z), feet at z = 0. Left = -X.

| Part | Centre (x, y, z) | Size (x, y, z) |
|------|------------------|----------------|
| Head | (0, 0, 4.59) | 1.16, 1.16, 1.18 |
| UpperTorso | (0, 0, 3.21) | 1.94, 1.00, 1.70 |
| LowerTorso | (0, 0, 2.21) | 1.99, 1.00, 0.40 |
| Left/RightUpperArm | (-/+1.5, 0, 3.37) | 1.00, 1.00, 1.24 |
| Left/RightLowerArm | (-/+1.5, 0, 2.78) | 1.00, 1.00, 1.12 |
| Left/RightHand | (-/+1.5, 0, 2.16) | 0.98, 1.03, 0.32 |
| Left/RightUpperLeg | (-/+0.5, 0, 1.58) | 0.99, 0.97, 1.36 |
| Left/RightLowerLeg | (-/+0.5, 0, 0.80) | 0.99, 0.97, 1.30 |
| Left/RightFoot | (-/+0.5, 0, 0.16) | 1.01, 1.00, 0.31 |

Joint centres (Blender z): neck 4.0, waist 2.4, shoulders 3.8, elbows 3.1, wrists 2.3, hips 2.0, knees 1.2, ankles 0.3.
Budget: <= 6,000 triangles per zombie, Head <= 1,500, any other part <= 500. One palette/atlas texture <= 256 x 256 (512 max). Variants: `carny`, `clown`, `patron` = Variant1, 2, 3.

### 10.2 Weapons

Placeholder (02): `ReplicatedStorage.MM_Weapons.Assets.<weaponId>` Model:
- `Handle` = PrimaryPart, invisible 0.4 cube, at the right-hand grip point. `Handle.CFrame.LookVector` = muzzle direction, `UpVector` = up.
- Attachments on `Handle`: `Muzzle` (barrel tip), `Sight` (the point the eye lines up with when aiming, looking forward), `LeftGrip` (support hand), `Eject` (optional).
- `Visual` (Model): visible parts welded to `Handle`; all CanCollide false, CanQuery false, CanTouch false, Massless, CastShadow false. Overall length along LookVector = `Length` from section 8.3.
- The same model is cloned for the first-person viewmodel, the third-person hand weapon, wall-buy signs and the Lucky Dip preview. Swap = replace `Visual`'s contents and move the attachments to the sidecar JSON's values.

Blender weapon (07): `art/weapons/glb/<weaponId>.glb` + `<weaponId>.json`. Origin (0,0,0) = grip point; muzzle along +Y; up +Z; total length along Y = `Length`. At most 3 mesh objects: `<weaponId>_Body`, `<weaponId>_Mag`, `<weaponId>_Action`. Empties `ATT_Muzzle`, `ATT_Sight`, `ATT_LeftGrip`, `ATT_Eject`, with the same positions written to the JSON in Roblox axes. Budget <= 2,500 triangles per weapon, texture <= 256 x 256.

### 10.3 Props

Placeholder (04): the `Visual` Model inside each fixture (section 7). Swap = replace `Visual`'s contents; named moving parts (`Lid`, `Lever`, `Glow`, `Board1..6`) keep their names.

Blender props (07): `art/props/glb/<name>.glb` + JSON. Origin at ground centre, usable front toward +Y.

| Prop | File | Size W x H x D (studs) | Separate objects | Tri budget |
|------|------|------------------------|------------------|-----------|
| Perk machine | `perk_machine` (+ 4 palette variants) | 4 x 7.5 x 3 | `Body`, `Glow` | 3,000 |
| Lucky Dip crate | `lucky_dip` | 6 x 3 x 3 | `Body`, `Lid` (hinge on the back top edge) | 1,500 |
| Barricade board | `board_a`, `board_b`, `board_c` | 7.5 x 1.0 x 0.3 | - | 100 each |
| Barricade frame | `barricade_frame` | 16 x 8 x 1, opening 7 x 7 | - | 600 |
| Power switch | `power_switch` | 2.5 x 4 x 1 | `Body`, `Lever` | 800 |
| Wall-buy sign | `wallbuy_sign` | 5 x 3 x 0.3 | - | 300 |
| Gate (door blocker) | `gate` | 12 x 9 x 1 | - | 800 |

---

## 11. Performance budgets (target: integrated graphics, low memory)

| Thing | Budget |
|-------|--------|
| Zombies alive | 12 / 14 / 16 / 18 for 1-4 players, never more than 18 |
| Zombie cost | R15 rig only (no accessories); `CastShadow` false on hands, feet and lower limbs; no per-zombie lights or particles; corpses removed within 1.5 s; name and health display off |
| Zombie AI | one path computation per zombie at most every 0.6 s, staggered across frames; straight-line `MoveTo` when the target is in line of sight; no per-frame loops per zombie on Heartbeat (use one manager loop) |
| New map parts (all of `MM_Map`) | <= 900 BaseParts, no runtime CSG, no SurfaceAppearance, built-in materials only |
| Lights added by us | <= 40 Light instances total, Range <= 40; **shadow-casting lights (`Shadows = true`) <= 6** at any time; muzzle flash = one pooled PointLight, no shadows |
| Particles | <= 12 emitters in the map, Rate <= 20 each; weapon/impact effects pooled |
| Tracers / impacts | pooled; <= 24 tracers and <= 30 impact marks alive |
| Audio | <= 12 3D emitters playing at once, <= 4 zombie voices at once; no per-zombie AudioPlayer that plays continuously |
| HUD | one ScreenGui, no per-frame layout work except crosshair/viewmodel-driven values |
| Remotes | attribute writes and remotes at most ~15 per second per player |
| Blender | scenes procedural and light; textures <= 512 x 512; previews Cycles CPU, <= 32 samples, <= 960 x 540 |

Atmosphere fog (04) is part of the budget: the night fog should hide everything past ~250 studs.

---

## 12. How work is checked

Builders, in Edit mode only:
1. Compile check every script you own in one call: `loadstring(script.Source, script:GetFullName())` returns nil + message on a syntax error (confirmed working in this Studio's `execute_luau`).
2. Require a `:Clone()` of each side-effect-free ModuleScript and assert its shape and pure functions (config tables, formulas, validators).
3. Contract check: a snippet that walks your own tree and asserts every name, class, tag and attribute this file lists for you.
4. Leave unit-test cases for your pure logic as ModuleScripts in your `ServerStorage.MM_<Owner>.Tests` folder (each returns `function(t) ... end` using `t.test(name, fn)` and `t.expect.equal/near/truthy/falsy/throws/deepEqual`). The lead runs them in Play.
5. `PathfindingService:CreatePath():ComputeAsync` works in Edit mode here; use it for route checks. `screen_capture` (Edit) for visual checks.

The lead, at review: reads `src/`, runs the tests and playtests (solo, then multi-client), checks every row of sections 4-7 against the place, and checks the budgets in section 11.

---

## 13. Settings only the user can change (do not change these; recommend in your report)

- `Workspace.PlayerScriptsUseInputActionSystem = Enabled` (scripts can neither read nor write it; needed for our `PlayContext` to sink default bindings cleanly).
- Game Settings: max players 4; avatar type R15.
- Server Authority (`Workspace.AuthorityMode = Server`) - recommended later for anti-cheat; v1 does not depend on it.
- Character Controller Library (Avatar Settings > Movement) - Roblox's recommended movement system; v1 keeps sprint in one small module so it can move to an ability later.
- Animation Graph for zombies (built by the user in the Graph Editor) - later; v1 plays plain tracks.
- Saving the place to a file (first save needs the Save As dialog) and any asset upload (permanent on the account).
