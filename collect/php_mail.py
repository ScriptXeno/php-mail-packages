"""sx-php-mail (ScriptXeno, 2026-12-20): health of PHP email packages on Packagist.

python3 -I php_mail.py <out>
Frame: Packagist search API (q and tags: mail, email, mailer, smtp, newsletter, bulk-mail), every page. Per package:
packagist.org/packages/<name>.json (downloads total and monthly, stars Packagist reports, abandoned, repository, licence,
description, keywords) and repo.packagist.org/p2/<name>.json (releases, dates, the php requirement of the latest release);
then the security-advisories API in batches of 50. One request every 0.5 s, our own User-Agent. GitHub archived status
is not read (no GitHub API calls); transport features come from the description and keywords only (a lower bound).
Writes out/packages.tsv (ThinkPad only) and out/summary.txt (aggregates by download tier, no package named).
"""
import csv, datetime, json, os, re, sys, time, urllib.parse, urllib.request
from collections import Counter

UA = 'ScriptXeno-study/1.0 (+https://scriptxeno.github.io)'
TERMS = ['mail', 'email', 'mailer', 'smtp', 'newsletter', 'bulk-mail']
last = 0.0


def get(url):
    global last
    for t in range(6):
        time.sleep(max(0, last + 0.5 - time.time())); last = time.time()
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': UA}), timeout=60) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            if e.code == 404: return None
            time.sleep(30 * (t + 1))
        except Exception:
            time.sleep(30 * (t + 1))
    raise SystemExit(f'gave up on {url}')


def frame():
    names = set()
    for t in TERMS:
        for key in ('q', 'tags'):
            url = 'https://packagist.org/search.json?' + urllib.parse.urlencode({key: t, 'per_page': 100})
            while url:
                d = get(url) or {}
                names |= {r['name'] for r in d.get('results', []) if not r.get('virtual')}
                url = d.get('next')
    return sorted(names)


def feat(text):
    t = text.lower()
    return {'smtp': int('smtp' in t), 'dkim': int('dkim' in t), 'queue': int(bool(re.search(r'queue|async|background', t))),
            'api': int(bool(re.search(r'\bapi\b|mailgun|sendgrid|postmark|ses\b|mailjet|brevo|sendinblue|sparkpost|mandrill', t)))}


def main(out):
    os.makedirs(out, exist_ok=True); path = os.path.join(out, 'packages.tsv')
    fpath = os.path.join(out, 'frame.txt')
    if not os.path.exists(fpath): open(fpath + '.tmp', 'w').write('\n'.join(frame()) + '\n'); os.replace(fpath + '.tmp', fpath)
    names = [x for x in open(fpath).read().split() if x]
    cols = ['name', 'downloads_total', 'downloads_monthly', 'stars', 'abandoned', 'licence', 'repository', 'latest', 'latest_date',
            'releases_12m', 'php_min', 'advisories', 'smtp', 'dkim', 'queue', 'api', 'keywords']
    have = {r['name'] for r in csv.DictReader(open(path), delimiter='\t')} if os.path.exists(path) else set()
    cutoff = (datetime.date.today() - datetime.timedelta(days=365)).isoformat()
    with open(path, 'a', newline='') as f:
        w = csv.DictWriter(f, cols, delimiter='\t')
        if not have: w.writeheader()
        for n in names:
            if n in have: continue
            p = (get(f'https://packagist.org/packages/{n}.json') or {}).get('package')
            if not p: continue
            v2 = (get(f'https://repo.packagist.org/p2/{n}.json') or {}).get('packages', {}).get(n, [])
            stable = [v for v in v2 if not re.search(r'dev|alpha|beta|rc', v.get('version', ''), re.I)] or v2
            lt = stable[0] if stable else {}
            php = (lt.get('require') or {}).get('php', '') if isinstance(lt.get('require'), dict) else ''
            kw = ' '.join(p.get('keywords', []) if isinstance(p.get('keywords'), list) else [])
            row = {'name': n, 'downloads_total': p.get('downloads', {}).get('total', 0), 'downloads_monthly': p.get('downloads', {}).get('monthly', 0),
                   'stars': p.get('github_stars', ''), 'abandoned': int(bool(p.get('abandoned'))), 'licence': ' '.join(lt.get('license', []) or []),
                   'repository': p.get('repository', ''), 'latest': lt.get('version', ''), 'latest_date': (lt.get('time') or '')[:10],
                   'releases_12m': sum(1 for v in v2 if (v.get('time') or '')[:10] >= cutoff), 'php_min': php, 'advisories': '',
                   'keywords': kw[:200], **feat(f'{p.get("description", "")} {kw}')}
            w.writerow(row); f.flush(); have.add(n)
    rows = list(csv.DictReader(open(path), delimiter='\t'))
    adv = Counter()
    todo = [r['name'] for r in rows]
    for i in range(0, len(todo), 50):
        q = urllib.parse.urlencode([('packages[]', n) for n in todo[i:i + 50]])
        for n, items in ((get('https://packagist.org/api/security-advisories/?' + q) or {}).get('advisories') or {}).items():
            adv[n] = len(items)
    for r in rows: r['advisories'] = adv.get(r['name'], 0)
    with open(path, 'w', newline='') as f:
        w = csv.DictWriter(f, cols, delimiter='\t'); w.writeheader(); w.writerows(rows)
    summary(rows, out)


