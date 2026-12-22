"""Collect the public BHX store locator via its normal browser interface.

Only requests triggered by the public UI are observed; no credentials, API
request manipulation, CAPTCHA solving or access-control evasion. Stops on
access denial or incomplete pagination, and preserves province checkpoints.
"""
import argparse
import csv
import json
import pathlib
import re
import time
from datetime import datetime
from zoneinfo import ZoneInfo
from playwright.sync_api import sync_playwright

URL = "https://www.bachhoaxanh.com/he-thong-sieu-thi"
ENDPOINT = "https://api.bachhoaxanh.com/gw/Location/V2/GetStoresByLocation"
ROOT = pathlib.Path(__file__).resolve().parent / "data"
CHECKPOINT = ROOT / "checkpoints"
FIELDS = ["storeId","storeAddress","storeLocation","lat","lng","provinceId",
          "districtId","wardId","isStoreVirtual","openHour","province_website",
          "observed_at","source_url"]
def now():
    return datetime.now(ZoneInfo("Asia/Ho_Chi_Minh")).isoformat(timespec="seconds")
def save_json(path, obj):
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding="utf-8")
    tmp.replace(path)
def save_csv(path, rows, fields):
    tmp = path.with_suffix(path.suffix + ".tmp")
    with tmp.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)
    tmp.replace(path)
def coord_ok(r):
    try: return 8 <= float(r["lat"]) <= 24 and 102 <= float(r["lng"]) <= 110
    except (ValueError, TypeError, KeyError): return False
def report(footer, regions):
    docs = [json.loads(p.read_text(encoding="utf-8")) for p in sorted(CHECKPOINT.glob("province_*.json"))]
    unique, duplicates = {}, []
    province_summary = []
    for doc in docs:
        rows = doc["stores"]
        province_summary.append({"province_website":doc["province_website"],"expected":doc["reported_total"],"collected":len(rows),"unique_store_ids":len({r["storeId"] for r in rows}),"coordinates_valid":sum(coord_ok(r) for r in rows),"observed_at":doc["observed_at"]})
        for r in rows:
            enriched = r | {"province_website": doc["province_website"],"observed_at":doc["observed_at"],"source_url":URL}
            if r["storeId"] in unique: duplicates.append({"storeId":r["storeId"],"first":unique[r["storeId"]]["province_website"],"second":doc["province_website"]})
            else: unique[r["storeId"]] = enriched
    data=list(unique.values())
    valid=[r for r in data if coord_ok(r) and r.get("isStoreVirtual") is False]
    save_csv(ROOT/"bhx_stores.csv",data,FIELDS)
    save_csv(ROOT/"province_validation.csv",province_summary,["province_website","expected","collected","unique_store_ids","coordinates_valid","observed_at"])
    save_json(ROOT/"bhx_stores.geojson",{"type":"FeatureCollection","features":[
        {"type":"Feature","id":r["storeId"],"geometry":{"type":"Point","coordinates":[float(r["lng"]),float(r["lat"])]},"properties":{k:v for k,v in r.items() if k not in ("lat","lng")}} for r in valid]})
    save_json(ROOT/"crawl_audit.json",{"updated_at":now(),"source":URL,"public_api_observed":ENDPOINT,"footer_total":footer,"province_total":sum(x["expected"] for x in province_summary),"provinces_expected":len(regions),"provinces_completed":len(docs),"unique_store_ids":len(data),"valid_physical_coordinates":len(valid),"missing_or_out_of_bounds_coordinates":sum(not coord_ok(r) for r in data),"virtual_stores":sum(r.get("isStoreVirtual") is True for r in data),"duplicate_ids_across_provinces":duplicates,"all_provinces_completed":len(docs)==len(regions),"footer_matches_province_total":footer==sum(x["expected"] for x in province_summary)})
