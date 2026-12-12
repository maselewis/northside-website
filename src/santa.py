"""Santa tracker pages: santa.html (public live map) and santa-driver.html (crew phone in the truck).

Location comes from /api/santa (Vercel Function, see api/santa.js).
SANTA_API: leave "" once the site is served from Vercel (same origin). While the public domain is still on
GitHub Pages, set it to the Vercel project's URL, e.g. "https://northside-xxxx.vercel.app".
"""

SANTA_API = ""
# Hidden until Northside decides to use it. False = no home banner, no Links button, santa.html not indexed
# or in the sitemap (still reachable by direct link for testing). Set True and rebuild to go public.
PUBLIC = False
STATION = (40.33559, -74.08247)  # 35 Springdale Ave


def api_js():
    return ('var API=(function(){var b=%r;if(!b||/vercel\\.app$|localhost$|127\\.0\\.0\\.1$/.test(location.hostname))b="";'
            'return b.replace(/\\/$/,"")+"/api/santa"})();' % SANTA_API)


LEAFLET = ('<link rel="stylesheet" href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css" integrity="sha256-p4NxAoJBhIIN+hmNHrzRCf9tD/miZyoHS5obTRR9BMY=" crossorigin="">'
           '<script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js" integrity="sha256-20nQCchB9co0qIjJZRGuk2/Z9VM+kNiyxNV1lvTlZBo=" crossorigin=""></script>')

PUBLIC_BODY = r'''
<main id="main" class="santa">
<canvas id="snow" aria-hidden="true"></canvas>
<section class="santa-head"><div class="wrap">
<div class="crumbs"><a href="./">Home</a> / Santa Tracker</div>
<h1>Track Santa On Northside’s Fire Truck</h1>
<p class="lede">Each December, Santa rides through Tinton Falls on a Northside truck. When he’s out, this map shows where he is right now.</p>
</div></section>
<div class="wrap santa-grid">
<div class="santa-mapwrap">
<div id="santa-map" role="region" aria-label="Map showing where Santa is"></div>
<div class="santa-maptools">
<button type="button" id="follow" class="st-btn" aria-pressed="true">Following Santa</button>
<button type="button" id="snowbtn" class="st-btn" aria-pressed="true">Snow: on</button>
</div>
</div>
<aside class="santa-side">
<div class="st-card st-status" id="status" aria-live="polite">
<div class="st-pill" id="pill"><i></i><span>Checking…</span></div>
<h2 id="headline">Looking for Santa…</h2>
<p id="sub" class="st-sub"></p>
<p id="note" class="st-note" hidden></p>
<dl class="st-stats" id="stats" hidden>
<div><dt>Updated</dt><dd id="age">–</dd></div>
<div><dt>Miles tonight</dt><dd id="miles">–</dd></div>
<div><dt>Speed</dt><dd id="speed">–</dd></div>
</dl>
<div class="st-countdown" id="countdown" hidden></div>
</div>
<div class="st-card">
<h3>How Close Is Santa?</h3>
<p class="st-small">Use your location or type your street. Your location stays on your phone and is never sent to us.</p>
<form id="near-form" class="st-near"><input id="near-q" type="text" placeholder="Your street, Tinton Falls" autocomplete="street-address" aria-label="Your street"><button class="btn btn-primary" type="submit">Go</button></form>
<button type="button" id="near-loc" class="st-link">Use my location</button>
<p id="near-out" class="st-near-out" aria-live="polite"></p>
<label class="st-jingle"><input type="checkbox" id="jingle"> <span>Jingle the bells when Santa is within
<select id="radius" aria-label="Distance"><option value="0.25">¼ mile</option><option value="0.5" selected>½ mile</option><option value="1">1 mile</option></select></span></label>
<p class="st-small" id="jingle-tip" hidden>Keep this page open. We’ll ring the bells and buzz your phone once when Santa gets close.</p>
</div>
<div class="st-card st-tips">
<h3>Wave Him Down</h3>
<ul><li>Bundle up and wait by the curb, not in the street.</li><li>Lights flashing and sirens? That’s Santa’s ride, not an emergency. Real calls always come first, so Santa may pause his route.</li><li>Want to say thanks? <a href="donate.html">Our annual fund drive</a> keeps the trucks rolling all year.</li></ul>
<button type="button" id="share" class="btn btn-outline">Share The Tracker</button>
</div>
</aside>
</div>
</main>'''