def summary(rows, out):
    rows = sorted(rows, key=lambda r: -int(r['downloads_total'] or 0))
    today = datetime.date.today().isoformat()
    L = [f'sx-php-mail, Packagist, read {today}. Packages found by the six search terms: {len(rows)}. No package is named here.', '']
    for label, sub in (('top 20', rows[:20]), ('top 100', rows[:100]), ('top 1,000', rows[:1000]), ('all', rows)):
        n = len(sub)
        if n < 20: continue
        stale = sum(1 for r in sub if r['latest_date'] and r['latest_date'] < str(int(today[:4]) - 2) + today[4:])
        pct = lambda k: f'{k} ({100 * k / n:.1f}%)'
        L.append(f'{label} by downloads ({n}): abandoned flag {pct(sum(r["abandoned"] == "1" for r in sub))}; no release in the last 12 months '
                 f'{pct(sum(r["releases_12m"] == "0" for r in sub))}; last release over 2 years ago {pct(stale)}; with a known security advisory '
                 f'{pct(sum(int(r["advisories"] or 0) > 0 for r in sub))}; mentions SMTP {pct(sum(r["smtp"] == "1" for r in sub))}, DKIM '
                 f'{pct(sum(r["dkim"] == "1" for r in sub))}, queueing {pct(sum(r["queue"] == "1" for r in sub))}, an email API {pct(sum(r["api"] == "1" for r in sub))}.')
    php = Counter(re.sub(r'[^0-9.].*$', '', re.sub(r'^[^0-9]*', '', r['php_min'] or ''))[:3] or 'not stated' for r in rows[:1000])
    L += ['', 'Lowest PHP version the latest release asks for (top 1,000): ' + ', '.join(f'{k} {v}' for k, v in php.most_common(10))]
    lic = Counter((r['licence'] or 'none').split()[0] for r in rows)
    L += ['Licences (all): ' + ', '.join(f'{k} {v}' for k, v in lic.most_common(8)),
          'Downloads: the top 20 packages hold ' + f'{100 * sum(int(r["downloads_total"] or 0) for r in rows[:20]) / max(sum(int(r["downloads_total"] or 0) for r in rows), 1):.1f}% of all downloads.',
          'Limits: features read from descriptions and keywords only (lower bound); GitHub archived status not read; hand-check 30 rows of packages.tsv before publishing.']
    open(os.path.join(out, 'summary.txt'), 'w').write('\n'.join(L) + '\n')


if __name__ == '__main__':
    main(sys.argv[1])
