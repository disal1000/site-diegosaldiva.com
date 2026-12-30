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

// "Read more": recolhe blocos de texto muito longos (só texto, sem fotos).
// Desligado na página quando o body tem data-no-collapse (opção no painel).
(function () {
  if (document.body.hasAttribute('data-no-collapse')) return;
  var MEDIA = 'img,figure,iframe,.g-freeform,.g-slideshow,.g-grid,.g-justify,.g-columns';
  var MAX_LINES = 18, SHOW_LINES = 10;
  function setup() {
    var main = document.querySelector('main');
    if (!main) return;
    var blocks = [];
    main.querySelectorAll('*').forEach(function (e) {
      if (e.matches(MEDIA) || e.querySelector(MEDIA)) return;
      if (blocks.some(function (b) { return b.contains(e); })) return;
      var len = e.textContent.trim().length;
      if (len < 500) return;
      var par = e.parentElement;
      // usa o maior bloco de texto (sobe enquanto o pai também for só texto)
      if (par && par !== main && !par.querySelector(MEDIA) && par.textContent.trim().length <= len * 1.02) return;
      // se o bloco é um conjunto de colunas e quase todo o texto está numa delas, usa essa coluna
      while (e.classList.contains('cols')) {
        var best = null;
        Array.prototype.forEach.call(e.children, function (c) {
          if (!best || c.textContent.trim().length > best.textContent.trim().length) best = c;
        });
        if (!best || best.textContent.trim().length < len * 0.8) break;
        e = best;
      }
      blocks.push(e);
    });
    blocks.forEach(function (b) {
      var lh = parseFloat(getComputedStyle(b).lineHeight) || 26;
      if (b.scrollHeight <= lh * MAX_LINES) return;
      var host = null;
      // bloco que é uma coluna lado a lado (flex): recolhe o conteúdo dentro dela
      // e põe o botão embaixo, na mesma coluna
      if (getComputedStyle(b.parentElement).display.indexOf('flex') >= 0) {
        var inner = document.createElement('div');
        while (b.firstChild) inner.appendChild(b.firstChild);
        b.appendChild(inner);
        host = b; b = inner;
      }
      var shown = Math.round(lh * SHOW_LINES);
      b.classList.add('rm-block', 'rm-closed');
      b.style.maxHeight = shown + 'px';
      var btn = document.createElement('button');
      btn.type = 'button';
      btn.className = 'rm-toggle';
      btn.textContent = 'Read more';
      btn.setAttribute('aria-expanded', 'false');
      btn.onclick = function () {
        var open = b.classList.contains('rm-closed');
        b.classList.toggle('rm-closed', !open);
        b.style.maxHeight = open ? b.scrollHeight + 'px' : shown + 'px';
        btn.textContent = open ? 'Read less' : 'Read more';
        btn.setAttribute('aria-expanded', String(open));
        if (!open && b.getBoundingClientRect().top < 0) b.scrollIntoView({ behavior: 'smooth' });
        if (open) setTimeout(function () { if (!b.classList.contains('rm-closed')) b.style.maxHeight = 'none'; }, 450);
      };
      if (host) host.appendChild(btn); else b.insertAdjacentElement('afterend', btn);
    });
  }
  (document.fonts && document.fonts.ready ? document.fonts.ready : Promise.resolve()).then(setup);
})();

// Formulário de contato: envia sem sair da página e mostra o resultado
(function () {
  var f = document.querySelector('.contact-form');
  if (!f || !window.fetch) return;
  var status = f.querySelector('.cf-status'), btn = f.querySelector('button');
  f.addEventListener('submit', function (e) {
    e.preventDefault();
    btn.disabled = true; status.className = 'cf-status'; status.textContent = 'Sending…';
    fetch(f.action, { method: 'POST', headers: { Accept: 'application/json' }, body: new FormData(f) })
      .then(function (r) { return r.json(); })
      .then(function (d) {
        if (!d.success) throw new Error(d.message || 'error');
        f.reset(); status.classList.add('ok');
        status.textContent = 'Thank you! Your message has been sent.';
      })
      .catch(function () {
        status.classList.add('err');
        status.textContent = 'Sorry, the message could not be sent. Please write to mail@diegosaldiva.com.';
      })
      .then(function () { btn.disabled = false; });
  });
})();

