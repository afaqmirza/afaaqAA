"""
Business Data Scraper - Google Maps
Scrapes business data based on industry + location input.
"""

import time
import random
import re
import threading
import logging
import os
from dataclasses import dataclass, field, asdict
from typing import Optional
from urllib.parse import quote_plus

import requests
import pandas as pd
from bs4 import BeautifulSoup

# Selenium imports
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.options import Options
from selenium.common.exceptions import (
    TimeoutException, NoSuchElementException, WebDriverException
)

# Try undetected-chromedriver first, fall back to standard
try:
    import undetected_chromedriver as uc
    USE_UC = True
except ImportError:
    USE_UC = False

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger(__name__)

# ─── Data Model ──────────────────────────────────────────────────────────────

@dataclass
class Business:
    name: str = ""
    address: str = ""
    phone: str = ""
    phone_type: str = ""
    website: str = ""
    email: str = ""
    email_type: str = ""
    rating: str = ""
    reviews: str = ""
    category: str = ""
    maps_link: str = ""
    facebook: str = ""
    instagram: str = ""
    twitter: str = ""
    linkedin: str = ""
    youtube: str = ""
    other_social: str = ""
    whatsapp_numbers: str = ""  # comma-separated wa.me links for confirmed WA numbers
    owner_email: str = ""       # owner/founder/CEO email if found
    owner_phone: str = ""       # owner/founder phone if found
    alt_contact: str = ""       # fallback contact sources when no email/website found
    ads_phones: str = ""        # Phones extracted from FB/Google/Insta ads


# ─── User-Agent Pool ─────────────────────────────────────────────────────────

USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/123.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:124.0) Gecko/20100101 Firefox/124.0",
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/121.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 13_3) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/16.4 Safari/605.1.15",
]


# ─── Country → Cities Mapping ────────────────────────────────────────────────

COUNTRY_CITIES: dict[str, list[str]] = {
    "afghanistan": ["Kabul", "Kandahar", "Herat", "Mazar-i-Sharif", "Jalalabad"],
    "albania": ["Tirana", "Durrës", "Vlorë", "Shkodër", "Fier"],
    "algeria": ["Algiers", "Oran", "Constantine", "Annaba", "Blida"],
    "argentina": ["Buenos Aires", "Córdoba", "Rosario", "Mendoza", "Tucumán", "La Plata"],
    "australia": ["Sydney", "Melbourne", "Brisbane", "Perth", "Adelaide", "Gold Coast", "Canberra"],
    "austria": ["Vienna", "Graz", "Linz", "Salzburg", "Innsbruck"],
    "azerbaijan": ["Baku", "Ganja", "Sumqayit", "Mingachevir"],
    "bangladesh": ["Dhaka", "Chittagong", "Sylhet", "Rajshahi", "Khulna", "Comilla"],
    "belarus": ["Minsk", "Gomel", "Mogilev", "Vitebsk", "Grodno"],
    "belgium": ["Brussels", "Antwerp", "Ghent", "Charleroi", "Liège", "Bruges"],
    "brazil": ["São Paulo", "Rio de Janeiro", "Brasília", "Salvador", "Fortaleza", "Belo Horizonte", "Manaus", "Curitiba"],
    "bulgaria": ["Sofia", "Plovdiv", "Varna", "Burgas", "Ruse"],
    "cambodia": ["Phnom Penh", "Siem Reap", "Battambang", "Sihanoukville"],
    "cameroon": ["Yaoundé", "Douala", "Bamenda", "Bafoussam"],
    "canada": ["Toronto", "Montreal", "Vancouver", "Calgary", "Edmonton", "Ottawa", "Winnipeg", "Quebec City"],
    "chile": ["Santiago", "Valparaíso", "Concepción", "Antofagasta", "Viña del Mar"],
    "china": ["Beijing", "Shanghai", "Guangzhou", "Shenzhen", "Chengdu", "Wuhan", "Xi'an", "Hangzhou", "Nanjing", "Tianjin"],
    "colombia": ["Bogotá", "Medellín", "Cali", "Barranquilla", "Cartagena", "Bucaramanga"],
    "croatia": ["Zagreb", "Split", "Rijeka", "Osijek", "Zadar"],
    "czech republic": ["Prague", "Brno", "Ostrava", "Plzeň", "Liberec"],
    "denmark": ["Copenhagen", "Aarhus", "Odense", "Aalborg", "Esbjerg"],
    "ecuador": ["Quito", "Guayaquil", "Cuenca", "Manta", "Ambato"],
    "egypt": ["Cairo", "Alexandria", "Giza", "Shubra El-Kheima", "Port Said", "Aswan", "Luxor"],
    "ethiopia": ["Addis Ababa", "Dire Dawa", "Mekelle", "Gondar", "Hawassa"],
    "finland": ["Helsinki", "Espoo", "Tampere", "Vantaa", "Oulu"],
    "france": ["Paris", "Marseille", "Lyon", "Toulouse", "Nice", "Nantes", "Strasbourg", "Bordeaux", "Lille"],
    "germany": ["Berlin", "Hamburg", "Munich", "Cologne", "Frankfurt", "Stuttgart", "Düsseldorf", "Leipzig", "Dresden"],
    "ghana": ["Accra", "Kumasi", "Tamale", "Takoradi"],
    "greece": ["Athens", "Thessaloniki", "Patras", "Heraklion", "Larissa"],
    "hungary": ["Budapest", "Debrecen", "Miskolc", "Szeged", "Pécs"],
    "india": ["Mumbai", "Delhi", "Bangalore", "Hyderabad", "Chennai", "Kolkata", "Pune", "Ahmedabad", "Jaipur", "Surat", "Lucknow", "Kanpur"],
    "indonesia": ["Jakarta", "Surabaya", "Bandung", "Medan", "Semarang", "Makassar", "Yogyakarta"],
    "iran": ["Tehran", "Mashhad", "Isfahan", "Karaj", "Tabriz", "Shiraz"],
    "iraq": ["Baghdad", "Basra", "Mosul", "Erbil", "Sulaymaniyah"],
    "ireland": ["Dublin", "Cork", "Limerick", "Galway", "Waterford"],
    "israel": ["Jerusalem", "Tel Aviv", "Haifa", "Rishon LeZion", "Petah Tikva"],
    "italy": ["Rome", "Milan", "Naples", "Turin", "Palermo", "Genoa", "Bologna", "Florence", "Venice"],
    "japan": ["Tokyo", "Osaka", "Yokohama", "Nagoya", "Sapporo", "Fukuoka", "Kobe", "Kyoto", "Hiroshima"],
    "jordan": ["Amman", "Zarqa", "Irbid", "Aqaba"],
    "kazakhstan": ["Almaty", "Nur-Sultan", "Shymkent", "Karaganda"],
    "kenya": ["Nairobi", "Mombasa", "Kisumu", "Nakuru", "Eldoret"],
    "kuwait": ["Kuwait City", "Hawalli", "Salmiya", "Farwaniya"],
    "malaysia": ["Kuala Lumpur", "George Town", "Johor Bahru", "Ipoh", "Kota Kinabalu", "Kuching"],
    "mexico": ["Mexico City", "Guadalajara", "Monterrey", "Puebla", "Tijuana", "León", "Juárez", "Mérida"],
    "morocco": ["Casablanca", "Rabat", "Fes", "Marrakech", "Agadir", "Tangier"],
    "myanmar": ["Yangon", "Mandalay", "Naypyidaw", "Mawlamyine"],
    "nepal": ["Kathmandu", "Pokhara", "Lalitpur", "Bharatpur", "Biratnagar"],
    "netherlands": ["Amsterdam", "Rotterdam", "The Hague", "Utrecht", "Eindhoven"],
    "new zealand": ["Auckland", "Wellington", "Christchurch", "Hamilton", "Tauranga"],
    "nigeria": ["Lagos", "Kano", "Ibadan", "Abuja", "Port Harcourt", "Benin City", "Kaduna"],
    "norway": ["Oslo", "Bergen", "Trondheim", "Stavanger", "Drammen"],
    "oman": ["Muscat", "Salalah", "Sohar", "Nizwa"],
    "pakistan": ["Karachi", "Lahore", "Faisalabad", "Rawalpindi", "Islamabad", "Peshawar", "Quetta", "Multan", "Gujranwala", "Sialkot"],
    "peru": ["Lima", "Arequipa", "Trujillo", "Chiclayo", "Piura"],
    "philippines": ["Manila", "Quezon City", "Cebu", "Davao", "Zamboanga", "Caloocan"],
    "poland": ["Warsaw", "Kraków", "Łódź", "Wrocław", "Poznań", "Gdańsk"],
    "portugal": ["Lisbon", "Porto", "Braga", "Setúbal", "Coimbra"],
    "qatar": ["Doha", "Al Wakrah", "Al Khor", "Umm Salal"],
    "romania": ["Bucharest", "Cluj-Napoca", "Timișoara", "Iași", "Constanța"],
    "russia": ["Moscow", "Saint Petersburg", "Novosibirsk", "Yekaterinburg", "Kazan", "Nizhny Novgorod", "Chelyabinsk", "Samara"],
    "saudi arabia": ["Riyadh", "Jeddah", "Mecca", "Medina", "Dammam", "Khobar", "Tabuk", "Buraidah"],
    "senegal": ["Dakar", "Thiès", "Kaolack", "Saint-Louis"],
    "serbia": ["Belgrade", "Novi Sad", "Niš", "Kragujevac"],
    "singapore": ["Singapore"],
    "south africa": ["Johannesburg", "Cape Town", "Durban", "Pretoria", "Port Elizabeth", "Bloemfontein"],
    "south korea": ["Seoul", "Busan", "Incheon", "Daegu", "Daejeon", "Gwangju", "Suwon"],
    "spain": ["Madrid", "Barcelona", "Valencia", "Seville", "Zaragoza", "Málaga", "Bilbao"],
    "sri lanka": ["Colombo", "Kandy", "Galle", "Jaffna", "Trincomalee"],
    "sweden": ["Stockholm", "Gothenburg", "Malmö", "Uppsala", "Västerås"],
    "switzerland": ["Zurich", "Geneva", "Basel", "Bern", "Lausanne"],
    "syria": ["Damascus", "Aleppo", "Homs", "Hama", "Latakia"],
    "taiwan": ["Taipei", "Kaohsiung", "Taichung", "Tainan", "Hsinchu"],
    "tanzania": ["Dar es Salaam", "Mwanza", "Arusha", "Dodoma"],
    "thailand": ["Bangkok", "Chiang Mai", "Nonthaburi", "Nakhon Ratchasima", "Phuket", "Pattaya"],
    "tunisia": ["Tunis", "Sfax", "Sousse", "Kairouan"],
    "turkey": ["Istanbul", "Ankara", "Izmir", "Bursa", "Antalya", "Adana", "Konya", "Gaziantep"],
    "uganda": ["Kampala", "Gulu", "Lira", "Mbarara"],
    "ukraine": ["Kyiv", "Kharkiv", "Odessa", "Dnipro", "Lviv", "Zaporizhzhia"],
    "united arab emirates": ["Dubai", "Abu Dhabi", "Sharjah", "Ajman", "Ras Al Khaimah"],
    "uae": ["Dubai", "Abu Dhabi", "Sharjah", "Ajman", "Ras Al Khaimah"],
    "united kingdom": ["London", "Birmingham", "Manchester", "Glasgow", "Liverpool", "Leeds", "Sheffield", "Edinburgh", "Bristol"],
    "uk": ["London", "Birmingham", "Manchester", "Glasgow", "Liverpool", "Leeds", "Sheffield", "Edinburgh", "Bristol"],
    "united states": ["New York", "Los Angeles", "Chicago", "Houston", "Phoenix", "Philadelphia", "San Antonio", "San Diego", "Dallas", "San Jose", "Austin", "Jacksonville"],
    "usa": ["New York", "Los Angeles", "Chicago", "Houston", "Phoenix", "Philadelphia", "San Antonio", "San Diego", "Dallas", "San Jose", "Austin"],
    "uzbekistan": ["Tashkent", "Samarkand", "Namangan", "Andijan", "Bukhara"],
    "venezuela": ["Caracas", "Maracaibo", "Valencia", "Barquisimeto", "Maracay"],
    "vietnam": ["Ho Chi Minh City", "Hanoi", "Da Nang", "Hai Phong", "Can Tho"],
    "yemen": ["Sanaa", "Aden", "Taiz", "Hodeidah"],
    "zambia": ["Lusaka", "Kitwe", "Ndola", "Kabwe"],
    "zimbabwe": ["Harare", "Bulawayo", "Chitungwiza", "Mutare"],
}


