import discord
from config import RANK_COLORS, COLOR_PRIMARY, RIOT_API_KEY
from datetime import datetime, timedelta
from cachetools import TTLCache
from config import CACHE_TTL, CACHE_MAXSIZE
import requests

# Initialize caches
summoner_cache = TTLCache(maxsize=CACHE_MAXSIZE, ttl=CACHE_TTL)
match_cache = TTLCache(maxsize=CACHE_MAXSIZE, ttl=CACHE_TTL)

def get_account_by_riot_id(routing_region, game_name, tag_line):
    """Get account info using Riot ID via direct API call"""
    account_url = f"https://{routing_region}.api.riotgames.com/riot/account/v1/accounts/by-riot-id/{game_name}/{tag_line}"
    headers = {"X-Riot-Token": RIOT_API_KEY}
    response = requests.get(account_url, headers=headers)

    if response.status_code != 200:
        raise Exception(f"Account not found (Status: {response.status_code})")

    return response.json()

def get_rank_color(tier):
    """Get color for rank tier"""
    return RANK_COLORS.get(tier.upper(), COLOR_PRIMARY)

def format_kda(kills, deaths, assists):
    """Format KDA string"""
    if deaths == 0:
        kda = "Perfect"
    else:
        kda = round((kills + assists) / deaths, 2)
    return f"{kills}/{deaths}/{assists} ({kda})"

def format_duration(seconds):
    """Format match duration"""
    minutes = seconds // 60
    secs = seconds % 60
    return f"{minutes}m {secs}s"

def format_time_ago(timestamp):
    """Format timestamp to 'X time ago'"""
    now = datetime.now()
    diff = now - datetime.fromtimestamp(timestamp / 1000)

    if diff.days > 0:
        return f"{diff.days}d ago"
    elif diff.seconds >= 3600:
        return f"{diff.seconds // 3600}h ago"
    elif diff.seconds >= 60:
        return f"{diff.seconds // 60}m ago"
    else:
        return "Just now"

def get_rank_emoji(tier, rank):
    """Get emoji representation of rank"""
    tier_emojis = {
        'IRON': '🔗',
        'BRONZE': '🥉',
        'SILVER': '🥈',
        'GOLD': '🥇',
        'PLATINUM': '💎',
        'EMERALD': '💚',
        'DIAMOND': '💠',
        'MASTER': '👑',
        'GRANDMASTER': '🏆',
        'CHALLENGER': '⭐'
    }
    return tier_emojis.get(tier.upper(), '❓')

def format_winrate(wins, losses):
    """Calculate and format winrate"""
    total = wins + losses
    if total == 0:
        return "0%"
    winrate = (wins / total) * 100
    return f"{winrate:.1f}%"

def get_tier_from_lp(lp):
    """Determine skill tier from LP for display"""
    if lp >= 2400:
        return "S+"
    elif lp >= 2000:
        return "S"
    elif lp >= 1600:
        return "A"
    elif lp >= 1200:
        return "B"
    elif lp >= 800:
        return "C"
    else:
        return "D"

def shorten_number(num):
    """Format large numbers (1000 -> 1k)"""
    if num >= 1000000:
        return f"{num/1000000:.1f}M"
    elif num >= 1000:
        return f"{num/1000:.1f}k"
    return str(num)

def create_error_embed(title, description):
    """Create standardized error embed"""
    embed = discord.Embed(
        title=f"❌ {title}",
        description=description,
        color=discord.Color.red()
    )
    return embed

def create_success_embed(title, description):
    """Create standardized success embed"""
    embed = discord.Embed(
        title=f"✅ {title}",
        description=description,
        color=discord.Color.green()
    )
    return embed

def get_champion_icon_url(champion_name, version="13.24.1"):
    """Get champion icon URL from Data Dragon"""
    return f"https://ddragon.leagueoflegends.com/cdn/{version}/img/champion/{champion_name}.png"

def get_item_icon_url(item_id, version="13.24.1"):
    """Get item icon URL from Data Dragon"""
    return f"https://ddragon.leagueoflegends.com/cdn/{version}/img/item/{item_id}.png"

def get_spell_icon_url(spell_name, version="13.24.1"):
    """Get summoner spell icon URL from Data Dragon"""
    return f"https://ddragon.leagueoflegends.com/cdn/{version}/img/spell/{spell_name}.png"

def get_profile_icon_url(icon_id, version="13.24.1"):
    """Get profile icon URL from Data Dragon"""
    return f"https://ddragon.leagueoflegends.com/cdn/{version}/img/profileicon/{icon_id}.png"
