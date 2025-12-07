import datetime
from fastapi import FastAPI, HTTPException, APIRouter
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from bs4 import BeautifulSoup

# Initialize FastAPI app

router = APIRouter(prefix="", tags=["codingNinjas"])

def get_driver():
    """Starts a Chrome driver in headless mode."""
    opts = Options()
    # Enforce headless mode to prevent browser window from popping up
    opts.add_argument("--headless=new")
    opts.add_argument("--disable-gpu")
    opts.add_argument("--no-sandbox")
    opts.add_argument("--window-size=1200,900")
    # Common user-agent to avoid detection
    opts.add_argument("user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/141.0.0.0 Safari/537.36")
    opts.add_experimental_option("excludeSwitches", ["enable-automation"])
    opts.add_experimental_option('useAutomationExtension', False)
    
    driver = webdriver.Chrome(options=opts)
    return driver

def wait_for_profile(driver, timeout=10):
    """Waits for key profile elements to load."""
    root_selectors = [
        (By.CSS_SELECTOR, ".profile-user-details-container"),
        (By.CSS_SELECTOR, "#contest-rating-container"),
        (By.CSS_SELECTOR, ".profile-user-basic-info-container"),
    ]
    # We try to wait for at least one of these to confirm page load
    for by, sel in root_selectors:
        try:
            WebDriverWait(driver, timeout).until(EC.presence_of_element_located((by, sel)))
            break
        except:
            continue

def get_text(el):
    return el.get_text(strip=True) if el else None

# --- Parsing Logic (Kept mostly same, just cleaned) ---

def parse_badge_frames(soup):
    out = {}
    for frame in soup.select("codingninjas-single-badge-frame, codingninjas-web-development-domain-card codingninjas-single-badge-frame"):
        header = frame.select_one(".header")
        title = get_text(header)
        pills = [p.get_text(strip=True) for p in frame.select(".pill")]
        if title:
            out[title] = pills
    return out

def parse_contest_summary(soup):
    summary = {}
    container = soup.select_one("#contest-rating-container")
    if not container:
        return summary
    for pill in container.select(".display-flex.space-between.right-section-pill"):
        label = get_text(pill.select_one(".light-caption-2"))
        val = None
        candidates = pill.select("span")
        if candidates:
            val = candidates[-1].get_text(strip=True)
        if label:
            summary[label.lower()] = val
            
    return {
        "contest": summary.get("contest"),
        "problems_solved": summary.get("problems solved"),
        "rank": summary.get("rank"),
    }

def parse_rating(soup):
    rating = None
    for info in soup.select(".rating-info, .rating-infodiv"):
        r = info.select_one(".rating.zen-typo-subtitle-large, .rating.zen-typo-heading-3")
        if r and get_text(r):
            rating = get_text(r)
            break
    if not rating:
        r = soup.select_one(".rating.zen-typo-subtitle-large, .rating.zen-typo-heading-3")
        rating = get_text(r) if r else None
    return rating

def parse_contest_ranks(soup):
    ranks = {}
    for blk in soup.select(".contest-ranks .list .contest-rank, codingninjas-single-contest-rank .contest-rank"):
        value = get_text(blk.select_one(".value"))
        title = get_text(blk.select_one(".title"))
        
        key = None
        txt = (value or "") + " " + (title or "")
        txt_low = txt.lower()
        if "gold" in txt_low:
            key = "Gold"
        elif "silver" in txt_low:
            key = "Silver"
        elif "bronze" in txt_low:
            key = "Bronze"
            
        if key:
            ranks[key] = {
                "value": value,
                "title": title,
            }
    return ranks

def parse_profile_name(soup):
    h1 = soup.select_one(".profile-user-name, h1.profile-user-name")
    return get_text(h1)

def parse_domain_cards(soup):
    domains = {}
    for card in soup.select("codingninjas-web-development-domain-card, codingninjas-analytics-and-ds-domain-card"):
        heading = get_text(card.select_one(".heading"))
        totals = {}
        
        # Method 1: direct value classes
        for val_span in card.select(".problem-solved .value"):
            num = get_text(val_span)
            label_node = val_span.find_next_sibling(text=True)
            label = None
            if label_node and isinstance(label_node, str):
                label = label_node.strip()
            else:
                sib = val_span.find_next_sibling("span")
                if sib:
                    label = get_text(sib)
            if num and label:
                totals[label] = num
        
        domains[heading or "Domain"] = totals
    return domains

# --- API Endpoint ---

@router.get("/codingninjas/profile/{username}")
def scrape_profile(username: str):
    """
    Scrapes the Naukri Code360 profile for the given username.
    """
    base_url = "https://www.naukri.com/code360/profile/"
    target_url = f"{base_url}{username}"
    
    driver = get_driver()
    try:
        # Navigate
        driver.get(target_url)
        
        # Check if page is valid (404 check could be added here if URL redirects)
        wait_for_profile(driver, timeout=15)
        
        html = driver.page_source
        soup = BeautifulSoup(html, "html.parser")
        
        # Extraction
        data = {}
        data["profile_name"] = parse_profile_name(soup)
        
        # If no profile name is found, likely an invalid user or 404 page
        if not data["profile_name"]:
             raise HTTPException(status_code=404, detail="User profile not found or could not be loaded.")

        data["username"] = username
        data["rating"] = parse_rating(soup)
        data["contest_summary"] = parse_contest_summary(soup)
        data["contest_ranks"] = parse_contest_ranks(soup)
        data["badges"] = parse_badge_frames(soup)
        data["domains"] = parse_domain_cards(soup)
        
        data["_meta"] = {
            "source": target_url,
            "scraped_at": datetime.datetime.utcnow().isoformat() + "Z",
        }
        
        return data

    except Exception as e:
        # In case of internal selenium errors
        raise HTTPException(status_code=500, detail=str(e))
        
    finally:
        # Crucial: Always quit the driver to free up RAM
        driver.quit()
