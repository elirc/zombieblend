# Creature queue: demon dogs and bosses

Goal, in the user's words: "continue making more zombie boss and different size and shaped demon dogs, change up the art style periodically, go until there are dozens of assets for each, start a queue of agents to build them in blender as space/compute permits". Earlier they asked for them to be "large and slower moving".

The queue runs in waves. Each wave has its own art style, 4 dogs and 4 bosses. Fourteen waves are planned so far: 56 dogs and 56 bosses, on top of the first set (dogs Cinderjowl, Stakejaw and Double Bill; bosses Ottokar the Unbroken and The Grand Cacophony).

## Rules for every asset

**Files.** Work only in your own asset folders: `art/hounds/<wave>/<asset>/` or `art/bosses/<wave>/<asset>/`, each with `scripts`, `logs`, `blend`, `glb`, `previews`. The shared kit is `art/kit/`, unless your task names another kit folder (read its README first). Don't edit the kit, other assets, `tools/`, or anything in Studio. If the kit has a bug, work around it in your own folder and report it.

**Known fault.** Sharp creases can leave a sculpted mesh not watertight. If the kit's check reports that, the working repair is in `art/zombies/scripts/zlib_common.py` and `zsdf.py`; copy it into your own folder. Three finished dogs already share one stance (Cinderjowl, Stakejaw, Double Bill, see `art/hounds/previews/silhouette_40_studs.png`), so give new dogs clearly different legs, backs and outlines.

**Running Blender.** Only through `tools/blender-queue.sh <timeout> <script.py> <log> [args]`. Allow at least 180 s, because the PC is often busy. Exit 75 means no slot was free, so try again. Exit 74 means the disk is nearly full, so stop and report. Render with Cycles on the CPU only. Starting Blender takes about 30 s, so sculpt with the kit's plain-Python preview first and make each Blender run do several things. Never stop a process you didn't start. The PC is shared with the user, Studio and other builders, so run one heavy job at a time per agent.

**Saving.** The user asked for every asset to be saved as soon as it is made. Save the `.blend`, `.glb` and JSON at each usable stage, not only at the end, and never leave finished work only in a temporary folder. Before reworking a creature that already has a `.glb`, copy its `.blend`, `.glb`, JSON and `hero.png` into `versions/v1/` (then `v2`, and so on) in its asset folder. Never delete or overwrite an older version or anyone else's asset. A creature that doesn't work out still gets kept, with a short `NOTE.md` saying what is wrong.

**Technical contract**
- 1 Blender unit = 1 stud, +Z up, faces +Y (Roblox -Z), feet at z = 0, centred on x = y = 0. One material and one embedded texture per asset.
- Dogs: at most 4,500 triangles (XL 6,000), texture 512 for S and M, 1024 for L and XL (Pull-Along was only 16 pixels per stud at 512). Bosses: at most 15,000 triangles and 3,000 per mesh, texture 1024.
- Rigid named parts, watertight, with rounded overlaps at joints. Separate objects for each moving part, each breakable armour piece, any weapon, each glowing area (`Glow_<name>`) and each weak spot (`Weak_<name>`).
- JSON sidecar: joints (name, parent, position in Roblox axes and studs, safe rotation limits), sizes, triangle counts, size class, weak spots, one asymmetric feature for checking orientation, and keyframe clips that game code can play directly. Dogs: `walk`, `bite`, `howl`, `death`. Bosses: `walk`, two attacks, `stagger`, `death`. Every attack needs `hitTime`, `hitPoint` and `hitRadius` (the radius around `hitPoint` in which a player is hurt). A second blow in the same clip is listed the same way. `hitReach` is only the forward distance from the centre, so game code must not use it as a radius. The Waxworks creatures have no `hitRadius` yet.
- Movement is heavy and slow, with long wind-ups that players can read.

**Size classes.** Shoulder height for dogs: S 2 to 3 studs, M 3.5 to 4.5, L 5 to 5.5, XL 6.5 to 9. S, M and L must fit a 7 x 7 opening (at most 3.5 wide and 6.5 tall overall). XL is arena only. Bosses are 9 to 14 studs tall and at most 9 wide, because the gates are 12 wide.

