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

def format_tasks(tasks, names, traders, items, item_names):
    trader = traders[tasks["trader"]]
    reply = names.get(tasks["name"], tasks["normalizedName"]) + "\n"
    reply += f"Required level: {tasks['minPlayerLevel']}\n"
    reply += "From Trader: " + trader["normalizedName"].title() + "\n"

    for objective in tasks["objectives"]:
        reply += "  - " + names.get(objective["description"], "unknown") + "\n"

    rewards = tasks["finishRewards"]
    reply += "Rewards:\n"
    reply += f"  XP: {tasks['experience']:,}\n"

    for rep in rewards["traderStanding"]:
        who = traders[rep["trader"]]["normalizedName"].title()
        reply += f"  {who} rep: {rep['standing']:+}\n"

    for reward in rewards["items"]:
        item = items[reward["item"]]                  # which key holds the ID?
        name = item_names.get(item["shortName"], "unknown")
        reply += f"  {reward['count']}x {name}\n"

    reply += "Wiki: " + tasks["wikiLink"] + "\n"

    return reply


def find_tasks(query, tasks, names):
    typed = query.lower().strip()
    search = typed.replace(" ", "-")
    exact, partial = [], []

    for task_id, task in tasks.items():
        short_task_name = names.get(task["name"], "").lower()
        if typed == short_task_name or search == task["normalizedName"]:
            exact.append(task_id)
        elif search in task["normalizedName"] or typed in short_task_name:
            partial.append(task_id)

    return exact or partial[:5]

async def fetch_progress(token):
    headers = {"Authorization": f"Bearer {token}"}
    async with aiohttp.ClientSession() as session:
        async with session.get("https://api.tarkovtracker.org/progress", headers=headers) as response:
            response.raise_for_status()
            body = await response.json()
    return body["data"]["tasksProgress"]

def format_progress(progress, tasks, names):
    reply = ""
    for entry in progress:
        quest = tasks.get(entry["id"])
        if quest is None:
            continue
        elif entry.get("complete"):
            reply += "quests' done: " + names.get(quest["name"], "unknown") + "\n"
        elif entry.get("active"):
            reply += "quests' active: " + names.get(quest["name"], "unknown") + "\n"
        else:
            reply += "other quests': " + names.get(quest["name"], "unknown") + "\n"

    return reply or "No quests recorded yet"

