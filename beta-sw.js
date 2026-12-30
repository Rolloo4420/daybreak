/* Daybreak beta: opens without internet. It looks after beta.html only (its scope), and never changes or deletes what the live app has saved. */
const C='trial-beta-1',M='trial-media-1',MEDIA=/\/(voices|bells|beds|lines|fonts)\//,PAGE='beta.html',CORE=[PAGE,'beta-180.png','fonts/nunito.woff2','fonts/nunito-ext.woff2','fonts/arabic.woff2'];
self.addEventListener('install',e=>{e.waitUntil(caches.open(C).then(c=>Promise.all(CORE.map(u=>fetch(u,{cache:'no-cache'}).then(r=>{if(r.ok)return c.put(u,r);if(u===PAGE)throw Error('page')})))).then(()=>self.skipWaiting()))});
self.addEventListener('activate',e=>{e.waitUntil(caches.keys().then(ks=>Promise.all(ks.filter(k=>/^trial-/.test(k)&&k!==C&&k!==M).map(k=>caches.delete(k)))).then(()=>self.clients.claim()))});
self.addEventListener('fetch',e=>{
  const r=e.request;if(r.method!=='GET')return;const u=new URL(r.url);if(u.origin!==location.origin)return; // Google and Anthropic: never cached
  if(r.mode==='navigate'){ // fresh when online, saved when offline or when the connection is very slow
    const net=fetch(u.pathname,{cache:'no-cache',credentials:'same-origin'}).then(res=>{if(res.ok){const cp=res.clone();e.waitUntil(caches.open(C).then(c=>c.put(PAGE,cp)))}return res}),saved=()=>caches.open(C).then(c=>c.match(PAGE));
    e.respondWith(Promise.race([net,new Promise(ok=>setTimeout(()=>saved().then(ok),2500)).then(x=>x||net)]).catch(()=>saved().then(x=>x||Response.error())));return}
  const m=MEDIA.test(u.pathname);
  e.respondWith(caches.match(r).then(hit=>hit||fetch(r).then(res=>{if(res.status===200&&(m||/\.png$/.test(u.pathname))){const cp=res.clone();e.waitUntil(caches.open(m?M:C).then(c=>c.put(r,cp)).catch(()=>{}))}return res})));
});