**Design**
- The silhouette comes first. Every creature must be recognisable as a black shape at thumbnail size and must not look like a recolour of another one. Change proportions, posture, limb count or build, not just the surface.
- Dogs must still read as dogs: muzzle, ears, paws and canine posture.
- Original designs and names only. Nothing that resembles Call of Duty or any other game, film or real person. Keep horror within Roblox's rules: no exposed organs, no realistic gore, no real religious symbols.
- Follow the wave's style in shape, material and palette, not only in colour.
- Look at every clip from the front and from below too, and check large plain surfaces for paint marks that happen to look like a symbol. Both slipped through in wave 2.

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
- Notes: Boltpup's body is solid tin segments with no spring in it, because a toy dachshund with a coil for a middle is a well-known film character.

### 3. Drowned Pier
Dredged from under the boardwalk: barnacles, rope, kelp, rotten planks, verdigris brass, with the cold, plain blue glow of deep-sea fish, never teal or green. Lumpy, encrusted shapes.
- Dogs: **Barnacle Bruiser** (L) deep-chested bulldog with a jutting underjaw, its ears grown over by two barnacled whelk shells as big as its head, curled like a ram's horns. **Lanternlure** (M) anglerfish jaw and hanging lure on a hound's body. **Kelpback** (XL) long, lean, bare body under a stand of broad kelp fronds that rise from its spine, taller than its legs, and sway as if it were still under water. **Clamjaw** (S) very wide and flat, on bowed legs, with a broad muzzle that opens like a hinged shell and two pricked ears standing up behind the hinge.
- Bosses: **The Capsized Belle** pleasure boat risen on its stern, the hull curved round it like a tall hooded cloak, cold light leaking through the split planks, on two stubby legs with broken oars for arms. **The Pier King** long, low stretch of broken pier lashed with chain, walking on six crooked pilings, with taller posts standing round its front end like a crown and loose planks for a jaw. **The Lamprey Queen** lamprey standing upright on two short feet, narrow at the floor and flaring like a trumpet into one huge ring mouth at the top, with two long arms and a train of net dragged behind her. **Captain Undertow** drowned giant dragging a clanging bell buoy by its chain.
- Notes: The kit's pier glow is too close to the toybox teal; change it to a plain blue such as #3f9bff. No diving suits and no anchors, because of well-known game characters. Kelpback's fronds are hinged, stiff blades. Barnacle Bruiser's shells lie flat against its head to stay inside 3.5 studs.

### 4. Ink Show
Torn posters and shadow theatre: layered paper, papier-mache, dry brush strokes, almost only black, cream and blood red, with flat graphic shapes and sharp edges. No dripping ink, white gloves or cartoon grins, so nothing looks like an old cartoon come to life.
- Dogs: **Posterhound** (M) folded from old show bills like a paper dart, with a long, pointed muzzle and wide, flat ears that stand out sideways like the dart's wings. **Broadstroke** (L) heavy hound painted in a few huge dry brush strokes: flat, sharp-edged streaks that fray out forwards in a ruff round its neck and backwards from its haunches and tail. **Longshade** (XL) shadow-puppet hound on thin pinned legs three times too long for it, with a small, flat body, hardly any neck and a long muzzle hung low; it folds its front legs to bite. **Snipper** (S) compact body, scissor jaws.
- Bosses: **The Paper Ringmaster** towering folded figure with a paper-chain whip. **Handshadow** huge hands held up high, tiny body on long thin legs, flat cut-out puppets jointed to its fingertips. **The Walking Mural** huge man printed from neck to boots with old woodcut scenes of the show, drawn too big for his own poster, so he goes on all fours, on hands and feet, with his head thrust out low in front. **Ten-in-One** crooked stack of ten show masks, every size and facing every way, leaning so far over on its two short legs that the top one hangs out in front to bite.
- Notes: Longshade's front legs need wide limits. Handshadow never walks on its hands, and its puppets sit on stiff rods, not strings. Ten-in-One is a pile of theatre masks and must not look like a totem pole. The Walking Mural's back is at least 9 studs high.