def get_cities_for_country(location: str) -> list[str] | None:
    """
    If `location` matches a country name, return its list of major cities.
    Returns None if the location is not a recognized country.
    """
    key = location.strip().lower()
    return COUNTRY_CITIES.get(key)


# ─── Driver Factory ──────────────────────────────────────────────────────────

def get_chrome_path():
    """Locate Chrome binary on Windows."""
    paths = [
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
        os.path.join(os.environ.get("LOCALAPPDATA", ""), r"Google\Chrome\Application\chrome.exe"),
    ]
    for path in paths:
        if os.path.exists(path):
            return path
    return None

def create_driver(headless: bool = True) -> webdriver.Chrome:
    """Create a Chrome WebDriver with anti-detection settings."""
    user_agent = random.choice(USER_AGENTS)
    chrome_path = get_chrome_path()

    if USE_UC:
        options = uc.ChromeOptions()
        options.add_argument(f"--user-agent={user_agent}")
        options.add_argument("--window-size=1280,900")
        options.add_argument("--no-sandbox")
        options.add_argument("--disable-dev-shm-usage")
        if headless:
            options.add_argument("--headless=new")
        
        try:
            kwargs = {"options": options, "use_subprocess": True}
            if chrome_path:
                kwargs["browser_executable_path"] = chrome_path
            driver = uc.Chrome(**kwargs)
        except Exception as e:
            logger.warning(f"undetected-chromedriver failed: {e}. Falling back to standard selenium.")
            driver = None

    if not USE_UC or driver is None:
        options = Options()
        options.add_argument(f"--user-agent={user_agent}")
        options.add_argument("--window-size=1280,900")
        options.add_argument("--no-sandbox")
        options.add_argument("--disable-dev-shm-usage")
        options.add_argument("--disable-blink-features=AutomationControlled")
        options.add_experimental_option("excludeSwitches", ["enable-automation"])
        options.add_experimental_option("useAutomationExtension", False)
        if headless:
            options.add_argument("--headless=new")
        if chrome_path:
            options.binary_location = chrome_path
        
        driver = webdriver.Chrome(options=options)
        driver.execute_cdp_cmd(
            "Page.addScriptToEvaluateOnNewDocument",
            {"source": "Object.defineProperty(navigator, 'webdriver', {get: () => undefined})"}
        )

    driver.set_page_load_timeout(30)
    return driver


# ─── Human-Like Helpers ──────────────────────────────────────────────────────

def human_delay(min_s: float = 0.8, max_s: float = 2.5):
    """Sleep a random amount to mimic human pacing."""
    time.sleep(random.uniform(min_s, max_s))


def human_scroll(driver, pause_range=(0.4, 1.2), steps=3):
    """Scroll down incrementally, like a human reading."""
    for _ in range(steps):
        driver.execute_script(
            f"window.scrollBy(0, {random.randint(200, 500)});"
        )
        time.sleep(random.uniform(*pause_range))


# ─── Email / Social Extraction ───────────────────────────────────────────────

EMAIL_RE = re.compile(r"[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}")
PHONE_RE = re.compile(r"((?:\+?\d{1,3}[\s\-]?)?\(?\d{2,5}\)?[\s\-]?\d{3,4}[\s\-]?\d{3,4})")

# Per-platform regexes
SOCIAL_PATTERNS = {
    "facebook":  re.compile(r"https?://(www\.)?facebook\.com/(?!sharer|share|dialog|plugins|tr\b)[^\s\"'<>?&]+"),
    "instagram": re.compile(r"https?://(www\.)?instagram\.com/[^\s\"'<>?&]+"),
    "twitter":   re.compile(r"https?://(www\.)?(twitter\.com|x\.com)/[^\s\"'<>?&]+"),
    "linkedin":  re.compile(r"https?://(www\.)?linkedin\.com/(company|in)/[^\s\"'<>?&]+"),
    "youtube":   re.compile(r"https?://(www\.)?youtube\.com/(channel|c|user|@)[^\s\"'<>?&]+"),
}

# Big aggregator / directory domains to skip — prefer the actual business page
SKIP_DOMAINS = {
    "marham.pk", "healthgrades.com", "zocdoc.com", "yelp.com", "yellowpages.com",
    "tripadvisor.com", "booking.com", "zomato.com", "foursquare.com", "trustpilot.com",
    "clutch.co", "g2.com", "capterra.com", "justdial.com", "sulekha.com",
    "practo.com", "1mg.com", "shifa4u.com", "oladoc.com", "findadoctor.com",
}

def is_aggregator(url: str) -> bool:
    for d in SKIP_DOMAINS:
        if d in url:
            return True
    return False