// Filtros da home por tag (All / Personal / Assignments). O filtro fica no endereço (#personal).
(function () {
  var bar = document.querySelector('.filters');
  if (!bar) return;
  var links = bar.querySelectorAll('a'), items = document.querySelectorAll('.g-thumbs .t-i, .inc[data-tags]');
  function apply() {
    var tag = decodeURIComponent(location.hash.slice(1));
    var known = Array.prototype.some.call(links, function (a) { return a.dataset.filter === tag; });
    if (!known) tag = '';
    links.forEach(function (a) { a.classList.toggle('on', a.dataset.filter === tag); });
    items.forEach(function (it) {
      var show = !tag || (' ' + it.dataset.tags + ' ').indexOf(' ' + tag + ' ') >= 0;
      it.classList.toggle('t-hidden', !show);
    });
    // esconde grades que ficaram vazias
    document.querySelectorAll('.g-thumbs').forEach(function (g) {
      g.classList.toggle('t-hidden', !g.querySelector('.t-i:not(.t-hidden)'));
    });
  }
  bar.addEventListener('click', function (e) {
    var a = e.target.closest('a');
    if (!a) return;
    e.preventDefault();
    var tag = a.dataset.filter;
    history.replaceState(null, '', tag ? '#' + tag : location.pathname + location.search);
    apply();
    // páginas reunidas (MAR): a linha de filtros é fixa, então a troca volta ao começo do trabalho escolhido
    if (bar.classList.contains('inc-filters')) {
      var first = document.querySelector('.inc:not(.t-hidden)');
      var y = first.getBoundingClientRect().top + window.scrollY - bar.offsetHeight - document.querySelector('.site-header').offsetHeight;
      if (window.scrollY > y) window.scrollTo({ top: y, behavior: 'instant' });
    }
  });
  window.addEventListener('hashchange', apply);
  apply();
})();

