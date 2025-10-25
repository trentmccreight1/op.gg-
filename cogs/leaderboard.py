import discord
from discord import app_commands
from discord.ext import commands
from riotwatcher import LolWatcher
from config import RIOT_API_KEY, REGIONS
from utils import get_account_by_riot_id,  get_rank_emoji, create_error_embed, format_winrate
import traceback
import json
import os

class Leaderboard(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.lol_watcher = LolWatcher(RIOT_API_KEY)
        self.leaderboard_file = "leaderboard_data.json"
        self.load_leaderboard()

    def load_leaderboard(self):
        """Load leaderboard data from file"""
        if os.path.exists(self.leaderboard_file):
            try:
                with open(self.leaderboard_file, 'r') as f:
                    self.leaderboard_data = json.load(f)
            except:
                self.leaderboard_data = {}
        else:
            self.leaderboard_data = {}

    def save_leaderboard(self):
        """Save leaderboard data to file"""
        with open(self.leaderboard_file, 'w') as f:
            json.dump(self.leaderboard_data, f, indent=2)

    @app_commands.command(name="serverboard", description="View the server leaderboard")
    @app_commands.describe(region="The region (na, euw, kr, etc.)")
    async def serverboard(self, interaction: discord.Interaction, region: str = "na"):
        await interaction.response.defer()

        try:
            guild_id = str(interaction.guild_id)
            region_key = region.lower()

            if guild_id not in self.leaderboard_data:
                await interaction.followup.send(embed=create_error_embed(
                    "No Data",
                    "No players registered on this server! Use `/register` to add yourself."
                ))
                return

            players = self.leaderboard_data[guild_id].get('players', [])

            if not players:
                await interaction.followup.send(embed=create_error_embed(
                    "No Players",
                    "No players registered! Use `/register` to add yourself."
                ))
                return

            # Sort by LP (simplified - we'll store LP when registering)
            sorted_players = sorted(players, key=lambda x: x.get('lp', 0), reverse=True)

            embed = discord.Embed(
                title=f"🏆 Server Leaderboard - {interaction.guild.name}",
                description=f"Top players in this server",
                color=discord.Color.gold()
            )

            leaderboard_text = ""
            for i, player in enumerate(sorted_players[:10], 1):
                medal = "🥇" if i == 1 else "🥈" if i == 2 else "🥉" if i == 3 else f"{i}."

                summoner_name = player.get('summoner_name', 'Unknown')
                tier = player.get('tier', 'UNRANKED')
                rank = player.get('rank', '')
                lp = player.get('lp', 0)
                emoji = get_rank_emoji(tier, rank)

                if tier != 'UNRANKED':
                    rank_display = f"{emoji} {tier} {rank} - {lp} LP"
                else:
                    rank_display = "Unranked"

                leaderboard_text += f"{medal} **{summoner_name}**\n{rank_display}\n\n"

            embed.add_field(name="Rankings", value=leaderboard_text or "No data", inline=False)

            embed.set_footer(text=f"Use /register to join the leaderboard!")
            embed.timestamp = discord.utils.utcnow()

            await interaction.followup.send(embed=embed)

        except Exception as e:
            print(f"Error in serverboard command: {e}")
            traceback.print_exc()
            await interaction.followup.send(embed=create_error_embed(
                "Error",
                f"An error occurred: {str(e)}"
            ))

    @app_commands.command(name="register", description="Register yourself on the server leaderboard")
    @app_commands.describe(
        summoner_name="Your summoner name",
        region="Your region (na, euw, kr, etc.)"
    )
    async def register(self, interaction: discord.Interaction, summoner_name: str, region: str = "na"):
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

            # Get summoner data
            try:
                if "#" in summoner_name:
                    from config import REGION_ROUTING
                    routing_region = REGION_ROUTING.get(platform, 'americas')
                    game_name, tag_line = summoner_name.split("#")
                    account = get_account_by_riot_id(routing_region, game_name, tag_line)
                    puuid = account['puuid']
                    summoner = self.lol_watcher.summoner.by_puuid(platform, puuid)
                    display_name = f"{account['gameName']}#{account['tagLine']}"
                else:
                    summoner = self.lol_watcher.summoner.by_name(platform, summoner_name)
                    display_name = summoner['name']
            except:
                await interaction.followup.send(embed=create_error_embed(
                    "Summoner Not Found",
                    f"Could not find summoner `{summoner_name}` in region `{region.upper()}`"
                ))
                return

            # Get ranked data
            try:
                ranked_stats = self.lol_watcher.league.by_summoner(platform, summoner['id'])
                tier = "UNRANKED"
                rank = ""
                lp = 0

                for queue in ranked_stats:
                    if queue['queueType'] == 'RANKED_SOLO_5x5':
                        tier = queue['tier']
                        rank = queue['rank']
                        lp = queue['leaguePoints']

                        # Calculate approximate LP for sorting
                        tier_values = {
                            'IRON': 0, 'BRONZE': 400, 'SILVER': 800,
                            'GOLD': 1200, 'PLATINUM': 1600, 'EMERALD': 2000,
                            'DIAMOND': 2400, 'MASTER': 2800, 'GRANDMASTER': 3200,
                            'CHALLENGER': 3600
                        }
                        rank_values = {'IV': 0, 'III': 100, 'II': 200, 'I': 300}

                        total_lp = tier_values.get(tier, 0)
                        if rank in rank_values:
                            total_lp += rank_values[rank]
                        total_lp += lp

                        lp = total_lp
                        break
            except:
                tier = "UNRANKED"
                rank = ""
                lp = 0

            # Store player data
            guild_id = str(interaction.guild_id)
            if guild_id not in self.leaderboard_data:
                self.leaderboard_data[guild_id] = {'players': []}

            # Check if player already registered
            players = self.leaderboard_data[guild_id]['players']
            existing = None
            for p in players:
                if p.get('discord_id') == interaction.user.id:
                    existing = p
                    break

            player_data = {
                'discord_id': interaction.user.id,
                'discord_name': str(interaction.user),
                'summoner_name': display_name,
                'region': region_key,
                'tier': tier,
                'rank': rank,
                'lp': lp
            }

            if existing:
                players.remove(existing)
                players.append(player_data)
                action = "updated"
            else:
                players.append(player_data)
                action = "registered"

            self.save_leaderboard()

            # Create success embed
            embed = discord.Embed(
                title="✅ Registration Successful!",
                description=f"You've been {action} on the server leaderboard!",
                color=discord.Color.green()
            )

            emoji = get_rank_emoji(tier, rank)
            if tier != "UNRANKED":
                rank_display = f"{emoji} {tier} {rank} - {lp % 400} LP"
            else:
                rank_display = "Unranked"

            embed.add_field(name="Summoner", value=display_name, inline=True)
            embed.add_field(name="Region", value=region.upper(), inline=True)
            embed.add_field(name="Rank", value=rank_display, inline=True)

            embed.set_footer(text="Use /serverboard to view the full leaderboard!")

            await interaction.followup.send(embed=embed)

        except Exception as e:
            print(f"Error in register command: {e}")
            traceback.print_exc()
            await interaction.followup.send(embed=create_error_embed(
                "Error",
                f"An error occurred: {str(e)}"
            ))

    @app_commands.command(name="compare", description="Compare two players")
    @app_commands.describe(
        player1="First player summoner name",
        player2="Second player summoner name",
        region="The region (na, euw, kr, etc.)"
    )
    async def compare(self, interaction: discord.Interaction, player1: str, player2: str, region: str = "na"):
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
            from config import REGION_ROUTING
            routing_region = REGION_ROUTING.get(platform, 'americas')

            # Get both players' data
            players_data = []

            for summoner_name in [player1, player2]:
                try:
                    if "#" in summoner_name:
                        game_name, tag_line = summoner_name.split("#")
                        account = get_account_by_riot_id(routing_region, game_name, tag_line)
                        puuid = account['puuid']
                        summoner = self.lol_watcher.summoner.by_puuid(platform, puuid)
                        display_name = f"{account['gameName']}#{account['tagLine']}"
                    else:
                        summoner = self.lol_watcher.summoner.by_name(platform, summoner_name)
                        display_name = summoner['name']

                    # Get ranked stats
                    ranked_stats = self.lol_watcher.league.by_summoner(platform, summoner['id'])

                    rank_info = {'tier': 'UNRANKED', 'rank': '', 'lp': 0, 'wins': 0, 'losses': 0}
                    for queue in ranked_stats:
                        if queue['queueType'] == 'RANKED_SOLO_5x5':
                            rank_info = {
                                'tier': queue['tier'],
                                'rank': queue['rank'],
                                'lp': queue['leaguePoints'],
                                'wins': queue['wins'],
                                'losses': queue['losses']
                            }
                            break

                    players_data.append({
                        'name': display_name,
                        'level': summoner['summonerLevel'],
                        **rank_info
                    })

                except:
                    await interaction.followup.send(embed=create_error_embed(
                        "Player Not Found",
                        f"Could not find summoner: `{summoner_name}`"
                    ))
                    return

            # Create comparison embed
            embed = discord.Embed(
                title="⚔️ Player Comparison",
                description=f"{players_data[0]['name']} vs {players_data[1]['name']}",
                color=discord.Color.blue()
            )

            # Compare stats
            for i, player in enumerate(players_data):
                emoji = get_rank_emoji(player['tier'], player['rank'])

                if player['tier'] != 'UNRANKED':
                    rank_display = f"{emoji} {player['tier']} {player['rank']} - {player['lp']} LP"
                    winrate = format_winrate(player['wins'], player['losses'])
                    stats = f"**Rank:** {rank_display}\n**W/L:** {player['wins']}W {player['losses']}L ({winrate})\n**Level:** {player['level']}"
                else:
                    stats = f"**Rank:** Unranked\n**Level:** {player['level']}"

                embed.add_field(
                    name=f"{'🔵' if i == 0 else '🔴'} {player['name']}",
                    value=stats,
                    inline=True
                )

            # Determine winner
            p1_lp = players_data[0]['lp']
            p2_lp = players_data[1]['lp']

            if p1_lp > p2_lp:
                winner = f"🏆 {players_data[0]['name']} has a higher rank!"
            elif p2_lp > p1_lp:
                winner = f"🏆 {players_data[1]['name']} has a higher rank!"
            else:
                winner = "It's a tie! Both players are equally ranked."

            embed.add_field(name="Result", value=winner, inline=False)

            embed.set_footer(text="Data from Riot Games API")
            embed.timestamp = discord.utils.utcnow()

            await interaction.followup.send(embed=embed)

        except Exception as e:
            print(f"Error in compare command: {e}")
            traceback.print_exc()
            await interaction.followup.send(embed=create_error_embed(
                "Error",
                f"An error occurred: {str(e)}"
            ))

async def setup(bot):
    await bot.add_cog(Leaderboard(bot))
