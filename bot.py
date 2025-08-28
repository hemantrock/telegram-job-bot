import json
import requests
from bs4 import BeautifulSoup
from telegram import Update
from telegram.ext import ApplicationBuilder, CommandHandler, ContextTypes
from apscheduler.schedulers.background import BackgroundScheduler
import os

# ---------------- Config ----------------
TOKEN = "8206715713:AAHrtZYexs3AWA7X5iYb8tcPLgPjH5ZzUXw"
CONFIG_FILE = "config.json"
POSTED_JOBS_FILE = "posted_jobs.json"

# ---------------- Utils ----------------
def load_config():
    if not os.path.exists(CONFIG_FILE):
        data = {"telegram_user_id": None, "preferences": {"keywords": [], "location": "remote"}, "subscribed": False}
        save_config(data)
        return data
    with open(CONFIG_FILE, "r") as f:
        return json.load(f)

def save_config(data):
    with open(CONFIG_FILE, "w") as f:
        json.dump(data, f, indent=4)

def load_posted_jobs():
    if not os.path.exists(POSTED_JOBS_FILE):
        return []
    with open(POSTED_JOBS_FILE, "r") as f:
        return json.load(f)

def save_posted_jobs(jobs):
    with open(POSTED_JOBS_FILE, "w") as f:
        json.dump(jobs, f, indent=4)

# ---------------- Job Fetchers ----------------
def fetch_indeed_jobs(keyword, location="remote", limit=5):
    keyword = keyword.replace(" ", "+")
    url = f"https://www.indeed.com/jobs?q={keyword}&l={location}"
    response = requests.get(url, headers={"User-Agent": "Mozilla/5.0"})
    soup = BeautifulSoup(response.text, "html.parser")

    jobs_list = []
    for job_card in soup.select(".resultContent")[:limit]:
        title_tag = job_card.select_one("h2 a")
        if not title_tag:
            continue
        title = title_tag.text.strip()
        link = "https://indeed.com" + title_tag["href"]
        jobs_list.append({"title": title, "link": link})
    return jobs_list

def fetch_linkedin_jobs(keyword, location="remote", limit=5):
    keyword = keyword.replace(" ", "%20")
    url = f"https://www.linkedin.com/jobs/search/?keywords={keyword}&location={location}"
    response = requests.get(url, headers={"User-Agent": "Mozilla/5.0"})
    soup = BeautifulSoup(response.text, "html.parser")

    jobs_list = []
    for job_card in soup.select(".base-card__full-link")[:limit]:
        title = job_card.text.strip()
        link = job_card["href"]
        jobs_list.append({"title": title, "link": link})
    return jobs_list

def fetch_glassdoor_jobs(keyword, location="remote", limit=5):
    keyword = keyword.replace(" ", "-")
    url = f"https://www.glassdoor.com/Job/{location}-{keyword}-jobs-SRCH_IL.0,6_IC1147401_KO7,18.htm"
    response = requests.get(url, headers={"User-Agent": "Mozilla/5.0"})
    soup = BeautifulSoup(response.text, "html.parser")

    jobs_list = []
    for job_card in soup.select("a.jobLink")[:limit]:
        title = job_card.text.strip()
        link = "https://www.glassdoor.com" + job_card["href"]
        jobs_list.append({"title": title, "link": link})
    return jobs_list

def fetch_naukri_jobs(keyword, location="remote", limit=5):
    keyword = keyword.replace(" ", "-")
    url = f"https://www.naukri.com/{keyword}-jobs-in-{location}"
    response = requests.get(url, headers={"User-Agent": "Mozilla/5.0"})
    soup = BeautifulSoup(response.text, "html.parser")

    jobs_list = []
    for job_card in soup.select("a.title")[:limit]:
        title = job_card.text.strip()
        link = job_card["href"]
        jobs_list.append({"title": title, "link": link})
    return jobs_list

def fetch_upwork_jobs(keyword, limit=5):
    keyword = keyword.replace(" ", "%20")
    url = f"https://www.upwork.com/nx/search/jobs/?q={keyword}"
    response = requests.get(url, headers={"User-Agent": "Mozilla/5.0"})
    soup = BeautifulSoup(response.text, "html.parser")

    jobs_list = []
    for job_card in soup.select("section.up-card-section")[:limit]:
        title_tag = job_card.select_one("a")
        if title_tag:
            title = title_tag.text.strip()
            link = "https://www.upwork.com" + title_tag["href"]
            jobs_list.append({"title": title, "link": link})
    return jobs_list

def fetch_fiverr_gigs(keyword, limit=5):
    keyword = keyword.replace(" ", "-")
    url = f"https://www.fiverr.com/search/gigs?query={keyword}"
    response = requests.get(url, headers={"User-Agent": "Mozilla/5.0"})
    soup = BeautifulSoup(response.text, "html.parser")

    gigs_list = []
    for gig in soup.select("a.link-track")[:limit]:
        title = gig.text.strip()
        link = "https://www.fiverr.com" + gig["href"]
        gigs_list.append({"title": title, "link": link})
    return gigs_list

