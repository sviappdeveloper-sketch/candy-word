/* Firestore kural testi. HENÜZ ÇALIŞTIRILMADI: emülatör indirmesi geliştirme ortamında engelliydi.
   Çalıştırma (kosk klasöründe; Java ve internet gerekir):
     npm i --no-save firebase-tools @firebase/rules-unit-testing firebase
     npx firebase emulators:exec --only firestore --project demo-kisla "node tool/test_rules.js"
   (firebase.json yoksa: {"firestore":{"rules":"firestore.rules","indexes":"firestore.indexes.json"}}) */
'use strict';
const fs = require('fs'), path = require('path');
const { initializeTestEnvironment, assertSucceeds, assertFails } = require('@firebase/rules-unit-testing');
const firebase = require('firebase/compat/app');
require('firebase/compat/firestore');
const FV = firebase.firestore.FieldValue, TS = () => FV.serverTimestamp();
const week = () => Math.floor((Math.floor(Date.now() / 86400000) + 3) / 7);

(async () => {
  const env = await initializeTestEnvironment({ projectId: 'demo-kisla', firestore: { rules: fs.readFileSync(path.join(__dirname, '..', 'firestore.rules'), 'utf8') } });
  const db = u => env.authenticatedContext(u).firestore();
  const a = db('a'), b = db('b'), c = db('c');
  let n = 0, bad = 0;
  async function ok(name, p) { n++; try { await assertSucceeds(p); } catch (e) { bad++; console.log('KALDI (izin verilmeliydi)', name, e.message); } }
  async function no(name, p) { n++; try { await assertFails(p); } catch (e) { bad++; console.log('KALDI (reddedilmeliydi)', name); } }
  const prof = name => ({ name, emblem: 1, clubId: '', week: week(), wins: 0, total: 0 });
  const mem = (name, role) => ({ name, emblem: 1, role, week: week(), wins: 0, joinedAt: TS() });
  const batch = (d, f) => { const x = d.batch(); f(x, p => d.doc(p)); return x.commit(); };

  await ok('profil', a.doc('profiles/a').set(prof('Ali')));
  await ok('profil b', b.doc('profiles/b').set(prof('Veli')));
  await ok('profil c', c.doc('profiles/c').set(prof('Can')));
  await no('başkasının profili', b.doc('profiles/a').update({ name: 'Xx' }));
  await no('fazla alan', a.doc('profiles/a').update({ admin: true }));
  await no('uzun ad', a.doc('profiles/a').update({ name: 'x'.repeat(17) }));

  const club = { name: 'Sahil', desc: '', emblem: 0, open: true, ownerId: 'a', count: 1, week: week(), score: 0, lastKick: '', createdAt: TS() };
  await ok('bölük kur', batch(a, (x, d) => { x.set(d('clubs/k'), club); x.set(d('clubs/k/members/a'), mem('Ali', 'owner')); x.update(d('profiles/a'), { clubId: 'k' }); }));
  await no('üyeliksiz sayaç', b.doc('clubs/k').update({ count: FV.increment(1) }));
  await no('komutan olarak katılma', batch(b, (x, d) => { x.set(d('clubs/k/members/b'), mem('Veli', 'owner')); x.update(d('clubs/k'), { count: FV.increment(1) }); x.update(d('profiles/b'), { clubId: 'k' }); }));
  const join = (u, id, name) => batch(u, (x, d) => { x.set(d('clubs/k/members/' + id), mem(name, 'member')); x.update(d('clubs/k'), { count: FV.increment(1) }); x.update(d('profiles/' + id), { clubId: 'k' }); });
  await ok('katıl', join(b, 'b', 'Veli'));
  await no('kendini yükseltme', b.doc('clubs/k/members/b').update({ role: 'elder' }));
  await no('başkasını çıkarma', batch(b, (x, d) => { x.delete(d('clubs/k/members/a')); x.update(d('clubs/k'), { count: FV.increment(-1), lastKick: 'a' }); }));
  await no('sahipliği alma', b.doc('clubs/k').update({ ownerId: 'b' }));
  await no('profil kimliğini boşaltıp üye kalma', b.doc('profiles/b').update({ clubId: '' }));

  const win = (u, id, k, extra) => batch(u, (x, d) => {
    x.update(d('profiles/' + id), { week: week(), wins: k, total: k, lastWinAt: TS() });
    x.update(d('clubs/k/members/' + id), { week: week(), wins: k, lastWinAt: TS() });
    x.update(d('clubs/k'), { week: week(), score: FV.increment(extra === undefined ? k : extra) });
  });
  await no('6 galibiyet', win(b, 'b', 6));
  await no('puan şişirme', win(b, 'b', 1, 100));
  await ok('galibiyet', win(b, 'b', 1));
  await no('hemen ikinci galibiyet', win(b, 'b', 2, 1));
  await no('yalnız bölük puanı', b.doc('clubs/k').update({ score: FV.increment(1) }));

  const msg = (u, id, name, mid, text, extra) => batch(u, (x, d) => {
    x.set(d('clubs/k/msgs/' + mid), Object.assign({ uid: id, name, emblem: 1, type: 'text', text, at: TS() }, extra || {}));
    x.update(d('profiles/' + id), { lastMsgId: mid, lastMsgAt: TS() });
  });
  await ok('mesaj', msg(b, 'b', 'Veli', 'm1', 'selam'));
  await no('hız sınırı', msg(b, 'b', 'Veli', 'm2', 'selam'));
  await no('başka ad', msg(a, 'a', 'Veli', 'm3', 'selam'));
  await no('uzun mesaj', msg(a, 'a', 'Ali', 'm4', 'x'.repeat(201)));
  await no('üye olmayan mesaj', msg(c, 'c', 'Can', 'm5', 'selam'));
  await no('üye olmayan okuma', c.collection('clubs/k/msgs').limit(10).get());
  await no('toplu mesaj', batch(a, (x, d) => { ['m6', 'm7'].forEach(m => x.set(d('clubs/k/msgs/' + m), { uid: 'a', name: 'Ali', emblem: 1, type: 'text', text: 'x', at: TS() })); x.update(d('profiles/a'), { lastMsgId: 'm6', lastMsgAt: TS() }); }));
  await ok('okuma', a.collection('clubs/k/msgs').orderBy('at', 'desc').limit(50).get());
  await no('başkasının mesajını değiştirme', a.doc('clubs/k/msgs/m1').update({ text: 'y' }));
  await ok('komutan siler', a.doc('clubs/k/msgs/m1').delete());

  const rep = { by: 'b', kind: 'user', target: 'a', clubId: 'k', msgId: '', text: '', at: TS() };
  await ok('şikâyet', batch(b, (x, d) => { x.set(d('reports/r1'), rep); x.update(d('profiles/b'), { lastReportId: 'r1', lastReportAt: TS() }); }));
  await no('şikâyet okunamaz', b.doc('reports/r1').get());

  await ok('çıkar ve yasakla', batch(a, (x, d) => { x.delete(d('clubs/k/members/b')); x.update(d('clubs/k'), { count: FV.increment(-1), lastKick: 'b' }); x.set(d('clubs/k/banned/b'), { by: 'a', at: TS() }); }));
  await no('yasaklı dönemez', join(b, 'b', 'Veli'));
  await ok('çıkarılan kaydını temizler', b.doc('profiles/b').update({ clubId: '' }));
  await no('sıralamada sınırsız liste', c.collection('profiles').get());
  await ok('son üye bölüğü kapatır', batch(a, (x, d) => { x.delete(d('clubs/k/members/a')); x.delete(d('clubs/k')); x.update(d('profiles/a'), { clubId: '' }); }));
  await ok('hesap silme', a.doc('profiles/a').delete());

  await env.cleanup();
  console.log((n - bad) + '/' + n);
  process.exit(bad ? 1 : 0);
})().catch(e => { console.error(e); process.exit(1); });
