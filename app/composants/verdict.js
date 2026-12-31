// La réponse du modèle à un message : le portique et le vote des 100 arbres.
export default monter((boite, data) => {
  const v = {}, port = html('div', { class: 'portillon' }, boite), mot = html('b', { class: 'mot' }, port), dr = html('div', {}, port), nom = html('h3', {}, dr), quoi = html('p', {}, dr);
  const juge = html('p', { class: 'juge' }, boite); html('h4', {}, boite, 'Le vote des 100 arbres');
  const b = html('div', { class: 'foret' }, boite), s = svg('svg', { role: 'img', 'aria-label': 'Cent arbres votent' }, b), et = svg('g', {}, s);
  const T = Array.from({ length: 100 }, (_, i) => { const e = svg('use', { href: '#arbre', width: 24, height: 32, class: 'bouge g' }, s); e.style.setProperty('--i', i * 2); return e; });
  const range = () => {
    if (!v.votes) return; const W = b.clientWidth; if (!W) return;
    const lw = Math.min(190, Math.max(142, W * .3)), cw = 46, L0 = W - lw - cw, par = L0 > 330 ? 20 : L0 > 200 ? 14 : 10, h = Math.min(30, L0 / par / .8), pas = h * 1.08; let k = 0, y0 = 4; et.replaceChildren();
    v.votes.forEach(([n, x], r) => {
      const l = Math.ceil(x / par), c = Math.min(par, x);
      for (let i = 0; i < x; i++) { const e = T[k++]; if (!e) break; e.setAttribute('class', 'bouge ' + (n === 'Normal' ? 'n' : 'a')); e.style.transform = `translate(${lw + (i % par) * h * .8}px,${y0 + (i / par | 0) * pas}px) scale(${h / 32})`; }
      const y = y0 + l * pas / 2; const a = svg('text', { x: 0, y: y + 5, 'font-size': 15, 'font-weight': r ? 600 : 800 }, et); a.textContent = n; const q = svg('text', { x: lw + c * h * .8 + 8, y: y + 7, 'font-size': 20, 'font-weight': 800 }, et); q.textContent = x; y0 += l * pas + 9;
    });
    b.style.height = y0 + 'px'; s.setAttribute('viewBox', `0 0 ${W} ${y0}`);
  };
  v.maj = d => {
    const cle = JSON.stringify(d); if (cle === v.cle) return; v.cle = cle; const stop = d.predit !== 'Normal';
    port.className = 'portillon' + (stop ? ' stop' : ''); mot.textContent = stop ? 'ARRÊT' : 'PASSE'; nom.textContent = d.predit; quoi.textContent = d.description; juge.textContent = d.phrase;
    mot.getAnimations?.().forEach(a => a.cancel()); if (!calme.matches) mot.animate([{ transform: 'scaleY(.1)' }, { transform: 'none' }], { duration: 180, easing: 'ease-out' });
    v.votes = d.votes; range();
  };
  const vigie = new ResizeObserver(range); vigie.observe(b); v.fin = () => vigie.disconnect();
  return v;
});
