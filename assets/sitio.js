/* Ofrenda: grabados generativos, menú y filtro del índice. */
(function () {
  "use strict";
  var INK = "#1B1A18", PAPER = "#F2EEE8";
  var reduce = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  function hashStr(s) {
    var h = 1779033703 ^ s.length;
    for (var i = 0; i < s.length; i++) { h = Math.imul(h ^ s.charCodeAt(i), 3432918353); h = (h << 13) | (h >>> 19); }
    return h >>> 0;
  }
  function rng(seed) {
    var a = seed;
    return function () {
      a = (a + 0x6D2B79F5) | 0;
      var t = Math.imul(a ^ (a >>> 15), 1 | a);
      t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
      return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
    };
  }

  /* Grabado en linóleo: líneas blancas talladas sobre tinta, únicas para cada semilla. */
  function linocut(cv, animar) {
    var r = cv.getBoundingClientRect();
    if (!r.width || !r.height) return;
    var dpr = Math.min(2, window.devicePixelRatio || 1);
    var W = Math.round(r.width * dpr), H = Math.round(r.height * dpr);
    cv.width = W; cv.height = H;
    var ctx = cv.getContext("2d");
    var R = rng(hashStr(cv.dataset.seed || "x"));
    var dens = parseFloat(cv.dataset.density || "1");
    ctx.fillStyle = INK; ctx.fillRect(0, 0, W, H);
    var s = Math.min(W, H);
    var f = []; for (var i = 0; i < 8; i++) f.push(R());
    var k0 = 1.4 + f[0] * 3, k1 = 1.4 + f[1] * 3, k2 = 0.8 + f[2] * 2.2;
    function campo(x, y) { var u = x / s, v = y / s; return Math.sin(u * k0 + f[3] * 6.28) * 1.7 + Math.cos(v * k1 + f[4] * 6.28) * 1.7 + Math.sin((u + v) * k2 + f[5] * 6.28); }
    function masa(x, y) { var u = x / s, v = y / s; return Math.sin(u * 2.4 + f[6] * 6.28) + Math.cos(v * 2.0 + f[7] * 6.28) + Math.sin((u - v) * 3.2 + f[5] * 6.28) * 0.7; }
    var escala = Math.max(0.55, Math.min(1.5, r.width / 260));
    var N = Math.round((W * H) / (s * s) * 150 * dens);
    var paso = 2 * dpr, lineas = [];
    for (var n = 0; n < N; n++) {
      var x = R() * W, y = R() * H, largo = 30 + R() * 150, pts = [];
      for (var k = 0; k < largo; k++) {
        if (x < 0 || y < 0 || x > W || y > H || masa(x, y) < -0.8) break;
        pts.push(x, y);
        var a = campo(x, y);
        x += Math.cos(a) * paso; y += Math.sin(a) * paso;
      }
      if (pts.length > 16) lineas.push({ p: pts, w: (0.45 + R() * 1.7) * dpr * escala });
    }
    ctx.strokeStyle = PAPER; ctx.lineCap = "round";
    function trazar(L) {
      var p = L.p, m = p.length / 2;
      for (var j = 1; j < m; j++) {
        ctx.lineWidth = Math.max(0.35 * dpr, L.w * Math.sin(Math.PI * j / m));
        ctx.beginPath(); ctx.moveTo(p[2 * j - 2], p[2 * j - 1]); ctx.lineTo(p[2 * j], p[2 * j + 1]); ctx.stroke();
      }
    }
    function marco() {
      var m = Math.round(s * 0.045), j = 0.8 * dpr;
      ctx.lineWidth = Math.max(1, 1.3 * dpr * escala);
      ctx.beginPath();
      ctx.moveTo(m + R() * j, m); ctx.lineTo(W - m, m + R() * j); ctx.lineTo(W - m - R() * j, H - m); ctx.lineTo(m, H - m - R() * j); ctx.closePath();
      ctx.stroke();
    }
    if (!animar || reduce || document.documentElement.hasAttribute("data-lec-anim")) { lineas.forEach(trazar); marco(); return; }
    var idx = 0, porCuadro = Math.max(4, Math.ceil(lineas.length / 30));
    (function sig() {
      for (var c = 0; c < porCuadro && idx < lineas.length; c++) trazar(lineas[idx++]);
      if (idx < lineas.length) requestAnimationFrame(sig); else marco();
    })();
  }
  function grabar(animarHero) {
    document.querySelectorAll("canvas[data-seed]").forEach(function (cv) {
      linocut(cv, animarHero && cv.classList.contains("hero-art"));
    });
  }

  /* Menú */
  var menu = document.getElementById("menu"), abrir = document.getElementById("menu-open"), cerrar = document.getElementById("menu-close");
  function setMenu(on) {
    menu.hidden = !on; abrir.setAttribute("aria-expanded", String(on));
    document.body.style.overflow = on ? "hidden" : "";
    (on ? cerrar : abrir).focus();
  }
  if (menu && abrir && cerrar) {
    abrir.addEventListener("click", function () { setMenu(true); });
    cerrar.addEventListener("click", function () { setMenu(false); });
    document.addEventListener("keydown", function (ev) { if (ev.key === "Escape" && !menu.hidden) setMenu(false); });
  }

  /* Filtro del índice en la portada */
  document.querySelectorAll(".pill[data-filtro]").forEach(function (b) {
    b.addEventListener("click", function () {
      var f = b.dataset.filtro;
      document.querySelectorAll(".pill[data-filtro]").forEach(function (x) { x.setAttribute("aria-pressed", String(x === b)); });
      document.querySelectorAll(".col[data-sec]").forEach(function (c) { c.classList.toggle("dim", f !== "todo" && c.dataset.sec !== f); });
    });
  });

  var t;
  window.addEventListener("resize", function () { clearTimeout(t); t = setTimeout(function () { grabar(false); }, 180); });
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", function () { grabar(true); });
  else grabar(true);
})();

