import time
import aiohttp

BASE = "https://json.tarkov.dev"
cache = {}   # added a cache so we can store the tarkov data for a time instead of redownloading the updated stuff all the time everything else is basically the same just turned into functions

async def fetch(path):
    if path in cache and time.monotonic() - cache[path][0] < 600:
        return cache[path][1]          # less than 10 minutes old, reuse it

    async with aiohttp.ClientSession() as session:
        async with session.get(f"{BASE}/{path}") as response:
            response.raise_for_status()
            body = await response.json(content_type=None)

    cache[path] = (time.monotonic(), body["data"])
    return body["data"]

def format_price(item):
    if item is None or item["avg24hPrice"] is None:
        return "no flea data"
    return f"{item['avg24hPrice']:,} RUB"

def find_items(query, items, names):
    typed = query.lower().strip()
    search = typed.replace(" ", "-")
    exact, partial = [], []

    for item_id, item in items.items():
        short = names.get(item["shortName"], "").lower()
        if typed == short or search == item["normalizedName"]:
            exact.append(item_id)
        elif search in item["normalizedName"] or typed in short:
            partial.append(item_id)

    return exact or partial[:5]