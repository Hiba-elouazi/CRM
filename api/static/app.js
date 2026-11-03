/* Formulaire de demande de brochure + panneau « vue commerciale » réservé à la démo (?demo=1). */
(() => {
  const $ = (id) => document.getElementById(id);
  const esc = (s) => String(s ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  const form = $('lead-form');
  if (!form) return;

  // ---- Mode démo : activé par ?demo=1 (mémorisé pour la session), désactivé par ?demo=0
  const q = new URLSearchParams(location.search);
  try {
    if (q.get('demo') === '1') sessionStorage.setItem('hda_demo', '1');
    if (q.get('demo') === '0') sessionStorage.removeItem('hda_demo');
  } catch { /* ignore */ }
  let demo = false;
  try { demo = sessionStorage.getItem('hda_demo') === '1'; } catch { /* ignore */ }

  // Source pré-remplie depuis les UTM / le référent (le visiteur peut corriger)
  const tracked = window.HDA_TRACK ? window.HDA_TRACK.get() : null;
  if (tracked && $('src') && [...$('src').options].some((o) => o.value === tracked.lead_source)) $('src').value = tracked.lead_source;

  // ---- Panneau démo
  const PRESETS = {
    hot: { fn: 'Omar', ln: 'Alaoui', occ: 'Working Professional', spec: 'Marketing & Digital', src: 'Reference', vis: 6, tim: 27, pag: 4, copy: false },
    warm: { fn: 'Imane', ln: 'Tazi', occ: 'Unemployed', spec: 'Finance', src: 'Google', vis: 3, tim: 12, pag: 2.5, copy: true },
    cold: { fn: 'Anas', ln: 'Saidi', occ: 'Unknown', spec: 'Unknown', src: 'Olark Chat', vis: 1, tim: 1, pag: 1, copy: false },
  };
  const COLORS = { Chaud: 'var(--hot)', 'Tiède': 'var(--warm)', Froid: 'var(--cold)' };

  function buildPanel() {
    const p = document.createElement('aside');
    p.className = 'demo-panel';
    p.setAttribute('aria-label', 'Vue commerciale (démo)');
    p.innerHTML = `
      <div class="demo-head"><div><b>Vue commerciale</b><small>Démo équipe 12 · invisible pour un vrai visiteur</small></div>
        <button type="button" id="demo-close" aria-label="Fermer le panneau">Fermer</button></div>
      <div class="demo-body">
        <h3>Comportement mesuré par le tracking</h3>
        <div class="track">
          <div class="slider"><span>Visites du site</span><input id="vis" type="range" min="1" max="20" step="1"><output for="vis"></output></div>
          <div class="slider"><span>Temps sur le site (min)</span><input id="tim" type="range" min="0" max="40" step="0.5"><output for="tim"></output></div>
          <div class="slider"><span>Pages par visite</span><input id="pag" type="range" min="1" max="10" step="0.5"><output for="pag"></output></div>
          <div style="font-size:12px;color:var(--muted);margin-top:6px">Valeurs réelles de cette session (${esc(tracked ? tracked.time_on_site_min : 0)} min, ${esc(tracked ? tracked.visits : 1)} visite(s)), modifiables pour la démo.
            UTM : ${esc(tracked && tracked.utm.source ? `${tracked.utm.source} / ${tracked.utm.medium || '-'} / ${tracked.utm.campaign || '-'}` : 'aucun')}</div>
          <div class="presets"><span style="font-size:12px;color:var(--muted);align-self:center">Profils :</span>
            <button type="button" data-p="hot">Cadre très engagé</button><button type="button" data-p="warm">Indécise</button><button type="button" data-p="cold">Curieux de passage</button></div>
        </div>
        <h3>Résultat du scoring</h3>
        <div id="out"><div class="empty">Envoyez le formulaire : le lead est scoré par le modèle LightGBM puis créé dans EspoCRM avec son explication.</div></div>
        <div class="history" id="hist" hidden><h3 style="margin-top:18px">Leads de la session</h3><div id="histRows"></div></div>
      </div>`;
    document.body.appendChild(p);
    const init = { vis: tracked ? tracked.visits : 1, tim: tracked ? tracked.time_on_site_min : 0, pag: tracked ? tracked.pages_per_visit : 1 };
    ['vis', 'tim', 'pag'].forEach((id) => {
      const inp = $(id), out = p.querySelector(`output[for=${id}]`);
      inp.value = init[id];
      const u = () => { out.textContent = inp.value; };
      inp.addEventListener('input', u); u();
    });
    p.querySelectorAll('[data-p]').forEach((b) => b.addEventListener('click', () => {
      const v = PRESETS[b.dataset.p];
      for (const [k, val] of Object.entries(v)) {
        if (k === 'copy') { $('copy').checked = val; continue; }
        $(k).value = val; $(k).dispatchEvent(new Event('input'));
      }
      $('em').value = `${v.fn}.${v.ln}.${Date.now() % 100000}@example.com`.toLowerCase();
      $('ph').value = '+212 6 00 00 00 00';
      $('consent').checked = true; // en démo seulement : un visiteur réel coche lui-même la case
      resetForm();
    }));
    $('demo-close').addEventListener('click', () => toggle(false));
    return p;
  }

  let panel = null;
  const toggleBtn = document.createElement('button');
  toggleBtn.className = 'btn demo-toggle';
  toggleBtn.type = 'button';
  toggleBtn.textContent = 'Vue commerciale (démo)';
  function toggle(open) {
    panel = panel || buildPanel();
    panel.classList.toggle('open', open);
    document.body.classList.toggle('demo-open', open);
    toggleBtn.hidden = open;
  }
  if (demo) {
    document.body.appendChild(toggleBtn);
    toggleBtn.addEventListener('click', () => toggle(true));
    toggle(true);
  }

  function resetForm() {
    $('thanks').hidden = true;
    form.hidden = false;
    $('form-error').hidden = true;
  }

  function behaviour() {
    if (demo && panel) return { visits: +$('vis').value, time_on_site_min: +$('tim').value, pages_per_visit: +$('pag').value };
    const t = window.HDA_TRACK ? window.HDA_TRACK.get() : { visits: 1, time_on_site_min: 0, pages_per_visit: 1 };
    return { visits: t.visits, time_on_site_min: t.time_on_site_min, pages_per_visit: t.pages_per_visit };
  }

  function friendlyError(detail) {
    if (!Array.isArray(detail)) return typeof detail === 'string' ? detail : 'Une erreur est survenue, merci de réessayer.';
    const names = { first_name: 'prénom', last_name: 'nom', email: 'e-mail', phone: 'téléphone', consent: 'consentement' };
    const fields = [...new Set(detail.map((d) => names[d.loc?.[d.loc.length - 1]] || 'formulaire'))];
    return `Merci de vérifier : ${fields.join(', ')}.`;
  }

  form.addEventListener('submit', async (e) => {
    e.preventDefault();
    const btn = $('go');
    $('form-error').hidden = true;
    btn.disabled = true; btn.textContent = 'Envoi en cours…';
    const t = window.HDA_TRACK ? window.HDA_TRACK.get() : { utm: {} };
    const body = {
      first_name: $('fn').value, last_name: $('ln').value, email: $('em').value, phone: $('ph').value || null,
      occupation: $('occ').value, specialization: $('spec').value, lead_source: $('src').value,
      lead_origin: 'Landing Page Submission', do_not_email: $('dne').checked, free_copy_requested: $('copy').checked,
      consent: $('consent').checked, website: $('website').value, behaviour: behaviour(), utm: t.utm,
    };
    try {
      const r = await fetch('/api/leads', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) });
      const d = await r.json().catch(() => ({}));
      if (!r.ok) throw new Error(r.status === 429 ? 'Trop de demandes, réessayez dans une minute.' : friendlyError(d.detail));
      form.hidden = true;
      $('thanks-name').textContent = body.first_name;
      $('thanks').hidden = false;
      if (demo && d.score !== undefined) render(d, body);
    } catch (err) {
      $('form-error').textContent = err.message || 'Connexion impossible, merci de réessayer.';
      $('form-error').hidden = false;
    } finally {
      btn.disabled = false; btn.textContent = 'Recevoir la brochure';
    }
  });
  $('again')?.addEventListener('click', resetForm);

  function render(d, body) {
    if (!panel) toggle(true);
    const max = Math.max(...d.reasons.map((r) => Math.abs(r.impact)), 0.01);
    const reasons = d.reasons.map((r) => `<li><span class="arrow ${r.direction === '+' ? 'up' : 'down'}">${r.direction === '+' ? '↑' : '↓'}</span>
      <span style="flex:1">${esc(r.text)}</span><span title="impact ${esc(r.impact)}" style="width:${Math.max(8, Math.round(60 * Math.abs(r.impact) / max))}px;height:6px;border-radius:3px;background:var(--ink-2)"></span></li>`).join('');
    let crm;
    if (d.crm_action === "en file d'attente") {
      crm = '<span class="pill wait">EspoCRM indisponible : lead en file d\'attente, renvoi automatique</span>';
    } else {
      crm = `<span class="pill">Lead ${esc(d.crm_action)} dans EspoCRM</span>${d.task_created ? '<span class="pill">Tâche « appeler dans l\'heure » créée</span>' : ''}
        <div><a href="${esc(d.crm_url)}" target="_blank" rel="noopener">Ouvrir la fiche dans EspoCRM →</a></div>`;
    }
    $('out').innerHTML = `
      <div class="gauge"><div class="ring" style="--p:${+d.score};--c:${COLORS[d.band]}"><div><div><b>${+d.score}</b><small>/ 100</small></div></div></div>
        <div><div style="font-weight:700;font-size:18px">${esc(body.first_name)} ${esc(body.last_name)}</div>
          <span class="band ${esc(d.band)}">${esc(d.band)}</span><div class="sla">${esc(d.sla)}</div></div></div>
      <ul class="reasons">${reasons}</ul>
      <div class="nba"><b>Action recommandée</b>${esc(d.next_best_action)}</div>
      <div class="crm">${crm}</div>`;
    $('hist').hidden = false;
    $('histRows').insertAdjacentHTML('afterbegin', `<div><span>${esc(body.first_name)} ${esc(body.last_name)}</span><span class="band ${esc(d.band)}" style="font-size:12px;padding:1px 8px">${+d.score} · ${esc(d.band)}</span></div>`);
  }
})();
