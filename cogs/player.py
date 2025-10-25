import discord
from discord import app_commands
from discord.ext import commands
from riotwatcher import LolWatcher
from config import RIOT_API_KEY, REGIONS, REGION_ROUTING, DEFAULT_REGION
from utils import get_rank_color, get_rank_emoji, format_winrate, get_profile_icon_url, create_error_embed, summoner_cache, get_account_by_riot_id
import traceback

class Player(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.lol_watcher = LolWatcher(RIOT_API_KEY)

    @app_commands.command(name="player", description="Look up a player's profile, rank, and stats")
    @app_commands.describe(
        summoner_name="The summoner name to look up",
        region="The region (na, euw, kr, etc.)"
    )
    async def player(self, interaction: discord.Interaction, summoner_name: str, region: str = "na"):
        await interaction.response.defer()

        try:
            # Validate region
            region_key = region.lower()
            if region_key not in REGIONS:
                await interaction.followup.send(embed=create_error_embed(
                    "Invalid Region",
                    f"Please use one of: {', '.join(REGIONS.keys())}"
                ))
                return

            platform = REGIONS[region_key]
            routing_region = REGION_ROUTING.get(platform, 'americas')

            # Check cache
            cache_key = f"{platform}_{summoner_name.lower()}"
            if cache_key in summoner_cache:
                summoner_data = summoner_cache[cache_key]
            else:
                # Get summoner by RIOT ID (name#tag format)
                try:
                    # Try to get account info
                    if "#" in summoner_name:
                        game_name, tag_line = summoner_name.split("#")
                        account = get_account_by_riot_id(routing_region, game_name, tag_line)
                        puuid = account['puuid']
                        summoner = self.lol_watcher.summoner.by_puuid(platform, puuid)
                    else:
                        # Fallback to old summoner name lookup
                        summoner = self.lol_watcher.summoner.by_name(platform, summoner_name)
                        puuid = summoner['puuid']
                        account = None
                except Exception as e:
                    print(f"ERROR finding summoner: {e}")
                    print(f"Summoner name: {summoner_name}, Region: {region}, Platform: {platform}, Routing: {routing_region}")
                    traceback.print_exc()
                    await interaction.followup.send(embed=create_error_embed(
                        "Summoner Not Found",
                        f"Could not find summoner `{summoner_name}` in region `{region.upper()}`\n\nTry using the format: `name#tag`\n\n**Debug:** {str(e)}"
                    ))
                    return

                # Get ranked stats
                try:
                    ranked_stats = self.lol_watcher.league.by_summoner(platform, summoner['id'])
                except:
                    ranked_stats = []

                # Get mastery data
                try:
                    champion_masteries = self.lol_watcher.champion_mastery.by_puuid(platform, puuid)
                    top_masteries = champion_masteries[:3] if len(champion_masteries) >= 3 else champion_masteries
                except Exception as mastery_error:
                    print(f"Mastery fetch error: {mastery_error}")
                    traceback.print_exc()
                    top_masteries = []

                summoner_data = {
                    'summoner': summoner,
                    'account': account,
                    'ranked_stats': ranked_stats,
                    'top_masteries': top_masteries
                }
                summoner_cache[cache_key] = summoner_data

            summoner = summoner_data['summoner']
            account = summoner_data['account']
            ranked_stats = summoner_data['ranked_stats']
            top_masteries = summoner_data['top_masteries']

            # Create embed
            if account:
                display_name = f"{account['gameName']}#{account['tagLine']}"
            else:
                display_name = summoner['name']

            embed = discord.Embed(
                title=f"📊 {display_name}",
                description=f"**Level:** {summoner['summonerLevel']} | **Region:** {region.upper()}",
                color=discord.Color.blue()
            )

            embed.set_thumbnail(url=get_profile_icon_url(summoner['profileIconId']))

            # Add ranked stats
            if ranked_stats:
                for queue in ranked_stats:
                    if queue['queueType'] == 'RANKED_SOLO_5x5':
                        queue_name = "Ranked Solo/Duo"
                    elif queue['queueType'] == 'RANKED_FLEX_SR':
                        queue_name = "Ranked Flex"
                    else:
                        queue_name = queue['queueType']

                    tier = queue['tier']
                    rank = queue['rank']
                    lp = queue['leaguePoints']
                    wins = queue['wins']
                    losses = queue['losses']
                    winrate = format_winrate(wins, losses)

                    emoji = get_rank_emoji(tier, rank)
                    rank_info = f"{emoji} **{tier} {rank}** - {lp} LP\n"
                    rank_info += f"**W/L:** {wins}W {losses}L ({winrate})\n"

                    if 'hotStreak' in queue and queue['hotStreak']:
                        rank_info += "🔥 **HOT STREAK!**\n"

                    embed.add_field(name=queue_name, value=rank_info, inline=True)

                # Set color based on highest rank
                if ranked_stats:
                    highest_tier = ranked_stats[0]['tier']
                    embed.color = get_rank_color(highest_tier)
            else:
                embed.add_field(name="Ranked Status", value="Unranked", inline=False)

            # Add top mastery champions
            if top_masteries:
                mastery_text = ""
                for i, mastery in enumerate(top_masteries, 1):
                    # Try to get champion name from mastery
                    try:
                        version = self.lol_watcher.data_dragon.versions_for_region(platform)['n']['champion']
                        champions = self.lol_watcher.data_dragon.champions(version)
                        champ_id = str(mastery['championId'])
                        champ_name = "Unknown"
                        for key, data in champions['data'].items():
                            if data['key'] == champ_id:
                                champ_name = data['name']
                                break
                    except:
                        champ_name = f"Champion {mastery['championId']}"

                    points = mastery['championPoints']
                    level = mastery['championLevel']
                    mastery_text += f"{i}. **{champ_name}** - Level {level} ({points:,} pts)\n"

                embed.add_field(name="🏆 Top Champions", value=mastery_text, inline=False)

            embed.set_footer(text=f"Data from Riot Games API")
            embed.timestamp = discord.utils.utcnow()

            await interaction.followup.send(embed=embed)

        except Exception as e:
            print(f"Error in player command: {e}")
            traceback.print_exc()
            await interaction.followup.send(embed=create_error_embed(
                "Error",
                f"An error occurred while fetching player data: {str(e)}"
            ))

async def setup(bot):
    await bot.add_cog(Player(bot))
