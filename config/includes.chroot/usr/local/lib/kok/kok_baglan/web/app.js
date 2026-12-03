"use strict";
const $ = (s) => document.querySelector(s);
const $$ = (s) => [...document.querySelectorAll(s)];
let ws = null, moduller = {}, yeniden = 1000, aktifSekme = "ana", bildirimler = [];

const DECK = [["ses_azalt", "Ses −"], ["ses_art", "Ses +"], ["sessiz", "Sessiz"], ["mikrofon", "Mikrofon"],
  ["onceki", "⏮"], ["oynat", "⏯"], ["sonraki", "⏭"], ["masaustu", "Masaüstü"],
  ["pencere", "Alt+Tab"], ["tam_ekran", "Tam ekran"], ["goruntu", "Ekran görüntüsü"], ["kilitle", "Kilitle"],
  ["parlaklik_azalt", "Parlaklık −"], ["parlaklik_art", "Parlaklık +"], ["ekran_kapat", "Ekranı kapat"], ["uyut", "Uyut"]];

function el(etiket, ozellik = {}, ...cocuk) {
  const e = document.createElement(etiket);
  for (const [k, v] of Object.entries(ozellik)) { if (k === "metin") e.textContent = v; else if (k === "sinif") e.className = v; else e.setAttribute(k, v); }
  cocuk.forEach((c) => e.append(c));
  return e;
}
function boyut(b) { return b < 1024 ? b + " B" : b < 1048576 ? (b / 1024).toFixed(1) + " KB" : b < 1073741824 ? (b / 1048576).toFixed(1) + " MB" : (b / 1073741824).toFixed(2) + " GB"; }
function saat(z) { return new Date(z * 1000).toLocaleTimeString("tr-TR", { hour: "2-digit", minute: "2-digit" }); }
async function api(yol, secenek) {
  const r = await fetch(yol, Object.assign({ credentials: "same-origin" }, secenek));
  if (r.status === 401) { goster("eslesme"); throw new Error("eşleşme gerekli"); }
  return r;
}
function gonder(o) { if (ws && ws.readyState === 1) ws.send(JSON.stringify(o)); }

// ── Eşleşme ──
function goster(ne) {
  $("#eslesme").hidden = ne !== "eslesme";
  $("#uygulama").hidden = ne !== "uygulama";
}
async function baslat() {
  const b = await (await fetch("/api/bilgi", { credentials: "same-origin" })).json();
  $("#bilgisayarAd").textContent = b.ad;
  if (b.eslesmis) { moduller = b.moduller; goster("uygulama"); sekmeGoster(aktifSekme); baglan(); }
  else goster("eslesme");
}
$("#cihazad").value = (/iPhone/.test(navigator.userAgent) ? "iPhone" : /iPad/.test(navigator.userAgent) ? "iPad" : /Android/.test(navigator.userAgent) ? "Android telefon" : "Tarayıcı");
$("#eslestirDugme").onclick = async () => {
  $("#eslestirHata").textContent = "";
  const r = await fetch("/api/eslestir", { method: "POST", credentials: "same-origin",
    body: JSON.stringify({ kod: $("#kod").value, ad: $("#cihazad").value }) });
  if (r.ok) baslat(); else $("#eslestirHata").textContent = (await r.json()).hata || "Eşleşme başarısız.";
};
$("#kod").addEventListener("keydown", (e) => { if (e.key === "Enter") $("#eslestirDugme").click(); });
$("#cikisDugme").onclick = async () => {
  if (!confirm("Bu cihazın eşleşmesi kaldırılsın mı?")) return;
  await fetch("/api/cikis", { method: "POST", credentials: "same-origin" });
  if (ws) ws.close(); goster("eslesme");
};

