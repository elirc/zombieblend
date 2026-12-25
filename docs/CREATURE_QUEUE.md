# Creature queue: demon dogs and bosses

Goal, in the user's words: "continue making more zombie boss and different size and shaped demon dogs, change up the art style periodically, go until there are dozens of assets for each, start a queue of agents to build them in blender as space/compute permits". Earlier they asked for them to be "large and slower moving".

The queue runs in waves. Each wave has its own art style, 4 dogs and 4 bosses. Six waves make 24 new dogs and 24 new bosses, on top of the first set (dogs Cinderjowl and Stakejaw; bosses The Grand Cacophony and the giant humanoid).

## Rules for every asset

**Files.** Work only in your own asset folders: `art/hounds/<wave>/<asset>/` or `art/bosses/<wave>/<asset>/`, each with `scripts`, `logs`, `blend`, `glb`, `previews`. The shared kit is `art/kit/` (read its README first). Don't edit the kit, other assets, `tools/`, or anything in Studio. If the kit has a bug, work around it in your own folder and report it.

**Known fault.** Sharp creases can leave a sculpted mesh not watertight. If the kit's check reports that, the working repair is in `art/zombies/scripts/zlib_common.py` and `zsdf.py`; copy it into your own folder. Three finished dogs already share one stance (Cinderjowl, Stakejaw, Double Bill, see `art/hounds/previews/silhouette_40_studs.png`), so give new dogs clearly different legs, backs and outlines.

**Running Blender.** Only through `tools/blender-queue.sh <timeout> <script.py> <log> [args]`. Allow at least 180 s, because the PC is often busy. Exit 75 means no slot was free, so try again. Exit 74 means the disk is nearly full, so stop and report. Render with Cycles on the CPU only. Starting Blender takes about 30 s, so sculpt with the kit's plain-Python preview first and make each Blender run do several things. Never stop a process you didn't start. The PC is shared with the user, Studio and other builders, so run one heavy job at a time per agent.

**Saving.** The user asked for every asset to be saved as soon as it is made. Save the `.blend`, `.glb` and JSON at each usable stage, not only at the end, and never leave finished work only in a temporary folder. Before reworking a creature that already has a `.glb`, copy its `.blend`, `.glb`, JSON and `hero.png` into `versions/v1/` (then `v2`, and so on) in its asset folder. Never delete or overwrite an older version or anyone else's asset. A creature that doesn't work out still gets kept, with a short `NOTE.md` saying what is wrong.

**Technical contract**
- 1 Blender unit = 1 stud, +Z up, faces +Y (Roblox -Z), feet at z = 0, centred on x = y = 0. One material and one embedded texture per asset.
- Dogs: at most 4,500 triangles (XL 6,000), texture 512. Bosses: at most 15,000 triangles and 3,000 per mesh, texture 1024.
- Rigid named parts, watertight, with rounded overlaps at joints. Separate objects for each moving part, each breakable armour piece, any weapon, each glowing area (`Glow_<name>`) and each weak spot (`Weak_<name>`).
- JSON sidecar: joints (name, parent, position in Roblox axes and studs, safe rotation limits), sizes, triangle counts, size class, weak spots, one asymmetric feature for checking orientation, and keyframe clips that game code can play directly. Dogs: `walk`, `bite`, `howl`, `death`. Bosses: `walk`, two attacks, `stagger`, `death`. Every attack needs `hitTime`, `hitPoint` and `hitRadius` (the radius around `hitPoint` in which a player is hurt). A second blow in the same clip is listed the same way. `hitReach` is only the forward distance from the centre, so game code must not use it as a radius. The Waxworks creatures have no `hitRadius` yet.
- Movement is heavy and slow, with long wind-ups that players can read.

**Size classes.** Shoulder height for dogs: S 2 to 3 studs, M 3.5 to 4.5, L 5 to 5.5, XL 6.5 to 9. S, M and L must fit a 7 x 7 opening (at most 3.5 wide and 6.5 tall overall). XL is arena only. Bosses are 9 to 14 studs tall and at most 9 wide, because the gates are 12 wide.

**Design**
- The silhouette comes first. Every creature must be recognisable as a black shape at thumbnail size and must not look like a recolour of another one. Change proportions, posture, limb count or build, not just the surface.
- Dogs must still read as dogs: muzzle, ears, paws and canine posture.
- Original designs and names only. Nothing that resembles Call of Duty or any other game, film or real person. Keep horror within Roblox's rules: no exposed organs, no realistic gore, no real religious symbols.
- Follow the wave's style in shape, material and palette, not only in colour.

**Checks before an asset counts as done**
1. Read back the exported GLB: names, sizes, feet, facing, triangles, watertight, JSON matches.
2. Play every clip from the JSON on the exported GLB: planted feet slide less than 0.1 studs, paws don't sink into the ground, no visible gaps, no heavy clipping. Death clips have their own limit: under 0.1 studs until the legs visibly give way, then up to 1 stud while the body falls. Nothing may end more than 0.15 studs under the floor, and the creature must end up lying down, not standing or hovering.
3. Look at your own renders and improve them until you'd be happy to show the user.

**Previews per asset:** `hero.png` (three-quarter view, best pose), `side.png`, `silhouette.png` (black on grey), `motion.png` (contact sheet of the walk and main attack).

## Waves