# Email type classification based on prefix keywords
EMAIL_TYPE_KEYWORDS = {
    # Executive / Leadership
    "ceo":          "CEO",
    "coo":          "COO",
    "cfo":          "CFO",
    "cto":          "CTO",
    "founder":      "Founder",
    "owner":        "Owner",
    "boss":         "Boss/Owner",
    "director":     "Director",
    "president":    "President",
    "vp":           "VP",
    "head":         "Head",
    "chief":        "Chief",
    "manager":      "Manager",
    "mgr":          "Manager",
    "partner":      "Partner",
    "principal":    "Principal",
    # Contact / General
    "info":         "Info",
    "hello":        "General",
    "contact":      "Contact",
    "general":      "General",
    "enquiry":      "Enquiry",
    "enquiries":    "Enquiry",
    "inquiry":      "Inquiry",
    "queries":      "Inquiry",
    "query":        "Inquiry",
    # Sales / Marketing
    "sales":        "Sales",
    "marketing":    "Marketing",
    "promo":        "Marketing",
    "deals":        "Sales",
    "business":     "Business",
    "bd":           "Business Dev",
    # Support / Service
    "support":      "Support",
    "help":         "Support",
    "helpdesk":     "Helpdesk",
    "service":      "Service",
    "care":         "Customer Care",
    "assist":       "Support",
    "customer":     "Customer",
    # HR / Admin
    "hr":           "HR",
    "recruit":      "HR/Recruit",
    "hiring":       "HR/Recruit",
    "jobs":         "HR/Recruit",
    "careers":      "HR/Recruit",
    "admin":        "Admin",
    "office":       "Office",
    "reception":    "Reception",
    "secretary":    "Secretary",
    # Finance / Billing
    "billing":      "Billing",
    "invoice":      "Billing",
    "accounts":     "Accounts",
    "finance":      "Finance",
    "payment":      "Billing",
    # Media / PR
    "media":        "Media/PR",
    "press":        "Press",
    "pr":           "PR",
    "news":         "Media",
    "editor":       "Editor",
    # Operations
    "ops":          "Operations",
    "operations":   "Operations",
    "logistics":    "Logistics",
    "warehouse":    "Warehouse",
    "booking":      "Booking",
    "reservation":  "Reservation",
    "order":        "Orders",
    "orders":       "Orders",
    # Tech
    "tech":         "Tech",
    "it":           "IT",
    "dev":          "Dev",
    "noreply":      "No-Reply",
    "no-reply":     "No-Reply",
    "donotreply":   "No-Reply",
}

def classify_email(email: str) -> str:
    """Classify the role/type of an email address from its local part."""
    local = email.split("@")[0].lower()
    # Strip common separators for matching
    local_clean = re.sub(r"[.\-_+]", "", local)
    # Try full local part first, then parts split by separators
    parts = re.split(r"[.\-_+]", local)
    candidates = [local_clean] + [p for p in parts if p]
    for candidate in candidates:
        for kw, label in EMAIL_TYPE_KEYWORDS.items():
            if candidate == kw or candidate.startswith(kw) or candidate.endswith(kw):
                return label
    return "General"

def extract_emails(text: str) -> tuple:
    """Return (labeled_emails_str, email_types_str).
    labeled_emails_str format: 'CEO: ceo@co.com | Owner: owner@co.com | Contact: info@co.com'
    email_types_str is a comma-separated list of types (kept for backward compat).
    """
    found = EMAIL_RE.findall(text)
    cleaned = [e for e in found if not e.endswith((".png", ".jpg", ".gif", ".svg", ".webp", ".jpeg"))]
    # Deduplicate preserving order
    seen = set()
    unique = []
    for e in cleaned:
        if e.lower() not in seen:
            seen.add(e.lower())
            unique.append(e)
    if not unique:
        return "", ""
    types = [classify_email(e) for e in unique]
    # Build labeled format: "CEO: ceo@co.com | Owner: owner@co.com"
    labeled = " | ".join(f"{t}: {e}" for t, e in zip(types, unique))
    return labeled, ", ".join(types)

def extract_phones(text: str) -> str:
    """Extract potential phone numbers from text with labels if available."""
    # Remove scripts and styles for cleaner context
    clean_text = re.sub(r'<(script|style).*?>.*?</\1>', ' ', text, flags=re.DOTALL | re.IGNORECASE)
    # Replace tags with spaces to keep words separate
    clean_text = re.sub(r'<[^>]+>', ' ', clean_text)
    # Normalize whitespace
    clean_text = re.sub(r'\s+', ' ', clean_text)

    matches = list(PHONE_RE.finditer(clean_text))
    results = []
    seen_digits = set()

    # Keywords to look for near the phone number (before or after)
    KEYWORDS = {
        # Executive / Leadership
        "ceo":          "CEO",
        "coo":          "COO",
        "cfo":          "CFO",
        "cto":          "CTO",
        "founder":      "Founder",
        "owner":        "Owner",
        "boss":         "Owner/Boss",
        "director":     "Director",
        "president":    "President",
        "vp":           "VP",
        "head":         "Head",
        "chief":        "Chief",
        "manager":      "Manager",
        "partner":      "Partner",
        "principal":    "Principal",
        # Contact type
        "mobile":       "Mobile",
        "cell":         "Cell",
        "whatsapp":     "WhatsApp",
        "office":       "Office",
        "work":         "Work",
        "fax":          "Fax",
        "toll":         "Toll-Free",
        "hotline":      "Hotline",
        "helpline":     "Helpline",
        "direct":       "Direct",
        "landline":     "Landline",
        "telephone":    "Telephone",
        # Departments
        "admin":        "Admin",
        "sales":        "Sales",
        "support":      "Support",
        "help":         "Support",
        "service":      "Service",
        "contact":      "Contact",
        "reception":    "Reception",
        "booking":      "Booking",
        "reservation":  "Reservation",
        "hr":           "HR",
        "billing":      "Billing",
        "accounts":     "Accounts",
        "emergency":    "Emergency",
        "after":        "After-Hours",
        "customer":     "Customer",
        "marketing":    "Marketing",
        "logistics":    "Logistics",
        "warehouse":    "Warehouse",
        "technical":    "Technical",
        "tech":         "Tech",
    }

    for m in matches:
        p = m.group(1).strip()
        # Clean digits to deduplicate
        digits = re.sub(r"\D", "", p)
        if not (7 <= len(digits) <= 15):
            continue
        
        if digits in seen_digits:
            continue
        seen_digits.add(digits)

        # Look at context: 50 chars before AND 30 chars after the number
        start_idx = max(0, m.start() - 50)
        end_idx   = min(len(clean_text), m.end() + 30)
        context = clean_text[start_idx:end_idx].lower()
        
        found_label = ""
        # Longest-keyword-first to prefer specific matches (e.g. "whatsapp" over "app")
        for kw, label in sorted(KEYWORDS.items(), key=lambda x: -len(x[0])):
            if kw in context:
                found_label = label
                break
        
        # Always label: use found label or fall back to "Contact"
        label_to_use = found_label if found_label else "Contact"
        results.append(f"{label_to_use}: {p}")
            
    return " | ".join(results)

def check_whatsapp(digits: str) -> bool:
    """
    Check if a phone number (digits only, with country code) is registered on WhatsApp.
    Strategy: GET https://wa.me/<digits> — WhatsApp returns a page with a
    'open a chat' CTA only for valid registered numbers; invalid numbers show
    a generic 'phone number shared via link' error page.
    We look for 'send message' or 'api.whatsapp.com' text in the response body.
    Falls back to False on any network error.
    """
    if not digits or len(digits) < 7:
        return False
    # Strip leading zeros if no + prefix assumed — try both with and without country hint
    url = f"https://wa.me/{digits}"
    try:
        resp = requests.get(url, timeout=8, allow_redirects=True,
                            headers={"User-Agent": "Mozilla/5.0"})
        body = resp.text.lower()
        # Valid WA number pages contain these markers; invalid ones do not
        if ("api.whatsapp.com" in body or
                "send message" in body or
                "open whatsapp" in body or
                "wa.me/send" in body):
            return True
    except Exception:
        pass
    return False


def annotate_whatsapp(phone_str: str) -> tuple[str, str]:
    """
    Given the full labeled phone string (e.g. 'Contact: +923001234567 | Office: +9251111222'),
    check each number against WhatsApp and:
      - Append ' [WA✓]' to numbers confirmed on WhatsApp
      - Return (annotated_phone_str, wa_links_str)
        where wa_links_str is a comma-separated list of wa.me links for confirmed numbers.
    """
    if not phone_str:
        return phone_str, ""

    parts = phone_str.split(" | ")
    annotated = []
    wa_links = []

    for part in parts:
        part = part.strip()
        if not part:
            continue
        # Extract just the digits from this entry
        digits = re.sub(r"\D", "", part)
        is_wa = False
        if digits and len(digits) >= 7:
            is_wa = check_whatsapp(digits)
        if is_wa:
            annotated.append(f"{part} [WA✓]")
            wa_links.append(f"https://wa.me/{digits}")
        else:
            annotated.append(part)

    return " | ".join(annotated), ", ".join(wa_links)


def extract_social_links(text: str) -> dict:
    """Returns dict with one best URL per platform."""
    result = {}
    for platform, pat in SOCIAL_PATTERNS.items():
        matches = [m.group(0) for m in pat.finditer(text)]
        # Deduplicate and take first clean match
        seen = set()
        unique = []
        for m in matches:
            base = m.rstrip("/")
            if base not in seen:
                seen.add(base)
                unique.append(base)
        if unique:
            result[platform] = unique[0]
    return result