// ── WebSocket ──
function baglan() {
  if (ws && ws.readyState <= 1) return;
  ws = new WebSocket("wss://" + location.host + "/ws"); ws.binaryType = "arraybuffer";
  ws.onopen = () => { yeniden = 1000; durum(true); };
  ws.onclose = () => { durum(false); if (ikinciAcikmi) ikinciKapandi(); setTimeout(async () => {
    const r = await fetch("/api/bilgi", { credentials: "same-origin" }).then((x) => x.json()).catch(() => null);
    if (r && !r.eslesmis) goster("eslesme"); else if (r) baglan(); else setTimeout(baglan, yeniden);
    yeniden = Math.min(yeniden * 2, 15000); }, yeniden); };
  ws.onmessage = (e) => { if (typeof e.data === "string") mesaj(JSON.parse(e.data)); else sesCal(e.data); };
}
function durum(acik) { $("#durumNokta").classList.toggle("acik", acik); $("#durumYazi").textContent = acik ? "bağlı" : "bağlantı koptu, yeniden deneniyor…"; }
function mesaj(m) {
  if (m.t === "merhaba") {
    moduller = m.moduller; $("#bilgisayarAd").textContent = m.ad; sekmeGoster(aktifSekme);
    if (m.pano != null) $("#panoMetin").value = m.pano;
    panoResim(m.pano_resim);
    $("#birakListe").replaceChildren(); (m.birak || []).forEach(birakEkle); sesGuncelle(m.ses); dosyalariYukle();
  } else if (m.t === "moduller") { moduller = m.moduller; sekmeGoster(aktifSekme); }
  else if (m.t === "pano") { $("#panoMetin").value = m.v; }
  else if (m.t === "pano_resim") panoResim(m.h);
  else if (m.t === "dosya") dosyalariYukle();
  else if (m.t === "birak") { birakEkle(m.k); if (aktifSekme !== "birak" && document.hidden) telefonBildirimi("Bırak: " + m.k.ad, m.k.v); }
  else if (m.t === "bildirim") bildirimEkle(m);
  else if (m.t === "deck_sonuc") sesGuncelle(m.ses);
  else if (m.t === "ses_bilgi") { sesHiz = m.rate; sesKanal = m.kanal; $("#sesDurum").textContent = "çalıyor"; }
  else if (m.t === "ikinci_bilgi") ikinciAcildi(m);
  else if (m.t === "ikinci_hata") { if (!ikinciAcikmi) $("#ikinciDurum").textContent = m.mesaj; else alert(m.mesaj); if (!ikinciAcikmi) ikinciKapandi(); }
  else if (m.t === "mikrofon_bilgi") $("#mikDurum").textContent = "açık – bilgisayarda “Kök-Telefon-Mikrofonu”";
  else if (m.t === "mikrofon_hata") { mikDurdur(false); $("#mikDurum").textContent = m.mesaj; }
  else if (m.t === "kamera_bilgi") $("#kamDurum").textContent = "gönderiliyor";
  else if (m.t === "kamera_hata") { kamDurdur(false); $("#kamDurum").textContent = m.mesaj; }
  else if (m.t === "ses_hata") { sesDurdur(false); $("#sesDurum").textContent = m.mesaj; }
}

// ── Sekmeler ──
function sekmeGoster(ad) {
  aktifSekme = ad;
  $$("nav button").forEach((b) => b.classList.toggle("aktif", b.dataset.s === ad));
  $$(".sekme").forEach((s) => (s.hidden = s.id !== "s-" + ad));
  $("#kumandaKapali").hidden = !!moduller.uzaktan; $("#kumandaIcerik").hidden = !moduller.uzaktan;
  $("#ekranKapali").hidden = !!moduller.ekran; $("#ekranIcerik").hidden = !moduller.ekran;
  $("#ikinciKapali").hidden = !!moduller.ikinci; $("#ikinciIcerik").hidden = !moduller.ikinci;
  const ir = $("#ikinciResim");
  if (aktifSekme !== "ikinci" && ir.getAttribute("src")) ir.removeAttribute("src");
  else if (aktifSekme === "ikinci" && ikinciAcikmi && !ir.getAttribute("src")) ir.src = ikinciUrl();
  const medya = !!(moduller.mikrofon || moduller.kamera);
  $("#medyaKapali").hidden = medya; $("#medyaIcerik").hidden = !medya;
  if (!moduller.mikrofon && mikAkis) mikDurdur(false); if (!moduller.kamera && kamAkis) kamDurdur(false);
  $("#sesKapali").hidden = !!moduller.ses; $("#sesIcerik").hidden = !moduller.ses; if (!moduller.ses && sesAc) sesDurdur(false);
  const r = $("#ekranResim");
  if (ad === "ekran" && moduller.ekran) {
    const url = "/ekran.mjpg?g=1280&k=" + $("#ekranKalite").value + "&f=" + $("#ekranHiz").value;
    if (!r.src.endsWith(url)) r.src = url;
  } else if (r.getAttribute("src")) r.removeAttribute("src");
}
$$("nav button").forEach((b) => (b.onclick = () => sekmeGoster(b.dataset.s)));
["ekranKalite", "ekranHiz"].forEach((i) => ($("#" + i).onchange = () => { $("#ekranResim").removeAttribute("src"); sekmeGoster("ekran"); }));
$("#tamEkran").onclick = () => { const r = $("#ekranResim"); (r.requestFullscreen || r.webkitRequestFullscreen || (() => {})).call(r); };

