import asyncio
import aiohttp

BASE = "https://json.tarkov.dev"

async def fetch_items(session, mode):
    async with session.get(f"{BASE}/{mode}/items") as response:
        response.raise_for_status()
        body = await response.json(content_type=None)
    return body["data"]["items"]

async def fetch_names(session, mode):
    async with session.get(f"{BASE}/{mode}/items_en") as response:
        response.raise_for_status()
        body = await response.json(content_type=None)
    return body["data"]

def format_price(item):
    if item is None or item["avg24hPrice"] is None:
        return "no flea data"
    return f"{item['avg24hPrice']:,} RUB"

async def main():
    search = input("Item to search: ").lower().replace(" ", "-")

    async with aiohttp.ClientSession() as session:
        regular = await fetch_items(session, "regular")
        season = await fetch_items(session, "pvp-season")
        names = await fetch_names(session, "regular")
        

    exact = []
    partial = []
    typed = search.replace("-", " ")

    # Step 1: sort matching items into two piles, print nothing yet
    for item_id, item in regular.items():
        short = names.get(item["shortName"], "").lower()

        if typed == short or search == item["normalizedName"]:
            exact.append(item_id)
        elif search in item["normalizedName"] or typed in short:
            partial.append(item_id)

    # Step 2: the loop is done, so now pick a pile
    matches = exact or partial[:5]

    if not matches:
        print("No item found")

    for item_id in matches:
        item = regular[item_id]
        print(names.get(item["name"], item["normalizedName"]))
        print("  Regular:", format_price(item))
        print("  Season: ", format_price(season.get(item_id)))
    
        

asyncio.run(main())