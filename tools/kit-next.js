export const meta = {
  name: 'kit-next',
  description: 'Add materials for the coming art styles to a copy of the creature kit, while creatures go on being built with the current one',
  phases: [
    { title: 'Copy', detail: 'copy the kit and give every style its own file' },
    { title: 'Styles', detail: 'one agent per new style, two at a time' },
    { title: 'Prove', detail: 'compare all styles side by side and build test creatures' },
    { title: 'Faults', detail: 'repair what builders reported, then have the repairs checked' },
  ],
}

// root: the project folder. from, to: kit folders. styles: [{ wave, name, key }]
// faults: files with faults reported by builders. With faults, the run repairs those in the copy and adds no styles.
// madeFile: goes on after an interruption. The styles are all made, this file holds their makers' reports, and only the proof is left.
const { root, from, to, styles, faults, madeFile } = args
const MODEL = 'claude-opus-5-6' // the user wants Opus 5.6 agents only

const COMMON = `Project folder: ${root}
You are helping build "Midnight Midway", a Roblox co-op zombies game set in an abandoned carnival. Demon dogs and bosses are built in Blender in waves, each with its own art style.
Read docs\\CREATURE_QUEUE.md first. It holds the rules, the design list, and how to run Blender.
Creatures are being built right now with ${from}\\. Never edit, move or delete anything in there, or in any creature's folder. All your work is in ${to}\\.
The PC is shared and its processor is often full. Run one heavy job at a time, keep each command to a few minutes, and never stop a process you didn't start. Don't touch Studio, don't upload anything, don't run git, and don't delegate to other agents. Everything in the project becomes public, so write paths relative to the project folder.`

if (faults) {
  phase('Faults')
  const repaired = await agent(`${COMMON}

You maintain the next kit in ${to}\\. No creature is being built with it yet, so you are the one agent allowed to edit it.
Builders listed the faults of ${from}\\ in ${faults}. Several of them wrote working fixes in their own asset folders. ${to}\\ began as a copy of ${from}\\, so it has the same faults. Repair them in ${to}\\.
1. First copy ${to}\\ to art\\kit-versions\\ under a new name with today's date. Never delete that copy.
2. Order: follow each file's own list of what to do first. After that, anything that spoils every creature or lets a check pass when it should not, then what costs builders time, then small traps. If something is not worth repairing, document it in the README instead.
3. Keep existing sculpt.py files working, and keep all styles' colours exactly as they are.
4. Prove it: rebuild the examples in ${to}\\example\\ end to end and look at the renders. Rebuild copies of one dog and two bosses from the newest finished waves in art\\kit-versions\\trial-<date>\\, and compare them with the originals by eye and by number. Run verify and motion on every creature of the newest finished wave without changing its files.
5. Update ${to}\\README.md so it describes the kit as it is now.
Return a short summary: what you repaired, what you left and why, the before and after numbers, and anything that got worse.`, { model: MODEL, label: 'repair the next kit', phase: 'Faults' })
  if (!repaired) return { error: 'The repairs were not finished.' }
  const check = await agent(`${COMMON}

Someone else just repaired faults in ${to}\\ that builders had listed in ${faults}. This is their report:
${repaired}

Don't take it on trust. For the ten most important faults, make a small case in your scratch folder that shows the fault with ${from}\\ and try it with ${to}\\. Then take three finished creatures of different kinds (a dog, a tall boss, a long boss with a rope, chain or tail), rebuild copies of them with ${to}\\, and look for anything that got worse in the pictures and clips. Repair in ${to}\\ what you find wrong, and correct the README if it promises something that isn't so.
Return a short summary: which repairs hold, which didn't, what you changed, and whether ${to}\\ is ready for builders.`, { model: MODEL, label: 'check the repairs', phase: 'Faults' })
  return { repaired, check }
}

const provePrompt = made => `${COMMON}

You are the art director for the kit. These styles were just added to ${to}\\ by others, so judge what is in the files:
${made}
Styles asked for: ${styles.map(s => s.name + ' (wave ' + s.wave + ')').join(', ')}.

1. Put the swatches of all styles, old and new, on one labelled sheet at ${to}\\styles\\all-styles.png. Is each new style clearly its own, in colour, glow and surface? Which two are closest? Change what is too close or weak. You may edit the new style files now, because their makers have finished.
2. Make any change to shared kit files that they asked for, if it is sound.
3. Prove it: with each new style, build one simple test creature end to end in ${to}\\example\\, alternating dog and boss, and look at the renders. Make sure that old scripts still pass their precheck.
4. Bring ${to}\\README.md up to date, with a table of all styles: what each surface is for and its glow.
Return a short summary: what you changed, what is ready, what is still weak, and anything a builder has to know.`

