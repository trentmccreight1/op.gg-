import discord
from discord import app_commands
from discord.ext import commands
from riotwatcher import LolWatcher
from config import RIOT_API_KEY, REGIONS, REGION_ROUTING
from utils import format_kda, format_duration, format_time_ago, create_error_embed, get_champion_icon_url, get_account_by_riot_id
import traceback

class Matches(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.lol_watcher = LolWatcher(RIOT_API_KEY)

    @app_commands.command(name="matches", description="View recent match history for a player")
    @app_commands.describe(
        summoner_name="The summoner name to look up",
        region="The region (na, euw, kr, etc.)",
        count="Number of matches to show (1-10)"
    )
    async def matches(self, interaction: discord.Interaction, summoner_name: str, region: str = "na", count: int = 5):
        await interaction.response.defer()

        try:
            # Validate inputs
            if count < 1 or count > 10:
                await interaction.followup.send(embed=create_error_embed(
                    "Invalid Count",
                    "Please specify a count between 1 and 10"
                ))
                return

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
                    f"Could not find summoner `{summoner_name}` in region `{region.upper()}`"
                ))
                return

            # Get match history
            try:
                match_ids = self.lol_watcher.match.matchlist_by_puuid(routing_region, puuid, count=count)
            except Exception as e:
                await interaction.followup.send(embed=create_error_embed(
                    "No Matches Found",
                    f"Could not find recent matches for this player."
                ))
                return

            if not match_ids:
                await interaction.followup.send(embed=create_error_embed(
                    "No Matches",
                    "This player has no recent matches."
                ))
                return

            # Create main embed
            main_embed = discord.Embed(
                title=f"📜 Match History - {display_name}",
                description=f"Last {len(match_ids)} matches in {region.upper()}",
                color=discord.Color.blue()
            )

            # Process each match
            for idx, match_id in enumerate(match_ids[:count], 1):
                try:
                    match_data = self.lol_watcher.match.by_id(routing_region, match_id)

                    # Find player's participant data
                    participant = None
                    for p in match_data['info']['participants']:
                        if p['puuid'] == puuid:
                            participant = p
                            break

                    if not participant:
                        continue

                    # Extract match details
                    win = participant['win']
                    champion = participant['championName']
                    kills = participant['kills']
                    deaths = participant['deaths']
                    assists = participant['assists']
                    cs = participant['totalMinionsKilled'] + participant['neutralMinionsKilled']
                    duration = match_data['info']['gameDuration']
                    game_mode = match_data['info']['gameMode']
                    timestamp = match_data['info']['gameCreation']

                    # Calculate stats
                    kda_str = format_kda(kills, deaths, assists)
                    duration_str = format_duration(duration)
                    time_ago = format_time_ago(timestamp)
                    cs_per_min = round(cs / (duration / 60), 1)

                    # Build field value
                    result_emoji = "🏆" if win else "💀"
                    color_indicator = "🟢" if win else "🔴"

                    field_value = f"{color_indicator} **{'VICTORY' if win else 'DEFEAT'}** {result_emoji}\n"
                    field_value += f"🗡️ **Champion:** {champion}\n"
                    field_value += f"⚔️ **KDA:** {kda_str}\n"
                    field_value += f"👾 **CS:** {cs} ({cs_per_min}/min)\n"
                    field_value += f"⏱️ **Duration:** {duration_str}\n"
                    field_value += f"🕐 **Played:** {time_ago}\n"

                    # Damage and vision
                    damage = participant['totalDamageDealtToChampions']
                    vision_score = participant['visionScore']
                    field_value += f"💥 **Damage:** {damage:,}\n"
                    field_value += f"👁️ **Vision:** {vision_score}\n"

                    # Add multikills
                    if participant['pentaKills'] > 0:
                        field_value += f"⭐ **PENTA KILL!** x{participant['pentaKills']}\n"
                    elif participant['quadraKills'] > 0:
                        field_value += f"✨ **QUADRA KILL!** x{participant['quadraKills']}\n"
                    elif participant['tripleKills'] > 0:
                        field_value += f"💫 **Triple Kill!** x{participant['tripleKills']}\n"

                    main_embed.add_field(
                        name=f"Match {idx} - {game_mode}",
                        value=field_value,
                        inline=True
                    )

                except Exception as e:
                    print(f"Error processing match {match_id}: {e}")
                    continue

            main_embed.set_footer(text="Data from Riot Games API")
            main_embed.timestamp = discord.utils.utcnow()

            await interaction.followup.send(embed=main_embed)

        except Exception as e:
            print(f"Error in matches command: {e}")
            traceback.print_exc()
            await interaction.followup.send(embed=create_error_embed(
                "Error",
                f"An error occurred while fetching match data: {str(e)}"
            ))

    @app_commands.command(name="lastmatch", description="Detailed view of the most recent match")
    @app_commands.describe(
        summoner_name="The summoner name to look up",
        region="The region (na, euw, kr, etc.)"
    )
    async def lastmatch(self, interaction: discord.Interaction, summoner_name: str, region: str = "na"):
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
                    display_name = f"{account['gameName']}#{account['tagLine']}"
                else:
                    summoner = self.lol_watcher.summoner.by_name(platform, summoner_name)
                    puuid = summoner['puuid']
                    display_name = summoner_name
            except:
                await interaction.followup.send(embed=create_error_embed(
                    "Summoner Not Found",
                    f"Could not find summoner `{summoner_name}`"
                ))
                return

            # Get last match
            match_ids = self.lol_watcher.match.matchlist_by_puuid(routing_region, puuid, count=1)

            if not match_ids:
                await interaction.followup.send(embed=create_error_embed(
                    "No Matches",
                    "No recent matches found."
                ))
                return

            match_data = self.lol_watcher.match.by_id(routing_region, match_ids[0])

            # Find player
            participant = None
            for p in match_data['info']['participants']:
                if p['puuid'] == puuid:
                    participant = p
                    break

            if not participant:
                await interaction.followup.send(embed=create_error_embed(
                    "Error",
                    "Could not find player data in match."
                ))
                return

            # Create detailed embed
            win = participant['win']
            embed = discord.Embed(
                title=f"{'🏆 VICTORY' if win else '💀 DEFEAT'} - {display_name}",
                description=f"**{participant['championName']}** | {match_data['info']['gameMode']}",
                color=discord.Color.green() if win else discord.Color.red()
            )

            # Stats
            kda = format_kda(participant['kills'], participant['deaths'], participant['assists'])
            duration = format_duration(match_data['info']['gameDuration'])
            cs = participant['totalMinionsKilled'] + participant['neutralMinionsKilled']

            embed.add_field(name="KDA", value=kda, inline=True)
            embed.add_field(name="CS", value=f"{cs}", inline=True)
            embed.add_field(name="Duration", value=duration, inline=True)

            # Damage stats
            embed.add_field(name="Damage to Champions", value=f"{participant['totalDamageDealtToChampions']:,}", inline=True)
            embed.add_field(name="Gold Earned", value=f"{participant['goldEarned']:,}", inline=True)
            embed.add_field(name="Vision Score", value=f"{participant['visionScore']}", inline=True)

            # Items
            items = [participant.get(f'item{i}', 0) for i in range(7)]
            items_str = " ".join([f"`{item}`" if item else "❌" for item in items if item != 0])
            if items_str:
                embed.add_field(name="Items", value=items_str or "None", inline=False)

            # Team analysis
            blue_team = [p for p in match_data['info']['participants'] if p['teamId'] == 100]
            red_team = [p for p in match_data['info']['participants'] if p['teamId'] == 200]

            blue_kills = sum(p['kills'] for p in blue_team)
            red_kills = sum(p['kills'] for p in red_team)

            embed.add_field(
                name="Final Score",
                value=f"🔵 Blue: {blue_kills} | 🔴 Red: {red_kills}",
                inline=False
            )

            embed.set_footer(text=f"Match ID: {match_ids[0]}")
            embed.timestamp = discord.utils.utcnow()

            await interaction.followup.send(embed=embed)

        except Exception as e:
            print(f"Error in lastmatch command: {e}")
            traceback.print_exc()
            await interaction.followup.send(embed=create_error_embed(
                "Error",
                f"An error occurred: {str(e)}"
            ))

async def setup(bot):
    await bot.add_cog(Matches(bot))