PUBLIC_JS = r'''<script>
(function(){
__API__
var ST=[__LAT__,__LNG__];
var $=function(i){return document.getElementById(i)};
var map=L.map("santa-map",{scrollWheelZoom:false,zoomControl:true}).setView(ST,14);
L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png",{maxZoom:19,attribution:'&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'}).addTo(map);
L.marker(ST,{icon:L.divIcon({className:"st-station",html:'<img src="images/northside-patch.png" alt="">',iconSize:[30,35],iconAnchor:[15,17]}),title:"Station 4"}).addTo(map).bindTooltip("Station 4");
var santa=null,glow=null,trailW=L.polyline([],{color:"#fff",weight:9,opacity:.95}).addTo(map),trailR=L.polyline([],{color:"#C8102E",weight:5,dashArray:"10 12",lineCap:"butt"}).addTo(map);
var fitted=false,you=null,youPos=null,follow=true,last=null,state="",jingled=false,anim=null;
function santaIcon(h){return L.divIcon({className:"st-santa",html:'<div class="st-santa-in"><span class="st-dir" style="transform:rotate('+(h==null?0:h)+'deg)'+(h==null?';opacity:0':'')+'"></span><b>🎅</b><em>🚒</em></div>',iconSize:[64,64],iconAnchor:[32,32]})}
function miles(a,b){var R=3958.8,r=Math.PI/180,x=(b[0]-a[0])*r,y=(b[1]-a[1])*r,h=Math.sin(x/2)*Math.sin(x/2)+Math.cos(a[0]*r)*Math.cos(b[0]*r)*Math.sin(y/2)*Math.sin(y/2);return 2*R*Math.asin(Math.sqrt(h))}
function ago(ms){var s=Math.max(0,Math.round(ms/1000));return s<10?"Just now":s<60?s+"s ago":Math.round(s/60)+"m ago"}
function moveTo(to){
  if(!santa){santa=L.marker(to,{icon:santaIcon(last&&last.pos.heading),zIndexOffset:1000,title:"Santa"}).addTo(map);return}
  var from=santa.getLatLng(),t0=performance.now(),dur=1500;cancelAnimationFrame(anim);
  (function step(t){var k=Math.min(1,(t-t0)/dur),e=k<.5?2*k*k:1-Math.pow(-2*k+2,2)/2;santa.setLatLng([from.lat+(to[0]-from.lat)*e,from.lng+(to[1]-from.lng)*e]);if(k<1)anim=requestAnimationFrame(step)})(t0);
}
function setPill(kind,text){var p=$("pill");p.className="st-pill st-"+kind;p.querySelector("span").textContent=text}
function countdown(){
  var now=new Date(new Date().toLocaleString("en-US",{timeZone:"America/New_York"})),y=now.getFullYear(),xm=new Date(y,11,25);
  if(now>new Date(y,11,26))xm=new Date(y+1,11,25);
  var d=Math.ceil((xm-now)/864e5),c=$("countdown");c.hidden=false;
  c.innerHTML=d<=0?"<b>Merry Christmas!</b> 🎄":"<b>"+d+"</b> sleep"+(d===1?"":"s")+" until Christmas";
}
function render(j){
  last=j;var note=$("note");
  if(j.note){note.hidden=false;note.textContent="📣 "+j.note}else note.hidden=true;
  if(j.live&&j.pos){
    var p=[j.pos.lat,j.pos.lng];
    if(state!=="live"){$("headline").textContent="Santa is out right now!";$("countdown").hidden=true}
    state="live";setPill("live","Live");$("stats").hidden=false;
    $("sub").textContent="Find him on the map. It updates every few seconds.";
    moveTo(p);if(santa)santa.setIcon(santaIcon(j.pos.heading));
    var tr=(j.trail||[]);trailW.setLatLngs(tr);trailR.setLatLngs(tr);
    var m=0;for(var i=1;i<tr.length;i++)m+=miles(tr[i-1],tr[i]);$("miles").textContent=m.toFixed(1)+" mi";
    $("speed").textContent=j.pos.speed!=null?Math.round(j.pos.speed*2.237)+" mph":"–";
    if(!fitted&&tr.length>1){fitted=true;map.fitBounds(L.latLngBounds(tr.concat([p])),{padding:[40,40],maxZoom:16})}else if(follow)map.panTo(p,{animate:true});
    near();
  }else{
    if(santa){map.removeLayer(santa);santa=null}trailW.setLatLngs([]);trailR.setLatLngs([]);$("stats").hidden=true;
    if(j.paused){state="paused";setPill("paused","Cocoa break");$("headline").textContent="Santa’s taking a quick break";$("sub").textContent="He’ll be back on the map soon. Keep this page open.";}
    else{state="off";setPill("off","Off duty");$("headline").textContent="Santa is back at the North Pole";
      $("sub").innerHTML='He’s not riding right now. Watch <a href="__FB__">Facebook</a> and <a href="__IG__">Instagram</a> for this year’s Santa run, then come back here to follow him live.';countdown()}
  }
  tick();
}
function tick(){if(last&&last.live&&last.pos)$("age").textContent=ago(Date.now()-(last._skew||0)-last.pos.ts)}
var timer=null;
function poll(){
  clearTimeout(timer);
  fetch(API,{cache:"no-store"}).then(function(r){return r.json()}).then(function(j){j._skew=Date.now()-(j.now||Date.now());render(j)})
  .catch(function(){render({live:false,error:true})})
  .finally(function(){timer=setTimeout(poll,document.hidden?60000:(state==="live"?5000:30000))});
}
document.addEventListener("visibilitychange",function(){if(!document.hidden)poll()});
setInterval(tick,1000);poll();
$("follow").addEventListener("click",function(){follow=!follow;this.setAttribute("aria-pressed",follow);this.textContent=follow?"Following Santa":"Follow Santa";if(follow&&santa)map.panTo(santa.getLatLng())});
map.on("dragstart",function(){if(follow){follow=false;var b=$("follow");b.setAttribute("aria-pressed",false);b.textContent="Follow Santa"}});
// how close
function near(){
  if(!youPos)return;var o=$("near-out");
  if(!(last&&last.live&&last.pos)){o.textContent="Santa isn’t out right now. We’ll show his distance once he is.";return}
  var d=miles(youPos,[last.pos.lat,last.pos.lng]),msg;
  msg=d<.15?"Santa is on your street! Get outside! 🔔":d<.5?"Santa is "+d.toFixed(1)+" mi away. Grab your coat!":d<1.5?"Santa is "+d.toFixed(1)+" mi away. He’s in the neighborhood.":"Santa is "+d.toFixed(1)+" mi away.";
  o.textContent=msg;
  if($("jingle").checked&&!jingled&&d<=+$("radius").value){jingled=true;bells();if(navigator.vibrate)navigator.vibrate([200,100,200,100,400]);
    if(window.Notification&&Notification.permission==="granted")try{new Notification("Santa is close!",{body:msg,icon:"images/favicon-192.png"})}catch(e){}}
}
function setYou(p,label){youPos=p;if(you)map.removeLayer(you);you=L.circleMarker(p,{radius:9,color:"#24324A",weight:3,fillColor:"#fff",fillOpacity:1}).addTo(map).bindTooltip(label||"You");near()}
$("near-loc").addEventListener("click",function(){if(!navigator.geolocation){$("near-out").textContent="Your browser can’t share its location.";return}
  $("near-out").textContent="Finding you…";navigator.geolocation.getCurrentPosition(function(p){setYou([p.coords.latitude,p.coords.longitude],"You")},function(){$("near-out").textContent="Location wasn’t shared. Type your street instead."},{timeout:10000})});
$("near-form").addEventListener("submit",function(e){e.preventDefault();var q=$("near-q").value.trim();if(!q)return;$("near-out").textContent="Searching…";
  fetch("https://nominatim.openstreetmap.org/search?format=json&limit=1&countrycodes=us&q="+encodeURIComponent(/\bnj\b|new jersey|\d{5}/i.test(q)?q:q+", Tinton Falls, NJ"),{headers:{"Accept-Language":"en"}})
  .then(function(r){return r.json()}).then(function(j){if(!j.length){$("near-out").textContent="We couldn’t find that street. Try adding the town.";return}setYou([+j[0].lat,+j[0].lon],"Your street")})
  .catch(function(){$("near-out").textContent="Street search isn’t working right now. Try “Use my location.”"})});
$("jingle").addEventListener("change",function(){jingled=false;$("jingle-tip").hidden=!this.checked;if(this.checked){bells(true);if(window.Notification&&Notification.permission==="default")Notification.requestPermission()}});
$("radius").addEventListener("change",function(){jingled=false});
// sleigh bells, made with Web Audio (no sound file)
var ac=null;function bells(quiet){try{ac=ac||new (window.AudioContext||window.webkitAudioContext)();if(ac.state==="suspended")ac.resume();
  var n=quiet?3:14;for(var i=0;i<n;i++){var t=ac.currentTime+i*.11+(Math.random()*.03);[2637,3520,4186].forEach(function(f,k){var o=ac.createOscillator(),g=ac.createGain();o.type="sine";o.frequency.value=f*(1+Math.random()*.01);
  g.gain.setValueAtTime(0,t);g.gain.linearRampToValueAtTime((quiet?.03:.08)/(k+1),t+.005);g.gain.exponentialRampToValueAtTime(.0001,t+.35);o.connect(g).connect(ac.destination);o.start(t);o.stop(t+.4)})}}catch(e){}}
// share
$("share").addEventListener("click",function(){var d={title:"Track Santa with Northside",text:"Santa is riding through Tinton Falls on a Northside fire truck. Follow him live:",url:location.href.split("?")[0]};
  if(navigator.share)navigator.share(d).catch(function(){});else if(navigator.clipboard)navigator.clipboard.writeText(d.url).then(function(){$("share").textContent="Link copied!"})});
// snow
var cv=$("snow"),cx=cv.getContext("2d"),flakes=[],snowOn=!matchMedia("(prefers-reduced-motion: reduce)").matches;
function size(){cv.width=innerWidth;cv.height=innerHeight}size();addEventListener("resize",size);
for(var i=0;i<90;i++)flakes.push({x:Math.random(),y:Math.random(),r:1+Math.random()*2.6,s:.3+Math.random()*.9,w:Math.random()*6});
function snow(){cx.clearRect(0,0,cv.width,cv.height);if(snowOn){cx.fillStyle="rgba(255,255,255,.9)";flakes.forEach(function(f){f.y+=f.s/cv.height*1.6;f.w+=.01;if(f.y>1){f.y=-.02;f.x=Math.random()}
  cx.beginPath();cx.arc(f.x*cv.width+Math.sin(f.w)*12,f.y*cv.height,f.r,0,6.283);cx.fill()})}requestAnimationFrame(snow)}snow();
function snowLabel(){var b=$("snowbtn");b.setAttribute("aria-pressed",snowOn);b.textContent="Snow: "+(snowOn?"on":"off")}snowLabel();
$("snowbtn").addEventListener("click",function(){snowOn=!snowOn;snowLabel()});
})();
</script>'''