/* Botón "Copiar llave" (Bre-B) */
document.addEventListener("click", function (ev) {
  var b = ev.target.closest && ev.target.closest("[data-copiar]");
  if (!b) return;
  var t = b.getAttribute("data-copiar"), orig = b.textContent;
  var listo = function () { b.textContent = "Copiada"; setTimeout(function () { b.textContent = orig; }, 1800); };
  if (navigator.clipboard) { navigator.clipboard.writeText(t).then(listo, function () {}); }
});

/* Pantalla de la portada: un texto al azar. Se queda quieta; cambia solo cuando
   el lector pulsa «Otro poema» (recorre todos antes de repetir). */
(function () {
  var datos = document.getElementById("pantalla-datos");
  var caja = document.querySelector(".pantalla");
  if (!datos || !caja) return;
  var lista; try { lista = JSON.parse(datos.textContent); } catch (e) { return; }
  if (!lista.length) return;
  var texto = caja.querySelector(".pantalla-texto"), fuente = caja.querySelector(".pantalla-fuente"),
      boton = caja.querySelector(".pantalla-otro"), actual = -1, mazo = [];
  function pintar(i) {
    var a = lista[i];
    texto.innerHTML = "";
    a.t.split(/\n[ \t]*\n/).forEach(function (q) {
      if (!q) return;
      var p = document.createElement("p"); p.textContent = q; texto.appendChild(p);
    });
    fuente.textContent = a.fuente;
    fuente.href = a.url;
    actual = i;
  }
  function siguiente() {
    if (!mazo.length) {
      mazo = lista.map(function (_, k) { return k; });
      for (var k = mazo.length - 1; k > 0; k--) { var j = Math.floor(Math.random() * (k + 1)); var t = mazo[k]; mazo[k] = mazo[j]; mazo[j] = t; }
      if (mazo.length > 1 && mazo[mazo.length - 1] === actual) mazo.unshift(mazo.pop());
    }
    return mazo.pop();
  }
  pintar(siguiente());
  if (lista.length < 2 || !boton) return;
  boton.hidden = false;
  boton.addEventListener("click", function () {
    var i = siguiente();
    texto.setAttribute("aria-live", "polite");
    if (document.documentElement.getAttribute("data-lec-anim") === "ninguna") { pintar(i); return; }
    texto.classList.add("cambia");
    setTimeout(function () { pintar(i); texto.classList.remove("cambia"); }, 350);
  });
})();

/* Hoja final del cuaderno: compartir (menú del teléfono o copiar el enlace) */
(function () {
  document.querySelectorAll(".final-compartir").forEach(function (b) {
    var estado = b.closest(".hoja-texto").querySelector(".final-estado");
    b.addEventListener("click", function () {
      var url = b.dataset.url, titulo = b.dataset.titulo;
      if (navigator.share) { navigator.share({ title: titulo, url: url }).catch(function () {}); return; }
      var hecho = function () { estado.textContent = "Enlace copiado. Pégalo donde quieras compartirlo."; };
      if (navigator.clipboard) navigator.clipboard.writeText(url).then(hecho, function () { estado.textContent = url; });
      else estado.textContent = url;
    });
  });
})();