// ── Ana: deck, ses, bildirim ──
DECK.forEach(([a, e]) => $("#deckIzgara").append(el("button", { metin: e, "data-a": a })));
$("#deckIzgara").onclick = (e) => {
  const a = e.target.dataset.a; if (!a) return;
  if (a === "uyut" && !confirm("Bilgisayar uyutulsun mu?")) return;
  gonder({ t: "deck", a }); if (navigator.vibrate) navigator.vibrate(15);
};
$("#sesKaydirici").oninput = (e) => gonder({ t: "deck", a: "ses_ayarla", v: +e.target.value });
function sesGuncelle(s) { if (s && document.activeElement !== $("#sesKaydirici")) $("#sesKaydirici").value = s.v; }
$("#bildirimGonder").onclick = () => { const v = $("#bildirimMetin").value.trim(); if (v) { gonder({ t: "bildirim", baslik: "Telefon", metin: v }); $("#bildirimMetin").value = ""; } };
function bildirimEkle(m) {
  bildirimler.unshift(m); bildirimler = bildirimler.slice(0, 30);
  $("#bildirimListe").replaceChildren(...bildirimler.map((b) => el("li", {}, el("span", { sinif: "ad" }, el("b", { metin: b.baslik || b.uygulama }), el("br"), document.createTextNode(b.metin || "")), el("small", { sinif: "soluk", metin: saat(b.z) }))));
  telefonBildirimi(b_baslik(m), m.metin);
}
const b_baslik = (m) => (m.uygulama ? m.uygulama + ": " : "") + (m.baslik || "");
function telefonBildirimi(b, m) {
  if (!$("#telefonBildirim").checked || !("Notification" in window) || Notification.permission !== "granted") return;
  const sec = { body: m, icon: "/ikon.png", tag: "kok" };
  if ("serviceWorker" in navigator) navigator.serviceWorker.ready.then((r) => r.showNotification(b, sec)).catch(() => { try { new Notification(b, sec); } catch (e) {} });
  else try { new Notification(b, sec); } catch (e) {}
}
$("#telefonBildirim").onchange = (e) => { if (e.target.checked && "Notification" in window) Notification.requestPermission().then((p) => { if (p !== "granted") e.target.checked = false; }); };

