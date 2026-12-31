// Home "Rolagem": a posição da rolagem escolhe a foto no centro, a linha ativa e o título.
// A lista fica parada e inteira; os filtros (All / Personal / Assignments) reduzem lista e fotos.
(function () {
  var stage = document.querySelector('.sc-stage');
  if (!stage) return;
  var all = [].map.call(stage.querySelectorAll('.sc-list a'), function (r, i) {
    return { row: r, li: r.parentNode, photo: stage.querySelectorAll('.sc-photo')[i], tag: r.dataset.tag, solo: 'solo' in r.dataset, cover: 'cover' in r.dataset };
  });
  var items = all, photos = [], pos = -1, active = -1, timer, last = 0;
  var list = stage.querySelector('.sc-list'), mark = stage.querySelector('.sc-mark'), bar = stage.querySelector('.filters');
  var now = stage.querySelector('.sc-now'), h1 = now.querySelector('h1'), sub = now.querySelector('p span'), seeAll = now.querySelector('.sc-all');
  var steps = document.querySelectorAll('.sc-step'), stepEl = steps[0];
  var still = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  var GAP = .67;      // distância entre as fotos (fração da altura da tela)
  var MAX_BLUR = 8;   // desfoque, em px, das fotos vizinhas
  function stepH() { return innerHeight * .6; }
  function target() { return Math.max(0, Math.min(items.length - 1, window.scrollY / stepH())); }
  function load(i) {
    var img = items[i] && items[i].photo.querySelector('img');
    if (img && !img.getAttribute('src')) { img.onload = function () { if (glass) draw(); }; img.src = img.getAttribute('data-img'); }
  }
  function setActive(i) {
    active = i;
    for (var k = i - 2; k <= i + 3; k++) load(k);
    items.forEach(function (it, k) { it.photo.classList.toggle('on', k === i); it.row.classList.toggle('on', k === i); });
    now.classList.add('swap'); clearTimeout(timer);
    timer = setTimeout(function () {
      h1.textContent = items[i].row.dataset.title;
      sub.textContent = items[i].row.dataset.sub;
      var all = items[i].row.dataset.all;   // retratos: atalho para a página com todos
      seeAll.hidden = !all;
      if (all) { seeAll.href = all; seeAll.textContent = 'See all portraits →'; }
      now.classList.remove('swap');
    }, still ? 0 : 160);
  }
  // nítida no centro; o efeito cresce conforme se afasta, com uma folga para a foto parada ficar perfeita
  function amount(d) { return Math.min(1, Math.max(0, (Math.abs(d) - .06) / .94)); }
  var glass = null;   // sem WebGL2, fica só o desfoque comum
  if (window.scrollGlass) { try { glass = window.scrollGlass(stage); } catch (e) { console.warn(e); } }
  function draw() {
    var gap = innerHeight * GAP;
    if (glass && !glass(photos, pos, gap, amount)) { glass = null; all.forEach(function (it) { it.photo.querySelector('img').style.opacity = 1; }); }
    photos.forEach(function (p, k) {
      var d = k - pos, out = glass ? 0 : amount(d);   // com o vidro, o desfoque já vem da placa de vídeo
      p.style.transform = 'translate(-50%, -50%) translateY(' + d * gap + 'px)';
      p.style.filter = out ? 'blur(' + (out * MAX_BLUR).toFixed(1) + 'px)' : 'none';
      p.style.opacity = 1 - out * .25;
      p.style.visibility = Math.abs(d) > 1.7 ? 'hidden' : 'visible';
    });
    mark.style.transform = 'translateY(' + pos * mark.offsetHeight + 'px)';
    if (playing >= 0 && Math.abs(pos - playing) > .25) stop();
    var i = Math.round(pos); if (i !== active) setActive(i);
  }
  // vídeo tocando no lugar da capa; para sozinho ao rolar, filtrar, fechar no × ou apertar Esc
  var player = null, playing = -1;
  function stop() { if (player) { player.remove(); player = null; playing = -1; stage.classList.remove('is-playing'); } }
  function play(i) {
    var p = items[i].photo, img = p.querySelector('img'), w = img.offsetWidth;
    stop();
    player = document.createElement('div'); player.className = 'sc-player'; player.style.width = w + 'px';
    var f = document.createElement('iframe');
    f.src = p.dataset.embed; f.title = items[i].row.dataset.title; f.allowFullscreen = true;
    f.allow = 'autoplay; fullscreen; encrypted-media; picture-in-picture'; f.referrerPolicy = 'strict-origin-when-cross-origin';
    var x = document.createElement('button'); x.type = 'button'; x.textContent = '×'; x.setAttribute('aria-label', 'Close video'); x.onclick = stop;
    player.appendChild(f); player.appendChild(x); stage.appendChild(player);
    playing = i; stage.classList.add('is-playing');
  }
  function plays(e, i) {   // true se o clique virou vídeo; com Ctrl/Cmd/Shift o link abre normalmente
    if (i !== active || !items[i].photo.dataset.embed || e.metaKey || e.ctrlKey || e.shiftKey) return false;
    e.preventDefault(); play(i); return true;
  }
  document.addEventListener('keydown', function (e) { if (e.key === 'Escape') stop(); });
  function filter(tag) {
    stop();
    var keep = items[active];
    // "solo" (vídeos): fora da lista principal, só aparece pelo próprio filtro
    function pick(t) { return all.filter(function (it) { return t ? it.tag === t && !it.cover : !it.solo; }); }
    items = pick(tag); if (!items.length) items = pick('');
    photos = items.map(function (it) { return it.photo; });
    all.forEach(function (it) {
      var k = items.indexOf(it);
      it.li.hidden = it.photo.hidden = k < 0;
      it.photo.classList.remove('on'); it.row.classList.remove('on');
      if (k >= 0) it.row.firstElementChild.textContent = (k < 9 ? '0' : '') + (k + 1);
    });
    steps.forEach(function (s, i) { s.hidden = i < steps.length - items.length; });   // a última etapa fica sempre
    active = -1; pos = Math.max(0, items.indexOf(keep));   // continua no mesmo projeto, se ele ainda estiver na lista
    window.scrollTo({ top: pos * stepH(), behavior: 'instant' });
    draw();
  }
  function tick(time) {
    // mesma velocidade em qualquer tela: a suavização usa o tempo, não o número de quadros
    var t = target(), ease = 1 - Math.exp(-(time - last || 16) / 110); last = time;
    if (Math.abs(t - pos) > .0005) { pos = still ? t : pos + (t - pos) * ease; if (Math.abs(t - pos) <= .0005) pos = t; draw(); }
    requestAnimationFrame(tick);
  }
  all.forEach(function (it) {
    it.row.addEventListener('click', function (e) {
      var i = items.indexOf(it);
      if (plays(e, i)) return;
      if (i === active || e.metaKey || e.ctrlKey || e.shiftKey) return;   // linha ativa: abre o projeto
      e.preventDefault();
      window.scrollTo({ top: i * stepH(), behavior: still ? 'auto' : 'smooth' });
    });
  });
  all.forEach(function (it) { it.photo.addEventListener('click', function (e) { plays(e, items.indexOf(it)); }); });
  // site.js marca o filtro ativo e guarda no endereço (#assignments); aqui só se refaz a lista
  if (bar) bar.addEventListener('click', function (e) { var a = e.target.closest('a'); if (a) filter(a.dataset.filter); });
  function fromHash() { filter(decodeURIComponent(location.hash.slice(1))); }
  window.addEventListener('hashchange', fromHash);
  window.addEventListener('resize', function () { pos = target(); draw(); });
  if (history.scrollRestoration && !location.hash) window.addEventListener('load', function () { pos = target(); draw(); });
  fromHash();
  requestAnimationFrame(tick);
})();
