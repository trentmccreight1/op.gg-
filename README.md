# League of Legends Discord Bot

A feature-rich Discord bot that replaces op.gg with comprehensive League of Legends stats, analysis, and fun features!

## Features

### 🎮 Player Stats
- **Player Lookup**: View detailed player profiles, ranks, LP, and win rates
- **Champion Mastery**: See top champions and mastery points
- **Match History**: Detailed match analysis with KDA, CS, damage, and more
- **Last Match**: In-depth view of the most recent game

### 🔴 Live Game Tracking
- **Live Games**: Check if a player is currently in game
- **Team Analysis**: View both teams with champions and ranks
- **Real-time Updates**: Get current game duration and mode

### ⚔️ Champion & Build Info
- **Champion Rotation**: View free champion rotation
- **Random Champion**: Get random champion suggestions by role
- **Build Guides**: Recommended item builds for champions
- **Item Search**: Detailed item information and build paths

### 🏆 Clash & Team Tools
- **Clash Info**: View upcoming Clash tournaments
- **Team Lookup**: Find a player's Clash team
- **Team Comp Analyzer**: Analyze team compositions for strengths/weaknesses
- **Player Comparison**: Compare two players head-to-head

### 📊 Leaderboards
- **Server Leaderboards**: Compete with other server members
- **Player Registration**: Join your server's leaderboard
- **Rankings**: View top players by rank and LP

### 🎲 Mini-Games
- **Champion Quiz**: Test your champion knowledge
- **Guess the Elo**: Guess a player's rank from stats
- **Random Picker**: ARAM and fun random champion selection
- **Coin Flip**: Flip a coin for team selection
- **Dice Roll**: Roll dice for random decisions

### 🌍 Multi-Region Support
Supports all League of Legends regions:
- **Americas**: NA, BR, LAN, LAS
- **Europe**: EUW, EUNE, TR, RU
- **Asia**: KR, JP
- **SEA**: OCE, PH, SG, TH, TW, VN

## Installation

### Prerequisites
- Python 3.8 or higher
- Discord Bot Token
- Riot Games API Key

### Setup

1. **Install Python Dependencies**
```bash
pip install -r requirements.txt
```

2. **Configuration**
Your `.env` file is already configured with:
- Discord Token: `7b4300e8f312e13645f73dd1b3727010a08b4feccd07d212858f2b3b3b213f6d`
- Riot API Key: `RGAPI-d477ec2d-c96b-4c23-8788-24227e260f34`

3. **Run the Bot**
```bash
python bot.py
```

## Commands

### Player Commands
- `/player <name> [region]` - View player profile and rank
- `/mastery <name> [region] [count]` - View champion mastery
- `/matches <name> [region] [count]` - View match history
- `/lastmatch <name> [region]` - Detailed last match view

### Live Game
- `/live <name> [region]` - Check live game status

### Champion & Builds
- `/rotation [region]` - Free champion rotation
- `/randomchamp [role]` - Random champion suggestion
- `/build <champion> [region]` - Get champion builds
- `/items <item_name>` - Search items

### Clash & Teams
- `/clash [name] [region]` - Clash tournament info
- `/teamcomp <champions>` - Analyze team composition
- `/compare <p1> <p2> [region]` - Compare players

### Leaderboard
- `/serverboard [region]` - View server leaderboard
- `/register <name> [region]` - Join leaderboard

### Mini-Games
- `/champquiz` - Champion knowledge quiz
- `/randompick [count] [role]` - Random champion picker
- `/guesselo` - Guess the elo game
- `/coinflip` - Flip a coin
- `/rolldice [sides]` - Roll a dice

### Utility
- `/help` - Show all commands
- `/regions` - List supported regions
- `/ping` - Check bot latency
- `/about` - About the bot

## Project Structure

```
.
├── bot.py                 # Main bot file
├── config.py             # Configuration settings
├── utils.py              # Utility functions
├── requirements.txt      # Python dependencies
├── .env                  # Environment variables
└── cogs/
    ├── player.py         # Player lookup commands
    ├── matches.py        # Match history commands
    ├── live.py           # Live game tracking
    ├── champions.py      # Champion info commands
    ├── builds.py         # Build recommendations
    ├── clash.py          # Clash and team tools
    ├── minigames.py      # Fun mini-games
    ├── leaderboard.py    # Server leaderboards
    └── utility.py        # Help and utility commands
```

## Features Overview

### Smart Caching
- 5-minute TTL cache for API calls
- Reduces API usage and improves response times
- Automatic cache management

### Beautiful Embeds
- Color-coded by rank tier
- Rich information display
- Emoji indicators for ranks and achievements

### Error Handling
- Graceful error messages
- User-friendly error embeds
- Automatic retry logic

### Multi-Region Support
- All 16 League regions supported
- Automatic region routing
- Smart region detection

## Notes

- **Riot API Key**: Development keys are rate-limited. Consider getting a production key for heavy usage.
- **Summoner Names**: Supports both old summoner names and new Riot ID format (name#tag)
- **Slash Commands**: All commands use Discord's modern slash command system
- **Permissions**: Bot needs permissions to send messages and embeds

## Support

For issues or questions:
1. Check the `/help` command in Discord
2. Use `/regions` to see all supported regions
3. Use `/ping` to check if the bot is responsive

## Credits

- **Powered by**: Riot Games API
- **Built with**: discord.py, riotwatcher
- **Made for**: The League of Legends community

## License

This is a personal project. Riot Games API usage must comply with their Terms of Service.

---

**Enjoy your ultimate League of Legends Discord companion!** 🎮