if (madeFile) {
  phase('Prove')
  return { proof: await agent(provePrompt(`Their reports are in ${madeFile}. Someone began this same job and was interrupted. The combined sheet and some of the test creatures in ${to}\\example\\ are their work: look at what is there, keep what is sound and carry on.`),
    { model: MODEL, label: 'prove the styles', phase: 'Prove' }) }
}

phase('Copy')
const prepared = await agent(`${COMMON}

Prepare the next kit.
1. If ${to}\\ doesn't exist, copy ${from}\\ to it, without __pycache__, logs and the examples' versions folders. If it exists, an earlier run was interrupted: check what is there and carry on.
2. Give every style its own file, ${to}\\lib\\styles\\<key>.py, holding its palette, its roles, the recipes only it uses, and any starting rig or shape helper made for it. The kit finds these files by itself, so several agents can each add a style at the same time without editing a shared file. Move the existing styles there. Recipes used by several styles stay in paint.py.
3. Nothing may change for existing scripts: every name they import still works, and every existing recipe and style gives exactly the same colours. Prove it by comparing numbers from ${from} and ${to} on the same points, and by a precheck of two finished creatures' scripts from copies in your scratch folder.
4. Describe in ${to}\\README.md how to add a style: the file's layout, what it must contain, and how to look at it with the swatches command.
Return a short summary with the numbers.`, { model: MODEL, label: 'copy the kit', phase: 'Copy' })
if (!prepared) return { error: 'The kit copy was not finished, so no style was added.' }

const STYLE_SCHEMA = {
  type: 'object',
  required: ['key', 'files', 'swatches', 'recipes', 'helpers', 'weakPoints'],
  properties: {
    key: { type: 'string' },
    files: { type: 'array', items: { type: 'string' } },
    swatches: { type: 'string', description: 'path of the rendered swatch picture' },
    recipes: { type: 'array', items: { type: 'string' }, description: 'each recipe with one line on what it is for' },
    helpers: { type: 'array', items: { type: 'string' }, description: 'starting rigs and shape helpers added' },
    weakPoints: { type: 'string' },
  },
}

const stylePrompt = s => `${COMMON}

Add the style "${s.name}" (wave ${s.wave}) to the kit in ${to}\\, following "how to add a style" in its README. Other agents are adding other styles at the same time, so write only ${to}\\lib\\styles\\${s.key}.py and ${to}\\styles\\${s.key}\\ (pictures and a short NOTES.md for the builders). If a shared file needs a change, don't make it; describe it in weakPoints.
Read the wave's style notes and all eight of its creatures. Work out which surfaces they need, then make a recipe for each, in the wave's own colours, with its glow. The style has to show in the shapes too, so also add shape helpers that several of the eight would share, and a starting rig if they need one that the kit lacks. Don't build the creatures themselves.
Look at every recipe on balls and on a flat plate, plain and in a Blender render, next to the earlier styles. Improve them until each surface can be recognised without its name, reads clearly at 30 studs in the dark, and can't be mistaken for an earlier style. Textures hold about 20 to 40 pixels per stud, so detail finer than about 0.1 studs turns to mush: use bold marks.
Finished pictures to match for quality: art\\sheets\\01-waxworks.png and art\\sheets\\02-clockwork-toybox.png.`

phase('Styles')
const lanes = [0, 1].map(i => styles.filter((_, j) => j % 2 === i))
const added = (await parallel(lanes.map(list => async () => {
  const out = []
  for (const s of list) {
    try {
      const r = await agent(stylePrompt(s), { model: MODEL, label: 'style ' + s.name, phase: 'Styles', schema: STYLE_SCHEMA })
      if (r) { out.push(r); log('Style ready: ' + s.name) } else log('Style not finished: ' + s.name)
    } catch (e) { log('Style failed: ' + s.name + ': ' + e.message) }
  }
  return out
}))).filter(Boolean).flat()
if (!added.length) return { prepared, error: 'No style was finished' }

phase('Prove')
const proof = await agent(provePrompt(JSON.stringify(added, null, 1)), { model: MODEL, label: 'prove the styles', phase: 'Prove' })

return { prepared, added, missing: styles.filter(s => !added.some(a => a.key === s.key)).map(s => s.name), proof }
