"""Write INDEX.csv and SKIPPED.csv for the pack, plus a pack-1 vs pack-2 diff in _work/changes.json."""
import csv, json, os, glob
from common import *
P1 = WORK + '/pack1'
old = {}
for r in csv.DictReader(open(P1 + '/INDEX.csv')): old[r['slug']] = r
old_skip = {r['slug']: r for r in csv.DictReader(open(P1 + '/SKIPPED.csv'))}
rows = []; changes = []
for x in CATALOG:
    if x['slug'] in SKIP: continue
    d = folder(x); L = json.load(open(d + '/listing.json'))
    imgs = sorted(os.listdir(d + '/images'))
    files = L['digital_files_to_upload']
    o = old.get(x['slug'])
    status = 'new (skipped in pack 1)' if x['slug'] in old_skip else 'rebuilt'
    rows.append({'rank': x['rank'], 'slug': x['slug'], 'title': L['title'], 'price_usd': L['price_usd'], 'regular_usd': L['regular_usd'],
                 'section': L['section'], 'image_count': len(imgs), 'images_max_kb': max(os.path.getsize(f"{d}/images/{i}") for i in imgs) // 1024,
                 'digital_files': ' | '.join(files), 'file_sizes_kb': ' | '.join(str(os.path.getsize(f"{d}/files/{f}") // 1024) for f in files),
                 'worked_example': 'yes' if L['checked_against_worked_example'] else 'no', 'status': status, 'listing_dir': os.path.relpath(d, ETSY)})
    changes.append({'rank': x['rank'], 'slug': x['slug'], 'status': status,
                    'title_changed': bool(o) and o['title'] != L['title'], 'old_title': o['title'] if o else None, 'new_title': L['title'],
                    'old_price': float(o['price_usd']) if o else None, 'new_price': L['price_usd']})
with open(ETSY + '/INDEX.csv', 'w', newline='') as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
with open(ETSY + '/SKIPPED.csv', 'w', newline='') as f:
    w = csv.DictWriter(f, fieldnames=['rank', 'slug', 'catalog_name', 'reason']); w.writeheader()
    for x in CATALOG:
        if x['slug'] in SKIP: w.writerow({'rank': x['rank'], 'slug': x['slug'], 'catalog_name': x['name'], 'reason': SKIP[x['slug']]})
json.dump(changes, open(WORK + '/changes.json', 'w'), indent=1)
print(len(rows), sum(c['status'].startswith('new') for c in changes), sum(c['title_changed'] for c in changes))
