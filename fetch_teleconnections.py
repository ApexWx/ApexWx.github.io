import csv
import json
import urllib.request
from datetime import datetime, timezone

DAYS_TO_KEEP = 120

# Live NOAA plain-text endpoints
CPC_ASCII_FEEDS = {
    "AO": "https://ftp.cpc.ncep.noaa.gov/cwlinks/norm.daily.ao.index.b500101.current.ascii",
    "NAO": "https://ftp.cpc.ncep.noaa.gov/cwlinks/norm.daily.nao.index.b500101.current.ascii",
    "PNA": "https://ftp.cpc.ncep.noaa.gov/cwlinks/norm.daily.pna.index.b500101.current.ascii",
}

PSL_DAILY_FEEDS = {
    "EPO": "https://psl.noaa.gov/data/timeseries/daily/data/epo.day.data",
    "WPO": "https://psl.noaa.gov/data/timeseries/daily/data/wpo.day.data",
    "GBI": "https://psl.noaa.gov/data/timeseries/daily/data/gbi.day.data",
}


def fetch_text(url: str, timeout: int = 20) -> str:
    req = urllib.request.Request(url, headers={"User-Agent": "ApexWx-Teleconnections/1.0"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read().decode("utf-8", errors="replace")


def parse_cpc_ascii(raw: str) -> dict:
    """Parses whitespace-delimited: YYYY MM DD VALUE"""
    out = {}
    for line in raw.splitlines():
        parts = line.strip().split()
        if len(parts) < 4:
            continue
        try:
            y, m, d, val = int(parts[0]), int(parts[1]), int(parts[2]), float(parts[3])
            if abs(val) > 20:  # filter missing-value sentinels like -99.9
                continue
            out[f"{y:04d}-{m:02d}-{d:02d}"] = round(val, 3)
        except ValueError:
            continue
    return out


def parse_psl_daily(raw: str) -> dict:
    """Parses whitespace-delimited: YYYY MM DD VALUE (ignoring header/footer)"""
    out = {}
    for line in raw.splitlines():
        parts = line.strip().split()
        if len(parts) < 4:
            continue
        try:
            y, m, d, val = int(parts[0]), int(parts[1]), int(parts[2]), float(parts[3])
            if y < 1940 or val <= -900:
                continue
            out[f"{y:04d}-{m:02d}-{d:02d}"] = round(val, 3)
        except ValueError:
            continue
    return out


def main():
    series = {}
    status = {}

    for name, url in CPC_ASCII_FEEDS.items():
        try:
            data = parse_cpc_ascii(fetch_text(url))
            series[name] = data
            status[name] = f"ok ({len(data)} days)"
        except Exception as e:
            print(f"[WARN] Failed {name}: {e}")
            status[name] = f"error: {e}"

    for name, url in PSL_DAILY_FEEDS.items():
        try:
            data = parse_psl_daily(fetch_text(url))
            series[name] = data
            status[name] = f"ok ({len(data)} days)"
        except Exception as e:
            print(f"[WARN] Failed {name}: {e}")
            status[name] = f"error: {e}"

    all_dates = sorted({d for idx in series.values() for d in idx.keys()})
    recent_dates = all_dates[-DAYS_TO_KEEP:] if all_dates else []
    indices = [k for k in ["AO", "NAO", "PNA", "EPO", "WPO", "GBI"] if k in series]

    # 1. Write CSV for personal review / Excel
    with open("teleconnections.csv", "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["date"] + indices)
        for d in recent_dates:
            writer.writerow([d] + [series[k].get(d, "") for k in indices])

    # 2. Write JSON for the Apex Wx website dashboard
    payload = {
        "updated_utc": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
        "status": status,
        "dates": recent_dates,
        "series": {k: [series[k].get(d, None) for d in recent_dates] for k in indices},
    }
    with open("teleconnections.json", "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2)

    print(f"Saved teleconnections.csv and teleconnections.json ({len(recent_dates)} days).")
    for k, v in status.items():
        print(f"  - {k}: {v}")


if __name__ == "__main__":
    main()