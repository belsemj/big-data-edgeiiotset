// La page de départ : le réseau vivant et les intrus.
export default monter((boite, data) => {
  const v = {}, une = html('section', { class: 'une' }, boite), s = svg('svg', { class: 'net', 'aria-hidden': 'true' }, une);
  const t = html('div', { class: 'titre' }, une);
  html('p', { class: 'fort' }, t, 'Projet Big Data, ENIT, 2026/2027');
  const h1 = html('h1', {}, t); h1.append('Prochain', html('br'), 'arrêt\u00a0:');
  const tableau = html('span', { class: 'fl' }, t);
  html('p', { class: 'chapo' }, t, "Cette application contrôle les messages d'un réseau d'objets connectés. Elle laisse passer les messages normaux et elle arrête les attaques.");
  const lance = html('div', { class: 'lance' }, t), go = html('button', { class: 'btn noir', type: 'button' }, lance, 'Commencer le contrôle'), jet = html('button', { class: 'btn', type: 'button' }, lance, 'Lancer un intrus');
  const dit = html('p', { class: 'pris', 'aria-live': 'polite' }, t, 'Vous pouvez aussi cliquer sur une ligne.');

  const trois = html('ul', { class: 'trois' }, boite);
  [['voyageur', 'Le voyageur est un message', 'Un capteur, une caméra ou un intrus envoie des messages sur le réseau.'],
   ['ticket', 'Son ticket contient 46 informations', 'Par exemple la taille du message, son protocole ou son numéro.'],
   ['foret', 'Le contrôleur est le modèle', '100 arbres de décision lisent le ticket, puis ils votent.']].forEach(([k, a, b]) => {
    const l = html('li', {}, trois), d = svg('svg', { viewBox: '0 0 120 62', 'aria-hidden': 'true' }, l);
    if (k === 'voyageur') [[0, 8], [0, 40], [1, 72]].forEach(([x, g]) => homme(x, svg('g', { transform: `translate(${g} 2)` }, d), 59));
    if (k === 'ticket') { svg('path', { d: 'M4 6H112V22A9 9 0 0 0 112 40V56H4V40A9 9 0 0 0 4 22Z', fill: '#fff0b3', stroke: '#15171c', 'stroke-width': 3 }, d); svg('path', { d: 'M22 20H70M22 31H94M22 42H56M78 42H94', stroke: '#15171c', 'stroke-width': 5 }, d); }
    if (k === 'foret') for (let i = 0; i < 5; i++) svg('use', { href: '#arbre', x: 2 + i * 23, y: 10, width: 24, height: 46, class: i === 3 ? 'n' : 'a' }, d);
    html('h3', {}, l, a); html('p', {}, l, b);
  });
  html('p', { class: 'auteurs' }, boite, 'Belsem Jemai et Amira Ferchichi');

  let V = [], P = [], I = [], C = [0, 0], U = 8, k = 8, R = 50, pris = 0, raf = 0, t0 = 0, auto = 0, tour = 0;
  const trace = () => {
    const W = s.clientWidth, H = s.clientHeight; if (!W || !H) return;
    const pile = W < 760; U = pile ? W / 52 : Math.min(11, W / 160); k = pile ? U * .5 : U * .92;
    const cx = pile ? W * .56 : W - 42 * U, cy = pile ? H * .52 : H * .55, b = H + 5 * U, g = W + 5 * U, h = -5 * U, q = (x, y) => [cx + x * k, cy + y * k]; C = [cx, cy];
    s.setAttribute('viewBox', `0 0 ${W} ${H}`); s.replaceChildren(); V = []; P = []; I = [];
    const encre = pile ? [[h, cy + 22 * k], q(-22, 22), q(0, 0), q(30, 0), q(44, -14), [g, cy - 14 * k]] : [[cx - 37 * U, b], q(-37, 30), q(-7, 0), q(17, 0), q(30, -13), [g, cy - 13 * k]];
    const F = [
      ['#dfa800', 1.6, [[g, cy + 13 * k], q(32, 13), q(-9, -28), [cx - 9 * k, h]]],
      ['#dfa800', 1.6, [[cx + 14 * k, b], q(14, 32), q(41, 5), [cx + 41 * k, h]]],
      ['#fff', 2.3, [[g, cy + 26 * k], q(26, 26), q(0, 0), q(-22, -22), [cx - 22 * k, h]], '#15171c'],
      ['#1749b8', 2.3, [[cx - 19 * k, b], q(-19, 19), q(0, 0), q(23, -23), [cx + 23 * k, h]], '#fff'],
      ['#15171c', 2.7, encre, '#ffc800']];
    F.forEach(([c, w, pts, pt]) => {
      const e = svg('path', { d: courbe(pts, 5 * k), fill: 'none', stroke: c, 'stroke-width': w * k }, s); if (!pt) return;
      const n = e.getTotalLength(), l = { e, n, pt }; let m = 1e9;
      for (let i = 0; i <= 200; i++) { const p = e.getPointAtLength(n * i / 200), d = Math.hypot(p.x - cx, p.y - cy); if (d < m) { m = d; l.c = n * i / 200; } }
      V.push(l);
    });
    V.forEach((l, j) => { for (let i = 0; i < Math.round(l.n / (8.5 * k)); i++) P.push({ l, d: (i * 8.5 + j * 3) * k, e: svg('circle', { r: .78 * k, fill: l.pt }, s) }); });
    [[-22, -22], [23, -23], [26, 26], [-19, 19]].forEach(([x, y]) => { const p = q(x, y); svg('circle', { cx: p[0], cy: p[1], r: 1.9 * k, fill: '#fff', stroke: '#15171c', 'stroke-width': .9 * k }, s); });
    R = (pile ? 8 : 6.4) * k; svg('circle', { cx, cy, r: R, fill: '#fff', stroke: '#15171c', 'stroke-width': 1.7 * k }, s);
    svg('text', { x: cx, y: cy + .75 * k, 'text-anchor': 'middle', 'font-weight': 800, 'font-size': Math.max(pile ? 11 : 13, 2.3 * k) }, s).textContent = 'Contrôle';
    pose();
  };
  const pose = () => P.concat(I).forEach(p => { const q = p.l.e.getPointAtLength(p.d); p.e.setAttribute('transform', `translate(${q.x} ${q.y})`); });
  const intrus = (l = V[Math.random() * V.length | 0], d = 0) => { if (!l) return; const e = svg('g', {}, s), r = Math.max(k, 5.5); svg('circle', { r: 2.1 * r, fill: '#fff' }, e); svg('circle', { r: 1.65 * r, fill: '#e2341d' }, e); I.push({ l, d, e }); pose(); if (calme.matches) arrete(I[I.length - 1]); };
  const arrete = p => {
    p.e.remove(); I = I.filter(x => x !== p); pris++; dit.textContent = `${pris} intrus arrêté${pris > 1 ? 's' : ''}`;
    const r = svg('circle', { cx: C[0], cy: C[1], r: R, fill: 'none', stroke: '#e2341d', 'stroke-width': 1.7 * k }, s); r.style.transformOrigin = `${C[0]}px ${C[1]}px`;
    r.animate([{ transform: 'scale(1)', opacity: 1 }, { transform: 'scale(2.1)', opacity: 0 }], { duration: calme.matches ? 1 : 650, easing: 'ease-out' }).onfinish = () => r.remove();
  };
  const pas = x => {
    if (!boite.isConnected) return; const dt = Math.min(.05, (x - t0) / 1000); t0 = x;
    P.forEach(p => { p.d += dt * 7 * k; if (p.d > p.l.n) p.d -= p.l.n; });
    I.slice().forEach(p => { p.d += dt * 15 * k; if (p.d >= p.l.c - .8 * R) arrete(p); });
    if ((auto += dt) > 4.5) { auto = 0; intrus(); }
    pose(); raf = requestAnimationFrame(pas);
  };
  s.addEventListener('click', ev => {
    const r = s.getBoundingClientRect(), x = ev.clientX - r.left, y = ev.clientY - r.top; let m = 1e9, o;
    V.forEach(l => { for (let i = 0; i <= 80; i++) { const d = l.c * i / 80, p = l.e.getPointAtLength(d), z = Math.hypot(p.x - x, p.y - y); if (z < m) { m = z; o = [l, d]; } } }); if (o) intrus(...o);
  });
  jet.onclick = () => { for (let i = 0; i < 3; i++) setTimeout(() => intrus(V[i]), i * 180); };
  go.onclick = () => v.dire('commencer', true);
  const annonce = async () => { const moi = ++tour; for (const m of ['DDOS', 'INJECTION', 'RANSOMWARE', "L'INTRUS"]) { if (moi !== tour || !boite.isConnected) return; volets(tableau, m, 10, true); await dodo(1500); } };
  tableau.onclick = annonce;
  const vigie = new ResizeObserver(trace); vigie.observe(s); document.fonts?.ready.then(trace);
  if (calme.matches) volets(tableau, "L'INTRUS", 10, true); else { t0 = performance.now(); raf = requestAnimationFrame(pas); annonce(); }
  v.fin = () => { cancelAnimationFrame(raf); vigie.disconnect(); tour++; };
  return v;
});
