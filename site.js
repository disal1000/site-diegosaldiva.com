// Slideshows
document.querySelectorAll('.g-slideshow').forEach(function (s) {
  var slides = s.querySelectorAll('.s-i'), n = slides.length, i = 0;
  var count = s.querySelector('.s-count');
  function go(d) {
    slides[i].classList.remove('on');
    i = (i + d + n) % n;
    slides[i].classList.add('on');
    count.textContent = (i + 1) + ' / ' + n;
  }
  s.querySelector('.s-prev').onclick = function () { go(-1); };
  s.querySelector('.s-next').onclick = function () { go(1); };
  if (s.dataset.auto) setInterval(function () { go(1); }, +s.dataset.auto);
  if (n < 2) { s.querySelector('.s-count').style.display = 'none'; }
});

// Zoom em tela cheia, com navegação entre as fotos da página
(function () {
  var imgs = Array.prototype.slice.call(document.querySelectorAll('img[data-zoom]'));
  if (!imgs.length) return;
  var box, pic, idx = 0;
  function show(k) {
    idx = (k + imgs.length) % imgs.length;
    pic.src = imgs[idx].dataset.zoom;
  }
  function close() { if (box) { box.remove(); box = null; } }
  function open(k) {
    box = document.createElement('div');
    box.className = 'lightbox';
    box.innerHTML = '<img alt=""><button class="lb-prev" aria-label="Previous"></button>' +
      '<button class="lb-next" aria-label="Next"></button><button class="lb-close" aria-label="Close">×</button>';
    pic = box.querySelector('img');
    box.querySelector('.lb-prev').onclick = function (e) { e.stopPropagation(); show(idx - 1); };
    box.querySelector('.lb-next').onclick = function (e) { e.stopPropagation(); show(idx + 1); };
    box.onclick = close;
    document.body.appendChild(box);
    show(k);
  }
  imgs.forEach(function (im, k) { im.addEventListener('click', function () { open(k); }); });
  document.addEventListener('keydown', function (e) {
    if (!box) return;
    if (e.key === 'Escape') close();
    if (e.key === 'ArrowLeft') show(idx - 1);
    if (e.key === 'ArrowRight') show(idx + 1);
  });
})();

// Fotos arrastáveis (como no Cargo): só as marcadas com data-drag, só com mouse/caneta.
// Um clique sem arrastar continua abrindo a foto em tela cheia.
(function () {
  var figs = document.querySelectorAll('[data-drag]');
  if (!figs.length || !window.matchMedia('(pointer: fine)').matches) return;
  var top = 1000, cur = null;
  figs.forEach(function (fig) {
    fig._x = 0; fig._y = 0;
    var img = fig.querySelector('img');
    if (img) img.draggable = false;
    fig.classList.add('draggable');
    fig.addEventListener('pointerdown', function (e) {
      if (e.pointerType === 'touch' || e.button !== 0) return;
      cur = { fig: fig, sx: e.clientX, sy: e.clientY, moved: false };
      fig.style.zIndex = ++top;
      e.preventDefault(); // evita selecionar texto
    });
    // se arrastou, o clique que vem em seguida não abre o zoom
    fig.addEventListener('click', function (e) {
      if (fig._justDragged) { e.stopPropagation(); e.preventDefault(); fig._justDragged = false; }
    }, true);
  });
  document.addEventListener('pointermove', function (e) {
    if (!cur) return;
    var dx = e.clientX - cur.sx, dy = e.clientY - cur.sy, f = cur.fig;
    if (!cur.moved && Math.abs(dx) + Math.abs(dy) < 4) return;
    cur.moved = true; f.classList.add('dragging');
    f.style.transform = 'translate(' + (f._x + dx) + 'px,' + (f._y + dy) + 'px)';
  });
  document.addEventListener('pointerup', function (e) {
    if (!cur) return;
    var f = cur.fig;
    if (cur.moved) {
      f._x += e.clientX - cur.sx; f._y += e.clientY - cur.sy;
      f._justDragged = true;
      setTimeout(function () { f._justDragged = false; }, 0);
    }
    f.classList.remove('dragging');
    cur = null;
  });
})();