### 1. Waxworks
Melting wax figures: ivory and tallow yellow, sagging faces, frozen drips, wire armature showing through, candle-flame glow. Soft, drooping shapes.
- Dogs: **Tallowmaw** (L) half-melted mastiff, candle stubs along the spine, one side of the face slid down. **Wickling** (S) squat, wide pug-like lump with one huge candle on its head. **Curtainhide** (XL) shaggy giant whose fur is hanging curtains of wax. **Twinwick** (M) two heads, one melting into the other.
- Bosses: **The Candlewright** hulking candle-maker with a boiling vat on its back and a ladle the size of a person. **Mother Tallow** fortune-teller figure gliding on a huge dripping skirt, four arms. **The Unfinished** half-sculpted giant with bare wire armature on one side. **The Chandelier King** walks on curling chandelier arms, crowned with candles.

### 2. Clockwork Toybox
Old tin and wooden toys: chipped enamel, rivets, seams, springs, faded red, blue and cream, teal glow through the gaps. Hard, simple geometric shapes.
- Dogs: **Keywound** (M) boxy tin terrier with a giant key in its back. **Springjaw** (L) barrel chest, accordion-spring neck. **Pull-Along** (XL) massive wooden dog on wheels, dragging its own rope. **Boltpup** (S) long, low, segmented dachshund.
- Bosses: **Jack Colossus** walks inside its own cracked box on a spring torso. **The Drum Major** tin soldier with two drumstick mauls and a drum chest. **The Brass Rider** carousel horse and rider fused into one. **Old Crossbar** giant marionette swinging its own control bar.

### 3. Drowned Pier
Dredged from under the boardwalk: barnacles, rope, kelp, rotten planks, verdigris brass, cold cyan bioluminescence. Lumpy, encrusted shapes.
- Dogs: **Barnacle Bruiser** (L) bulldog build under a shell crust. **Lanternlure** (M) anglerfish jaw and hanging lure on a hound's body. **Kelpback** (XL) long-bodied and draped in weed. **Clamjaw** (S) very wide and flat, head like a hinged shell.
- Bosses: **The Last Diver** huge brass diving suit with something glowing inside. **The Pier King** built from pilings, planks and chain. **The Lamprey Queen** upright, ring-mouthed, trailing skirts of net. **Captain Undertow** drowned giant dragging a ship's anchor.

### 4. Ink Show
Torn posters and shadow theatre: layered paper, papier-mache, brush strokes, almost only black, cream and blood red, with flat graphic shapes and sharp edges.
- Dogs: **Posterhound** (M) folded from layers of old show bills. **Inkspill** (L) heavy and dripping, with a body that runs like wet ink. **Longshade** (XL) very tall, stretched shadow-puppet limbs, slow and creeping. **Snipper** (S) compact body, scissor jaws.
- Bosses: **The Paper Ringmaster** towering folded figure with a paper-chain whip. **The Shadow Puppeteer** huge hands, tiny body, puppets on its strings. **The Illustrated Giant** massive, covered in inked pictures. **Ten-in-One** walking totem of stacked show masks.

### 5. Frostbite Menagerie
A travelling show lost in the snow: cracked ice plates, frozen fur, icicles, rusted cage iron, pale blue with violet glow. Jagged, faceted shapes.
- Dogs: **Rimeback** (L) ridge of ice blades along the spine. **Cagebreaker** (M) still wearing half its cage. **Glacier** (XL) bear-sized and slab-sided. **Snowmaul** (S) round ball of packed snow and teeth.
- Bosses: **The Bearkeeper** frozen trainer in a huge fur coat with a chain flail. **Lady Rime** trapeze artist hung with ice, long blade-like limbs. **Old Growler** armoured dancing bear on its hind legs. **The Sleigh Engine** snowplough-fronted machine on dragging runners.

### 6. Thornwood Harvest
The fairground field took it all back: bark, roots, straw, gourds, mushrooms, burlap, sickly yellow-green glow. Twisted, asymmetrical, organic shapes.
- Dogs: **Rootmutt** (M) woven from roots, one leg thicker than the rest. **Gourdhound** (L) heavy body, cracked gourd head. **Strawgrave** (XL) walking hay bale with a burlap muzzle. **Sporeling** (S) stumpy, with a mushroom-cap back.
- Bosses: **The Harvest Barker** scarecrow showman with a megaphone and scythe-cane. **Old Mossback** hunched tree-giant with a birdhouse in its chest. **The Bale Golem** wheel-shaped hay bales for limbs. **Mother Thorn** bramble dress, many reaching vines.

## Between waves

Finished creatures are pushed to github.com/elirc/zombieblend by `tools/publish.py`, which runs on its own. It waits until a creature's files have been unchanged for 10 minutes. Builders don't run git. Everything there is public, so keep personal details out of every file.

Each wave's builders report faults in the kit. They are saved in `docs/kit-issues/wave-NN.md`, and the next wave starts with one agent fixing them (`kitIssuesFile` in `tools/creature-wave.js`). Earlier states of the kit are kept in `art/kit-versions/`.

## After wave 6

The user asked for the queue to keep running indefinitely, so it goes on until they say stop, or until `tools/blender-queue.sh` reports that the disk is nearly full (exit 74). Before each new wave, add its section above in the same format: a new art style, 4 dogs and 4 bosses. Look at `art/sheets/` first and don't repeat an earlier style, silhouette or idea. Keep mixing sizes, and try body types that haven't been used yet.

## Status

| Wave | Style | State |
|---|---|---|
| 1 | Waxworks | done: 8 of 8, sheet at `art/sheets/01-waxworks.png` |
| 2 | Clockwork Toybox | building |
| 3 | Drowned Pier | queued |
| 4 | Ink Show | queued |
| 5 | Frostbite Menagerie | queued |
| 6 | Thornwood Harvest | queued |
