import discord
from discord import app_commands
from discord.ext import commands
from riotwatcher import LolWatcher
from config import RIOT_API_KEY
from utils import create_error_embed, get_champion_icon_url
import traceback
import random

class MiniGames(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.lol_watcher = LolWatcher(RIOT_API_KEY)
        self.quiz_sessions = {}

    @app_commands.command(name="champquiz", description="Test your champion knowledge!")
    async def champquiz(self, interaction: discord.Interaction):
        await interaction.response.defer()

        try:
            # Get champion data
            version = self.lol_watcher.data_dragon.versions_for_region('na1')['n']['champion']
            champions_data = self.lol_watcher.data_dragon.champions(version)

            # Pick a random champion
            all_champions = list(champions_data['data'].values())
            correct_champ = random.choice(all_champions)

            # Pick 3 other random champions for wrong answers
            wrong_champs = random.sample([c for c in all_champions if c != correct_champ], 3)
            all_options = [correct_champ] + wrong_champs
            random.shuffle(all_options)

            # Create quiz embed with title/quote
            quiz_type = random.choice(['title', 'quote'])

            if quiz_type == 'title':
                question = f"**Which champion is:** {correct_champ['title']}?"
            else:
                # Use blurb as "quote"
                question = f"**Guess the champion from this description:**\n*{correct_champ['blurb']}*"

            embed = discord.Embed(
                title="🎮 Champion Quiz",
                description=question,
                color=discord.Color.purple()
            )

            # Add options
            option_text = ""
            for i, champ in enumerate(all_options, 1):
                option_text += f"{i}. {champ['name']}\n"

            embed.add_field(name="Options", value=option_text, inline=False)
            embed.set_footer(text="Reply with the number of your answer (1-4)")

            await interaction.followup.send(embed=embed)

            # Store answer for checking
            self.quiz_sessions[interaction.user.id] = {
                'answer': correct_champ['name'],
                'options': {str(i+1): c['name'] for i, c in enumerate(all_options)}
            }

        except Exception as e:
            print(f"Error in champquiz command: {e}")
            traceback.print_exc()
            await interaction.followup.send(embed=create_error_embed(
                "Error",
                f"An error occurred: {str(e)}"
            ))

    @commands.Cog.listener()
    async def on_message(self, message):
        """Listen for quiz answers"""
        if message.author.bot:
            return

        user_id = message.author.id
        if user_id in self.quiz_sessions and message.content in ['1', '2', '3', '4']:
            session = self.quiz_sessions[user_id]
            user_answer = session['options'].get(message.content)
            correct_answer = session['answer']

            if user_answer == correct_answer:
                embed = discord.Embed(
                    title="🎉 Correct!",
                    description=f"You got it! The answer was **{correct_answer}**!",
                    color=discord.Color.green()
                )
            else:
                embed = discord.Embed(
                    title="❌ Wrong!",
                    description=f"Sorry! The correct answer was **{correct_answer}**.\nYou guessed: **{user_answer}**",
                    color=discord.Color.red()
                )

            await message.channel.send(embed=embed)
            del self.quiz_sessions[user_id]

    @app_commands.command(name="randompick", description="Random champion picker for ARAM or fun")
    @app_commands.describe(
        count="Number of champions to pick (1-5)",
        role="Filter by role (optional)"
    )
    async def randompick(self, interaction: discord.Interaction, count: int = 1, role: str = None):
        await interaction.response.defer()

        try:
            if count < 1 or count > 5:
                await interaction.followup.send(embed=create_error_embed(
                    "Invalid Count",
                    "Please choose between 1 and 5 champions."
                ))
                return

            # Get champion data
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

            # Pick random champions
            picked = random.sample(all_champions, min(count, len(all_champions)))

            embed = discord.Embed(
                title=f"🎲 Random Champion Picker",
                description=f"Your random pick{' (s)' if count > 1 else ''}:",
                color=discord.Color.blue()
            )

            for i, champ in enumerate(picked, 1):
                champ_info = f"**{champ['name']}** - *{champ['title']}*\n"
                champ_info += f"Role: {', '.join(champ.get('tags', ['Unknown']))}"

                embed.add_field(
                    name=f"Pick #{i}",
                    value=champ_info,
                    inline=False
                )

            embed.set_footer(text="Good luck, have fun!")

            await interaction.followup.send(embed=embed)

        except Exception as e:
            print(f"Error in randompick command: {e}")
            traceback.print_exc()
            await interaction.followup.send(embed=create_error_embed(
                "Error",
                f"An error occurred: {str(e)}"
            ))

    @app_commands.command(name="guesselo", description="Guess a player's rank based on their stats")
    async def guesselo(self, interaction: discord.Interaction):
        await interaction.response.defer()

        try:
            # Generate fake player stats
            ranks = ['Iron', 'Bronze', 'Silver', 'Gold', 'Platinum', 'Emerald', 'Diamond', 'Master']
            correct_rank = random.choice(ranks)

            # Generate stats based on rank
            rank_index = ranks.index(correct_rank)

            # Better stats for higher ranks
            base_kda = 0.8 + (rank_index * 0.3)
            kda = round(base_kda + random.uniform(-0.2, 0.4), 2)

            base_cs = 3.5 + (rank_index * 0.4)
            cs_per_min = round(base_cs + random.uniform(-0.5, 0.5), 1)

            base_wr = 48 + (rank_index * 1.5)
            winrate = round(base_wr + random.uniform(-3, 3), 1)

            vision_score = round(15 + (rank_index * 2.5) + random.uniform(-2, 3), 1)

            embed = discord.Embed(
                title="🎯 Guess the Elo!",
                description="Based on these stats, what rank do you think this player is?",
                color=discord.Color.orange()
            )

            stats = f"**KDA:** {kda}:1\n"
            stats += f"**CS/min:** {cs_per_min}\n"
            stats += f"**Win Rate:** {winrate}%\n"
            stats += f"**Vision Score/game:** {vision_score}\n"

            embed.add_field(name="Player Stats", value=stats, inline=False)

            # Create options
            options_text = "\n".join([f"{i+1}. {rank}" for i, rank in enumerate(ranks)])
            embed.add_field(name="Guess the Rank (1-8)", value=options_text, inline=False)

            embed.set_footer(text="Reply with the number of your guess!")

            await interaction.followup.send(embed=embed)

            # Store answer
            self.quiz_sessions[f"elo_{interaction.user.id}"] = {
                'answer': correct_rank,
                'options': {str(i+1): rank for i, rank in enumerate(ranks)}
            }

        except Exception as e:
            print(f"Error in guesselo command: {e}")
            traceback.print_exc()
            await interaction.followup.send(embed=create_error_embed(
                "Error",
                f"An error occurred: {str(e)}"
            ))

    @app_commands.command(name="coinflip", description="Flip a coin for team selection")
    async def coinflip(self, interaction: discord.Interaction):
        result = random.choice(['Heads', 'Tails'])
        side = random.choice(['Blue Side', 'Red Side'])

        embed = discord.Embed(
            title="🪙 Coin Flip!",
            description=f"**Result:** {result}\n**You get:** {side}",
            color=discord.Color.gold()
        )

        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="rolldice", description="Roll dice for random number")
    @app_commands.describe(sides="Number of sides on the dice (default: 6)")
    async def rolldice(self, interaction: discord.Interaction, sides: int = 6):
        if sides < 2 or sides > 100:
            await interaction.response.send_message(embed=create_error_embed(
                "Invalid Dice",
                "Please choose between 2 and 100 sides."
            ))
            return

        result = random.randint(1, sides)

        embed = discord.Embed(
            title="🎲 Dice Roll!",
            description=f"You rolled a **{result}** (out of {sides})",
            color=discord.Color.blue()
        )

        await interaction.response.send_message(embed=embed)

async def setup(bot):
    await bot.add_cog(MiniGames(bot))