DRIVER_HTML = r'''<!doctype html>
<html lang="en"><head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<meta name="robots" content="noindex,nofollow">
<title>Santa Run Driver | Northside</title>
<link rel="icon" href="images/favicon-32.png" type="image/png">
<link href="https://fonts.googleapis.com/css2?family=DM+Sans:opsz,wght@9..40,400;9..40,500;9..40,700&display=swap" rel="stylesheet">
<meta name="theme-color" content="#24324A">
<style>
:root{--brick:#A63A2E;--navy:#24324A;--tint:#F6E9E1;--green:#1F7A4D}
*{box-sizing:border-box}body{margin:0;font:400 17px/1.5 "DM Sans",system-ui,sans-serif;background:var(--navy);color:#fff;min-height:100vh;padding:env(safe-area-inset-top) 0 env(safe-area-inset-bottom)}
.w{max-width:480px;margin:0 auto;padding:20px}
h1{font-size:26px;margin:8px 0 4px}p{margin:.4em 0}.muted{color:#C9D1DE;font-size:15px}
.card{background:#fff;color:#2B2B2B;border-radius:20px;padding:20px;margin:16px 0}
input,select{width:100%;font:inherit;padding:14px;border-radius:12px;border:1.5px solid #ccc;margin:6px 0}
button{width:100%;font-family:inherit;font-weight:700;font-size:18px;line-height:1;padding:18px;border-radius:14px;border:0;margin:6px 0;cursor:pointer}
.go{background:var(--green);color:#fff;font-size:22px;padding:24px}.stop{background:var(--brick);color:#fff}
.pause{background:#F2B233;color:#2B2B2B}.ghost{background:var(--tint);color:var(--navy)}
.row{display:grid;grid-template-columns:1fr 1fr;gap:8px}
.big{font-size:20px;font-weight:700}.live{display:inline-flex;align-items:center;gap:8px}
.dot{width:12px;height:12px;border-radius:50%;background:#aaa}.on .dot{background:#2ECC71;box-shadow:0 0 0 0 rgba(46,204,113,.7);animation:p 1.6s infinite}
.paused .dot{background:#F2B233}@keyframes p{70%{box-shadow:0 0 0 12px rgba(46,204,113,0)}100%{box-shadow:0 0 0 0 rgba(46,204,113,0)}}
dl{display:grid;grid-template-columns:auto 1fr;gap:4px 14px;margin:12px 0 0;font-size:15px}dt{color:#6B6460}dd{margin:0;font-weight:500}
.err{color:var(--brick);font-weight:700}.ok{color:var(--green);font-weight:700}.chips{display:flex;flex-wrap:wrap;gap:6px;margin:6px 0}
.chips button{width:auto;font-size:14px;padding:10px 12px;background:var(--tint);color:var(--navy);margin:0}
[hidden]{display:none!important}
</style></head><body><div class="w">
<h1>🎅 Santa Run Driver</h1>
<p class="muted">This phone becomes Santa’s location on the public tracker. Only use it in the truck.</p>

<div class="card" id="login">
<label for="pin" class="big">Crew PIN</label>
<input id="pin" type="password" inputmode="numeric" autocomplete="off" placeholder="Enter PIN">
<button class="ghost" id="unlock">Unlock</button>
<p id="login-err" class="err" hidden></p>
</div>

<div id="panel" hidden>
<div class="card">
<div class="live big" id="state"><span class="dot"></span><span id="state-t">Not sharing</span></div>
<dl><dt>Last sent</dt><dd id="sent">–</dd><dt>GPS accuracy</dt><dd id="acc">–</dd><dt>Updates</dt><dd id="count">0</dd><dt>Screen</dt><dd id="wake">–</dd></dl>
<p id="err" class="err" hidden></p>
</div>
<button class="go" id="start">Start Santa Run</button>
<div class="row" id="running" hidden><button class="pause" id="pause">Cocoa Break</button><button class="stop" id="end">End Run</button></div>
<div class="card">
<p class="big" style="margin-top:0">Message On The Tracker</p>
<div class="chips"><button data-n="Santa is on his way! 🎄">On our way</button><button data-n="Santa is stopping to say hi! 👋">Stopping</button><button data-n="Santa is heading back to the firehouse. Merry Christmas!">Heading back</button><button data-n="">Clear</button></div>
<input id="note" maxlength="120" placeholder="e.g. Heading down Hance Rd next!">
<button class="ghost" id="send-note">Post Message</button>
</div>
<p class="muted">Tips: plug the phone in and leave this page open on screen. If you get a real call, tap Cocoa Break. That hides Santa’s location until you resume. The location clears itself 10 minutes after the last update.</p>
</div>
</div>
<script>
(function(){
__API__
var $=function(i){return document.getElementById(i)};
var pin=sessionStorage.getItem("santaPin")||"",watch=null,paused=false,lastSent=0,lastPos=null,latest=null,pending=null,count=0,lock=null,inflight=false;
function call(method,body){return fetch(API,{method:method,headers:{"Content-Type":"application/json","x-santa-pin":pin},body:body?JSON.stringify(body):undefined}).then(function(r){return r.json().then(function(j){if(!r.ok)throw new Error(j.error||("Error "+r.status));return j})})}
function err(m,ok){var e=$("err");e.hidden=!m;e.textContent=m||"";e.className=ok?"ok":"err"}
function unlock(){call("POST",{check:true}).then(function(){sessionStorage.setItem("santaPin",pin);$("login").hidden=true;$("panel").hidden=false})
  .catch(function(e){$("login-err").hidden=false;$("login-err").textContent=e.message==="Wrong PIN"?"That PIN didn’t work.":"Can’t reach the server: "+e.message;sessionStorage.removeItem("santaPin")})}
$("unlock").onclick=function(){pin=$("pin").value.trim();unlock()};$("pin").onkeydown=function(e){if(e.key==="Enter")$("unlock").click()};
if(pin)unlock();
function setState(cls,t){$("state").className="live big "+cls;$("state-t").textContent=t}
function d(a,b){var R=6371000,r=Math.PI/180,x=(b[0]-a[0])*r,y=(b[1]-a[1])*r,h=Math.sin(x/2)*Math.sin(x/2)+Math.cos(a[0]*r)*Math.cos(b[0]*r)*Math.sin(y/2)*Math.sin(y/2);return 2*R*Math.asin(Math.sqrt(h))}
function send(){
  if(!pending||inflight||paused)return;var p=pending;pending=null;inflight=true;
  call("POST",p).then(function(){lastSent=Date.now();lastPos=[p.lat,p.lng];count++;$("count").textContent=count;err("")})
  .catch(function(e){err("Not sent: "+e.message+". Will keep trying.");pending=pending||p}).finally(function(){inflight=false})}
function onPos(g){
  var c=g.coords,p={lat:c.latitude,lng:c.longitude,acc:Math.round(c.accuracy),speed:c.speed,heading:(c.heading!=null&&!isNaN(c.heading))?c.heading:null};
  $("acc").textContent="±"+p.acc+" m";
  latest=p;var moved=lastPos?d(lastPos,[p.lat,p.lng]):1e9;
  if(!paused&&Date.now()-lastSent>=8000&&moved>15){pending=p;send()}
}
// heartbeat: resend every 30 s even when parked so the tracker doesn't look stale
setInterval(function(){if(lastSent)$("sent").textContent=Math.round((Date.now()-lastSent)/1000)+" sec ago";
  if(watch!==null&&!paused&&latest&&Date.now()-lastSent>=30000)pending=latest;send()},1000);
function wake(){if(!("wakeLock" in navigator)){$("wake").textContent="Keep it on manually";return}
  navigator.wakeLock.request("screen").then(function(l){lock=l;$("wake").textContent="Kept on";l.addEventListener("release",function(){$("wake").textContent="May sleep"})}).catch(function(){$("wake").textContent="Keep it on manually"})}
document.addEventListener("visibilitychange",function(){if(!document.hidden&&watch!==null)wake()});
function start(){
  if(!navigator.geolocation){err("This phone can’t share location.");return}
  paused=false;lastSent=0;lastPos=null;latest=null;
  watch=navigator.geolocation.watchPosition(onPos,function(e){err(e.code===1?"Location permission was denied. Allow it in your browser settings.":"GPS problem: "+e.message)},{enableHighAccuracy:true,maximumAge:3000,timeout:20000});
  wake();setState("on","Sharing live");$("start").hidden=true;$("running").hidden=false;$("pause").textContent="Cocoa Break";
}
$("start").onclick=start;
$("pause").onclick=function(){
  if(!paused){paused=true;pending=null;call("POST",{paused:true}).catch(function(e){err(e.message)});setState("paused","On break (hidden)");this.textContent="Resume Run"}
  else{paused=false;lastSent=0;lastPos=null;setState("on","Sharing live");this.textContent="Cocoa Break"}};
$("end").onclick=function(){if(!confirm("End the Santa run and clear the map?"))return;
  if(watch!==null)navigator.geolocation.clearWatch(watch);watch=null;paused=false;if(lock)lock.release();
  call("DELETE").then(function(){setState("","Run ended");err("")}).catch(function(e){err(e.message)});$("start").hidden=false;$("running").hidden=true};
function note(n){if(!paused&&!lastPos){err("Start the run first. Messages show while Santa is on the map.");return}
  call("POST",Object.assign({note:n},paused?{paused:true}:{lat:lastPos[0],lng:lastPos[1]})).then(function(){$("note").value="";err(n?"Message posted.":"Message cleared.",true)}).catch(function(e){err(e.message)})}
$("send-note").onclick=function(){note($("note").value.trim())};
document.querySelectorAll("[data-n]").forEach(function(b){b.onclick=function(){note(b.getAttribute("data-n"))}});
})();
</script></body></html>'''


def build(HEAD, nav, FOOTER, OUT, FB, IG, DESC):
    api = api_js()
    js = (PUBLIC_JS.replace("__API__", api).replace("__LAT__", str(STATION[0])).replace("__LNG__", str(STATION[1]))
          .replace("__FB__", FB).replace("__IG__", IG))
    head = HEAD.format(title="Santa Tracker | Northside Engine Company No. 4",
                       desc="Follow Santa live as he rides through Tinton Falls on a Northside Engine Co. No. 4 fire truck.")
    if not PUBLIC:
        head = head.replace("</head>", '<meta name="robots" content="noindex,nofollow"></head>')
    (OUT / "santa.html").write_text(head + LEAFLET + nav("santa.html") + PUBLIC_BODY + FOOTER + js + "</body></html>")
    (OUT / "santa-driver.html").write_text(DRIVER_HTML.replace("__API__", api))
