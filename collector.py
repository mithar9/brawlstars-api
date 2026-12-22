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

latest_res = requests.get(
    f"{SUPABASE_URL}/rest/v1/trophy_history",
    headers=sb_headers,
    params={"select": "trophies", "order": "created_at.desc", "limit": "1"},
    timeout=15,
)
latest_res.raise_for_status()
latest_data = latest_res.json()
last_trophies = latest_data[0]["trophies"] if latest_data else None

if last_trophies != trophies:
    r_trophy = requests.post(
        f"{SUPABASE_URL}/rest/v1/trophy_history",
        headers=sb_headers,
        json={"trophies": trophies},
        timeout=15,
    )
    if not r_trophy.ok:
        print("TROPHY ERROR:", r_trophy.status_code, r_trophy.text)
        r_trophy.raise_for_status()
    print(f"Trophies changed: {last_trophies} -> {trophies} (saved)")
else:
    print(f"No trophy change ({trophies}), skipped.")

log = requests.get(f"{base}/players/%23{PLAYER_TAG}/battlelog", headers=bs_headers, timeout=15)
log.raise_for_status()

def map_battle_type(raw_type):
    if raw_type == "soloRanked":
        return "ranked"
    if raw_type == "ranked":
        return "ladder"
    return raw_type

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
        "battle_type": map_battle_type(battle.get("type")),
        "mode": event.get("mode") or battle.get("mode"),
        "map": event.get("map"),
        "brawler": brawler,
        "result": battle.get("result"),
        "trophy_change": battle.get("trophyChange"),
    })

if rows:
    r_battles = requests.post(
        f"{SUPABASE_URL}/rest/v1/battles?on_conflict=battle_time",
        headers=sb_headers,
        json=rows,
        timeout=15,
    )
    if not r_battles.ok:
        print("BATTLES ERROR:", r_battles.status_code, r_battles.text)
        r_battles.raise_for_status()
