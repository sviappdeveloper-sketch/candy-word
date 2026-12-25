/* Boğaz Kışlası - tahta çizimi ve animasyonlar. Globaller: Art, Board */
(function (root) {
'use strict';

var TAU = Math.PI * 2;
var COLORS = [
  { main: '#FF2B2B', light: '#FF9D9D', dark: '#7A0808' },
  { main: '#1E9BFF', light: '#A6DBFF', dark: '#07407A' },
  { main: '#21D45A', light: '#A4F7BC', dark: '#076A27' },
  { main: '#FFD21A', light: '#FFF09E', dark: '#8A6A00' },
  { main: '#D94BFF', light: '#F1B5FF', dark: '#671080' },
  { main: '#F4F7FF', light: '#FFFFFF', dark: '#8C96B4' }
];
var DIRS = { up: [-1, 0], down: [1, 0], left: [0, -1], right: [0, 1], u: [-1, 0], d: [1, 0], l: [0, -1], r: [0, 1] };
function dirAngle(d) {
  var v = typeof d === 'string' ? DIRS[d] : typeof d === 'number' ? [[-1, 0], [0, 1], [1, 0], [0, -1]][d % 4] : d;
  return v ? Math.atan2(v[1], -v[0]) : 0;
}

/* ---------------- Görseller ve yedek çizimler ---------------- */
function mk(w, h) { var c = document.createElement('canvas'); c.width = w; c.height = h || w; return c; }
function rr(x, px, py, w, h, r) {
  x.beginPath(); x.moveTo(px + r, py);
  x.arcTo(px + w, py, px + w, py + h, r); x.arcTo(px + w, py + h, px, py + h, r);
  x.arcTo(px, py + h, px, py, r); x.arcTo(px, py, px + w, py, r); x.closePath();
}
function poly(x, cx, cy, r, n, rot) {
  x.beginPath();
  for (var i = 0; i < n; i++) { var a = rot + i * TAU / n; x[i ? 'lineTo' : 'moveTo'](cx + r * Math.cos(a), cy + r * Math.sin(a)); }
  x.closePath();
}
function disc(x, cx, cy, r, fill) { x.beginPath(); x.arc(cx, cy, r, 0, TAU); if (fill) { x.fillStyle = fill; x.fill(); } }
function grad(x, y0, y1, a, b, c) {
  var g = x.createLinearGradient(0, y0, 0, y1); g.addColorStop(0, a); if (c) { g.addColorStop(.5, b); g.addColorStop(1, c); } else g.addColorStop(1, b); return g;
}
function goldRim(x, w) { x.lineWidth = w; x.strokeStyle = grad(x, 30, 170, '#F6E2A4', '#C9A24B', '#8A6526'); x.stroke(); }

function drawGem(x, i) {
  var c = COLORS[i], g = x.createRadialGradient(80, 70, 8, 100, 105, 85);
  g.addColorStop(0, c.light); g.addColorStop(.45, c.main); g.addColorStop(1, c.dark);
  x.lineJoin = 'round';
  if (i === 0) { poly(x, 100, 100, 74, 8, TAU / 16); x.fillStyle = g; x.fill(); goldRim(x, 11); poly(x, 100, 100, 40, 8, TAU / 16); x.fillStyle = 'rgba(255,190,200,.28)'; x.fill(); }
  else if (i === 1) {
    x.beginPath(); x.moveTo(82, 62); x.lineTo(118, 62); x.bezierCurveTo(120, 90, 172, 92, 166, 136); x.bezierCurveTo(160, 186, 40, 186, 34, 136); x.bezierCurveTo(28, 92, 80, 90, 82, 62); x.closePath();
    x.fillStyle = g; x.fill(); goldRim(x, 7); rr(x, 78, 44, 44, 20, 5); x.fillStyle = grad(x, 44, 64, '#F6E2A4', '#8A6526'); x.fill(); disc(x, 100, 30, 15, g); goldRim(x, 4);
  } else if (i === 2) {
    x.beginPath(); x.arc(100, 122, 52, 0, TAU); x.lineWidth = 19; x.strokeStyle = grad(x, 70, 175, '#F9E6AA', '#C9A24B', '#7A5718'); x.stroke();
    poly(x, 100, 62, 44, 6, 0); x.fillStyle = g; x.fill(); goldRim(x, 8); poly(x, 100, 62, 22, 6, 0); x.fillStyle = 'rgba(200,255,225,.3)'; x.fill();
  } else if (i === 3) {
    disc(x, 100, 28, 13); goldRim(x, 7); disc(x, 100, 108, 70, g); goldRim(x, 12); disc(x, 100, 108, 48, grad(x, 60, 156, '#FFF8E6', '#E6D5A8'));
    x.strokeStyle = '#3A2A10'; x.lineCap = 'round'; x.lineWidth = 6; x.beginPath(); x.moveTo(100, 76); x.lineTo(100, 108); x.lineTo(122, 120); x.stroke();
    for (var k = 0; k < 12; k++) { disc(x, 100 + 40 * Math.cos(k * TAU / 12), 108 + 40 * Math.sin(k * TAU / 12), 2.5, '#7A5C20'); }
  } else {
    x.beginPath(); for (var j = 0; j <= 36; j++) { var a = j / 36 * TAU, r = 74 + Math.sin(a * 7) * 4 + Math.sin(a * 3 + 1) * 3; x[j ? 'lineTo' : 'moveTo'](100 + r * Math.cos(a), 100 + r * Math.sin(a)); } x.closePath();
    x.fillStyle = g; x.fill(); disc(x, 100, 100, 47); x.lineWidth = 5; x.strokeStyle = c.light; x.stroke(); poly(x, 100, 100, 30, 4, 0); x.fillStyle = c.dark; x.fill(); poly(x, 100, 100, 14, 4, TAU / 8); x.fillStyle = c.light; x.fill();
  }
  x.beginPath(); x.ellipse(74, i === 3 ? 82 : 68, 17, 8, -.7, 0, TAU); x.fillStyle = 'rgba(255,255,255,.6)'; x.fill();
}
function drawPearl(x) {
  x.beginPath(); x.moveTo(100, 14); x.bezierCurveTo(128, 58, 172, 88, 172, 122); x.bezierCurveTo(172, 162, 140, 188, 100, 188); x.bezierCurveTo(60, 188, 28, 162, 28, 122); x.bezierCurveTo(28, 88, 72, 58, 100, 14); x.closePath(); goldRim(x, 9);
  var g = x.createRadialGradient(80, 100, 6, 100, 122, 56); g.addColorStop(0, '#FFFFFF'); g.addColorStop(.6, '#EEF2FF'); g.addColorStop(1, '#9AA6C8'); disc(x, 100, 124, 52, g);
  disc(x, 82, 104, 13, 'rgba(255,255,255,.95)');
}
function medal(x) {
  disc(x, 100, 100, 80, grad(x, 20, 180, '#24406E', '#0B1630')); goldRim(x, 10);
}
function drawSpecial(x, kind) {
  medal(x); x.fillStyle = grad(x, 40, 160, '#FFF0BE', '#D9B254', '#9A742C'); x.strokeStyle = x.fillStyle; x.lineJoin = 'round';
  if (kind === 'arrowh' || kind === 'arrowv') {
    x.save(); x.translate(100, 100); if (kind === 'arrowv') x.rotate(Math.PI / 2);
    x.beginPath(); [[-66, 0], [-30, -34], [-30, -12], [30, -12], [30, -34], [66, 0], [30, 34], [30, 12], [-30, 12], [-30, 34]].forEach(function (p, i) { x[i ? 'lineTo' : 'moveTo'](p[0], p[1]); }); x.closePath(); x.fill(); x.restore();
  } else if (kind === 'prop') {
    for (var i = 0; i < 4; i++) { x.save(); x.translate(100, 100); x.rotate(i * TAU / 4 + .4); x.beginPath(); x.ellipse(34, 0, 32, 15, .25, 0, TAU); x.fill(); x.restore(); }
    disc(x, 100, 100, 15, '#F4EBDC');
  } else if (kind === 'bomb') {
    disc(x, 96, 112, 42, grad(x, 70, 155, '#8E2A41', '#3A0B16')); goldRim(x, 6); rr(x, 84, 58, 26, 18, 4); x.fillStyle = '#C9A24B'; x.fill();
    x.beginPath(); x.moveTo(98, 58); x.quadraticCurveTo(108, 34, 134, 44); x.lineWidth = 6; x.strokeStyle = '#EBCF8A'; x.stroke();
    poly(x, 138, 45, 14, 4, 0); x.fillStyle = '#FFF4C8'; x.fill();
  } else {
    var g = x.createRadialGradient(84, 80, 4, 100, 100, 58); g.addColorStop(0, '#FFFFFF'); g.addColorStop(.3, '#BDF3F0'); g.addColorStop(.7, '#2E7F86'); g.addColorStop(1, '#10303F');
    disc(x, 100, 100, 54, g); goldRim(x, 6);
    for (var k = 0; k < 5; k++) disc(x, 100 + 68 * Math.cos(k * TAU / 5 - 1.57), 100 + 68 * Math.sin(k * TAU / 5 - 1.57), 9, COLORS[k].main);
  }
}
function drawBlock(x, name) {
  var i;
  if (name.indexOf('crate') === 0) {
    var hp = +name.slice(5); rr(x, 12, 12, 176, 176, 14); x.fillStyle = grad(x, 12, 188, '#9A6437', '#5B341C'); x.fill();
    x.strokeStyle = '#3B2112'; x.lineWidth = 4; for (i = 1; i < 4; i++) { x.beginPath(); x.moveTo(14, 12 + i * 44); x.lineTo(186, 12 + i * 44); x.stroke(); }
    rr(x, 20, 20, 160, 160, 10); goldRim(x, 4);
    if (hp >= 2) { x.lineWidth = 18; x.strokeStyle = '#4A2C1D'; x.beginPath(); x.moveTo(30, 30); x.lineTo(170, 170); x.stroke(); }
    if (hp >= 3) { x.beginPath(); x.moveTo(170, 30); x.lineTo(30, 170); x.stroke(); }
    [[34, 34], [166, 34], [34, 166], [166, 166]].forEach(function (p) { disc(x, p[0], p[1], 8, '#EBCF8A'); });
  } else if (name.indexOf('vase') === 0) {
    x.beginPath(); x.moveTo(74, 26); x.lineTo(126, 26); x.quadraticCurveTo(112, 58, 122, 66); x.bezierCurveTo(186, 100, 156, 172, 124, 184); x.lineTo(76, 184); x.bezierCurveTo(44, 172, 14, 100, 78, 66); x.quadraticCurveTo(88, 58, 74, 26); x.closePath();
    x.fillStyle = grad(x, 30, 184, '#FFFDF6', '#CBBFA6'); x.fill(); goldRim(x, 6);
    x.lineWidth = 7; x.strokeStyle = '#2456A0'; x.beginPath(); x.arc(100, 122, 30, 0, TAU); x.stroke(); disc(x, 100, 122, 11, '#2456A0'); x.beginPath(); x.moveTo(58, 84); x.quadraticCurveTo(100, 100, 142, 84); x.stroke();
    if (name === 'vase1') { x.lineWidth = 4; x.strokeStyle = '#3A2A20'; x.beginPath(); x.moveTo(108, 28); x.lineTo(94, 74); x.lineTo(118, 108); x.lineTo(92, 140); x.lineTo(106, 184); x.moveTo(94, 74); x.lineTo(56, 112); x.moveTo(118, 108); x.lineTo(150, 130); x.stroke(); }
  } else if (name === 'ivy') {
    x.strokeStyle = '#2C4A22'; x.lineWidth = 9; x.lineCap = 'round';
    x.beginPath(); x.moveTo(12, 60); x.bezierCurveTo(70, 10, 110, 90, 188, 34); x.moveTo(10, 168); x.bezierCurveTo(80, 120, 120, 200, 190, 140); x.moveTo(30, 14); x.bezierCurveTo(4, 90, 50, 120, 24, 188); x.moveTo(172, 12); x.bezierCurveTo(196, 80, 150, 130, 178, 188); x.stroke();
    [[24, 48], [62, 32], [108, 58], [160, 44], [186, 90], [170, 150], [132, 170], [80, 156], [36, 160], [22, 110]].forEach(function (p, k) {
      x.save(); x.translate(p[0], p[1]); x.rotate(k * 1.9); x.beginPath(); x.moveTo(0, -19); x.bezierCurveTo(21, -12, 17, 13, 0, 20); x.bezierCurveTo(-17, 13, -21, -12, 0, -19); x.fillStyle = k % 2 ? '#4F7A33' : '#3C6529'; x.fill(); x.strokeStyle = '#8FB25E'; x.lineWidth = 2; x.beginPath(); x.moveTo(0, -12); x.lineTo(0, 16); x.stroke(); x.restore();
    });
  } else if (name.indexOf('dust') === 0) {
    var two = name === 'dust2'; rr(x, 4, 4, 192, 192, 18); x.fillStyle = two ? 'rgba(196,176,146,.82)' : 'rgba(186,170,146,.46)'; x.fill();
    var s = 7; for (i = 0; i < (two ? 150 : 70); i++) { s = (s * 137 + 11) % 997; var t = (s * 61 + i * 17) % 181; disc(x, 10 + s % 180, 10 + t, 1.5 + (i % 4), i % 3 ? 'rgba(240,228,204,.55)' : 'rgba(96,80,60,.4)'); }
  } else if (name.indexOf('drawer') === 0) {
    var c = COLORS[+name.slice(6)]; rr(x, 12, 16, 176, 170, 14); x.fillStyle = grad(x, 16, 186, '#7A4A2C', '#3A2014'); x.fill(); goldRim(x, 6);
    rr(x, 30, 36, 140, 62, 8); x.fillStyle = c.main; x.fill(); goldRim(x, 4); rr(x, 30, 110, 140, 60, 8); x.fill(); x.stroke();
    disc(x, 100, 67, 13, '#F6E2A4'); disc(x, 100, 140, 13, '#F6E2A4');
  } else {
    rr(x, 6, 6, 188, 188, 12); x.fillStyle = grad(x, 6, 194, '#E9E4DA', '#9C978F'); x.fill(); goldRim(x, 4);
    x.strokeStyle = 'rgba(90,86,96,.5)'; x.lineWidth = 3; x.beginPath(); x.moveTo(8, 70); x.bezierCurveTo(60, 60, 80, 120, 130, 110); x.lineTo(192, 150); x.moveTo(90, 8); x.lineTo(80, 88); x.lineTo(40, 192); x.stroke();
  }
}
function drawBooster(x, n) {
  x.lineCap = x.lineJoin = 'round'; var gold = grad(x, 30, 170, '#FFF0BE', '#C9A24B', '#8A6526');
  if (n === 'hammer') { x.save(); x.translate(100, 100); x.rotate(.7); rr(x, -11, -30, 22, 105, 10); x.fillStyle = grad(x, -30, 75, '#A86C3C', '#4A2C1D'); x.fill(); rr(x, -52, -68, 104, 48, 12); x.fillStyle = gold; x.fill(); x.restore(); }
  else if (n === 'glove') { x.fillStyle = gold; x.strokeStyle = gold; x.lineWidth = 17; [[-1, 62], [1, 138]].forEach(function (d) { var s = d[0], y = d[1]; x.beginPath(); x.moveTo(100 - s * 62, y); x.lineTo(100 + s * 40, y); x.stroke(); x.beginPath(); x.moveTo(100 + s * 70, y); x.lineTo(100 + s * 30, y - 34); x.lineTo(100 + s * 30, y + 34); x.closePath(); x.fill(); }); }
  else if (n === 'rowblast') { x.fillStyle = gold; rr(x, 18, 84, 164, 32, 16); x.fill(); [[40, 40], [100, 30], [160, 40], [40, 160], [100, 170], [160, 160]].forEach(function (p) { poly(x, p[0], p[1], 17, 4, 0); x.fill(); }); }
  else { x.strokeStyle = gold; x.fillStyle = gold; x.lineWidth = 17; for (var i = 0; i < 2; i++) { x.save(); x.translate(100, 100); x.rotate(i * Math.PI); x.beginPath(); x.arc(0, 0, 56, -2.9, -.6); x.stroke(); poly(x, 49, -28, 28, 3, 1.1); x.fill(); x.restore(); } }
}
function drawIcon(x, n) {
  var gold = grad(x, 25, 175, '#FFF0BE', '#D2AC52', '#8A6526'), i;
  x.lineCap = x.lineJoin = 'round'; x.fillStyle = gold; x.strokeStyle = gold; x.lineWidth = 15;
  function star(col, edge) { x.beginPath(); for (var k = 0; k < 10; k++) { var a = -1.5708 + k * Math.PI / 5, r = k % 2 ? 40 : 88; x[k ? 'lineTo' : 'moveTo'](100 + r * Math.cos(a), 105 + r * Math.sin(a)); } x.closePath(); x.fillStyle = col; x.fill(); x.lineWidth = 7; x.strokeStyle = edge; x.stroke(); }
  if (n === 'star') star(gold, '#7A5718');
  else if (n === 'star0') star('#1A2A4C', '#6B5A36');
  else if (n === 'coin') { disc(x, 100, 100, 82, gold); x.lineWidth = 7; x.strokeStyle = '#8A6526'; disc(x, 100, 100, 60); x.stroke(); poly(x, 100, 100, 34, 4, 0); x.fillStyle = '#8A6526'; x.fill(); }
  else if (n === 'heart') { x.beginPath(); x.moveTo(100, 176); x.bezierCurveTo(-6, 106, 16, 28, 64, 30); x.bezierCurveTo(84, 30, 96, 46, 100, 58); x.bezierCurveTo(104, 46, 116, 30, 136, 30); x.bezierCurveTo(184, 28, 206, 106, 100, 176); x.fillStyle = grad(x, 30, 176, '#E0546C', '#7E1730'); x.fill(); goldRim(x, 8); }
  else if (n === 'chest' || n === 'chestopen') { if (n === 'chestopen') { disc(x, 100, 70, 40, '#FFF1B0'); rr(x, 24, 18, 152, 36, 14); x.fillStyle = gold; x.fill(); } else { rr(x, 24, 42, 152, 60, 26); x.fillStyle = grad(x, 42, 102, '#8A4A2A', '#5A2E18'); x.fill(); goldRim(x, 7); } rr(x, 24, 92, 152, 84, 10); x.fillStyle = grad(x, 92, 176, '#7A3F22', '#3E1F10'); x.fill(); goldRim(x, 7); rr(x, 84, 86, 32, 38, 7); x.fillStyle = gold; x.fill(); }
  else if (n === 'gift') { rr(x, 36, 82, 128, 94, 8); x.fillStyle = grad(x, 82, 176, '#8E2A41', '#4A1020'); x.fill(); rr(x, 26, 62, 148, 36, 8); x.fill(); x.fillStyle = gold; x.fillRect(89, 62, 22, 114); x.lineWidth = 11; x.beginPath(); x.ellipse(74, 46, 26, 14, .4, 0, TAU); x.stroke(); x.beginPath(); x.ellipse(126, 46, 26, 14, -.4, 0, TAU); x.stroke(); }
  else if (n === 'settings') { for (i = 0; i < 8; i++) { x.save(); x.translate(100, 100); x.rotate(i * TAU / 8); rr(x, -15, -86, 30, 40, 6); x.fill(); x.restore(); } x.lineWidth = 30; disc(x, 100, 100, 47); x.stroke(); }
  else if (n === 'lock') { x.beginPath(); x.arc(100, 80, 38, Math.PI, 0); x.lineTo(138, 100); x.moveTo(62, 80); x.lineTo(62, 100); x.stroke(); rr(x, 44, 90, 112, 90, 14); x.fill(); disc(x, 100, 130, 12, '#4A2C1D'); }
  else if (n === 'check') { x.lineWidth = 28; x.beginPath(); x.moveTo(36, 104); x.lineTo(82, 150); x.lineTo(166, 54); x.stroke(); }
  else if (n === 'hammerwork') drawBooster(x, 'hammer');
  else if (n === 'map') { x.lineWidth = 12; x.beginPath(); x.moveTo(22, 50); x.lineTo(74, 32); x.lineTo(126, 52); x.lineTo(178, 34); x.lineTo(178, 150); x.lineTo(126, 168); x.lineTo(74, 148); x.lineTo(22, 166); x.closePath(); x.moveTo(74, 32); x.lineTo(74, 148); x.moveTo(126, 52); x.lineTo(126, 168); x.stroke(); }
  else if (n === 'moves') { x.lineWidth = 16; x.beginPath(); x.moveTo(30, 100); x.lineTo(170, 100); x.moveTo(64, 62); x.lineTo(30, 100); x.lineTo(64, 138); x.moveTo(136, 62); x.lineTo(170, 100); x.lineTo(136, 138); x.stroke(); }
  else { rr(x, 50, 40, 100, 120, 14); x.fill(); }
}
function drawPerson(x, n) {
  var h = n === 'head';
  if (h) { disc(x, 150, 150, 148, '#16294A'); x.translate(150, 156); x.scale(.95, .95); x.translate(-400, -290); }
  x.beginPath(); x.ellipse(400, 290, 150, 180, 0, 0, TAU); x.fillStyle = '#3A2018'; x.fill();
  x.beginPath(); x.moveTo(170, 1000); x.bezierCurveTo(190, 560, 290, 480, 400, 480); x.bezierCurveTo(510, 480, 610, 560, 630, 1000); x.closePath(); x.fillStyle = grad(x, 480, 1000, '#2E7F86', '#123C47'); x.fill();
  x.fillStyle = '#E8BE9C'; x.fillRect(368, 390, 64, 110); x.beginPath(); x.ellipse(400, 310, 100, 126, 0, 0, TAU); x.fill();
  x.beginPath(); x.moveTo(290, 290); x.bezierCurveTo(300, 140, 500, 120, 515, 290); x.bezierCurveTo(470, 210, 380, 220, 290, 290); x.fillStyle = '#4A2A1E'; x.fill();
}
/* V2 parçaları için yedek çizimler */
var EXTRA_SIZE = { b_piano: [600, 400], b_tower: [600, 800], b_mosaic1: [400, 400], b_mosaic2: [600, 400], b_mosaic3: [600, 600] };
function drawExtra(name) {
  var big = /^b_(safe|turn|cabinet)/.test(name) ? 400 : /^b_chand/.test(name) ? 600 : /^b_cab\d/.test(name) ? 150 : 200;
  var dim = EXTRA_SIZE[name] || EXTRA_SIZE[name.replace(/\d$/, '')] || [big, big];
  var c = mk(dim[0], dim[1]), x = c.getContext('2d'), i; x.scale(dim[0] / 200, dim[1] / 200); x.lineCap = x.lineJoin = 'round';
  var gold = grad(x, 20, 180, '#FFF0BE', '#C9A24B', '#8A6526');
  if (/^b_candle/.test(name)) {
    rr(x, 56, 160, 88, 26, 10); x.fillStyle = gold; x.fill(); x.fillRect(90, 120, 20, 44); rr(x, 80, 66, 40, 62, 8); x.fillStyle = '#F4EBDC'; x.fill();
    if (name === 'b_candle1') { x.beginPath(); x.moveTo(100, 8); x.quadraticCurveTo(132, 48, 100, 64); x.quadraticCurveTo(68, 48, 100, 8); x.fillStyle = '#FFB423'; x.fill(); disc(x, 100, 48, 9, '#FFF3B0'); }
  } else if (name === 'b_veil') {
    rr(x, 14, 20, 172, 166, 36); x.fillStyle = grad(x, 20, 186, '#8E6B9A', '#4A3358'); x.fill(); goldRim(x, 5); x.strokeStyle = 'rgba(255,255,255,.25)'; x.lineWidth = 6;
    for (i = 0; i < 4; i++) { x.beginPath(); x.moveTo(46 + i * 36, 30); x.quadraticCurveTo(30 + i * 36, 110, 52 + i * 36, 178); x.stroke(); }
  } else if (name === 'b_water') { x.fillStyle = 'rgba(40,150,220,.5)'; x.fillRect(0, 0, 200, 200); x.strokeStyle = 'rgba(220,245,255,.6)'; x.lineWidth = 5; [50, 130].forEach(function (y) { x.beginPath(); x.moveTo(0, y); x.bezierCurveTo(50, y - 24, 50, y + 24, 100, y); x.bezierCurveTo(150, y - 24, 150, y + 24, 200, y); x.stroke(); }); }
  else if (name === 'b_valve') { x.strokeStyle = gold; x.lineWidth = 18; disc(x, 100, 100, 64); x.stroke(); for (i = 0; i < 3; i++) { x.beginPath(); x.moveTo(100, 100); x.lineTo(100 + 70 * Math.cos(i * TAU / 3), 100 + 70 * Math.sin(i * TAU / 3)); x.stroke(); } disc(x, 100, 100, 20, '#8E2A41'); }
  else if (/^b_portal/.test(name)) { var col = name === 'b_portala' ? '#39D0C0' : '#FF9F3A'; rr(x, 8, 8, 184, 184, 40); x.fillStyle = '#0D1426'; x.fill(); x.lineWidth = 14; x.strokeStyle = col; x.stroke(); disc(x, 100, 100, 48); x.lineWidth = 6; x.stroke(); }
  else if (name === 'b_piano') { rr(x, 4, 8, 192, 184, 8); x.fillStyle = grad(x, 8, 192, '#3A2014', '#140A06'); x.fill(); goldRim(x, 3); x.fillStyle = '#F4EBDC'; x.fillRect(16, 118, 168, 62); x.fillStyle = '#111'; for (i = 1; i < 12; i++) x.fillRect(16 + i * 14 - 4, 118, 8, 38); }
  else if (name === 'b_samovar') { x.beginPath(); x.moveTo(64, 46); x.lineTo(136, 46); x.bezierCurveTo(176, 90, 160, 150, 124, 162); x.lineTo(76, 162); x.bezierCurveTo(40, 150, 24, 90, 64, 46); x.fillStyle = grad(x, 46, 162, '#F4C27A', '#9A5A22'); x.fill(); goldRim(x, 6); rr(x, 66, 164, 68, 24, 6); x.fill(); rr(x, 82, 16, 36, 30, 8); x.fill(); disc(x, 100, 126, 11, '#FFF0BE'); }
  else if (name === 'b_carpetbody') { x.fillStyle = '#8E2F42'; x.fillRect(0, 26, 200, 148); x.fillStyle = gold; x.fillRect(0, 36, 200, 9); x.fillRect(0, 155, 200, 9); poly(x, 100, 100, 40, 4, 0); x.fill(); }
  else if (name === 'b_carpetroll') { x.fillStyle = '#8E2F42'; x.fillRect(0, 26, 90, 148); rr(x, 70, 14, 110, 172, 46); x.fillStyle = grad(x, 14, 186, '#B5485C', '#4E1420'); x.fill(); goldRim(x, 7); disc(x, 125, 100, 24); x.stroke(); }
  else if (/^b_mosaic/.test(name)) { var pal = ['#2E7F86', '#C9A24B', '#B9B2A6', '#8E2F42']; for (var yy = 0; yy < 10; yy++) for (var xx = 0; xx < 10; xx++) { x.fillStyle = pal[(Math.floor(Math.hypot(xx - 4.5, yy - 4.5)) + (+name.slice(8))) % 4]; x.fillRect(xx * 20 + 1, yy * 20 + 1, 18, 18); } }
  else if (name === 'b_cat') { x.fillStyle = '#8A8F9C'; x.beginPath(); x.ellipse(100, 136, 62, 46, 0, 0, TAU); x.fill(); disc(x, 100, 82, 42, '#9AA0AE'); [[-1], [1]].forEach(function (d) { x.beginPath(); x.moveTo(100 + d[0] * 40, 70); x.lineTo(100 + d[0] * 36, 24); x.lineTo(100 + d[0] * 10, 46); x.fill(); disc(x, 100 + d[0] * 16, 80, 7, '#FFD85A'); x.fillStyle = '#9AA0AE'; }); }
  else if (/^b_tower/.test(name)) { var h3 = +name.slice(7); rr(x, 18, 48, 164, 148, 6); x.fillStyle = grad(x, 48, 196, '#C9BBA4', '#7C6F5E'); x.fill(); goldRim(x, 3); x.beginPath(); x.moveTo(12, 52); x.lineTo(100, 6); x.lineTo(188, 52); x.closePath(); x.fillStyle = '#6E1F2F'; x.fill(); disc(x, 100, 92, 40, '#F4EBDC'); goldRim(x, 5); if (h3 < 3) { x.strokeStyle = '#333'; x.lineWidth = 2; x.beginPath(); x.moveTo(30, 110); x.lineTo(70, 130); x.lineTo(58, 170); x.stroke(); } if (h3 < 2) { x.beginPath(); x.moveTo(170, 66); x.lineTo(140, 120); x.lineTo(166, 160); x.stroke(); } }
  else if (/^b_safe/.test(name)) {
    var hp = +name.slice(6); rr(x, 6, 6, 188, 188, 18); x.fillStyle = grad(x, 6, 194, '#6B7180', '#2E323D'); x.fill(); goldRim(x, 5);
    rr(x, 26, 26, 148, 148, 10); x.fillStyle = '#434957'; x.fill(); goldRim(x, 3); x.strokeStyle = gold; x.lineWidth = 8; disc(x, 100, 100, 34); x.stroke();
    for (i = 0; i < 4; i++) { x.beginPath(); x.moveTo(100, 100); x.lineTo(100 + 46 * Math.cos(i * TAU / 4 + .8), 100 + 46 * Math.sin(i * TAU / 4 + .8)); x.stroke(); }
    if (hp < 3) { x.strokeStyle = '#111'; x.lineWidth = 3; x.beginPath(); x.moveTo(30, 40); x.lineTo(70, 70); x.lineTo(56, 96); x.stroke(); }
    if (hp < 2) { x.fillStyle = '#FFE9A0'; x.fillRect(170, 30, 10, 140); }
  } else if (name === 'b_web') {
    x.strokeStyle = 'rgba(235,240,250,.85)'; x.lineWidth = 3.5;
    for (i = 0; i < 8; i++) { x.beginPath(); x.moveTo(100, 100); x.lineTo(100 + 108 * Math.cos(i * TAU / 8), 100 + 108 * Math.sin(i * TAU / 8)); x.stroke(); }
    [32, 58, 86].forEach(function (r) { poly(x, 100, 100, r, 8, 0); x.stroke(); });
  } else if (name === 'b_key') {
    x.strokeStyle = gold; x.lineWidth = 20; disc(x, 100, 58, 34); x.stroke(); x.beginPath(); x.moveTo(100, 94); x.lineTo(100, 176); x.moveTo(100, 150); x.lineTo(134, 150); x.moveTo(100, 176); x.lineTo(128, 176); x.stroke();
  } else if (name === 'b_exit') {
    rr(x, 22, 156, 156, 40, 14); x.fillStyle = grad(x, 156, 196, '#C9A24B', '#6A4A14'); x.fill(); disc(x, 100, 170, 9, '#1A1208'); x.fillStyle = '#1A1208'; x.fillRect(96, 172, 8, 18);
  } else if (/^b_glass/.test(name)) {
    var h2 = +name.slice(7); x.beginPath(); x.moveTo(20, 184); x.lineTo(20, 100); x.arc(100, 100, 80, Math.PI, 0); x.lineTo(180, 184); x.closePath();
    x.fillStyle = 'rgba(190,230,255,' + (.1 + h2 * .07) + ')'; x.fill(); x.lineWidth = 6; x.strokeStyle = 'rgba(230,248,255,.85)'; x.stroke(); rr(x, 12, 176, 176, 18, 6); x.fillStyle = gold; x.fill();
    x.lineWidth = 3; x.strokeStyle = '#fff'; if (h2 < 3) { x.beginPath(); x.moveTo(52, 50); x.lineTo(80, 80); x.lineTo(66, 108); x.stroke(); } if (h2 < 2) { x.beginPath(); x.moveTo(160, 80); x.lineTo(128, 112); x.lineTo(150, 150); x.stroke(); }
  } else if (name === 'b_turn') {
    disc(x, 100, 100, 96, grad(x, 4, 196, '#E2C77E', '#7A5A1E')); disc(x, 100, 100, 82, '#5A431A'); x.strokeStyle = 'rgba(255,230,160,.7)'; x.lineWidth = 6;
    for (i = 0; i < 4; i++) { x.save(); x.translate(100, 100); x.rotate(i * TAU / 4); x.beginPath(); x.arc(0, 0, 64, -.9, .3); x.stroke(); poly(x, 64 * Math.cos(.3), 64 * Math.sin(.3) + 4, 11, 3, Math.PI / 2 + .3); x.fillStyle = '#FFE9A0'; x.fill(); x.restore(); }
  } else if (name === 'b_cabinet') {
    rr(x, 4, 4, 192, 192, 14); x.fillStyle = grad(x, 4, 196, '#7A4A2C', '#3A2014'); x.fill(); goldRim(x, 5);
    [[16, 16], [104, 16], [16, 104], [104, 104]].forEach(function (p) { rr(x, p[0], p[1], 80, 80, 8); x.fillStyle = '#E9D9B4'; x.fill(); goldRim(x, 2.5); });
  } else if (/^b_cab\d/.test(name)) {
    var col = ['#D42C2C', '#1F7FD8', '#1FA84C', '#E8B90E', '#B03CD8', '#F6F4EE'][+name.slice(5)];
    x.beginPath(); x.moveTo(74, 30); x.lineTo(126, 30); x.lineTo(118, 62); x.bezierCurveTo(196, 110, 160, 184, 100, 184); x.bezierCurveTo(40, 184, 4, 110, 82, 62); x.closePath(); x.fillStyle = col; x.fill(); goldRim(x, 10);
  } else if (name === 'b_clock') {
    x.lineWidth = 13; x.strokeStyle = gold; disc(x, 100, 100, 86); x.stroke(); disc(x, 100, 14, 16, gold); disc(x, 100, 164, 33, '#101A30'); x.lineWidth = 6; x.stroke();
  } else if (name === 'b_belt') {
    x.fillStyle = '#6E1F2F'; x.fillRect(0, 0, 200, 200); x.fillStyle = '#C9A24B'; x.fillRect(10, 0, 8, 200); x.fillRect(182, 0, 8, 200);
    x.strokeStyle = 'rgba(235,207,138,.75)'; x.lineWidth = 14; [50, 150].forEach(function (y) { x.beginPath(); x.moveTo(60, y + 22); x.lineTo(100, y - 18); x.lineTo(140, y + 22); x.stroke(); });
  } else if (/^b_oyster/.test(name)) {
    var open = name === 'b_oystero', shell = grad(x, 30, 180, '#D9C7D8', '#6E5A7A');
    if (open) { x.beginPath(); x.ellipse(100, 70, 76, 56, 0, Math.PI, 0); x.fillStyle = shell; x.fill(); goldRim(x, 4); disc(x, 100, 106, 32, grad(x, 74, 138, '#FFFFFF', '#B9C2DA')); x.beginPath(); x.ellipse(100, 130, 82, 44, 0, 0, Math.PI); x.fillStyle = shell; x.fill(); x.stroke(); }
    else { x.beginPath(); x.ellipse(100, 108, 84, 66, 0, 0, TAU); x.fillStyle = shell; x.fill(); goldRim(x, 5); x.lineWidth = 4; for (i = -3; i <= 3; i++) { x.beginPath(); x.moveTo(100, 170); x.quadraticCurveTo(100 + i * 24, 110, 100 + i * 23, 52 + Math.abs(i) * 7); x.stroke(); } }
  } else if (/^b_chand/.test(name)) {
    var st2 = +name.slice(7); x.strokeStyle = gold; x.lineWidth = 8; x.beginPath(); x.moveTo(100, 0); x.lineTo(100, 90); x.stroke();
    [[64, 100], [86, 66]].forEach(function (p) { x.beginPath(); x.ellipse(100, p[0] + 30, p[1], 18, 0, 0, TAU); x.stroke(); });
    for (i = 0; i < 4 + st2 * 4; i++) { var px = 16 + (i * 47) % 168; poly(x, px, 150 + (i % 3) * 14, 11, 4, TAU / 4); x.fillStyle = '#DDF1FF'; x.fill(); }
    for (i = 0; i < st2 + 1; i++) disc(x, 40 + i * 120 / Math.max(1, st2), 82, 9, '#FFE9A0');
  } else return null;
  return c;
}
function placeholder(name) {
  var c, x;
  if (/^(salih|muaz)_/.test(name)) { c = /_head$/.test(name) ? mk(300) : mk(800, 1000); drawPerson(c.getContext('2d'), name.split('_')[1]); return c; }
  if (/^b_(safe|web|key|exit|glass|turn|cab|clock|belt|oyster|chand|candle|veil|water|valve|portal|piano|samovar|carpet|mosaic|cat|tower)/.test(name)) return drawExtra(name) || mk(200);
  if (/^(room|bg_)/.test(name)) {
    c = mk(540, 960); x = c.getContext('2d');
    var stage = /^room\d_/.test(name) ? +name.slice(6) : 2;
    x.fillStyle = grad(x, 0, 960, name === 'bg_board' ? '#0E1B33' : '#2A2F52', name === 'bg_board' ? '#1A1420' : '#7A4A4A', name === 'bg_board' ? '#0B1224' : '#24140F'); x.fillRect(0, 0, 540, 960);
    if (name !== 'bg_board') {
      for (var i = 0; i < 3; i++) { var px = 60 + i * 150; x.beginPath(); x.moveTo(px, 520); x.lineTo(px, 250); x.arc(px + 60, 250, 60, Math.PI, 0); x.lineTo(px + 120, 520); x.closePath(); x.fillStyle = grad(x, 190, 520, '#3B4C86', '#E39A6A', '#2F5B77'); x.fill(); x.lineWidth = 8; x.strokeStyle = stage > 1 ? '#C9A24B' : '#4A3A30'; x.stroke(); if (stage > 1) { x.fillStyle = '#6E1F2F'; x.fillRect(px - 14, 196, 22, 330); } }
      x.fillStyle = grad(x, 600, 960, stage ? '#6A4128' : '#3A2C24', '#1C100A'); x.fillRect(0, 600, 540, 360);
      if (stage > 2) { disc(x, 270, 150, 46, 'rgba(255,220,140,.9)'); } if (stage > 4) { rr(x, 90, 640, 360, 120, 30); x.fillStyle = '#6E1F2F'; x.fill(); }
    }
    return c;
  }
  if (name === 'logo_plate') { c = mk(1000, 420); x = c.getContext('2d'); rr(x, 14, 14, 972, 392, 90); x.fillStyle = grad(x, 14, 406, '#1B3158', '#0C1830'); x.fill(); x.lineWidth = 12; x.strokeStyle = '#C9A24B'; x.stroke(); rr(x, 40, 40, 920, 340, 70); x.lineWidth = 4; x.stroke(); return c; }
  c = mk(200); x = c.getContext('2d');
  if (name === 'g5') drawPearl(x);
  else if (/^g\d$/.test(name)) drawGem(x, +name[1]);
  else if (/^sp_/.test(name)) drawSpecial(x, name.slice(3));
  else if (/^b_/.test(name)) drawBlock(x, name.slice(2));
  else if (/^bo_/.test(name)) drawBooster(x, name.slice(3));
  else drawIcon(x, name.slice(2));
  return c;
}

var Art = {
  imgs: {}, urls: {}, real: {},
  list: (function () {
    var l = 'g0 g1 g2 g3 g4 g5 b_safe1 b_safe2 b_safe3 b_web b_key b_exit b_glass1 b_glass2 b_glass3 b_turn b_cabinet b_cab0 b_cab1 b_cab2 b_cab3 b_cab4 b_cab5 b_clock b_belt b_oysterc b_oystero b_chand1 b_chand2 b_chand3 sp_arrowh sp_arrowv sp_prop sp_bomb sp_orb b_crate1 b_crate2 b_crate3 b_vase2 b_vase1 b_ivy b_dust1 b_dust2 b_drawer0 b_drawer1 b_drawer2 b_drawer3 b_drawer4 b_marble bo_hammer bo_glove bo_rowblast bo_shuffle i_star i_star0 i_coin i_heart i_moves i_chest i_chestopen i_gift i_settings i_lock i_check i_hammerwork i_map i_book i_trophy salih_idle salih_happy salih_worry salih_head muaz_idle muaz_head b_candle0 b_candle1 b_veil b_water b_valve b_portala b_portalb b_piano b_samovar b_carpetroll b_carpetbody b_mosaic1 b_mosaic2 b_mosaic3 b_cat b_tower1 b_tower2 b_tower3 logo_plate bg_board';
    return l.split(' ');
  })(),
  load: function (name, cb) {
    if (Art.imgs[name]) { if (cb) cb(); return; }
    var im = new Image(), done = false;
    im.onload = function () { if (done) return; done = true; Art.imgs[name] = im; Art.real[name] = true; Art.urls[name] = 'img/' + name + '.webp'; if (cb) cb(); };
    im.onerror = function () { if (done) return; done = true; var c = placeholder(name); Art.imgs[name] = c; Art.urls[name] = c.toDataURL(); if (cb) cb(); };
    im.src = 'img/' + name + '.webp';
  },
  preload: function (cb) { var n = Art.list.length; Art.list.forEach(function (k) { Art.load(k, function () { if (!--n) cb(); }); }); },
  url: function (name) { return Art.urls[name] || ''; },
  get: function (name) { return Art.imgs[name]; }
};

/* ---------------- Tahta ---------------- */
var cv, cx, hooks = {}, dpr = 1, W = 0, H = 0, cs = 40, ox = 0, oy = 0;
var game = null, rows = 0, cols = 0, st = [], sprites = {}, staticLayer = null, cache = {}, glows = [], shardImg = [];
var bigs = {}, turns = {}, flySrc = null, mosaics = {}, water = 0, waterShown = 0, warps = {};
/* Bölüm istatistikleri (etkinlikler için) */
var stats = newStats();
function newStats() { return { colors: [0, 0, 0, 0, 0, 0], specials: { arrow: 0, prop: 0, bomb: 0, orb: 0 }, combos: 0, blocks: {}, maxCascade: 0 }; }
function countColor(p) { if (p && p.kind === 'gem' && p.color >= 0 && p.color < 6) stats.colors[p.color]++; }
function countBlock(t) { stats.blocks[t] = (stats.blocks[t] || 0) + 1; }
var GONE = { blockGone: 0, carpet: 'carpet', bigGone: 0, ivyGone: 'ivy', webGone: 'web', glassGone: 'glass', veilGone: 'veil', valveGone: 'valve', mosaicFound: 'mosaic' };
function collect(e) {
  if (e.ev === 'clear') countColor(sprites[e.id]);
  else if (e.ev === 'spawnSpecial') { (e.from || []).forEach(function (id) { countColor(sprites[id]); }); var k = String(e.kind).replace(/[HV]$/, ''); if (stats.specials[k] !== undefined) stats.specials[k]++; }
  else if (e.ev === 'fire' && /^(cross|cross3|bomb9|orbAll|orbCombo)$/.test(e.kind)) stats.combos++;
  else if (e.ev === 'fly' && e.carry) stats.combos++;
  else if (GONE[e.ev] !== undefined) countBlock(GONE[e.ev] || e.type);
}
var tweens = [], parts = [], fx = [], raf = 0, now = 0, last = 0, shakeAmp = 0;
var busy = false, queued = null, selected = null, boosterMode = null, boosterFirst = null, hintCells = null, guide = null, hintTimer = 0, glintTimer = 0, speed = 1;
var MAXP = 160;

function playable(r, c) { return r >= 0 && c >= 0 && r < rows && c < cols && game.cells[r][c] !== null; }
function X(c) { return ox + (c + .5) * cs; }
function Y(r) { return oy + (r + .5) * cs; }

function sprite(name) {
  var s = cache[name];
  if (!s) {
    var px = Math.ceil(cs * dpr); s = mk(px); var x = s.getContext('2d'); x.imageSmoothingQuality = 'high';
    var im = Art.get(name); if (!im) { Art.load(name); return s; }
    var pad = /^b_/.test(name) && name !== 'b_key' ? 0 : px * .035; x.drawImage(im, pad, pad, px - pad * 2, px - pad * 2); cache[name] = s;
  }
  return s;
}
function pieceName(p) { return p.kind === 'gem' ? 'g' + p.color : p.kind === 'key' ? 'b_key' : 'sp_' + p.kind.toLowerCase(); }
function bigSprite(name, w, h) {
  var key = name + '@' + w + 'x' + h, s = cache[key];
  if (!s) { var im = Art.get(name); s = mk(Math.ceil(w * cs * dpr), Math.ceil(h * cs * dpr)); if (!im) { Art.load(name); return s; } var x = s.getContext('2d'); x.imageSmoothingQuality = 'high'; x.drawImage(im, 0, 0, s.width, s.height); cache[key] = s; }
  return s;
}
function blockName(b) {
  if (b.type === 'crate') return 'b_crate' + Math.max(1, Math.min(3, b.hp));
  if (b.type === 'vase') return 'b_vase' + Math.max(1, Math.min(2, b.hp));
  if (b.type === 'drawer') return 'b_drawer' + (b.color || 0);
  if (b.type === 'oyster') return b.open ? 'b_oystero' : 'b_oysterc';
  if (b.type === 'candle') return b.lit > 0 ? 'b_candle1' : 'b_candle0';
  return 'b_' + b.type;
}
function glowSprite(rgb) {
  var c = mk(128), x = c.getContext('2d'), g = x.createRadialGradient(64, 64, 0, 64, 64, 64);
  g.addColorStop(0, 'rgba(255,255,255,.95)'); g.addColorStop(.25, 'rgba(' + rgb + ',.7)'); g.addColorStop(1, 'rgba(' + rgb + ',0)');
  x.fillStyle = g; x.fillRect(0, 0, 128, 128); return c;
}
var G_GOLD, G_WHITE, TRAIL, STAR4;
function bake() {
  G_GOLD = glowSprite('255,205,110'); G_WHITE = glowSprite('200,230,255');
  glows = ['255,43,43', '30,155,255', '33,212,90', '255,210,26', '217,75,255', '244,247,255'].map(glowSprite);
  TRAIL = mk(256, 64); var x = TRAIL.getContext('2d'), g = x.createLinearGradient(0, 0, 256, 0);
  g.addColorStop(0, 'rgba(255,200,90,0)'); g.addColorStop(.75, 'rgba(255,224,150,.8)'); g.addColorStop(1, 'rgba(255,255,255,1)');
  x.fillStyle = g; x.beginPath(); x.moveTo(0, 32); x.quadraticCurveTo(190, 8, 236, 14); x.quadraticCurveTo(270, 32, 236, 50); x.quadraticCurveTo(190, 56, 0, 32); x.fill();
  STAR4 = mk(64); x = STAR4.getContext('2d'); x.fillStyle = '#FFF8E0'; x.beginPath(); x.moveTo(32, 0); x.quadraticCurveTo(35, 29, 64, 32); x.quadraticCurveTo(35, 35, 32, 64); x.quadraticCurveTo(29, 35, 0, 32); x.quadraticCurveTo(29, 29, 32, 0); x.fill();
  var sh = function (col, lite, shape) {
    var c = mk(32), x = c.getContext('2d'); x.fillStyle = col; x.beginPath();
    if (shape === 'leaf') { x.moveTo(16, 1); x.bezierCurveTo(32, 9, 28, 25, 16, 31); x.bezierCurveTo(4, 25, 0, 9, 16, 1); }
    else if (shape === 'splinter') { x.moveTo(2, 13); x.lineTo(30, 9); x.lineTo(26, 20); x.lineTo(8, 23); }
    else { x.moveTo(16, 2); x.lineTo(29, 14); x.lineTo(19, 30); x.lineTo(4, 19); }
    x.fill(); x.fillStyle = lite; x.beginPath(); x.moveTo(16, 4); x.lineTo(24, 14); x.lineTo(11, 17); x.fill(); return c;
  };
  shardImg = COLORS.map(function (c) { return sh(c.main, c.light); });
  shardImg.wood = sh('#7A4A28', '#B98556', 'splinter'); shardImg.porc = sh('#F3ECDD', '#2456A0'); shardImg.leaf = sh('#4F7A33', '#8FB25E', 'leaf');
  shardImg.stone = sh('#B9B2A6', '#E9E4DA'); shardImg.gold = sh('#C9A24B', '#FFF0BE'); shardImg.iron = sh('#5A606E', '#AEB6C6', 'splinter'); shardImg.glass = sh('rgba(190,228,255,.85)', '#FFFFFF', 'splinter'); shardImg.silk = sh('rgba(235,240,250,.8)', '#FFFFFF', 'splinter'); shardImg.crystal = sh('#BFE6FF', '#FFFFFF');
  var d = mk(64); x = d.getContext('2d'); g = x.createRadialGradient(32, 32, 0, 32, 32, 32); g.addColorStop(0, 'rgba(226,210,180,.7)'); g.addColorStop(1, 'rgba(226,210,180,0)'); x.fillStyle = g; x.fillRect(0, 0, 64, 64); shardImg.puff = d;
}

/* Maskenin dış hattı: hücre kenarlarını döngülere bağlar */
function outlines() {
  var edges = {}, loops = [];
  function add(x1, y1, x2, y2) { var k = x1 + ',' + y1; (edges[k] = edges[k] || []).push({ x: x2, y: y2, dx: x2 - x1, dy: y2 - y1 }); }
  for (var r = 0; r < rows; r++) for (var c = 0; c < cols; c++) if (playable(r, c)) {
    if (!playable(r - 1, c)) add(c, r, c + 1, r);
    if (!playable(r, c + 1)) add(c + 1, r, c + 1, r + 1);
    if (!playable(r + 1, c)) add(c + 1, r + 1, c, r + 1);
    if (!playable(r, c - 1)) add(c, r + 1, c, r);
  }
  Object.keys(edges).forEach(function (start) {
    while (edges[start] && edges[start].length) {
      var pts = [], k = start, dir = null;
      for (var guard = 0; guard < 500; guard++) {
        var list = edges[k]; if (!list || !list.length) break;
        var i = 0; if (list.length > 1 && dir) for (var j = 0; j < list.length; j++) if (list[j].dx === -dir.dy && list[j].dy === dir.dx) i = j;
        var e = list.splice(i, 1)[0], p = k.split(',');
        if (!dir || e.dx !== dir.dx || e.dy !== dir.dy) pts.push({ x: +p[0], y: +p[1] });
        dir = e; k = e.x + ',' + e.y; if (k === start) break;
      }
      var n = pts.length;
      if (n > 3) {
        var a = pts[n - 1], b = pts[0], d = pts[1];
        if ((a.x === b.x && b.x === d.x) || (a.y === b.y && b.y === d.y)) pts.shift();
        loops.push(pts);
      }
    }
  });
  return loops;
}
function loopPath(x, loops, off, radius) {
  x.beginPath();
  loops.forEach(function (pts) {
    var n = pts.length, q = [];
    for (var i = 0; i < n; i++) {
      var a = pts[(i + n - 1) % n], b = pts[i], c = pts[(i + 1) % n];
      var l1 = Math.abs(b.x - a.x) + Math.abs(b.y - a.y), l2 = Math.abs(c.x - b.x) + Math.abs(c.y - b.y);
      var n1x = (b.y - a.y) / l1, n1y = -(b.x - a.x) / l1, n2x = (c.y - b.y) / l2, n2y = -(c.x - b.x) / l2;
      q.push({ x: ox + b.x * cs + (n1x + n2x) * off, y: oy + b.y * cs + (n1y + n2y) * off });
    }
    var s = q[n - 1], t = q[0]; x.moveTo((s.x + t.x) / 2, (s.y + t.y) / 2);
    for (var m = 0; m < n; m++) { var p = q[m], nx = q[(m + 1) % n]; x.arcTo(p.x, p.y, (p.x + nx.x) / 2, (p.y + nx.y) / 2, radius); }
    x.closePath();
  });
}
function bakeStatic() {
  staticLayer = mk(cv.width, cv.height);
  var x = staticLayer.getContext('2d'); x.scale(dpr, dpr); x.lineJoin = 'round';
  var loops = outlines(), pad = cs * .1;
  x.save(); x.shadowColor = 'rgba(0,0,0,.65)'; x.shadowBlur = 22 * dpr; x.shadowOffsetY = 8 * dpr;
  loopPath(x, loops, pad, cs * .22); x.fillStyle = '#2A1810'; x.fill(); x.restore();
  for (var r = 0; r < rows; r++) for (var c = 0; c < cols; c++) if (playable(r, c)) {
    var px = ox + c * cs, py = oy + r * cs, odd = (r + c) % 2;
    var g = x.createLinearGradient(px, py, px, py + cs);
    g.addColorStop(0, odd ? '#46536D' : '#3B4760'); g.addColorStop(1, odd ? '#3D4963' : '#333E56');
    x.fillStyle = g; x.fillRect(px, py, cs + .5, cs + .5);
    rr(x, px + 2.5, py + 2.5, cs - 5, cs - 5, cs * .14); x.lineWidth = 1; x.strokeStyle = odd ? 'rgba(232,236,248,.15)' : 'rgba(232,236,248,.09)'; x.stroke();
  }
  var stroke = function (off, w, col) { loopPath(x, loops, off, cs * .22); x.lineWidth = w; x.strokeStyle = col; x.stroke(); };
  var gg = x.createLinearGradient(0, oy, cs * cols * .4, oy + rows * cs);
  gg.addColorStop(0, '#F2DC9C'); gg.addColorStop(.3, '#B38C3C'); gg.addColorStop(.55, '#EBCF8A'); gg.addColorStop(.8, '#9C7630'); gg.addColorStop(1, '#D9BA6C');
  var fw = Math.max(4.5, cs * .12);
  stroke(pad + fw * .2, fw + 3, '#3A2410'); stroke(pad + fw * .2, fw, gg);
  stroke(pad + fw * .45, 1, 'rgba(255,246,214,.75)'); stroke(pad - fw * .42, 1.2, 'rgba(20,10,4,.6)');
}

function mkSprite(p, r, c) { return { id: p.id, kind: p.kind, color: p.color, timer: p.timer, r: r, c: c, s: 1, sx: 1, sy: 1, a: 1, lift: 0 }; }
function bigItems(b) { var a = b.items || b.colors || b.slots; return a ? a.map(function (v) { return v === null || v === undefined || v < 0 ? null : typeof v === 'object' ? v.color : v; }) : []; }
function cellState(cell) {
  var b = cell.block;
  return { block: b ? { type: b.type, hp: b.hp, color: b.color, big: b.big, open: b.open, lit: b.lit, fill: b.fill } : null,
    veil: cell.veil || 0, cat: cell.cat || 0, portal: cell.portal || null, ivy: cell.ivy || 0, dust: cell.dust || 0, web: cell.web || 0, glass: cell.glass || 0,
    exit: !!cell.exit, belt: cell.belt || null, turn: cell.turn, sh: 0, web_k: 1 };
}
function bigColor(b) { return b.type === 'piano' ? b.seq[Math.min(b.seq.length - 1, b.max - b.hp)] : b.color; }
function syncFromGame() {
  mosaics = {}; (game.mosaics || []).forEach(function (m) { if (!m.found) mosaics[m.id] = { r: m.r, c: m.c, h: m.h, w: m.w }; });
  water = waterShown = game.water || 0; warps = {};
  sprites = {}; st = []; bigs = {}; turns = {}; flySrc = null;
  (game.big || []).forEach(function (b) { if (b.hp > 0) bigs[b.id] = { id: b.id, type: b.type, r: b.r, c: b.c, h: b.h, w: b.w, hp: b.hp, max: b.max, items: bigItems(b), color: bigColor(b), upright: b.upright || b.h > b.w, sh: 0, swing: 0 }; });
  for (var r = 0; r < rows; r++) {
    st.push([]);
    for (var c = 0; c < cols; c++) {
      var cell = game.cells[r][c];
      st[r].push(cell ? cellState(cell) : null);
      if (!cell) continue;
      if (cell.turn !== undefined && cell.turn !== null && cell.turn !== false) { var t = turns[cell.turn]; if (!t) turns[cell.turn] = { r: r, c: c, r2: r, c2: c, a: 0 }; else { t.r = Math.min(t.r, r); t.c = Math.min(t.c, c); t.r2 = Math.max(t.r2, r); t.c2 = Math.max(t.c2, c); } }
      if (cell.piece) sprites[cell.piece.id] = mkSprite(cell.piece, r, c);
    }
  }
}
/* Ekrandaki durum ile motorun durumu arasındaki farkları sayar (test için) */
function mismatches() {
  var bad = [], n = 0, r, c;
  for (r = 0; r < rows; r++) for (c = 0; c < cols; c++) {
    var cell = game.cells[r][c], s = st[r][c]; if (!cell) continue;
    var b = cell.block;
    if (!!b !== !!s.block || (b && (b.type !== s.block.type || (!b.big && b.hp !== s.block.hp)))) bad.push('block ' + r + ',' + c + ' ' + (s.block && s.block.type + s.block.hp) + ' want ' + (b && b.type + b.hp));
    else if (b && b.type === 'oyster' && !!b.open !== !!s.block.open) bad.push('oyster ' + r + ',' + c);
    ['ivy', 'dust', 'web', 'glass', 'veil', 'cat'].forEach(function (k) { if ((cell[k] || 0) !== s[k]) bad.push(k + ' ' + r + ',' + c + ' ' + s[k] + ' want ' + cell[k]); });
    if (b && s.block && ((b.lit || 0) > 0) !== ((s.block.lit || 0) > 0)) bad.push('candle ' + r + ',' + c);
    if (b && s.block && (b.fill || 0) !== (s.block.fill || 0)) bad.push('samovar ' + r + ',' + c);
    if (cell.piece) {
      n++; var p = sprites[cell.piece.id];
      if (!p) bad.push('missing ' + cell.piece.id + ' ' + cell.piece.kind + ' @' + r + ',' + c);
      else if (Math.abs(p.r - r) > .01 || Math.abs(p.c - c) > .01 || p.kind !== cell.piece.kind || (p.kind === 'gem' && p.color !== cell.piece.color)) bad.push('wrong ' + p.id + ' ' + p.kind + p.color + '@' + p.r + ',' + p.c + ' want ' + cell.piece.kind + cell.piece.color + '@' + r + ',' + c);
      else if ((p.timer === undefined ? null : p.timer) !== (cell.piece.timer === undefined ? null : cell.piece.timer)) bad.push('timer ' + p.id + ' ' + p.timer + ' want ' + cell.piece.timer);
    }
  }
  var k = Object.keys(sprites).length; if (k !== n) bad.push('count ' + k + '/' + n);
  var live = (game.big || []).filter(function (g) { return g.hp > 0; });
  live.forEach(function (g) { var v = bigs[g.id]; if (!v) bad.push('big missing ' + g.id); else if (v.hp !== g.hp) bad.push('big hp ' + g.type + ' ' + v.hp + ' want ' + g.hp); else if (bigItems(g).filter(function (i) { return i !== null; }).sort().join() !== v.items.filter(function (i) { return i !== null; }).sort().join()) bad.push('big items ' + g.id); });
  live.forEach(function (g) { var v = bigs[g.id]; if (!v) return; if (g.type === 'carpet' && (g.w !== v.w || g.h !== v.h)) bad.push('carpet size'); if ((g.type === 'piano' || g.type === 'tower') && bigColor(g) !== v.color) bad.push(g.type + ' color ' + v.color + ' want ' + bigColor(g)); });
  if (live.length !== Object.keys(bigs).length) bad.push('big count');
  if ((game.water || 0) !== water) bad.push('water ' + water + ' want ' + game.water);
  var mc = (game.mosaics || []).filter(function (m) { return !m.found; }).length; if (mc !== Object.keys(mosaics).length) bad.push('mosaic');
  return bad;
}

/* ---------------- Zamanlama ---------------- */
function tw(dur, delay, update, done) { tweens.push({ t: -(delay || 0), d: dur, u: update, f: done }); kick(); }
function after(delay, f) { tw(1, delay, null, f); }
function kick() { if (!raf) { last = 0; raf = requestAnimationFrame(frame); } }
function frame(ts) {
  raf = 0;
  var dt = last ? Math.min(48, ts - last) : 16; last = ts; var sdt = dt * speed; now += sdt;
  var list = tweens; tweens = [];
  var keep = [], fin = [];
  for (var i = 0; i < list.length; i++) {
    var a = list[i]; a.t += sdt;
    if (a.t < 0) { keep.push(a); continue; }
    var k = Math.min(1, a.t / a.d); if (a.u) a.u(k);
    if (k < 1) keep.push(a); else if (a.f) fin.push(a.f);
  }
  tweens = keep.concat(tweens);
  for (var j = 0; j < fin.length; j++) fin[j]();
  stepParts(sdt / 1000);
  for (var f = fx.length - 1; f >= 0; f--) { fx[f].t += sdt; if (fx[f].t >= fx[f].d) fx.splice(f, 1); }
  shakeAmp *= Math.pow(.99, sdt); if (shakeAmp < .4) shakeAmp = 0;
  if (hintCells && now > 4200) { hintCells = null; armHint(); }
  draw();
  if (tweens.length || parts.length || fx.length || shakeAmp || guide || hintCells || selected || boosterMode) { if (!raf) raf = requestAnimationFrame(frame); }
  else last = 0;
}
function stepParts(dt) {
  for (var i = parts.length - 1; i >= 0; i--) {
    var p = parts[i]; p.t += dt;
    if (p.t >= p.life) { parts[i] = parts[parts.length - 1]; parts.pop(); continue; }
    p.vy += p.g * dt; p.x += p.vx * dt; p.y += p.vy * dt; p.rot += p.vr * dt;
  }
}
function part(o) { if (parts.length >= MAXP) return; o.t = 0; o.rot = o.rot || Math.random() * TAU; o.vr = o.vr === undefined ? (Math.random() - .5) * 14 : o.vr; o.g = o.g === undefined ? cs * 22 : o.g; parts.push(o); }
function burst(x, y, img, n, size, spd, life) {
  for (var i = 0; i < n; i++) { var a = Math.random() * TAU, v = cs * (spd || 4) * (.4 + Math.random()); part({ x: x, y: y, vx: Math.cos(a) * v, vy: Math.sin(a) * v - cs * 2, img: img, sz: cs * size * (.6 + Math.random() * .7), life: (life || .5) * (.7 + Math.random() * .6) }); }
}
function dust(x, y, n) { for (var i = 0; i < n; i++) part({ x: x + (Math.random() - .5) * cs * .7, y: y + (Math.random() - .5) * cs * .7, vx: (Math.random() - .5) * cs * 1.6, vy: -Math.random() * cs * 1.2, g: cs, img: shardImg.puff, sz: cs * (.5 + Math.random() * .5), life: .5, grow: 1, vr: 0 }); }
function sparks(x, y, n, spread) { for (var i = 0; i < n; i++) { var a = Math.random() * TAU, v = cs * (spread || 3) * Math.random(); part({ x: x, y: y, vx: Math.cos(a) * v, vy: Math.sin(a) * v - cs, g: cs * 7, img: STAR4, sz: cs * (.14 + Math.random() * .2), life: .35 + Math.random() * .35, add: 1 }); } }
function flash(x, y, img, r0, r1, d, delay) { fx.push({ k: 'glow', x: x, y: y, img: img, r0: r0, r1: r1, t: -(delay || 0), d: d }); }

/* ---------------- Çizim ---------------- */
function blit(img, x, y, size, rot, a, sx, sy) {
  cx.globalAlpha = a;
  if (rot || (sx !== undefined && (sx !== 1 || sy !== 1))) {
    cx.save(); cx.translate(x, y); if (rot) cx.rotate(rot); if (sx !== undefined) cx.scale(sx, sy); cx.drawImage(img, -size / 2, -size / 2, size, size); cx.restore();
  } else cx.drawImage(img, x - size / 2, y - size / 2, size, size);
  cx.globalAlpha = 1;
}
function draw() {
  cx.setTransform(1, 0, 0, 1, 0, 0); cx.clearRect(0, 0, cv.width, cv.height);
  if (!game || !staticLayer) return;
  var shx = 0, shy = 0;
  if (shakeAmp) { shx = Math.sin(now * .09) * shakeAmp; shy = Math.cos(now * .117) * shakeAmp; }
  cx.drawImage(staticLayer, Math.round(shx * dpr), Math.round(shy * dpr));
  cx.setTransform(dpr, 0, 0, dpr, shx * dpr, shy * dpr);
  var r, c, s;
  for (r = 0; r < rows; r++) for (c = 0; c < cols; c++) { s = st[r][c]; if (s && s.dust) cx.drawImage(sprite('b_dust' + Math.min(2, s.dust)), ox + c * cs, oy + r * cs, cs, cs); }
  drawFloor(); drawRelic();
  if (selected) { cx.globalAlpha = .9; rr(cx, ox + selected[1] * cs + 2, oy + selected[0] * cs + 2, cs - 4, cs - 4, cs * .18); cx.fillStyle = 'rgba(235,207,138,.18)'; cx.fill(); cx.lineWidth = 2; cx.strokeStyle = '#EBCF8A'; cx.stroke(); cx.globalAlpha = 1; }
  var lifted = [];
  for (var id in sprites) { var p = sprites[id]; if (p.lift) lifted.push(p); else drawPiece(p); }
  for (r = 0; r < rows; r++) for (c = 0; c < cols; c++) {
    s = st[r][c]; if (!s) continue;
    var jx = s.sh ? Math.sin(s.sh * 22) * s.sh * cs * .07 : 0;
    if (s.block && !s.block.big) { var bk = s.pop || 1; cx.drawImage(sprite(blockName(s.block)), ox + c * cs + jx - cs * (bk - 1) / 2, oy + r * cs - cs * (bk - 1) / 2, cs * bk, cs * bk); }
    if (s.block && s.block.type === 'samovar') pips(X(c), oy + (r + 1) * cs - cs * .1, 4, s.block.fill || 0, '#FF9F3A');
    if (s.block && s.block.type === 'candle' && s.block.lit > 0) pips(X(c), oy + (r + 1) * cs - cs * .08, 4, s.block.lit, '#FFC53A');
    if (s.block && s.block.type === 'valve') pips(X(c), oy + (r + 1) * cs - cs * .08, 3, s.block.hp, '#3FD08A');
    if (s.veil) cx.drawImage(sprite('b_veil'), ox + c * cs + jx, oy + r * cs, cs, cs);
    if (s.cat) cx.drawImage(sprite('b_cat'), ox + c * cs + jx, oy + r * cs, cs, cs);
    if (s.glass) cx.drawImage(sprite('b_glass' + Math.min(3, s.glass)), ox + c * cs + jx, oy + r * cs, cs, cs);
    if (s.web) { var wk = s.web_k; blit(sprite('b_web'), X(c) + jx, Y(r), cs * 1.06 * wk, (1 - wk) * 5, Math.min(1, wk + .1)); }
    if (s.ivy) cx.drawImage(sprite('b_ivy'), ox + c * cs + jx - cs * .02, oy + r * cs - cs * .02, cs * 1.04, cs * 1.04);
  }
  drawWater();
  for (var id2 in bigs) drawBig(bigs[id2]);
  for (var i = 0; i < lifted.length; i++) drawPiece(lifted[i]);
  for (var f = 0; f < fx.length; f++) drawFx(fx[f]);
  for (var q = 0; q < parts.length; q++) {
    var o = parts[q], k = o.t / o.life;
    if (o.add) cx.globalCompositeOperation = 'lighter';
    blit(o.img, o.x, o.y, o.sz * (o.grow ? 1 + k : 1 - k * .4), o.rot, k > .6 ? (1 - k) / .4 : 1);
    if (o.add) cx.globalCompositeOperation = 'source-over';
  }
  if (boosterMode) { var pl = .45 + .25 * Math.sin(now * .006); cx.globalAlpha = pl; loopPath(cx, outlines(), cs * .1, cs * .22); cx.lineWidth = 3; cx.strokeStyle = '#FFF0BE'; cx.stroke(); cx.globalAlpha = 1; if (boosterFirst) ring(boosterFirst, 1); }
  if (guide) drawGuide();
}
function drawPiece(p) {
  var x = X(p.c), y = Y(p.r);
  if (hintCells && !busy) {
    for (var h = 0; h < 2; h++) if (hintCells[h][0] === p.r && hintCells[h][1] === p.c) {
      var o = hintCells[1 - h], u = (now % 1400) / 1400, k = u < .45 ? Math.sin(u / .45 * Math.PI) : 0;
      x += (o[1] - p.c) * cs * .13 * k; y += (o[0] - p.r) * cs * .13 * k;
      blit(G_GOLD, x, y, cs * 1.35, 0, .25 + .35 * k);
    }
  }
  var sel = selected && selected[0] === p.r && selected[1] === p.c;
  var scale = p.s * (sel ? 1.06 + .03 * Math.sin(now * .01) : 1);
  if (p.kind !== 'gem' && p.kind !== 'key') blit(G_GOLD, x, y, cs * 1.3 * p.s, 0, .34 * p.a);
  if (p.glow) { cx.globalCompositeOperation = 'lighter'; blit(G_WHITE, x, y, cs * 1.6, 0, p.glow); cx.globalCompositeOperation = 'source-over'; }
  blit(sprite(pieceName(p)), x, y + (1 - p.sy) * cs * .42, cs * scale, p.rot || 0, p.a, p.sx, p.sy);
  if (p.timer !== undefined && p.timer !== null) drawClock(p, x, y);
  if (p.glint) { cx.globalCompositeOperation = 'lighter'; var gk = Math.sin(p.glint * Math.PI); blit(STAR4, x - cs * .17, y - cs * .2, cs * .5 * gk, p.glint * 1.2, gk); cx.globalCompositeOperation = 'source-over'; }
}
function drawFloor() {
  var r, c, s;
  for (var mi in mosaics) { var m = mosaics[mi]; cx.globalAlpha = .92; cx.drawImage(bigSprite(mosaicName(m), m.w, m.h), ox + m.c * cs, oy + m.r * cs, m.w * cs, m.h * cs); cx.globalAlpha = 1; }
  for (r = 0; r < rows; r++) for (c = 0; c < cols; c++) {
    s = st[r][c]; if (!s) continue;
    if (s.portal) cx.drawImage(sprite(s.portal.end === 'a' ? 'b_portala' : 'b_portalb'), ox + c * cs, oy + r * cs, cs, cs);
    if (s.belt) {
      var off = beltShift * cs;
      cx.save(); cx.translate(X(c), Y(r)); cx.beginPath(); cx.rect(-cs / 2, -cs / 2, cs, cs); cx.clip(); cx.rotate(dirAngle(s.belt.dir));
      var im = sprite('b_belt'); cx.drawImage(im, -cs / 2, -cs / 2 - off, cs, cs); cx.drawImage(im, -cs / 2, cs / 2 - off - .5, cs, cs); cx.restore();
    }
    if (s.exit) cx.drawImage(sprite('b_exit'), ox + c * cs, oy + r * cs, cs, cs);
  }
  for (var id in turns) { var t = turns[id], w = t.c2 - t.c + 1, h = t.r2 - t.r + 1; var tx = ox + (t.c + w / 2) * cs, ty = oy + (t.r + h / 2) * cs; blit(bigSprite('b_turn', w, h), tx, ty, w * cs, t.a, 1); }
}
var beltShift = 0;
function mosaicName(m) { var n = m.w * m.h; return 'b_mosaic' + (n <= 4 ? 1 : n <= 6 ? 2 : 3); }
function pips(x, y, total, on, col) { for (var i = 0; i < total; i++) { disc(cx, x + (i - (total - 1) / 2) * cs * .17, y, cs * .065, i < on ? col : 'rgba(10,16,32,.85)'); cx.lineWidth = 1; cx.strokeStyle = '#EBCF8A'; cx.stroke(); } }
function drawWater() {
  if (waterShown <= 0.001) return;
  var top = oy + (rows - waterShown) * cs, off = (now * .012) % cs;
  cx.save(); cx.beginPath();
  for (var r = Math.floor(rows - waterShown); r < rows; r++) for (var c = 0; c < cols; c++) if (playable(r, c)) cx.rect(ox + c * cs, Math.max(top, oy + r * cs), cs, oy + (r + 1) * cs - Math.max(top, oy + r * cs));
  cx.clip(); cx.globalAlpha = .62; var im = sprite('b_water');
  for (var x = -1; x <= cols; x++) for (var y = Math.floor(rows - waterShown); y < rows; y++) cx.drawImage(im, ox + x * cs + off, oy + y * cs, cs + .5, cs + .5);
  cx.restore(); cx.fillStyle = 'rgba(210,244,255,.85)'; cx.fillRect(ox, top - 1, cols * cs, 2);
}
function colorBadge(x, y, color, size) { disc(cx, x, y, size * .62, 'rgba(10,18,36,.92)'); cx.lineWidth = 2; cx.strokeStyle = '#EBCF8A'; cx.stroke(); if (color >= 0) cx.drawImage(sprite('g' + color), x - size / 2, y - size / 2, size, size); }
function hpBar(x, y, w, f) {
  var bh = Math.max(5, cs * .15);
  rr(cx, x, y, w, bh, bh / 2); cx.fillStyle = 'rgba(10,16,32,.9)'; cx.fill(); cx.lineWidth = 1.2; cx.strokeStyle = '#EBCF8A'; cx.stroke();
  if (f > 0) { rr(cx, x + 1.5, y + 1.5, Math.max(bh - 3, (w - 3) * f), bh - 3, (bh - 3) / 2); cx.fillStyle = f > .66 ? '#3FD08A' : f > .33 ? '#FFC53A' : '#FF5A48'; cx.fill(); }
}
function drawClock(p, x, y) {
  var low = p.timer <= 3, k = 1 + (p.pulse || 0) * .16;
  if (low) { cx.globalAlpha = .55 + (p.pulse || 0) * .45; cx.beginPath(); cx.arc(x, y, cs * .48 * k, 0, TAU); cx.lineWidth = cs * .07; cx.strokeStyle = '#FF4A3D'; cx.stroke(); cx.globalAlpha = 1; }
  blit(sprite('b_clock'), x, y, cs * k, 0, p.a);
  var by = y + cs * .3, rad = cs * .19 * k;
  cx.globalAlpha = p.a; disc(cx, x, by, rad, low ? '#B3201C' : '#101A30'); cx.lineWidth = 1.2; cx.strokeStyle = '#EBCF8A'; cx.stroke();
  cx.fillStyle = '#FFF6DA'; cx.font = '800 ' + Math.round(cs * .26 * k) + 'px Nunito, sans-serif'; cx.textAlign = 'center'; cx.textBaseline = 'middle'; cx.fillText(p.timer, x, by + .5); cx.globalAlpha = 1;
}
function bigImage(b) {
  var k = b.hp / b.max;
  if (b.type === 'safe') return 'b_safe' + (k > .67 ? 3 : k > .34 ? 2 : 1);
  if (b.type === 'tower') return 'b_tower' + (k > 2 / 3 ? 3 : k > 1 / 3 ? 2 : 1);
  if (b.type === 'carpet') return 'b_carpetroll';
  if (b.type === 'chandelier') return 'b_chand' + (k > 2 / 3 ? 3 : k > 1 / 3 ? 2 : 1);
  return 'b_' + b.type;
}
function drawCarpet(b, x, y) {
  var n = b.upright ? b.h : b.w, body = sprite('b_carpetbody'), roll = sprite('b_carpetroll');
  for (var i = 0; i < n; i++) {
    cx.save(); cx.translate(x + (b.upright ? .5 : i + .5) * cs, y + (b.upright ? i + .5 : .5) * cs); if (b.upright) cx.rotate(Math.PI / 2);
    cx.drawImage(i === n - 1 ? roll : body, -cs / 2, -cs / 2, cs + .5, cs); cx.restore();
  }
}
var SLOTS = [[.29, .29], [.71, .29], [.29, .71], [.71, .71]];
function drawBig(b) {
  var w = b.w * cs, h = b.h * cs, x = ox + b.c * cs, y = oy + b.r * cs, jx = b.sh ? Math.sin(b.sh * 26) * b.sh * cs * .09 : 0;
  var im = bigSprite(bigImage(b), b.w, b.h);
  if (b.type === 'chandelier') {
    var ang = b.swing ? Math.sin(b.swing * 15) * b.swing * .11 : 0;
    var gl = cx.createRadialGradient(x + w / 2, y + h / 2, 0, x + w / 2, y + h / 2, w * .55); gl.addColorStop(0, 'rgba(255,214,130,.45)'); gl.addColorStop(1, 'rgba(255,214,130,0)'); cx.fillStyle = gl; cx.fillRect(x, y, w, h);
    cx.save(); cx.translate(x + w / 2 + jx, y); cx.rotate(ang); cx.drawImage(im, -w / 2, 0, w, h); cx.restore();
    hpBar(x + w * .1, y + h - cs * .2, w * .8, b.hp / b.max);
    return;
  }
  if (b.type === 'carpet') { drawCarpet(b, x + jx, y); return; }
  cx.drawImage(im, x + jx, y, w, h);
  if (b.type === 'piano') { colorBadge(x + w / 2 + jx, y + h * .3, b.color, cs * .68); pips(x + w / 2, y + h - cs * .12, b.max, b.max - b.hp, '#FFE9A0'); }
  if (b.type === 'tower') { colorBadge(x + w / 2 + jx, y + h * .46, b.color, cs * .9); hpBar(x + w * .08, y + h - cs * .2, w * .84, b.hp / b.max); }
  if (b.type === 'cabinet') {
    for (var i = 0; i < b.items.length && i < 4; i++) if (b.items[i] !== null) { var sz = cs * b.w * .36; cx.drawImage(sprite('b_cab' + b.items[i]), x + jx + SLOTS[i][0] * w - sz / 2, y + SLOTS[i][1] * h - sz / 2, sz, sz); }
  }
}
function ring(p, a) { cx.globalAlpha = a; cx.beginPath(); cx.arc(X(p[1]), Y(p[0]), cs * (.48 + .04 * Math.sin(now * .008)), 0, TAU); cx.lineWidth = 3; cx.strokeStyle = '#FFF0BE'; cx.stroke(); cx.globalAlpha = 1; }
function drawGuide() {
  var a = guide[0], b = guide[1], u = (now % 1500) / 1500, k = Math.min(1, Math.max(0, (u - .15) / .55));
  k = k * k * (3 - 2 * k);
  ring(a, 1); ring(b, .55);
  var x = X(a[1]) + (X(b[1]) - X(a[1])) * k, y = Y(a[0]) + (Y(b[0]) - Y(a[0])) * k, al = u > .85 ? (1 - u) / .15 : 1;
  cx.globalAlpha = al;
  cx.save(); cx.translate(x + cs * .06, y + cs * .08); cx.rotate(-.6);
  /* zarif işaretçi */
  cx.beginPath(); cx.moveTo(0, 0); cx.lineTo(cs * .24, cs * .62); cx.lineTo(0, cs * .5); cx.lineTo(-cs * .24, cs * .62); cx.closePath();
  cx.fillStyle = '#F4EBDC'; cx.fill(); cx.lineWidth = 2; cx.strokeStyle = '#8A6526'; cx.stroke(); cx.restore();
  cx.globalAlpha = 1;
}
function drawFx(f) {
  if (f.t < 0) return;
  var k = f.t / f.d;
  if (f.k === 'ghost') { /* dağılan küme ya da yırtılan ağ */
    var g = 1 + f.grow * k; cx.globalAlpha = 1 - k;
    if (f.tear) { for (var q = 0; q < 2; q++) { var sg = q ? 1 : -1; cx.save(); cx.translate(f.x + sg * cs * .45 * k, f.y + cs * .25 * k * k); cx.rotate(sg * .5 * k); cx.drawImage(f.img, q * f.img.width / 2, 0, f.img.width / 2, f.img.height, q ? 0 : -f.w / 2, -f.h / 2, f.w / 2, f.h); cx.restore(); } }
    else cx.drawImage(f.img, f.x - f.w * g / 2, f.y - f.h * g / 2 - cs * f.rise * k, f.w * g, f.h * g);
    cx.globalAlpha = 1; return;
  }
  if (f.k === 'drop') { var e = k * k; if (f.flat) e = k; blit(f.img, f.x + (f.x2 - f.x) * k, f.y + (f.y2 - f.y) * e - Math.sin(k * Math.PI) * cs * .8, f.flat ? cs : cs * (1.25 - .25 * k), f.flat ? 0 : (1 - k) * 2, 1); return; }
  cx.globalCompositeOperation = 'lighter';
  if (f.k === 'glow') blit(f.img, f.x, f.y, f.r0 + (f.r1 - f.r0) * Math.sqrt(k), 0, 1 - k);
  else if (f.k === 'sweep') {
    var e = Math.min(1, k * 1.45), hx = f.x + f.dx * f.len * e, hy = f.y + f.dy * f.len * e, L = Math.min(cs * 3.4, f.len * e + cs * .5);
    cx.globalAlpha = k > .7 ? (1 - k) / .3 : 1;
    cx.save(); cx.translate(hx, hy); cx.rotate(Math.atan2(f.dy, f.dx)); cx.drawImage(TRAIL, -L, -cs * .34, L + cs * .2, cs * .68); cx.restore();
    blit(G_GOLD, hx, hy, cs * 1.3, 0, cx.globalAlpha);
  } else if (f.k === 'shock') {
    var rad = f.r * (1 - Math.pow(1 - k, 3));
    cx.globalAlpha = 1 - k; cx.beginPath(); cx.arc(f.x, f.y, rad, 0, TAU); cx.lineWidth = cs * .34 * (1 - k) + 1; cx.strokeStyle = '#FFDC8C'; cx.stroke();
    cx.beginPath(); cx.arc(f.x, f.y, rad * .82, 0, TAU); cx.lineWidth = 2; cx.strokeStyle = '#FFF6DA'; cx.stroke();
    blit(G_GOLD, f.x, f.y, rad * 1.7, 0, (1 - k) * .8);
  } else if (f.k === 'ray') {
    var h = Math.min(1, k * 2.2), x2 = f.x + (f.x2 - f.x) * h, y2 = f.y + (f.y2 - f.y) * h, mx = (f.x + x2) / 2 + f.bend * (y2 - f.y) * .18, my = (f.y + y2) / 2 - f.bend * (x2 - f.x) * .18;
    cx.globalAlpha = k > .75 ? (1 - k) / .25 : 1; cx.lineCap = 'round';
    cx.beginPath(); cx.moveTo(f.x, f.y); cx.quadraticCurveTo(mx, my, x2, y2); cx.lineWidth = cs * .15; cx.strokeStyle = 'rgba(201,162,75,.45)'; cx.stroke(); cx.lineWidth = 2; cx.strokeStyle = '#FFF4CF'; cx.stroke();
    blit(G_GOLD, x2, y2, cs * .8, 0, cx.globalAlpha);
  }
  cx.globalAlpha = 1; cx.globalCompositeOperation = 'source-over';
}

/* ---------------- Adım oynatma ---------------- */
var outQuad = function (k) { return 1 - (1 - k) * (1 - k); };
var inOut = function (k) { return k < .5 ? 2 * k * k : 1 - Math.pow(-2 * k + 2, 2) / 2; };
function spriteAt(r, c) { for (var id in sprites) { var p = sprites[id]; if (!p.gone && Math.round(p.r) === r && Math.round(p.c) === c) return p; } return null; }
function moveTo(p, r, c, dur, delay, ease, done) {
  var r0, c0, first = true;
  tw(dur, delay, function (k) { if (first) { r0 = p.r; c0 = p.c; first = false; } var e = (ease || inOut)(k); p.r = r0 + (r - r0) * e; p.c = c0 + (c - c0) * e; }, done);
}
function squash(p, amt) { tw(190, 0, function (k) { var v = Math.sin(k * Math.PI * 2) * (1 - k) * amt; p.sy = 1 - v; p.sx = 1 + v * .7; }, function () { p.sx = p.sy = 1; }); }
function fallDur(d) { var g = 42, v = 15, dc = v * v / (2 * g); return 1000 * (d <= dc ? Math.sqrt(2 * d / g) : v / g + (d - dc) / v); }
function fallDist(t, d) { var g = 42, v = 15, tv = v / g; t /= 1000; return Math.min(d, t < tv ? .5 * g * t * t : .5 * g * tv * tv + v * (t - tv)); }
function fall(p, path, delay) {
  var pts = path.slice(), len = [0], i;
  if (!pts.length) return 0;
  var head = pts[0]; if (Math.abs(head[0] - p.r) > .01 || Math.abs(head[1] - p.c) > .01) pts.unshift([p.r, p.c]);
  for (i = 1; i < pts.length; i++) len.push(len[i - 1] + Math.max(Math.abs(pts[i][0] - pts[i - 1][0]), Math.abs(pts[i][1] - pts[i - 1][1])));
  var D = len[len.length - 1]; if (!D) return 0;
  var dur = Math.max(90, fallDur(D)), seg = 1, warp = warps[p.id];
  tw(dur, delay, function (k) {
    var s = k >= 1 ? D : fallDist(k * dur, D);
    while (seg < pts.length - 1 && len[seg] < s) seg++;
    var a = pts[seg - 1], b = pts[seg], f = (len[seg] - len[seg - 1]) ? Math.min(1, Math.max(0, (s - len[seg - 1]) / (len[seg] - len[seg - 1]))) : 1;
    var jump = warp && a[0] === warp.from[0] && a[1] === warp.from[1] && b[0] === warp.to[0] && b[1] === warp.to[1];
    if (jump) { var q = f < .5 ? a : b; p.r = q[0]; p.c = q[1]; p.s = Math.abs(f - .5) * 2; }
    else { p.r = a[0] + (b[0] - a[0]) * f; p.c = a[1] + (b[1] - a[1]) * f; p.s = 1; }
    p.a = p.r < -.4 ? 0 : Math.min(1, (p.r + .4) / .5);
  }, function () { var e = pts[pts.length - 1]; p.r = e[0]; p.c = e[1]; p.a = 1; p.s = 1; delete warps[p.id]; squash(p, Math.min(.16, .07 + D * .015)); });
  return (delay || 0) + dur;
}
function ghost(img, x, y, w, h, o) { o = o || {}; fx.push({ k: 'ghost', img: img, x: x, y: y, w: w, h: h, grow: o.grow === undefined ? .35 : o.grow, rise: o.rise || 0, tear: o.tear, t: 0, d: o.d || 420 }); }
function shake(o, dur) { tw(dur || 260, 0, function (k) { o.sh = 1 - k; }, function () { o.sh = 0; }); }
function sway(b, amp) { tw(1100, 0, function (k) { b.swing = (1 - k) * amp; }, function () { b.swing = 0; }); }
function crystals(b, n) { for (var i = 0; i < n; i++) part({ x: ox + (b.c + Math.random() * b.w) * cs, y: oy + (b.r + .2 + Math.random() * b.h * .5) * cs, vx: (Math.random() - .5) * cs * 2, vy: -Math.random() * cs * 2, img: shardImg.crystal, sz: cs * (.18 + Math.random() * .2), life: .7 + Math.random() * .4 }); }
function bigHit(e) {
  var b = bigs[e.id]; if (!b) return;
  var before = bigImage(b), x = ox + (b.c + b.w / 2) * cs, y = oy + (b.r + b.h / 2) * cs, at = e.at || [b.r, b.c];
  b.hp = e.hp;
  if (b.type === 'cabinet') {
    var i = e.slot !== undefined ? e.slot : b.items.indexOf(e.color === undefined ? null : e.color);
    if (i < 0) for (i = 0; i < b.items.length && b.items[i] === null; i++);
    var col = b.items[i]; b.items[i] = null;
    if (col !== null && col !== undefined) {
      var sx = ox + (b.c + SLOTS[i % 4][0] * b.w) * cs, sy = oy + (b.r + SLOTS[i % 4][1] * b.h) * cs, box = cv.getBoundingClientRect();
      flySrc = { url: Art.url('b_cab' + col), client: [box.left + sx, box.top + sy] };
      flash(sx, sy, glows[col] || G_GOLD, cs * .6, cs * 1.8, 300); sparks(sx, sy, 6);
    }
    shake(b); Sfx.play('cabinet');
  } else if (b.type === 'chandelier') {
    shake(b); sway(b, 1); crystals(b, 9); flash(x, y, G_WHITE, cs * 1.5, cs * 3.6, 300); Sfx.play('crystal');
    if (bigImage(b) !== before) { crystals(b, 26); fx.push({ k: 'shock', x: x, y: y, r: cs * 4, t: 0, d: 520 }); shakeAmp = Math.min(9, cs * .18); Sfx.play('bossPhase'); if (hooks.banner) hooks.banner(b.hp * 3 > b.max ? 'Avize sallanıyor' : 'Son zincir kaldı'); }
  } else if (b.type === 'piano') {
    shake(b); sparks(x, y - cs * .4, 10, 4); flash(x, y, glows[b.color] || G_GOLD, cs, cs * 3, 360); Sfx.play('note' + ((b.max - b.hp - 1) % 6));
  } else {
    shake(b); burst(X(at[1]), Y(at[0]), shardImg.iron, 5, .24, 3.4, .5); sparks(X(at[1]), Y(at[0]), 5); Sfx.play('metal');
    if (bigImage(b) !== before) { flash(x, y, G_GOLD, cs, cs * 3, 320); Sfx.play('metalBreak'); }
  }
}
function bigGone(e) {
  var b = bigs[e.id]; if (!b) return;
  var x = ox + (b.c + b.w / 2) * cs, y = oy + (b.r + b.h / 2) * cs;
  delete bigs[e.id];
  for (var r = b.r; r < b.r + b.h; r++) for (var c = b.c; c < b.c + b.w; c++) if (st[r][c]) st[r][c].block = null;
  ghost(bigSprite(bigImage(b), b.w, b.h), x, y, b.w * cs, b.h * cs, { grow: .3, d: 520 });
  flash(x, y, G_GOLD, cs * 2, cs * b.w * 2.4, 520); sparks(x, y, 22, 6); fx.push({ k: 'shock', x: x, y: y, r: cs * b.w, t: 0, d: 480 }); shakeAmp = cs * .12;
  if (b.type === 'safe') { burst(x, y, shardImg.iron, 14, .34, 5, .7); burst(x, y, shardImg.gold, 16, .26, 6, .7); Sfx.play('safeOpen'); }
  else if (b.type === 'chandelier') { crystals(b, 60); burst(x, y, shardImg.gold, 20, .34, 6, .8); Sfx.play('crystalFall'); shakeAmp = cs * .25; }
  else if (b.type === 'piano') { sparks(x, y, 30, 6); Sfx.play('pianoDone'); }
  else if (b.type === 'tower') { burst(x, y, shardImg.stone, 30, .34, 7, .8); burst(x, y, shardImg.gold, 24, .3, 7, .9); Sfx.play('bell'); shakeAmp = cs * .25; }
  else { burst(x, y, shardImg.wood, 10, .3, 4, .6); burst(x, y, shardImg.glass, 12, .28, 5, .6); Sfx.play('glassBreak'); }
}
/* Avizenin bıraktığı engel: tahtadaki son halden okunur */
function bossDrop(e) {
  var list = !e.at ? [] : typeof e.at[0] === 'number' ? [e.at] : e.at, b = null;
  for (var id in bigs) if (bigs[id].type === 'chandelier') b = bigs[id];
  if (b) { sway(b, .8); }
  Sfx.play('bossDrop');
  list.forEach(function (at, i) {
    var cell = game.cells[at[0]][at[1]], s = st[at[0]][at[1]];
    var what = e.what || e.drop || (cell.web ? 'web' : cell.glass ? 'glass' : cell.block ? 'crate' : null);
    if (!what) return;
    var img = sprite({ web: 'b_web', glass: 'b_glass1', veil: 'b_veil', clock: 'b_clock' }[what] || 'b_crate1');
    var apply = function () {
      if (what === 'web') { s.web = 1; s.web_k = 1; }
      else if (what === 'glass') s.glass = e.hp || 1;
      else if (what === 'veil') s.veil = 1;
      else if (what === 'clock') { var cp = spriteAt(at[0], at[1]); if (cp) { cp.timer = e.timer || (cell.piece && cell.piece.timer); pulse(cp); } }
      else { s.block = { type: 'crate', hp: 1 }; var q = spriteAt(at[0], at[1]); if (q && !cell.piece) delete sprites[q.id]; }
      flash(X(at[1]), Y(at[0]), G_WHITE, cs * .5, cs * 1.8, 260); sparks(X(at[1]), Y(at[0]), 4);
    };
    var from = b ? [ox + (b.c + b.w / 2) * cs, oy + (b.r + b.h / 2) * cs] : [X(at[1]), oy - cs];
    after(i * 60, function () { fx.push({ k: 'drop', img: img, x: from[0], y: from[1], x2: X(at[1]), y2: Y(at[0]), t: 0, d: 340 }); });
    after(i * 60 + 340, apply);
  });
}
function slide(p, path, delay, turn) {
  var a = path[0], b = path[path.length - 1], dur = 330;
  var wrap = Math.max(Math.abs(b[0] - a[0]), Math.abs(b[1] - a[1])) > 1.5;
  var t = turn && turns[turn], mid = t ? [(t.r + t.r2) / 2, (t.c + t.c2) / 2] : null;
  tw(dur, delay, function (k) {
    var u = inOut(k);
    if (wrap) { var q = u < .5 ? a : b; p.r = q[0]; p.c = q[1]; p.s = Math.abs(u - .5) * 2; }
    else if (mid && st[a[0]][a[1]].turn !== undefined && path.length === 2) {
      var a0 = Math.atan2(a[0] - mid[0], a[1] - mid[1]), a1 = Math.atan2(b[0] - mid[0], b[1] - mid[1]), d = a1 - a0; if (d < 0) d += TAU;
      var rad = Math.hypot(a[0] - mid[0], a[1] - mid[1]), an = a0 + d * u; p.r = mid[0] + Math.sin(an) * rad; p.c = mid[1] + Math.cos(an) * rad;
    } else {
      var n = path.length - 1, f = u * n, j = Math.min(n - 1, f | 0); f -= j; p.r = path[j][0] + (path[j + 1][0] - path[j][0]) * f; p.c = path[j][1] + (path[j + 1][1] - path[j][1]) * f;
    }
  }, function () { p.r = b[0]; p.c = b[1]; p.s = 1; });
  return (delay || 0) + dur;
}
/* Gizemli eşya: taşın altında saklı, iki temizlemede çıkar; motora dokunmaz */
var relic = null;
function pickRelicCell() {
  var ok = [];
  for (var r = 0; r < rows; r++) for (var c = 0; c < cols; c++) {
    var g = game.cells[r][c]; if (!g || !g.piece || g.piece.kind !== 'gem') continue;
    if (g.block || g.web || g.glass || g.veil || g.cat || g.ivy || g.dust || g.belt || g.portal || g.exit || (g.turn !== undefined && g.turn !== null)) continue;
    if ((game.mosaics || []).some(function (m) { return r >= m.r && r < m.r + m.h && c >= m.c && c < m.c + m.w; })) continue;
    if (c > 0 && c < cols - 1 && r > 0) ok.push([r, c]);
  }
  return ok.length ? ok[Math.random() * ok.length | 0] : null;
}
function drawRelic() {
  if (!relic) return;
  var x = X(relic.c), y = Y(relic.r), h = cs * .47, k = relic.k || 0;
  cx.save(); rr(cx, x - h, y - h, h * 2, h * 2, cs * .16); cx.fillStyle = relic.hp > 1 ? '#5A3C1E' : '#8A6526'; cx.fill();
  cx.lineWidth = Math.max(2, cs * .07); cx.strokeStyle = '#FFE08A'; cx.stroke(); cx.restore();
  cx.globalCompositeOperation = 'lighter'; blit(G_GOLD, x, y, cs * (1.7 + .5 * k), 0, (relic.hp > 1 ? .55 : .8) + .2 * k); cx.globalCompositeOperation = 'source-over';
  if (relic.img && relic.img.width) cx.drawImage(relic.img, x - cs * .42, y - cs * .42, cs * .84, cs * .84);
}
function relicHit(r, c, delay) {
  if (!relic || relic.r !== r || relic.c !== c || relic.hp < 1 || relic.turn === hitTurn) return;
  relic.turn = hitTurn; relic.hp--;
  var o = relic;
  after(delay + 60, function () {
    var x = X(c), y = Y(r); dust(x, y, 3); sparks(x, y, 10, 4); flash(x, y, G_GOLD, cs, cs * 2.4, 380);
    if (o.hp > 0) { Sfx.play('woodBreak'); return; }
    if (relic === o) relic = null;
    fx.push({ k: 'shock', x: x, y: y, r: cs * 2.2, t: 0, d: 480 }); Sfx.play('star'); if (hooks.relic) hooks.relic(clientOf([r, c]));
  });
}
var hitTurn = 0;
function popPiece(p, delay, noBurst) {
  if (!p || p.gone) return;
  p.gone = true; relicHit(Math.round(p.r), Math.round(p.c), delay);
  tw(95, delay, function (k) { p.s = 1 + .24 * outQuad(k); p.glow = k * .9; }, function () {
    delete sprites[p.id];
    if (noBurst) return;
    var x = X(p.c), y = Y(p.r), col = p.kind === 'gem' ? p.color : 3;
    if (p.timer !== undefined && p.timer !== null) Sfx.play('coin');
    flash(x, y, glows[col] || G_GOLD, cs * .7, cs * 1.8, 260);
    burst(x, y, shardImg[col] || shardImg.gold, 5, .24, 3.6, .48);
    sparks(x, y, 2, 3);
  });
}
function blockFx(type, at, color) {
  var x = X(at[1]), y = Y(at[0]);
  if (type === 'crate') { burst(x, y, shardImg.wood, 6, .34, 3.6, .6); dust(x, y, 2); }
  else if (type === 'vase') { burst(x, y, shardImg.porc, 7, .26, 4, .55); sparks(x, y, 2); }
  else if (type === 'drawer') { burst(x, y, shardImg.wood, 5, .3, 3.4, .55); burst(x, y, shardImg[color || 0], 3, .22, 3, .5); }
  else { burst(x, y, shardImg.stone, 5, .26); }
}
var praiseDepth = 0;
function playEvent(e, stepSpecial) {
  var t = e.t || 0, p, s;
  collect(e);
  switch (e.ev) {
    case 'swap': {
      var a = spriteAt(e.a[0], e.a[1]), b = spriteAt(e.b[0], e.b[1]);
      Sfx.play('swap');
      var go = function (q, to, from) {
        if (!q) return;
        q.lift = q === a ? 1 : 0;
        moveTo(q, to[0], to[1], 160, t, inOut, function () { if (e.back) { Sfx.play('bad'); moveTo(q, from[0], from[1], 170, 20, inOut, function () { q.lift = 0; }); } else q.lift = 0; });
      };
      go(a, e.b, e.a); go(b, e.a, e.b);
      return t + (e.back ? 360 : 165);
    }
    case 'clear':
      if (stepSpecial.born[e.id] !== undefined) t = Math.max(t, stepSpecial.born[e.id] + 280);
      p = sprites[e.id];
      if (p && !stepSpecial[e.id]) { popPiece(p, t); Sfx.gem(t); }
      return t + 130;
    case 'spawnSpecial': {
      var x = e.at[1], y = e.at[0];
      (e.from || []).forEach(function (id) {
        var q = sprites[id]; if (!q) return; q.gone = true; relicHit(Math.round(q.r), Math.round(q.c), t);
        moveTo(q, y, x, 150, t, function (k) { return k * k; }, function () { if (sprites[id] === q) delete sprites[id]; });
        tw(150, t, function (k) { q.glow = k * .7; q.s = 1 - .2 * k; });
      });
      var q = { id: e.id, kind: e.kind, color: -1, r: y, c: x, s: .3, sx: 1, sy: 1, a: 0, lift: 0 };
      sprites[e.id] = q;
      after(t + 150, function () {
        q.a = 1; Sfx.play('special');
        flash(X(x), Y(y), G_GOLD, cs, cs * 2.6, 340); sparks(X(x), Y(y), 9, 4);
        tw(240, 0, function (k) { var u = k - 1; q.s = 1 + 2.7 * u * u * u + 1.7 * u * u; q.glow = (1 - k) * .8; }, function () { q.s = 1; q.glow = 0; });
      });
      return t + 320;
    }
    case 'fire': {
      after(t, function () { fireFx(e); });
      return t + (e.kind === 'orb' || e.kind === 'orbCombo' ? 420 : e.kind === 'prop' ? 90 : 230);
    }
    case 'fly': {
      var from = e.at, to = e.to, dur = 360;
      after(t, function () {
        var img = sprite('sp_prop'), carry = e.carry ? sprite('sp_' + String(e.carry).toLowerCase()) : null;
        var o = { k: 'fly', x: X(from[1]), y: Y(from[0]) };
        Sfx.play('prop');
        flyers.push(o);
        tw(dur, 0, function (k) {
          var u = inOut(k), x0 = X(from[1]), y0 = Y(from[0]), x1 = X(to[1]), y1 = Y(to[0]);
          o.x = x0 + (x1 - x0) * u; o.y = y0 + (y1 - y0) * u - Math.sin(u * Math.PI) * cs * 1.7;
          o.rot = k * 22; o.s = 1 + Math.sin(u * Math.PI) * .45; o.img = img; o.carry = carry;
          if (Math.random() < .5) part({ x: o.x, y: o.y, vx: 0, vy: 0, g: cs * 2, img: STAR4, sz: cs * .3, life: .3, add: 1 });
        }, function () { flyers.splice(flyers.indexOf(o), 1); flash(o.x, o.y, G_GOLD, cs, cs * 2, 250); sparks(o.x, o.y, 6); });
      });
      return t + dur;
    }
    case 'blockHit':
      after(t, function () {
        s = st[e.at[0]][e.at[1]]; if (!s.block) return; s.block.hp = e.hp;
        blockFx(e.type, e.at, e.color === undefined ? s.block.color : e.color); Sfx.play(e.type === 'vase' ? 'porcelain' : e.type === 'oyster' ? 'oyster' : 'wood');
        tw(230, 0, function (k) { s.sh = 1 - k; });
      });
      return t + 120;
    case 'blockGone':
      after(t, function () {
        s = st[e.at[0]][e.at[1]]; var col = s.block && s.block.color; s.block = null;
        if (e.type === 'oyster') { var ox0 = X(e.at[1]), oy0 = Y(e.at[0]); ghost(sprite('b_oystero'), ox0, oy0, cs, cs, { grow: .5 }); ghost(sprite('g5'), ox0, oy0, cs * .7, cs * .7, { grow: .4, rise: 1.3, d: 620 }); flash(ox0, oy0, G_WHITE, cs, cs * 2.6, 380); sparks(ox0, oy0, 12, 4); Sfx.play('pearl'); return; }
        blockFx(e.type, e.at, col); blockFx(e.type, e.at, col); dust(X(e.at[1]), Y(e.at[0]), 3); Sfx.play(e.type === 'vase' ? 'porcelainBreak' : 'woodBreak');
      });
      return t + 140;
    case 'ivyGone':
      after(t, function () { st[e.at[0]][e.at[1]].ivy = 0; burst(X(e.at[1]), Y(e.at[0]), shardImg.leaf, 9, .28, 3.4, .6); Sfx.play('leaf'); });
      return t + 120;
    case 'dustHit':
      after(t, function () { st[e.at[0]][e.at[1]].dust = e.hp; dust(X(e.at[1]), Y(e.at[0]), 4); Sfx.play('dust'); });
      return t + 100;
    case 'move':
      p = sprites[e.id]; if (!p) return t;
      return fall(p, e.path, t);
    case 'new':
      p = { id: e.id, kind: e.kind, color: e.color, timer: e.timer, r: e.fromRow, c: e.path ? e.path[0][1] : e.at[1], s: 1, sx: 1, sy: 1, a: 0, lift: 0 };
      sprites[e.id] = p;
      return p;
    case 'morph':
      after(t, function () {
        var q = sprites[e.id]; if (!q) return; q.kind = e.kind; if (e.kind !== 'gem') q.color = -1;
        flash(X(q.c), Y(q.r), G_GOLD, cs * .6, cs * 2, 300); sparks(X(q.c), Y(q.r), 5); Sfx.play('special');
        tw(200, 0, function (k) { q.s = 1 + Math.sin(k * Math.PI) * .25; });
      });
      return t + 230;
    case 'goal':
      after(t, function () {
        var gl = game.goals[e.index], f = gl && gl.type === 'cabinet' ? flySrc : null; if (f) flySrc = null;
        if (hooks.goal) hooks.goal(e.index, e.left, f ? f.client : e.at ? clientOf(e.at) : null, f && f.url);
      });
      return t;
    case 'candle':
      after(t, function () {
        s = st[e.at[0]][e.at[1]]; if (!s.block) return; var was = s.block.lit > 0; s.block.lit = e.lit;
        if (!was && e.lit > 0) { flash(X(e.at[1]), Y(e.at[0]) - cs * .2, G_GOLD, cs * .5, cs * 2.2, 420); sparks(X(e.at[1]), Y(e.at[0]) - cs * .25, 6, 2); Sfx.play('candle'); }
        else if (was && !(e.lit > 0)) { dust(X(e.at[1]), Y(e.at[0]) - cs * .2, 2); Sfx.play('dust'); }
      });
      return t + 90;
    case 'veilGone':
      after(t, function () { s = st[e.at[0]][e.at[1]]; s.veil = 0; var x = X(e.at[1]), y = Y(e.at[0]); ghost(sprite('b_veil'), x, y, cs, cs, { grow: .2, rise: .8, d: 420 }); sparks(x, y, 4); Sfx.play('web'); });
      return t + 130;
    case 'flood':
      after(t, function () { var from = waterShown; water = e.rows; Sfx.play('water'); tw(520, 0, function (k) { waterShown = from + (e.rows - from) * inOut(k); }, function () { waterShown = water; }); });
      return t + 420;
    case 'valveHit':
      after(t, function () { s = st[e.at[0]][e.at[1]]; if (!s.block) return; s.block.hp = e.hp; shake(s); sparks(X(e.at[1]), Y(e.at[0]), 5); Sfx.play('metal'); });
      return t + 120;
    case 'valveGone':
      after(t, function () { s = st[e.at[0]][e.at[1]]; s.block = null; ghost(sprite('b_valve'), X(e.at[1]), Y(e.at[0]), cs, cs, { grow: .5 }); sparks(X(e.at[1]), Y(e.at[0]), 10, 4); Sfx.play('metalBreak'); });
      return t + 140;
    case 'pianoNext':
      after(t, function () { var b = bigs[e.id]; if (b) b.color = e.color; });
      return t + 100;
    case 'towerColor':
      after(t, function () { var b = bigs[e.id]; if (!b) return; b.color = e.color; flash(ox + (b.c + b.w / 2) * cs, oy + (b.r + b.h * .46) * cs, glows[e.color] || G_GOLD, cs, cs * 3, 420); Sfx.play('clock'); });
      return t + 200;
    case 'samovar':
      after(t, function () {
        s = st[e.at[0]][e.at[1]]; if (!s.block) return; s.block.fill = e.fill; shake(s); var x = X(e.at[1]), y = Y(e.at[0]);
        dust(x, y - cs * .3, 3);
        if (e.spawn && e.spawn.length) { flash(x, y, G_GOLD, cs, cs * 3, 420); e.spawn.forEach(function (q) { fx.push({ k: 'ray', x: x, y: y, x2: X(q.at[1]), y2: Y(q.at[0]), bend: 1, t: 0, d: 430 }); }); Sfx.play('samovar'); } else Sfx.play('metal');
      });
      return t + (e.spawn && e.spawn.length ? 300 : 110);
    case 'carpet':
      after(t, function () {
        var b = bigs[e.id]; if (!b) return; var keep = {}, rm = [];
        e.cells.forEach(function (q) { keep[q[0] + ',' + q[1]] = 1; });
        for (var r = b.r; r < b.r + b.h; r++) for (var c = b.c; c < b.c + b.w; c++) if (!keep[r + ',' + c]) { if (st[r][c]) st[r][c].block = null; rm.push([r, c]); }
        rm.forEach(function (q) { dust(X(q[1]), Y(q[0]), 3); sparks(X(q[1]), Y(q[0]), 3); }); Sfx.play('leaf');
        b.hp = e.cells.length;
        if (!e.cells.length) delete bigs[e.id]; else if (b.upright) b.h = e.cells.length; else b.w = e.cells.length;
      });
      return t + 160;
    case 'mosaicFound':
      after(t, function () {
        var m = mosaics[e.id]; if (!m) return; delete mosaics[e.id]; var x = ox + (m.c + m.w / 2) * cs, y = oy + (m.r + m.h / 2) * cs;
        ghost(bigSprite(mosaicName(m), m.w, m.h), x, y, m.w * cs, m.h * cs, { grow: .18, d: 760 }); flash(x, y, G_GOLD, cs * 2, cs * 5, 600); sparks(x, y, 20, 6); Sfx.play('pearl');
      });
      return t + 420;
    case 'cat':
      after(t, function () {
        var a = e.from, b = e.to;
        if (a[0] === b[0] && a[1] === b[1]) { s = st[a[0]][a[1]]; shake(s); sparks(X(a[1]), Y(a[0]), 4); Sfx.play('meow'); if (e.hp <= 0) { s.cat = 0; ghost(sprite('b_cat'), X(a[1]), Y(a[0]), cs, cs, { grow: .1, rise: 1.4, d: 480 }); } }
        else { st[a[0]][a[1]].cat = 0; fx.push({ k: 'drop', img: sprite('b_cat'), x: X(a[1]), y: Y(a[0]), x2: X(b[1]), y2: Y(b[0]), t: 0, d: 320, flat: 1 }); }
      });
      if (e.from[0] !== e.to[0] || e.from[1] !== e.to[1]) after(t + 320, function () { st[e.to[0]][e.to[1]].cat = e.id; });
      return t + 400;
    case 'bigHit': after(t, function () { bigHit(e); }); return t + 200;
    case 'bigGone': after(t, function () { bigGone(e); }); return t + 460;
    case 'webNew':
      after(t, function () { s = st[e.at[0]][e.at[1]]; s.web = 1; s.web_k = 0; Sfx.play('web'); tw(380, 0, function (k) { s.web_k = outQuad(k); }); });
      return t + 380;
    case 'webGone':
      after(t, function () { s = st[e.at[0]][e.at[1]]; s.web = 0; var x = X(e.at[1]), y = Y(e.at[0]); ghost(sprite('b_web'), x, y, cs, cs, { tear: 1 }); burst(x, y, shardImg.silk, 7, .24, 3, .5); Sfx.play('webTear'); });
      return t + 130;
    case 'glassHit':
      after(t, function () { s = st[e.at[0]][e.at[1]]; s.glass = e.hp; shake(s, 230); burst(X(e.at[1]), Y(e.at[0]), shardImg.glass, 4, .2, 2.6, .4); Sfx.play('glass'); });
      return t + 130;
    case 'glassGone':
      after(t, function () { s = st[e.at[0]][e.at[1]]; s.glass = 0; var x = X(e.at[1]), y = Y(e.at[0]); ghost(sprite('b_glass1'), x, y, cs, cs, { grow: .5, d: 300 }); burst(x, y, shardImg.glass, 10, .28, 4.4, .55); sparks(x, y, 4); Sfx.play('glassBreak'); });
      return t + 140;
    case 'keyOut':
      after(t, function () {
        var q = sprites[e.id]; if (!q) return; q.gone = true; var x = X(e.at[1]), y = Y(e.at[0]);
        flash(x, y + cs * .35, G_GOLD, cs * .8, cs * 2.8, 520); Sfx.play('keyOut');
        var r0 = q.r;
        tw(420, 0, function (k) { q.r = r0 + k * k * .75; q.s = 1 - .45 * k; q.a = k < .6 ? 1 : (1 - k) / .4; q.glow = Math.sin(k * Math.PI); }, function () { delete sprites[e.id]; sparks(x, y + cs * .5, 10, 4); });
      });
      return t + 540;
    case 'rotate':
      after(t, function () {
        var tb = turns[st[e.at[0]][e.at[1]].turn]; Sfx.play('rotate'); if (!tb) return;
        var a0 = tb.a; tw(330, 0, function (k) { tb.a = a0 + inOut(k) * Math.PI / 2; });
      });
      return t + 340;
    case 'belt':
      after(t, function () { Sfx.play('belt'); tw(330, 0, function (k) { beltShift = k < 1 ? inOut(k) : 0; }); });
      return t + 340;
    case 'tick':
      after(t, function () {
        var q = sprites[e.id]; if (!q) return; q.timer = e.left;
        if (e.left <= 3) { Sfx.play('clock'); pulse(q); }
      });
      return t + 90;
    case 'clockRing':
      after(t, function () {
        var q = sprites[e.id], x = X(e.at[1]), y = Y(e.at[0]); Sfx.play('alarm'); Sfx.vibrate(60);
        if (q) { if (e.left !== undefined) q.timer = e.left; pulse(q); }
        flash(x, y, glows[0], cs, cs * 3, 500); fx.push({ k: 'shock', x: x, y: y, r: cs * 2, t: 0, d: 450 }); if (hooks.banner) hooks.banner('Saat çaldı: 3 hamle gitti');
      });
      return t + 450;
    case 'oyster':
      after(t, function () {
        s = st[e.at[0]][e.at[1]]; if (!s.block) return; var flipped = false;
        tw(240, 0, function (k) { if (k >= .5 && !flipped) { flipped = true; s.block.open = e.open; if (e.open) sparks(X(e.at[1]), Y(e.at[0]), 3, 2); } s.pop = 1 - Math.sin(k * Math.PI) * .18; }, function () { if (s.block) s.block.open = e.open; s.pop = 1; });
        Sfx.play('oyster');
      });
      return t + 250;
    case 'boss': after(t, function () { bossDrop(e); }); return t + 540 + (e.at ? e.at.length : 1) * 60;
    case 'moves': after(t, function () { if (hooks.moves) hooks.moves(e.left); }); return t;
    case 'coins': after(t, function () { if (hooks.coins) hooks.coins(e.add, e.at ? clientOf(e.at) : null); Sfx.play('coin'); }); return t;
    case 'shuffle': {
      Sfx.play('shuffle');
      Object.keys(e.map).forEach(function (id) {
        var q = sprites[id]; if (!q) return; var to = e.map[id];
        moveTo(q, to[0], to[1], 480, t + Math.random() * 60);
        tw(540, t, function (k) { q.s = 1 - Math.sin(k * Math.PI) * .25; }, function () { q.s = 1; });
      });
      if (hooks.banner) hooks.banner('Taşlar karıştırılıyor');
      return t + 580;
    }
    default: return t;
  }
}
function fireFx(e) {
  var x = X(e.at[1]), y = Y(e.at[0]), kind = e.kind;
  function sweep(r, c, h) {
    var sx = X(c), sy = Y(r);
    var lens = h ? [-(sx - ox), ox + cols * cs - sx] : [-(sy - oy), oy + rows * cs - sy];
    lens.forEach(function (len) { var L = Math.abs(len) + cs * .6; fx.push({ k: 'sweep', x: sx, y: sy, dx: h ? (len < 0 ? -1 : 1) : 0, dy: h ? 0 : (len < 0 ? -1 : 1), len: L, t: 0, d: 340 }); });
    flash(sx, sy, G_GOLD, cs, cs * 2.2, 260);
  }
  if (kind === 'arrowH' || kind === 'arrowV' || kind === 'rowblast') {
    Sfx.play('arrow'); sweep(e.at[0], e.at[1], kind !== 'arrowV');
  } else if (kind === 'cross' || kind === 'cross3') {
    Sfx.play('arrow'); var n = kind === 'cross' ? 0 : 1;
    for (var d = -n; d <= n; d++) { if (e.at[0] + d >= 0 && e.at[0] + d < rows) sweep(e.at[0] + d, e.at[1], true); if (e.at[1] + d >= 0 && e.at[1] + d < cols) sweep(e.at[0], e.at[1] + d, false); }
    if (n) { shakeAmp = Math.min(8, cs * .16); Sfx.play('bomb'); }
  } else if (kind === 'hammer') {
    Sfx.play('woodBreak'); fx.push({ k: 'shock', x: x, y: y, r: cs * .9, t: 0, d: 300 }); sparks(x, y, 8); shakeAmp = cs * .07;
  } else if (kind === 'orbAll') {
    Sfx.play('orb'); Sfx.play('bomb'); flash(x, y, G_WHITE, cs * 3, cs * 16, 700); fx.push({ k: 'shock', x: x, y: y, r: cs * 10, t: 0, d: 700 }); shakeAmp = cs * .22;
  } else if (kind === 'bomb' || kind === 'bomb9') {
    Sfx.play('bomb');
    var big = kind === 'bomb9';
    var R = cs * (big ? 6 : 3);
    fx.push({ k: 'shock', x: x, y: y, r: R, t: 0, d: big ? 560 : 420 });
    shakeAmp = Math.min(9, cs * (big ? .2 : .11));
    burst(x, y, shardImg.gold, 14, .24, 7, .55); dust(x, y, 6);
  } else if (kind === 'orb' || kind === 'orbCombo') {
    Sfx.play('orb');
    flash(x, y, G_WHITE, cs * 1.5, cs * 3.2, 500);
    (e.targets || []).forEach(function (tg, i) {
      var pos = tg;
      fx.push({ k: 'ray', x: x, y: y, x2: X(pos[1]), y2: Y(pos[0]), bend: i % 2 ? 1 : -1, t: -(i % 12) * 14, d: 430 });
    });
  } else { Sfx.play('prop'); burst(x, y, shardImg.gold, 6, .2, 3, .35); flash(x, y, G_GOLD, cs, cs * 2.4, 240); }
}

function playStep(step) {
  hitTurn++;
  return new Promise(function (resolve) {
    var end = 0, special = { born: {} }, news = [], paths = {}, i, e;
    var list = Array.isArray(step) ? step : (step.events || [step]);
    var slid = list.some(function (v) { return v.ev === 'rotate' || v.ev === 'belt'; }), turning = list.filter(function (v) { return v.ev === 'rotate'; }), outs = [];
    for (i = 0; i < list.length; i++) if (list[i].ev === 'spawnSpecial') { special.born[list[i].id] = list[i].t || 0; (list[i].from || []).forEach(function (id) { special[id] = 1; }); }
    var falls = 0, lastT = {};
    /* olaylar mantık sırasıyla gelir; aynı parçanın durumu geriye dönmesin diye gecikmeler de sıralanır */
    list = list.map(function (v) {
      if (v.ev !== 'samovar' && v.ev !== 'candle' && v.ev !== 'carpet' && v.ev !== 'pianoNext') return v;
      var k = v.ev + (v.id !== undefined ? v.id : v.at), t0 = Math.max(v.t || 0, lastT[k] === undefined ? 0 : lastT[k] + 40), w = {};
      lastT[k] = t0; for (var q in v) w[q] = v[q]; w.t = t0; return w;
    });
    for (i = 0; i < list.length; i++) {
      e = list[i];
      if (e.ev === 'new') { playEvent(e, special); news.push(e); continue; }
      if (e.ev === 'keyOut') { outs.push(e); continue; }
      if (e.ev === 'warp') { warps[e.id] = e; continue; }
      if (e.ev === 'move' && slid) { var mp = sprites[e.id]; if (mp) { var tid; turning.forEach(function (tv) { if (tv.ids && tv.ids.indexOf(e.id) >= 0) tid = st[tv.at[0]][tv.at[1]].turn; }); end = Math.max(end, slide(mp, e.path, e.t || 0, tid)); } continue; }
      if (e.ev === 'move') { paths[e.id] = e; falls = 1; continue; }
      end = Math.max(end, playEvent(e, special) || 0);
    }
    news.forEach(function (n) {
      var m = paths[n.id], path = m ? m.path.slice() : n.path ? n.path.slice() : [n.at];
      if (m) delete paths[n.id];
      end = Math.max(end, fall(sprites[n.id], path, (n.t || 0)));
      falls = 1;
    });
    for (var id in paths) { var m = paths[id]; end = Math.max(end, playEvent(m, special) || 0); }
    var moved = end;
    outs.forEach(function (o) { var d = { ev: 'keyOut', id: o.id, at: o.at, t: Math.max(o.t || 0, falls || slid ? moved : 0) }; end = Math.max(end, playEvent(d, special)); });
    if (falls) after(Math.max(60, end - 40), function () { Sfx.play('land'); });
    /* Düşme bitmeden küçük bir pay ile sıradaki adıma geçilir: akış kesintisiz olur */
    after(Math.max(1, end + (falls ? 25 : 0)), resolve);
  });
}
function play(steps) {
  if (!steps || !steps.length) return Promise.resolve();
  busy = true; hintCells = null; clearTimeout(hintTimer); guide = null; selected = null;
  praiseDepth = 0;
  var chain = Promise.resolve();
  steps.forEach(function (step) {
    chain = chain.then(function () {
      var list = Array.isArray(step) ? step : (step.events || [step]);
      if (list.some(function (e) { return e.ev === 'clear'; })) { praiseDepth++; stats.maxCascade = Math.max(stats.maxCascade, praiseDepth); Sfx.depth(praiseDepth); }
      return playStep(step);
    });
  });
  return chain.then(function () {
    if (praiseDepth >= 3 && hooks.praise) hooks.praise(praiseDepth >= 6 ? 'Muhteşem' : praiseDepth >= 4 ? 'Harika' : 'Güzel');
    var bad = mismatches();
    if (bad.length) { Board.errors.push(bad.slice(0, 6).join(' | ')); syncFromGame(); draw(); }
    busy = false; speed = 1; Sfx.depth(0); kick();
  });
}

/* Bir hamleyi çalıştırır; tahta meşgulse sıraya alır */
function act(fn) {
  if (!game || Board.locked) return;
  if (busy) { queued = fn; speed = 1.7; return; }
  if (game.state !== 'play') return;
  var steps = fn();
  if (!steps) { armHint(); return; }
  play(steps).then(function () {
    if (hooks.settled) hooks.settled();
    if (queued && !busy && game.state === 'play') { var q = queued; queued = null; act(q); }
    else { queued = null; armHint(); }
  });
}
function pulse(q) { tw(900, 0, function (k) { q.pulse = k < 1 ? Math.abs(Math.sin(k * Math.PI * 3)) * (1 - k * .5) : 0; }); }
function armHint() {
  clearTimeout(hintTimer); hintCells = null;
  hintTimer = setTimeout(function () {
    if (!game || busy || game.state !== 'play' || Board.locked || guide || boosterMode || document.hidden) return;
    var h = game.hint(); if (h) { hintCells = [h.a, h.b || h.a]; now = 0; kick(); }
  }, 5000);
}
function glintLoop() {
  clearTimeout(glintTimer);
  glintTimer = setTimeout(function () {
    if (game && !busy && !document.hidden && cv.offsetParent !== null) {
      var ids = Object.keys(sprites);
      if (ids.length) { var p = sprites[ids[Math.random() * ids.length | 0]]; tw(650, 0, function (k) { p.glint = k < 1 ? k : 0; }); }
      ids.forEach(function (i) { var q = sprites[i]; if (q.timer !== undefined && q.timer !== null && q.timer <= 3) pulse(q); });
      for (var b in bigs) if (bigs[b].type === 'chandelier') sway(bigs[b], .45);
      if (relic) { var rl = relic; tw(1100, 0, function (k) { rl.k = Math.sin(k * Math.PI); }, function () { rl.k = 0; }); for (var si = 0; si < 5; si++) part({ x: X(rl.c) + (Math.random() - .5) * cs, y: Y(rl.r) + (Math.random() - .5) * cs, vx: 0, vy: -cs * .5, g: 0, img: STAR4, sz: cs * .34, life: .6 + Math.random() * .5, add: 1 }); }
    }
    glintLoop();
  }, 3200);
}

/* ---------------- Girdi ---------------- */
var down = null;
function cellFrom(ev) {
  var b = cv.getBoundingClientRect(), x = (ev.clientX - b.left - ox) / cs, y = (ev.clientY - b.top - oy) / cs;
  var r = Math.floor(y), c = Math.floor(x);
  return game && playable(r, c) ? [r, c] : null;
}
function doSwap(a, b) {
  if (!playable(b[0], b[1])) return;
  selected = null; clearHint();
  act(function () { return game.swap(a, b); });
}
function clearHint() { hintCells = null; clearTimeout(hintTimer); }
function useBooster(p, p2) {
  var name = boosterMode; boosterMode = null; boosterFirst = null;
  if (hooks.booster) hooks.booster(name, p, p2);
}
function onDown(ev) {
  if (!game || Board.locked) return;
  ev.preventDefault(); Sfx.unlock();
  var p = cellFrom(ev); if (!p) return;
  down = { p: p, x: ev.clientX, y: ev.clientY };
  try { cv.setPointerCapture(ev.pointerId); } catch (e) {}
}
function onMove(ev) {
  if (!down) return;
  var dx = ev.clientX - down.x, dy = ev.clientY - down.y;
  if (Math.max(Math.abs(dx), Math.abs(dy)) < cs * .3) return;
  var a = down.p; down = null;
  var b = Math.abs(dx) > Math.abs(dy) ? [a[0], a[1] + (dx > 0 ? 1 : -1)] : [a[0] + (dy > 0 ? 1 : -1), a[1]];
  if (boosterMode) { if (boosterMode === 'glove' && playable(b[0], b[1])) useBooster(a, b); return; }
  doSwap(a, b);
}
function onUp() {
  if (!down) return;
  var p = down.p; down = null;
  if (boosterMode) {
    if (boosterMode === 'glove') {
      if (boosterFirst && Math.abs(boosterFirst[0] - p[0]) + Math.abs(boosterFirst[1] - p[1]) === 1) useBooster(boosterFirst, p);
      else { boosterFirst = p; kick(); }
    } else useBooster(p);
    return;
  }
  if (selected && Math.abs(selected[0] - p[0]) + Math.abs(selected[1] - p[1]) === 1) { var a = selected; doSwap(a, p); return; }
  var cell = game.cells[p[0]][p[1]];
  if (!busy && cell.piece && cell.piece.kind !== 'gem' && cell.piece.kind !== 'key' && !cell.ivy && !cell.web && !cell.glass && !cell.veil && !cell.cat && !(game.flooded && game.flooded(p[0]))) { selected = null; clearHint(); act(function () { return game.tap(p); }); return; }
  if (cell.piece && !cell.block) { selected = (selected && selected[0] === p[0] && selected[1] === p[1]) ? null : p; Sfx.play('tick'); kick(); }
  else selected = null;
}

var flyers = [];
var baseDraw = draw;
draw = function () {
  baseDraw();
  for (var i = 0; i < flyers.length; i++) {
    var o = flyers[i]; if (!o.img) continue;
    if (o.carry) blit(o.carry, o.x, o.y + cs * .3, cs * .8 * o.s, 0, 1);
    blit(G_GOLD, o.x, o.y, cs * 1.5 * o.s, 0, .5);
    blit(o.img, o.x, o.y, cs * o.s, o.rot, 1);
  }
};

function clientOf(p) { var b = cv.getBoundingClientRect(); return [b.left + X(p[1]), b.top + Y(p[0])]; }
function layout() {
  if (!game) return;
  var b = cv.parentNode.getBoundingClientRect();
  if (!b.width || !b.height) return;
  dpr = Math.min(2.5, root.devicePixelRatio || 1);
  W = b.width; H = b.height;
  cv.width = Math.round(W * dpr); cv.height = Math.round(H * dpr);
  cv.style.width = W + 'px'; cv.style.height = H + 'px';
  var ncs = Math.floor(Math.min((W - 18) / cols, (H - 18) / rows, 62) * dpr) / dpr;
  if (ncs !== cs) { cs = ncs; cache = {}; }
  ox = Math.round((W - cs * cols) / 2 * dpr) / dpr; oy = Math.round((H - cs * rows) / 2 * dpr) / dpr;
  bakeStatic(); draw();
}

var Board = {
  errors: [], locked: false,
  init: function (canvas, h) {
    cv = canvas; cx = cv.getContext('2d'); hooks = h || {};
    bake();
    cv.addEventListener('pointerdown', onDown);
    cv.addEventListener('pointermove', onMove);
    cv.addEventListener('pointerup', onUp);
    cv.addEventListener('pointercancel', function () { down = null; });
    root.addEventListener('resize', function () { if (cv.offsetParent !== null) layout(); });
    glintLoop();
  },
  load: function (g) {
    game = g; rows = g.rows; cols = g.cols; beltShift = 0; stats = newStats(); tweens = []; parts = []; fx = []; flyers.length = 0; busy = false; queued = null; selected = null; boosterMode = null; guide = null; hintCells = null; shakeAmp = 0; speed = 1; Board.errors = []; Board.locked = false;
    syncFromGame(); layout();
    /* taşlar yukarıdan sırayla iner */
    var ids = Object.keys(sprites);
    var end = 0;
    busy = true;
    ids.forEach(function (id) { var p = sprites[id], r = p.r, c = p.c; p.r = r - rows; p.a = 0; end = Math.max(end, fall(p, [[r, c]], 60 + c * 28 + (rows - r) * 18)); });
    after(end + 20, function () { busy = false; speed = 1; if (queued) { var q = queued; queued = null; act(q); } else armHint(); });
  },
  unload: function () { game = null; relic = null; clearTimeout(hintTimer); tweens = []; parts = []; fx = []; guide = null; hintCells = null; selected = null; boosterMode = null; },
  layout: layout,
  setRelic: function (art) {
    relic = null; var at = art && pickRelicCell(); if (!at) return;
    relic = { r: at[0], c: at[1], hp: 2, img: new Image() }; relic.img.onload = draw; relic.img.src = 'img/s_' + art + '.webp';
  },
  relic: function () { return relic && { r: relic.r, c: relic.c, hp: relic.hp }; },
  play: play,
  act: act,
  isBusy: function () { return busy; },
  setBooster: function (n) { boosterMode = n; boosterFirst = null; selected = null; clearHint(); kick(); if (!n) { armHint(); draw(); } },
  booster: function () { return boosterMode; },
  setGuide: function (a, b) { guide = a ? [a, b] : null; now = 0; clearHint(); kick(); draw(); },
  stopHint: function () { clearHint(); },
  armHint: armHint,
  clientOf: clientOf,
  redraw: function () { cache = {}; layout(); },
  mismatches: function () { return game ? mismatches() : []; },
  bigs: function () { return bigs; },
  stats: function () { return JSON.parse(JSON.stringify(stats)); },
  info: function () { return { cs: cs, ox: ox, oy: oy, parts: parts.length, running: !!raf }; }
};
root.Art = Art;
root.Board = Board;
})(window);
