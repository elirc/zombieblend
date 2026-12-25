export const meta = {
  name: 'creature-wave',
  description: 'Build one art-style wave of demon dogs and bosses in Blender, review it, and fix weak ones',
  phases: [
    { title: 'Kit', detail: 'build the shared kit, or fix the faults the last wave reported in it' },
    { title: 'Build', detail: 'a few lanes, each building two creatures at a time' },
    { title: 'Review', detail: 'one art and technical review of the whole wave' },
    { title: 'Fix', detail: 'rework whatever the review sends back, and refresh older creatures' },
  ],
}

// root: the project folder. kit: the kit folder to build with. sheet: name of the contact sheet when a style gets more creatures
// later, so that its first sheet stays. refresh: finished creatures from earlier waves to rebuild with the improved kit, or nothing.
// To go on after an interruption: earlier: creatures built in a stopped run, [{ name, type, folder, report }], where report is the file with
// the builder's own report. They join the review. reviewFile: the finished review of a stopped run; the creatures in earlier are then the
// ones it sent back, so nothing is built or reviewed and only they are repaired, all at once.
const { root: ROOT, wave, style, folder, lanes = [], buildKit, kitIssuesFile, newStyle, refresh, kit: KIT = 'art\\kit', sheet: SHEET = folder, earlier = [], reviewFile } = args
const MODEL = 'claude-opus-5-6' // the user wants Opus 5.6 agents only

const COMMON = `Project folder: ${ROOT}
You are helping build "Midnight Midway", a Roblox co-op zombies game set in an abandoned carnival. The user asked for dozens of bosses and demon dogs in different sizes, shapes and art styles, large and slow-moving, built in Blender.
Read docs\\CREATURE_QUEUE.md in full first. It holds the rules, size classes, checks, the design list, and how to run Blender. Follow it.
The PC is shared and its processor is often full. Run one heavy job at a time, keep each command to a few minutes, and never stop a process you didn't start. Don't touch Studio, don't upload anything, and don't delegate to other agents.`

const BUILD_SCHEMA = {
  type: 'object',
  required: ['assets', 'kitIssues'],
  properties: {
    assets: {
      type: 'array',
      items: {
        type: 'object',
        required: ['name', 'type', 'sizeClass', 'folder', 'glb', 'hero', 'silhouette', 'motion', 'sizeStuds', 'triangles', 'checksPassed', 'failedChecks', 'weakPoints'],
        properties: {
          name: { type: 'string' },
          type: { type: 'string', enum: ['dog', 'boss'] },
          sizeClass: { type: 'string', description: 'S, M, L, XL or boss' },
          folder: { type: 'string', description: 'absolute path' },
          glb: { type: 'string', description: 'absolute path' },
          hero: { type: 'string', description: 'absolute path' },
          silhouette: { type: 'string', description: 'absolute path' },
          motion: { type: 'string', description: 'absolute path' },
          sizeStuds: { type: 'string', description: 'width x length x height, measured from the GLB' },
          triangles: { type: 'integer' },
          checksPassed: { type: 'boolean', description: 'true only if every check in the rules ran on the final GLB and passed' },
          failedChecks: { type: 'array', items: { type: 'string' }, description: 'failed or skipped checks, with numbers' },
          weakPoints: { type: 'string', description: 'honest view of what still looks weak' },
        },
      },
    },
    kitIssues: { type: 'array', items: { type: 'string' } },
  },
}

const REVIEW_SCHEMA = {
  type: 'object',
  required: ['verdicts', 'sheet', 'summary'],
  properties: {
    verdicts: {
      type: 'array',
      items: {
        type: 'object',
        required: ['name', 'verdict', 'problems'],
        properties: {
          name: { type: 'string' },
          verdict: { type: 'string', enum: ['keep', 'fix'] },
          problems: { type: 'array', items: { type: 'string' }, description: 'specific and actionable, most important first' },
        },
      },
    },
    sheet: { type: 'string', description: 'absolute path of the wave contact sheet' },
    summary: { type: 'string' },
  },
}

