"""Génère les flux ICS d'abonnement en chargeant l'Agenda (vue publique) avec les vraies données Firestore.
Usage : python tools/generer_ics.py [URL_BASE]   (défaut : http://localhost:8000)"""
import sys, re, os, time
from playwright.sync_api import sync_playwright

BASE = sys.argv[1] if len(sys.argv) > 1 else 'http://localhost:8000'
TOKEN = '26csRGgrG2YckNbQLbgQKQ'
SORTIES = {
    'feeds/%s/agenda.ics' % TOKEN: {'includeStaff': True,  'includeCulte': True, 'audience': 'all'},
    'feeds/cultes.ics':            {'includeStaff': False, 'includeCulte': True, 'audience': 'all'},
}
STAMP = time.strftime('%Y%m%dT%H%M%SZ', time.gmtime())

def normalise(t):
    return re.sub(r'DTSTAMP:\S+', 'DTSTAMP:X', t)

def nb_events(t):
    return t.count('BEGIN:VEVENT')

with sync_playwright() as pw:
    nav = pw.chromium.launch(args=['--no-sandbox'])
    page = nav.new_page()
    page.goto(BASE + '/calendrier-staff.html', wait_until='load')
    pret = False
    for _ in range(60):
        if page.evaluate("typeof window.__donneesPretes==='function' && window.__donneesPretes()"):
            pret = True; break
        page.wait_for_timeout(1000)
    if not pret:
        print('Données non chargées : on ne touche à rien.'); sys.exit(1)
    page.wait_for_timeout(4000)  # laisse arriver les derniers snapshots (overrides, config)
    changes = False
    for chemin, opts in SORTIES.items():
        opts = dict(opts, dtstamp=STAMP)
        ics = page.evaluate("o => window.construireIcsGlobal(o)", opts)
        if nb_events(ics) == 0:
            print('Flux vide, ignoré :', chemin); continue
        ancien = open(chemin, encoding='utf-8').read() if os.path.exists(chemin) else ''
        if ancien and nb_events(ics) < 0.5 * nb_events(ancien):
            print('Baisse suspecte du nombre d\'événements, ignoré :', chemin); continue
        if normalise(ancien) == normalise(ics):
            print('Inchangé :', chemin); continue
        os.makedirs(os.path.dirname(chemin), exist_ok=True)
        open(chemin, 'w', encoding='utf-8', newline='').write(ics)
        print('Mis à jour :', chemin, nb_events(ics), 'événements'); changes = True
    nav.close()
