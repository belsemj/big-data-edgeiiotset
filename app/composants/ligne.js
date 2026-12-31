// Le menu : une ligne de métro, un arrêt par page. La rame va à la page choisie.
export default monter((boite, { noms }) => {
  const nav = html('nav', { class: 'ligne', 'aria-label': 'Pages' }, boite);
  html('p', { class: 'enseigne' }, nav, "Détection d'intrusions IoT");
  const rail = html('div', { class: 'rail', style: `--n:${noms.length}` }, nav), v = {};
  const B = noms.map((t, i) => {
    const b = html('button', { type: 'button' }, rail); html('i', {}, b); html('span', {}, b, t);
    b.onclick = () => { if (i !== v.i) { place(i); v.dire('aller', i); } };
    return b;
  });
  const rame = html('i', { class: 'rame', 'aria-hidden': 'true' }, rail);
  const place = i => {
    v.i = i; rame.style.left = `${(i + .5) / noms.length * 100}%`;
    B.forEach((b, j) => i === j ? b.setAttribute('aria-current', 'page') : b.removeAttribute('aria-current'));
  };
  v.maj = d => { if (d.page !== v.i) place(d.page); };
  return v;
});
