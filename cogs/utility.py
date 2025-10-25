import discord
from discord import app_commands
from discord.ext import commands
from config import REGIONS, COLOR_PRIMARY
import traceback

class Utility(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="help", description="Show all available commands")
    async def help(self, interaction: discord.Interaction):
        embed = discord.Embed(
            title="🎮 League of Legends Discord Bot - Help",
            description="Your ultimate League companion! Here are all available commands:",
            color=COLOR_PRIMARY
        )

        # Player Commands
        player_cmds = (
            "`/player <name> [region]` - View player profile, rank, and stats\n"
            "`/mastery <name> [region] [count]` - View champion mastery\n"
            "`/register <name> [region]` - Register for server leaderboard"
        )
        embed.add_field(name="👤 Player Commands", value=player_cmds, inline=False)

        # Match Commands
        match_cmds = (
            "`/matches <name> [region] [count]` - View recent match history\n"
            "`/lastmatch <name> [region]` - Detailed view of last match\n"
            "`/live <name> [region]` - Check if player is in a live game"
        )
        embed.add_field(name="📊 Match Commands", value=match_cmds, inline=False)

        # Champion Commands
        champ_cmds = (
            "`/rotation [region]` - View free champion rotation\n"
            "`/randomchamp [role]` - Get a random champion suggestion\n"
            "`/build <champion> [region]` - Get build recommendations\n"
            "`/items <item_name>` - Search for item information"
        )
        embed.add_field(name="🗡️ Champion & Build Commands", value=champ_cmds, inline=False)

        # Clash & Team Commands
        clash_cmds = (
            "`/clash [name] [region]` - View Clash tournament info\n"
            "`/teamcomp <champions>` - Analyze team composition\n"
            "`/compare <player1> <player2> [region]` - Compare two players"
        )
        embed.add_field(name="⚔️ Clash & Team Commands", value=clash_cmds, inline=False)

        # Leaderboard Commands
        lb_cmds = (
            "`/serverboard [region]` - View server leaderboard\n"
            "`/register <name> [region]` - Join the leaderboard\n"
            "`/compare <p1> <p2> [region]` - Compare players"
        )
        embed.add_field(name="🏆 Leaderboard Commands", value=lb_cmds, inline=False)

        # Mini-games
        game_cmds = (
            "`/champquiz` - Test your champion knowledge\n"
            "`/randompick [count] [role]` - Random champion picker\n"
            "`/guesselo` - Guess player rank from stats\n"
            "`/coinflip` - Flip a coin\n"
            "`/rolldice [sides]` - Roll a dice"
        )
        embed.add_field(name="🎮 Mini-Games", value=game_cmds, inline=False)

        # Utility
        util_cmds = (
            "`/help` - Show this help message\n"
            "`/regions` - List all supported regions\n"
            "`/ping` - Check bot latency\n"
            "`/about` - About this bot"
        )
        embed.add_field(name="🔧 Utility Commands", value=util_cmds, inline=False)

        embed.set_footer(text="Use slash commands (/) to interact with the bot!")
        embed.timestamp = discord.utils.utcnow()

        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="regions", description="List all supported regions")
    async def regions(self, interaction: discord.Interaction):
        embed = discord.Embed(
            title="🌍 Supported Regions",
            description="List of all regions you can use with commands:",
            color=COLOR_PRIMARY
        )

        region_list = {
            'Americas': ['na (North America)', 'br (Brazil)', 'lan (Latin America North)', 'las (Latin America South)'],
            'Europe': ['euw (Europe West)', 'eune (Europe Nordic & East)', 'tr (Turkey)', 'ru (Russia)'],
            'Asia': ['kr (Korea)', 'jp (Japan)'],
            'Southeast Asia': ['oce (Oceania)', 'ph (Philippines)', 'sg (Singapore)', 'th (Thailand)', 'tw (Taiwan)', 'vn (Vietnam)']
        }

        for continent, regions in region_list.items():
            embed.add_field(
                name=f"📍 {continent}",
                value="\n".join(f"• `{r}`" for r in regions),
                inline=False
            )

        embed.set_footer(text="Use the short codes (e.g., 'na', 'euw') in commands")

        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="ping", description="Check bot latency")
    async def ping(self, interaction: discord.Interaction):
        latency = round(self.bot.latency * 1000)

        embed = discord.Embed(
            title="🏓 Pong!",
            description=f"Bot latency: **{latency}ms**",
            color=discord.Color.green() if latency < 100 else discord.Color.orange() if latency < 200 else discord.Color.red()
        )

        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="about", description="About this bot")
    async def about(self, interaction: discord.Interaction):
        embed = discord.Embed(
            title="🤖 League of Legends Discord Bot",
            description="Your all-in-one League of Legends companion bot!",
            color=COLOR_PRIMARY
        )

        embed.add_field(
            name="Features",
            value=(
                "✅ Player stats & rankings\n"
                "✅ Match history & live games\n"
                "✅ Champion info & builds\n"
                "✅ Clash & team analysis\n"
                "✅ Server leaderboards\n"
                "✅ Fun mini-games\n"
                "✅ Multi-region support"
            ),
            inline=True
        )

        embed.add_field(
            name="Stats",
            value=(
                f"**Servers:** {len(self.bot.guilds)}\n"
                f"**Users:** {sum(g.member_count for g in self.bot.guilds)}\n"
                f"**Commands:** 25+\n"
                f"**Uptime:** Active!"
            ),
            inline=True
        )

        embed.add_field(
            name="Powered By",
            value="• Riot Games API\n• Discord.py\n• Python",
            inline=False
        )

        embed.set_footer(text="Made with ❤️ for the League community")
        embed.timestamp = discord.utils.utcnow()

        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="invite", description="Get the bot invite link")
    async def invite(self, interaction: discord.Interaction):
        # Generate invite link
        permissions = discord.Permissions(
            read_messages=True,
            send_messages=True,
            embed_links=True,
            attach_files=True,
            read_message_history=True,
            add_reactions=True,
            use_slash_commands=True
        )

        invite_url = discord.utils.oauth_url(
            self.bot.user.id,
            permissions=permissions,
            scopes=["bot", "applications.commands"]
        )

        embed = discord.Embed(
            title="📨 Invite Bot",
            description=f"Click [here]({invite_url}) to invite this bot to your server!",
            color=COLOR_PRIMARY
        )

        embed.add_field(
            name="Why invite?",
            value=(
                "• Track your League stats\n"
                "• Compete on server leaderboards\n"
                "• Play fun mini-games\n"
                "• Get live match updates"
            ),
            inline=False
        )

        await interaction.response.send_message(embed=embed)

    @commands.command(name="sync")
    @commands.has_permissions(administrator=True)
    async def sync(self, ctx):
        """Manually sync slash commands (admin only)"""
        try:
            synced = await self.bot.tree.sync()
            await ctx.send(f"✅ Synced {len(synced)} command(s)!")
        except Exception as e:
            await ctx.send(f"❌ Failed to sync commands: {e}")

async def setup(bot):
    await bot.add_cog(Utility(bot))