/* Ofrendar: montos sugeridos para Bre-B */
(function () {
  var guia = document.querySelector(".monto-guia");
  if (!guia) return;
  document.querySelectorAll('.montos input[name="monto"]').forEach(function (r) {
    r.addEventListener("change", function () {
      guia.textContent = r.value === "otro"
        ? "Escribe en tu app el monto que quieras ofrendar. Todo suma."
        : "Copia la llave, pégala en tu app y escribe $" + r.value + ". Gracias por ofrendar.";
    });
  });
})();

/* Correo armado en el navegador (para que los robots no lo recojan) */
document.querySelectorAll("a.correo[data-u]").forEach(function (a) {
  var c = a.dataset.u + "@" + a.dataset.d;
  a.textContent = c;
  a.href = "mailto:" + c;
});

/* Cuaderno: pasar la página */
(function () {
  var c = document.querySelector(".cuaderno");
  if (!c) return;
  var hojas = [].slice.call(c.querySelectorAll(".hoja"));
  if (!hojas.length) return;
  var ant = c.querySelector(".ant"), sig = c.querySelector(".sig"), cuenta = c.querySelector(".cuenta");
  var campo = c.querySelector(".ir-pagina"), estado = c.querySelector("#pagina-estado");
  var i = 0;
  function desdeHash() {
    var m = /^#poema-(\d+)$/.exec(location.hash);
    return m ? Math.min(Math.max(parseInt(m[1], 10) - 1, 0), hojas.length - 1) : 0;
  }
  function ir(n, atras, desplazar, sinHash) {
    if (n < 0 || n >= hojas.length) return;
    hojas[i].classList.remove("actual");
    i = n;
    c.classList.toggle("atras", !!atras);
    void hojas[i].offsetWidth;
    hojas[i].classList.add("actual");
    if (campo) campo.value = i + 1; else cuenta.textContent = (i + 1) + " / " + hojas.length;
    if (estado) estado.textContent = "Página " + (i + 1) + " de " + hojas.length;
    ant.disabled = i === 0;
    sig.disabled = i === hojas.length - 1;
    if (!sinHash) { try { history.replaceState(null, "", "#poema-" + (i + 1)); } catch (e) {} }
    if (desplazar) {
      var top = c.getBoundingClientRect().top + window.pageYOffset - 90;
      var quieto = document.documentElement.hasAttribute("data-lec-anim") || (window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches);
      if (window.pageYOffset > top) window.scrollTo({ top: top, behavior: quieto ? "auto" : "smooth" });
    }
  }
  c.classList.add("activo");
  var conHash = /^#poema-\d+$/.test(location.hash);
  i = desdeHash();
  ir(i, false, false, !conHash);
  if (conHash) setTimeout(function () { c.scrollIntoView({ block: "start" }); }, 0);
  ant.addEventListener("click", function () { ir(i - 1, true, true); });
  sig.addEventListener("click", function () { ir(i + 1, false, true); });
  if (campo) {
    var irA = function () {
      var n = parseInt(campo.value, 10);
      if (isNaN(n)) { campo.value = i + 1; return; }
      n = Math.min(Math.max(n, 1), hojas.length) - 1;
      if (n !== i) ir(n, n < i, true); else campo.value = i + 1;
    };
    campo.addEventListener("change", irA);
    campo.addEventListener("keydown", function (ev) { if (ev.key === "Enter") { ev.preventDefault(); irA(); campo.blur(); } });
  }
  document.addEventListener("keydown", function (ev) {
    if (ev.target.closest && ev.target.closest("input, textarea")) return;
    if (ev.key === "ArrowRight") ir(i + 1, false, true);
    if (ev.key === "ArrowLeft") ir(i - 1, true, true);
  });
  window.addEventListener("hashchange", function () { var n = desdeHash(); if (n !== i) ir(n, n < i, true); });
  var x0 = null, y0 = null;
  c.addEventListener("touchstart", function (ev) { x0 = ev.touches[0].clientX; y0 = ev.touches[0].clientY; }, { passive: true });
  c.addEventListener("touchend", function (ev) {
    if (x0 === null) return;
    var dx = ev.changedTouches[0].clientX - x0, dy = ev.changedTouches[0].clientY - y0;
    if (Math.abs(dx) > 50 && Math.abs(dx) > Math.abs(dy) * 1.5) { if (dx < 0) ir(i + 1, false, true); else ir(i - 1, true, true); }
    x0 = null;
  }, { passive: true });
})();