# ─── Owner / Founder Contact Extraction ─────────────────────────────────────

OWNER_KEYWORDS = ["owner", "founder", "ceo", "director", "president", "principal",
                  "proprietor", "chairman", "managing director", "md ", "managing partner"]

def extract_owner_contacts(html: str) -> tuple[str, str]:
    """
    Scan HTML for emails/phones near owner/founder/CEO context clues.
    Returns (owner_email_str, owner_phone_str).
    """
    text = re.sub(r'<[^>]+>', ' ', html)
    text = re.sub(r'\s+', ' ', text)
    lower = text.lower()

    owner_emails = []
    owner_phones = []

    # ── Owner emails: email whose local part contains an owner keyword ──
    for email in EMAIL_RE.findall(text):
        if email.endswith((".png", ".jpg", ".gif", ".svg", ".webp")):
            continue
        local = email.split("@")[0].lower()
        classified = classify_email(email)
        if classified in ("CEO", "Founder", "Owner", "Boss/Owner", "Director",
                          "President", "VP", "Head", "Chief", "Principal", "Partner", "Manager"):
            if email not in owner_emails:
                owner_emails.append(f"{classified}: {email}")

    # ── Emails near owner keywords in surrounding text ──
    for kw in OWNER_KEYWORDS:
        idx = 0
        while True:
            pos = lower.find(kw, idx)
            if pos == -1:
                break
            idx = pos + 1
            window = text[max(0, pos - 20):pos + 300]
            for email in EMAIL_RE.findall(window):
                if email.endswith((".png", ".jpg", ".gif", ".svg", ".webp")):
                    continue
                entry = f"Owner-area: {email}"
                if entry not in owner_emails and not any(email in e for e in owner_emails):
                    owner_emails.append(entry)

    # ── Phones near owner keywords ──
    for kw in OWNER_KEYWORDS:
        idx = 0
        while True:
            pos = lower.find(kw, idx)
            if pos == -1:
                break
            idx = pos + 1
            window = text[max(0, pos - 10):pos + 200]
            for m in PHONE_RE.finditer(window):
                p = m.group(1).strip()
                digits = re.sub(r"\D", "", p)
                if 7 <= len(digits) <= 15:
                    entry = f"Owner: {p}"
                    if not any(digits in re.sub(r"\D","",e) for e in owner_phones):
                        owner_phones.append(entry)

    return " | ".join(owner_emails[:5]), " | ".join(owner_phones[:3])


def scrape_owner_pages(driver, base_url: str) -> tuple[str, str]:
    """
    Visit pages commonly containing owner/team info and extract owner contacts.
    Returns (owner_email_str, owner_phone_str).
    """
    owner_pages = ["/team", "/our-team", "/staff", "/about", "/about-us",
                   "/leadership", "/management", "/people", "/founders"]
    all_html = ""
    base = base_url.rstrip("/")
    for sub in owner_pages:
        try:
            driver.get(base + sub)
            human_delay(0.8, 1.6)
            src = driver.page_source
            if "404" not in driver.title.lower() and len(src) > 300:
                all_html += " " + src
        except Exception:
            pass
    if not all_html:
        return "", ""
    return extract_owner_contacts(all_html)


def build_alt_contact(biz) -> str:
    """
    When no email is found, build a list of alternative contact sources.
    Includes social pages, Google search links, and LinkedIn people search.
    """
    sources = []
    name_enc = quote_plus(biz.name)
    addr_enc = quote_plus(biz.address[:40]) if biz.address else ""

    if biz.facebook:
        sources.append(f"Facebook: {biz.facebook}")
    if biz.instagram:
        sources.append(f"Instagram: {biz.instagram}")
    if biz.linkedin:
        sources.append(f"LinkedIn: {biz.linkedin}")
    if biz.twitter:
        sources.append(f"Twitter/X: {biz.twitter}")
    if biz.youtube:
        sources.append(f"YouTube: {biz.youtube}")

    # Google search for owner/contact email
    g_contact = f"https://www.google.com/search?q={name_enc}+{addr_enc}+contact+email"
    sources.append(f"Google Search (contact): {g_contact}")

    # LinkedIn people search for owner
    li_people = f"https://www.linkedin.com/search/results/people/?keywords={name_enc}+owner"
    sources.append(f"LinkedIn People Search: {li_people}")

    # Hunter.io (domain-based email finder) if website available
    if biz.website:
        try:
            from urllib.parse import urlparse
            domain = urlparse(biz.website).netloc.lstrip("www.")
            if domain:
                sources.append(f"Hunter.io (email finder): https://hunter.io/domain-search/{domain}")
        except Exception:
            pass

    return " | ".join(sources)




def scrape_ads_for_numbers(driver, name: str, website: str, status_cb=None) -> str:
    """
    Search Facebook Ad Library and Google Ads Transparency Center for the business
    and extract any phone numbers found in the ad copies or library pages.
    """
    found_phones = []
    
    # 1. FB / Insta Ad Library
    if name:
        name_enc = quote_plus(name)
        fb_url = f"https://www.facebook.com/ads/library/?active_status=all&ad_type=all&country=ALL&q={name_enc}"
        try:
            if status_cb: status_cb("Checking Facebook/Insta Ads Library...")
            driver.get(fb_url)
            human_delay(2.0, 3.5)
            driver.execute_script("window.scrollBy(0, 800);")
            human_delay(1.0, 2.0)
            fb_text = driver.page_source
            phones = extract_phones(fb_text)
            if phones:
                for p in phones.split(" | "):
                    if p:
                        found_phones.append(f"FB/Insta Ads: {p.split(': ')[-1] if ': ' in p else p}")
        except Exception as e:
            logger.warning(f"Failed to scrape FB Ads for {name}: {e}")

    # 2. Google Ads Transparency Center
    if website:
        try:
            from urllib.parse import urlparse
            domain = urlparse(website).netloc.lstrip("www.")
            if domain:
                if status_cb: status_cb("Checking Google Ads Transparency Center...")
                domain_enc = quote_plus(domain)
                g_url = f"https://adstransparency.google.com/?region=any&domain={domain_enc}"
                driver.get(g_url)
                human_delay(2.0, 3.5)
                driver.execute_script("window.scrollBy(0, 800);")
                human_delay(1.0, 2.0)
                g_text = driver.page_source
                phones = extract_phones(g_text)
                if phones:
                    for p in phones.split(" | "):
                        if p:
                            found_phones.append(f"Google Ads: {p.split(': ')[-1] if ': ' in p else p}")
        except Exception as e:
            logger.warning(f"Failed to scrape Google Ads for {website}: {e}")
            
    # Deduplicate by digits
    unique = []
    seen = set()
    for p in found_phones:
        digits = re.sub(r"\D", "", p)
        if len(digits) >= 7 and digits not in seen:
            seen.add(digits)
            unique.append(p)
            
    return " | ".join(unique)


def scrape_meta_ads_bulk(driver, industry: str, location: str, max_scrolls: int = 5, status_cb=None) -> list:
    """
    Search FB Ad Library for the generic industry + location query,
    scroll to load ads, extract phone numbers and the surrounding text (info),
    and return a list of dicts.
    """
    query = quote_plus(f"{industry} {location}")
    url = f"https://www.facebook.com/ads/library/?active_status=all&ad_type=all&country=ALL&q={query}"
    
    if status_cb:
        status_cb(f"Opening Meta Ads Library for generic query: {industry} {location}")
        
    try:
        driver.get(url)
        human_delay(3, 5)
        
        # Scroll to load ads
        for i in range(max_scrolls):
            if status_cb:
                status_cb(f"Scrolling Meta Ads Library (Scroll {i+1}/{max_scrolls})...")
            driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
            human_delay(2, 3)
            
        page_text = driver.page_source
        clean_text = re.sub(r'<[^>]+>', ' ', page_text)
        clean_text = re.sub(r'\s+', ' ', clean_text)
        
        matches = list(PHONE_RE.finditer(clean_text))
        results = []
        seen_digits = set()
        
        for m in matches:
            p = m.group(1).strip()
            digits = re.sub(r"\D", "", p)
            if not (7 <= len(digits) <= 15):
                continue
            if digits in seen_digits:
                continue
            seen_digits.add(digits)
            
            # Extract info/context
            start_idx = max(0, m.start() - 100)
            end_idx = min(len(clean_text), m.end() + 100)
            context = clean_text[start_idx:end_idx].strip()
            
            # WhatsApp Check
            wa_link = ""
            if check_whatsapp(digits):
                wa_link = f"https://wa.me/{digits}"
                p += " [WA✓]"
                
            results.append({
                "Phone": p,
                "WhatsApp Link": wa_link,
                "Context Info": context,
                "Query": f"{industry} {location}",
                "Source URL": url
            })
            
        return results
    except Exception as e:
        logger.error(f"Failed to scrape bulk Meta Ads: {e}")
        return []


