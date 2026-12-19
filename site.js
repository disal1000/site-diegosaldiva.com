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