/* Formulario de propuestas: validación accesible y envío a FormSubmit */
(function () {
  var f = document.getElementById("propuesta");
  if (!f) return;
  var MAX = 10 * 1024 * 1024, TIPOS = /\.(docx?|pdf|odt|rtf|txt)$/i;
  var estado = document.getElementById("prop-estado"), boton = f.querySelector(".prop-boton");
  function marcar(campo, errId, mal) {
    var err = document.getElementById(errId);
    if (err) err.hidden = !mal;
    if (campo) { if (mal) campo.setAttribute("aria-invalid", "true"); else campo.removeAttribute("aria-invalid"); }
    return mal;
  }
  function revisar() {
    var primero = null;
    function chequea(id, errId, mal) { var c = document.getElementById(id); if (marcar(c, errId, mal) && !primero) primero = c; }
    var correo = document.getElementById("prop-correo");
    chequea("prop-nombre", "prop-nombre-err", !document.getElementById("prop-nombre").value.trim());
    chequea("prop-correo", "prop-correo-err", !correo.value.trim() || !correo.checkValidity());
    chequea("prop-bio", "prop-bio-err", !document.getElementById("prop-bio").value.trim());
    chequea("prop-titulo", "prop-titulo-err", !document.getElementById("prop-titulo").value.trim());
    chequea("prop-genero", "prop-genero-err", !document.getElementById("prop-genero").value);
    var archivo = document.getElementById("prop-archivo"), a = archivo.files && archivo.files[0];
    chequea("prop-archivo", "prop-archivo-err", !!a && (a.size > MAX || !TIPOS.test(a.name)));
    var texto = document.getElementById("prop-texto");
    var vacio = !texto.value.trim() && !a;
    if (marcar(texto, "prop-contenido-err", vacio) && !primero) primero = texto;
    var autoria = f.querySelector('input[name="Autoría"]');
    chequea(null, "prop-autoria-err", !autoria.checked); if (!autoria.checked && !primero) primero = autoria;
    var datos = f.querySelector('input[name="Autorización de datos"]');
    chequea(null, "prop-datos-err", !datos.checked); if (!datos.checked && !primero) primero = datos;
    return primero;
  }
  f.addEventListener("change", function (ev) {
    if (f.dataset.intentado) revisar();
    if (ev.target.id === "prop-archivo") {
      var a = ev.target.files && ev.target.files[0];
      marcar(ev.target, "prop-archivo-err", !!a && (a.size > MAX || !TIPOS.test(a.name)));
    }
  });
  f.addEventListener("submit", function (ev) {
    f.dataset.intentado = "1";
    var primero = revisar();
    if (primero) {
      ev.preventDefault();
      estado.textContent = "Revisa los campos marcados antes de enviar.";
      primero.focus();
      return;
    }
    var titulo = document.getElementById("prop-titulo").value.trim();
    f.querySelector('[name="_subject"]').value = "Nueva propuesta para Ofrenda: " + titulo;
    f.action = "https://formsubmit.co/" + (f.dataset.clave || (f.dataset.u + "@" + f.dataset.d));
    boton.disabled = true; boton.textContent = "Enviando…";
    estado.textContent = "Enviando tu propuesta…";
  });
  window.addEventListener("pageshow", function () { boton.disabled = false; boton.textContent = "Enviar propuesta"; });
})();

