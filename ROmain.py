import os
from tkinter.font import names
import discord
import random
import tarklinkerDB as links
import tarkovfunctions as tarkov
from discord import app_commands
from dotenv import load_dotenv


load_dotenv()
TOKEN = os.getenv('DISCORD_TOKEN')
GUILD = discord.Object(id=int(os.getenv('GUILD_ID')))

class RONINBOT(discord.Client):
    def __init__(self):
        super().__init__(intents=discord.Intents.default())
        self.tree = app_commands.CommandTree(self)   # holds your slash commands

    async def setup_hook(self):                      # runs once at startup
        self.tree.copy_global_to(guild=GUILD)
        await self.tree.sync(guild=GUILD)

    async def on_ready(self):
        cmds = await self.tree.fetch_commands(guild=GUILD)
        print([c.name for c in cmds])

bot = RONINBOT()


@bot.tree.command(name="hello", description="making sure roninbot is working")
async def hello(interaction: discord.Interaction):
    await interaction.response.send_message(f"Hello, yes I'm operating {interaction.user.mention}")



@bot.tree.command(name="roll", description="Roll a dice, you can specify the number of sides or if not specified the default is 6") #overcomplicated the fuck out of this command because i think im funny
async def roll(interaction: discord.Interaction, sides: int = 6):
    if sides < 1:
        await interaction.response.send_message("you should have been a bot tester with answers like this. pick a number greater than 0.")
        return
    elif sides == 1:
        await interaction.response.send_message("you want me to roll a one sided die dickhead? ok for sure bro here, OOOOHHH!! you rolled a 1. you're a real piece of work you know that?")
        return
    elif sides == 2:
        await interaction.response.send_message("ok smart guy we will flip a coin instead")
        coin_flip = random.choice(["Heads", "Tails"])
        await interaction.followup.send(f"You flipped {coin_flip}!")
        return
    elif sides == 3:
        await interaction.response.send_message("why the fuck are we rolling a 3 sided die man. we are flipping a coin instead if it lands on the edge you're goated i guess. (heads = 1 tails = 2 edge = 3)")
        coin_flip = random.choice(["Heads", "Tails", "Edge"])
        await interaction.followup.send(f"You flipped {coin_flip}!")
        return
    elif sides > 100:
        await interaction.response.send_message("if you can show me a real die that has over 100 sides let alone 100 i'll update the code. until then, pick a number less than 100 pal.")
        return
    else:
        await interaction.response.send_message(f"Rolling a {sides}-sided dice")
        dice_roll = random.randint(1, sides)
        await interaction.followup.send(f"You rolled a {dice_roll}!")
        if dice_roll < sides / 2:
            await interaction.followup.send(f"pretty shit roll {interaction.user.mention}")
        elif dice_roll < round(sides * 0.99):  # Adjust this threshold as needed but this should be fine
            await interaction.followup.send(f"pretty good roll {interaction.user.mention}")
        else:
            await interaction.followup.send(f"whatever y'all were rolling for, {interaction.user.mention} just got a {dice_roll}, pack it up.")

@bot.tree.command(name="tarkprice", description="Look up a Tarkov item price")
async def price(interaction: discord.Interaction, item_name: str):
    await interaction.response.defer()   # "thinking...", the download can be slow

    regular = (await tarkov.fetch("regular/items"))["items"]
    season = (await tarkov.fetch("pvp-season/items"))["items"]
    names = await tarkov.fetch("regular/items_en")

    matches = tarkov.find_items(item_name, regular, names)
    if not matches:
        await interaction.followup.send("No item found")
        return

    reply = ""
    for item_id in matches:
        item = regular[item_id]
        reply += names.get(item["name"], item["normalizedName"]) + "\n"
        reply += "  Regular: " + tarkov.format_price(item) + "\n"
        reply += "  Season:  " + tarkov.format_price(season.get(item_id)) + "\n"


    await interaction.followup.send(reply)