def scrape_website(driver, url: str) -> tuple:
    """
    Visit a business website and extract email + social links + phones.
    Also attempts to visit /contact, /about, /contact-us sub-pages.
    Returns (labeled_emails_str, email_types_str, socials_dict, labeled_phones_str).
    """
    if not url or not url.startswith("http"):
        return "", "", {}, ""
    if is_aggregator(url):
        logger.info("Skipping aggregator site: %s", url)
        return "", "", {}, ""

    all_html = ""

    def fetch_page(page_url):
        nonlocal all_html
        try:
            driver.get(page_url)
            human_delay(1.2, 2.5)
            all_html += " " + driver.page_source
        except Exception as exc:
            logger.warning("Page fetch failed for %s: %s", page_url, exc)

    try:
        fetch_page(url)
        # Try sub-pages that commonly have contact info
        base = url.rstrip("/")
        for sub in ["/contact", "/contact-us", "/about", "/about-us", "/reach-us", "/get-in-touch"]:
            sub_url = base + sub
            try:
                driver.get(sub_url)
                human_delay(0.8, 1.8)
                page_src = driver.page_source
                # Only keep if it's a real page (not a 404)
                if "404" not in driver.title.lower() and len(page_src) > 500:
                    all_html += " " + page_src
            except Exception:
                pass

        emails, email_types = extract_emails(all_html)
        socials = extract_social_links(all_html)
        phones = extract_phones(all_html)

        # Also check owner-specific pages for owner/founder contacts
        owner_email, owner_phone = scrape_owner_pages(driver, url)

        return emails, email_types, socials, phones, owner_email, owner_phone
    except Exception as exc:
        logger.warning("Website scrape failed for %s: %s", url, exc)
        return "", "", {}, "", "", ""


# ─── Google Maps Scraper ─────────────────────────────────────────────────────

MAPS_BASE = "https://www.google.com/maps/search/"

SELECTORS = {
    "results_panel": '[role="feed"]',
    "listing_item": 'a[href*="/maps/place/"]',
    "name":         'h1.DUwDvf, h1[class*="fontHeadlineLarge"]',
    "address":      '[data-item-id="address"] .Io6YTe, button[data-item-id="address"]',
    "phone":        '[data-item-id^="phone"] .Io6YTe, button[data-tooltip="Copy phone number"]',
    "website":      'a[data-item-id="authority"]',
    "rating":       'div.F7nice span[aria-hidden="true"]',
    "reviews":      'div.F7nice span[aria-label*="review"]',
    "category":     'button.DkEaL, span.mgr77e button',
}


class MapsScraper:
    def __init__(self, headless: bool = True):
        self.driver = create_driver(headless=headless)
        self._stop_flag = False

    def stop(self):
        self._stop_flag = True

    def close(self):
        try:
            self.driver.quit()
        except Exception:
            pass

    # ── Search & Collect Listing URLs ────────────────────────────────────────

    def search(self, industry: str, location: str, max_results: int = 20,
               progress_cb=None, status_cb=None) -> list[Business]:
        query = f"{industry} in {location}"
        encoded = quote_plus(query)
        url = f"{MAPS_BASE}{encoded}"

        if status_cb:
            status_cb(f"Opening Google Maps: {query}")

        try:
            self.driver.get(url)
            human_delay(2, 4)
        except Exception as exc:
            logger.error("Failed to load Google Maps: %s", exc)
            return []

        self._dismiss_popups()
        listing_urls = self._collect_listings(max_results, status_cb)

        if not listing_urls:
            if status_cb:
                status_cb("No listings found. Try different search terms.")
            return []

        businesses: list[Business] = []
        total = len(listing_urls)

        for idx, maps_url in enumerate(listing_urls, 1):
            if self._stop_flag:
                if status_cb:
                    status_cb("Stopped by user.")
                break

            if status_cb:
                status_cb(f"Scraping ({idx}/{total}): opening listing…")

            biz = self._scrape_listing(maps_url, status_cb)
            if biz:
                businesses.append(biz)

            if progress_cb:
                progress_cb(idx, total)

            human_delay(1.0, 2.5)

        # Remove duplicates by name
        seen = set()
        unique = []
        for b in businesses:
            key = b.name.strip().lower()
            if key and key not in seen:
                seen.add(key)
                unique.append(b)

        if status_cb:
            status_cb(f"Done. {len(unique)} businesses scraped.")

        return unique

    # ── Collect Listing Links from Search Results ────────────────────────────

    def _collect_listings(self, max_results: int, status_cb=None) -> list[str]:
        urls: list[str] = []
        wait = WebDriverWait(self.driver, 15)

        try:
            panel = wait.until(
                EC.presence_of_element_located((By.CSS_SELECTOR, SELECTORS["results_panel"]))
            )
        except TimeoutException:
            logger.warning("Results panel not found; trying alternative approach")
            return self._collect_from_search_page(max_results)

        prev_count = 0
        stall_count = 0
        max_stalls = 5

        while len(urls) < max_results and stall_count < max_stalls:
            if self._stop_flag:
                break

            anchors = self.driver.find_elements(By.CSS_SELECTOR, SELECTORS["listing_item"])
            for a in anchors:
                href = a.get_attribute("href") or ""
                if "/maps/place/" in href and href not in urls:
                    urls.append(href)
                if len(urls) >= max_results:
                    break

            if status_cb:
                status_cb(f"Found {len(urls)} listings so far, scrolling…")

            self.driver.execute_script("arguments[0].scrollTop += 600;", panel)
            human_delay(1.2, 2.2)

            if "You've reached the end of the list" in self.driver.page_source:
                break

            if len(urls) == prev_count:
                stall_count += 1
            else:
                stall_count = 0
            prev_count = len(urls)

        return urls[:max_results]

    def _collect_from_search_page(self, max_results: int) -> list[str]:
        html = self.driver.page_source
        pattern = re.compile(r'href="(/maps/place/[^"]+)"')
        found = pattern.findall(html)
        base = "https://www.google.com"
        urls = list(dict.fromkeys(base + u for u in found))
        return urls[:max_results]

    # ── Scrape Individual Listing ────────────────────────────────────────────

    def _scrape_listing(self, maps_url: str, status_cb=None) -> Optional[Business]:
        try:
            self.driver.get(maps_url)
            human_delay(1.8, 3.2)
        except TimeoutException:
            logger.warning("Timeout loading listing: %s", maps_url)
            return None
        except WebDriverException as exc:
            logger.warning("WebDriver error on listing: %s", exc)
            return None

        try:
            WebDriverWait(self.driver, 10).until(
                EC.presence_of_element_located((By.CSS_SELECTOR, SELECTORS["name"]))
            )
        except TimeoutException:
            logger.warning("Name element not found at %s", maps_url)
            return None

        human_scroll(self.driver, steps=2)

        html = self.driver.page_source
        soup = BeautifulSoup(html, "html.parser")

        biz = Business()
        biz.maps_link = self.driver.current_url
        biz.name      = self._soup_text(soup, SELECTORS["name"])
        biz.address   = self._get_data_item(soup, "address")
        
        # Get primary phone from official field
        primary_phone = self._get_data_item(soup, "phone")
        # Search all text in the listing for other numbers (e.g. in description)
        listing_text = soup.get_text(separator=" ")
        other_phones_str = extract_phones(listing_text)
        
        all_found = []
        if primary_phone:
            all_found.append(primary_phone)
        
        if other_phones_str:
            for p in other_phones_str.split(" | "):
                p_digits = re.sub(r"\D", "", p)
                if p_digits and not any(re.sub(r"\D", "", existing) == p_digits for existing in all_found):
                    all_found.append(p)
        
        biz.phone = " | ".join(all_found)
        biz.website   = self._get_website(soup)
        biz.rating    = self._soup_text(soup, SELECTORS["rating"])

        rev_el = soup.select_one(SELECTORS["reviews"])
        if rev_el:
            aria = rev_el.get("aria-label", "")
            nums = re.findall(r"[\d,]+", aria)
            biz.reviews = nums[0].replace(",", "") if nums else ""

        biz.category = self._soup_text(soup, SELECTORS["category"])

        if biz.website:
            if status_cb:
                status_cb(f"Visiting website: {biz.website[:50]}…")
            web_email, web_email_type, socials, web_phone, owner_email, owner_phone = scrape_website(self.driver, biz.website)
            
            biz.email = web_email
            biz.email_type = web_email_type
            biz.owner_email = owner_email
            biz.owner_phone = owner_phone
            
            # Merge phones: Keep Maps phone as primary if it's there, then add website phones
            all_phones = []
            if biz.phone:
                all_phones.append(biz.phone)
            
            if web_phone:
                # web_phone is already a " | " separated string
                for wp in web_phone.split(" | "):
                    # Check if digits already exist in all_phones
                    wp_digits = re.sub(r"\D", "", wp)
                    if not any(re.sub(r"\D", "", existing) == wp_digits for existing in all_phones):
                        all_phones.append(wp)
            
            biz.phone = " | ".join(all_phones)
            # Derive phone_type summary from labeled entries (every entry is now labeled)
            type_labels = []
            for ph in all_phones:
                if ": " in ph:
                    lbl = ph.split(": ")[0]
                    if lbl not in type_labels:
                        type_labels.append(lbl)
            biz.phone_type = ", ".join(type_labels) if type_labels else "Contact"

            # ── WhatsApp check ────────────────────────────────────────────────
            if status_cb:
                status_cb("Checking WhatsApp availability for phone numbers…")
            biz.phone, biz.whatsapp_numbers = annotate_whatsapp(biz.phone)
            
            biz.facebook   = socials.get("facebook", "")
            biz.instagram  = socials.get("instagram", "")
            biz.twitter    = socials.get("twitter", "")
            biz.linkedin   = socials.get("linkedin", "")
            biz.youtube    = socials.get("youtube", "")
            try:
                self.driver.back()
                human_delay(0.8, 1.5)
            except Exception:
                pass

        else:
            # No website — still check WhatsApp for the Maps-sourced phone
            if biz.phone:
                if status_cb:
                    status_cb("Checking WhatsApp availability for phone numbers…")
                biz.phone, biz.whatsapp_numbers = annotate_whatsapp(biz.phone)

        # Build alt_contact if no email was found (regardless of website presence)
        if not biz.email and not biz.owner_email:
            biz.alt_contact = build_alt_contact(biz)
            
        # Look for numbers in ads
        biz.ads_phones = scrape_ads_for_numbers(self.driver, biz.name, biz.website, status_cb)

        return biz


    def search_by_image(self, image_path: str, max_results: int = 20,
                        progress_cb=None, status_cb=None) -> list:
        """
        Upload an image to Google Lens / Maps image search,
        then scrape results from the resulting page.
        """
        if status_cb:
            status_cb("Opening Google Maps for image search…")
        try:
            self.driver.get("https://www.google.com/maps")
            human_delay(2, 3)
            self._dismiss_popups()
            try:
                # Try to find the Lens/Image search button
                lens_btn = WebDriverWait(self.driver, 8).until(
                    EC.element_to_be_clickable((By.XPATH,
                        '//*[@aria-label="Search by image" or @data-tooltip="Search by image" or contains(@class,"searchbyimage")]'
                    ))
                )
                lens_btn.click()
                human_delay(1, 2)
            except TimeoutException:
                # Fallback: use Google Lens directly
                self.driver.get("https://lens.google.com/upload")
                human_delay(2, 3)

            file_inputs = self.driver.find_elements(By.CSS_SELECTOR, 'input[type="file"]')
            if not file_inputs:
                if status_cb:
                    status_cb("⚠️ Image upload not available. Try text search.")
                return []
            
            file_inputs[0].send_keys(os.path.abspath(image_path))
            human_delay(3, 5)
            
            if status_cb:
                status_cb("Image uploaded — collecting results…")

            listing_urls = self._collect_listings(max_results, status_cb)
            if not listing_urls:
                listing_urls = self._collect_from_search_page(max_results)

            businesses = []
            total = len(listing_urls)
            for idx, maps_url in enumerate(listing_urls, 1):
                if self._stop_flag:
                    break
                if status_cb:
                    status_cb(f"Scraping ({idx}/{total})…")
                biz = self._scrape_listing(maps_url, status_cb)
                if biz:
                    businesses.append(biz)
                if progress_cb:
                    progress_cb(idx, total)
                human_delay(1.0, 2.5)
            return businesses
        except Exception as e:
            if status_cb:
                status_cb(f"Image search error: {e}")
            return []

    # ── DOM Helpers ──────────────────────────────────────────────────────────

    def _soup_text(self, soup: BeautifulSoup, selector: str) -> str:
        el = soup.select_one(selector)
        return el.get_text(strip=True) if el else ""

    def _get_data_item(self, soup: BeautifulSoup, item_id: str) -> str:
        # Check buttons with data-item-id
        btn = soup.find("button", attrs={"data-item-id": lambda v: v and item_id in v})
        if btn:
            text = btn.get_text(strip=True)
            if text:
                return text
        
        # Check specific aria-labels or tooltips if it's a phone
        if item_id == "phone":
            phone_el = soup.select_one('button[data-tooltip="Copy phone number"], [aria-label*="Phone"]')
            if phone_el:
                text = phone_el.get_text(strip=True)
                if text: return text
                label = phone_el.get("aria-label", "")
                if ":" in label: return label.split(":")[-1].strip()

        # Check standard data-item-id spans
        span = soup.select_one(f'[data-item-id="{item_id}"] .Io6YTe')
        return span.get_text(strip=True) if span else ""

    def _get_website(self, soup: BeautifulSoup) -> str:
        a = soup.select_one('a[data-item-id="authority"]')
        if a and a.get("href"):
            href = a["href"]
            if not is_aggregator(href):
                return href
        for a in soup.find_all("a", href=True):
            href = a["href"]
            if href.startswith("http") and "google.com" not in href and "maps" not in href:
                if not is_aggregator(href):
                    return href
        return ""

    def _dismiss_popups(self):
        dismiss_texts = ["Accept all", "Reject all", "I agree", "Accept"]
        for text in dismiss_texts:
            try:
                btn = self.driver.find_element(
                    By.XPATH, f"//button[contains(., '{text}')]"
                )
                btn.click()
                human_delay(0.5, 1.0)
                break
            except NoSuchElementException:
                continue
            except Exception:
                continue