// ── Ses (bilgisayar → telefon) ──
let ac = null, sesAc = false, sonraki = 0, sesHiz = 32000, sesKanal = 2;
async function sesBaslat() {
  if (!ac) ac = new (window.AudioContext || window.webkitAudioContext)();
  await ac.resume(); sonraki = 0; sesAc = true; gonder({ t: "ses", d: true });
  $("#sesDugme").textContent = "Sesi durdur"; $("#sesDurum").textContent = "bağlanıyor…";
}
function sesDurdur(bildir = true) {
  sesAc = false; if (bildir) gonder({ t: "ses", d: false });
  $("#sesDugme").textContent = "Sesi dinle"; $("#sesDurum").textContent = "kapalı";
}
function sesCal(tampon) {
  if (!sesAc || !ac) return;
  const v = new Int16Array(tampon), kare = Math.floor(v.length / sesKanal);
  if (!kare) return;
  const b = ac.createBuffer(sesKanal, kare, sesHiz);
  for (let k = 0; k < sesKanal; k++) { const c = b.getChannelData(k); for (let i = 0; i < kare; i++) c[i] = v[i * sesKanal + k] / 32768; }
  const s = ac.createBufferSource(); s.buffer = b; s.connect(ac.destination);
  const simdi = ac.currentTime;
  if (sonraki < simdi + 0.03 || sonraki > simdi + 0.7) sonraki = simdi + 0.15;   // tampon boşaldı ya da gecikme biriktiyse yeniden hizala
  s.start(sonraki); sonraki += kare / sesHiz;
}
$("#sesDugme").onclick = () => (sesAc ? sesDurdur() : sesBaslat());

// ── İkinci masaüstü (sanal ekran) ──
let ikinciAcikmi = false, ikinciBoyutu = [1280, 720];
const IK_ADLAR = { terminal: "Terminal", dosyalar: "Dosyalar", tarayici: "Tarayıcı", metin: "Metin", hesap: "Hesap" };
const ikinciUrl = () => "/ikinci.mjpg?g=1280&k=55&f=10&r=" + Date.now();
function ikinciBoyutSec() {
  const v = $("#ikinciBoyut").value; if (v !== "auto") return v.split("x").map(Number);
  const w = Math.max(screen.width, screen.height), h = Math.min(screen.width, screen.height);
  const o = Math.min(1, 1920 / w, 1200 / h); return [Math.max(640, Math.round((w * o) / 2) * 2), Math.max(480, Math.round((h * o) / 2) * 2)];
}
$("#ikinciDugme").onclick = () => {
  if (ikinciAcikmi) { gonder({ t: "ikinci", d: false }); ikinciKapandi(); return; }
  const [w, h] = ikinciBoyutSec(); $("#ikinciDurum").textContent = "açılıyor…"; gonder({ t: "ikinci", d: true, w, h });
};
function ikinciAcildi(m) {
  ikinciAcikmi = true; ikinciBoyutu = [m.w, m.h]; $("#ikinciDugme").textContent = "Durdur"; $("#ikinciDurum").textContent = m.w + "×" + m.h;
  $("#ikinciAraclar").hidden = false;
  $("#ikinciUyg").replaceChildren(...(m.uygulamalar || []).map((a) => el("button", { metin: IK_ADLAR[a] || a, "data-uyg": a })));
  $("#ikinciResim").src = ikinciUrl();
}
function ikinciKapandi() {
  ikinciAcikmi = false; $("#ikinciDugme").textContent = "Başlat"; $("#ikinciDurum").textContent = "kapalı";
  $("#ikinciAraclar").hidden = true; $("#ikinciResim").removeAttribute("src");
}
$("#ikinciUyg").onclick = (e) => { const a = e.target.dataset.uyg; if (a) gonder({ t: "ikinci_uygulama", a }); };
$$("[data-ik]").forEach((b) => (b.onclick = () => gonder({ t: "tus", v: b.dataset.ik, ek: 1 })));
$("#ikinciGonder").onclick = () => { const v = $("#ikinciYaz").value; if (v) { gonder({ t: "yaz", v, ek: 1 }); $("#ikinciYaz").value = ""; } };
(function () {
  const r = $("#ikinciResim"); let t0 = 0, uzun = null, basladi = null, hareket = 0;
  const kon = (t) => { const b = r.getBoundingClientRect(); return [(t.clientX - b.left) / b.width, (t.clientY - b.top) / b.height]; };
  r.addEventListener("touchstart", (e) => { e.preventDefault(); const t = e.touches[0]; basladi = kon(t); hareket = 0; t0 = Date.now();
    gonder({ t: "mutlak", x: basladi[0], y: basladi[1], ek: 1 }); uzun = setTimeout(() => { uzun = null; gonder({ t: "tikla", d: "sag", ek: 1 }); basladi = null; }, 600); }, { passive: false });
  r.addEventListener("touchmove", (e) => { e.preventDefault(); const k = kon(e.touches[0]); if (basladi) { hareket += Math.abs(k[0] - basladi[0]) + Math.abs(k[1] - basladi[1]); }
    if (hareket > 0.01 && uzun) { clearTimeout(uzun); uzun = null; } gonder({ t: "mutlak", x: k[0], y: k[1], ek: 1 }); }, { passive: false });
  r.addEventListener("touchend", (e) => { e.preventDefault(); if (uzun) { clearTimeout(uzun); uzun = null; if (hareket < 0.03 && Date.now() - t0 < 500) gonder({ t: "tikla", d: "sol", ek: 1 }); } }, { passive: false });
  r.addEventListener("click", (e) => { if (e.sourceCapabilities && e.sourceCapabilities.firesTouchEvents) return; const k = kon(e); gonder({ t: "mutlak", x: k[0], y: k[1], ek: 1 }); setTimeout(() => gonder({ t: "tikla", d: "sol", ek: 1 }), 50); });
})();