let kitUpkeep = null
if (buildKit) {
  phase('Kit')
  const kit = await agent(`${COMMON}

Your job is the shared kit in art\\kit\\, which about 25 later agents will use to build creatures quickly and well.

Good code already exists: art\\zombies\\scripts (creature.py, crig.py, cmotion.py, cbuild.py, cstage.py, cglb.py, zsdf.py, zcore.py, zlib_common.py), art\\hounds\\scripts, art\\bosses\\humanoid\\scripts, and the hard-surface tools in art\\bosses\\machine\\scripts. Their two authors are still working there, so copy what you need and never edit or move the originals.

Make a self-contained kit that:
- sculpts soft, organic and hard-surface parts, and paints them without locking every creature into one look. Each wave has its own art style, so materials and palettes must be easy to swap, with a few ready-made surface recipes (wax, chipped tin, barnacle and wet wood, paper and ink, ice, bark and straw)
- offers starting rigs for a quadruped, a two-headed quadruped, a humanoid boss, a gliding skirt boss and a multi-limbed boss, all resizable
- includes default heavy walk, bite, howl, slam, sweep, stagger and death clips that adapt to a rig's proportions and can be overridden
- has a fast preview in plain Python, plus one command each for building and exporting, verifying the exported GLB, checking motion, and rendering the four required previews
- works from any asset folder at the paths in the rules, and runs Blender only through tools/blender-queue.sh

Write art\\kit\\README.md: a quick start, a complete small example, the functions people need, common mistakes, and typical run times. Prove the kit by building one simple test dog and one simple test boss end to end in art\\kit\\example\\, and look at the renders yourself. Fix what fails.

Return a short summary: what works, what doesn't, and measured run times.`, { model: MODEL, label: 'kit', phase: 'Kit' })
  if (!kit) return { error: 'The kit agent did not finish, so no creatures were started.' }
  log('Shared kit is ready, starting the ' + style + ' wave')
}

