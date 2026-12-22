/* Daybreak offline cache. Bump V when the app changes. */
const V='daybreak-7120fc14c9';
/* recordings keep their own cache so an app update does not download them all again; bump M if a recording changes */
const M='daybreak-media-1',MEDIA=/\/(voices|bells|beds|lines|fonts)\//;
const CORE=['./','index.html','manifest.webmanifest','icon-180.png','icon-192.png','icon-512.png'];
self.addEventListener('install',e=>{e.waitUntil(caches.open(V).then(c=>c.addAll(CORE)).then(()=>self.skipWaiting()))});
self.addEventListener('activate',e=>{e.waitUntil(caches.keys().then(ks=>Promise.all(ks.filter(k=>k!==V&&k!==M).map(k=>caches.delete(k)))).then(()=>self.clients.claim()))});
self.addEventListener('fetch',e=>{
  const r=e.request;if(r.method!=='GET')return;
  const u=new URL(r.url);
  if(u.hostname==='api.anthropic.com')return;
  if(/(^|\.)googleapis\.com$/.test(u.hostname)&&u.hostname!=='fonts.googleapis.com')return; // Google sign-in and backup: never cached
  if(r.mode==='navigate'&&!/\/(index\.html)?$/.test(u.pathname))return; // other pages, such as privacy.html, must not replace the saved app
  if(r.mode==='navigate'){ // fresh when online, cached when offline
    e.respondWith(fetch(r.url,{cache:'no-cache',credentials:'same-origin'}).then(res=>{const cp=res.clone();caches.open(V).then(c=>c.put('index.html',cp));return res}).catch(()=>caches.match('index.html')));return}
  e.respondWith(caches.match(r).then(hit=>hit||fetch(r).then(res=>{if(res.status===200||res.type==='opaque'){const cp=res.clone();caches.open(MEDIA.test(u.pathname)?M:V).then(c=>c.put(r,cp)).catch(()=>{})}return res})));
});