# ─── GUI Implementation ──────────────────────────────────────────────────────

import customtkinter as ctk
import os
import shutil
from tkinter import messagebox, filedialog
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter




class ScraperApp(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("Business Data Scraper - Google Maps")
        self.geometry("760x620")
        ctk.set_appearance_mode("Dark")
        ctk.set_default_color_theme("blue")

        self.scraper = None
        self.is_running = False
        self.current_results = []
        self.image_path = None

        self._build_ui()

    # ── UI ────────────────────────────────────────────────────────────────────

    def _build_ui(self):
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(4, weight=1)

        # Title
        ctk.CTkLabel(self, text="Google Maps Business Scraper",
                     font=ctk.CTkFont(size=24, weight="bold")
                     ).grid(row=0, column=0, padx=20, pady=(20, 10))

        # ── Search Mode Tabs ──────────────────────────────────────────────────
        self.tab_frame = ctk.CTkFrame(self)
        self.tab_frame.grid(row=1, column=0, padx=20, pady=(0, 6), sticky="ew")
        self.tab_frame.grid_columnconfigure((0, 1), weight=1)

        self.mode_var = ctk.StringVar(value="text")

        self.text_tab = ctk.CTkButton(
            self.tab_frame, text="🔍 Text Search",
            command=lambda: self._switch_mode("text"),
            fg_color="#1f538d", hover_color="#14375e"
        )
        self.text_tab.grid(row=0, column=0, padx=6, pady=8, sticky="ew")

        self.img_tab = ctk.CTkButton(
            self.tab_frame, text="🖼 Image Search",
            command=lambda: self._switch_mode("image"),
            fg_color="#333", hover_color="#444"
        )
        self.img_tab.grid(row=0, column=1, padx=6, pady=8, sticky="ew")

        # ── Text Search Frame ─────────────────────────────────────────────────
        self.text_frame = ctk.CTkFrame(self)
        self.text_frame.grid(row=2, column=0, padx=20, pady=4, sticky="ew")
        self.text_frame.grid_columnconfigure((0, 1), weight=1)

        ctk.CTkLabel(self.text_frame, text="Industry (e.g. Restaurants)"
                     ).grid(row=0, column=0, padx=10, pady=(10, 0), sticky="w")
        self.industry_entry = ctk.CTkEntry(self.text_frame, placeholder_text="e.g. Pizza")
        self.industry_entry.grid(row=1, column=0, padx=10, pady=(0, 10), sticky="ew")

        ctk.CTkLabel(self.text_frame, text="Location (city or country)"
                     ).grid(row=0, column=1, padx=10, pady=(10, 0), sticky="w")
        self.location_entry = ctk.CTkEntry(self.text_frame, placeholder_text="e.g. New York or Pakistan")
        self.location_entry.grid(row=1, column=1, padx=10, pady=(0, 10), sticky="ew")

        # ── Image Search Frame ────────────────────────────────────────────────
        self.image_frame = ctk.CTkFrame(self)
        # Not gridded initially

        ctk.CTkLabel(self.image_frame,
                     text="Upload JPG/PNG to search Google Maps by image:",
                     font=ctk.CTkFont(size=13)
                     ).grid(row=0, column=0, columnspan=2, padx=12, pady=(10, 4), sticky="w")

        self.img_path_label = ctk.CTkLabel(self.image_frame,
                                            text="No image selected",
                                            text_color="gray")
        self.img_path_label.grid(row=1, column=0, padx=12, pady=(0, 8), sticky="w")

        ctk.CTkButton(self.image_frame, text="📁 Browse Image",
                      command=self._browse_image, width=140
                      ).grid(row=1, column=1, padx=12, pady=(0, 8), sticky="e")

        # ── Options Row ───────────────────────────────────────────────────────
        self.options_frame = ctk.CTkFrame(self)
        self.options_frame.grid(row=3, column=0, padx=20, pady=6, sticky="ew")
        self.options_frame.grid_columnconfigure((0, 1, 2, 3), weight=1)

        ctk.CTkLabel(self.options_frame, text="Max Results"
                     ).grid(row=0, column=0, padx=10, pady=(10, 0), sticky="w")
        self.limit_entry = ctk.CTkEntry(self.options_frame, width=80)
        self.limit_entry.insert(0, "20")
        self.limit_entry.grid(row=1, column=0, padx=10, pady=(0, 10), sticky="w")

        self.headless_var = ctk.BooleanVar(value=False)
        ctk.CTkCheckBox(self.options_frame, text="Headless Mode",
                        variable=self.headless_var
                        ).grid(row=1, column=1, padx=10, pady=(0, 10))

        self.start_btn = ctk.CTkButton(self.options_frame, text="Start Scraping",
                                       command=self.start_scraping)
        self.start_btn.grid(row=1, column=2, padx=10, pady=(0, 10), sticky="e")

        self.export_btn = ctk.CTkButton(
            self.options_frame, text="Export to Excel",
            command=self.export_data,
            fg_color="#27ae60", hover_color="#219150",
            state="disabled"
        )
        self.export_btn.grid(row=1, column=3, padx=10, pady=(0, 10), sticky="e")

        # ── Log + Progress ────────────────────────────────────────────────────
        self.log_text = ctk.CTkTextbox(self)
        self.log_text.grid(row=4, column=0, padx=20, pady=6, sticky="nsew")

        self.progress_bar = ctk.CTkProgressBar(self)
        self.progress_bar.grid(row=5, column=0, padx=20, pady=(0, 16), sticky="ew")
        self.progress_bar.set(0)

    def _switch_mode(self, mode):
        self.mode_var.set(mode)
        if mode == "text":
            self.text_frame.grid(row=2, column=0, padx=20, pady=4, sticky="ew")
            self.image_frame.grid_remove()
            self.text_tab.configure(fg_color="#1f538d")
            self.img_tab.configure(fg_color="#333")
        else:
            self.image_frame.grid(row=2, column=0, padx=20, pady=4, sticky="ew")
            self.text_frame.grid_remove()
            self.img_tab.configure(fg_color="#1f538d")
            self.text_tab.configure(fg_color="#333")

    def _browse_image(self):
        path = filedialog.askopenfilename(
            filetypes=[("Image Files", "*.jpg *.jpeg *.png *.webp")]
        )
        if path:
            self.image_path = path
            self.img_path_label.configure(
                text=os.path.basename(path), text_color="white"
            )

    # ── Logging / Progress ────────────────────────────────────────────────────

    def log(self, message: str):
        self.log_text.insert("end", f"[{time.strftime('%H:%M:%S')}] {message}\n")
        self.log_text.see("end")

    def update_progress(self, current, total):
        self.progress_bar.set(current / total)

    # ── Scraping Control ──────────────────────────────────────────────────────

    def start_scraping(self):
        if self.is_running:
            if self.scraper:
                self.scraper.stop()
            self.start_btn.configure(text="Start Scraping")
            self.is_running = False
            return

        try:
            limit = int(self.limit_entry.get().strip())
        except ValueError:
            messagebox.showerror("Error", "Max results must be a number")
            return

        mode = self.mode_var.get()

        if mode == "text":
            industry = self.industry_entry.get().strip()
            location = self.location_entry.get().strip()
            if not industry or not location:
                messagebox.showerror("Error", "Please enter both Industry and Location")
                return
            args = ("text", industry, location, limit)

        else:  # image mode
            if not self.image_path or not os.path.exists(self.image_path):
                messagebox.showerror("Error", "Please select a valid image file first.")
                return
            args = ("image", self.image_path, None, limit)

        self.is_running = True
        self.start_btn.configure(text="Stop Scraping", fg_color="red", hover_color="#8B0000")
        self.export_btn.configure(state="disabled")
        self.log_text.delete("1.0", "end")
        self.progress_bar.set(0)
        self.current_results = []

        threading.Thread(target=self.run_scraper, args=args, daemon=True).start()

    def run_scraper(self, mode, arg1, arg2, limit):
        self.log(f"Initializing scraper (Headless: {self.headless_var.get()})")
        try:
            self.scraper = MapsScraper(headless=self.headless_var.get())

            if mode == "text":
                industry  = arg1
                location  = arg2
                cities    = get_cities_for_country(location)

                if cities:
                    # ── Country mode: search each city and aggregate ───────────
                    self.log(f"'{location}' detected as a country. Will search {len(cities)} cities: {', '.join(cities)}")
                    all_results: list[Business] = []
                    seen_names: set[str] = set()

                    for city_idx, city in enumerate(cities, 1):
                        if self.scraper._stop_flag:
                            self.log("Stopped by user.")
                            break
                        self.log(f"── City {city_idx}/{len(cities)}: {city} ──")
                        city_results = self.scraper.search(
                            industry, city,
                            max_results=limit,
                            progress_cb=lambda cur, tot, ci=city_idx, n=len(cities): self.update_progress(
                                (ci - 1) * tot + cur, n * tot
                            ),
                            status_cb=self.log,
                        )
                        # Deduplicate across cities by business name
                        for biz in city_results:
                            key = biz.name.strip().lower()
                            if key and key not in seen_names:
                                seen_names.add(key)
                                all_results.append(biz)

                        self.log(f"City '{city}' done — {len(city_results)} found, {len(all_results)} total so far.")

                    self.current_results = all_results

                else:
                    # ── Normal city/region search ─────────────────────────────
                    self.current_results = self.scraper.search(
                        industry, location, max_results=limit,
                        progress_cb=self.update_progress,
                        status_cb=self.log,
                    )
            else:
                self.current_results = self.scraper.search_by_image(
                    arg1, max_results=limit,
                    progress_cb=self.update_progress,
                    status_cb=self.log,
                )

            # ── Generic Meta Ads Library Scraping ──
            if mode == "text" and industry and location and not self.scraper._stop_flag:
                self.log("Starting bulk Meta Ads Library scrape for the same Industry & Location...")
                self.current_meta_results = scrape_meta_ads_bulk(self.scraper.driver, industry, location, max_scrolls=5, status_cb=self.log)
                if self.current_meta_results:
                    self.log(f"Found {len(self.current_meta_results)} generic numbers from Meta Ads Library.")
            else:
                self.current_meta_results = []

            if self.current_results or getattr(self, "current_meta_results", []):
                self.export_btn.configure(state="normal")
                self.log(f"Done. Ready for export.")
            else:
                self.log("No data collected.")

        except Exception as e:
            self.log(f"ERROR: {str(e)}")
            messagebox.showerror("Scraper Error", str(e))
        finally:
            if self.scraper:
                self.scraper.close()
            self.is_running = False
            self.start_btn.configure(
                text="Start Scraping",
                fg_color=["#3a7ebf", "#1f538d"],
                hover_color=["#325882", "#14375e"]
            )

    # ── Export ────────────────────────────────────────────────────────────────

    def export_data(self):
        if not self.current_results and not getattr(self, "current_meta_results", []):
            messagebox.showwarning("Warning", "No data to export!")
            return
        self.save_results(self.current_results, getattr(self, "current_meta_results", []))

    def save_results(self, businesses, meta_results=None):
        file_path = filedialog.asksaveasfilename(
            defaultextension=".xlsx",
            filetypes=[("Excel files", "*.xlsx"), ("CSV files", "*.csv")],
            initialfile="google_maps_results.xlsx"
        )
        if not file_path:
            self.log("Save cancelled.")
            return

        if file_path.endswith(".csv"):
            if businesses:
                rows = []
                for b in businesses:
                    row = {
                        "Name": b.name, "Address": b.address,
                        "Phone / Contact": b.phone,
                        "WhatsApp Numbers": b.whatsapp_numbers,
                        "Website": b.website if b.website else "No Website",
                        "Email (Labeled)": b.email,
                        "Owner Email": b.owner_email,
                        "Owner Phone": b.owner_phone,
                        "Ads Phones (FB/Insta/Google)": b.ads_phones,
                        "Alt Contact Sources": b.alt_contact,
                        "Rating": b.rating,
                        "Reviews": b.reviews, "Category": b.category,
                        "Maps Link": b.maps_link,
                        "Facebook": b.facebook, "Instagram": b.instagram,
                        "Twitter/X": b.twitter, "LinkedIn": b.linkedin,
                        "YouTube": b.youtube,
                    }
                    rows.append(row)
                pd.DataFrame(rows).to_csv(file_path, index=False, encoding="utf-8-sig")
                self.log(f"Saved {len(businesses)} Maps results to {os.path.basename(file_path)}")
            
            if meta_results:
                meta_path = file_path.replace(".csv", "_meta_ads.csv")
                pd.DataFrame(meta_results).to_csv(meta_path, index=False, encoding="utf-8-sig")
                self.log(f"Saved {len(meta_results)} Meta Ads results to {os.path.basename(meta_path)}")
                
            messagebox.showinfo("Success", "Saved leads successfully!")
            return

        # ── Excel with clickable hyperlinks ──────────────────────────────────
        wb = Workbook()
        ws = wb.active
        ws.title = "Results"

        HEADERS = [
            "No.", "Name", "Address", "Phone / Contact", "WhatsApp Numbers",
            "Website", "Email (Labeled)", "Owner Email", "Owner Phone",
            "Ads Phones (FB/Insta/Google)", "Alt Contact Sources",
            "Facebook", "Instagram", "Twitter/X", "LinkedIn", "YouTube",
            "Rating", "Reviews", "Category", "Maps Link"
        ]

        # Header row style
        hdr_fill = PatternFill("solid", fgColor="1F538D")
        hdr_font = Font(bold=True, color="FFFFFF", size=11)
        for col_idx, hdr in enumerate(HEADERS, 1):
            cell = ws.cell(row=1, column=col_idx, value=hdr)
            cell.fill = hdr_fill
            cell.font = hdr_font
            cell.alignment = Alignment(horizontal="center", vertical="center")

        link_font   = Font(color="0563C1", underline="single")
        normal_font = Font(name="Calibri", size=10)
        phone_font  = Font(name="Calibri", size=10, bold=True)

        SOCIAL_COLS = {
            "Facebook": "facebook", "Instagram": "instagram",
            "Twitter/X": "twitter",  "LinkedIn": "linkedin",
            "YouTube": "youtube",
        }

        for row_idx, b in enumerate(businesses, 2):
            # Use website if exists, otherwise "No Website" as requested
            website_val = b.website.strip() if b.website else "No Website"
            has_actual_website = bool(b.website and b.website.strip())

            row_data = [
                row_idx - 1,   # No.
                b.name,
                b.address,
                b.phone,            # col 4: Phone (labeled, with [WA✓] tags)
                b.whatsapp_numbers, # col 5: WhatsApp links for confirmed WA numbers
                website_val,        # col 6: Website
                b.email,            # col 7: Email (labeled)
                b.owner_email,      # col 8: Owner Email
                b.owner_phone,      # col 9: Owner Phone
                b.ads_phones,       # col 10: Ads Phones
                b.alt_contact,      # col 11: Alt Contact Sources
                b.facebook, b.instagram, b.twitter, b.linkedin, b.youtube,
                b.rating, b.reviews, b.category,
                b.maps_link,
            ]

            for col_idx, value in enumerate(row_data, 1):
                cell = ws.cell(row=row_idx, column=col_idx, value=value or "")
                cell.font = normal_font
                cell.alignment = Alignment(vertical="center", wrap_text=False)

            # ── Clickable: Address (col 3) ────────────────────────────────────
            addr_cell = ws.cell(row=row_idx, column=3)
            if b.maps_link and b.address:
                addr_cell.hyperlink = b.maps_link
                addr_cell.font = link_font

            # ── WhatsApp Numbers (col 5) — clickable wa.me links ─────────────
            wa_cell = ws.cell(row=row_idx, column=5)
            if b.whatsapp_numbers:
                wa_links = [lnk.strip() for lnk in b.whatsapp_numbers.split(",") if lnk.strip()]
                if wa_links:
                    # Show first link as clickable; display all numbers as text
                    wa_cell.hyperlink = wa_links[0]
                    wa_cell.value = b.whatsapp_numbers
                    wa_cell.font = Font(color="25D366", underline="single", bold=True)  # WhatsApp green

            # ── Clickable: Website (col 6) ──────────────────────────────────
            ws_cell = ws.cell(row=row_idx, column=6)
            if has_actual_website:
                ws_cell.hyperlink = b.website
                ws_cell.font = link_font

            # ── Style: Phone/Contact (col 4) ──────────────────────────────────
            col4 = ws.cell(row=row_idx, column=4)
            if b.phone:
                col4.font = phone_font

            # ── Style: Email (col 7) — labeled format, no separate type col ──
            col7 = ws.cell(row=row_idx, column=7)
            if b.email:
                col7.font = Font(name="Calibri", size=10)

            # ── Style: Owner Email (col 8) ────────────────────────────────────
            col8 = ws.cell(row=row_idx, column=8)
            if b.owner_email:
                col8.font = Font(name="Calibri", size=10, bold=True, color="1A6B3A")

            # ── Style: Ads Phones (col 10) ────────────────────────────────────
            col10 = ws.cell(row=row_idx, column=10)
            if b.ads_phones:
                col10.font = Font(name="Calibri", size=10, bold=True, color="FF5722")

            # ── Style: Alt Contact Sources (col 11) — wrap text ───────────────
            col11 = ws.cell(row=row_idx, column=11)
            if b.alt_contact:
                col11.alignment = Alignment(vertical="center", wrap_text=True)
                col11.font = Font(name="Calibri", size=9, italic=True, color="555555")

            # ── Clickable: Social links (cols 12-16) ─────────────────────────
            social_col_map = {"facebook": 12, "instagram": 13, "twitter": 14, "linkedin": 15, "youtube": 16}
            for field, col_num in social_col_map.items():
                url = getattr(b, field, "")
                if url:
                    sc = ws.cell(row=row_idx, column=col_num)
                    sc.hyperlink = url
                    sc.value = url.split("/")[-1] or url  # show short label
                    sc.font = link_font

            # ── Clickable: Maps Link (col 20) ─────────────────────────────────
            if b.maps_link:
                mc = ws.cell(row=row_idx, column=20)
                mc.hyperlink = b.maps_link
                mc.value = "📍 View on Maps"
                mc.font = link_font

            # ── Row color: green if has website, yellow if only phone ─────────
            if b.website:
                row_fill = PatternFill("solid", fgColor="E8F5E9")
            elif b.phone:
                row_fill = PatternFill("solid", fgColor="FFF9C4")
            else:
                row_fill = PatternFill("solid", fgColor="FFEBEE")

            for col_idx in range(1, len(HEADERS) + 1):
                ws.cell(row=row_idx, column=col_idx).fill = row_fill

        # ── Column widths ─────────────────────────────────────────────────────
        # No. | Name | Address | Phone | WA Numbers | Website | Email(Labeled) | Owner Email | Owner Phone | Ads Phones | Alt Contact | FB | IG | TW | LI | YT | Rating | Reviews | Category | Maps
        col_widths = [5, 30, 35, 40, 35, 35, 50, 35, 30, 35, 55, 22, 22, 22, 22, 22, 8, 8, 20, 20]
        for i, w in enumerate(col_widths, 1):
            ws.column_dimensions[get_column_letter(i)].width = w

        ws.freeze_panes = "A2"
        ws.auto_filter.ref = ws.dimensions

        # ── Meta Ads Sheet ────────────────────────────────────────────────────
        if meta_results:
            ws_meta = wb.create_sheet(title="Meta Ads Leads")
            meta_headers = ["Phone", "WhatsApp Link", "Context Info", "Query", "Source URL"]
            for col_idx, hdr in enumerate(meta_headers, 1):
                cell = ws_meta.cell(row=1, column=col_idx, value=hdr)
                cell.fill = hdr_fill
                cell.font = hdr_font
                cell.alignment = Alignment(horizontal="center", vertical="center")
            
            for row_idx, m in enumerate(meta_results, 2):
                c1 = ws_meta.cell(row=row_idx, column=1, value=m["Phone"])
                c1.font = phone_font
                
                c2 = ws_meta.cell(row=row_idx, column=2, value=m["WhatsApp Link"])
                if m["WhatsApp Link"]:
                    c2.hyperlink = m["WhatsApp Link"]
                    c2.font = Font(color="25D366", underline="single", bold=True)
                    
                c3 = ws_meta.cell(row=row_idx, column=3, value=m["Context Info"])
                c3.font = normal_font
                
                c4 = ws_meta.cell(row=row_idx, column=4, value=m["Query"])
                c4.font = normal_font
                
                c5 = ws_meta.cell(row=row_idx, column=5, value=m["Source URL"])
                c5.hyperlink = m["Source URL"]
                c5.font = link_font

            ws_meta.column_dimensions["A"].width = 25
            ws_meta.column_dimensions["B"].width = 35
            ws_meta.column_dimensions["C"].width = 80
            ws_meta.column_dimensions["D"].width = 25
            ws_meta.column_dimensions["E"].width = 50

        wb.save(file_path)
        self.log(f"Saved results to {os.path.basename(file_path)}")
        messagebox.showinfo("Success", "Saved leads with clickable links!")


if __name__ == "__main__":
    app = ScraperApp()
    app.mainloop()