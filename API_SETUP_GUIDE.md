# Sports Betting Platform API Setup Guide

This guide provides detailed instructions for obtaining and configuring all necessary APIs for your sports betting platform focused on basketball and football.

## Required APIs Overview

Your platform needs these core APIs:
1. **The Odds API** (Already integrated) - Betting odds data
2. **College Football Data API** (Already integrated) - CFB statistics
3. **API-Sports** - NBA, NFL data (Recommended primary addition)
4. **SportsDataIO** - Professional tier upgrade option
5. **MySportsFeeds** - Alternative/backup data source

## 1. The Odds API (Current Integration)
**Status**: ✅ Already configured in your project
**Purpose**: Live betting odds from major sportsbooks
**Sports**: NFL, NBA, NCAAF, NCAAB, and 40+ other sports

### What you have:
- Already integrated in `app/services/odds_api.py`
- Environment variable: `ODDS_API_KEY`

### To expand usage:
1. Visit: https://the-odds-api.com/
2. Sign up for free account (500 requests/month)
3. Upgrade to paid plan for higher limits:
   - **$10/month**: 10,000 requests
   - **$25/month**: 25,000 requests
   - **$50/month**: 100,000 requests

### Setup Instructions:
```bash
# Already in your .env file:
ODDS_API_KEY=your_key_here
```

### Available Sports Keys to Add:
```python
# Add these to your DEFAULT_SPORT options:
BASKETBALL_NBA = "basketball_nba"
BASKETBALL_NCAAB = "basketball_ncaab"
FOOTBALL_NFL = "americanfootball_nfl"
FOOTBALL_NCAAF = "americanfootball_ncaaf"  # Already using
```

---

## 2. College Football Data API (Current Integration)
**Status**: ✅ Already configured in your project
**Purpose**: Comprehensive college football statistics

### What you have:
- Integrated in `app/services/cfb_api.py`
- Environment variable: `CFB_API_KEY`

### Setup Instructions:
1. Visit: https://collegefootballdata.com/
2. Request API key via email or GitHub
3. **Free tier**: No official rate limits
4. **Patreon support**: $5+/month for priority support

---

## 3. API-Sports (Primary Recommendation)
**Status**: 🔄 **PRIORITY ADDITION**
**Purpose**: NBA, NFL, and 2,000+ sports competitions
**Cost**: Free tier available, $10-19/month for expanded usage

### Why API-Sports:
- ✅ Permanent free access to all endpoints
- ✅ 15+ years of historical data
- ✅ Real-time updates every 15 seconds
- ✅ Pre-match and live odds included
- ✅ Well-documented REST API

### Setup Instructions:
1. **Visit**: https://api-sports.io/
2. **Sign up** for free account
3. **Get API key** from dashboard
4. **Choose plan**:
   - **Free**: 100 requests/day
   - **Basic ($10/month)**: 1,000 requests/day
   - **Pro ($19/month)**: 10,000 requests/day

### API Key Setup:
```bash
# Add to your .env file:
API_SPORTS_KEY=your_api_sports_key_here
API_SPORTS_HOST=v1.american-football.api-sports.io  # For NFL
# API_SPORTS_HOST=v1.basketball.api-sports.io      # For NBA
```

### Available Endpoints:
```python
# NFL
GET /games        # Games and scores
GET /standings    # Team standings
GET /teams        # Team information
GET /players      # Player statistics
GET /odds         # Betting odds

# NBA
GET /games        # Games and scores
GET /standings    # Team standings
GET /teams        # Team information
GET /players      # Player statistics
GET /statistics   # Advanced team/player stats
```

---

## 4. SportsDataIO (Professional Upgrade Option)
**Status**: 🎯 **PROFESSIONAL TIER**
**Purpose**: Unlimited API calls, advanced analytics
**Cost**: Custom pricing (contact sales)

### Why SportsDataIO:
- ✅ Unlimited API calls on all plans
- ✅ Official NFL/NBA partnerships consideration
- ✅ BAKER Predictive Engine included
- ✅ Live scores, odds, projections, news
- ✅ Historical data from 2019+

### Setup Instructions:
1. **Visit**: https://sportsdata.io/
2. **Start free trial** (never expires)
3. **Contact sales** for production pricing
4. **Integration**: Similar to your existing patterns

### When to Upgrade:
- When you exceed API-Sports rate limits
- Need unlimited requests
- Require advanced predictive analytics
- Building commercial application

---

## 5. MySportsFeeds (Backup/Alternative)
**Status**: 🔄 **BACKUP OPTION**
**Purpose**: Alternative data source for redundancy
**Cost**: Free for personal use

