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
var MELODY = [
  4, -1, 5, 4, 2, -1, 1, 2, 0, -1, -1, -1, 2, 4, 5, 6,
  7, -1, 6, 5, 4, -1, 5, 4, 2, -1, -1, -1, -1, -1, -1, -1,
  7, -1, 8, 7, 6, 5, 4, -1, 5, -1, 4, 2, 1, -1, 2, -1,
  4, 2, 1, 2, 0, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1];
/* İkinci ezgi: her on bölümde bir sırayla; daha akıcı, majör tonda bir vals */
var MELODY2 = [
  0, -1, 4, 7, -1, 9, 7, -1, 4, 5, -1, 4, 2, -1, -1, -1,
  2, -1, 5, 9, -1, 11, 9, -1, 5, 7, -1, 5, 4, -1, -1, -1,
  4, -1, 7, 12, -1, 11, 9, -1, 7, 9, -1, 7, 5, -1, 4, -1,
  2, -1, 4, 5, -1, 2, 0, -1, -1, -1, -1, -1, -1, -1, -1, -1];
var MAJOR = [0, 2, 4, 5, 7, 9, 11, 12, 14, 16, 17, 19, 21];
var theme = 0;
function schedule() {
  if (!ac || !cfg.music || hidden) return;
  if (nextT < ac.currentTime) nextT = ac.currentTime + .08;
  while (nextT < ac.currentTime + .5) {
    if (!theme) {
      var i = step % MELODY.length, n = MELODY[i];
      if (n >= 0) string(hz(n), nextT, .5, musicBus, true);
      if (i % 8 === 0) string(hz(i % 32 === 16 ? 3 : 0, 146.83), nextT, .55, musicBus);
      if (i % 8 === 4) string(hz(4, 146.83), nextT + .01, .3, musicBus);
      nextT += .34;
    } else {
      var j = step % MELODY2.length, m = MELODY2[j], f = function (d, base) { return base * Math.pow(2, MAJOR[d] / 12); };
      if (m >= 0) string(f(m, 261.63), nextT, .42, musicBus, true);
      var root0 = [0, 3, 1, 4][(j / 16) | 0];
      if (j % 6 === 0) string(f(root0, 130.81), nextT, .55, musicBus);
      else if (j % 2 === 0) string(f(root0 + 4, 130.81), nextT, .2, musicBus);
      nextT += .27;
    }
    step++;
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
  theme: function (n) { if (n === undefined) return theme; if ((n % 2) !== theme) { theme = n % 2; step = 0; } return theme; },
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
