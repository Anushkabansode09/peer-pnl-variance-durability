import requests, json, os, time

# CHANGE THIS to your real email
HEADERS = {"User-Agent": "anushkabansode348@gmail.com"}

# Nike, Deckers, Crocs, Columbia Sportswear, Under Armour
TICKERS = ["NKE", "DECK", "CROX", "COLM", "UAA"]

os.makedirs("raw", exist_ok=True)

# Get the SEC's company ID (CIK) for each ticker
r = requests.get("https://www.sec.gov/files/company_tickers.json", headers=HEADERS)
r.raise_for_status()
cik_map = {d["ticker"]: str(d["cik_str"]).zfill(10) for d in r.json().values()}

for t in TICKERS:
    if t not in cik_map:
        print(t, "-> NOT FOUND in SEC list")
        continue
    url = f"https://data.sec.gov/api/xbrl/companyfacts/CIK{cik_map[t]}.json"
    resp = requests.get(url, headers=HEADERS)
    if resp.status_code != 200:
        print(t, "-> download FAILED, status", resp.status_code)
        continue
    with open(f"raw/{t}.json", "w") as f:
        json.dump(resp.json(), f)
    size_mb = os.path.getsize(f"raw/{t}.json") / 1_000_000
    print(t, f"-> saved ({size_mb:.1f} MB)")
    time.sleep(1)

print("Done.")