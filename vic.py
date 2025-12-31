#!/usr/bin/env python3
# Python script

import asyncio, csv, os, socket, requests
from datetime import datetime
from bs4 import BeautifulSoup
from telegram import Update
from telegram.ext import ApplicationBuilder, CommandHandler, ContextTypes

# ================= CONFIG =================
BOT_TOKEN = "7731726163:AAFqiWpoVqfLT3GKZhwV7oxkA4mTDmjgpnc"
CHANNEL_ID = "@vickyistolive"
ADMIN_IDS = {5575401798}   # replace with your Telegram ID

SITES_FILE = "sites.txt"
CSV_FILE = "data.csv"

HEADERS = {"User-Agent": "Passive-Gateway-Monitor"}
CREDIT = "🛠 Made by @vickyisonlive1"

# ================= GATEWAY SIGNATURES =================
GATEWAYS = {
    "Stripe": ["stripe.com", "js.stripe.com"],
    "PayPal": ["paypal.com", "paypalobjects.com"],
    "Adyen": ["adyen.com"],
    "Checkout.com": ["checkout.com"],
    "Worldpay": ["worldpay.com"],
    "Braintree": ["braintreepayments.com"],
    "Authorize.Net": ["authorize.net"],
    "Amazon Pay": ["pay.amazon.com"],
    "Apple Pay": ["apple.com/apple-pay"],
    "Google Pay": ["pay.google.com"],
    "Klarna": ["klarna.com"],
    "Square": ["squareup.com"],
    "Razorpay": ["razorpay.com"],
    "PayU": ["payu.in"],
    "Cashfree": ["cashfree.com"],
    "Paytm": ["paytm.com"],
    "Alipay": ["alipay.com"],
    "WeChat Pay": ["weixin.qq.com"],
    "Mercado Pago": ["mercadopago.com"],
    "Mollie": ["mollie.com"],
    "Worldline": ["worldline.com"],
    "Trustly": ["trustly.net"]
}

# ================= PLATFORM SIGNATURES =================
PLATFORMS = {
    "Shopify": ["cdn.shopify.com", "myshopify.com", "shopify-checkout"],
    "WooCommerce": ["woocommerce", "wp-content/plugins/woocommerce", "wc-ajax"],
    "Magento": ["mage/", "Magento_", "static/frontend"],
    "BigCommerce": ["bigcommerce.com"],
    "PrestaShop": ["prestashop"],
    "OpenCart": ["opencart"]
}

# ================= THEME =================
THEME = {
    "pulse1": "🟦🟦🟦⬛⬛⬛⬛⬛⬛",
    "pulse2": "⬛🟦🟦🟦⬛⬛⬛⬛⬛",
    "header": "🟦⚡ CYBERPUNK GATEWAY REPORT ⚡🟦"
}

LAST_GATEWAYS = {}

# ================= HELPERS =================
def is_admin(uid):
    return uid in ADMIN_IDS

def load_sites():
    if not os.path.exists(SITES_FILE):
        with open(SITES_FILE, "w") as f:
            f.write("https://example.com | optin\n")
    sites = []
    with open(SITES_FILE) as f:
        for line in f:
            if "|" in line:
                url, tag = line.split("|", 1)
                sites.append((url.strip(), tag.strip()))
            else:
                sites.append((line.strip(), "public"))
    return sites

def detect_platform(html):
    h = html.lower()
    for name, patterns in PLATFORMS.items():
        if any(p in h for p in patterns):
            return name
    return "Unknown"

def detect_gateways(html):
    soup = BeautifulSoup(html, "html.parser")
    sources = set()
    for tag in soup.find_all(["script", "iframe", "form"]):
        for attr in ["src", "action"]:
            if tag.get(attr):
                sources.add(tag.get(attr).lower())

    found = []
    for name, patterns in GATEWAYS.items():
        if any(p in s for p in patterns for s in sources):
            found.append(name)
    return sorted(set(found))

def get_country(url):
    try:
        host = url.replace("https://", "").replace("http://", "").split("/")[0]
        ip = socket.gethostbyname(host)
        r = requests.get(f"https://ipapi.co/{ip}/country_name/", timeout=5)
        return r.text.strip()
    except:
        return "Unknown"

def write_csv(row):
    exists = os.path.exists(CSV_FILE)
    with open(CSV_FILE, "a", newline="") as f:
        writer = csv.writer(f)
        if not exists:
            writer.writerow(["date", "site", "country", "platform", "gateways"])
        writer.writerow(row)

# ================= ALERT =================
async def gateway_alert(bot, site, old, new):
    added = set(new) - set(old)
    removed = set(old) - set(new)
    if not added and not removed:
        return

    msg = (
        "🔔 GATEWAY CHANGE ALERT\n"
        f"🌐 {site}\n"
    )
    if added:
        msg += f"➕ Added: {', '.join(added)}\n"
    if removed:
        msg += f"➖ Removed: {', '.join(removed)}\n"
    msg += f"\nℹ️ Public frontend indicators only\n{CREDIT}"

    await bot.send_message(CHANNEL_ID, msg)

# ================= SCAN =================
async def scan_all(bot):
    sites = load_sites()
    pulse = True
    msg = await bot.send_message(CHANNEL_ID, "⚡ Scan started")

    for site, tag in sites:
        try:
            r = requests.get(site, headers=HEADERS, timeout=10)
            html = r.text
        except:
            html = ""

        gateways = detect_gateways(html)
        platform = detect_platform(html)
        country = get_country(site)

        if tag == "optin":
            if site in LAST_GATEWAYS:
                await gateway_alert(bot, site, LAST_GATEWAYS[site], gateways)
            LAST_GATEWAYS[site] = gateways

        write_csv([datetime.utcnow(), site, country, platform, ",".join(gateways)])

        await msg.edit_text(
            f"{THEME['header']}\n"
            f"[{THEME['pulse1'] if pulse else THEME['pulse2']}]\n"
            f"🌐 {site}\n"
            f"🌍 {country}\n"
            f"🧩 {platform}\n"
            f"💳 {', '.join(gateways) or 'None'}\n\n"
            f"{CREDIT}"
        )
        pulse = not pulse
        await asyncio.sleep(1)

# ================= COMMANDS =================
async def start(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "👑 Gateway Monitor Bot Online\n"
        "Passive • Legal • Frontend Only\n"
        f"{CREDIT}"
    )

async def scan_cmd(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    if is_admin(update.effective_user.id):
        await scan_all(ctx.bot)

# ================= SCHEDULER =================
async def daily(app):
    while True:
        await scan_all(app.bot)
        await asyncio.sleep(86400)

# ================= MAIN =================
def main():
    app = ApplicationBuilder().token(BOT_TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("scan", scan_cmd))
    app.create_task(daily(app))
    app.run_polling()

if __name__ == "__main__":
    main()
