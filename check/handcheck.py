"""Hand-check 30 rows of packages.tsv against live Packagist: top 20 by downloads + 10 random. Stdlib only."""
import csv, json, random, sys, time, urllib.request
rows = list(csv.DictReader(open(sys.argv[1], encoding='utf-8'), delimiter='\t'))
rows.sort(key=lambda r: -int(r['downloads_total'] or 0))
random.seed(7)
pick = rows[:20] + random.sample(rows[20:], 10)
ok = 0
for r in pick:
    n = r['name']
    d = json.load(urllib.request.urlopen(f'https://packagist.org/packages/{n}.json', timeout=30))['package']
    ab = 1 if d.get('abandoned') else 0
    live_total = d['downloads']['total']
    p2 = json.load(urllib.request.urlopen(f'https://repo.packagist.org/p2/{n}.json', timeout=30))['packages'][n]
    stable = [v for v in p2 if not any(x in v['version'].lower() for x in ('dev', 'alpha', 'beta', 'rc'))]
    latest = stable[0]['version'] if stable else (p2[0]['version'] if p2 else '')
    same = (str(ab) == r['abandoned'] and latest == r['latest'] and live_total >= int(r['downloads_total'] or 0))
    ok += same
    print(('OK  ' if same else 'DIFF'), n, '| abandoned', r['abandoned'], ab, '| latest', r['latest'], latest,
          '| dl', r['downloads_total'], live_total)
    time.sleep(0.5)
print(f'{ok}/{len(pick)} match (downloads only grow, so live >= snapshot counts as a match)')