// ── Telefon mikrofonu ve kamerası → bilgisayar ──
// İkili mesaj biçimi: ilk bayt 1 = mikrofon PCM (16 kHz, mono, s16le), 2 = kamera JPEG karesi
let mikAkis = null, mikCtx = null, kamAkis = null, kamZaman = null;
const medyaHata = (e) => (e && e.name === "NotAllowedError" ? "izin verilmedi (tarayıcı ayarlarından izin verin)" : e && e.name === "NotFoundError" ? "aygıt bulunamadı" : !window.isSecureContext ? "güvenli bağlantı gerekli (HTTPS + CA)" : String((e && e.message) || e));
async function mikBaslat() {
  if (!moduller.mikrofon) { $("#mikDurum").textContent = "bilgisayarda kapalı"; return; }
  try {
    mikAkis = await navigator.mediaDevices.getUserMedia({ audio: { echoCancellation: true, noiseSuppression: true, channelCount: 1 } });
  } catch (e) { $("#mikDurum").textContent = medyaHata(e); return; }
  mikCtx = new (window.AudioContext || window.webkitAudioContext)(); await mikCtx.resume();
  const kaynak = mikCtx.createMediaStreamSource(mikAkis), isl = mikCtx.createScriptProcessor(2048, 1, 1), sessiz = mikCtx.createGain(); sessiz.gain.value = 0;
  const oran = mikCtx.sampleRate / 16000;
  isl.onaudioprocess = (e) => {
    if (!ws || ws.readyState !== 1 || ws.bufferedAmount > 200000) return;
    const g = e.inputBuffer.getChannelData(0), n = Math.floor(g.length / oran), u = new Uint8Array(1 + 2 * n), dv = new DataView(u.buffer); u[0] = 1;
    for (let i = 0; i < n; i++) { let t = 0, a = Math.floor(i * oran), b = Math.max(a + 1, Math.floor((i + 1) * oran)); for (let k = a; k < b && k < g.length; k++) t += g[k]; t /= b - a; dv.setInt16(1 + 2 * i, Math.max(-1, Math.min(1, t)) * 32767, true); }
    ws.send(u);
  };
  kaynak.connect(isl); isl.connect(sessiz); sessiz.connect(mikCtx.destination);
  gonder({ t: "mikrofon", d: true }); $("#mikDugme").textContent = "Mikrofonu durdur"; $("#mikDurum").textContent = "bağlanıyor…";
}
function mikDurdur(bildir = true) {
  if (bildir) gonder({ t: "mikrofon", d: false });
  if (mikAkis) mikAkis.getTracks().forEach((t) => t.stop()); mikAkis = null;
  if (mikCtx) mikCtx.close().catch(() => {}); mikCtx = null;
  $("#mikDugme").textContent = "Mikrofonu bilgisayara gönder"; $("#mikDurum").textContent = "kapalı";
}
$("#mikDugme").onclick = () => (mikAkis ? mikDurdur() : mikBaslat());
async function kamBaslat() {
  if (!moduller.kamera) { $("#kamDurum").textContent = "bilgisayarda kapalı"; return; }
  try {
    kamAkis = await navigator.mediaDevices.getUserMedia({ video: { facingMode: $("#kamYon").value, width: { ideal: 1280 }, height: { ideal: 720 } }, audio: false });
  } catch (e) { $("#kamDurum").textContent = medyaHata(e); return; }
  const v = $("#kamOnizleme"); v.srcObject = kamAkis; v.hidden = false; await v.play().catch(() => {});
  const cv = document.createElement("canvas"), cx = cv.getContext("2d"); let mesgul = false;
  gonder({ t: "kamera", d: true }); $("#kamDugme").textContent = "Kamerayı durdur"; $("#kamDurum").textContent = "bağlanıyor…";
  kamZaman = setInterval(() => {
    if (mesgul || !ws || ws.readyState !== 1 || ws.bufferedAmount > 400000 || !v.videoWidth) return;
    const oran = Math.min(1, 960 / v.videoWidth); cv.width = Math.round(v.videoWidth * oran); cv.height = Math.round(v.videoHeight * oran);
    cx.drawImage(v, 0, 0, cv.width, cv.height); mesgul = true;
    cv.toBlob(async (b) => { try { if (b && ws.readyState === 1) { const a = new Uint8Array(await b.arrayBuffer()), u = new Uint8Array(1 + a.length); u[0] = 2; u.set(a, 1); ws.send(u); } } finally { mesgul = false; } }, "image/jpeg", 0.6);
  }, 100);
}
function kamDurdur(bildir = true) {
  if (bildir) gonder({ t: "kamera", d: false });
  clearInterval(kamZaman); if (kamAkis) kamAkis.getTracks().forEach((t) => t.stop()); kamAkis = null;
  const v = $("#kamOnizleme"); v.srcObject = null; v.hidden = true;
  $("#kamDugme").textContent = "Kamerayı gönder"; $("#kamDurum").textContent = "kapalı";
}
$("#kamDugme").onclick = () => (kamAkis ? kamDurdur() : kamBaslat());
window.addEventListener("pagehide", () => { if (mikAkis) mikDurdur(false); if (kamAkis) kamDurdur(false); });