### Why MySportsFeeds:
- ✅ Free for personal/non-commercial use
- ✅ Canadian pricing (20-30% USD discount)
- ✅ Push delivery for live data
- ✅ NFL, NBA, MLB, NHL, NCAA coverage

### Setup Instructions:
1. **Visit**: https://www.mysportsfeeds.com/
2. **Create account** and verify personal use
3. **Get API credentials**
4. **Choose plan**:
   - **Personal**: Free for non-commercial
   - **Seasonal**: $CAD 59-179/month
   - **Annual**: $CAD 599-1699/year

### API Setup:
```bash
# Add to your .env file:
MSF_USERNAME=your_username
MSF_PASSWORD=your_password
```

---

## 6. Additional Specialized APIs (Optional)

### Unabated API (Advanced Betting Metrics)
**Purpose**: Same Game Parlay pricing, vig-free lines
**Cost**: $500+/month
**When to add**: Advanced betting analysis needs

### OpticOdds (Premium Odds)
**Purpose**: Real-time odds from 200+ sportsbooks
**Cost**: Custom pricing
**When to add**: Need fastest odds updates

---

## Environment Variables Setup

Create/update your `.env` file with all API keys:

```bash
# Existing APIs (keep these)
ODDS_API_KEY=your_the_odds_api_key
CFB_API_KEY=your_collegefootballdata_key

# New APIs to add
API_SPORTS_KEY=your_api_sports_key
API_SPORTS_HOST=v1.american-football.api-sports.io

# Optional backup
MSF_USERNAME=your_mysportsfeeds_username
MSF_PASSWORD=your_mysportsfeeds_password

# Database and app settings (keep existing)
DATABASE_URL=sqlite:///./data/app.db
DEFAULT_SPORT=americanfootball_ncaaf
DEFAULT_MARKETS=h2h,spreads,totals
REGION=us
STAKE_METHOD=fixed
STAKE_UNIT_PCT=1.0
HOME_FIELD_POINTS=2.5
```

---

## API Usage Strategy

### Priority Implementation Order:
1. **Phase 1**: Add API-Sports for NBA data (immediate)
2. **Phase 2**: Add API-Sports for NFL data (before season)
3. **Phase 3**: Consider SportsDataIO upgrade (if needed)
4. **Phase 4**: Add specialized APIs (advanced features)

### Cost Management:
- **Start with free tiers** to test integration
- **Monitor usage** via API dashboards
- **Upgrade incrementally** based on actual needs
- **Consider backup APIs** for redundancy

### Rate Limiting Strategy:
```python
# Implement in your services
import asyncio
from datetime import datetime, timedelta

class RateLimiter:
    def __init__(self, calls_per_minute=60):
        self.calls_per_minute = calls_per_minute
        self.calls = []

    async def wait_if_needed(self):
        now = datetime.now()
        # Remove calls older than 1 minute
        self.calls = [call for call in self.calls if now - call < timedelta(minutes=1)]

        if len(self.calls) >= self.calls_per_minute:
            sleep_time = 60 - (now - self.calls[0]).seconds
            await asyncio.sleep(sleep_time)

        self.calls.append(now)
```

---

## Testing Your API Integrations

### API Health Check Endpoint:
```python
# Add to your FastAPI app
@app.get("/api/health")
async def api_health_check():
    health_status = {}

    # Test The Odds API
    try:
        odds_data = await fetch_sports()
        health_status["odds_api"] = "✅ Connected"
    except:
        health_status["odds_api"] = "❌ Failed"

    # Test CFB API
    try:
        cfb_data = await fetch_games(2024)
        health_status["cfb_api"] = "✅ Connected"
    except:
        health_status["cfb_api"] = "❌ Failed"

    return health_status
```

---

## Next Steps

1. **Get API-Sports key** (free tier to start)
2. **Update .env file** with new credentials
3. **Test API connections** using health check
4. **Implement NBA/NFL data ingestion** scripts
5. **Monitor usage** and upgrade plans as needed

## Support and Documentation

- **The Odds API**: https://the-odds-api.com/liveapi/guides/
- **API-Sports**: https://api-sports.io/documentation/
- **College Football Data**: https://collegefootballdata.com/api/docs/
- **MySportsFeeds**: https://www.mysportsfeeds.com/data-feeds/

## Legal and Compliance

⚠️ **Important Reminders**:
- All APIs are for **personal use only**
- Respect **terms of service** for each provider
- **Do not redistribute** or resell data
- Ensure compliance with **local gambling laws**
- **Rate limit** your requests appropriately

---

*This guide will be updated as new APIs are added to the platform.*