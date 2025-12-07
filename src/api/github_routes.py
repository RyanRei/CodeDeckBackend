from fastapi import APIRouter, HTTPException
import httpx
from pydantic import BaseModel

router = APIRouter(prefix="/github", tags=["github"])

# Schema for the data we return to Frontend
class GithubStatsResponse(BaseModel):
    username: str
    public_repos: int      # Projects
    followers: int
    following: int
    total_contributions: int
    active_days: int       # Number of days you pushed code
    longest_streak: int    # Optional: Nice to have
    avatar_url: str

@router.get("/stats/{username}", response_model=GithubStatsResponse)
async def get_github_stats(username: str):
    
    # We use AsyncClient to make requests in parallel (faster)
    async with httpx.AsyncClient() as client:
        try:
            # 1. Fetch Basic Profile (Official API)
            # This gives us: public_repos, followers, avatar
            profile_resp = await client.get(f"https://api.github.com/users/{username}")
            
            if profile_resp.status_code == 404:
                raise HTTPException(status_code=404, detail="GitHub user not found")
            
            profile_data = profile_resp.json()

            # 2. Fetch Contributions (Community API)
            # This gives us: total contributions, calendar data
            contrib_resp = await client.get(f"https://github-contributions-api.jogruber.de/v4/{username}")
            
            if contrib_resp.status_code != 200:
                # Fallback if the community API fails
                contrib_data = {"total": {}, "contributions": []}
            else:
                contrib_data = contrib_resp.json()

            # --- PROCESS DATA ---
            
            # A. Extract Total Contributions (last year)
            # The API returns 'total' as dictionary { "2024": 120, "2023": ... }
            # We want the sum of all years or just the current year. 
            # Usually recruiters care about "Lifetime" or "Last Year". 
            # This API often returns 'total' object. Let's sum values for lifetime or take latest.
            # Simpler approach: This API returns `total` keys by year.
            total_contributions = sum(contrib_data.get("total", {}).values())

            # B. Calculate Active Days (Days with > 0 contributions)
            # The API returns a list of contributions: [{date: "...", count: 5, ...}]
            active_days = 0
            current_streak = 0
            longest_streak = 0
            
            contributions_list = contrib_data.get("contributions", [])
            
            for day in contributions_list:
                if day.get("count") > 0:
                    active_days += 1
                    current_streak += 1
                    if current_streak > longest_streak:
                        longest_streak = current_streak
                else:
                    current_streak = 0

            return GithubStatsResponse(
                username=profile_data.get("login"),
                public_repos=profile_data.get("public_repos"),
                followers=profile_data.get("followers"),
                following=profile_data.get("following"),
                avatar_url=profile_data.get("avatar_url"),
                total_contributions=total_contributions,
                active_days=active_days,
                longest_streak=longest_streak
            )

        except Exception as e:
            raise HTTPException(status_code=500, detail=str(e))