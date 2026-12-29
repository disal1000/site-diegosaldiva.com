// Página /scroll/: borda de vidro e franjas coloridas nas fotos fora do centro (WebGL2).
// A foto parada no centro continua sendo a imagem original, sem nenhum efeito.
window.scrollGlass = function (stage) {
  var RIM = 30, BEND = 44, FRINGE = 15, BLUR = 6.5, PAD = 40;   // em px: largura do vidro, curvatura, franja, desfoque
  var canvas = document.createElement('canvas');
  var gl = canvas.getContext('webgl2', { alpha: true, premultipliedAlpha: true, antialias: false });
  if (!gl) return null;
  canvas.className = 'sc-gl';
  stage.insertBefore(canvas, stage.firstChild);
  var VS = '#version 300 es\nin vec2 q;uniform vec2 view,center,size_;uniform float pad;out vec2 p;' +
    'void main(){p=q*(size_*.5+pad);vec2 c=(center+p)/view*2.-1.;gl_Position=vec4(c.x,-c.y,0,1);}';
  var FS = '#version 300 es\nprecision highp float;in vec2 p;out vec4 o;uniform sampler2D tex;uniform vec2 size_;' +
    'uniform float side,amt,rim,bend,fringe,blur,lod;uniform vec3 paper;const int N=40;' +
    'void main(){vec2 h=size_*.5;' +
    // vidro: perto da borda a imagem se dobra para dentro, como numa lente
    'vec2 e=h-abs(p);float d=min(e.x,e.y);float k=clamp(1.-d/rim,0.,1.);k=k*k*amt;' +
    'vec2 w=vec2(exp(-max(e.x,0.)/rim*3.),exp(-max(e.y,0.)/rim*3.));vec2 n=normalize(w+1e-4)*sign(p);' +
    'vec2 dir=vec2(.62,.78)*side+p/h*.25;vec3 col=vec3(0),wt=vec3(0),cv=vec3(0);float j=fract(sin(dot(gl_FragCoord.xy,vec2(12.9898,78.233)))*43758.5453)*.35+.32;' +
    'for(int i=0;i<N;i++){float t=(float(i)+j)/float(N);float a=float(i)*2.39996+j*6.283;' +
    'vec2 disk=vec2(cos(a),sin(a))*sqrt(fract(float(i)*.618+j))*blur*amt*1.6;' +
    // cada amostra é uma cor do espectro, deslocada um pouco mais ou menos
    'vec2 s=p+disk+dir*(t-.5)*fringe*amt*(.55+.75*k);' +
    'vec2 a2=abs(s);float in_=smoothstep(.75,-.75,a2.x-h.x)*smoothstep(.75,-.75,a2.y-h.y);' +
    'vec2 r=s-n*k*bend;vec2 uv=clamp(r/size_+.5,0.,1.);' +
    'vec3 c=vec3(max(0.,1.-abs(t-.12)*2.6),max(0.,1.-abs(t-.5)*2.6),max(0.,1.-abs(t-.88)*2.6));' +
    'col+=textureLod(tex,uv,lod*amt).rgb*in_*c;cv+=in_*c;wt+=c;}' +
    'col/=wt;cv/=wt;' +
    // brilho fino do vidro
    'float shine=exp(-pow((d-5.)/3.,2.))*.10*amt*step(0.,d);col+=shine*cv;' +
    'float A=max(cv.r,max(cv.g,cv.b));vec3 c2=col+paper*(1.-cv);o=vec4(max(c2-paper*(1.-A),0.),A)*(1.-.12*amt);}';
  function sh(t, src) { var s = gl.createShader(t); gl.shaderSource(s, src); gl.compileShader(s); if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(s)); return s; }
  var pr = gl.createProgram();
  gl.attachShader(pr, sh(gl.VERTEX_SHADER, VS)); gl.attachShader(pr, sh(gl.FRAGMENT_SHADER, FS)); gl.linkProgram(pr); gl.useProgram(pr);
  var U = {}; ['view', 'center', 'size_', 'pad', 'side', 'amt', 'rim', 'bend', 'fringe', 'blur', 'lod', 'paper'].forEach(function (n) { U[n] = gl.getUniformLocation(pr, n); });
  gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer());
  gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 1, -1, -1, 1, 1, 1]), gl.STATIC_DRAW);
  var q = gl.getAttribLocation(pr, 'q'); gl.enableVertexAttribArray(q); gl.vertexAttribPointer(q, 2, gl.FLOAT, false, 0, 0);
  gl.enable(gl.BLEND); gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA);
  gl.uniform3f(U.paper, 241 / 255, 239 / 255, 234 / 255);
  var tex = new Map(), lost = false;   // uma textura por foto próxima do centro
  canvas.addEventListener('webglcontextlost', function () { lost = true; canvas.remove(); });
  function drop(k) { if (tex.has(k)) { gl.deleteTexture(tex.get(k).t); tex.delete(k); } }
  function texture(k, img, w, h) {   // reduz ao tamanho em que aparece, para não ocupar memória à toa
    if (tex.has(k) && tex.get(k).w === w) return tex.get(k).t;
    drop(k);
    var c = document.createElement('canvas'); c.width = w; c.height = h;
    var x = c.getContext('2d'); x.imageSmoothingQuality = 'high'; x.drawImage(img, 0, 0, w, h);
    var t = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, t);
    gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, c); gl.generateMipmap(gl.TEXTURE_2D);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR_MIPMAP_LINEAR);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
    tex.set(k, { t: t, w: w }); return t;
  }
  return function (photos, pos, gap, amount) {   // desenha; devolve false se a placa de vídeo falhou
    if (lost) return false;
    var W = stage.clientWidth, H = stage.clientHeight, R = Math.min(window.devicePixelRatio || 1, 2), small = W < 700 ? .6 : 1;
    if (canvas.width !== Math.round(W * R) || canvas.height !== Math.round(H * R)) { canvas.width = Math.round(W * R); canvas.height = Math.round(H * R); }
    gl.viewport(0, 0, canvas.width, canvas.height); gl.clearColor(0, 0, 0, 0); gl.clear(gl.COLOR_BUFFER_BIT);
    gl.uniform2f(U.view, W, H); gl.uniform1f(U.pad, PAD); gl.uniform1f(U.rim, RIM * small); gl.uniform1f(U.bend, BEND * small);
    gl.uniform1f(U.fringe, FRINGE * small); gl.uniform1f(U.blur, BLUR * small); gl.uniform1f(U.lod, 1.6 + Math.log2(R));
    tex.forEach(function (v, p) { if (photos.indexOf(p) < 0) drop(p); });
    photos.forEach(function (p, k) {
      var d = k - pos, img = p.querySelector('img'), a = amount(d);
      if (Math.abs(d) > 4) drop(p);
      var ready = Math.abs(d) <= 1.7 && img.complete && img.naturalWidth > 0;
      img.style.opacity = ready && a > 0 ? 0 : 1;
      if (!ready || !a) return;
      var w = img.offsetWidth, h = img.offsetHeight;
      gl.bindTexture(gl.TEXTURE_2D, texture(p, img, Math.round(w * R), Math.round(h * R)));
      gl.uniform2f(U.center, W / 2, p.offsetTop + d * gap); gl.uniform2f(U.size_, w, h); gl.uniform1f(U.amt, a); gl.uniform1f(U.side, d < 0 ? -1 : 1);
      gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4);
    });
    return true;
  };
};