### 5. Frostbite Menagerie
A travelling show lost in the snow: cracked ice plates, frozen fur, icicles, rusted cage iron, pale blue with violet glow. Jagged, faceted shapes.
- Dogs: **Rimeback** (L) low head pushed into a wind that isn't there, with long, flat blades of ice grown straight back from its shoulders and haunches, reaching well past its tail. **Cagebreaker** (M) still wearing half its cage. **Glacier** (XL) flat-topped iceberg of a hound, slab-sided, with a level back, a small head jutting straight out in front, and a belly that hangs to its knees in one jagged point. **Snowmaul** (S) small, ragged-eared body stumping along on four balls of packed snow, one frozen round each paw and as big as its head, with a blunt muzzle full of icicle teeth.
- Bosses: **The Bearkeeper** frozen trainer in a huge fur coat with a chain flail. **Miss Coldcatch** trapeze artist hung with ice, with arms like long blades, far too long for her. **Old Two-Step** dancing bear back on all fours, one foreleg swollen into a huge club of jagged ice, a stiff torn ruff round its neck; it rears up as if to dance, and drops. **The Sleigh Engine** faceless snow-clearing machine, long behind a tall, curved plough blade, that heaves itself along on two huge curled runners, lifting them in turn like skis.
- Notes: Old Two-Step has no armour, chains or muzzle, and The Bearkeeper's flail is never shown used on a bear. Rimeback's blades stay off its head and neck. The Sleigh Engine never gets a face or legs.

### 6. Thornwood Harvest
The fairground field took it all back: bark, roots, straw, gourds, mushrooms, burlap, sickly yellow-green glow. Twisted, asymmetrical, organic shapes.
- Dogs: **Rootmutt** (M) woven from roots, one leg thicker than the rest. **Gourdhound** (L) heavy body with a bottle-gourd head: the fat end at the back, the long, crooked neck split open as a muzzle, and two stiff dry leaves for ears. **Strawgrave** (XL) hay bale burst open and slumped at the back, on four thick paws, with a long burlap-sack muzzle and two knotted sack corners for ears. **Stumpcap** (S) stumpy, with a mushroom-cap back.
- Bosses: **The Harvest Barker** scarecrow showman with a megaphone and scythe-cane. **Old Mossback** hunched tree-giant with a birdhouse in its chest. **The Bale Golem** wheel-shaped hay bales for limbs. **Mother Thorn** great broody crow woven from brambles, on two root legs, with one wing far larger than the other, which she lifts high and beats down like a falling hedge.
- Notes: The Harvest Barker never hangs or poses with arms out on a cross-shaped pole. He, The Paper Ringmaster and The Split Barker are all showmen, so only The Paper Ringmaster wears a top hat. Mother Thorn's wings lift up rather than out, to stay inside 9 studs.

### 7. Sugar Rot
The sweet stall, left out for years: pulled taffy, cracked hard candy, popcorn, spun sugar, glassy shards. Twisted stripes of dirty pink and mint on everything, burnt brown only at the broken edges, with a molten-sugar amber glow. Stretched, swirled and swollen shapes that snap off sharp instead of dripping, so nothing looks like wax.
- Dogs: **Taffyhound** (L) two heavy ends joined by a long middle that sags like pulled taffy. **Jawcracker** (M) drags a head that is one giant ball of layered candy, bigger than its body, cracked open into a wide muzzle, with two ears of broken shell. **Kernel** (S) small bare head and front legs, swelling backwards into an enormous rump of burst popcorn that sways high off the floor on two bowed hind legs. **Old Floss** (XL) tall cloud of spun sugar on four thin burnt legs, with a small snarling head hanging low in front.
- Bosses: **The Toffee Baron** candied-apple head as big as a cart on one thick stick leg, with one long taffy arm gripping a giant candy cane, which he leans on as his second leg and clubs with. **Madame Nougat** bent cake stand stepping along on three short legs, its round slabs of nougat widest at the top, with daylight between them all; the slabs turn separately, under a small head and long serving-knife arms. **Slow Molasses** legless slab of a man who hauls himself along on two enormous arms. **The Cracknel Twins** two thin men cast in one sheet of brittle, one facing forward and one back, four arms.
- Notes: The Toffee Baron wears no hat. Slow Molasses stays man-shaped, not a smiling blob, and needs his own walk. The Cracknel Twins stand side by side in the sheet, so both heads show from the front. Old Floss's sugar cloud is one solid lump.

