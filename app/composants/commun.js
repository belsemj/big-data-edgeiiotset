// Outils partagés par toutes les scènes de l'application.
const NS = 'http://www.w3.org/2000/svg';
const svg = (n, a = {}, p) => { const e = document.createElementNS(NS, n); for (const k in a) e.setAttribute(k, a[k]); if (p) p.append(e); return e; };
const html = (n, a = {}, p, t) => { const e = document.createElement(n); for (const k in a) e.setAttribute(k, a[k]); if (t != null) e.textContent = t; if (p) p.append(e); return e; };
const calme = matchMedia('(prefers-reduced-motion:reduce)');
const nb = n => String(n).replace(/\B(?=(\d{3})+$)/g, '\u00a0');
const pc = (v, d = 1) => v.toFixed(d).replace('.', ',') + '\u00a0%';
const dodo = ms => new Promise(r => setTimeout(r, calme.matches ? 0 : ms));

// Voyageur (message normal), intrus (attaque) et arbre (un vote de la forêt).
const CORPS = 'M7 14H17A5 5 0 0 1 22 19V31.5A2 2 0 0 1 18 31.5V20.5H17.4V52A2.4 2.4 0 0 1 12.6 52V35H11.4V52A2.4 2.4 0 0 1 6.6 52V20.5H6V31.5A2 2 0 0 1 2 31.5V19A5 5 0 0 1 7 14Z';
const SYMBOLES = `<svg width="0" height="0" style="position:absolute" aria-hidden="true">
  <symbol id="hom" viewBox="0 -3 24 59"><circle cx="12" cy="7" r="5.2"/><path d="${CORPS}"/></symbol>
  <symbol id="intrus" viewBox="0 -3 24 59"><path d="M2.6 3.2H21.4V5.4H2.6ZM7 3.2V-.8Q7-2.6 9-2.6H15Q17-2.6 17-.8V3.2Z" style="fill:var(--chapeau,#15171c)"/><path d="M6.9 5.4H17.1A5.2 5.2 0 1 1 6.9 5.4Z"/><path d="M6.4 6.5H17.6V9H6.4Z" style="fill:var(--chapeau,#15171c)"/><path d="${CORPS}"/></symbol>
  <symbol id="arbre" viewBox="0 0 24 32"><path d="M10.2 18h3.6v13h-3.6z"/><circle cx="12" cy="11" r="10.4"/></symbol></svg>`;
const homme = (attaque, p, h) => svg('use', { href: attaque ? '#intrus' : '#hom', class: attaque ? 'a' : 'n', width: h * 24 / 59, height: h }, p);

// Ligne brisée aux angles arrondis, comme sur un plan de métro.
const courbe = (P, r) => P.map((p, i) => {
  if (!i) return `M${p}`;
  const n = P[i + 1]; if (!n) return `L${p}`;
  const v = q => { const d = Math.hypot(q[0] - p[0], q[1] - p[1]), k = Math.min(r, d / 2) / d; return [p[0] + (q[0] - p[0]) * k, p[1] + (q[1] - p[1]) * k]; };
  return `L${v(P[i - 1])}Q${p} ${v(n)}`;
}).join('');

// Tableau à volets : chaque case tourne, puis s'arrête sur la bonne lettre.
function volets(e, txt, n = 0, gauche = false) {
  txt = gauche ? String(txt).padEnd(n) : String(txt).padStart(n);
  if (e.txt === txt) return;
  e.txt = txt; clearInterval(e.t);
  while (e.children.length < txt.length) e[gauche ? 'append' : 'prepend'](document.createElement('b'));
  while (e.children.length > txt.length) (gauche ? e.lastElementChild : e.firstElementChild).remove();
  e.setAttribute('role', 'img'); e.setAttribute('aria-label', txt.trim());
  const c = [...e.children];
  if (calme.matches || document.hidden) return c.forEach((b, i) => { b.textContent = txt[i]; });
  const fin = c.map((b, i) => b.textContent === txt[i] ? 0 : 4 + (Math.random() * 3 | 0) + (gauche ? i : 0));
  let k = 0;
  e.t = setInterval(() => {
    k++; let reste = false;
    c.forEach((b, i) => {
      if (k > fin[i]) return;
      reste = true;
      const g = /\d/.test(txt[i]) ? '0123456789' : 'ABCDEFGHIJKLMNOPQRSTUVWXYZ';
      b.textContent = k === fin[i] || !/[\dA-Z]/.test(txt[i]) ? txt[i] : g[Math.random() * g.length | 0];
      b.className = k % 2 ? 'x' : 'y';
    });
    if (!reste) clearInterval(e.t);
  }, 55);
}

// Barres horizontales : [nom, valeur, texte]. L'attaque est rouge, le trafic normal est bleu.
function barres(boite, lignes) {
  const max = Math.max(1, ...lignes.map(l => l[1])), vus = new Set(lignes.map(l => l[0]));
  boite.B ??= {};
  for (const k in boite.B) if (!vus.has(k)) { boite.B[k].remove(); delete boite.B[k]; }
  lignes.forEach(([n, v, t]) => {
    let e = boite.B[n];
    if (!e) { e = boite.B[n] = html('div', { class: 'barre ' + (n === 'Normal' ? 'n' : 'a') }, boite); html('span', {}, e, n); html('i', {}, html('div', {}, e)); html('b', {}, e); }
    boite.append(e); e.querySelector('i').style.width = 100 * v / max + '%'; e.lastElementChild.textContent = t;
  });
}

// Le composant garde sa scène entre deux passages de Python : on la crée une fois, puis on la met à jour.
const monter = creer => ({ data, parentElement, setTriggerValue }) => {
  if (!parentElement.vue) {
    const t = document.createElement('template'); t.innerHTML = SYMBOLES; parentElement.append(t.content);
    parentElement.vue = creer(html('div', { class: 'metro' }, parentElement), data);
  }
  const v = parentElement.vue; v.dire = setTriggerValue; v.maj?.(data);
  return () => { v.fin?.(); parentElement.vue = null; parentElement.querySelectorAll('.metro').forEach(e => e.remove()); };
};
