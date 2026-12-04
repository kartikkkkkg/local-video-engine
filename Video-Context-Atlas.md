# Video Context Atlas — what the Local Video Engine can make

**For:** Kartik · **Date:** 2026-12-04 · **Goal:** `goal_e90dafaced73`
**Samples:** `files/persona-examples/context-videos/` (7 new) + `files/persona-examples/sample-videos/` (5 earlier)

## The core idea: one persona, many contexts

A **persona** is locked forever: same face, outfit, voice, world, catchphrases.
A **context** is a repeatable situation the persona can be dropped into: office Monday, Diwali night, a podcast debate, a haunted hostel.

The engine keeps these separate on purpose:

- **Persona Pack (locked):** character bible, style + character LoRAs, IP-Adapter sheet, locked voice, palette, caption system.
- **Context Pack (swappable):** set/location, situation, beat template, shot list from the 12 camera moves, hook formula, props.

That separation is what makes the channel feel premium *and* fresh: viewers recognise the character in one second, but the situation is new every reel. It is also what makes production fast — a new context reuses the locked persona, only the set and beats change.

## Production tiers (how each context gets made locally)

| Tier | How it renders | Best for | Speed on the M5 Pro 64GB |
|---|---|---|---|
| **R — Rig-fast** | Rigged cut-out characters + Rhubarb lip sync + approved keyframes | Talking, podcast, POV dialogue, myth-vs-reality | Minutes per reel once rigged. Daily volume lives here. |
| **H — Hybrid** | Wan 2.2 hero shots (wide/action) + rig closeups | Daily-life skits, storytime, festival, horror-comedy | A few Wan shots per reel; batch overnight. |
| **W — Wan-spectacle** | Full Wan 2.2 A14B/Animate, 5s shots, upscaled | Dance, travel, action, long-form scenes | Slowest, highest motion quality. Pre-V0 estimate: ~15–35 min per 5s 720p shot; V0 benchmarks on Kartik's Mac replace this estimate. |

The 24/7 render queue Kartik approved means Tier W is a scheduling choice, not a blocker: rig-fast reels ship daily, spectacle shots render overnight.

Voices: Chatterbox (MIT, cloned per character) for dialogue, Kokoro (Apache 2.0) for narrator/drafts. Sample reels in this pack use the Piper stand-in voice only to prove timing; the real engine voices are locked in V1.

## The 15 contexts

### 1. Daily-life roommate comedy — *sample: earlier anime-pair reel*
- **What:** Tiny everyday disasters: rent day, chai spills, maid holidays, landlord visits, Swiggy orders, WiFi deaths.
- **Example hook:** "POV: rent is due and both roommates suddenly become philosophers."
- **Beats:** normal moment → small disaster → overreaction → jugaad fix → selfie ending.
- **Viral mechanic:** relatability = shares ("this is us") + tags in comments.
- **Money:** food, fintech, D2C and app integrations sit naturally inside the set.
- **Tier:** H. Indoor reusable set = easiest consistency in the whole atlas.

### 2. POV gags — *sample: `ctx-office-pov.mp4`*
- **What:** One relatable point-of-view situation, told in 4 beats, ending on a loopable line.
- **Example hook:** "POV: Monday, 9 AM. The laptop opens itself."
- **Beats:** hook frame → escalation → chai-break relief → "same time tomorrow" loop.
- **Viral mechanic:** fastest format to understand in scroll; loops inflate watch time.
- **Money:** office, edtech, productivity brands.
- **Tier:** R/H. The single best reach format to start Channel 1 with.

### 3. Storytime serials — *sample: `ctx-storytime.mp4` (Part 1 cliffhanger)*
- **What:** One mini-story split into Part 1/2/3 with a cliffhanger every 20–30 seconds.
- **Example hook:** "She found a letter in the old cafe. It had her name — in her handwriting. But she never wrote it."
- **Beats:** mystery setup → twist → bigger twist → "Part 2 tomorrow."
- **Viral mechanic:** follows + profile visits. This is the format that converts viewers into an audience, and it bridges directly to long-form later.
- **Money:** series sponsorships, compilations, long-form watch time.
- **Tier:** H. Uses the full 12 camera-move library (Pan → TwoShot → PushIn → CraneOut).