// Home em índice: ao passar o mouse (ou focar com o teclado) num nome, a foto aparece grande atrás do texto.
// Na lista grande (embaixo), clicar no nome traz a foto para a frente como slideshow; o × a devolve para trás.
(function () {
  var box = document.querySelector('.hi-hover');
  if (!box) return;
  var img = box.querySelector('img'), titleEl = box.querySelector('.hi-title'), countEl = box.querySelector('.hi-count');
  var list = [], idx = 0, opener = null;
  function isOpen() { return box.classList.contains('open'); }
  function show(e) {
    if (isOpen()) return;
    var a = e.target.closest && e.target.closest('[data-img]');
    if (!a) return;
    img.src = a.getAttribute('data-img');
    box.classList.add('on');
  }
  function hide(e) {
    if (isOpen()) return;
    if (e.target.closest && e.target.closest('[data-img]')) box.classList.remove('on');
  }
  function go(k) {
    idx = (k + list.length) % list.length;
    img.src = list[idx];
    countEl.textContent = list.length > 1 ? (idx + 1) + ' / ' + list.length : '';
  }
  function open(a) {
    var base = a.getAttribute('data-img');
    var prefix = base.slice(0, base.indexOf('img/'));   // mesmo prefixo relativo de data-img
    list = a.getAttribute('data-photos').split(' ').map(function (p) { return prefix + p; });
    opener = a;
    titleEl.textContent = a.getAttribute('data-title') || '';
    box.classList.toggle('single', list.length < 2);
    box.classList.add('on', 'open');
    box.setAttribute('aria-hidden', 'false');
    go(0);
    list.forEach(function (p) { new Image().src = p; });
    box.querySelector('.hi-close').focus({ preventScroll: true });
  }
  function close() {
    box.classList.remove('open', 'on', 'single');
    box.setAttribute('aria-hidden', 'true');
    if (opener) opener.focus({ preventScroll: true });
  }
  document.addEventListener('mouseover', show);
  document.addEventListener('mouseout', hide);
  document.addEventListener('focusin', show);
  document.addEventListener('focusout', hide);
  document.addEventListener('click', function (e) {
    var a = e.target.closest && e.target.closest('a[data-photos]');
    if (!a || e.metaKey || e.ctrlKey || e.shiftKey) return;
    e.preventDefault();
    open(a);
  });
  box.querySelector('.hi-prev').addEventListener('click', function () { if (list.length > 1) go(idx - 1); });
  box.querySelector('.hi-next').addEventListener('click', function () { if (list.length > 1) go(idx + 1); });
  box.querySelector('.hi-close').addEventListener('click', close);
  document.addEventListener('keydown', function (e) {
    if (!isOpen()) return;
    if (e.key === 'Escape') close();
    if (e.key === 'ArrowRight' && list.length > 1) go(idx + 1);
    if (e.key === 'ArrowLeft' && list.length > 1) go(idx - 1);
  });
  // pré-carrega as fotos do mouse depois que a página termina de abrir, para o efeito ser imediato
  window.addEventListener('load', function () {
    if (!window.matchMedia('(hover: hover)').matches) return;
    setTimeout(function () {
      document.querySelectorAll('[data-img]').forEach(function (a) { new Image().src = a.getAttribute('data-img'); });
    }, 300);
  });
})();

// Fotos surgem subindo suavemente ao entrar na tela (como a "scroll animation" do Cargo)
(function () {
  if (!("IntersectionObserver" in window) || window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;
  var figs = document.querySelectorAll("main .ff-i, main .mi, main .j-i, main .c-i, main .gr-i");
  if (!figs.length) return;
  var io = new IntersectionObserver(function (entries) {
    entries.forEach(function (e) {
      if (e.isIntersecting) { e.target.classList.add("in"); io.unobserve(e.target); }
    });
  }, { rootMargin: "0px 0px -8% 0px", threshold: 0.05 });
  figs.forEach(function (f) { f.classList.add("reveal"); io.observe(f); });
})();

// Menu do celular: abre e fecha o painel; se a página tem o filtro escolhido, usa o filtro em vez de sair dela.
(function () {
  var btn = document.querySelector('.menu-btn'), menu = document.getElementById('menu'), root = document.documentElement;
  if (!btn || !menu) return;
  function set(open) {
    root.classList.toggle('menu-open', open);
    btn.setAttribute('aria-expanded', open); btn.setAttribute('aria-label', open ? 'Close menu' : 'Menu');
    menu.inert = !open;
  }
  btn.addEventListener('click', function () { set(!root.classList.contains('menu-open')); });
  document.addEventListener('keydown', function (e) { if (e.key === 'Escape' && root.classList.contains('menu-open')) { set(false); btn.focus(); } });
  menu.querySelectorAll('a').forEach(function (a) {
    if (a.host === location.host && a.pathname === location.pathname) a.setAttribute('aria-current', 'page');
    a.addEventListener('click', function (e) {
      var f = a.dataset.tag && document.querySelector('.filters a[data-filter="' + a.dataset.tag + '"]');
      if (f && !e.metaKey && !e.ctrlKey) {
        e.preventDefault(); f.click();
        if (!document.querySelector('.sc-stage')) window.scrollTo({ top: 0, behavior: 'instant' });
      }
      set(false);
    });
  });
  window.matchMedia('(min-width: 701px)').addEventListener('change', function () { set(false); });
  window.addEventListener('pageshow', function (e) { if (e.persisted) set(false); });   // voltar no navegador
})();