/* Idiomas: selector desplegable; dentro del traductor de Google marca el idioma activo y vuelve al original */
(function () {
  var enGoogle = /\.translate\.goog$/.test(location.hostname);
  var m = location.search.match(/[?&]_x_tr_tl=([a-z-]+)/i);
  var actual = enGoogle && m ? m[1].toLowerCase() : "es";
  var original = "https://" + "mazapata-ia" + ".github.io" + location.pathname;
  document.querySelectorAll("a[data-idioma]").forEach(function (a) {
    var c = a.getAttribute("data-idioma");
    if (c === actual) a.setAttribute("aria-current", "true"); else a.removeAttribute("aria-current");
    if (enGoogle && c === "es") {
      a.addEventListener("click", function (ev) { ev.preventDefault(); window.top.location.href = original + location.hash; });
    } else if (enGoogle) {
      /* Ya traducida: cambia de idioma en la misma página del traductor */
      a.addEventListener("click", function (ev) {
        ev.preventDefault();
        var q = "?_x_tr_sl=es&_x_tr_tl=" + c + "&_x_tr_hl=" + c + "&_x_tr_pto=wapp";
        window.top.location.href = location.origin + location.pathname + q + location.hash;
      });
    }
  });
  var sel = document.querySelector(".idioma-sel");
  if (!sel) return;
  var elegido = sel.querySelector('a[data-idioma="' + actual + '"]');
  if (elegido && actual !== "es") {
    var caja = sel.querySelector(".idioma-actual");
    caja.innerHTML = elegido.querySelector("svg").outerHTML + '<span class="mono">' + actual.toUpperCase() + "</span>";
    sel.querySelector("summary").setAttribute("aria-label", "Idioma: " + elegido.textContent + ". Cambiar idioma");
  }
  document.addEventListener("click", function (ev) { if (sel.open && !sel.contains(ev.target)) sel.open = false; });
  document.addEventListener("keydown", function (ev) {
    if (ev.key === "Escape" && sel.open) { sel.open = false; sel.querySelector("summary").focus(); }
  });
})();

/* Ventanas con imagen en varios idiomas (enlaces dentro de un texto) */
(function () {
  document.querySelectorAll(".enlace-ventana[data-ventana]").forEach(function (b) {
    var d = document.getElementById("ventana-" + b.getAttribute("data-ventana"));
    if (!d || typeof d.showModal !== "function") return;
    b.addEventListener("click", function (ev) { ev.preventDefault(); d.showModal(); });
  });
  document.querySelectorAll("dialog.ventana").forEach(function (d) {
    var tabs = d.querySelectorAll(".ventana-idiomas [data-idioma]");
    var imgs = d.querySelectorAll(".ventana-cuerpo img[data-idioma]");
    function elegir(c) {
      tabs.forEach(function (t) { t.setAttribute("aria-selected", t.getAttribute("data-idioma") === c ? "true" : "false"); });
      imgs.forEach(function (i) { i.hidden = i.getAttribute("data-idioma") !== c; });
    }
    tabs.forEach(function (t) { t.addEventListener("click", function () { elegir(t.getAttribute("data-idioma")); }); });
    d.querySelector(".ventana-cerrar").addEventListener("click", function () { d.close(); });
    d.addEventListener("click", function (ev) { if (ev.target === d) d.close(); });
  });
})();

/* Comentarios: nubes al lado del formulario; quien comenta puede borrar su comentario.
   Con data-api (Supabase) los comentarios son públicos; sin él quedan solo en este navegador.
   Si Google está activo en Supabase, se comenta con la cuenta de Google y el nombre sale de ella. */