### 4. Podcast banter — *sample: `ctx-podcast-banter.mp4`*
- **What:** Two characters at microphones debating a hot take, hot takes clipped like a real podcast.
- **Example hook:** "Will AI take your job? Even the cat's job?"
- **Beats:** confident claim → shocked reaction → funny rebuttal → quotable closer.
- **Viral mechanic:** comments argue with the take; clips travel without context.
- **Money:** the most brand-safe format in the atlas — sponsors love a fixed set and fixed hosts.
- **Tier:** R. Fixed set + rigged dialogue = cheapest premium format to produce at volume.

### 5. Myth vs Reality / How it works — *sample: `ctx-myth-reality.mp4`*
- **What:** A common belief, then the funny truth, in character.
- **Example hook:** "Myth: restarting WiFi fixes everything. Reality: we just wait and pray."
- **Beats:** myth card → reality gag → myth two → reality punchline.
- **Viral mechanic:** saves and shares ("send this to someone who needs it").
- **Money:** tech, money and education brands; natural crossover with THE NEXX AI later if Kartik wants it.
- **Tier:** R. Captions carry the structure, so it works muted.

### 6. Silent loop comedy — *sample: `ctx-silent-loop.mp4`*
- **What:** No dialogue. Expressions, props and captions only. Last frame loops into the first.
- **Example hook:** "POV: just one more episode." → "It is 3 AM." → "One more?"
- **Beats:** setup → time jump → temptation → loop restart.
- **Viral mechanic:** language-free = global audience; seamless loops multiply views per viewer.
- **Money:** merch and plush potential is highest here; works in every country without dubbing.
- **Tier:** R. Fastest renders in the atlas; ideal filler between hero reels.

### 7. Influencer vlog / GRWM / unboxing
- **What:** The persona vlogs their day: morning routine, gym, unboxing, "day in my life."
- **Example hook:** "Day 47 of being an influencer. The ring light fears me now."
- **Beats:** intro to camera → daily task goes wrong → recovery → follower shoutout.
- **Viral mechanic:** parasocial growth — viewers follow the *life*, not just the jokes.
- **Money:** the classic influencer stack: unboxings, routines, product demos in character.
- **Tier:** H. Ring-light set is reusable; props change per episode.

### 8. Reaction / trend-jack
- **What:** The persona reacts to a trend, meme format or viral audio within 24–48 hours, in character.
- **Example hook:** "Everyone is doing this trend. We did it wrong on purpose."
- **Beats:** trend setup → persona twist → payoff → duet-bait ending.
- **Viral mechanic:** borrows existing momentum; speed matters more than polish.
- **Money:** trend-timed brand posts.
- **Tier:** R. Only possible because the rig tier renders in minutes. Note: original twists only — recreate structures, never copy another creator's footage or script.

### 9. Festival & seasonal specials — *sample: `ctx-festival-diwali.mp4`*
- **What:** Diwali, Holi, Eid, Christmas, IPL season, exam season, monsoon, New Year — the persona inside the moment everyone is already posting about.
- **Example hook:** "Diwali rule two: one laddu is never enough."
- **Beats:** ritual setup → sweet/food gag → celebration → greeting selfie.
- **Viral mechanic:** seasonal search + shares spike hard for 3–5 days per festival.
- **Money:** festive brand campaigns pay premium rates; greeting-card shares carry the persona into family groups.
- **Tier:** H. One festival set per year, reused annually with new beats.

### 10. Office / WFH / data-analyst life — *sample: `ctx-office-pov.mp4`*
- **What:** Meetings that could be emails, Excel horror, standup lies, appraisal season, WFH vs office wars.
- **Example hook:** "One spreadsheet. Four thousand rows."
- **Beats:** task arrives → spreadsheet dread → chai survival → balcony selfie.
- **Viral mechanic:** niche authority — Kartik actually lives this world, so jokes land true.
- **Money:** SaaS, edtech, hiring and productivity sponsors.
- **Tier:** R/H. Desk set + screen props; spreadsheet gags need no complex motion.

