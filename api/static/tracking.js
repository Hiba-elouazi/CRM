/* Tracking web minimal et respectueux (premier parti, aucun cookie tiers, rien n'est envoyé avant le formulaire).
 * Mesure ce que le modèle utilise : nombre de visites, temps passé sur le site, pages vues par visite,
 * et la source d'acquisition (paramètres UTM ou site référent). Stocké uniquement dans le navigateur. */
(() => {
  const KEY = 'hda_track_v1';
  const SESSION_GAP_MS = 30 * 60 * 1000; // nouvelle visite après 30 min d'inactivité (convention Google Analytics)
  const now = Date.now();
  let t;
  try { t = JSON.parse(localStorage.getItem(KEY)) || null; } catch { t = null; }
  if (!t) t = { visits: 0, pageviews: 0, seconds: 0, lastSeen: 0, utm: {}, referrer: '' };

  if (now - t.lastSeen > SESSION_GAP_MS) t.visits += 1;
  t.pageviews += 1;
  t.lastSeen = now;

  const q = new URLSearchParams(location.search);
  const utm = { source: q.get('utm_source'), medium: q.get('utm_medium'), campaign: q.get('utm_campaign') };
  if (utm.source) t.utm = utm; // dernière campagne connue (last touch)
  if (document.referrer && !document.referrer.startsWith(location.origin)) t.referrer = document.referrer;

  const save = () => { try { localStorage.setItem(KEY, JSON.stringify(t)); } catch { /* navigation privée */ } };
  save();
  // Le temps n'avance que lorsque l'onglet est visible.
  setInterval(() => { if (document.visibilityState === 'visible') { t.seconds += 5; t.lastSeen = Date.now(); save(); } }, 5000);

  /** Source d'acquisition au format du modèle (valeurs du jeu de données X Education). */
  function leadSource() {
    const s = (t.utm.source || '').toLowerCase(), m = (t.utm.medium || '').toLowerCase();
    if (s) {
      if (/google|bing/.test(s)) return /cpc|ppc|paid|ads/.test(m) ? 'Google' : 'Organic Search';
      if (/facebook|instagram|meta|linkedin|tiktok|youtube|twitter|x\.com/.test(s)) return 'Social Media';
      if (/parrain|referral|ambassad|ancien/.test(s + m)) return 'Reference';
      if (/email|newsletter|brevo/.test(s + m)) return 'Direct Traffic';
      return 'Referral Sites';
    }
    if (/google\.|bing\.|duckduckgo\./.test(t.referrer)) return 'Organic Search';
    if (/facebook\.|instagram\.|linkedin\.|t\.co|tiktok\./.test(t.referrer)) return 'Social Media';
    if (t.referrer) return 'Referral Sites';
    return 'Direct Traffic';
  }

  window.HDA_TRACK = {
    get() {
      const visits = Math.max(1, t.visits);
      return {
        visits,
        time_on_site_min: Math.round((t.seconds / 60) * 10) / 10,
        pages_per_visit: Math.round((t.pageviews / visits) * 10) / 10,
        utm: { source: t.utm.source || null, medium: t.utm.medium || null, campaign: t.utm.campaign || null },
        lead_source: leadSource(),
      };
    },
    reset() { try { localStorage.removeItem(KEY); } catch { /* ignore */ } },
  };
})();
