import discord
from discord import app_commands
from discord.ext import commands
from riotwatcher import LolWatcher
from config import RIOT_API_KEY, REGIONS, REGION_ROUTING
from utils import get_account_by_riot_id,  create_error_embed, get_champion_icon_url, shorten_number
import traceback
import random

class Champions(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.lol_watcher = LolWatcher(RIOT_API_KEY)

    @app_commands.command(name="mastery", description="View champion mastery for a player")
    @app_commands.describe(
        summoner_name="The summoner name to look up",
        region="The region (na, euw, kr, etc.)",
        count="Number of champions to show (1-10)"
    )
    async def mastery(self, interaction: discord.Interaction, summoner_name: str, region: str = "na", count: int = 10):
        await interaction.response.defer()

        try:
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
                    f"Could not find summoner `{summoner_name}`"
                ))
                return

            # Get masteries
            try:
                masteries = self.lol_watcher.champion_mastery.by_puuid(platform, puuid)
            except Exception as e:
                print(f"Mastery API error: {e}")
                traceback.print_exc()
                await interaction.followup.send(embed=create_error_embed(
                    "Error",
                    f"Could not fetch mastery data.\n\n**Debug:** {str(e)}"
                ))
                return

            if not masteries:
                await interaction.followup.send(embed=create_error_embed(
                    "No Mastery",
                    "This player has no champion mastery."
                ))
                return

            # Get champion data
            try:
                version = self.lol_watcher.data_dragon.versions_for_region(platform)['n']['champion']
                champions_data = self.lol_watcher.data_dragon.champions(version)
            except:
                champions_data = None

            # Create embed
            embed = discord.Embed(
                title=f"🏆 Champion Mastery - {display_name}",
                description=f"Top {min(count, len(masteries))} champions",
                color=discord.Color.gold()
            )

            total_mastery = sum(m['championPoints'] for m in masteries)
            embed.add_field(
                name="Total Mastery Points",
                value=f"{total_mastery:,}",
                inline=False
            )

            # Display top masteries
            mastery_text = ""
            for i, mastery in enumerate(masteries[:count], 1):
                champ_id = str(mastery['championId'])
                level = mastery['championLevel']
                points = mastery['championPoints']

                # Get champion name
                champ_name = f"Champion {champ_id}"
                if champions_data:
                    for key, data in champions_data['data'].items():
                        if data['key'] == champ_id:
                            champ_name = data['name']
                            break

                # Level badges
                if level == 7:
                    level_badge = "💎"
                elif level >= 5:
                    level_badge = "⭐"
                else:
                    level_badge = "🔰"

                mastery_text += f"{i}. {level_badge} **{champ_name}** (M{level})\n"
                mastery_text += f"   {shorten_number(points)} points\n"

                # Tokens needed for next level
                if level < 7 and 'tokensEarned' in mastery:
                    tokens = mastery.get('tokensEarned', 0)
                    mastery_text += f"   🎖️ Tokens: {tokens}\n"

            embed.add_field(
                name="Champions",
                value=mastery_text,
                inline=False
            )

            embed.set_footer(text="Data from Riot Games API")
            embed.timestamp = discord.utils.utcnow()

            await interaction.followup.send(embed=embed)

        except Exception as e:
            print(f"Error in mastery command: {e}")
            traceback.print_exc()
            await interaction.followup.send(embed=create_error_embed(
                "Error",
                f"An error occurred: {str(e)}"
            ))

    @app_commands.command(name="rotation", description="View the current free champion rotation")
    @app_commands.describe(region="The region (na, euw, kr, etc.)")
    async def rotation(self, interaction: discord.Interaction, region: str = "na"):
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

            # Get rotation
            try:
                rotation_data = self.lol_watcher.champion.rotations(platform)
            except:
                await interaction.followup.send(embed=create_error_embed(
                    "Error",
                    "Could not fetch champion rotation data."
                ))
                return

            # Get champion data
            try:
                version = self.lol_watcher.data_dragon.versions_for_region(platform)['n']['champion']
                champions_data = self.lol_watcher.data_dragon.champions(version)
            except:
                champions_data = None

            # Get champion names
            free_champions = rotation_data['freeChampionIds']
            newbie_champions = rotation_data['freeChampionIdsForNewPlayers']

            def get_champ_name(champ_id):
                if champions_data:
                    for key, data in champions_data['data'].items():
                        if int(data['key']) == champ_id:
                            return data['name']
                return f"Champion {champ_id}"

            # Create embed
            embed = discord.Embed(
                title="🔄 Free Champion Rotation",
                description=f"Current free champions in {region.upper()}",
                color=discord.Color.blue()
            )

            # Free champions
            free_names = [get_champ_name(cid) for cid in free_champions]
            free_text = ", ".join(free_names)

            embed.add_field(
                name=f"Free Champions ({len(free_champions)})",
                value=free_text,
                inline=False
            )

            # New player rotation
            if newbie_champions:
                newbie_names = [get_champ_name(cid) for cid in newbie_champions]
                newbie_text = ", ".join(newbie_names)

                embed.add_field(
                    name=f"New Player Rotation ({len(newbie_champions)})",
                    value=newbie_text,
                    inline=False
                )

            embed.set_footer(text="Data from Riot Games API")
            embed.timestamp = discord.utils.utcnow()

            await interaction.followup.send(embed=embed)

        except Exception as e:
            print(f"Error in rotation command: {e}")
            traceback.print_exc()
            await interaction.followup.send(embed=create_error_embed(
                "Error",
                f"An error occurred: {str(e)}"
            ))

    @app_commands.command(name="randomchamp", description="Get a random champion suggestion")
    @app_commands.describe(role="Filter by role (top, jungle, mid, adc, support)")
    async def randomchamp(self, interaction: discord.Interaction, role: str = None):
        await interaction.response.defer()

        try:
            # Get latest champion data
            version = self.lol_watcher.data_dragon.versions_for_region('na1')['n']['champion']
            champions_data = self.lol_watcher.data_dragon.champions(version)

            all_champions = list(champions_data['data'].values())

            # Filter by role if specified
            if role:
                role_mapping = {
                    'top': ['Fighter', 'Tank'],
                    'jungle': ['Fighter', 'Assassin', 'Tank'],
                    'mid': ['Mage', 'Assassin'],
                    'adc': ['Marksman'],
                    'support': ['Support', 'Mage', 'Tank']
                }

                role_key = role.lower()
                if role_key in role_mapping:
                    target_tags = role_mapping[role_key]
                    filtered_champions = [
                        c for c in all_champions
                        if any(tag in c.get('tags', []) for tag in target_tags)
                    ]
                    if filtered_champions:
                        all_champions = filtered_champions

            # Pick random champion
            champion = random.choice(all_champions)

            embed = discord.Embed(
                title=f"🎲 Random Champion{f' ({role.upper()})' if role else ''}",
                description=f"**{champion['name']}**\n*{champion['title']}*",
                color=discord.Color.purple()
            )

            embed.add_field(name="Role", value=", ".join(champion.get('tags', ['Unknown'])), inline=True)
            embed.add_field(name="Difficulty", value=f"{champion['info']['difficulty']}/10", inline=True)

            embed.set_thumbnail(url=get_champion_icon_url(champion['id']))

            embed.add_field(
                name="Info",
                value=champion.get('blurb', 'No description available.'),
                inline=False
            )

            await interaction.followup.send(embed=embed)

        except Exception as e:
            print(f"Error in randomchamp command: {e}")
            traceback.print_exc()
            await interaction.followup.send(embed=create_error_embed(
                "Error",
                f"An error occurred: {str(e)}"
            ))

async def setup(bot):
    await bot.add_cog(Champions(bot))