### 8. Hall of Mirrors
Broken funhouse mirrors: warped, cracked panes still held in curving frames of chipped gilt, bent chrome, black backing board, painted reflections in cold white and silver, magenta glow. Wavy outlines, never spikes, so nothing looks like ice. Proportions are wrong on purpose, stretched or squeezed as if seen in a warped mirror.
- Dogs: **Longview** (XL) stretched upward, with very high shoulders and neck and tiny hindquarters. **Backtrack** (L) carries a wide, curved mirror across its chest like a breastplate, painted with its own rump and tail, so it seems to be going when it's coming, with its long head reaching over the top edge. **Sliver** (M) one tall, warped pane in a gilt edge, its whole outline cut in ripples like a bent reflection, and so flat that head-on it is only a thin line, until its ears swing open sideways like shutters before it bites. **Convex** (S) swollen forehead and belly on pinched legs, as if seen through a lens.
- Bosses: **The Mirror Duchess** wears a cage of hinged mirror doors that swing open to strike. **The Glazier** workman warped into an hourglass, huge shoulders and huge boots joined by a waist no thicker than his wrist, with a cutting wheel for a hand and a framed pane for a shield. **The Split Barker** showman cut down the middle and bolted back together out of line, one half bigger than the other, so the two sides walk out of step. **The Maze Warden** mirror panels hinged end to end into a tall crooked arch that walks on its two ends, its face in the top panel, and folds shut on whatever passes beneath.
- Notes: Mirrors are painted and opaque. The Split Barker's cut faces are mirror or board, never flesh. The Mirror Duchess must not close into a plain bell skirt. Longview's neck needs wide limits so that its head can reach a player. The Maze Warden needs its own walk. Convex needs a clear muzzle and a pinched neck.

### 9. Neon Boneyard
Where dead signs are dumped: black sheet metal, bent glass tubes in hot pink, lime and electric blue, broken bulbs, thick cable. Dark, simple bodies with their features drawn in glowing lines.
- Dogs: **Buzzbark** (M) open frame of bent tubes round a dark core, ears made of broken loops. **Marquee** (XL) giant sign letters that spell nothing, bolted in a row for a body, with daylight between them and their uprights for legs; long sheet-metal muzzle and ears in front, bulbs round every edge. **Filament** (S) skinny, long-muzzled dog of bent wire that carries a broken bulb as big as its body on a stiff upright tail, like a walking street lamp, with a hot coil glowing inside. **Breaker** (L) hunched under a transformer, with a cable mane and tail.
- Bosses: **Big Arrow** one huge bent arrow sign on two short pole legs, which slams by folding over. **The Signwright** broad welder with a ladder on his back and a tube-bending torch. **Voltage Vera** wire-walker outlined in tubes, on two very long pole legs, with a bare-ribbed parasol. **The Night Cashier** ticket booth on four pole legs, the cashier leaning out of the window with arms far too long.
- Notes: Voltage Vera's legs are the long part, not her arms. Marquee reads as letters, not as linked cars. Breaker's transformer is one big smooth drum, at most 1 to 1.5 studs above the shoulder. Bulbs are broken open or painted, never clear.

### 10. Patchwork Prizes
Prizes nobody won: felt, corduroy, odd buttons, coarse stitching, clumped stuffing. Faded pastels gone grey, with a dim, pale rose glow like a night light through the seams. Fat, soft, lumpy shapes, some overstuffed and some empty.
- Dogs: **Buttonjaw** (M) droopy hound with ears so long that they sweep the floor beside its paws, each in two or three stiff pieces, and a mouth that unbuttons right down its neck. **Slackstitch** (L) overstuffed front half dragging an empty, flat back half. **Grand Prize** (XL) enormous sitting dog that shuffles on its haunches and front fists. **Pincushion** (S) round ball bristling with hat pins, on tiptoe legs.
- Bosses: **Aunt Treadle** thimble-headed quilted figure rising from the iron table and wheel of a treadle sewing machine, with a needle for an arm. **Top Shelf** lopsided giant made of many small prizes sewn together. **Uncle Stuffing** round patchwork man whose long sleeves are tied off into fat stuffed links, which he swings like flails. **Slipgrip** fat plush elephant on four stubby legs, its trunk a long prize-crane boom with the claw swinging from the end on a chain.
- Notes: Slipgrip is not blue and has no zip or wide empty grin. Aunt Treadle walks on the machine's iron legs and has no doll face or button eyes. Slackstitch's empty half is two or three hinged flat pieces. Pincushion's pins are long and thick enough to show in black. Grand Prize needs its own walk.