@bot.tree.command(name="tarkquest", description="Look up a Tarkov quest")
async def quest(interaction: discord.Interaction, quest_name: str):
    await interaction.response.defer()

    tasks = (await tarkov.fetch("regular/tasks"))["tasks"]
    names = await tarkov.fetch("regular/tasks_en")
    traders = await tarkov.fetch("regular/traders")
    items = (await tarkov.fetch("regular/items"))["items"]
    item_names = await tarkov.fetch("regular/items_en")
    matches = tarkov.find_tasks(quest_name, tasks, names)
    if not matches:
        await interaction.followup.send("No quest found")
        return

    for task_id in matches:
        await interaction.followup.send(tarkov.format_tasks(tasks[task_id], names, traders, items, item_names))

@bot.tree.command(name="tarkprogress", description="Show my Tarkov quest progress")
async def progress(interaction: discord.Interaction):
    token = links.get(interaction.user.id)
    if token is None:
        await interaction.response.send_message(
            "Use `/link` first to connect your TarkovTracker account. Run the command with no arguments to read the instructions.",
            ephemeral=True
        )
        return

    await interaction.response.defer()

    data = await tarkov.fetch_progress(token)
    tasks = (await tarkov.fetch("pvp-season/tasks"))["tasks"]
    names = await tarkov.fetch("pvp-season/tasks_en")
    stations = await tarkov.fetch("pvp-season/hideout")

    level_names = tarkov.hideout_names(stations)
    embed = tarkov.format_progress(data, tasks, names, level_names)
    
    # Put the user's Discord avatar and display name at the top of the card
    embed.set_author(
        name=interaction.user.display_name,
        icon_url=interaction.user.display_avatar.url
    )

    await interaction.followup.send(embed=embed)



LINK_HELP = (
    "**Link your TarkovTracker account**\n"
    "PLEASE READ, These are instructions on how to link your TarkovTracker account to this bot. If you don't follow these steps, the bot will not be able to read your progress.\n\n"
    "1. Sign in at https://tarkovtracker.org\n"
    "2. Open the **API token** settings\n"
    "3. Create a token for your prefered gamemode, (season, pvp, pve) with only **read progress** ticked\n"
    "4. Copy the token you generated, then run `/tarklink` and paste it into `token`\n\n"
    "Don't post your token in chat by accident like an idiot, or im gonna harvest your tark data.\n "
    "you can revoke yours on the site anytime. you can also unlink it at any time. using the /unlink command\n\n"
    "DONT SHARE YOUR FUCKIN TOKENS WITH ANYONE just link it, it goes in the bot database and is encrypted with fernet because I'm goated and not a vibecoder, the db is ignored in the .gitignore file and i literally would have no use with them personally.\n\n"
    "dont forget to make sure your tarkovtracker is set up to your tark account, on the website, it will ask you to search your username, have you insert your log files, and then a few optional steps, and it should find your character.\n\n"
    "once you link your account, you can use the /tarkprogress command to see your progress. if its not showing up immediatly you can refresh discord with cntr+R and it should work"
)

@bot.tree.command(name="tarklink", description="**enter this command with no argument for instructions**, Link your TarkovTracker account")
async def link(interaction: discord.Interaction, token: str = None):
    if token is None:
        await interaction.response.send_message(LINK_HELP, ephemeral=True)
        return
    token = token.strip()    
    if len(token) != 22:
        await interaction.response.send_message("That token is not the right length gangster, make sure you copied it correctly from TarkovTracker, I LITERALLY wrote out instructions man.", ephemeral=True)
        return
    if links.get(interaction.user.id) is not None:
        await interaction.response.send_message("You already have a token linked silly guy, if you want to change it, unlink your current token first and then run the command again with your new token.", ephemeral=True)
        return
    
    links.saves(interaction.user.id, token.strip())
    await interaction.response.send_message("Linked!", ephemeral=True)
    

@bot.tree.command(name="tarkunlink", description="Unlink your TarkovTracker account")
async def unlink(interaction: discord.Interaction):
    links.delete(interaction.user.id)
    if links.get(interaction.user.id) is None:
        await interaction.response.send_message("Unlinked!", ephemeral=True)
    else:
        await interaction.response.send_message("Failed to unlink. probably shoot me a message and I'll figure it out. god I hope this doesnt ever throw.", ephemeral=True)


bot.run(TOKEN)

