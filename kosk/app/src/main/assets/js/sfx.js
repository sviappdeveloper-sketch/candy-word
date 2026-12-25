/* İstanbul Boğazı - tümü sentezlenen sesler. Global: Sfx */
(function (root) {
'use strict';
var ac = null, master, fxBus, musicBus, echo, noise, timer = 0, nextT = 0, step = 0, depth = 0, hidden = false;
var cfg = { music: true, sfx: true, vib: true };
var cacheP = {}, lastAt = {};

function ensure() {
  if (ac) return true;
  var AC = root.AudioContext || root.webkitAudioContext; if (!AC) return false;
  try { ac = new AC(); } catch (e) { return false; }
  master = ac.createGain(); master.gain.value = .9; master.connect(ac.destination);
  fxBus = ac.createGain(); fxBus.gain.value = cfg.sfx ? .8 : 0; fxBus.connect(master);
  musicBus = ac.createGain(); musicBus.gain.value = cfg.music ? .22 : 0; musicBus.connect(master);
  echo = ac.createDelay(1); echo.delayTime.value = .33; var fb = ac.createGain(); fb.gain.value = .28; var lp = ac.createBiquadFilter(); lp.type = 'lowpass'; lp.frequency.value = 2200;
  echo.connect(lp); lp.connect(fb); fb.connect(echo); var wet = ac.createGain(); wet.gain.value = .5; lp.connect(wet); wet.connect(musicBus);
  noise = ac.createBuffer(1, ac.sampleRate * .6, ac.sampleRate); var d = noise.getChannelData(0); for (var i = 0; i < d.length; i++) d[i] = Math.random() * 2 - 1;
  return true;
}
/* Tezene ile çalınan tel (Karplus-Strong): ud / kanun tınısı */
function pluck(freq) {
  var k = Math.round(freq * 10); if (cacheP[k]) return cacheP[k];
  var sr = 22050, len = Math.floor(sr * 1.6), b = ac.createBuffer(1, len, sr), d = b.getChannelData(0), N = Math.round(sr / freq), ring = new Float32Array(N), i, prev = 0, seed = k;
  for (i = 0; i < N; i++) { seed = (seed * 16807) % 2147483647; prev = prev * .45 + (seed / 2147483647 * 2 - 1) * .55; ring[i] = prev; }
  for (i = 0; i < len; i++) { var a = ring[i % N], n = ring[(i + 1) % N]; d[i] = a; ring[i % N] = (a + n) * .4975; }
  for (i = len - 2000; i < len; i++) d[i] *= (len - i) / 2000;
  return (cacheP[k] = b);
}
function string(freq, t, vol, bus, send) {
  var s = ac.createBufferSource(); s.buffer = pluck(freq); var g = ac.createGain(); g.gain.value = vol; s.connect(g); g.connect(bus); if (send) g.connect(echo); s.start(t);
}
function tone(freq, t, dur, vol, type, to, bus) {
  var o = ac.createOscillator(), g = ac.createGain(); o.type = type || 'sine'; o.frequency.setValueAtTime(freq, t); if (to) o.frequency.exponentialRampToValueAtTime(to, t + dur);
  g.gain.setValueAtTime(0.0001, t); g.gain.exponentialRampToValueAtTime(vol, t + .006); g.gain.exponentialRampToValueAtTime(0.0001, t + dur);
  o.connect(g); g.connect(bus || fxBus); o.start(t); o.stop(t + dur + .02);
}
function hiss(t, dur, vol, type, freq, to, q) {
  var s = ac.createBufferSource(); s.buffer = noise; var f = ac.createBiquadFilter(); f.type = type; f.frequency.setValueAtTime(freq, t); if (to) f.frequency.exponentialRampToValueAtTime(to, t + dur); f.Q.value = q || 1;
  var g = ac.createGain(); g.gain.setValueAtTime(vol, t); g.gain.exponentialRampToValueAtTime(0.0001, t + dur); s.connect(f); f.connect(g); g.connect(fxBus); s.start(t); s.stop(t + dur + .02);
}
var SCALE = [0, 1, 4, 5, 7, 8, 10, 12, 13, 16, 17, 19, 20]; /* Hicaz */
function hz(deg, base) { return (base || 293.66) * Math.pow(2, SCALE[deg] / 12); }
function glass(deg, t, vol) { var f = hz(deg, 880); tone(f, t, .32, vol, 'sine'); tone(f * 2.76, t, .12, vol * .35, 'sine'); tone(f * 5.4, t, .05, vol * .16, 'sine'); }

var SOUNDS = {
  tick: function (t) { tone(1500, t, .05, .09, 'sine', 1100); },
  swap: function (t) { hiss(t, .12, .12, 'bandpass', 900, 2600, 1.4); tone(520, t, .09, .08, 'sine', 700); },
  bad: function (t) { tone(190, t, .14, .2, 'triangle', 120); },
  land: function (t) { tone(240, t, .07, .09, 'sine', 140); hiss(t, .03, .05, 'highpass', 3000); },
  special: function (t) { [0, 3, 5, 7].forEach(function (d, i) { glass(d, t + i * .045, .12); }); hiss(t, .3, .08, 'highpass', 2500, 7000); },
  arrow: function (t) { hiss(t, .34, .3, 'bandpass', 500, 5200, 2.2); glass(7, t, .13); glass(9, t + .07, .1); },
  bomb: function (t) { tone(130, t, .42, .6, 'sine', 40); hiss(t, .3, .35, 'lowpass', 1800, 150); glass(2, t + .03, .08); },
  prop: function (t) { for (var i = 0; i < 6; i++) hiss(t + i * .055, .045, .14, 'bandpass', 1400 + i * 120, null, 3); tone(500, t, .36, .06, 'triangle', 1100); },
  orb: function (t) { for (var i = 0; i < 9; i++) glass(i + 2, t + i * .042, .1); tone(220, t, .6, .2, 'sine', 440); },
  wood: function (t) { tone(330, t, .09, .34, 'triangle', 170); hiss(t, .05, .22, 'bandpass', 1200, null, 2); },
  woodBreak: function (t) { tone(250, t, .13, .36, 'triangle', 100); hiss(t, .18, .3, 'bandpass', 900, 400, 1.2); },
  porcelain: function (t) { tone(1980, t, .14, .14); tone(3150, t, .09, .08); },
  porcelainBreak: function (t) { [2100, 2900, 3700, 4600].forEach(function (f, i) { tone(f, t + i * .018, .16, .09); }); hiss(t, .16, .2, 'highpass', 4000); },
  leaf: function (t) { hiss(t, .18, .2, 'bandpass', 3200, 1500, .8); },
  dust: function (t) { hiss(t, .2, .16, 'lowpass', 1400, 400); },
  coin: function (t) { tone(1760, t, .12, .1); tone(2637, t + .05, .18, .09); },
  shuffle: function (t) { hiss(t, .45, .16, 'bandpass', 600, 2400, 1.5); },
  goal: function (t) { glass(7, t, .09); },
  win: function (t) { [0, 2, 4, 7, 9, 11].forEach(function (d, i) { string(hz(d), t + i * .11, .55, fxBus); }); [0, 4, 7].forEach(function (d) { string(hz(d), t + .74, .4, fxBus); }); glass(7, t + .76, .1); },
  lose: function (t) { [5, 4, 2, 1, 0].forEach(function (d, i) { string(hz(d, 220), t + i * .2, .5, fxBus); }); },
  star: function (t) { glass(4, t, .16); glass(7, t + .07, .16); glass(11, t + .14, .12); },
  metal: function (t) { tone(420, t, .16, .22, 'triangle', 300); tone(1150, t, .12, .1); hiss(t, .05, .18, 'bandpass', 2600, null, 3); },
  metalBreak: function (t) { tone(170, t, .28, .4, 'triangle', 70); [830, 1310, 1970].forEach(function (f, i) { tone(f, t + i * .02, .24, .08); }); },
  safeOpen: function (t) { for (var i = 0; i < 3; i++) hiss(t + i * .07, .03, .25, 'bandpass', 2200, null, 4); tone(120, t + .2, .4, .5, 'sine', 45); [4, 7, 9, 11].forEach(function (d, i) { glass(d, t + .25 + i * .06, .12); }); },
  web: function (t) { hiss(t, .32, .09, 'highpass', 1800, 6500); tone(300, t, .3, .05, 'sine', 620); },
  webTear: function (t) { for (var i = 0; i < 5; i++) hiss(t + i * .025, .035, .16, 'bandpass', 2400 + i * 500, null, 2); },
  keyOut: function (t) { [7, 9, 11, 12].forEach(function (d, i) { glass(d, t + i * .07, .14); }); tone(1320, t, .3, .1, 'triangle', 1760); },
  glass: function (t) { tone(2400, t, .11, .13); tone(3650, t + .012, .07, .08); hiss(t, .04, .12, 'highpass', 5000); },
  glassBreak: function (t) { [1900, 2700, 3500, 4300, 5200].forEach(function (f, i) { tone(f, t + i * .014, .2, .07); }); hiss(t, .22, .22, 'highpass', 3500); },
  cabinet: function (t) { tone(520, t, .08, .22, 'triangle', 330); glass(9, t + .05, .12); },
  clock: function (t) { [0, .16].forEach(function (d) { hiss(t + d, .022, .3, 'bandpass', 3400, null, 6); tone(980, t + d, .03, .08, 'square'); }); },
  alarm: function (t) { for (var i = 0; i < 9; i++) { tone(1568, t + i * .055, .09, .14); tone(2093, t + i * .055 + .027, .07, .09); } },
  rotate: function (t) { for (var i = 0; i < 5; i++) hiss(t + i * .06, .02, .11, 'bandpass', 1800, null, 5); tone(180, t, .3, .08, 'triangle', 240); },
  belt: function (t) { hiss(t, .3, .1, 'bandpass', 420, 800, 1.6); },
  oyster: function (t) { tone(300, t, .09, .13, 'sine', 190); hiss(t, .06, .09, 'bandpass', 1500, null, 2); },
  pearl: function (t) { [5, 8, 10, 12].forEach(function (d, i) { glass(d, t + i * .08, .13); }); },
  crystal: function (t) { for (var i = 0; i < 6; i++) tone(2600 + Math.random() * 2600, t + i * .035, .22, .065); tone(160, t, .2, .2, 'sine', 90); },
  bossPhase: function (t) { tone(110, t, .7, .4, 'sine', 55); [0, 1, 4].forEach(function (d, i) { string(hz(d, 146.83), t + i * .12, .5, fxBus); }); },
  bossDrop: function (t) { hiss(t, .4, .12, 'bandpass', 2400, 500, 2); glass(3, t, .1); },
  crystalFall: function (t) { for (var i = 0; i < 22; i++) tone(1600 + Math.random() * 3800, t + i * .05, .3, .06); hiss(t, 1, .2, 'highpass', 3000); tone(90, t + .1, .8, .55, 'sine', 35); [0, 4, 7, 11].forEach(function (d, i) { string(hz(d), t + .5 + i * .12, .45, fxBus); }); },
  newcard: function (t) { [0, 4, 7, 9].forEach(function (d, i) { string(hz(d), t + i * .09, .4, fxBus); }); glass(11, t + .38, .1); },
  candle: function (t) { hiss(t, .22, .08, 'bandpass', 1800, 4200, 1); glass(8, t + .05, .09); },
  water: function (t) { hiss(t, .8, .22, 'lowpass', 500, 1400); for (var i = 0; i < 5; i++) tone(300 + i * 90, t + i * .11, .09, .07, 'sine', 650 + i * 60); },
  samovar: function (t) { hiss(t, .6, .14, 'highpass', 3000, 6000); [4, 7, 9].forEach(function (d, i) { glass(d, t + .1 + i * .09, .13); }); },
  meow: function (t) { tone(620, t, .16, .14, 'triangle', 930); tone(930, t + .15, .24, .12, 'triangle', 520); },
  bell: function (t) { [0, .55, 1.1].forEach(function (d) { tone(330, t + d, 1.2, .3, 'sine'); tone(660, t + d, .8, .12, 'sine'); tone(912, t + d, .5, .08, 'sine'); }); },
  pianoDone: function (t) { [0, 2, 4, 7, 9, 11, 12].forEach(function (d, i) { string(hz(d), t + i * .08, .5, fxBus); }); },
  restore: function (t) { for (var i = 0; i < 12; i++) string(hz(i), t + i * .09, .34, fxBus); hiss(t, 1.6, .09, 'highpass', 2000, 8000); }
};

/* piyanonun altı notası */
[0, 2, 4, 5, 7, 9].forEach(function (d, i) { SOUNDS['note' + i] = function (t) { var f = 261.63 * Math.pow(2, d / 12); tone(f, t, .9, .28, 'triangle'); tone(f * 2, t, .5, .1, 'sine'); tone(f * 3, t, .25, .04, 'sine'); }; });
/* ---------------- Müzik ----------------
   Her sahnenin kendi ezgisi vardır. Hepsi 64 adımdır; harf dizisi: sayı = gamdaki derece, '.' = sus.
   gam, kök (Hz), adım süresi, çalgı (tel, ney, kutu, kisa), bas kökleri (16 adımda bir), bas düzeni ve vurmalı (D düm, t tek). */
var GAM = { hicaz: SCALE, major: [0, 2, 4, 5, 7, 9, 11, 12, 14, 16, 17, 19, 21], nihavend: [0, 2, 3, 5, 7, 8, 10, 12, 14, 15, 17, 19, 20], ussak: [0, 1.5, 3, 5, 7, 8, 10, 12, 13.5, 15, 17, 19, 20], penta: [0, 2, 4, 7, 9, 12, 14, 16, 19, 21, 24, 26, 28] };
function ez(x) { return x.split(/\s+/).map(function (n) { return n === '.' ? -1 : +n; }); }
var SARKI = {
  /* ana ekran: kışlanın üç hâli */
  ev0: { gam: 'hicaz', kok: 293.66, adim: .34, ses: .5, bas: [0, 0, 3, 0], duzen: 'B...5...', mel: ez('4 . 5 4 2 . 1 2 0 . . . 2 4 5 6 7 . 6 5 4 . 5 4 2 . . . . . . . 7 . 8 7 6 5 4 . 5 . 4 2 1 . 2 . 4 2 1 2 0 . . . . . . . . . . .') },
  ev1: { gam: 'major', kok: 261.63, adim: .27, ses: .42, bas: [0, 3, 1, 4], duzen: 'B.5.5.B.5.5.B.5.', mel: ez('0 . 4 7 . 9 7 . 4 5 . 4 2 . . . 2 . 5 9 . 11 9 . 5 7 . 5 4 . . . 4 . 7 12 . 11 9 . 7 9 . 7 5 . 4 . 2 . 4 5 . 2 0 . . . . . . . . .') },
  ev2: { gam: 'nihavend', kok: 293.66, adim: .31, ses: .45, bas: [0, 5, 3, 4], duzen: 'B...5.8.', mel: ez('4 . . 5 4 . 2 . 0 . 2 . 4 . . . 5 . . 7 5 . 4 . 2 . 4 . 5 . . . 7 . . 9 8 . 7 . 5 . 7 . 3 . . . 4 . 5 4 2 . 1 . 0 . . . . . . .') },
  /* bölümler: her on bölümde değişir, darbukalı ve hareketli */
  oyun0: { gam: 'hicaz', kok: 293.66, adim: .2, ses: .42, bas: [0, 3, 1, 0], duzen: 'B..5..B.', vur: 'D.tDt.t.', mel: ez('0 . 2 4 5 4 2 . 4 . 5 7 . 5 4 . 5 . 7 8 7 5 4 . 5 4 2 4 5 . . . 4 . 5 4 2 1 2 . 1 . 2 4 . 2 1 . 2 4 2 1 0 . 1 . 0 . 0 . 0 . . .') },
  oyun1: { gam: 'major', kok: 293.66, adim: .19, ses: .4, bas: [0, 5, 3, 4], duzen: 'B.5.B.5.', vur: 'D.t.D.tt', mel: ez('4 4 . 5 7 . 5 4 2 . 4 . 0 . . . 5 5 . 7 9 . 7 5 4 . 5 . 2 . . . 3 . 5 7 9 . 7 . 5 . 3 . 5 . 7 . 8 . 6 4 6 . 4 . 7 . 4 . 7 . . .') },
  oyun2: { gam: 'ussak', kok: 261.63, adim: .21, ses: .44, bas: [0, 0, 3, 0], duzen: 'B...5.B.', vur: 'D.t.t.D.t.', olcu: 10, mel: ez('0 . 1 2 . 3 4 . 3 2 . 3 4 . . . 4 . 5 6 . 7 6 . 5 4 . 5 4 . . . 7 . 6 5 . 6 5 . 4 3 . 4 5 . 3 . 4 3 2 . 3 2 1 . 0 . . . 0 . . .') },
  oyun3: { gam: 'penta', kok: 261.63, adim: .2, ses: .4, calgi: 'kutu', bas: [0, 3, 1, 4], duzen: 'B...8...', vur: '..t...t.', mel: ez('5 . 4 . 3 . 4 5 . 3 . 2 0 . . . 7 . 6 . 5 . 6 7 . 5 . 4 3 . . . 6 . 5 . 6 7 8 . 7 . 6 . 5 . 4 . 7 . 5 . 4 . 3 . 5 . . . 0 . . .') },
  /* büyük iş */
  buyuk: { gam: 'hicaz', kok: 220, adim: .17, ses: .46, bas: [0, 0, 1, 0], duzen: 'B.B.B.BB', vur: 'D..DD.t.D..DD.tt', mel: ez('0 . . 1 0 . 4 . . . 5 4 2 . 1 . 0 . . 1 2 . 4 . 7 . 5 . 4 . . . 5 . . 7 8 . 7 . 5 . 4 . 5 . . . 4 . 2 . 1 . 2 . 1 . 0 . . . . .') },
  /* Salih ile Muaz: seyrek, şakacı, kısık */
  sohbet: { gam: 'major', kok: 392, adim: .24, ses: .55, calgi: 'kisa', bas: [0, 3, 4, 0], duzen: 'B...5...', vur: '......t.', mel: ez('0 . . 2 . . 4 . . . 2 . . . . . 3 . . 5 . . 4 . . . 2 . 1 . . . 4 . . 6 . . 7 . . . 6 4 . . . . 7 . 4 . 2 . 1 . 0 . . . 0 0 . .') },
  sohbet2: { gam: 'ussak', kok: 349.23, adim: .26, ses: .55, calgi: 'kisa', bas: [0, 3, 0, 4], duzen: 'B.....5.', vur: '....t...', mel: ez('4 . 3 . 2 . 3 . 4 . . . . . . . 5 . 4 . 3 . 4 . 2 . . . . . . . 7 . . 6 5 . 4 . 5 . 4 . . . . . 4 3 2 . 3 . 1 . 0 . . . . . . .') },
  /* gerçek tarih sahneleri: ağırbaşlı, vurmalısız */
  tarih: { gam: 'ussak', kok: 293.66, adim: .5, ses: .2, calgi: 'ney', bas: [0, 0, 3, 0], duzen: 'B.......', mel: ez('4 . . 3 . . 2 . 3 . . . . . . . 4 . 5 . 6 . 5 . 4 . . . . . . . 7 . . 6 . 5 . . 4 . 3 . 4 . . . 3 . 2 . 1 . . . 0 . . . . . . .') },
  /* bölük */
  boluk: { gam: 'major', kok: 261.63, adim: .24, ses: .4, bas: [0, 3, 4, 0], duzen: 'B.5.B.5.', vur: 'D...t...', mel: ez('0 0 2 4 . 4 5 . 4 . 2 . 4 . . . 3 3 5 7 . 7 8 . 7 . 5 . 3 . . . 4 4 6 8 . 8 9 . 8 . 6 . 4 . . . 7 . 5 . 4 . 2 . 0 . 0 . 0 . . .') },
  /* orduya hazırlık: yürüyüş */
  ordu: { gam: 'nihavend', kok: 261.63, adim: .23, ses: .44, bas: [0, 0, 3, 4], duzen: 'B...B.5.', vur: 'D..tD.t.D.D.t.tt', mel: ez('0 . 0 2 4 . 4 . 5 . 4 . 2 . . . 4 . 4 5 7 . 7 . 8 . 7 . 5 . . . 9 . 8 7 8 . 7 5 7 . 5 4 5 . . . 4 . 5 4 3 . 2 1 0 . 0 . 0 . . .') },
  /* gezinti: galeri, harita, görev ve koleksiyon sayfaları */
  gezi: { gam: 'penta', kok: 293.66, adim: .33, ses: .45, calgi: 'kutu', bas: [0, 4, 3, 0], duzen: 'B...5...', mel: ez('5 . 7 . 6 . 4 . 5 . . . 3 . . . 4 . 6 . 5 . 3 . 4 . . . 2 . . . 5 . 7 . 9 . 8 . 7 . 5 . 6 . . . 4 . 3 . 2 . 3 . 0 . . . . . . .') }
};
function nota(calgi, f, t, v, bus) {
  if (calgi === 'kutu') { tone(f * 2, t, .7, v * .5, 'sine', null, bus); tone(f * 5.5, t, .12, v * .08, 'sine', null, bus); return; }
  if (calgi === 'ney') {
    var o = ac.createOscillator(), o2 = ac.createOscillator(), g = ac.createGain(), g2 = ac.createGain(), l = ac.createOscillator(), lg = ac.createGain(), d = 1.25;
    o.type = 'sine'; o.frequency.value = f; o2.type = 'triangle'; o2.frequency.value = f; g2.gain.value = .25; l.frequency.value = 5; lg.gain.setValueAtTime(0, t); lg.gain.linearRampToValueAtTime(f * .008, t + .7); l.connect(lg); lg.connect(o.frequency); lg.connect(o2.frequency);
    g.gain.setValueAtTime(.0001, t); g.gain.linearRampToValueAtTime(v, t + .16); g.gain.setValueAtTime(v, t + d - .45); g.gain.linearRampToValueAtTime(.0001, t + d);
    o.connect(g); o2.connect(g2); g2.connect(g); g.connect(bus); [o, o2, l].forEach(function (x) { x.start(t); x.stop(t + d + .02); }); return;
  }
  var s = ac.createBufferSource(), k = ac.createGain(); s.buffer = pluck(f); k.gain.setValueAtTime(v, t); if (calgi === 'kisa') { k.gain.setValueAtTime(v, t + .16); k.gain.exponentialRampToValueAtTime(.0001, t + .42); }
  s.connect(k); k.connect(bus); if (calgi !== 'kisa') k.connect(sEcho); s.start(t); if (calgi === 'kisa') s.stop(t + .44);
}
function vurus(c, t, bus) {
  if (c === 'D') { tone(118, t, .2, .5, 'sine', 62, bus); return; }
  var s = ac.createBufferSource(), f = ac.createBiquadFilter(), g = ac.createGain(); s.buffer = noise; f.type = 'bandpass'; f.frequency.value = 2600; f.Q.value = 1.6; g.gain.setValueAtTime(.16, t); g.gain.exponentialRampToValueAtTime(.0001, t + .06); s.connect(f); f.connect(g); g.connect(bus); s.start(t); s.stop(t + .08);
}
/* Sahne: ui.js sorulunca adını söyler. Değişince eski ezgi kısılır, yenisi girer; dönünce kaldığı yerden sürer. */
var theme = 0, sahne = null, calan = '', sBus = null, sEcho = null, yer = {};
function gec(ad) {
  var t = ac.currentTime;
  if (calan) yer[calan] = step - step % 16;
  if (sBus) { [sBus, sEcho].forEach(function (b) { b.gain.cancelScheduledValues(t); b.gain.setValueAtTime(b.gain.value, t); b.gain.linearRampToValueAtTime(0, t + .45); }); (function (a, b) { setTimeout(function () { a.disconnect(); b.disconnect(); }, 900); })(sBus, sEcho); }
  sBus = ac.createGain(); sBus.connect(musicBus); sEcho = ac.createGain(); sEcho.connect(echo);
  sBus.gain.setValueAtTime(calan ? 0 : 1, t); sBus.gain.linearRampToValueAtTime(1, t + .5);
  nextT = t + (calan ? .3 : .08); step = yer[ad] || 0; calan = ad;
}
function schedule() {
  if (!ac || !cfg.music || hidden) return;
  var ad = 'ev' + theme; try { if (sahne) ad = sahne() || ad; } catch (e) {}
  if (!SARKI[ad]) ad = 'ev0';
  if (ad !== calan) gec(ad);
  if (nextT < ac.currentTime) nextT = ac.currentTime + .08;
  var s = SARKI[ad], g = GAM[s.gam], f = function (d, k) { return k * Math.pow(2, g[d] / 12); };
  while (nextT < ac.currentTime + .5) {
    var i = step % 64, m = s.mel[i], b = s.duzen.charAt(i % s.duzen.length), r = s.bas[(i / 16) | 0], kb = s.kok > 230 ? s.kok / 2 : s.kok;
    if (m >= 0) nota(s.calgi, f(m, s.kok), nextT, s.ses, sBus);
    if (b !== '.') nota(s.calgi === 'kisa' ? 'kisa' : 'tel', b === 'B' ? f(r, kb) : f(Math.min(12, r + (b === '5' ? 4 : 7)), kb), nextT, b === 'B' ? s.ses * 1.1 : s.ses * .5, sBus);
    if (s.vur) { var c = s.vur.charAt(step % s.vur.length); if (c !== '.') vurus(c, nextT, sBus); }
    nextT += s.adim; step++;
  }
}
var Sfx = {
  unlock: function () {
    if (!ensure()) return;
    if (ac.state === 'suspended' && !hidden) ac.resume();
    if (!timer) timer = setInterval(schedule, 200);
  },
  config: function (s) {
    cfg.music = !!s.music; cfg.sfx = !!s.sfx; cfg.vib = !!s.vib;
    if (ac) { musicBus.gain.value = cfg.music ? .22 : 0; fxBus.gain.value = cfg.sfx ? .8 : 0; }
  },
  play: function (name, delayMs) {
    if (!ac || !cfg.sfx || hidden || !SOUNDS[name]) return;
    var t = ac.currentTime + (delayMs || 0) / 1000 + .005;
    if (lastAt[name] && Math.abs(t - lastAt[name]) < .035) return;
    lastAt[name] = t; SOUNDS[name](t);
    if (name === 'bomb') Sfx.vibrate(35); else if (name === 'orb') Sfx.vibrate([20, 30, 40]); else if (name === 'bad') Sfx.vibrate(15);
  },
  depth: function (n) { depth = n; },
  theme: function (n) { if (n !== undefined) theme = n % 3; return theme; },
  /* f() o anki sahnenin adını döndürür */
  scene: function (f) { sahne = f; },
  get playing() { return calan; }, songs: SARKI,
  gem: function (delayMs) {
    if (!ac || !cfg.sfx || hidden) return;
    var t = ac.currentTime + (delayMs || 0) / 1000 + .005;
    if (lastAt.gem && Math.abs(t - lastAt.gem) < .05) return;
    lastAt.gem = t; glass(Math.min(11, Math.max(0, depth - 1) + 1), t, .15); hiss(t, .05, .07, 'highpass', 5000);
  },
  vibrate: function (p) { if (cfg.vib && navigator.vibrate) try { navigator.vibrate(p); } catch (e) {} },
  pause: function () { hidden = true; if (ac) ac.suspend(); },
  resume: function () { hidden = false; if (ac) ac.resume(); }
};
document.addEventListener('visibilitychange', function () { if (document.hidden) Sfx.pause(); else Sfx.resume(); });
document.addEventListener('pointerdown', function () { Sfx.unlock(); }, true);
root.Sfx = Sfx;
})(window);
