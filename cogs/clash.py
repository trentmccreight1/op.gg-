import discord
from discord import app_commands
from discord.ext import commands
from riotwatcher import LolWatcher
from config import RIOT_API_KEY, REGIONS, REGION_ROUTING
from utils import get_account_by_riot_id,  create_error_embed, get_rank_emoji, format_winrate
import traceback
from datetime import datetime

class Clash(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.lol_watcher = LolWatcher(RIOT_API_KEY)

    @app_commands.command(name="clash", description="Get Clash tournament information and player's team")
    @app_commands.describe(
        summoner_name="The summoner name to look up (optional)",
        region="The region (na, euw, kr, etc.)"
    )
    async def clash(self, interaction: discord.Interaction, summoner_name: str = None, region: str = "na"):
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

            # Get clash tournaments
            try:
                tournaments = self.lol_watcher.clash.tournaments(platform)
            except Exception as e:
                tournaments = []

            embed = discord.Embed(
                title="⚔️ Clash Tournaments",
                description=f"Clash information for {region.upper()}",
                color=discord.Color.purple()
            )

            # Display tournament info
            if tournaments:
                for tournament in tournaments[:3]:  # Show up to 3 tournaments
                    tourney_id = tournament['id']
                    name_key = tournament.get('nameKey', 'Unknown Tournament')
                    name_secondary = tournament.get('nameKeySecondary', '')

                    # Get schedule
                    schedule = tournament.get('schedule', [])
                    if schedule:
                        next_phase = schedule[0]
                        start_time = next_phase['registrationTime']
                        start_date = datetime.fromtimestamp(start_time / 1000)

                        tourney_info = f"**ID:** {tourney_id}\n"
                        tourney_info += f"**Registration Opens:** {start_date.strftime('%Y-%m-%d %H:%M')}\n"
                        tourney_info += f"**Phases:** {len(schedule)}\n"

                        embed.add_field(
                            name=f"🏆 {name_key} {name_secondary}",
                            value=tourney_info,
                            inline=False
                        )
            else:
                embed.add_field(
                    name="No Active Tournaments",
                    value="There are currently no Clash tournaments scheduled.",
                    inline=False
                )

            # If summoner name provided, show their team
            if summoner_name:
                try:
                    # Get summoner
                    if "#" in summoner_name:
                        game_name, tag_line = summoner_name.split("#")
                        account = get_account_by_riot_id(routing_region, game_name, tag_line)
                        puuid = account['puuid']
                        summoner = self.lol_watcher.summoner.by_puuid(platform, puuid)
                        display_name = f"{account['gameName']}#{account['tagLine']}"
                    else:
                        summoner = self.lol_watcher.summoner.by_name(platform, summoner_name)
                        display_name = summoner['name']

                    # Get player's clash team
                    try:
                        player_clash = self.lol_watcher.clash.by_summoner(platform, summoner['id'])

                        if player_clash:
                            team_id = player_clash[0]['teamId']
                            team_data = self.lol_watcher.clash.team_by_id(platform, team_id)

                            team_name = team_data.get('name', 'Unknown Team')
                            tier = team_data.get('tier', 'Unknown')
                            abbreviation = team_data.get('abbreviation', 'N/A')

                            team_info = f"**Team:** {team_name} [{abbreviation}]\n"
                            team_info += f"**Tier:** {tier}\n"
                            team_info += f"**Captain:** {team_data.get('captain', 'Unknown')}\n"

                            # Team members
                            players = team_data.get('players', [])
                            if players:
                                team_info += f"**Members:** {len(players)}/5\n"

                            embed.add_field(
                                name=f"👥 {display_name}'s Team",
                                value=team_info,
                                inline=False
                            )
                    except:
                        embed.add_field(
                            name=f"{display_name}'s Clash Status",
                            value="Not currently in a Clash team",
                            inline=False
                        )

                except Exception as e:
                    print(f"Error fetching player clash data: {e}")

            embed.set_footer(text="Data from Riot Games API")
            embed.timestamp = discord.utils.utcnow()

            await interaction.followup.send(embed=embed)

        except Exception as e:
            print(f"Error in clash command: {e}")
            traceback.print_exc()
            await interaction.followup.send(embed=create_error_embed(
                "Error",
                f"An error occurred: {str(e)}"
            ))

    @app_commands.command(name="teamcomp", description="Analyze a team composition")
    @app_commands.describe(
        champions="List of champions separated by commas (e.g., 'Darius, Lee Sin, Ahri, Jinx, Thresh')"
    )
    async def teamcomp(self, interaction: discord.Interaction, champions: str):
        await interaction.response.defer()

        try:
            # Parse champion list
            champ_list = [c.strip() for c in champions.split(',')]

            if len(champ_list) != 5:
                await interaction.followup.send(embed=create_error_embed(
                    "Invalid Team",
                    "Please provide exactly 5 champions separated by commas."
                ))
                return

            # Get champion data
            version = self.lol_watcher.data_dragon.versions_for_region('na1')['n']['champion']
            champions_data = self.lol_watcher.data_dragon.champions(version)

            # Find each champion
            found_champions = []
            for champ_name in champ_list:
                champ_found = None
                for key, data in champions_data['data'].items():
                    if data['name'].lower() == champ_name.lower() or key.lower() == champ_name.lower():
                        champ_found = data
                        break

                if champ_found:
                    found_champions.append(champ_found)
                else:
                    await interaction.followup.send(embed=create_error_embed(
                        "Champion Not Found",
                        f"Could not find champion: `{champ_name}`"
                    ))
                    return

            # Analyze team composition
            embed = discord.Embed(
                title="📊 Team Composition Analysis",
                description=" • ".join([c['name'] for c in found_champions]),
                color=discord.Color.blue()
            )

            # Count roles and damage types
            roles = {'Tank': 0, 'Fighter': 0, 'Mage': 0, 'Assassin': 0, 'Support': 0, 'Marksman': 0}
            damage_types = {'AD': 0, 'AP': 0, 'Mixed': 0}

            for champ in found_champions:
                tags = champ.get('tags', [])
                for tag in tags:
                    if tag in roles:
                        roles[tag] += 1

                # Simplified damage type detection
                if 'Mage' in tags or 'Support' in tags:
                    damage_types['AP'] += 1
                elif 'Marksman' in tags or 'Assassin' in tags:
                    damage_types['AD'] += 1
                else:
                    damage_types['Mixed'] += 1

            # Display role breakdown
            role_text = "\n".join([f"{role}: {count}" for role, count in roles.items() if count > 0])
            embed.add_field(name="Role Breakdown", value=role_text or "Unknown", inline=True)

            # Display damage breakdown
            damage_text = "\n".join([f"{dtype}: {count}" for dtype, count in damage_types.items() if count > 0])
            embed.add_field(name="Damage Type", value=damage_text, inline=True)

            # Team strengths and weaknesses
            strengths = []
            weaknesses = []

            # Check for tank
            if roles['Tank'] >= 2:
                strengths.append("✅ Strong frontline")
            elif roles['Tank'] == 0:
                weaknesses.append("❌ No tank - vulnerable to engage")

            # Check for damage balance
            if damage_types['AP'] >= 3:
                weaknesses.append("❌ Heavy AP - enemies can build MR")
            elif damage_types['AD'] >= 3:
                weaknesses.append("❌ Heavy AD - enemies can build Armor")
            else:
                strengths.append("✅ Balanced damage types")

            # Check for support
            if roles['Support'] >= 1:
                strengths.append("✅ Has support utility")

            # Check for marksman
            if roles['Marksman'] >= 1:
                strengths.append("✅ Has ADC for sustained damage")
            else:
                weaknesses.append("❌ No marksman - late game weakness")

            # Display analysis
            if strengths:
                embed.add_field(
                    name="💪 Strengths",
                    value="\n".join(strengths),
                    inline=False
                )

            if weaknesses:
                embed.add_field(
                    name="⚠️ Weaknesses",
                    value="\n".join(weaknesses),
                    inline=False
                )

            # Suggested bans
            embed.add_field(
                name="🚫 Suggested Strategy",
                value="• Ban strong engage champions if you lack tanks\n• Ban scaling champions if you want early game\n• Consider enemy team comp in draft",
                inline=False
            )

            embed.set_footer(text="Team comp analysis is a general guide")
            embed.timestamp = discord.utils.utcnow()

            await interaction.followup.send(embed=embed)

        except Exception as e:
            print(f"Error in teamcomp command: {e}")
            traceback.print_exc()
            await interaction.followup.send(embed=create_error_embed(
                "Error",
                f"An error occurred: {str(e)}"
            ))

async def setup(bot):
    await bot.add_cog(Clash(bot))
