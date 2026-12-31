import time
import aiohttp
import discord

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

def price_card(item, season_item, names, traders):
    embed = discord.Embed(
        title=names.get(item["name"], item["normalizedName"]),
        url=item["wikiLink"],
        color=discord.Color.gold(),
    )
    embed.set_thumbnail(url=item["iconLink"])
    embed.add_field(name="Flea (Regular)", value=format_price(item))
    embed.add_field(name="Flea (Season)", value=format_price(season_item))

    # the offer with the highest ruble value, or None if no trader buys it
    best = max(item["sellToTrader"], key=lambda offer: offer["priceRUB"], default=None)
    if best:
        who = traders[best["trader"]]["normalizedName"].title()
        per_slot = best["priceRUB"] // (item["width"] * item["height"])
        embed.add_field(name="Best trader", value=f"{who}: {best['priceRUB']:,} RUB", inline=False)
        embed.add_field(name="Trader value per slot", value=f"{per_slot:,} RUB")

    return embed

def find_items(query, items, names,):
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

def format_quest(quest, names, traders, items, item_names):
    trader = traders[quest["trader"]]["normalizedName"].title()

    lines = [f"### {trader} · Level {quest['minPlayerLevel']}", "### 📋 Objectives"]
    for objective in quest["objectives"]:
        lines.append("• " + names.get(objective["description"], "Unknown"))

    rewards = quest["finishRewards"]
    lines += ["### 🎁 Rewards", f"• {quest['experience']:,} XP"]
    for rep in rewards["traderStanding"]:
        who = traders[rep["trader"]]["normalizedName"].title()
        lines.append(f"• {who} rep {rep['standing']:+}")
    for reward in rewards["items"]:
        item = items[reward["item"]]
        lines.append(f"• {reward['count']:,}x {item_names.get(item['name'], 'Unknown')}")

    return discord.Embed(
        title=names.get(quest["name"], quest["normalizedName"]),
        url=quest["wikiLink"],            # makes the title a link to the wiki
        description="\n".join(lines)[:4096],
        color=discord.Color.gold(),
    )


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

def hideout_names(stations):
    level_names = {}
    for station in stations.values():
        name = station["normalizedName"].replace("-", " ").title()
        for lvl in station["levels"]:
            level_names[lvl["id"]] = f"{name} {lvl['level']}"
    return level_names

#async def traderlvls(traders):
    

async def fetch_progress(token):
    headers = {"Authorization": f"Bearer {token}"}
    async with aiohttp.ClientSession() as session:
        async with session.get("https://api.tarkovtracker.org/progress", headers=headers) as response:
            response.raise_for_status()
            body = await response.json()
    return body["data"]


def format_progress(data, tasks, names, level_names) -> discord.Embed:
    done = 0
    active = []
    for entry in data.get("tasksProgress", []):
        quest = tasks.get(entry["id"])
        if quest is None:
            continue
        if entry.get("complete"):
            done += 1
        elif entry.get("active"):
            active.append(names.get(quest["name"], "Unknown"))

    built = [
        level_names.get(module["id"], "Unknown")
        for module in data.get("hideoutModulesProgress", [])
        if module.get("complete")
    ]

    # Color-code the embed border by PMC faction (Gold for USEC, Crimson for BEAR)
    faction = data.get("pmcFaction", "PMC").upper()
    color = discord.Color.gold() if faction == "USEC" else discord.Color.dark_red()

    embed = discord.Embed(
        title=f"🪖 {faction} Progress Report",
        color=color
    )

    # Top row: Side-by-side summary stats
    embed.add_field(name="Level", value=f"**{data.get('playerLevel', '?')}**", inline=True)
    embed.add_field(name="Quests Done", value=f"**{done}**", inline=True)
    embed.add_field(name="Hideout Modules", value=f"**{len(built)}**", inline=True)

    # Helper to format clean bullet points and safely truncate before Discord's 1024-char limit
    def format_list(items: list[str]) -> str:
        if not items:
            return "*None*"
        lines = []
        total_len = 0
        for i, item in enumerate(items):
            line = f"• {item}"
            # Leave ~30 chars of buffer for the "+ X more..." overflow line
            if total_len + len(line) + 1 > 990:
                lines.append(f"*...and {len(items) - i} more*")
                break
            lines.append(line)
            total_len += len(line) + 1
        return "\n".join(lines)

    # Bottom sections: Full-width bulleted lists
    embed.add_field(
        name=f"📋 Active Quests ({len(active)})",
        value=format_list(sorted(active)),
        inline=False
    )
    embed.add_field(
        name=f"🏠 Hideout Built ({len(built)})",
        value=format_list(sorted(built)),
        inline=False
    )

    return embed



