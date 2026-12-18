import csv
import json
import math
import urllib.request
from datetime import datetime, timezone

DAYS_TO_KEEP = 120
MJO_DAYS_TO_KEEP = 40
MAX_MJO_AGE_DAYS = 14

# Live NOAA plain-text endpoints (daily-updating CSVs)
CPC_CSV_FEEDS = {
    "AO": "https://ftp.cpc.ncep.noaa.gov/cwlinks/norm.daily.ao.cdas.z1000.19500101_current.csv",
    "NAO": "https://ftp.cpc.ncep.noaa.gov/cwlinks/norm.daily.nao.cdas.z500.19500101_current.csv",
    "PNA": "https://ftp.cpc.ncep.noaa.gov/cwlinks/norm.daily.pna.cdas.z500.19500101_current.csv",
}

PSL_DAILY_FEEDS = {
    "EPO": "https://psl.noaa.gov/data/timeseries/daily/data/epo.day.data",
    "WPO": "https://psl.noaa.gov/data/timeseries/daily/data/wpo.day.data",
    "GBI": "https://psl.noaa.gov/data/timeseries/daily/data/gbi.day.data",
}

MJO_URLS = [
    "https://www.bom.gov.au/climate/mjo/graphics/rmm.74toRealtime.txt",
    "http://www.bom.gov.au/clim_data/IDCKGEM000/rmm.74toRealtime.txt",
]

ENSO_RONI_URL = "https://www.cpc.ncep.noaa.gov/data/indices/RONI.ascii.txt"

MJO_PHASE_LABELS = {
    1: "Western Hemisphere & Africa",
    2: "Indian Ocean",
    3: "Indian Ocean",
    4: "Maritime Continent",
    5: "Maritime Continent",
    6: "Western Pacific",
    7: "Western Pacific",
    8: "Western Hemisphere & Africa",
}


def fetch_text(url: str, timeout: int = 20) -> str:
    req = urllib.request.Request(url, headers={"User-Agent": "ApexWx-Teleconnections/1.0"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read().decode("utf-8", errors="replace")


def parse_cpc_csv(raw: str) -> dict:
    """Parses comma-delimited: year,month,day,index_value (skipping header)"""
    out = {}
    for line in raw.splitlines():
        parts = line.strip().split(",")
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


def rmm_to_phase(rmm1: float, rmm2: float) -> int:
    """Computes standard Wheeler-Hendon MJO phase (1-8) from RMM1/RMM2."""
    angle = math.degrees(math.atan2(rmm2, rmm1))
    if angle < 0:
        angle += 360
    if angle < 45:
        return 6
    elif angle < 90:
        return 7
    elif angle < 135:
        return 8
    elif angle < 180:
        return 1
    elif angle < 225:
        return 2
    elif angle < 270:
        return 3
    elif angle < 315:
        return 4
    else:
        return 5


def fetch_mjo(days: int = MJO_DAYS_TO_KEEP):
    """Fetches Wheeler-Hendon RMM1/RMM2 MJO phase data from BoM."""
    last_err = None
    today = datetime.now(timezone.utc).date()

    for url in MJO_URLS:
        try:
            raw = fetch_text(url, timeout=25)
            rows = []
            for line in raw.splitlines()[2:]:  # skip 2 header lines
                parts = line.strip().split()
                if len(parts) < 7:
                    continue
                try:
                    y, m, d = int(parts[0]), int(parts[1]), int(parts[2])
                    rmm1, rmm2 = float(parts[3]), float(parts[4])
                    amp = float(parts[6])
                except ValueError:
                    continue
                if abs(rmm1) > 100 or abs(rmm2) > 100 or amp > 100:
                    continue
                phase = rmm_to_phase(rmm1, rmm2)
                rows.append({
                    "date": f"{y:04d}-{m:02d}-{d:02d}",
                    "rmm1": round(rmm1, 2),
                    "rmm2": round(rmm2, 2),
                    "phase": phase,
                    "amplitude": round(amp, 2),
                    "location": MJO_PHASE_LABELS.get(phase, "Unknown"),
                    "active": amp >= 1.0,
                })
            if rows:
                latest_dt = datetime.strptime(rows[-1]["date"], "%Y-%m-%d").date()
                age = (today - latest_dt).days
                if age > MAX_MJO_AGE_DAYS:
                    last_err = f"stale data from {url} (latest: {latest_dt}, {age} days old)"
                    print(f"[WARN] {last_err}")
                    continue
                return rows[-days:], f"ok ({len(rows)} days, latest {latest_dt})"
        except Exception as e:
            last_err = e
            print(f"[WARN] Failed MJO from {url}: {e}")
    return [], f"error: {last_err}"


def fetch_enso_roni():
    """Fetches latest Relative Oceanic Niño Index (RONI) from NOAA CPC."""
    try:
        raw = fetch_text(ENSO_RONI_URL, timeout=20)
        lines = [ln.strip() for ln in raw.splitlines() if ln.strip()]
        # Skip header; format is typically: SEAS YR TOTAL ANOM
        last = lines[-1].split()
        season, year = last[0], last[1]
        anom = float(last[-1])

        if anom >= 2.0:
            label = "Very Strong El Niño"
        elif anom >= 1.5:
            label = "Strong El Niño"
        elif anom >= 1.0:
            label = "Moderate El Niño"
        elif anom >= 0.5:
            label = "Weak El Niño"
        elif anom <= -0.5:
            label = "La Niña"
        else:
            label = "ENSO-Neutral"

        return {
            "index": "RONI",
            "season": f"{season} {year}",
            "value": round(anom, 2),
            "status": label,
        }, f"ok ({season} {year}: {anom:+.2f})"
    except Exception as e:
        print(f"[WARN] Failed ENSO RONI: {e}")
        return None, f"error: {e}"


def main():
    series = {}
    status = {}

    for name, url in CPC_CSV_FEEDS.items():
        try:
            data = parse_cpc_csv(fetch_text(url))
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

    mjo_rows, mjo_status = fetch_mjo(MJO_DAYS_TO_KEEP)
    status["MJO"] = mjo_status

    enso_data, enso_status = fetch_enso_roni()
    status["ENSO"] = enso_status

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
        "mjo": mjo_rows,
        "enso": enso_data,
    }
    with open("teleconnections.json", "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2)

    print(
        f"Saved teleconnections.csv and teleconnections.json "
        f"({len(recent_dates)} days, {len(mjo_rows)} MJO days)."
    )
    for k, v in status.items():
        print(f"  - {k}: {v}")


if __name__ == "__main__":
    main()