### 11. Horror-comedy / mystery — *sample: `ctx-horror-comedy.mp4`*
- **What:** Cute-scary setups with a soft payoff: haunted PG, midnight noises, mysterious shadows.
- **Example hook:** "Midnight. Something moved in the hostel."
- **Beats:** dark setup → growing shadow → reveal (a kitten) → "now the ghost lives with us."
- **Viral mechanic:** tension holds watch time to the reveal; series potential ("Hostel Ghost, Ep 2").
- **Money:** Halloween/seasonal specials, series sponsorships.
- **Tier:** H. Lighting does the work; Wan handles torch/shadow motion.

### 12. Romance / bestie soft comedy
- **What:** Sweet, funny pair dynamics: forgotten anniversaries, last-bite fights, apology chai.
- **Example hook:** "He spilled the coffee. Again. She forgave him. Again."
- **Beats:** small crime → dramatic reaction → soft apology → selfie peace treaty.
- **Viral mechanic:** saves + couple-tags; broadens the audience beyond comedy-only viewers.
- **Money:** gifting, food, jewellery and D2C brands.
- **Tier:** H. Expression sheets carry it; the earlier anime-pair sample is this context.

### 13. Travel / city explorer / street food
- **What:** The persona explores Bengaluru (later: Jaipur, Mumbai, mountains): metro chaos, street food rankings, PG hunting.
- **Example hook:** "Rating Bengaluru street food until we find a 10/10 dosa."
- **Beats:** arrival → tasting chaos → ranking → winner celebration.
- **Viral mechanic:** local audiences share city content aggressively; series formats ("Ep 4: Indiranagar") build return viewers.
- **Money:** local restaurants, travel and city brands.
- **Tier:** W/H. New backgrounds per episode = most Wan work; best as a weekly hero, not daily.

### 14. Challenge / game / ranking formats
- **What:** Guess-the-price, tier lists, would-you-rather, "rank these chai stalls," comment-decides formats.
- **Example hook:** "You pick our next outfit. Wrong answers only."
- **Beats:** question → persona attempts → audience verdict → next-episode hook.
- **Viral mechanic:** comments are the content — the algorithm reads them as engagement gold.
- **Money:** polls and challenges are sponsor-friendly and cheap to produce.
- **Tier:** R. Mostly captions, props and expressions.

