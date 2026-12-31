// Les résultats du modèle : trois chiffres, et le plan de ses erreurs.
export default monter((boite, D) => {
  const v = {}, duo = html('div', { class: 'duo resultats' }, boite), g = html('div', { class: 'chiffres' }, duo), dr = html('div', {}, duo);
  D.chiffres.forEach(([n, t]) => { const p = html('p', {}, g); html('b', {}, p, n); p.append(t); });
  const b = html('div', { class: 'plan' }, dr), s = svg('svg', { role: 'img', 'aria-label': 'Pour chaque vrai type, les types annoncés par le modèle' }, b), dit = html('p', { class: 'lecture', 'aria-live': 'polite' }, dr);
  const O = D.ordre, M = O.map(r => { const l = D.confusion[D.classes.indexOf(r)], t = l.reduce((x, y) => x + y, 0); return O.map(p => 100 * l[D.classes.indexOf(p)] / t); });
  let sel = O.indexOf('Uploading'), g1, g2;
  const phrase = () => { const e = M[sel].map((x, j) => [O[j], x]).filter(x => x[0] !== O[sel] && x[1] >= 2).sort((x, y) => y[1] - x[1]).slice(0, 3); dit.textContent = `${O[sel]} : ${pc(M[sel][sel])} bien reconnus. ` + (e.length ? `Confondu avec ${e.map(x => `${x[0]} (${pc(x[1], 0)})`).join(', ')}.` : 'Presque aucune confusion.') + (O[sel] === 'Normal' ? ' Ce sont les fausses alertes.' : ''); };
  const trace = () => {
    const W = b.clientWidth, H = b.clientHeight; if (!W || !H) return; const pile = W < 560, U = pile ? 7.5 : Math.min(9, Math.max(6.5, W / 100)), f = pile ? 13 : Math.max(13.5, 1.7 * U), lw = pile ? 144 : 21 * U, rh = (H - 3.4 * U) / 15, y = i => 3.4 * U + (i + .5) * rh, rw = pile ? 44 : lw, x1 = lw + 1.6 * U, x2 = W - rw - 1.6 * U; s.setAttribute('viewBox', `0 0 ${W} ${H}`); s.replaceChildren();
    const cap = (x, a, t) => { svg('text', { x, y: 1.9 * U, 'text-anchor': a, 'font-size': 13.5, fill: '#474b54', 'font-weight': 600 }, s).textContent = t; }; cap(lw, 'end', 'Vrai type'); pile ? cap(W, 'end', 'Réponse du modèle') : cap(W - lw, 'start', 'Réponse du modèle');
    g1 = svg('g', {}, s); g2 = svg('g', {}, s);
    const chemin = (i, j) => { const a = y(i), c = y(j), d = Math.abs(c - a), m = (x2 - x1) * (.16 + .5 * (i / 14)), xm = Math.min(x2 - d - 2 * U, Math.max(x1 + 2 * U, x1 + m)); return d < 1 ? `M${x1} ${a}H${x2}` : xm > x1 + U && xm + d < x2 ? courbe([[x1, a], [xm, a], [xm + d, c], [x2, c]], 1.6 * U) : courbe([[x1, a], [x1 + 2 * U, a], [x2 - 2 * U, c], [x2, c]], 1.6 * U); };
    M.forEach((l, i) => { if (i !== sel) svg('path', { d: chemin(i, i), stroke: '#dcddd7', 'stroke-width': Math.max(2, .6 * U), fill: 'none' }, g1); });
    M[sel].forEach((x, j) => { if (j === sel || x < 1) return; const p = svg('path', { d: chemin(sel, j), stroke: '#e2341d', 'stroke-width': Math.max(2, x * .19 * U), fill: 'none' }, g2); if (!calme.matches) { const n = p.getTotalLength(); p.animate([{ strokeDasharray: `${n} ${n}`, strokeDashoffset: n }, { strokeDasharray: `${n} ${n}`, strokeDashoffset: 0 }], { duration: 480, easing: 'ease-out' }); } });
    svg('path', { d: chemin(sel, sel), stroke: '#1749b8', 'stroke-width': Math.max(3, M[sel][sel] * .026 * U), fill: 'none' }, g2);
    O.forEach((n, i) => {
      const on = i === sel, x = M[sel][i], vu = on || x >= 1;
      svg('text', { x: lw, y: y(i) + f * .34, 'text-anchor': 'end', 'font-size': f, 'font-weight': on ? 900 : 600 }, s).textContent = n;
      svg('circle', { cx: x1, cy: y(i), r: on ? 1.25 * U : .75 * U, fill: on ? '#ffc800' : '#fff', stroke: '#15171c', 'stroke-width': Math.max(2, .38 * U) }, s);
      svg('circle', { cx: x2, cy: y(i), r: vu ? .95 * U : .6 * U, fill: '#fff', stroke: vu ? '#15171c' : '#c4c6bf', 'stroke-width': Math.max(2, .38 * U) }, s);
      if (vu) svg('text', { x: W - rw, y: y(i) + f * .34, 'font-size': f, 'font-weight': on ? 800 : 700, fill: on ? '#1749b8' : '#b3240f' }, s).textContent = pile ? pc(x, 0) : `${pc(x, 0)} ${n}`;
      const z = svg('rect', { class: 'hit', x: 0, y: y(i) - rh / 2, width: x1 + 3 * U, height: rh, tabindex: 0, role: 'button', 'aria-label': n }, s), va = () => { sel = i; phrase(); trace(); };
      z.onclick = va; z.onkeydown = e => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); va(); s.querySelectorAll('.hit')[i]?.focus(); } }; z.onpointermove = e => { if (e.pointerType === 'mouse' && sel !== i && (e.movementX || e.movementY)) va(); };
    });
  };
  phrase(); const vigie = new ResizeObserver(trace); vigie.observe(b); document.fonts?.ready.then(trace); v.fin = () => vigie.disconnect();
  return v;
});
