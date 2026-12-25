/* Firestore kural testi. GitHub Actions'ta çalışır (.github/workflows/kosk-kurallar.yml); emülatör indirmesi geliştirme ortamında kapalı. */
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
  const prof = name => ({ name, emblem: 1, clubId: '', week: week(), wins: 0, total: 0, rank: week() * 1e5, code: 'ABC234' });
  const mem = (name, role) => ({ name, emblem: 1, role, week: week(), wins: 0, joinedAt: TS() });
  const batch = (d, f) => { const x = d.batch(); f(x, p => d.doc(p)); return x.commit(); };

  await ok('profil', a.doc('profiles/a').set(prof('Ali')));
  await ok('profil b', b.doc('profiles/b').set(prof('Veli')));
  await ok('profil c', c.doc('profiles/c').set(prof('Can')));
  await no('başkasının profili', b.doc('profiles/a').update({ name: 'Xx' }));
  await no('fazla alan', a.doc('profiles/a').update({ admin: true }));
  await no('uzun ad', a.doc('profiles/a').update({ name: 'x'.repeat(17) }));

  const club = { name: 'Sahil', desc: '', emblem: 0, open: true, ownerId: 'a', count: 1, week: week(), score: 0, rank: week() * 1e5, prank: 0, xp: 0, lastKick: '', createdAt: TS() };
  await ok('bölük kur', batch(a, (x, d) => { x.set(d('clubs/k'), club); x.set(d('clubs/k/members/a'), mem('Ali', 'owner')); x.update(d('profiles/a'), { clubId: 'k' }); }));
  await no('üyeliksiz sayaç', b.doc('clubs/k').update({ count: FV.increment(1) }));
  await no('komutan olarak katılma', batch(b, (x, d) => { x.set(d('clubs/k/members/b'), mem('Veli', 'owner')); x.update(d('clubs/k'), { count: FV.increment(1) }); x.update(d('profiles/b'), { clubId: 'k' }); }));
  const join = (u, id, name) => batch(u, (x, d) => { x.set(d('clubs/k/members/' + id), mem(name, 'member')); x.update(d('clubs/k'), { count: FV.increment(1) }); x.update(d('profiles/' + id), { clubId: 'k' }); });
  await no('kod değiştirme', b.doc('profiles/b').update({ code: 'ZZZZZZ' }));
  await ok('katıl', join(b, 'b', 'Veli'));
  await no('kendini yükseltme', b.doc('clubs/k/members/b').update({ role: 'elder' }));
  await no('başkasını çıkarma', batch(b, (x, d) => { x.delete(d('clubs/k/members/a')); x.update(d('clubs/k'), { count: FV.increment(-1), lastKick: 'a' }); }));
  await no('sahipliği alma', b.doc('clubs/k').update({ ownerId: 'b' }));
  await no('profil kimliğini boşaltıp üye kalma', b.doc('profiles/b').update({ clubId: '' }));

  const win = (u, id, k, extra) => batch(u, (x, d) => {
    x.update(d('profiles/' + id), { week: week(), wins: k, total: k, rank: week() * 1e5 + k, lastWinAt: TS() });
    x.update(d('clubs/k/members/' + id), { week: week(), wins: k, lastWinAt: TS() });
    x.update(d('clubs/k'), { week: week(), score: FV.increment(extra === undefined ? k : extra), xp: FV.increment(extra === undefined ? k : extra), rank: FV.increment(extra === undefined ? k : extra) });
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

  // sunucu süzgeci
  const wait = ms => new Promise(ok => setTimeout(ok, ms));
  for (const [k, t] of [['telefon', 'ara 0532 123 45 67'], ['e-posta', 'yaz ali@ornek.com'], ['gmail', 'ali gmail'], ['bağlantı', 'https://x.co'], ['küfür', 'siktir git'], ['küfür 2', 'sen orospu']]) await no('süzgeç: ' + k, msg(a, 'a', 'Ali', 'f1', t));
  await ok('masum: eksiktir', msg(a, 'a', 'Ali', 'f2', 'Bir parça eksiktir, 1500 altın topladım'));
  await no('küfürlü ad', a.doc('profiles/a').update({ name: 'orospu' }));

  // Meydan
  const sq = (u, id, name, mid, text) => batch(u, (x, d) => { x.set(d('square/' + mid), { uid: id, name, emblem: 1, type: 'text', text, at: TS() }); x.update(d('profiles/' + id), { lastMsgId: mid, lastMsgAt: TS(), seenAt: TS() }); });
  await ok('meydan mesajı', sq(c, 'c', 'Can', 's1', 'Herkese selam'));
  await no('meydan hız', sq(c, 'c', 'Can', 's2', 'yine ben'));
  await ok('meydan okuma', b.collection('square').orderBy('at', 'desc').limit(30).get());
  await ok('kendi mesajlarını listeleme', c.collection('square').where('uid', '==', 'c').limit(400).get());
  await no('sınırsız okuma', b.collection('square').limit(400).get());
  await ok('işaretle', a.doc('square/s1').update({ flags: FV.arrayUnion('a') }));
  await no('iki kez işaretle', a.doc('square/s1').update({ flags: ['a', 'a'] }));
  await no('başkası adına işaretle', b.doc('square/s1').update({ flags: FV.arrayUnion('x') }));
  await no('kendi mesajını işaretle', c.doc('square/s1').update({ flags: FV.arrayUnion('c') }));
  await no('başkasının mesajını silme', b.doc('square/s1').delete());
  await env.withSecurityRulesDisabled(x => x.firestore().doc('square/old').set({ uid: 'z', at: new Date(Date.now() - 4 * 864e5) }));
  await ok('eski mesajı temizleme', b.doc('square/old').delete());

  // ihlal
  const T = ms => firebase.firestore.Timestamp.fromMillis(ms);
  await ok('uyarı', c.doc('profiles/c').update({ strikes: 1, strikeAt: TS(), mutedUntil: T(0) }));
  await no('ihlal silme', c.doc('profiles/c').update({ strikes: 0, strikeAt: TS(), mutedUntil: T(0) }));
  const until = Date.now() + 6e5;
  await ok('10 dk yasak', c.doc('profiles/c').update({ strikes: 2, strikeAt: TS(), mutedUntil: T(until) }));
  await no('yasağı kısaltma', c.doc('profiles/c').update({ strikes: 3, strikeAt: TS(), mutedUntil: T(0) }));
  await wait(3300);
  await no('yasaklı yazamaz', sq(c, 'c', 'Can', 's3', 'selam'));

  // dostluk
  const ask = (u, from, to) => batch(u, (x, d) => { const us = [from, to].sort(), id = us.join('_'); x.set(d('friends/' + id), { users: us, from, to, ok: false, at: TS(), sent: {}, took: {} }); x.update(d('profiles/' + from), { lastFrAt: TS(), lastFrId: id }); });
  const today = Math.floor(Date.now() / 864e5);
  await no('olmayan oyuncu', ask(a, 'a', 'yok'));
  await ok('dostluk isteği', ask(c, 'c', 'a'));
  await no('istek hızı', ask(c, 'c', 'b'));
  await no('kendi isteğini onaylama', c.doc('friends/a_c').update({ ok: true }));
  await no('dost olmadan can', a.doc('friends/a_c').update({ 'sent.a': today }));
  await no('yabancı okuyamaz', b.doc('friends/a_c').get());
  await ok('onay', a.doc('friends/a_c').update({ ok: true }));
  await ok('dost listesi', a.collection('friends').where('users', 'array-contains', 'a').limit(100).get());
  await ok('can gönder', a.doc('friends/a_c').update({ 'sent.a': today }));
  await no('ileri tarihli can', c.doc('friends/a_c').update({ 'sent.c': today + 5 }));
  await no('başkası adına can', c.doc('friends/a_c').update({ 'sent.a': today }));
  await ok('can al', c.doc('friends/a_c').update({ 'took.c': today }));
  await ok('dostluktan çık', c.doc('friends/a_c').delete());

  // sıralama sorguları (bileşik dizin gerekmez)
  await ok('oyuncu sırası', c.collection('profiles').where('rank', '>', week() * 1e5).orderBy('rank', 'desc').limit(30).get());
  await ok('kodla bulma', c.collection('profiles').where('code', '==', 'ABC234').limit(1).get());
  await no('sahte sıra', a.doc('profiles/a').update({ rank: 999999999 }));

  const rep = { by: 'b', kind: 'user', target: 'a', clubId: 'k', msgId: '', text: '', at: TS() };
  await ok('şikâyet', batch(b, (x, d) => { x.set(d('reports/r1'), rep); x.update(d('profiles/b'), { lastReportId: 'r1', lastReportAt: TS() }); }));
  await no('şikâyet okunamaz', b.doc('reports/r1').get());

  await ok('çıkar ve yasakla', batch(a, (x, d) => { x.delete(d('clubs/k/members/b')); x.update(d('clubs/k'), { count: FV.increment(-1), lastKick: 'b' }); x.set(d('clubs/k/banned/b'), { by: 'a', at: TS() }); }));
  await no('yasaklı dönemez', join(b, 'b', 'Veli'));
  await ok('çıkarılan kaydını temizler', b.doc('profiles/b').update({ clubId: '' }));
  await no('sıralamada sınırsız liste', c.collection('profiles').get());
  await ok('son üye bölüğü kapatır', batch(a, (x, d) => { x.delete(d('clubs/k/members/a')); x.delete(d('clubs/k')); x.update(d('profiles/a'), { clubId: '' }); }));
  await ok('hesap silme', a.doc('profiles/a').delete());

  // günlük giriş kaydı ve yönetici
  const td = Math.floor((Date.now() + 10800000) / 864e5);
  const visit = (u, id, s, d2) => batch(u, (x, d) => { x.set(d('stats/' + id), { first: TS(), last: TS(), day: td, n: 1, days: [td], level: 5, ...s }); x.set(d('daily/' + td), { day: td, n: FV.increment(1), yeni: FV.increment(1), ...d2 }, { merge: true }); });
  await no('sayaçsız kayıt', c.doc('stats/c').set({ first: TS(), last: TS(), day: td, n: 1, days: [td], level: 5 }));
  await no('şişirilmiş sayaç', visit(c, 'c', {}, { n: 50 }));
  await no('sahte gün', visit(c, 'c', { day: td - 3 }));
  await no('başkasının kaydı', visit(c, 'b', {}));
  await ok('ilk giriş', visit(c, 'c', {}));
  await ok('ikinci oyuncu', visit(b, 'b', {}));
  await no('aynı gün ikinci kez', batch(c, (x, d) => { x.update(d('stats/c'), { last: TS(), n: 2 }); x.update(d('daily/' + td), { n: FV.increment(1) }); }));
  await no('kayıtsız sayaç', c.doc('daily/' + td).update({ n: FV.increment(1) }));
  await env.withSecurityRulesDisabled(x => x.firestore().doc('stats/c').update({ day: td - 1, days: [td - 1] }));
  await no('eski oyuncu yeni sayılmaz', batch(c, (x, d) => { x.update(d('stats/c'), { last: TS(), day: td, n: 2, days: [td - 1, td] }); x.update(d('daily/' + td), { n: FV.increment(1), yeni: FV.increment(1) }); }));
  await ok('ertesi gün', batch(c, (x, d) => { x.update(d('stats/c'), { last: TS(), day: td, n: 2, days: [td - 1, td] }); x.set(d('daily/' + td), { day: td, n: FV.increment(1), yeni: FV.increment(0) }, { merge: true }); }));
  await ok('kendi kaydını okur', c.doc('stats/c').get());
  const M = 'iletisim@sviapp.com', A1 = env.authenticatedContext('yon', { email: M, email_verified: true }).firestore();
  for (const [t, u] of [['oyuncu', c], ['doğrulanmamış', env.authenticatedContext('s1', { email: M, email_verified: false }).firestore()], ['başka e-posta', env.authenticatedContext('s2', { email: 'x@sviapp.com', email_verified: true }).firestore()], ['girişsiz', env.unauthenticatedContext().firestore()]]) {
    for (const k of ['stats', 'daily', 'reports', 'profiles', 'clubs', 'clubs/k/members', 'clubs/k/msgs', 'square']) await no(t + ' ' + k, u.collection(k).get());
  }
  for (const k of ['stats', 'daily', 'reports', 'profiles', 'clubs', 'clubs/k/members', 'clubs/k/msgs', 'square']) await ok('yönetici ' + k, A1.collection(k).get());
  await ok('yönetici Google adresi', env.authenticatedContext('yon2', { email: 'sviapp.developer@gmail.com', email_verified: true }).firestore().collection('stats').get());
  await no('yönetici dostlukları göremez', A1.collection('friends').get());
  await no('yönetici yazamaz', A1.doc('profiles/b').update({ name: 'Yeni' }));
  await no('yönetici silemez', A1.doc('reports/r1').delete());
  await ok('kendi kaydını siler', c.doc('stats/c').delete());

  await env.cleanup();
  console.log((n - bad) + '/' + n);
  process.exit(bad ? 1 : 0);
})().catch(e => { console.error(e); process.exit(1); });
