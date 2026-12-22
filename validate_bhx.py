from pathlib import Path
from collections import Counter
import json, csv
d=Path(__file__).parent/'data'
docs=[json.loads(f.read_text(encoding='utf-8')) for f in sorted((d/'checkpoints').glob('province_*.json'))]
assert docs, 'No checkpoints'
rows=[r for doc in docs for r in doc['stores']]
for doc in docs:
    assert len(doc['stores'])==doc['reported_total']
    assert len({r['storeId'] for r in doc['stores']})==len(doc['stores'])
raw_ids={str(r['storeId']) for r in rows}
csv_rows=list(csv.DictReader((d/'bhx_stores.csv').open(encoding='utf-8-sig')))
csv_ids={r['storeId'] for r in csv_rows}
assert len(csv_ids)==len(csv_rows), 'CSV IDs not unique'
assert csv_ids==raw_ids,'CSV and checkpoints differ'
gj=json.loads((d/'bhx_stores.geojson').read_text(encoding='utf-8'))
point_ids={str(f['id']) for f in gj['features']}
assert len(point_ids)==len(gj['features'])
csv_by_id={r['storeId']:r for r in csv_rows}
for f in gj['features']:
    row=csv_by_id[str(f['id'])]
    assert f['geometry']['coordinates']==[float(row['lng']),float(row['lat'])]
coords=Counter((r['lat'],r['lng']) for r in csv_rows if r['lat'] and r['lng'])
out={'verified_provinces':len(docs),'raw_records':len(rows),'unique_csv_ids':len(csv_ids),
     'csv_geojson_coordinate_match':True,'geojson_points':len(point_ids),
     'missing_store_address':sum(not r['storeAddress'].strip() for r in csv_rows),
     'missing_openHour':sum(not r['openHour'].strip() for r in csv_rows),
     'missing_lat_lng':sum(not r['lat'] or not r['lng'] for r in csv_rows),
     'duplicate_coordinate_pairs':sum(1 for x in coords.values() if x>1),
     'records_sharing_identical_coordinates':sum(x for x in coords.values() if x>1),
     'min_lat':min(float(r['lat']) for r in csv_rows if r['lat']),
     'max_lat':max(float(r['lat']) for r in csv_rows if r['lat']),
     'min_lng':min(float(r['lng']) for r in csv_rows if r['lng']),
     'max_lng':max(float(r['lng']) for r in csv_rows if r['lng'])}
(d/'validation.json').write_text(json.dumps(out,ensure_ascii=False,indent=2))
print(json.dumps(out,ensure_ascii=False,indent=2))