if (kitIssuesFile) {
  phase('Kit')
  const upkeep = await agent(`${COMMON}

You maintain the shared kit in art\\kit\\. No creature is being built right now, so you are the one agent allowed to edit it. The rule in the queue document against editing the kit is for creature builders.
The last wave's builders listed its faults in ${kitIssuesFile}. Several of them wrote working fixes in their own asset folders. Fix the faults in the kit so that the next builders don't meet them again.

1. First copy the whole art\\kit folder to art\\kit-versions\\before-wave-${wave}\\. Never delete that copy.
2. Order: follow the file's own list of what to do first. After that, anything that spoils every creature or lets a check pass when it should not, then what costs builders time, then small traps. If something is not worth fixing, document it in the README instead.
3. Read the notes for "${style}" in the queue document and make any change to the kit that they ask for, such as a glow colour. Look at it in a render, next to the earlier styles.
4. Make the kit agree with the rules in docs\\CREATURE_QUEUE.md, including the texture sizes, the death-clip rule and hitRadius.
5. Keep existing sculpt.py files working. Changing a default is fine if an old script still builds.
6. Prove it: rebuild both creatures in art\\kit\\example\\ end to end and look at the renders. Copy two finished creatures from the last wave, one dog and one boss, to art\\kit-versions\\trial-wave-${wave}\\, rebuild those copies with the new kit, and compare them with the originals by eye and by number. Never write into the original asset folders. Run verify and motion on every creature of the last wave without changing its files.
7. Update art\\kit\\README.md so it describes the kit as it is now.
${newStyle ? `8. The kit has no materials for "${style}" yet. Read the style and its eight creatures in the queue document, add a style with its surface recipes and glow colours, and any starting rig those body types need and the kit lacks. Show each recipe on balls with the swatches command, look at them, and make sure they can't be mistaken for an earlier style.\n` : ''}
Return a short summary: what you fixed, what you left and why, the before and after numbers, and anything that got worse.`, { model: MODEL, label: 'kit upkeep', phase: 'Kit' })
  if (!upkeep) return { error: 'The kit upkeep agent did not finish, so no creatures were started.' }
  kitUpkeep = upkeep
  log('Kit faults from the last wave are dealt with, starting the ' + style + ' wave')
}

const fixPrompt = (list, problems) => `${COMMON}

A reviewer sent these wave ${wave} ("${style}") creatures back. Fix every listed problem in the existing asset folders, keep what already works, rerun all the checks on the new GLB, and render all four previews again. If you disagree with a point, explain why in weakPoints instead of ignoring it. The kit guide is ${KIT}\\README.md.
If the scripts in an asset folder are newer than its GLB, an earlier run was interrupted partway through these repairs: read what it changed, keep what is sound and carry on. Make sure the version from before the repairs is in versions\\ first.
${JSON.stringify(list, null, 1)}
${problems}
When you finish, rebuild art\\sheets\\${SHEET}.png and art\\sheets\\${SHEET}_silhouettes.png so they show the new images, with the same layout. Others may be repairing creatures of the same sheet, so read all the pictures again just before you write it.`

if (reviewFile) {
  phase('Fix')
  const repaired = await parallel(earlier.map(a => () => agent(
    fixPrompt([a], `The review is in ${reviewFile}. Read the verdict on ${a.name} there; its problems are the ones to fix.`),
    { model: MODEL, label: 'fix ' + a.name, phase: 'Fix', schema: BUILD_SCHEMA })))
  return {
    wave, style, assets: repaired.filter(Boolean).flatMap(r => r.assets), kitIssues: repaired.filter(Boolean).flatMap(r => r.kitIssues),
    unfinished: earlier.filter((_, i) => !repaired[i]).map(a => a.name),
  }
}

const buildPrompt = job => `${COMMON}

Build these creatures for wave ${wave}, "${style}": ${job.names.join(' and ')}. Use the wave's style notes and each one's description in the design list.
Asset folders: art\\${job.type === 'dog' ? 'hounds' : 'bosses'}\\${folder}\\<asset-name-in-lowercase-with-dashes>\\
Read ${KIT}\\README.md and build with that kit, but push past its defaults. The kit gives you the pipeline, not the design. Look at existing hero renders for the quality to match: art\\hounds\\previews\\hound_cinderjowl_hero.png and art\\bosses\\machine\\previews\\grand_cacophony_tq.png. Match their quality, not their style.
Work on one creature at a time. Get the black silhouette right first, then the forms, then the surface, then the motion. Look at every render and keep improving it.
Finish the first creature completely before starting the second. If an asset folder already holds files, an earlier run was interrupted: look at what is there, carry on from it instead of starting again, and finish what is missing.
Report failed or skipped checks honestly, because the reviewer opens the files.`

phase('Build')
const laneResults = await parallel(lanes.map(jobs => async () => {
  const out = []
  for (const job of jobs) {
    const label = job.names.join(' + ')
    let r = null
    try { r = await agent(buildPrompt(job), { model: MODEL, label, phase: 'Build', schema: BUILD_SCHEMA }) } catch (e) { log(label + ' failed: ' + e.message) }
    if (r) log('Built: ' + r.assets.map(a => a.name + (a.checksPassed ? '' : ' (checks open)')).join(', '))
    else log('Not finished: ' + label)
    out.push({ job, result: r })
  }
  return out
}))
const done = laneResults.filter(Boolean).flat()
const built = done.filter(d => d.result && d.result.assets.length)
const unfinished = done.filter(d => !d.result || !d.result.assets.length).map(d => d.job.names).flat()
if (!built.length && !earlier.length) return { wave, style, error: 'Nothing was built', unfinished }

// Runs beside the review and the fixes, because the kit no longer changes once the builders have finished with it.
const refreshing = refresh ? agent(`${COMMON}

The shared kit in ${KIT}\\ has improved since these finished creatures were built. Rebuild them with it, one at a time, so that they meet the rules as they are now. Their designs were approved, so keep every shape, colour and move that works.
${refresh}

For each creature:
1. Copy what is there into its next free versions\\vN folder first, as the rules say. Never touch an older version.
2. Rebuild it from its own scripts, then run verify and motion. Fix what fails, in that creature's own folder.
3. Compare the old and the new hero and clips pictures side by side. If the new one looks worse and you can't put that right, bring the old files back from the version you saved and say so.
When all are done, rebuild the contact sheet and the silhouette sheet of each wave you touched in art\\sheets\\, with the same layout. The kit guide is ${KIT}\\README.md.`, { model: MODEL, label: 'refresh earlier creatures', phase: 'Fix', schema: BUILD_SCHEMA }).catch(e => { log('Refresh failed: ' + e.message); return null }) : null

phase('Review')
const allAssets = [...built.flatMap(d => d.result.assets), ...earlier]
const review = await agent(`${COMMON}

You are the art director and technical reviewer for wave ${wave}, "${style}". You built none of these, so judge what is in the files, not what the builders claim:
${JSON.stringify(allAssets, null, 1)}
${earlier.length ? 'Creatures listed with only a report file were built in an earlier run; the report holds what their builder claimed.\n' : ''}
1. Open each hero, silhouette and motion image. Judge the quality against art\\hounds\\previews\\hound_cinderjowl_hero.png and art\\bosses\\machine\\previews\\grand_cacophony_tq.png.
2. Ask of each: is the silhouette recognisable and different from every other creature so far, including earlier waves? Does a dog read as a dog? Is the style in the shapes, not just the colours? Does it look heavy and menacing? Is it original, and within Roblox's content rules? Could a human face or figure, above all in profile, be taken for a hateful caricature of a people or a religion? Is every human-shaped rear properly covered?
3. Run the kit's checks${KIT === 'art\\kit' ? '' : ' (' + KIT + '\\README.md)'} on the exported GLB files yourself, and compare the results with the builders' numbers.
4. Look at the motion of every clip, including howl, stagger and death, as rendered from the exported GLB, from the side, the front and below. Check large plain surfaces for paint marks that happen to look like a symbol.
5. Join the hero images into one labelled contact sheet at art\\sheets\\${SHEET}.png, and the silhouettes into art\\sheets\\${SHEET}_silhouettes.png. Plain Python is fine for this.

Give each creature one verdict. "fix" is for real problems a player would notice or that would break the game, with exact, actionable changes. "keep" may still list small notes. Don't edit the assets.`, { model: MODEL, label: 'review ' + style, phase: 'Review', schema: REVIEW_SCHEMA })

if (!review) return { wave, style, assets: allAssets, unfinished, reviewed: false, refreshed: await refreshing }

const toFix = new Map(review.verdicts.filter(v => v.verdict === 'fix').map(v => [v.name.toLowerCase(), v]))
const unreviewed = allAssets.filter(a => !review.verdicts.some(v => v.name.toLowerCase() === a.name.toLowerCase())).map(a => a.name)
if (unreviewed.length) log('No verdict for: ' + unreviewed.join(', '))
log(`Review: ${allAssets.length - toFix.size - unreviewed.length} kept, ${toFix.size} to fix`)

phase('Fix')
const fixJobs = [...built.map(d => d.result.assets), ...earlier.map(a => [a])].map(l => l.filter(a => toFix.has(a.name.toLowerCase()))).filter(l => l.length)
const fixLanes = lanes.map((_, i) => fixJobs.filter((_, j) => j % lanes.length === i)).filter(l => l.length)
const fixed = (await parallel(fixLanes.map(list => async () => {
  const out = []
  for (const assets of list) {
    let r = null
    try {
      r = await agent(fixPrompt(assets.map(a => ({ asset: a, problems: toFix.get(a.name.toLowerCase()).problems })), ''),
        { model: MODEL, label: 'fix ' + assets.map(a => a.name).join(' + '), phase: 'Fix', schema: BUILD_SCHEMA })
    } catch (e) { log('Fix failed: ' + e.message) }
    out.push(...(r ? r.assets : assets.map(a => ({ ...a, checksPassed: false, failedChecks: ['fix not finished', ...(a.failedChecks || [])] }))))
  }
  return out
}))).filter(Boolean).flat()

const refreshed = await refreshing
const byName = new Map(allAssets.map(a => [a.name.toLowerCase(), a]))
fixed.forEach(a => byName.set(a.name.toLowerCase(), a))
return {
  wave, style, sheet: review.sheet, reviewSummary: review.summary,
  assets: [...byName.values()], fixed: fixed.map(a => a.name), unfinished, unreviewed, kitUpkeep, refreshed,
  kitIssues: [...new Set(built.flatMap(d => d.result.kitIssues))],
}