(function () {
  var sec = document.querySelector(".comentarios[data-escrito]");
  if (!sec) return;
  var escrito = sec.getAttribute("data-escrito");
  var api = sec.getAttribute("data-api"), clave = sec.getAttribute("data-clave");
  var publico = !!(api && clave);
  var cuenta_modo = false;                            // true cuando se comenta con Google
  var kLocal = "ofrenda-comentarios:" + escrito;     // modo local: los comentarios
  var kMios = "ofrenda-mis-comentarios";             // comentarios anónimos antiguos: {id: clave de borrado}
  var kSes = "ofrenda-sesion";                        // sesión de Google (Supabase)
  var form = sec.querySelector(".com-form");
  var nubes = sec.querySelector(".com-nubes");
  var vacio = sec.querySelector(".com-vacio");
  var texto = form.querySelector("textarea");
  var nombre = form.querySelector("input[name=nombre]");
  var boton = form.querySelector("button[type=submit]");
  var cuenta = sec.querySelector(".com-cuenta");
  var error = sec.querySelector(".com-error");
  var cajaEntrar = sec.querySelector(".com-entrar");
  var cajaQuien = sec.querySelector(".com-quien");
  var MESES = ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic"];
  function leerLS(k, def) { try { return JSON.parse(localStorage.getItem(k) || "null") || def; } catch (e) { return def; } }
  function guardarLS(k, v) { try { localStorage.setItem(k, JSON.stringify(v)); return true; } catch (e) { return false; } }
  function borrarLS(k) { try { localStorage.removeItem(k); } catch (e) {} }
  function avisar(m) { error.textContent = m; error.hidden = false; }
  function cab(tok) {
    var h = { "apikey": clave, "Content-Type": "application/json" };
    if (tok) h["Authorization"] = "Bearer " + tok;
    else if (/^eyJ/.test(clave)) h["Authorization"] = "Bearer " + clave;
    return h;
  }
  function rpc(fn, cuerpo, tok) {
    return fetch(api + "/rest/v1/rpc/" + fn, { method: "POST", headers: cab(tok), body: JSON.stringify(cuerpo) })
      .then(function (r) { return r.json().then(function (d) { if (!r.ok) throw new Error(d && d.message || "Error"); return d; }); });
  }

  /* --- Sesión con Google --- */
  function jwt(t) {
    try {
      var b = t.split(".")[1].replace(/-/g, "+").replace(/_/g, "/");
      while (b.length % 4) b += "=";
      return JSON.parse(decodeURIComponent(escape(atob(b))));
    } catch (e) { return null; }
  }
  function guardarSesion(d) {
    var p = jwt(d.access_token) || {}, um = p.user_metadata || {};
    var s = { at: d.access_token, rt: d.refresh_token, exp: Date.now() + (+d.expires_in || 3600) * 1000,
              uid: p.sub, nombre: (um.full_name || um.name || "").trim() };
    guardarLS(kSes, s); return s;
  }
  function sesion() { var s = leerLS(kSes, null); return s && s.at && s.rt ? s : null; }
  function token() {
    var s = sesion();
    if (!s) return Promise.resolve(null);
    if (s.exp - Date.now() > 60000) return Promise.resolve(s.at);
    return fetch(api + "/auth/v1/token?grant_type=refresh_token", { method: "POST", headers: cab(), body: JSON.stringify({ refresh_token: s.rt }) })
      .then(function (r) {
        if (r.ok) return r.json().then(function (d) { return guardarSesion(d).at; });
        if (r.status === 400 || r.status === 401) { borrarLS(kSes); pintarSesion(); }
        return null;
      })
      .catch(function () { return null; });
  }
  function entrar() {
    location.href = api + "/auth/v1/authorize?provider=google&redirect_to=" +
      encodeURIComponent(location.origin + location.pathname + location.search);
  }
  function salir() {
    var s = sesion();
    if (s) fetch(api + "/auth/v1/logout", { method: "POST", headers: cab(s.at) }).catch(function () {});
    borrarLS(kSes); pintarSesion(); pintar();
  }
  // Vuelta desde Google: la sesión llega en el #fragmento de la dirección.
  var volviendo = false, h = location.hash;
  if (publico && /access_token=/.test(h)) {
    var q = new URLSearchParams(h.slice(1));
    guardarSesion({ access_token: q.get("access_token"), refresh_token: q.get("refresh_token"), expires_in: q.get("expires_in") });
    volviendo = true;
  } else if (publico && /error_description=/.test(h)) {
    avisar("No se pudo entrar con Google. Inténtalo de nuevo.");
    volviendo = true;
  }
  if (volviendo) history.replaceState(null, "", location.pathname + location.search + "#comentarios");

  function mostrar(sel, si) { sec.querySelectorAll(sel).forEach(function (x) { x.hidden = !si; }); }
  function pintarSesion() {
    if (!cuenta_modo) return;
    var s = sesion();
    mostrar(".com-nombre", false);
    mostrar(".com-nota", false);
    cajaEntrar.hidden = !!s;
    cajaQuien.hidden = !s;
    mostrar(".com-texto, .com-acciones", !!s);
    mostrar('.com-nota[data-modo="cuenta"]', true);
    if (s) cajaQuien.querySelector("strong").textContent = s.nombre || "tu cuenta de Google";
  }

  /* --- Comentarios --- */
  var lista = [];
  var mios = publico ? leerLS(kMios, {}) : null;
  function fechaTxt(v) { var d = new Date(v); return d.getDate() + " " + MESES[d.getMonth()] + " " + d.getFullYear(); }
  function esMio(c) {
    if (!publico) return true;
    if (Object.prototype.hasOwnProperty.call(mios, c.id)) return true;
    var s = cuenta_modo && sesion();
    return !!(s && c.user_id && c.user_id === s.uid);
  }
  function quitar(c) { lista = lista.filter(function (x) { return x.id !== c.id; }); pintar(); }
  function borrar(c) {
    if (!publico) {
      lista = lista.filter(function (x) { return x.id !== c.id; });
      guardarLS(kLocal, lista); pintar(); return Promise.resolve();
    }
    var fallo = function () { avisar("No se pudo borrar el comentario. Revisa tu conexión e inténtalo de nuevo."); pintar(); };
    if (Object.prototype.hasOwnProperty.call(mios, c.id)) {
      return rpc("borrar_comentario", { p_id: c.id, p_clave: mios[c.id] }).then(function () {
        delete mios[c.id]; guardarLS(kMios, mios); quitar(c);
      }).catch(fallo);
    }
    return token().then(function (tok) {
      if (!tok) { avisar("Tu sesión terminó. Entra de nuevo con Google para borrar tu comentario."); pintar(); return; }
      return rpc("borrar_mi_comentario", { p_id: c.id }, tok).then(function () { quitar(c); });
    }).catch(fallo);
  }
  function nube(c) {
    var art = document.createElement("article"); art.className = "nube" + (esMio(c) ? " mia" : "");
    var q = document.createElement("p"); q.className = "nube-quien";
    var n = document.createElement("span"); n.textContent = c.nombre || "Anónimo";
    var t = document.createElement("time"); t.dateTime = new Date(c.creado).toISOString(); t.textContent = fechaTxt(c.creado);
    q.appendChild(n); q.appendChild(t);
    var p = document.createElement("p"); p.className = "nube-texto"; p.textContent = c.texto;
    art.appendChild(q); art.appendChild(p);
    if (esMio(c)) {
      var b = document.createElement("button"); b.type = "button"; b.className = "nube-borrar"; b.textContent = "Borrar";
      b.setAttribute("aria-label", "Borrar tu comentario");
      var espera;
      b.addEventListener("click", function () {
        if (!b.classList.contains("confirmar")) {
          b.classList.add("confirmar"); b.textContent = "¿Borrar? Toca de nuevo";
          espera = setTimeout(function () { b.classList.remove("confirmar"); b.textContent = "Borrar"; }, 4000);
          return;
        }
        clearTimeout(espera); b.disabled = true; b.textContent = "Borrando…";
        borrar(c);
      });
      art.appendChild(b);
    }
    return art;
  }
  function pintar() {
    nubes.querySelectorAll(".nube").forEach(function (x) { x.remove(); });
    vacio.hidden = lista.length > 0;
    lista.slice().sort(function (a, b) { return new Date(b.creado) - new Date(a.creado); })
      .forEach(function (c) { nubes.appendChild(nube(c)); });
  }
  function traer(campos) {
    return fetch(api + "/rest/v1/comentarios?select=" + campos + "&order=creado.asc&escrito=eq." + encodeURIComponent(escrito), { headers: cab() })
      .then(function (r) { if (!r.ok) throw new Error(); return r.json(); });
  }
  function cargar() {
    if (!publico) {
      lista = leerLS(kLocal, []).map(function (c) { return { id: c.id, nombre: c.nombre, texto: c.texto, creado: c.creado || c.fecha }; });
      pintar(); return;
    }
    vacio.textContent = "Cargando comentarios…";
    (cuenta_modo ? traer("id,nombre,texto,creado,user_id").catch(function () { return traer("id,nombre,texto,creado"); })
                 : traer("id,nombre,texto,creado"))
      .then(function (d) { lista = d; vacio.textContent = "Aún no hay comentarios. Deja el primero."; pintar(); })
      .catch(function () { vacio.textContent = "No se pudieron cargar los comentarios. Recarga la página para intentarlo de nuevo."; vacio.hidden = false; });
  }
  function contar() { cuenta.textContent = texto.value.length + " / " + texto.maxLength; }
  texto.addEventListener("input", function () { contar(); if (texto.value.trim()) error.hidden = true; });
  function listo(c) {
    lista.push(c); texto.value = ""; contar(); pintar();
    if (window.matchMedia("(max-width: 760px)").matches) nubes.scrollIntoView({ behavior: "smooth", block: "nearest" });
  }
  function errorPublicar(e) {
    var m = e && e.message || "";
    avisar(/seguidos|nombre visible|Entra con/.test(m) ? m : "No se pudo publicar el comentario. Revisa tu conexión e inténtalo de nuevo.");
  }
  form.addEventListener("submit", function (ev) {
    ev.preventDefault();
    var t = texto.value.trim(), nom = nombre.value.trim().slice(0, 60);
    if (!t) { avisar("Escribe algo antes de enviar tu comentario."); texto.focus(); return; }
    error.hidden = true;
    if (!publico) {
      var c = { id: Date.now().toString(36) + Math.random().toString(36).slice(2, 7), nombre: nom, texto: t.slice(0, 1200), creado: Date.now() };
      var todos = leerLS(kLocal, []); todos.push(c);
      if (!guardarLS(kLocal, todos)) { avisar("Este navegador no permite guardar el comentario (puede estar en modo privado)."); return; }
      listo(c); return;
    }
    boton.disabled = true; var rot = boton.textContent; boton.textContent = "Enviando…";
    var envio;
    if (cuenta_modo) {
      envio = token().then(function (tok) {
        if (!tok) throw new Error("Entra con tu cuenta de Google para comentar.");
        return rpc("comentar", { p_escrito: escrito, p_texto: t.slice(0, 1200) }, tok).then(function (d) {
          var r = Array.isArray(d) ? d[0] : d;
          listo({ id: r.id, nombre: r.nombre, texto: t.slice(0, 1200), creado: r.creado, user_id: sesion().uid });
        });
      });
    } else {
      envio = rpc("crear_comentario", { p_escrito: escrito, p_nombre: nom, p_texto: t.slice(0, 1200) }).then(function (d) {
        var r = Array.isArray(d) ? d[0] : d;
        mios[r.id] = r.clave; guardarLS(kMios, mios);
        listo({ id: r.id, nombre: nom, texto: t.slice(0, 1200), creado: r.creado });
      });
    }
    envio.catch(errorPublicar).then(function () { boton.disabled = false; boton.textContent = rot; });
  });
  if (cajaEntrar) cajaEntrar.querySelector("button").addEventListener("click", entrar);
  if (cajaQuien) cajaQuien.querySelector("button").addEventListener("click", salir);

  function empezar() {
    contar(); pintarSesion(); cargar();
    if (volviendo) sec.scrollIntoView({ block: "start" });
  }
  if (!publico) { empezar(); return; }
  // ¿Está activo el inicio de sesión con Google en Supabase?
  boton.disabled = true;
  fetch(api + "/auth/v1/settings", { headers: cab() })
    .then(function (r) { return r.ok ? r.json() : {}; })
    .then(function (d) { cuenta_modo = !!(d && d.external && d.external.google); })
    .catch(function () {})
    .then(function () { boton.disabled = false; empezar(); });
})();