// ── Pano ──
$("#panoGonder").onclick = () => gonder({ t: "pano", v: $("#panoMetin").value });
$("#panoKopyala").onclick = async () => {
  const t = $("#panoMetin"); try { await navigator.clipboard.writeText(t.value); } catch (e) { t.select(); document.execCommand("copy"); }
};
$("#panoOku").onclick = async () => { try { $("#panoMetin").value = await navigator.clipboard.readText(); } catch (e) { alert("Panoya erişim izni verilmedi. Metni kutuya yapıştırabilirsiniz."); } };

function panoResim(h) {
  const r = $("#panoResim"), a = $("#panoResimIndir");
  if (!h) { r.hidden = a.hidden = true; return; }
  const url = "/api/pano-resim?h=" + h; r.src = url; a.href = url; r.hidden = a.hidden = false;
}
$("#resimSec").onchange = async (e) => {
  const f = e.target.files[0]; e.target.value = ""; if (!f) return;
  const r = await api("/api/pano-resim", { method: "POST", body: f });
  if (!r.ok) alert((await r.json()).hata || "Gönderilemedi");
};

// ── Dosyalar ──
function dosyaSatiri(k, d) {
  const li = el("li", {}, el("span", { sinif: "ad", metin: d.ad }), el("span", { sinif: "soluk", metin: boyut(d.boyut) }));
  const a = el("a", { href: "/api/indir?k=" + k + "&ad=" + encodeURIComponent(d.ad), download: d.ad }); a.append(el("button", { metin: "İndir" })); li.append(a);
  if (k === "gelen") li.append(el("button", { metin: "Sil", "data-sil": d.ad }));
  return li;
}
async function dosyalariYukle() {
  if (!moduller.dosya) { ["paylasListe", "gelenListe"].forEach((i) => $("#" + i).replaceChildren(el("li", { sinif: "soluk", metin: "Dosya paylaşımı bilgisayarda kapalı." }))); return; }
  for (const k of ["paylas", "gelen"]) {
    try { const l = await (await api("/api/dosyalar?k=" + k)).json();
      $("#" + k + "Liste").replaceChildren(...(l.length ? l.map((d) => dosyaSatiri(k, d)) : [el("li", { sinif: "soluk", metin: "Boş" })])); } catch (e) {}
  }
}
$("#gelenListe").onclick = async (e) => { const ad = e.target.dataset.sil; if (!ad || !confirm(ad + " silinsin mi?")) return;
  await api("/api/sil", { method: "POST", body: JSON.stringify({ k: "gelen", ad }) }); dosyalariYukle(); };
