# Boğaz Köşkü - build contract (architect: Claude)

Premium casual match-3 for ADULTS (30-65). Restore an abandoned Bosphorus waterside mansion (yalı) room by room.
Loop: win level -> 1 star + coins -> spend stars on restoration tasks -> room transforms -> next.
Everything original: no assets, names, characters, layouts traced from Royal Match or any other game. No candies, no toys, no faces on tiles, no cartoon-kids look.
UI language: Turkish. Developer name: "Svi App Developer". No real-money purchases, no ads, no network, no tracking.

## Look
Dusk on the Bosphorus. Palette: navy #0E1B33 / #16294A, walnut #4A2C1D, burgundy #6E1F2F, ivory #F4EBDC, brushed gold #C9A24B (light #EBCF8A, dark #8A6526), teal accent #2E7F86. Primary button: deep emerald #1F7A5A with gold rim. Restrained gloss, fine gold lines, soft shadows. Type: display "Marcellus"-like serif for titles (OFL font from npm @fontsource, must have Turkish glyphs ğşıİçöü), body "Nunito Sans"/"Figtree" (OFL). Bundle woff2 locally. No bubble letters, no thick outlines.

## Files (kosk/app/src/main/assets/)
index.html, css/ui.css, js/core.js (rules, no DOM), js/levels.js, js/board.js (canvas), js/ui.js (screens/economy/save), js/sfx.js (WebAudio synth), img/*.webp. Plain classic scripts, globals `Core`, `LEVELS`, `Board`, `UI`, `Sfx`. No CDN. Must run on Android WebView 80+ and file://.

## Rules
Board max 9 rows x 9 cols (levels may be smaller / masked). 5 colours: 0 ruby brooch, 1 sapphire perfume bottle, 2 emerald ring, 3 gold pocket watch, 4 amethyst wax seal. Early levels may use 4.
Swap adjacent; an invalid swap returns and costs nothing. Valid swap costs 1 move. Tapping a special costs 1 move and fires it. Swapping a special with any piece also fires it (and any match made).
Match shapes, priority: 5 in line -> 'orb'; L/T (3+3 crossing) -> 'bomb'; 4 in line -> 'arrow' ('h' clears row / 'v' clears column: horizontal match of 4 gives 'v', vertical gives 'h'); 2x2 square -> 'prop'; 3 -> clear. Special appears at the moved cell (or match centre in cascades).
Specials are colourless: arrowH, arrowV, prop (hits its 4 neighbours, then flies to a useful goal target and hits it), bomb (5x5 area), orb (swap with colour: clears that colour; tapped: most common colour).
Combos on swapping two specials: arrow+arrow = row+column; arrow+bomb = 3 rows+3 columns; bomb+bomb = 9x9; prop+prop = 3 props fly; prop+arrow / prop+bomb = prop carries it to target; orb+special = all of most common colour become that special and fire; orb+orb = whole board.
Specials hit by effects chain-fire.
Gravity straight down, refill from the top of each column; pieces slide diagonally under blockers when a cell cannot be fed vertically. No possible move -> reshuffle (free).
Blockers: `crate` (hp1-3, occupies cell, hit by adjacent match or effect), `vase` (hp2, occupies, cracks then breaks), `ivy` (overlay on a piece: piece locked, 1 hit frees), `dust` (layer under piece hp1-2, cleared when a piece on it clears), `drawer` (occupies, colour-keyed: hit only by adjacent matches of its colour or by effects, hp3), `marble` (indestructible wall).
Goals: colour counts, crate, vase, ivy, dust, drawer. Win when all are 0. On win the remaining moves each turn a random piece into an arrow/bomb and fire (bonus coins). Lose at 0 moves: offer +5 moves for 90 coins (repeatable, price x2 each time) or give up (-1 life).
Boosters in level: hammer (one cell), glove (free swap), rowblast, shuffle. Pre-level: start with arrow, bomb, orb.

## Core API (pure, deterministic with seed)
`Core.create(level, seed, opts{pre:['arrow','bomb','orb'], streak:0-3})` -> game. 
game: {rows, cols, cells[r][c] | null for hole, moves, goals:[{type,color?,left,total}], state:'play'|'won'|'lost', coins}
cell: {piece:null|{id,kind:'gem'|'arrowH'|'arrowV'|'prop'|'bomb'|'orb',color}, block:null|{type,hp,max,color?}, ivy:0|1, dust:0..2}
`game.swap(a,b)`, `game.tap(p)`, `game.booster(name,p,p2)`, `game.finale()`, `game.addMoves(n)`, `game.hint()` -> {a,b,shape}. Positions are [r,c]. Actions return an ordered list of STEPS, which board.js animates in sequence; events inside one step run together, each with optional delay `t` in ms:
 {ev:'swap',a,b,back:bool} {ev:'clear',id,at,color,kind,t} {ev:'spawnSpecial',id,at,kind,from:[ids],t} {ev:'fire',kind,at,t,targets,dir?,area?} {ev:'fly',at,to,carry?,t} {ev:'blockHit',type,at,hp,color?,t} {ev:'blockGone',type,at,t} {ev:'ivyGone',at,t} {ev:'dustHit',at,hp,t} {ev:'move',id,path:[[r,c],...],t} {ev:'new',id,kind,color,at,fromRow,t} {ev:'morph',id,kind,at,t} {ev:'goal',index,left,at} {ev:'shuffle',map:{id:[r,c]}} {ev:'moves',left} {ev:'end',state} {ev:'coins',add,at}
A step list always leaves the renderer equal to game.cells. Core.js also exports for node (module.exports).

## Levels
`LEVELS[i] = {n, moves, colors, hard?:1|2, map:[strings], goals:[{type,color?,n?}], drawers?}`. Map legend documented at top of levels.js. 20 levels; tutorial: L1 match, L2 arrow, L3 prop, L4 bomb, L5 orb, then a new blocker every ~2 levels; L10, L15 hard, L20 very hard.

## Images (img/, transparent webp unless noted)
gems g0..g4 (200x200); sp_arrowh sp_arrowv sp_prop sp_bomb sp_orb (200); b_crate1..3 b_vase2 b_vase1 b_ivy b_dust1 b_dust2 b_drawer0..4 b_marble (200, block tiles fill the cell); bo_hammer bo_glove bo_rowblast bo_shuffle (200); i_star i_star0 i_coin i_heart i_moves i_chest i_chestopen i_gift i_settings i_lock i_check i_hammerwork i_map i_book i_trophy (200)
selin_idle selin_happy selin_worry (800x1000, knee-up), selin_head (300x300)
room1_0..room1_5 (opaque 1080x1920): the same room & camera, cumulative restoration: 0 ruined, 1 floor and walls cleaned/repaired, 2 windows and curtains, 3 chandelier lit, 4 fireplace/ornate mirror, 5 sofa, rug, plants: magnificent.
bg_board (opaque 1080x1920): calm dark navy/walnut blurred salon, low contrast behind the board. bg_map (opaque 1080x1920): Bosphorus at dusk with the yalı.
logo_plate (1000x420): refined brushed-gold/navy enamel nameplate, empty centre.

## Economy (localStorage key `bk1`, versioned, try/catch)
lives 5 (+1/20 min), coins start 300, win: 1 star + 40 coins + leftover bonus; hard 2 stars. Win streak 1/2/3 -> start next level with arrow / arrow+bomb / arrow+bomb+orb. Chest every 5 levels (coins + boosters). Daily gift 7-day cycle. Restoration tasks cost 1,2,3,3,4 stars... total for room 1 must be reachable by ~level 13. After level 20: levels replay as "Usta Turu" with a new seed and 2 fewer moves.

## Core notes (details UI must know; see also header of js/core.js)
- spawnSpecial absorbs the `from` pieces: they get no `clear` event. Every other removal (including a special that fires) is a `clear`.
- blockHit only while hp>0; a destroyed block emits just blockGone. move.path includes the start cell. `new.at` is the final cell; `new.path` only for diagonal feeds (entry cell -> at). move/new steps are pure and simultaneous.
- Extra fire kinds: cross, cross3, bomb9, orbAll, orbCombo, hammer, rowblast. `state`/goals are already final when the action returns: animate HUD from goal/moves events.
- Orb colour clear also damages adjacent crates/vases/same-colour drawers once (like a match). rowblast clears the row of p; shuffle booster takes no position. glove = swap(p,p2) with no move cost and no swap-back.
- hint() shape may be tap (a==b), combo, special, orb, bomb, arrow, prop, three. `a` is the piece to drag to `b`.
- addMoves() and booster() return step lists; invalid use returns [].  finale() once, only after 'won'; it ends with another `end` step; game.coins (3 per leftover move) is the leftover bonus.
- tool: node kosk/tool/test_core.js [games]; node kosk/tool/sim.js [games] [--tune] [--level=N].

# V2 (2026-12-24, overrides anything above that conflicts)
Owner's request: gem colours easier to tell apart; the character becomes a YOUNG MAN with the same hair length; at least 100 levels; every 10th level introduces something new among the pieces, clusters that add difficulty; more variety overall. Existing saves (localStorage bk1) must survive.

## V2 gems (6 colours, max separation in hue AND lightness AND silhouette)
0 ruby: pure scarlet red, cushion. 1 sapphire bottle: bright azure/cobalt blue. 2 emerald: vivid lighter green, octagon. 3 pocket watch: solid saturated yellow (enamel face yellow, not ivory). 4 amethyst seal: light vivid magenta-violet, clearly not blue. 5 NEW pearl: large luminous white pearl in a slim open silver-gold drop pendant, teardrop silhouette. Colour 5 is used from level 31 on in some levels (`colors: 6`). Particle/flash colours: 0 #FF2B2B 1 #1E9BFF 2 #21D45A 3 #FFD21A 4 #D94BFF 5 #F4F7FF.

## V2 new elements: one debuts at each multiple of 10, then recurs mixed with the others
All cluster blocks occupy several cells: game.big = [{id,type,r,c,h,w,hp,max,...}]; each covered cell has block {type,big:id}. A hit on any covered cell or adjacent match hits the cluster once per action-step (effects: once per fire event). Pieces fall around them.
- L10 `safe` (Kasa): 2x2 iron-brass strongbox, hp 6. Goal 'safe'.
- L20 `web` (Örümcek ağı): overlay locking a piece like ivy; if a move clears no web, it spreads to one adjacent free gem. Goal 'web' (= clear all; goal.left is live count).
- L30 `key` (Antika anahtar): a falling non-matchable piece (kind 'key'), swappable; collected when it reaches an exit cell (bottom exits marked on the map). Goal 'key'. Next keys spawn from the top until enough.
- L40 `glass` (Kristal fanus): overlay locking a piece, hp 1-3, cracks per hit; piece can be matched in place by neighbours of its colour. Goal 'glass'.
- L50 `turn` (Döner tabla): 2x2 floor turntable; after every move its four contents rotate clockwise (then matches resolve). Not a goal; not blocked cells.
- L60 `cabinet` (Vitrin): 2x2 display cabinet holding 4 coloured objects; each is taken by an adjacent match of its colour (or any effect takes one). Goal 'cabinet'.
- L70 `clock` (Kurmalı saat): a gem of a colour with a countdown; clear it before 0. At 0 it costs 3 moves and resets. Goal 'clock' (clear n).
- L80 `belt` (Yürüyen halı): a path of cells whose contents advance one cell after every move (loop or line with wraparound).
- L90 `oyster` (İnci istiridyesi): 1-cell block that alternates open/closed each move; only takes hits when open; 2 hits release a pearl. Goal 'oyster'.
- L100 `chandelier` (Büyük Avize): 3x3 boss, hp 30, three phases; every 3 moves it drops a web, crate(1) or glass on random gems. Goal 'chandelier'.
End-of-move order: resolve -> clock tick -> turn -> belt -> web spread -> oyster toggle -> boss action -> resolve again. No end-of-move action after winning.
New events (append to step list, same conventions): {ev:'bigHit',id,type,at,hp,cells?,color?,t} {ev:'bigGone',id,type,cells,t} {ev:'webNew',at,t} {ev:'webGone',at,t} {ev:'glassHit',at,hp,t} {ev:'glassGone',at,t} {ev:'keyOut',id,at,t} {ev:'rotate',at:[r,c],ids} (accompanied by normal 'move' events) {ev:'belt',index} (same) {ev:'tick',id,left,t} {ev:'clockRing',id,at,t} {ev:'oyster',at,open,t} {ev:'boss',phase,at:[...],t}. Cell additions: web:0|1, glass:0..3, exit:bool, turn:id|undefined, belt:{i,dir}|undefined, piece.timer.
Combos, boosters, finale, hints, reshuffle and the no-moves check must respect all of them.

## V2 levels
100 levels. 1-9 stay as they are. Multiples of 10 are showcase levels (hard:1, or hard:2 at 50 and 100) with the debuting cluster at the centre of a striking board. Also hard at x5. Within each decade: 1-2 gentle levels practising the new element, then mixes of 2-4 older elements, different goal types, differently shaped boards (hearts-free, elegant: medallion, arch, hourglass, bridge, yalı facade, tulip, compass, islands), move-count and colour-count variation. No two levels should feel alike.
Bot win rate targets (human-like greedy bot): normal 45-70%, x5 hard 30-42%, x10 25-38%, L50 ~25%, L100 ~18%. A gentle "breather" (75%+) after each x10.
After L100: "Usta Turu".

## V2 rooms and economy
5 rooms: 1 Büyük Salon (existing, 5 tasks, cost 1,2,3,3,4), then 4 tasks each: 2 Kütüphane, 3 Mutfak ve Yemek Odası, 4 Kış Bahçesi, 5 Rıhtım ve Cephe (exterior terrace at the water, night, lanterns, boat). Images roomR_0..roomR_4 for R=2..5 (opaque 1080x1920, cumulative). Costs per room 5,5,6,6. Save: keep `tasks` as the global count of finished tasks (0..21), so old saves continue. Hard levels give 2 stars.

## V2 character
KEREM, architect, mid 20s, young man with wavy dark brown chin-to-shoulder-length hair (same length as Selin had). Images kerem_idle/happy/worry (800x1000, waist-up) and kerem_head (300x300). selin_* files are removed; no text mentions Selin.

## V2 images (200x200 per cell; clusters at 200 px per cell)
g0..g5 (recoloured + new); b_safe3 b_safe2 b_safe1 (400x400: intact, dented, nearly open); b_web; b_key (piece); b_exit (cell bottom marker, brass keyhole tray); b_glass3 b_glass2 b_glass1 (dome overlay, gem visible through); b_turn (400x400 brass turntable floor); b_cabinet (400x400 empty lit cabinet, four compartments) + the UI draws small gem objects inside from b_cab0..5 (150x150 little coloured antique objects: 0 red vase, 1 blue teapot, 2 green lamp, 3 yellow clock, 4 violet perfume bottle, 5 white figurine-free porcelain cup); b_clock (ring/bezel overlay with bell top, transparent centre bottom number plate); b_belt (carpet tile, seamless in the vertical direction, arrow motif pointing up; UI rotates it) ; b_oysterc b_oystero; b_chand3 b_chand2 b_chand1 (600x600 chandelier: full, damaged, barely hanging).

# V3 social and engagement (js/events.js, js/club.js, css/social.css, fb/, kosk/firestore.rules)
Separate worker; ui.js owner only adds the hooks below. Everything offline-first: the game is fully playable without internet or Firebase. NEVER show invented players, fake scores or fake online counts.
Hooks ui.js must call if the globals exist (wrapped in try/catch): `Social.init({save, persist, coins(n), life(n), booster(name,n), toast, confirm, openPanel(html)->el, closePanel, goHome, setBack(fn)})` at boot; `Social.onWin({level,hard,movesLeft,coins,stats})`, `Social.onLose({level})`, `Social.onTask({index})`, `Social.homeButtons()` -> [{key,img,label,badge,open()}] rendered as a second icon column on Home (left side, above the character; max 4), `Social.back()` -> true if it handled Back. stats = per-level counters {colors:[6], specials:{arrow,prop,bomb,orb}, combos, blocks:{type:n}, maxCascade}: board/ui collects them from step events. Social data lives in save.social (own subtree, tolerant of absence).
Offline features (events.js): daily tasks (3/day + bonus chest), "Koleksiyon" album of 40 antiques in 8 sets (cards from chests/hard levels, duplicates -> coins), achievements (20, tiered), weekend event "Boğaz Regatası" (Fri-Sun, own progress ladder with 8 reward steps), monthly "Hatıra Defteri" free reward path (30 steps, all free).
Online (club.js, Firebase anonymous auth + Firestore): profile (nickname, one of 12 emblem avatars), Kulüp (club) of up to 30: create/search/join/leave, open or approval-required, roles owner/elder/member, text chat, life requests and donations (max 5 per request, 1 request/4h), weekly club goal chest, club leaderboard and player leaderboard (weekly, from wins), club gift when a member finishes a room. With no config: tidy "Kulüpler yakında" page, nothing broken.
Chat safety: nickname and message Turkish/English profanity filter, 200-char limit, 3 s rate limit, links and phone numbers blocked, report message/player, block player (local + hides), owner/elder can delete and kick, community rules acceptance before first use, delete-my-account-and-data button.

# V4 (2026-12-24 19:20, overrides V1-V3 where they conflict)
Owner: 200 levels, and the player restores a BARRACKS (kışla) instead of a mansion.
**Name shown everywhere: "İstanbul Boğazı"** (folder, applicationId, localStorage key stay unchanged so saves survive). No text mentions köşk/yalı/salon as a mansion.
Theme: a historic 19th-century stone barracks on the Bosphorus, abandoned for years; the player and young captain Kerem bring it back to life. Warm, dignified, nostalgic, peaceful: no combat, no weapons as focus, no real army insignia/unit names/real persons, no politics or religion. Plain burgundy-gold pennants, no national flags. Gems, blocks and palette stay as they are (antiques found in the barracks).
KEREM: "Yüzbaşı Kerem", mid 20s, same chin-to-shoulder wavy hair as already specified (owner's explicit wish), now in an elegant historical-style fictional navy officer's tunic, brass buttons, burgundy stand-collar trim, thin gold piping, leather belt; jacket slightly open or sleeves neat; rolled plan under the arm in idle. File names unchanged.

## V4 places: 9 places, 37 tasks (1st: 5 tasks cost 1,2,3,3,4; others 4 tasks cost 6,6,7,8; `tasks` global 0..37)
1 Karargâh Salonu (existing room1_0..5 art, renamed) 2 Koğuş (iron beds with neat blankets, lockers, cast-iron stove, lamps, boots in line) 3 Yemekhane ve Mutfak (long tables, copper cauldrons, tiles, stove) 4 Talim Avlusu (courtyard: arcades, stone paving, trees, benches, training course of ropes and beams, pennants) 5 Harita Odası (large map table, globes, telegraph/radio, shelves of rolled charts, brass lamps) 6 Revir (white-green infirmary, beds with curtains, medicine cabinets, sunny windows, plants) 7 Ahır (vaulted stable, stalls, saddles, hay, two calm horses in the last state if they look good, lanterns) 8 Bando Odası (drums, brass instruments, music stands, piano, velvet curtains) 9 Nizamiye ve Saat Kulesi (exterior: grand gate, clock tower, long facade on the Bosphorus at dawn, garden, jetty, lanterns: finale).
Images room2_0..room9_4. New bg_map: the barracks with clock tower on the Bosphorus at dusk (same calm centre as before). Already finished V2 room frames that fit (e.g. kitchen) may be adapted.

## V4 levels: 200. Showcase debuts at x10 continue:
- L110 `candle` (Şamdan): 1-cell block; adjacent match lights it, burns 4 moves then goes out; goal 'candle' done when all are lit at the same time (left = unlit count).
- L120 `veil` (Örtülü taş): overlay hiding a gem's colour and locking it until an adjacent clear or effect (also goal).
- L130 `flood` (Su baskını): water rises one row from the bottom every 4 moves (max half the board); flooded pieces are locked but still matchable in place; `valve` blocks (hp 3) are the goal: when all closed the water drains.
- L140 `portal` (Gizli geçit): paired cells; pieces falling into entry A continue from exit B below it elsewhere.
- L150 `piano` (Piyano): 2x3 cluster; shows a sequence of colours; only an adjacent match of the current colour (or one step per special) advances; hp = sequence length 6. Goal.
- L160 `samovar` (Semaver): indestructible helper, 4 adjacent hits fill it, then it throws 2 random specials onto the board and restarts.
- L170 `carpet` (Rulo halı): rolled carpet 1xN occupying N cells; each hit retracts one cell. Goal.
- L180 `mosaic` (Gömülü mozaik): 2x2/2x3/3x3 pictures under dust; found when all their cells are free of dust. Goal.
- L190 `cat` (Kışla kedisi): a grey cat sits on a gem (locks it) and hops to another gem after each move; 3 hits to send it off. Goal.
- L200 `tower` (Saat Kulesi): 3x4 boss, hp 40; shows a colour that changes every 3 moves: matches of that colour do 3 damage, others 1, effects 2; every 4 moves drops obstacles from {web,crate,veil,clock}. Goal.
End-of-move order additions: ... -> candle -> flood -> cat -> boss. Events: {ev:'bigHit'/'bigGone'} for clusters; {ev:'candle',at,lit,left,t} {ev:'veilGone',at,t} {ev:'flood',rows,t} {ev:'valveHit'/'valveGone',at,hp,t} {ev:'warp',id,from,to,t} {ev:'pianoNext',id,color,t} {ev:'samovar',at,fill,spawn?,t} {ev:'carpet',id,cells,t} {ev:'mosaicFound',id,cells,t} {ev:'cat',id,from,to,hp,t} {ev:'towerColor',id,color,t}. Targets: same win-rate scheme; L150 ~25%, L200 ~15%; no difficulty creep that frustrates between showcases. "Usta Turu" after L200. Map: 200 nodes, 20 chapters.
Images: b_candle0 b_candle1; b_veil; b_water (tile, semi-transparent) b_valve; b_portala b_portalb; b_piano (400 wide x 600 high? use 600x400, 2 rows x 3 cols); b_samovar; b_carpetroll b_carpetbody; b_mosaic1..3 (400x400, 600x400, 600x600); b_cat (piece overlay) ; b_tower3 b_tower2 b_tower1 (600 wide x 800 high: 4 rows x 3 cols).

## V4 correction: Kerem's hair is SHORT (neat officer's cut, ears visible). Overrides every earlier hair note.

## V2 Core notes (API ready; core.js is final for V2 elements)
- game.big = [{id,type:'safe'|'cabinet'|'chandelier',r,c,h,w,hp,max,items?:[colour|-1 x4: TL,TR,BL,BR]}]; covered cell block = {type,big:id} (no hp on the cell). Destroyed clusters are removed from game.big.
- game.turns=[{r,c}] (top-left of each 2x2 turntable, cells have turn:index). game.belts=[[[r,c],..]] (cells have belt:{i,dir:'u'|'d'|'l'|'r'} = direction to next cell). Overlays/blocks never sit on turn or belt cells.
- cell: {piece, block, ivy, web:0|1, glass:0..3, dust, exit:bool, turn?, belt?}. Oyster block {type:'oyster',hp:2,max:2,open}. piece.kind may be 'key' (color -1); piece.timer on clock gems (default start level.timer||10).
- bigHit{id,type,at,hp,slot?,color?} (slot/color = cabinet object taken); bigGone{id,type,cells,slot?,color?} (no bigHit for the last hit).
- webNew{at} webGone{at} glassHit{at,hp} glassGone{at} keyOut{id,at} (remove piece) tick{id,left} clockRing{id,at} (followed by moves, then tick with reset value) oyster{at,open}
- rotate{at,ids:[TL,TR,BR,BL ids|null]} and belt{index}: same step as the plain move events of those pieces (path = [from,to]; wrap:true on a belt's non-adjacent last->first move).
- boss{phase 1..3, drop:'web'|'crate'|'glass', at:[...]}: put that overlay/1-hp crate on each cell; for crate the pieces are removed by `clear` events earlier in the same step.
- new.kind may be 'key'; new.timer present for clock gems. morph removes a timer.
- goals: web/glass = overlaid cells left (web left can go UP via goal events; total stays initial); safe = safes; cabinet = objects left; chandelier = hp left (30); oyster = oysters; key = keys still to collect; clock = clock gems still to clear.
- hammer returns [] on a key, closed oyster or marble. Boosters never trigger end-of-move actions (tick/turn/belt/web/oyster/boss).

## V5 growth: the game will later grow to 400, 800, 1000 levels
Nothing may hardcode 200 levels, 20 chapters, 9 places or 37 tasks: derive from LEVELS.length and data tables. Elements, places and tasks are table-driven so new ones are added by data. levels.js may be split into packs (levels/p001.js per 100). The level-making tool (kosk/tool/makelevels.js: templates + element mix + auto-tuning + validation, seeded, `--from=201 --to=400`) is a permanent deliverable, documented at its top.
Save: `level` is the next real level. When the player finishes the last level show "Yeni bölümler yolda"; replaying ("Usta Turu") is an optional side mode with its own counter and must never change `level`, so an update with more levels continues at LEVELS.length_old+1.

# V6 (2026-12-24 19:30, overrides V4 places; the "no weapons" rule of V4 is lifted by the owner)
The surroundings of the barracks are restored too, and equipment is prepared for the army. Period: fictional 19th century. Weapons appear as crafted antiques (swords, muskets, bronze cannons), respectfully, never used on people: no blood, no enemies, no real units/nations/persons, no real-world build instructions.

## V6 places: 10 places, 41 tasks (1st: 1,2,3,3,4; others 5,6,6,7)
1 Karargâh Salonu (room1 art) 2 Koğuş 3 Yemekhane ve Mutfak 4 Talim Avlusu 5 Harita Odası 6 Demirhane ve Silahhane (forge, anvils, racks of swords and muskets, armour stands) 7 Ahır 8 Tophane (cannon foundry: furnaces, moulds, finished bronze cannons on carriages) 9 Nizamiye ve Saat Kulesi (exterior, as V4) 10 Liman ve Tersane (surroundings: quay, sailing ships, cranes, warehouses, lighthouse at dawn: finale). Images room2_0..room10_4. (Revir and Bando Odası move to the next expansion, with köprü, değirmen, köy çarşısı.)

## V6 "Orduya Hazırlık" (js/army.js, owned by the social worker, global `Army`, same hook style: Army.init/onWin/homeButton/back, data in save.army)
Winning gives materials: demir, ahşap, pirinç, deri (from level stats: crates->ahşap, metal clusters->demir, gold watches/specials->pirinç, others->deri; about 6-12 per level, x2 hard; levels lost give none). Workshop screen: orders ("Sevkiyat") of 3-4 items; each item costs materials and a short tap-to-forge animation, no waiting timers, no payments. Completing an order -> delivery scene (wagon leaves), rewards (coins, boosters, collection card) and rank progress: Er, Onbaşı, Çavuş, Teğmen, Yüzbaşı, Binbaşı, Albay, Paşa. 25 orders for 200 levels, table-driven, extendable. Items (12): kılıç, tüfek, top, gülle sandığı, miğfer, üniforma, çizme, eyer, dürbün, pusula, davul, sancak (plain burgundy-gold). Workshop unlocks after level 5; workshop background = room6 current state if present, else bg_board.
Images e_kilic e_tufek e_top e_gulle e_migfer e_uniforma e_cizme e_eyer e_durbun e_pusula e_davul e_sancak, m_demir m_ahsap m_pirinc m_deri (200x200), e_araba (600x400 loaded wagon).

## V4 Core notes (API ready for the ten new elements)
- Map chars: l candle, u veil, m samovar, V valve, a cat on a gem, P piano (2 rows x 3 cols), Y tower (4 rows x 3 cols), Q carpet (horizontal run), U carpet (vertical run). Level fields: portals:[[[rA,cA],[rB,cB]]], mosaics:[[r,c,h,w]] (dust under them), flood:{every:4,max}.
- cells: veil 0|1, cat 0|catId, portal?:{i,end:'a'|'b'}; blocks {type:'candle',lit:0..4}, {type:'samovar',fill:0..3,max:4}, {type:'valve',hp,max:3}. game.cats=[{id,r,c,hp}], game.portals=[{a,b}], game.mosaics=[{id,r,c,h,w,found}], game.water (flooded rows from the bottom; game.flooded(r); flooded pieces cannot be swapped/tapped, gravity and matches ignore water).
- clusters in game.big: piano {seq:[6 colours]} current = seq[max-hp]; tower {color}; carpet {w,h,upright?} shrinks from its right/bottom end.
- Events: candle{at,lit,left}; veilGone{at}; flood{rows} (absolute); valveHit{at,hp}/valveGone{at} (not blockHit); warp{id,from,to} (in the gravity step, together with that piece's `move`, whose path jumps); pianoNext{id,color}; samovar{at,fill,spawn?:[{id,at,kind}]} (spawned specials also get `morph` events); carpet{id,cells} (cells still covered; [] = gone; no bigHit/bigGone); mosaicFound{id,cells}; cat{id,from,to,hp} (from==to: hit, hp 0 = gone; else hop); towerColor{id,color}; bigHit hp may drop by 2-3 on the tower.
- boss{phase,drop,at,timer?}: tower drops 'web'|'crate'|'veil'|'clock' (clock: set piece.timer=timer on each cell).
- Goal types: candle (unlit count, goes up and down; latched once 0), veil, valve, piano (steps left), carpet (cells left), mosaic (pictures), cat, tower (hp, 40). samovar and portal are not goals. goal.left may drop by more than 1.

# V7 characters (2026-12-24 19:33, overrides all earlier character notes)
**Yüzbaşı SALİH** (replaces "Kerem"; same look as last specified: ~25, short officer's cut). Images salih_idle/happy/worry (800x1000), salih_head (300x300).
**Çavuş MUAZ**, Salih's subordinate, ~22, adult: must be told apart at 60px: rounder face, short curly black hair, darker olive skin, thin neat moustache, slimmer build, simpler khaki-brown tunic with plain buttons, no gold piping, rolled sleeves. Lively, eager, a little clumsy, funny. Images muaz_idle/happy/worry (800x1000, looking slightly to viewer's left so he faces Salih when placed on the right), muaz_head (300x300).
Rank respect: Muaz says "komutanım" and "siz"; Salih says "Muaz" and "sen", calm, dry humour, fatherly-brotherly. Both address the player as "siz". Never humiliating, no religion/politics, no slang.

## V7 dialogues (js/dialogs.js, global DIALOGS, data only, written by the ui.js owner)
Two-character scenes: Salih left, Muaz right, speaker highlighted, the other dimmed; elegant caption panel; tap to advance, "Geç" to skip; 2-6 short lines (max ~90 characters each). Triggers: first launch intro, each new element (x10 levels: Muaz discovers it, Salih explains the rule, replacing the plain "Yeni" card text but keeping its picture), each restoration task done (1-2 lines), place completed (longer), army orders accepted/delivered and rank up, boss before/after, some lose streaks (encouraging), and occasional home-screen chatter (at least 40 different short exchanges about tea, the cat, the stove, letters from home, the sea, the old piano, the horses...). Running threads: Muaz vs. the barracks cat; Muaz's tea is always too strong; who left this barracks and why (a gentle mystery resolved with place 10). Never repeats until all are used; seen ids in save. Good natural Turkish with correct spelling.

## V3 notes (social + army; hooks for the ui.js owner)
Load order (index.html): `css/social.css` after ui.css; `js/events.js`, `js/club.js`, `js/army.js` before ui.js. Do NOT add script tags for fb/*: club.js loads fb/config.js when the Bölük screen opens, and the SDK only if BK_FB is set.

Init (at boot, same object for both): `Social.init(ctx); Army.init(ctx)` with ctx = {get save(){return S}, persist, coins(n), life(n), booster(name,n), toast, goHome}. goHome is called when a panel closes (re-render badges/coins). openPanel/closePanel/confirm/setBack are NOT used: panels are own `.so` overlays appended to #app (z-index 9). Optional ctx.placeTasks=[5,4,...] (tasks per place) if places change; default is V6 (10 places). save.level and save.tasks are read; own data in save.social and save.army.

Events: after a won level `Social.onWin(x); Army.onWin(x)` with x={level,hard,movesLeft,coins,stats} (stats = Board.stats(), taken before finale). Army.onWin returns {demir,ahsap,pirinc,deri} gained (ui.js shows it in the win card; army.js shows no toast). `Social.onLose({level}); Army.onLose({level})`. `Social.onTask({index})` = global 0-based index of the finished restoration task.

Home: `Social.homeButtons()` -> at most 3: club "Bölük", quests "Görevler" (daily, regatta, Hatıra Defteri, achievements), album "Koleksiyon". {key,img (Art name),src,label,badge (string),open()}. `Army.homeButton()` -> {key:'army',img:'e_araba',src,label:'Orduya Hazırlık',badge,locked,open()}: give it its own prominent button; open() shows the locked page before level 5 is done.

Back: in gameBack, before screen handling: `if (Social.back() === true) return 'ok';` (also closes the Army panel; `Army.back()` exists too). If your modal/sheet is open above a panel, close that first.

Dialog: army.js calls `Dialog.play(lines, done)` if present (lines {who:'salih'|'muaz',mood,text}): when a new order is first seen in the workshop, and after "Devam" on a delivery (delivery + rank-up + next order). The Dialog layer must be above .so: z-index 11 or more (and below #toast, 30). Without it the same lines appear as plain text inside the workshop. Player rank (Er ... Paşa) is the player's own progress; Yüzbaşı Salih / Çavuş Muaz are characters.

Images used if present (else SVG medallion): e_*, m_*, e_araba, muaz_head, salih_head, room6_0..4 (workshop background, else bg_board).

Tests: `python3 tool/test_social.py [shots dir]`, `node tool/sim_army.js 200` (hint bot: 25 orders in 200 levels, one per 8.0; only 100 levels existed at the time, so they were repeated: re-run when 200 exist and tune BASE_SCALE in army.js). Rules: tool/test_rules.js (NOT run, see its header). Owner for Bölük: new Firebase project, enable Anonymous auth, create Firestore, publish firestore.rules + firestore.indexes.json, put web config in fb/config.js, publish docs/gizlilik.md at a URL.

## V7 correction: Muaz has short light-brown hair, rounder face, clean-shaven (no moustache, no curly hair). Salih short dark-brown hair, slim face, clean-shaven. Both fictional adults, natural proportions, animated-film style.

## V7 correction 2: Muaz is **Teğmen Muaz** (lieutenant, still below Yüzbaşı Salih), not Çavuş. Uniform: khaki-brown officer tunic with thin silver piping (Salih: navy with gold).
- Levels: 200 in js/levels.js. Tool: kosk/tool/makelevels.js (--from --to, --retune, --check; documented at top). sim.js takes --range=A-B. tool/test_core.js covers all elements.

## V7 correction 3: Teğmen Muaz wears a deep bottle-green tunic with burgundy stand collar and silver buttons (not khaki).
