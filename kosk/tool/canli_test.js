/* Gerçek sunucuda kısa duman testi (GitHub Actions'tan elle ya da fb/config.js değişince). İki adsız oyuncu açar, yazışır, hepsini siler. */
'use strict';
const fs = require('fs'), path = require('path'), vm = require('vm');
const firebase = require('firebase/compat/app'); require('firebase/compat/auth'); require('firebase/compat/firestore');
const box = { window: {} }; vm.runInNewContext(fs.readFileSync(path.join(__dirname, '../app/src/main/assets/fb/config.js'), 'utf8'), box);
const cfg = box.window.BK_FB; if (!cfg) { console.log('config boş, atlandı'); process.exit(0); }
const FV = firebase.firestore.FieldValue, TS = () => FV.serverTimestamp(), week = Math.floor((Math.floor(Date.now() / 864e5) + 3) / 7);
let n = 0, bad = 0;
const ok = async (t, p) => { n++; try { return await p; } catch (e) { bad++; console.log('KALDI', t, e.code || e.message); } };
const no = async (t, p) => { n++; try { await p; bad++; console.log('KALDI (reddedilmeliydi)', t); } catch (e) { if (!/permission/.test(e.code || '')) { bad++; console.log('KALDI', t, e.code || e.message); } } };
const player = async name => {
  const app = firebase.initializeApp(cfg, name), db = app.firestore(), u = (await app.auth().signInAnonymously()).user;
  await ok('profil ' + name, db.doc('profiles/' + u.uid).set({ name, emblem: 1, clubId: '', week, wins: 0, total: 0, rank: week * 1e5, code: 'TEST' + name.slice(-1) + '2' }));
  return { app, db, u, id: u.uid, name };
};
const say = (p, text) => { const r = p.db.collection('square').doc(), b = p.db.batch(); b.set(r, { uid: p.id, name: p.name, emblem: 1, type: 'text', text, at: TS() }); b.update(p.db.doc('profiles/' + p.id), { lastMsgId: r.id, lastMsgAt: TS(), seenAt: TS() }); return b.commit().then(() => r.id); };
(async () => {
  const a = await player('DenemeA'), b = await player('DenemeB'), made = [];
  let seen = null; const off = b.db.collection('square').orderBy('at', 'desc').limit(30).onSnapshot(s => s.forEach(d => { if (d.data().uid === a.id) seen = d.data().text; }), e => console.log('dinleme', e.code));
  await no('telefon', say(a, 'ara 0532 123 45 67')); await no('e-posta', say(a, 'x@y.com')); await no('küfür', say(a, 'siktir git'));
  made.push(await ok('mesaj', say(a, 'Otomatik deneme mesajı')));
  for (let i = 0; i < 30 && !seen; i++) await new Promise(r => setTimeout(r, 200));
  n++; if (!seen) { bad++; console.log('KALDI canlı gelmedi'); } off();
  const us = [a.id, b.id].sort(), fid = us.join('_'), w = a.db.batch();
  w.set(a.db.doc('friends/' + fid), { users: us, from: a.id, to: b.id, ok: false, at: TS(), sent: {}, took: {} }); w.update(a.db.doc('profiles/' + a.id), { lastFrAt: TS(), lastFrId: fid });
  await ok('istek', w.commit()); await ok('onay', b.db.doc('friends/' + fid).update({ ok: true }));
  await ok('dost listesi', b.db.collection('friends').where('users', 'array-contains', b.id).limit(100).get());
  await ok('oyuncu sırası', b.db.collection('profiles').where('rank', '>', week * 1e5).orderBy('rank', 'desc').limit(30).get());
  await ok('bölük sırası', b.db.collection('clubs').where('prank', '<', week * 1e5).orderBy('prank', 'desc').limit(10).get());
  await ok('kendi mesajları', a.db.collection('square').where('uid', '==', a.id).limit(400).get());
  await ok('dostluk sil', a.db.doc('friends/' + fid).delete());
  for (const m of made) if (m) await ok('mesaj sil', a.db.doc('square/' + m).delete());
  for (const p of [a, b]) { await ok('profil sil', p.db.doc('profiles/' + p.id).delete()); await ok('hesap sil', p.u.delete()); }
  console.log((n - bad) + '/' + n); process.exit(bad ? 1 : 0);
})().catch(e => { console.error(e); process.exit(1); });
