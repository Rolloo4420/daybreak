/* Daybreak offline cache. Bump V when the app changes. */
const V='daybreak-59c66e0e29';
/* release: 3.1.23 (the next build reads this line and adds one) */
/* built: 2026-12-31T18:01:17.827Z (Settings reads this line to see if there is a newer version) */
/* news: [{"v":"3.1.23","n":[{"i":"app","en":"While typing in My sky, the cursor stays in its box and the keyboard no longer covers it","ar":"أثناء الكتابة في سمائي، يبقى المؤشر في مربعه ولم تعد لوحة المفاتيح تغطيه","fr":"Pendant la saisie dans Mon ciel, le curseur reste dans sa case et le clavier ne la cache plus","es":"Al escribir en Mi cielo, el cursor se queda en su cuadro y el teclado ya no lo tapa","de":"Beim Schreiben in Mein Himmel bleibt der Cursor in seinem Feld und die Tastatur verdeckt es nicht mehr"},{"i":"app","en":"After closing My sky, the page is exactly where you left it","ar":"بعد إغلاق سمائي، تجد الصفحة حيث تركتها تمامًا","fr":"En fermant Mon ciel, la page est exactement là où tu l'avais laissée","es":"Al cerrar Mi cielo, la página está justo donde la dejaste","de":"Nach dem Schließen von Mein Himmel ist die Seite genau da, wo du sie verlassen hast"}]},{"v":"3.1.22","n":[{"i":"app","en":"A ? on every page explains what it is for, how it works and when to use it","ar":"علامة ؟ في كل صفحة تشرح فائدتها وكيف تعمل ومتى تستخدمها","fr":"Un ? sur chaque page explique à quoi elle sert, comment elle marche et quand l'utiliser","es":"Un ? en cada página explica para qué sirve, cómo funciona y cuándo usarla","de":"Ein ? auf jeder Seite erklärt, wofür sie ist, wie sie geht und wann sie hilft"}]},{"v":"3.1.21","n":[{"i":"day","en":"Edit on Today: add a card for any feature, take cards out and put them in your order","ar":"زر تعديل في صفحة اليوم: أضف بطاقة لأي ميزة، وأزل البطاقات ورتّبها كما تحب","fr":"Modifier dans Aujourd'hui : ajoute une carte pour chaque fonction, retire des cartes et range-les à ta façon","es":"Editar en Hoy: añade una tarjeta de cualquier función, quita tarjetas y ponlas en tu orden","de":"Bearbeiten auf Heute: Füge Karten für Funktionen hinzu, nimm Karten heraus und ordne sie, wie du magst"}]},{"v":"3.1.20","n":[{"i":"app","en":"An orange sticker tells you when there is an update","ar":"ملصق برتقالي يخبرك عند وجود تحديث","fr":"Une pastille orange te signale les mises à jour","es":"Una etiqueta naranja te avisa cuando hay una actualización","de":"Ein oranger Sticker zeigt, wenn es ein Update gibt"}]}] */
/* recordings keep their own cache so an app update does not download them all again; bump M if a recording changes */
const M='daybreak-media-1',MEDIA=/\/(voices|bells|beds|lines|fonts)\//;
/* saved recordings the app no longer plays: the first German voice (see VREV in index.html) and spoken Arabic (see NOVOICE) */
const OLD=u=>/\/voices\/ar-[mf]\//.test(u.pathname)||/\/voices\/de\//.test(u.pathname)&&u.search!=='?r=2';
const CORE=['./','index.html','manifest.webmanifest','icon-180.png','icon-192.png','icon-512.png','fonts/nunito.woff2'];
self.addEventListener('install',e=>{e.waitUntil(caches.open(V).then(c=>c.addAll(CORE)).then(()=>self.skipWaiting()))});
self.addEventListener('activate',e=>{e.waitUntil(caches.keys().then(ks=>Promise.all(ks.filter(k=>k!==V&&k!==M).map(k=>caches.delete(k)))).then(()=>caches.open(M)).then(c=>c.keys().then(rs=>Promise.all(rs.filter(r=>OLD(new URL(r.url))).map(r=>c.delete(r))))).catch(()=>{}).then(()=>self.clients.claim()))});
self.addEventListener('fetch',e=>{
  const r=e.request;if(r.method!=='GET')return;
  const u=new URL(r.url);
  if(u.searchParams.has('now'))return; // asked for fresh: straight from the internet, and not kept
  if(u.hostname==='api.anthropic.com')return;
  if(/(^|\.)googleapis\.com$/.test(u.hostname)&&u.hostname!=='fonts.googleapis.com')return; // Google sign-in and backup: never cached
  if(r.mode==='navigate'&&!/\/(index\.html)?$/.test(u.pathname))return; // other pages, such as privacy.html, must not replace the saved app
  if(r.mode==='navigate'){ // fresh when online, cached when offline
    const net=fetch(r.url,{cache:'no-cache',credentials:'same-origin'}).then(res=>{if(res.ok){const cp=res.clone();caches.open(V).then(c=>c.put('index.html',cp))}return res});
    // a slow connection must not hold the app on an empty screen: after 2.5 seconds the saved copy opens
    const slow=new Promise(ok=>setTimeout(()=>caches.match('index.html').then(ok),2500)).then(x=>x||net);
    e.respondWith(Promise.race([net,slow]).catch(()=>caches.match('index.html')));return}
  e.respondWith(caches.match(r).then(hit=>hit||fetch(r).then(res=>{if(res.status===200||res.type==='opaque'){const cp=res.clone();caches.open(MEDIA.test(u.pathname)?M:V).then(c=>c.put(r,cp)).catch(()=>{})}return res})));
});
