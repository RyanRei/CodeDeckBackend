from fastapi import APIRouter, HTTPException
import google.generativeai as genai
from src.codeDeck.settings import settings
from pydantic import BaseModel
from typing import Optional

router = APIRouter(prefix="/ai", tags=["ai"])

# Define the data structure
class StatsRequest(BaseModel):
    username: str
    leetcode: dict
    codingninjas: dict
    github: dict  # <--- NEW FIELD
    total_solved: int

@router.post("/generate-report")
async def generate_report(data: StatsRequest):
    if not settings.GEMINI_API_KEY:
        raise HTTPException(status_code=500, detail="Gemini API Key is missing.")

    try:
        genai.configure(api_key=settings.GEMINI_API_KEY)
        model = genai.GenerativeModel('gemini-2.5-flash')

        # --- UPDATED PROMPT WITH GITHUB CONTEXT ---
        prompt = f"""
        You are a formal Technical Assessment Auditor. 
        Generate a comprehensive competency report for candidate: {data.username}.

        CANDIDATE DATA:
        1. Algorithmic Solving:
           - Total Problems: {data.total_solved}
           - LeetCode: {data.leetcode}
           - Coding Ninjas: {data.codingninjas}
        
        2. Development Activity (GitHub):
           - Public Projects: {data.github.get('public_repos', 0)}
           - Yearly Contributions: {data.github.get('total_contributions', 0)}
           - Active Days: {data.github.get('active_days', 0)}
           - Followers: {data.github.get('followers', 0)}

        INSTRUCTIONS:
        1. Write in a strictly professional, third-person corporate tone.
        2. DO NOT use emojis, icons, or conversational filler.
        3. DO NOT use markdown headers (##) or bolding (**). Use plain text formatting.
        4. Integrate the GitHub data to evaluate their consistency and real-world dev experience.

        STRUCTURE THE REPORT AS FOLLOWS:

        EXECUTIVE SUMMARY
        [2-3 sentences summarizing their balance between Data Structures (DSA) and Development/Open Source activity.]

        ALGORITHMIC COMPETENCY
        [Analyze their DSA skills based on LeetCode/CN. Classify as Beginner/Intermediate/Advanced based on difficulty distribution.]

        REAL-WORLD DEVELOPMENT
        [Analyze their GitHub stats. Does their high contribution count suggest active development? Does a low repo count suggest a lack of projects? Compare "Active Days" to "Total Solved" to see where they spend their time.]

        STRENGTHS & WEAKNESSES
        [Highlight 1 specific strength (e.g., "High consistency on GitHub") and 1 specific gap (e.g., "Lack of Hard DSA problems").]

        FINAL VERDICT
        [A direct recommendation: "Strong Hire", "Hire for Potential", or "Pass". Justify in one sentence.]
        """

        response = model.generate_content(prompt)
        return {"report": response.text}

    except Exception as e:
        print(f"AI Generation Error: {e}")
        raise HTTPException(status_code=500, detail=str(e))