### 11. Runaway Steel
The coaster that came off its rails: girders, bent track, chain lift, lattice, grease. Mostly hazard yellow, with red oxide only where the paint has gone, and a white-hot orange headlight glow. Bodies are open lattice you can see daylight through: straight trusses, loops and frames, no closed boxes, so nothing looks like a tin toy.
- Dogs: **Loopback** (XL) neck of bent track that climbs, turns one full loop in the air and comes down in front, with a low, heavy head at the end of it. **Coupler** (M) six long girder legs under three short linked cars, the front one drawn out into a heavy coupling-hook muzzle with bent-plate ears. **Plough** (L) low wedge of a head, hips higher than its shoulders. **Lapbar** (S) short-legged hound with a high seat-back standing up behind its shoulders like a hood, pricked ears, and a long muzzle whose top half is a safety bar that snaps down.
- Bosses: **The Track Foreman** narrow truss of a body under one tilting girder for shoulders, like a seesaw, with a rail hammer hung from one end and a counterweight from the other. **Number Thirteen** a whole coaster train reared up like a striking snake on its own wheels, safety bars open like ribs, one headlight and no face. **The Drop** walking tower ride whose heavy ring of seats is hoisted up its body by two folding arms, then let go to crash down. **Old Trestle** open four-legged support frame with a swinging bucket car for a head.
- Notes: Clips can only rotate joints, so nothing slides. The Drop's ring rides on two-piece folding arms. Number Thirteen never gets legs or a face. Coupler and Number Thirteen need their own walks.

### 12. Porcelain Parlour
Broken dolls and tea sets: white glaze, cobalt blue patterns, gold-filled cracks, hollow and dark inside, with a deep red glow like the last coal in a grate. Smooth, round shapes with crisp broken edges.
- Dogs: **Teacup** (S) drags a big cracked cup behind it like a hermit crab's shell, with its whole head, ears and front legs out in front and the handle curling up for a tail. **Crackle** (M) slender running-dog build, one flank broken open from shoulder to hip to show it is hollow, the legs still held by a rim of shell. **Tureen** (L) deep, round-bellied body, longer than it is tall, with a hinged lid on its back that tips open to let out its howl. **Willowbridge** (XL) back arched high like the bridge on a willow-pattern plate, with a long, deep muzzle in front and a tail behind that both hang close to the floor.
- Bosses: **The Crockery Countess** giant doll slumped in an armchair that carries her on its clawed feet. **The Kilnkeeper** round-bellied bottle kiln on two short legs, its tall chimney bent over forwards like a spout to breathe fire, a firing door in its back, long tongs. **Mended Maud** glued together from many dolls, on three legs of different lengths. **The Peacock Service** strutting china bird on two thin legs, with a teapot-spout beak, trailing a long train of dinner plates that rises into a fan, then splits in two and beats down on either side of its head.
- Notes: The Kilnkeeper has no face on its body, so it doesn't look like a cartoon teapot. Mended Maud needs her own walk.

### 13. Fallen Planetarium
The star show came down hard: midnight-blue stone, brass rings, engraved star maps, craters, pale gold starlight. Rough rock against thin, perfect circles.
- Dogs: **Crater** (L) heavy, pitted hound with a hole punched clean through its ribs from side to side, so that daylight shows through the middle of it. **Halfmoon** (M) body curved into a crescent, nose and tail both pointing up. **Cometail** (S) big burning head and heavy front paws, the body tapering away to two tiny hind paws and a spark of a tail. **Equinox** (XL) brass rings turn around its barrel body as it walks, one side dark and one side bright.
- Bosses: **The Stargazer** hunched, telescope for a head, on tripod legs. **The Moon Thief** thin giant bent double under a stolen crescent moon on a rope, which he swings. **The Orrery** nested brass rings on legs, with planets for fists. **Mother Eclipse** black disc with one lopsided flare of light, carried along on many thin arms that all grow from its lower edge.
- Notes: Rings need axle pins you can see, and The Orrery's planets need rods, or they float. Equinox needs a clear head and tail. Mother Eclipse's arms never spread evenly around the disc, and her light is never a ring of rays, because that would look like a hate symbol.