def run():
    parser=argparse.ArgumentParser()
    parser.add_argument("--headless",action="store_true",help="Only if normal site access works; no evasion.")
    opts=parser.parse_args()
    ROOT.mkdir(exist_ok=True); CHECKPOINT.mkdir(exist_ok=True)
    with sync_playwright() as p:
        browser=p.chromium.launch(headless=opts.headless)
        page=browser.new_page()
        responses=[]; denials=[]
        def on_response(r):
            if r.url.split("?")[0] != ENDPOINT: return
            if r.status in (403,429):
                denials.append(r.status)
                return
            try:
                obj=r.json()
                data=obj["data"]
                if isinstance(data.get("stores"),list) and isinstance(data.get("total"),int):
                    responses.append(data)
            except Exception as exc: print("RESPONSE_ERROR",str(exc)[:200],flush=True)
        page.on("response",on_response)
        def check_denial():
            if denials: raise RuntimeError(f"Store API denied access: {denials}; stopping.")
        def wait_response(before,timeout=30):
            end=time.monotonic()+timeout
            while time.monotonic()<end:
                check_denial()
                if len(responses)>before: return responses[-1]
                page.wait_for_timeout(150)
            raise RuntimeError("No store-list response observed; stopping.")
        def count_footer():
            x=page.get_by_role("link",name=re.compile(r"^Xem \d+ cửa hàng$")).first
            return int(re.search(r"\d+",x.inner_text()).group())
        try:
            doc=page.goto(URL,wait_until="domcontentloaded",timeout=45000)
            if doc is None or doc.status in (403,429): raise RuntimeError("Document access denied; stopping.")
            page.locator("main li.list-disc").first.wait_for(state="visible",timeout=30000)
            initial=wait_response(0)
            current="Thành phố Hồ Chí Minh"
            province_search=page.get_by_placeholder("Nhập tên Tỉnh thành để tìm nhanh hơn")
            page.get_by_text(current,exact=True).click()
            province_search.wait_for(state="visible")
            regions=province_search.evaluate("(e) => e.parentElement.nextElementSibling.innerText.split('\\n').filter(Boolean)")
            page.get_by_text(current,exact=True).first.click()
            if not regions or current not in regions: raise RuntimeError("Province dropdown not found.")
            footer=count_footer()
            # Start from the default province, then visit the others.
            order=[current]+[r for r in regions if r!=current]
            print(f"START {now()} footer={footer} provinces={len(order)}",flush=True)
            for idx, province in enumerate(order,1):
                dest=CHECKPOINT/f"province_{idx:02d}.json"
                if dest.exists():
                    existing=json.loads(dest.read_text(encoding="utf-8"))
                    if existing["province_website"]!=province: raise RuntimeError(f"Checkpoint order changed: {dest}")
                    print(f"SKIP {province}: checkpoint {len(existing['stores'])}",flush=True)
                    continue
                if province==current and idx==1:
                    data=initial
                else:
                    previous=len(responses)
                    page.get_by_text(current,exact=True).click()
                    province_search.wait_for(state="visible")
                    page.get_by_text(province,exact=True).last.click()
                    current=province
                    data=wait_response(previous)
                    short=province.removeprefix("Thành phố ").removeprefix("Tỉnh ")
                    page.locator("main li.list-disc").filter(has_text=re.compile(re.escape(short),re.I)).first.wait_for(state="visible",timeout=30000)
                total=data["total"]
                rows=list(data["stores"])
                if not rows or len(rows)>total: raise RuntimeError(f"Unexpected initial response {province}")
                # Note: each click generates a new page via the official site.
                # Don't send more requests than the normal UI.
                print(f"PROVINCE {idx}/{len(order)} {province} expected={total}",flush=True)
                while len(rows)<total:
                    check_denial()
                    before=len(responses)
                    dom_before=page.locator("main li.list-disc").count()
                    more = page.get_by_text(re.compile(r"^Xem thêm \d+ cửa hàng$"))
                    try:
                        more.click(timeout=8000)
                    except Exception:
                        # Read the obstructing UI, don't force clicks or bypass a challenge.
                        overlays=page.locator("div.fixed.inset-0")
                        print("OVERLAY_COUNT",overlays.count(),flush=True)
                        for ov in overlays.all():
                            if ov.is_visible():
                                print("OVERLAY",ov.evaluate("(e)=>e.outerHTML.slice(0,13000)"),flush=True)
                        print("PAGE_TEXT",page.locator("body").inner_text()[-5000:],flush=True)
                        page.screenshot(path=str(ROOT/"blocked_ui.png"))
                        raise
                    data=wait_response(before)
                    if data["total"]!=total: raise RuntimeError(f"Province total changed while collecting {province}: {total} -> {data['total']}.")
                    batch=data["stores"]
                    if not batch: raise RuntimeError(f"Empty batch {province} at {len(rows)}")
                    if len(batch)>10 and len(batch)>len(rows): rows=list(batch)
                    else: rows.extend(batch)
                    page.locator("main li.list-disc").nth(dom_before).wait_for(state="visible",timeout=30000)
                    if len(rows)%100==0 or len(rows)>=total:
                        print(f"PROGRESS {province}: {len(rows)}/{total}",flush=True)
                    page.wait_for_timeout(350)
                dom_total=page.locator("main li.list-disc").count()
                ids={r["storeId"] for r in rows}
                if len(rows)!=total or len(ids)!=total or dom_total!=total:
                    raise RuntimeError(f"Validation failure {province}: API rows={len(rows)}, unique={len(ids)}, DOM={dom_total}, expected={total}")
                save_json(dest,{"province_website":province,"reported_total":total,"observed_at":now(),"stores":rows})
                report(footer,regions)
                print(f"COMPLETE {province} {total} coordinates={sum(coord_ok(r) for r in rows)}",flush=True)
            report(footer,regions)
            print("DONE", (ROOT/"crawl_audit.json").read_text(encoding="utf-8"),flush=True)
        finally:
            browser.close()
if __name__=="__main__": run()
