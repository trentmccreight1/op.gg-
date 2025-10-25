import discord
from discord import app_commands
from discord.ext import commands
from riotwatcher import LolWatcher
from config import RIOT_API_KEY, REGIONS, REGION_ROUTING
from utils import create_error_embed, get_item_icon_url, get_account_by_riot_id
import traceback
from collections import Counter, defaultdict
import requests

class Builds(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.lol_watcher = LolWatcher(RIOT_API_KEY)

    def get_item_name(self, item_id, items_data):
        """Get item name from ID"""
        item_id_str = str(item_id)
        if item_id_str in items_data:
            return items_data[item_id_str]['name']
        return f"Item {item_id}"

    @app_commands.command(name="build", description="Get data-driven build recommendations for a champion")
    @app_commands.describe(
        champion="The champion name",
        summoner_name="Optional: Analyze builds from a specific player",
        region="The region (na, euw, kr, etc.)"
    )
    async def build(self, interaction: discord.Interaction, champion: str, summoner_name: str = None, region: str = "na"):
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

            # Get champion data
            try:
                version = self.lol_watcher.data_dragon.versions_for_region(platform)['n']['champion']
                champions_data = self.lol_watcher.data_dragon.champions(version)

                # Find champion
                champ_found = None
                for key, data in champions_data['data'].items():
                    if data['name'].lower() == champion.lower() or key.lower() == champion.lower():
                        champ_found = data
                        break

                if not champ_found:
                    await interaction.followup.send(embed=create_error_embed(
                        "Champion Not Found",
                        f"Could not find champion `{champion}`. Check spelling and try again."
                    ))
                    return

                champ_id = int(champ_found['key'])
                champ_name = champ_found['name']

            except Exception as e:
                await interaction.followup.send(embed=create_error_embed(
                    "Error",
                    f"Could not fetch champion data: {str(e)}"
                ))
                return

            # Get item data
            try:
                items_data = self.lol_watcher.data_dragon.items(version)['data']
            except:
                items_data = {}

            # Get match data to analyze builds
            matches_analyzed = 0
            builds_data = []
            winning_builds = []
            losing_builds = []

            if summoner_name:
                # Analyze specific player's builds
                try:
                    if "#" in summoner_name:
                        game_name, tag_line = summoner_name.split("#")
                        account = get_account_by_riot_id(routing_region, game_name, tag_line)
                        puuid = account['puuid']
                    else:
                        summoner = self.lol_watcher.summoner.by_name(platform, summoner_name)
                        puuid = summoner['puuid']

                    # Get recent matches
                    match_ids = self.lol_watcher.match.matchlist_by_puuid(routing_region, puuid, count=20)

                    for match_id in match_ids[:20]:
                        try:
                            match_data = self.lol_watcher.match.by_id(routing_region, match_id)

                            # Find matches where player played this champion
                            for participant in match_data['info']['participants']:
                                if participant['puuid'] == puuid and participant['championId'] == champ_id:
                                    # Extract build
                                    items = [participant.get(f'item{i}', 0) for i in range(7) if participant.get(f'item{i}', 0) != 0]
                                    win = participant['win']

                                    if items:
                                        builds_data.append({'items': items, 'win': win})
                                        if win:
                                            winning_builds.append(items)
                                        else:
                                            losing_builds.append(items)
                                        matches_analyzed += 1
                                    break
                        except:
                            continue

                except Exception as e:
                    print(f"Error analyzing player builds: {e}")

            # If we don't have enough data, show generic message
            if matches_analyzed < 3:
                embed = discord.Embed(
                    title=f"⚔️ Build Guide - {champ_name}",
                    description=f"{'Not enough match data found for this player.' if summoner_name else 'Use this command with a summoner name to see data-driven builds!'}\n\n**Example:** `/build {champ_name} Faker#KR1 kr`",
                    color=discord.Color.blue()
                )

                # Add champion info
                embed.add_field(
                    name="Champion Info",
                    value=f"**Role:** {', '.join(champ_found.get('tags', ['Unknown']))}\n"
                          f"**Difficulty:** {champ_found['info']['difficulty']}/10",
                    inline=False
                )

                embed.add_field(
                    name="💡 Pro Tip",
                    value="Provide a summoner name to analyze their actual builds from recent games!",
                    inline=False
                )

                embed.set_footer(text="Data-driven builds from real matches")
                await interaction.followup.send(embed=embed)
                return

            # Analyze builds
            all_items = []
            for build in winning_builds:
                all_items.extend(build)

            # Get most common items
            item_counter = Counter(all_items)
            most_common = item_counter.most_common(6)

            # Calculate win rate
            win_rate = (len(winning_builds) / len(builds_data) * 100) if builds_data else 0

            # Create embed
            embed = discord.Embed(
                title=f"⚔️ Build Analysis - {champ_name}",
                description=f"Analyzed **{matches_analyzed} games** {f'by {summoner_name}' if summoner_name else ''}",
                color=discord.Color.green() if win_rate >= 50 else discord.Color.red()
            )

            # Add win rate
            embed.add_field(
                name="📊 Statistics",
                value=f"**Win Rate:** {win_rate:.1f}% ({len(winning_builds)}W {len(losing_builds)}L)\n**Games Analyzed:** {matches_analyzed}",
                inline=False
            )

            # Most common items in winning builds
            if most_common:
                core_items = []
                for item_id, count in most_common:
                    item_name = self.get_item_name(item_id, items_data)
                    win_rate_item = (sum(1 for b in winning_builds if item_id in b) / sum(1 for b in builds_data if item_id in b['items']) * 100)
                    core_items.append(f"**{item_name}** - {count} games ({win_rate_item:.0f}% WR)")

                embed.add_field(
                    name="🏆 Most Built Items (Winning Games)",
                    value="\n".join(core_items),
                    inline=False
                )

            # Most common complete build
            if winning_builds:
                # Find most common full build
                build_counter = Counter()
                for build in winning_builds:
                    build_tuple = tuple(sorted(build))
                    build_counter[build_tuple] += 1

                if build_counter:
                    most_common_build = build_counter.most_common(1)[0][0]
                    build_items = [self.get_item_name(item_id, items_data) for item_id in most_common_build]

                    embed.add_field(
                        name="✨ Most Common Winning Build",
                        value=" → ".join(build_items[:6]),
                        inline=False
                    )

            embed.set_footer(text=f"Builds from recent {region.upper()} matches • Data from Riot API")
            embed.timestamp = discord.utils.utcnow()

            await interaction.followup.send(embed=embed)

        except Exception as e:
            print(f"Error in build command: {e}")
            traceback.print_exc()
            await interaction.followup.send(embed=create_error_embed(
                "Error",
                f"An error occurred: {str(e)}"
            ))

    @app_commands.command(name="items", description="Search for item information")
    @app_commands.describe(item_name="The item name to search for")
    async def items(self, interaction: discord.Interaction, item_name: str):
        await interaction.response.defer()

        try:
            # Get item data
            version = self.lol_watcher.data_dragon.versions_for_region('na1')['n']['item']
            items_data = self.lol_watcher.data_dragon.items(version)['data']

            # Search for item
            matching_items = []
            for item_id, item in items_data.items():
                if item_name.lower() in item['name'].lower():
                    matching_items.append((item_id, item))

            if not matching_items:
                await interaction.followup.send(embed=create_error_embed(
                    "Item Not Found",
                    f"Could not find any items matching `{item_name}`"
                ))
                return

            # Show first match
            item_id, item = matching_items[0]

            embed = discord.Embed(
                title=f"🗡️ {item['name']}",
                description=item.get('plaintext', 'No description available.'),
                color=discord.Color.gold()
            )

            # Stats
            if 'gold' in item:
                gold = item['gold']
                embed.add_field(
                    name="Gold",
                    value=f"**Total:** {gold.get('total', 0)}g\n**Sell:** {gold.get('sell', 0)}g",
                    inline=True
                )

            # Stats from item
            if 'stats' in item and item['stats']:
                stats_text = []
                stat_names = {
                    'FlatPhysicalDamageMod': 'Attack Damage',
                    'FlatMagicDamageMod': 'Ability Power',
                    'FlatHPPoolMod': 'Health',
                    'FlatMPPoolMod': 'Mana',
                    'FlatArmorMod': 'Armor',
                    'FlatSpellBlockMod': 'Magic Resist',
                    'PercentAttackSpeedMod': 'Attack Speed',
                    'PercentMovementSpeedMod': 'Movement Speed'
                }

                for stat_key, stat_value in item['stats'].items():
                    stat_display = stat_names.get(stat_key, stat_key)
                    if 'Percent' in stat_key:
                        stats_text.append(f"+{stat_value*100:.0f}% {stat_display}")
                    else:
                        stats_text.append(f"+{stat_value} {stat_display}")

                if stats_text:
                    embed.add_field(
                        name="Stats",
                        value="\n".join(stats_text[:8]),
                        inline=True
                    )

            # Build path
            if 'from' in item and item['from']:
                components = []
                for comp_id in item['from']:
                    if comp_id in items_data:
                        components.append(items_data[comp_id]['name'])

                if components:
                    embed.add_field(
                        name="Builds From",
                        value="\n".join(f"• {c}" for c in components),
                        inline=False
                    )

            # Builds into
            builds_into = []
            for other_id, other_item in items_data.items():
                if 'from' in other_item and item_id in other_item['from']:
                    builds_into.append(other_item['name'])

            if builds_into:
                embed.add_field(
                    name="Builds Into",
                    value="\n".join(f"• {b}" for b in builds_into[:5]),
                    inline=False
                )

            # Show other matches if multiple
            if len(matching_items) > 1:
                other_names = [item[1]['name'] for item in matching_items[1:6]]
                embed.set_footer(text=f"Other matches: {', '.join(other_names)}")

            embed.timestamp = discord.utils.utcnow()

            await interaction.followup.send(embed=embed)

        except Exception as e:
            print(f"Error in items command: {e}")
            traceback.print_exc()
            await interaction.followup.send(embed=create_error_embed(
                "Error",
                f"An error occurred: {str(e)}"
            ))

async def setup(bot):
    await bot.add_cog(Builds(bot))