/* Ventana «Ofrenda mensual»: aparece cada vez que alguien entra a Ofrenda
   (desde un enlace, Google, redes o escribiendo la dirección), aunque ya haya venido antes.
   Al pasar de una página a otra dentro del sitio no se repite.
   Sale a los 6 s o al leer un tercio de la página. */
(function () {
  var d = document.getElementById("suscribe");
  if (!d || typeof d.showModal !== "function") return;
  var CLAVE = "ofrenda-suscribe-visita", desdeAfuera = true;
  try { desdeAfuera = !document.referrer || new URL(document.referrer).host !== location.host; } catch (e) {}
  if (!desdeAfuera) { try { if (sessionStorage.getItem(CLAVE)) return; } catch (e) {} }
  var hecho = false;
  function abrir() {
    if (hecho || document.querySelector("dialog[open]")) return;
    hecho = true; window.removeEventListener("scroll", alLeer);
    try { sessionStorage.setItem(CLAVE, "1"); } catch (e) {}
    d.showModal();
  }
  function alLeer() {
    var h = document.documentElement.scrollHeight - innerHeight;
    if (h > 0 && scrollY / h > 0.33) abrir();
  }
  setTimeout(abrir, 6000);
  window.addEventListener("scroll", alLeer, { passive: true });
  d.addEventListener("click", function (ev) { if (ev.target === d) d.close(); });
  var si = d.querySelector(".suscribe-si");
  if (si) si.addEventListener("click", function () { d.close(); });
})();

/* Ofrendar: si se llega desde la ventana con un monto, mostrarlo sobre el recuadro de Ko-fi */
(function () {
  var caja = document.getElementById("eleccion");
  if (!caja) return;
  var q = new URLSearchParams(location.search), m = q.get("monto");
  if (!m || !/^\d{1,4}$/.test(m)) return;
  caja.querySelector(".eleccion-monto").textContent = "US$" + m;
  caja.querySelector(".eleccion-num").textContent = m;
  caja.hidden = false;
})();
(function () {
  var d = document.getElementById("suscribe"), a = d && d.querySelector(".suscribe-unavez");
  if (a) a.addEventListener("click", function () { d.close(); });
})();
