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
