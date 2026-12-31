// Le bilan d'un fichier : des compteurs à volets et des barres.
export default monter(boite => {
  const v = {}, c = html('div', { class: 'compteurs clairs' }, boite); html('h3', {}, boite, 'Réponses du modèle'); const b = html('div', { class: 'barres' }, boite); let F = [];
  v.maj = d => {
    if (F.length !== d.compteurs.length) { c.replaceChildren(); F = d.compteurs.map(([, t]) => { const p = html('p', {}, c), f = html('span', { class: 'fl' }, p); p.append(t); return f; }); }
    d.compteurs.forEach(([n], i) => volets(F[i], n)); barres(b, d.types.map(([n, x]) => [n, x, nb(x)]));
  };
  return v;
});
