// À vous de contrôler : de vrais messages de test, et la vraie réponse du modèle.
export default monter((boite, data) => {
  const v = {}, duo = html('div', { class: 'duo jeu' }, boite), T = html('div', { class: 'ticket' }, duo), Q = html('div', { class: 'guichet' }, duo), PAR = 6;
  let J = data.tickets, base = 0, n = 0, moi = 0, lui = 0;
  const pose = () => {
    const m = J[base + n]; T.replaceChildren(); html('h3', {}, T, `Ticket ${n + 1} sur ${PAR}, un vrai message de test`);
    [...m.champs, ['Ce ticket est', '?']].forEach(([k, x]) => { const p = html('p', {}, T, k), b = html('b', x.length > 15 ? { class: 'long' } : {}, p); (x.match(/[^_]+_?|_/g) || []).forEach((t, i) => { if (i) b.append(html('wbr')); b.append(t); }); });
    Q.replaceChildren(); const a = html('button', { class: 'gros b', type: 'button' }, Q, 'Laisser passer'), r = html('button', { class: 'gros r', type: 'button' }, Q, 'Arrêter');
    a.onclick = () => juge(false); r.onclick = () => juge(true); marque();
  };
  const marque = () => { const s = html('div', { class: 'score' }, Q); [['Vous', moi], ['Le modèle', lui]].forEach(([k, x]) => { const p = html('p', {}, s, k + '\u00a0'); html('b', {}, p, `${x} / ${PAR}`); }); };
  const juge = rep => {
    const m = J[base + n], att = m.reel !== 'Normal', ok = rep === att; moi += ok; lui += (m.modele !== 'Normal') === att;
    T.lastElementChild.lastElementChild.textContent = m.reel; html('div', { class: 'tampon ' + (att ? 'r' : 'b') }, T, att ? 'ATTAQUE' : 'NORMAL');
    Q.replaceChildren(); const z = html('div', { class: 'verdict' }, Q); html('h3', {}, z, ok ? 'Bien vu !' : att ? 'Attaque manquée' : 'Fausse alerte'); html('p', {}, z, m.pourquoi);
    html('p', { class: 'fort' }, z, `Le modèle répond : ${m.modele}, ${m.conf}\u00a0% de confiance.`);
    const b = html('button', { class: 'btn plein', type: 'button' }, z, n + 1 < PAR ? 'Ticket suivant' : 'Voir le bilan'); b.onclick = () => { n++; n < PAR ? pose() : bilan(); }; marque(); b.focus({ preventScroll: true });
  };
  const bilan = () => {
    Q.replaceChildren(); const z = html('div', { class: 'verdict' }, Q); html('h3', {}, z, moi > lui ? 'Vous battez le modèle !' : moi === lui ? 'Égalité avec le modèle' : 'Le modèle gagne');
    html('p', {}, z, "À l'œil, c'est difficile : les messages se ressemblent. Le modèle, lui, a vu 91\u00a0317 exemples.");
    const b = html('button', { class: 'btn plein', type: 'button' }, z, 'Rejouer'); b.onclick = () => { base = (base + PAR) % J.length; n = moi = lui = 0; pose(); }; marque(); b.focus({ preventScroll: true });
  };
  pose(); return v;
});
