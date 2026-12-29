// Página de teste /scroll/: posição da rolagem -> foto no centro, linha ativa na lista e título
(function () {
  var stage = document.querySelector('.sc-stage');
  if (!stage) return;
  var photos = [].slice.call(stage.querySelectorAll('.sc-photo')), rows = [].slice.call(stage.querySelectorAll('.sc-list a'));
  var list = stage.querySelector('.sc-list'), now = stage.querySelector('.sc-now'), h1 = now.querySelector('h1'), sub = now.querySelector('p');
  var steps = document.querySelectorAll('.sc-step'), n = photos.length, pos = -1, active = -1, timer;
  var still = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  var GAP = .67;      // distância entre as fotos (fração da altura da tela)
  var MAX_BLUR = 13;  // desfoque, em px, das fotos vizinhas
  function target() { return Math.max(0, Math.min(n - 1, window.scrollY / steps[0].offsetHeight)); }
  function load(i) {
    var img = photos[i] && photos[i].querySelector('img');
    if (img && !img.getAttribute('src')) img.src = img.getAttribute('data-img');
  }
  function setActive(i) {
    active = i;
    for (var k = i - 2; k <= i + 3; k++) load(k);
    photos.forEach(function (p, k) { p.classList.toggle('on', k === i); p.tabIndex = -1; });
    rows.forEach(function (r, k) { r.classList.toggle('on', k === i); });
    now.classList.add('swap'); clearTimeout(timer);
    timer = setTimeout(function () {
      h1.textContent = rows[i].dataset.title;
      sub.textContent = rows[i].dataset.cat + ' — ' + (i + 1) + ' / ' + n;
      now.classList.remove('swap');
    }, still ? 0 : 160);
  }
  function draw() {
    var gap = innerHeight * GAP;
    photos.forEach(function (p, k) {
      var d = k - pos;
      p.style.transform = 'translate(-50%, -50%) translateY(' + d * gap + 'px)';
      // nítida no centro; desfoca conforme se afasta, com uma folga para a foto parada ficar perfeita
      var out = Math.min(1, Math.max(0, (Math.abs(d) - .06) / .94));
      p.style.filter = out ? 'blur(' + (out * MAX_BLUR).toFixed(1) + 'px)' : 'none';
      p.style.opacity = 1 - out * .25;
      p.style.visibility = Math.abs(d) > 1.7 ? 'hidden' : 'visible';
    });
    list.style.transform = 'translateY(' + (-12 - pos * 24) + 'px)';
    rows.forEach(function (r, k) { var d = Math.abs(k - pos); r.style.opacity = d < .5 ? 1 : Math.max(.12, .62 - d * .07); });
    var i = Math.round(pos); if (i !== active) setActive(i);
  }
  var last = 0;
  function tick(time) {
    // mesma velocidade em qualquer tela: a suavização usa o tempo, não o número de quadros
    var t = target(), ease = 1 - Math.exp(-(time - last || 16) / 110); last = time;
    if (Math.abs(t - pos) > .0005) { pos = (still || pos < 0) ? t : pos + (t - pos) * ease; if (Math.abs(t - pos) <= .0005) pos = t; draw(); }
    requestAnimationFrame(tick);
  }
  rows.forEach(function (r, i) {
    r.addEventListener('click', function (e) {
      if (i === active || e.metaKey || e.ctrlKey || e.shiftKey) return;   // linha ativa: abre o projeto
      e.preventDefault();
      window.scrollTo({ top: i * steps[0].offsetHeight, behavior: still ? 'auto' : 'smooth' });
    });
  });
  window.addEventListener('resize', function () { pos = target(); draw(); });
  requestAnimationFrame(tick);
})();
