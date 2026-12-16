import os
import requests

BS_API_KEY = os.environ["BS_API_KEY"]
PLAYER_TAG = os.environ["BS_PLAYER_TAG"].replace("#", "")
SUPABASE_URL = os.environ["SUPABASE_URL"].rstrip("/")
SUPABASE_KEY = os.environ["SUPABASE_SECRET_KEY"]

bs_headers = {"Authorization": f"Bearer {BS_API_KEY}"}
sb_headers = {
    "apikey": SUPABASE_KEY,
    "Authorization": f"Bearer {SUPABASE_KEY}",
    "Content-Type": "application/json",
    "Prefer": "resolution=ignore-duplicates",
}

base = "https://bsproxy.royaleapi.dev/v1"

player = requests.get(f"{base}/players/%23{PLAYER_TAG}", headers=bs_headers, timeout=15)
player.raise_for_status()
trophies = player.json()["trophies"]

requests.post(
    f"{SUPABASE_URL}/rest/v1/trophy_history",
    headers=sb_headers,
    json={"trophies": trophies},
    timeout=15,
).raise_for_status()

log = requests.get(f"{base}/players/%23{PLAYER_TAG}/battlelog", headers=bs_headers, timeout=15)
log.raise_for_status()

rows = []
for item in log.json().get("items", []):
    battle = item.get("battle", {})
    event = item.get("event", {})
    brawler = None
    for team in battle.get("teams", []):
        for p in team:
            if p.get("tag", "").replace("#", "") == PLAYER_TAG:
                brawler = p.get("brawler", {}).get("name")
    if not brawler:
        for p in battle.get("players", []):
            if p.get("tag", "").replace("#", "") == PLAYER_TAG:
                brawler = p.get("brawler", {}).get("name")
    rows.append({
        "battle_time": item["battleTime"],
        "mode": event.get("mode") or battle.get("mode"),
        "map": event.get("map"),
        "brawler": brawler,
        "result": battle.get("result"),
        "trophy_change": battle.get("trophyChange"),
    })

if rows:
    requests.post(
        f"{SUPABASE_URL}/rest/v1/battles?on_conflict=battle_time",
        headers=sb_headers,
        json=rows,
        timeout=15,
    ).raise_for_status()
