// Le contrôle en direct : chaque voyageur est un message classé par le modèle, côté Python.
export default monter((boite, data) => {
  const v = {}, p = html('section', { class: 'panneau' }, boite);
  const tete = html('div', { class: 'tete' }, p), ecran = html('div', { class: 'ecran', 'aria-live': 'off' }, tete), lit = html('b', {}, ecran), sous = html('span', {}, ecran);
  const bt = html('div', { class: 'choix' }, tete), go = html('button', { class: 'btn plein', type: 'button' }, bt), zero = html('button', { class: 'btn', type: 'button' }, bt, 'Remettre à zéro');
  const scene = html('div', { class: 'scene' }, p), s = svg('svg', { preserveAspectRatio: 'xMidYMid meet', 'aria-hidden': 'true' }, scene);
  svg('path', { d: courbe([[-1500, 210], [430, 210], [528, 112], [2500, 112]], 40), stroke: '#fff', 'stroke-width': 17, fill: 'none' }, s);
  svg('path', { d: courbe([[430, 210], [522, 302], [2500, 302]], 40), stroke: '#ffc800', 'stroke-width': 17, fill: 'none' }, s);
  const rond = svg('circle', { cx: 430, cy: 210, r: 33, fill: '#23262e', stroke: '#fff', 'stroke-width': 12 }, s), foule = svg('g', {}, s);
  const quais = [html('p', { class: 'quai' }, scene, 'Laissé passer'), html('p', { class: 'quai bas' }, scene, 'Arrêté')];
  const cs = html('div', { class: 'compteurs' }, p), C = ['messages', 'attaques arrêtées', 'attaques manquées', 'fausses alertes'].map(t => { const q = html('p', {}, cs), f = html('span', { class: 'fl' }, q); q.append(t); return f; });
  const bas = html('div', { class: 'suite' }, boite), g = html('div', {}, bas), d = html('div', {}, bas);
  html('h3', {}, g, 'Derniers messages'); const tab = html('table', { class: 'affichage' }, g);
  const tr0 = html('tr', {}, html('thead', {}, tab)); ['Heure', 'Vrai type', 'Réponse du modèle', 'Confiance', 'Résultat'].forEach(t => html('th', { scope: 'col' }, tr0, t)); const corps = html('tbody', {}, tab);
  html('h3', {}, d, 'Types annoncés par le modèle'); const prises = html('div', { class: 'barres' }, d);

  let n = [0, 0, 0, 0], types = {}, vus = [], sale = false, tour = 0, dernier = null, file = 0;
  const peint = () => {
    sale = false; C.forEach((e, i) => volets(e, n[i], i < 2 ? 4 : 3));
    corps.replaceChildren(); for (let i = 0; i < 6; i++) { const m = vus[i], l = html('tr', {}, corps); (m ? [m.h, m.r, m.p, m.c + '\u00a0%', m.q] : ['', '', '', '', '']).forEach((t, j) => html('td', j === 4 && m && m.q !== 'Correct' ? { class: 'faute' } : {}, l, t)); }
    const L = Object.entries(types).sort((x, y) => y[1] - x[1]).slice(0, 8); barres(prises, L.map(([k, x]) => [k, x, nb(x)])); prises.dataset.vide = L.length ? '' : 'oui';
  };
  const horloge = setInterval(() => { if (sale) peint(); }, 420);
  const largeur = () => { const w = scene.clientWidth, h = scene.clientHeight; if (!w || !h) return; const etroit = w < 620; s.setAttribute('viewBox', etroit ? '190 0 560 360' : '0 0 1000 360'); const k = Math.min(w / (etroit ? 560 : 1000), h / 360); quais.forEach((q, i) => { q.style.top = h / 2 + ((i ? 302 : 112) - 171) * k + 5 + 'px'; }); v.x = [(etroit ? 470 : 500) - w / k / 2 - 50, (etroit ? 470 : 500) + w / k / 2 + 20]; };
  const passe = m => {
    const att = m.r !== 'Normal', stop = m.p !== 'Normal'; n[0]++; if (att && stop) n[1]++; if (att && !stop) n[2]++; if (!att && stop) n[3]++;
    types[m.p] = (types[m.p] || 0) + 1; vus.unshift(m); vus.length = Math.min(vus.length, 6); sale = true;
    lit.textContent = stop ? `${m.p}, arrêté` : 'Normal, il passe'; ecran.className = 'ecran' + (stop ? ' stop' : '');
    sous.textContent = att && !stop ? `Raté : c'était ${m.r}` : !att && stop ? 'Fausse alerte : il était normal' : att && m.r !== m.p ? `C'était ${m.r}, mais l'attaque est arrêtée` : `Confiance : ${m.c}\u00a0%`;
    rond.setAttribute('stroke', stop ? '#ffc800' : '#fff');
  };
  const entre = m => {
    if (calme.matches || document.hidden) { passe(m); return; }
    const att = m.r !== 'Normal', stop = m.p !== 'Normal', moi = tour, e = svg('g', {}, foule); homme(att, e, 92); file++;
    if (att !== stop) { const o = svg('g', { transform: 'translate(19 -24)', opacity: 0, class: 'raté' }, e); svg('circle', { r: 17, fill: '#fff' }, o); svg('text', { y: 9, 'text-anchor': 'middle', 'font-size': 27, 'font-weight': 900, fill: '#15171c' }, o).textContent = '!'; }
    const [x0, x1] = v.x || [-90, 1060], B = 'translate(402px,111px)', y = stop ? 203 : 13, fin = [`translate(${stop ? 505 : 507}px,${y}px)`, `translate(${x1}px,${y}px)`], T = Math.max(700, (402 - x0) * 3);
    e.animate([{ transform: `translate(${x0}px,111px)` }, { transform: B }], { duration: T, fill: 'forwards' }).onfinish = () => {
      file--; if (moi !== tour) return e.remove(); passe(m); e.lastElementChild.setAttribute('opacity', 1);
      e.animate([{ transform: B }, { transform: fin[0], offset: .18 }, { transform: fin[1] }], { duration: Math.max(1300, (x1 - 402) * 3.2), fill: 'forwards' }).onfinish = () => e.remove();
      if (!file && !v.marche) cale();
    };
  };
  const cale = () => { if (!v.d) return; n = [...v.d.totaux]; types = { ...v.d.types }; sale = true; };   // Python garde le compte exact
  go.onclick = () => { go.disabled = true; v.dire('action', 'basculer'); }; zero.onclick = () => v.dire('action', 'zero');
  v.maj = x => {
    v.d = x; const change = v.marche !== x.marche; v.marche = x.marche; go.disabled = false; go.textContent = x.marche ? 'Mettre en pause' : x.totaux[0] ? 'Reprendre' : 'Démarrer'; zero.disabled = !x.totaux[0];
    if (!x.totaux[0]) { tour++; file = 0; foule.replaceChildren(); n = [0, 0, 0, 0]; types = {}; vus = []; dernier = null; ecran.className = 'ecran'; lit.textContent = 'Le contrôle attend'; sous.textContent = 'Bleu : message normal. Rouge avec chapeau : attaque.'; rond.setAttribute('stroke', '#fff'); peint(); return; }
    if (dernier === null) { vus = x.derniers || []; n = [...x.totaux]; types = { ...x.types }; if (x.lot?.length) { x.lot.forEach(m => { const a = m.r !== 'Normal', b = m.p !== 'Normal'; n[0]--; if (a && b) n[1]--; if (a && !b) n[2]--; if (!a && b) n[3]--; types[m.p]--; if (!types[m.p]) delete types[m.p]; }); vus = vus.slice(x.lot.length); } else { lit.textContent = 'Contrôle en pause'; sous.textContent = `${nb(x.totaux[0])} messages contrôlés`; } peint(); }
    if (x.tour === dernier) { if (change && !x.marche && !file) cale(); return; }
    dernier = x.tour; const moi = tour, L = x.lot || [];
    L.forEach((m, i) => setTimeout(() => { if (moi === tour) entre(m); }, calme.matches ? 0 : i * 930 / L.length));
  };
  const vigie = new ResizeObserver(largeur); vigie.observe(scene); largeur();
  v.fin = () => { clearInterval(horloge); vigie.disconnect(); tour++; };
  return v;
});
