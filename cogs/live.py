import discord
from discord import app_commands
from discord.ext import commands
from riotwatcher import LolWatcher
from config import RIOT_API_KEY, REGIONS, REGION_ROUTING
from utils import get_account_by_riot_id,  get_rank_emoji, create_error_embed, format_winrate
import traceback

class Live(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.lol_watcher = LolWatcher(RIOT_API_KEY)

    @app_commands.command(name="live", description="Check if a player is in a live game and view team details")
    @app_commands.describe(
        summoner_name="The summoner name to look up",
        region="The region (na, euw, kr, etc.)"
    )
    async def live(self, interaction: discord.Interaction, summoner_name: str, region: str = "na"):
        await interaction.response.defer()

        try:
            region_key = region.lower()
            if region_key not in REGIONS:
                await interaction.followup.send(embed=create_error_embed(
                    "Invalid Region",
                    f"Please use one of: {', '.join(REGIONS.keys())}"
                ))
                return

            platform = REGIONS[region_key]
            routing_region = REGION_ROUTING.get(platform, 'americas')

            # Get summoner
            try:
                if "#" in summoner_name:
                    game_name, tag_line = summoner_name.split("#")
                    account = get_account_by_riot_id(routing_region, game_name, tag_line)
                    puuid = account['puuid']
                    summoner = self.lol_watcher.summoner.by_puuid(platform, puuid)
                    display_name = f"{account['gameName']}#{account['tagLine']}"
                else:
                    summoner = self.lol_watcher.summoner.by_name(platform, summoner_name)
                    puuid = summoner['puuid']
                    display_name = summoner['name']
            except:
                await interaction.followup.send(embed=create_error_embed(
                    "Summoner Not Found",
                    f"Could not find summoner `{summoner_name}`"
                ))
                return

            # Get active game
            try:
                spectator_data = self.lol_watcher.spectator.by_summoner(platform, summoner['id'])
            except Exception as e:
                if "404" in str(e) or "Data not found" in str(e):
                    embed = discord.Embed(
                        title="❌ Not In Game",
                        description=f"**{display_name}** is not currently in a live game.",
                        color=discord.Color.orange()
                    )
                    await interaction.followup.send(embed=embed)
                    return
                else:
                    raise e

            # Extract game info
            game_mode = spectator_data.get('gameMode', 'Unknown')
            game_type = spectator_data.get('gameType', 'Unknown')
            map_id = spectator_data.get('mapId', 0)
            game_length = spectator_data.get('gameLength', 0)
            game_length_min = game_length // 60

            # Get map name
            map_names = {
                11: "Summoner's Rift",
                12: "Howling Abyss (ARAM)",
                21: "Nexus Blitz",
                30: "Arena"
            }
            map_name = map_names.get(map_id, f"Map {map_id}")

            # Create embed
            embed = discord.Embed(
                title="🎮 Live Game",
                description=f"**{display_name}** is currently in game!\n**Mode:** {game_mode}\n**Map:** {map_name}\n**Duration:** {game_length_min} minutes",
                color=discord.Color.green()
            )

            # Process teams
            blue_team = []
            red_team = []

            for participant in spectator_data['participants']:
                team_id = participant['teamId']
                champ_id = participant['championId']
                summoner_id = participant['summonerId']
                participant_name = participant.get('riotId', participant.get('summonerName', 'Unknown'))

                # Get champion name
                try:
                    version = self.lol_watcher.data_dragon.versions_for_region(platform)['n']['champion']
                    champions = self.lol_watcher.data_dragon.champions(version)
                    champ_name = "Unknown"
                    for key, data in champions['data'].items():
                        if int(data['key']) == champ_id:
                            champ_name = data['name']
                            break
                except:
                    champ_name = f"Champion {champ_id}"

                # Get rank (if available)
                try:
                    ranked_stats = self.lol_watcher.league.by_summoner(platform, summoner_id)
                    rank_text = "Unranked"
                    for queue in ranked_stats:
                        if queue['queueType'] == 'RANKED_SOLO_5x5':
                            tier = queue['tier']
                            rank = queue['rank']
                            wins = queue['wins']
                            losses = queue['losses']
                            winrate = format_winrate(wins, losses)
                            emoji = get_rank_emoji(tier, rank)
                            rank_text = f"{emoji} {tier} {rank} ({winrate})"
                            break
                except:
                    rank_text = "Unknown"

                player_info = f"**{champ_name}** - {participant_name}\n{rank_text}"

                if team_id == 100:
                    blue_team.append(player_info)
                else:
                    red_team.append(player_info)

            # Add teams to embed
            if blue_team:
                embed.add_field(
                    name="🔵 Blue Team",
                    value="\n\n".join(blue_team),
                    inline=True
                )

            if red_team:
                embed.add_field(
                    name="🔴 Red Team",
                    value="\n\n".join(red_team),
                    inline=True
                )

            embed.set_footer(text="Live game data from Riot Games API")
            embed.timestamp = discord.utils.utcnow()

            await interaction.followup.send(embed=embed)

        except Exception as e:
            print(f"Error in live command: {e}")
            traceback.print_exc()
            await interaction.followup.send(embed=create_error_embed(
                "Error",
                f"An error occurred while fetching live game data: {str(e)}"
            ))

async def setup(bot):
    await bot.add_cog(Live(bot))