function yukle(dosya) {
  return new Promise((coz) => {
    const p = el("progress", { max: 100, value: 0 }), li = el("li", {}, el("span", { sinif: "ad", metin: dosya.name + " (" + boyut(dosya.size) + ")" }), p);
    $("#yuklemeListe").prepend(li);
    const x = new XMLHttpRequest(); x.open("POST", "/api/yukle?ad=" + encodeURIComponent(dosya.name));
    x.upload.onprogress = (e) => { if (e.lengthComputable) p.value = (e.loaded / e.total) * 100; };
    x.onload = () => { li.replaceChildren(el("span", { sinif: "ad", metin: (x.status === 200 ? "✔ " : "✘ ") + dosya.name + (x.status === 200 ? "" : " – " + (JSON.parse(x.responseText || "{}").hata || x.status)) })); coz(); };
    x.onerror = () => { li.textContent = "✘ " + dosya.name + " – bağlantı hatası"; coz(); };
    x.send(dosya);
  });
}
async function dosyalariGonder(liste) { for (const f of liste) await yukle(f); dosyalariYukle(); }
$("#dosyaSec").onchange = (e) => { dosyalariGonder([...e.target.files]); e.target.value = ""; };
const ba = $("#birakAlan");
ba.onclick = () => $("#dosyaSec").click();
["dragover", "dragenter"].forEach((n) => ba.addEventListener(n, (e) => { e.preventDefault(); ba.classList.add("uzerinde"); }));
["dragleave", "drop"].forEach((n) => ba.addEventListener(n, (e) => { e.preventDefault(); ba.classList.remove("uzerinde"); }));
ba.addEventListener("drop", (e) => dosyalariGonder([...e.dataTransfer.files]));

