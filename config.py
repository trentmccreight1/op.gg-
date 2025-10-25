import os
from dotenv import load_dotenv

load_dotenv()

# Bot Configuration
DISCORD_TOKEN = os.getenv('DISCORD_TOKEN')
RIOT_API_KEY = os.getenv('RIOT_API_KEY')

# Riot API Regions
REGIONS = {
    'na': 'na1',
    'euw': 'euw1',
    'eune': 'eun1',
    'kr': 'kr',
    'jp': 'jp1',
    'br': 'br1',
    'las': 'la2',
    'lan': 'la1',
    'oce': 'oc1',
    'tr': 'tr1',
    'ru': 'ru',
    'ph': 'ph2',
    'sg': 'sg2',
    'th': 'th2',
    'tw': 'tw2',
    'vn': 'vn2'
}

REGION_ROUTING = {
    'na1': 'americas',
    'br1': 'americas',
    'la1': 'americas',
    'la2': 'americas',
    'euw1': 'europe',
    'eun1': 'europe',
    'tr1': 'europe',
    'ru': 'europe',
    'kr': 'asia',
    'jp1': 'asia',
    'oc1': 'sea',
    'ph2': 'sea',
    'sg2': 'sea',
    'th2': 'sea',
    'tw2': 'sea',
    'vn2': 'sea'
}

# Embed Colors
COLOR_PRIMARY = 0x0080FF
COLOR_SUCCESS = 0x00FF00
COLOR_ERROR = 0xFF0000
COLOR_WARNING = 0xFFAA00
COLOR_GOLD = 0xFFD700
COLOR_SILVER = 0xC0C0C0
COLOR_BRONZE = 0xCD7F32

# Rank Colors
RANK_COLORS = {
    'IRON': 0x4D4D4D,
    'BRONZE': 0xCD7F32,
    'SILVER': 0xC0C0C0,
    'GOLD': 0xFFD700,
    'PLATINUM': 0x00CED1,
    'EMERALD': 0x50C878,
    'DIAMOND': 0xB9F2FF,
    'MASTER': 0xA020F0,
    'GRANDMASTER': 0xFF0000,
    'CHALLENGER': 0xF4C430
}

# Cache Settings
CACHE_TTL = 300  # 5 minutes
CACHE_MAXSIZE = 500

# Default Region
DEFAULT_REGION = 'na1'