### 15. Long-form bridge (later phase)
- **What:** 3–8 minute story episodes, compilations of serials, "full story" cuts for YouTube.
- **Example hook:** "The full story of the cafe letter (Parts 1–5)."
- **Beats:** same shot engine, more scenes, story bible arcs.
- **Viral mechanic:** YouTube watch time + search; compilations monetise the back catalogue.
- **Money:** mid-roll ads, series deals — this is where per-video revenue compounds.
- **Tier:** W. Only after V1 proves one premium reel end-to-end (Kartik's video-first sequencing).

### 16. Question-hook story series — the Kahani lane — *sample: `ctx-kahani-din1.mp4`*
Added 2026-12-04 from Kartik's reference reel [@theharshchouksey, 2026-11-13](https://www.instagram.com/reel/DfsZU3YB7pg/) (fetched and verified via Instagram the same day: 51s tutorial reel, 3,057 likes, 9,161 comments).

- **What the reference shows:** the creator analyses animated mythology story reels (page `maya_effects`) and claims six reels from two pages totalled 83.8M views, one at 20.6M — *those view figures are the creator's claims in the reel, not independently verified here*. His three-part formula: (1) open with a question so viewers stay for the answer, (2) one consistent visual style daily, run as a numbered series ("Hanuman Chalisa Din 1"), (3) animation built in code from a one-line prompt (script, scenes and captions generated), demoed with a code-animated Hanuman flying with a mountain. His funnel — comment "KAHANI" + follow for a free guide — is visibly working: 9,161 comments against 3,057 likes is a comment count roughly 3× the like count, which only happens when a comment keyword drives the behaviour.
- **The context:** faceless animated story reels from public-domain story worlds — Ramayan, Mahabharat, folk tales, history mysteries, moral stories. Every reel opens with a Hindi/Hinglish question ("Lakshman 14 saal soye kyun nahi?"), tells the story in 4–6 scenes, and pays the answer off at the end. Series numbering (Din 1, Din 2…) turns single reels into a daily habit.
- **Why it matters for Kartik's engine:** story supply is effectively infinite and free (no script bottleneck, no copyrighted IP), the question hook is pure retention engineering, and code-built scenes are the fastest, most consistent production method in this atlas — zero face drift by construction. It is the only context here with creator-presented evidence at 20M-view scale in the Indian market.
- **Our premium upgrade (how we beat pure code animation):** their lane is code-only, which caps motion quality. Our engine runs the same structure at a higher tier: locked storybook style + character sheets per story, code/rig scenes for exposition, Wan 2.2 hero shots for flight/action/emotion peaks, Hindi character narration (Chatterbox), and the 12 camera moves. Fully local equivalent of their Claude step: Kartik's local qwen3:32b (already in his Mac model pack) drafts scene code/scripts, Remotion/PIL puppets render, Whisper timings drive captions. No cloud dependency.
- **Sample built:** `ctx-kahani-din1.mp4` (21.8s) — "Why did Lakshman not sleep for fourteen years?" told in six shots (PushIn → Pan → PushIn → TwoShot → Pan → CraneOut) ending on "Follow for Din 2." English stand-in narration proves structure; the real lane runs Hindi narration with the Hindi question as the on-screen hook. The Urmila sleep story is a beloved folk telling of the Ramayan tradition; the lane treats sacred stories respectfully and labels folk variants as folk tellings.
- **Viral mechanic:** question = open loop; answer at the end = completion rate; Din numbering = return viewers; family sharing (WhatsApp forwards) carries devotional/folk stories further than comedy.
- **Money:** India's devotional/family audience is one of the largest monetisable audiences on YouTube/Instagram; festival tie-ins, long-form compilations ("Ramayan Kahaniyan — full season"), and brand-safe sponsorships. Guardrails: respectful treatment always, accurate sourcing, AI disclosure, no mockery of sacred figures, no graphic violence.
- **Tier:** R for daily episodes (code/rig), H for hero episodes (Wan flight/action shots). Fastest path to daily posting in the atlas.
- **Kahani hooks bank:** "Hanuman ji ne pahad kyun uthaya tha?" · "Karna ne kavach kyun daan kiya?" · "Shabari ke ber Ram ne kyun khaye?" · "Eklavya ne angootha kyun diya?" · "Sita ji ko agnipariksha kyun deni padi?" (handle with care) · "Krishna ne Sudarshan chakra kab uthaya?" · "Bheeshma ko iccha-mrityu ka vardaan kaise mila?" · "Jatayu ne Ravan se ladne ki himmat kaise ki?" · "Prahlad ko aag kyun nahi jala payi?" · "Arjun ko Geeta ka updesh kyun mila?"
- **Strategic choice it creates:** Kahani lane = proven demand, fastest production, weaker originality moat (anyone can tell these stories; style + voice + consistency are the moat). Persona comedy (contexts 1–14) = original IP Kartik owns, stronger long-term brand/merch, slower start. They are not mutually exclusive: Kahani can be Channel 1 (fastest monetisation path) with persona comedy as Channel 2, or the reverse. Recommendation in the closing section.

## Hooks bank (ready to shoot)

**POV / daily-life**
1. POV: rent day and everyone becomes a philosopher.
2. POV: mom calls during a meeting. Camera on.
3. POV: the maid is on leave. For one day. Allegedly.
4. POV: 11:59 PM and the assignment remembers you.
5. POV: your roommate says "just taste this experiment."

**Storytime**
6. The cafe letter had her name. In her handwriting.
7. Our PG owner has a rulebook. Rule 7 makes no sense.
8. The last metro passenger was wearing my jacket.
9. Grandma's recipe book has a page nobody can read.
10. The hostel ghost only appears on Sundays.

**Podcast / myth**
11. Will AI take your job? Asking for a cat.
12. Myth: expensive chai tastes better. Reality: cutting chai wins.
13. Hot take: Monday is just Sunday's villain arc.
14. Myth: cats sleep all day. Reality: we run the house.
15. Ranking every office meeting by chai quality.

**Silent / loop**
16. Just one more episode. (3 AM edition)
17. The snooze button saga, part 9.
18. One more bite. The plate disagrees.
19. Gym day one vs gym day never.
20. The last slice negotiation.

**Festival / seasonal**
21. Diwali rule two: one laddu is never enough.
22. Holi colours: before, during, permanently.
23. IPL final: our friendship is paused for 3 hours.
24. Exam week: the syllabus vs our confidence.
25. Monsoon: Bengaluru traffic, but make it a boat race.

**Challenge / comments**
26. You choose our next city. Wrong answers only.
27. Guess the price: PG edition.
28. Rank these 5 chai stalls. Fight in comments.
29. Would you rather: no WiFi or no chai?
30. We recreate your funniest comment. Tomorrow.

## Recommended Channel 1 core trio

Start with three contexts that cover the three algorithm signals, then rotate specials around them:

1. **POV + daily-life (reach):** shares and tags bring new viewers.
2. **Storytime serial (retention):** cliffhangers convert viewers into followers and build the long-form bridge.
3. **Podcast / myth-vs-reality (saves + money):** saves, arguments in comments, and the cleanest sponsor surface.

Silent loops fill gaps and travel globally. Festival specials spike on schedule. Travel and horror-comedy become weekly heroes once the core trio is proven. Every context above runs on the *same* locked persona — that is the whole point of the factory.

**Updated recommendation after the Kahani reference (2026-12-04):** run two lanes on one engine. **Lane A — Kahani story series** (context 16) is the fastest credible path to views and monetisation in India: proven question-hook structure, infinite public-domain stories, code/rig production that can post daily from week one. **Lane B — original persona comedy** (core trio above) builds IP Kartik owns outright. If only one channel can launch first, launch Kahani first for cash-flow and audience proof, then clone the factory for the persona channel — the style/voice/consistency system is shared, so Lane A literally builds Lane B's infrastructure. If Kartik's priority is owning a character brand above speed, reverse the order. Either way, V0/V1 work (Mac setup, style lock, voice lock, code-scene renderer) is identical.

## Honest limits (what we should not promise yet)

- **Photoreal human influencers:** hardest consistency problem in local generation, plus stricter AI-disclosure expectations. Stylised personas (anime, plush, 3D cat/robot) stay premium and recognisable; photoreal humans drift. Not a Channel 1 direction.
- **Copyrighted characters or copied scripts:** original personas and original beats only. Trend formats are recreated as structures, never lifted footage.
- **Long-form first:** Kartik's sequencing stands — one premium 35–45s reel proven locally (V1/V2) before long-form or full automation.
- **Render times are pre-V0 estimates** until benchmarked on Kartik's exact M5 Pro. The atlas tiers are designed so daily output never depends on the slowest tier.

## Sample map (watch these)

| Sample file | Context | What it proves |
|---|---|---|
| `ctx-office-pov.mp4` | POV + office life | /POV → /PushIn → /TwoShot → /CraneOut on one duo |
| `ctx-podcast-banter.mp4` | Podcast | Fixed set, two hosts, whip-pan rebuttal timing |
| `ctx-festival-diwali.mp4` | Festival special | Same duo, festive wardrobe, seasonal set |
| `ctx-horror-comedy.mp4` | Horror-comedy | Tension → reveal → soft payoff, Part 2 hook |
| `ctx-silent-loop.mp4` | Silent loop | Caption-only comedy, loop ending = opening line |
| `ctx-storytime.mp4` | Storytime serial | Mid-century duo, cliffhanger structure |
| `ctx-myth-reality.mp4` | Myth vs Reality | Save/share format on the cat persona |
| `ctx-kahani-din1.mp4` | Question-hook story series (Kahani lane) | 21.8s Lakshman story: question hook → 6 scenes → answer payoff → Din 2 card |
| Earlier: `anime-pair.mp4`, `plush-duo.mp4`, `cat-influencer.mp4`, `tech-weird.mp4`, `midcentury-duo.mp4` | Persona directions | Character worlds to choose Channel 1 from |

Sample voices are Piper stand-ins for timing proof. Real character voices (Chatterbox clones + Kokoro) lock in V1, and real motion comes from Wan 2.2 + the rigged layer on the Mac Mini — these samples prove format, framing and camera language, not final render quality.

## Next decision for Kartik

Pick (a) the Channel 1 persona world and (b) confirm the core trio above — or swap any context in/out. Then V0 (Mac setup + benchmarks) and V1 (character bible + LoRAs) build exactly that persona, and the first full 35–45s reel is shot in the lead context.