### 14. The Trophy Room
Stuffed, mounted and not finished with you: worn fur in patches, polished wood, brass plaques, antlers, glass eyes, sawdust, amber glow. Dry and stitched, never wet or bloody. Proud, stiff poses and animal parts in the wrong places.
- Dogs: **Rackhorn** (L) deep chest, narrow waist, and heavy antlers turned the wrong way, curving down and forward past its muzzle like a second pair of jaws. **Hearthrug** (S) hide stretched flat as a rug between four stubby legs, in stiff panels that lift in turn as it walks, with a full-sized head raised high in front. It drops flat when it dies. **Halfmount** (M) front half of a hound bolted to a wooden shield, with carved peg legs behind. **Mismount** (XL) bear shoulders, boar tusks and stag legs under a hound's head.
- Bosses: **Mister Mothball** giant who leans back on a thick crocodile tail he has sewn on himself, in a coat full of drawers, with a needle-and-thread harpoon. **Lord Twelvepoint** stag stuffed standing upright on two great hooves, the antlers gone from his head and sewn on as arms, branching wider than his shoulders. **The Wall of Heads** panelled wall walking on carved table legs, with mounted beasts that each bite in turn. **The Colonel** puffed-up hunter who ended up stuffed himself, on a wheeled plinth, with a brass horn for an arm.
- Notes: The Colonel has no white suit, goatee or string tie. Cut faces show sawdust and stitching only.

## Between waves

Finished creatures are pushed to github.com/elirc/zombieblend by `tools/publish.py`, which runs on its own. It waits until a creature's files have been unchanged for 10 minutes. Builders don't run git. Everything there is public, so keep personal details out of every file, and write paths relative to the project folder.

Each wave's builders report faults in the kit. They are saved in `docs/kit-issues/wave-NN.md`. Earlier states of the kit are kept in `art/kit-versions/`.

**Never let builders wait for the kit.** In waves 2 and 3 the kit work came first and took about 2 hours, longer than building all eight creatures. So from wave 4 on:
- A wave starts as soon as the wave before it has finished building, while that one is still being reviewed and fixed.
- Kit work happens in a copy, `art/kit-next/` (`tools/kit-next.js`), while waves go on building with the kit they have. Waves 4 to 6 use `art/kit/`, which already has their styles. Waves 7 to 10 use `art/kit-next/`, which must have their four styles and the faults from waves 3 to 5 dealt with by then. Do the same again for waves 11 to 14.
- A kit folder that builders are using is never edited.

## After the last planned wave

The user asked for the queue to keep running indefinitely, so it goes on until they say stop, or until `tools/blender-queue.sh` reports that the disk is nearly full (exit 74). Before each new wave, add its section above in the same format: a new art style, 4 dogs and 4 bosses. Look at `art/sheets/` first and don't repeat an earlier style, silhouette or idea. Keep mixing sizes, and try body types that haven't been used yet. Used too often already: boxes and cabinets that walk, stooped men with a load, round lumps on short legs, dogs with a heavy front that tapers behind, and very tall necks. Used too little: birds, four-legged animals, arches, and low, long bosses. Before a new wave is built, have its names and designs checked for lookalikes in other games, films, toys and brands.

## Status

| Wave | Style | State |
|---|---|---|
| 1 | Waxworks | done: 8 of 8, sheet at `art/sheets/01-waxworks.png` |
| 2 | Clockwork Toybox | done: 8 of 8, sheet at `art/sheets/02-clockwork-toybox.png` |
| 3 | Drowned Pier | built, in review |
| 4 | Ink Show | building |
| 5 | Frostbite Menagerie | queued |
| 6 | Thornwood Harvest | queued |
| 7 | Sugar Rot | queued |
| 8 | Hall of Mirrors | queued |
| 9 | Neon Boneyard | queued |
| 10 | Patchwork Prizes | queued |
| 11 | Runaway Steel | queued |
| 12 | Porcelain Parlour | queued |
| 13 | Fallen Planetarium | queued |
| 14 | The Trophy Room | queued |