# ---------------- Commands ----------------
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    config = load_config()
    config["telegram_user_id"] = update.effective_chat.id
    save_config(config)

    await update.message.reply_text(
        "👋 Hi! I'm your **Job & Freelance Alert Bot**.\n\n"
        "Commands:\n"
        "• /setprefs Angular,Frontend,Freelance → Set preferences\n"
        "• /jobs Angular Developer → Search jobs manually\n"
        "• /subscribe → Enable alerts\n"
        "• /unsubscribe → Disable alerts"
    )

async def setprefs(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if len(context.args) < 1:
        await update.message.reply_text("⚡ Usage: /setprefs Angular,Frontend,Freelance")
        return
    config = load_config()
    config["preferences"]["keywords"] = " ".join(context.args).split(",")
    save_config(config)
    await update.message.reply_text("✅ Preferences updated successfully!")

async def jobs(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not context.args:
        await update.message.reply_text("⚡ Usage: /jobs Angular Developer")
        return
    keyword = " ".join(context.args)

    indeed_jobs = fetch_indeed_jobs(keyword)
    linkedin_jobs = fetch_linkedin_jobs(keyword)
    glassdoor_jobs = fetch_glassdoor_jobs(keyword)
    naukri_jobs = fetch_naukri_jobs(keyword)
    upwork_jobs = fetch_upwork_jobs(keyword)
    fiverr_gigs = fetch_fiverr_gigs(keyword)

    all_jobs = indeed_jobs + linkedin_jobs + glassdoor_jobs + naukri_jobs + upwork_jobs + fiverr_gigs

    if all_jobs:
        msg = "\n".join([f"🔹 [{job['title']}]({job['link']})" for job in all_jobs[:15]])
        await update.message.reply_text(msg, parse_mode="Markdown")
    else:
        await update.message.reply_text("❌ No jobs found.")

async def subscribe(update: Update, context: ContextTypes.DEFAULT_TYPE):
    config = load_config()
    config["subscribed"] = True
    config["telegram_user_id"] = update.effective_chat.id
    save_config(config)
    await update.message.reply_text("✅ Subscribed to alerts! New jobs every 5 minutes.")

async def unsubscribe(update: Update, context: ContextTypes.DEFAULT_TYPE):
    config = load_config()
    config["subscribed"] = False
    save_config(config)
    await update.message.reply_text("❌ Unsubscribed from alerts.")

# ---------------- Auto Job Alerts Every 5 Minutes ----------------
async def auto_post_jobs(app):
    config = load_config()
    if not config["subscribed"] or not config["telegram_user_id"]:
        return

    user_id = config["telegram_user_id"]
    preferences = config["preferences"]["keywords"]
    location = config["preferences"]["location"]

    posted_jobs = load_posted_jobs()
    new_jobs = []

    keywords = preferences if preferences else ["Software Developer", "Frontend", "Backend", "Freelance"]

    for keyword in keywords:
        indeed_jobs = fetch_indeed_jobs(keyword, location, limit=2)
        linkedin_jobs = fetch_linkedin_jobs(keyword, location, limit=2)
        glassdoor_jobs = fetch_glassdoor_jobs(keyword, location, limit=2)
        naukri_jobs = fetch_naukri_jobs(keyword, location, limit=2)
        upwork_jobs = fetch_upwork_jobs(keyword, limit=2)
        fiverr_gigs = fetch_fiverr_gigs(keyword, limit=2)

        jobs = indeed_jobs + linkedin_jobs + glassdoor_jobs + naukri_jobs + upwork_jobs + fiverr_gigs

        for job in jobs:
            if job["link"] not in posted_jobs:
                posted_jobs.append(job["link"])
                new_jobs.append(f"🔹 [{job['title']}]({job['link']})")

    if new_jobs:
        save_posted_jobs(posted_jobs)
        await app.bot.send_message(chat_id=user_id, text="🚀 **New Jobs Found!**\n\n" + "\n".join(new_jobs), parse_mode="Markdown")

# ---------------- Main ----------------
app = ApplicationBuilder().token(TOKEN).build()

# Commands
app.add_handler(CommandHandler("start", start))
app.add_handler(CommandHandler("setprefs", setprefs))
app.add_handler(CommandHandler("jobs", jobs))
app.add_handler(CommandHandler("subscribe", subscribe))
app.add_handler(CommandHandler("unsubscribe", unsubscribe))

# Scheduler: Check for new jobs every 5 minutes
scheduler = BackgroundScheduler()
scheduler.add_job(lambda: app.create_task(auto_post_jobs(app)), "interval", minutes=5)
scheduler.start()

print("🤖 Bot is running...")
app.run_polling()