// ── Bırak ──
function birakEkle(k) {
  const govde = el("div", {});
  k.v.split(/(https?:\/\/[^\s<>"']+)/g).forEach((p, i) => govde.append(i % 2 ? el("a", { href: p, target: "_blank", rel: "noopener noreferrer", metin: p }) : document.createTextNode(p)));
  const li = el("li", {}, el("small", { metin: k.ad + " · " + saat(k.z) }), govde);
  $("#birakListe").append(li); li.scrollIntoView({ block: "nearest" });
}
$("#birakGonder").onclick = () => { const v = $("#birakMetin").value.trim(); if (v) { gonder({ t: "birak", v }); $("#birakMetin").value = ""; } };
$("#birakMetin").addEventListener("keydown", (e) => { if (e.key === "Enter") $("#birakGonder").click(); });

// ── Dokunmatik yüzey ──
(function () {
  const pad = $("#pad"); let son = null, hareket = 0, maks = 0, t0 = 0, sonDokunma = 0, surukle = false, artik = [0, 0];
  const merkez = (t) => { let x = 0, y = 0; for (const a of t) { x += a.clientX; y += a.clientY; } return [x / t.length, y / t.length]; };
  pad.addEventListener("touchstart", (e) => {
    e.preventDefault(); maks = Math.max(e.touches.length === 1 ? 0 : maks, e.touches.length);
    if (e.touches.length === 1) { t0 = Date.now(); hareket = 0; maks = 1; if (t0 - sonDokunma < 300) { surukle = true; gonder({ t: "basili", d: "sol", b: true }); } }
    son = merkez(e.touches);
  }, { passive: false });
  pad.addEventListener("touchmove", (e) => {
    e.preventDefault(); const c = merkez(e.touches); if (!son) { son = c; return; }
    let dx = c[0] - son[0], dy = c[1] - son[1]; son = c; hareket += Math.abs(dx) + Math.abs(dy);
    if (e.touches.length === 1) {
      const v = Math.hypot(dx, dy), k = 1.1 + Math.min(v, 40) / 18; dx = dx * k + artik[0]; dy = dy * k + artik[1];
      const ix = Math.trunc(dx), iy = Math.trunc(dy); artik = [dx - ix, dy - iy];
      if (ix || iy) gonder({ t: "fare", dx: ix, dy: iy });
    } else if (e.touches.length === 2) {
      artik[1] += dy / 14; artik[0] += dx / 14; const iy = Math.trunc(artik[1]), ix = Math.trunc(artik[0]);
      if (ix || iy) { artik[0] -= ix; artik[1] -= iy; gonder({ t: "kaydir", dx: -ix, dy: -iy }); }
    }
  }, { passive: false });
  pad.addEventListener("touchend", (e) => {
    e.preventDefault();
    if (e.touches.length) return;
    if (surukle) { gonder({ t: "basili", d: "sol", b: false }); surukle = false; sonDokunma = 0; return; }
    if (hareket < 8 && Date.now() - t0 < 280) { gonder({ t: "tikla", d: ["", "sol", "sag", "orta"][Math.min(maks, 3)] }); sonDokunma = Date.now(); }
    son = null; artik = [0, 0];
  }, { passive: false });
})();
$$("[data-tus]").forEach((b) => (b.onclick = () => { gonder({ t: "tus", v: b.dataset.tus }); if (navigator.vibrate) navigator.vibrate(10); }));
(function () {
  const g = $("#klavyeGirdi"), S = "\u200b";
  const sifirla = () => { g.value = S; try { g.setSelectionRange(1, 1); } catch (e) {} };
  $("#klavyeAc").onclick = () => { sifirla(); g.focus(); };
  g.addEventListener("input", (e) => {
    if (e.isComposing) return;
    const v = g.value;
    if (!v.startsWith(S)) gonder({ t: "tus", v: "BackSpace" });
    else if (v.length > 1) gonder({ t: "yaz", v: v.slice(1) });
    sifirla();
  });
  g.addEventListener("compositionend", (e) => { if (e.data) gonder({ t: "yaz", v: e.data }); setTimeout(sifirla, 0); });
  g.addEventListener("keydown", (e) => { if (e.key === "Enter") { e.preventDefault(); gonder({ t: "tus", v: "Return" }); } });
})();

// ── Ekran: dokun = tıkla ──
(function () {
  const r = $("#ekranResim"); let basma = 0, uzun = false;
  const kon = (e) => { const b = r.getBoundingClientRect(), t = e.changedTouches ? e.changedTouches[0] : e; return [(t.clientX - b.left) / b.width, (t.clientY - b.top) / b.height]; };
  r.addEventListener("touchstart", () => { uzun = false; basma = setTimeout(() => (uzun = true), 500); }, { passive: true });
  r.addEventListener("touchend", (e) => { clearTimeout(basma); if (!moduller.uzaktan) return; e.preventDefault(); const [x, y] = kon(e); gonder({ t: "mutlak", x, y }); setTimeout(() => gonder({ t: "tikla", d: uzun ? "sag" : "sol" }), 60); });
  r.addEventListener("click", (e) => { if (e.sourceCapabilities && e.sourceCapabilities.firesTouchEvents) return; if (!moduller.uzaktan) return; const [x, y] = kon(e); gonder({ t: "mutlak", x, y }); setTimeout(() => gonder({ t: "tikla", d: "sol" }), 60); });
})();

if ("serviceWorker" in navigator && window.isSecureContext) navigator.serviceWorker.register("/sw.js").catch(() => {});
baslat();
setInterval(() => gonder({ t: "ping" }), 20000);
