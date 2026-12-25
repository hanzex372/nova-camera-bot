# NOVA Camera Bot (consent-based starter)

This project creates a Telegram link. The person opening it is clearly told that:
- the page requests camera access;
- they can preview the camera;
- they must press **Take photo and send**;
- the selfie is sent to the bot administrator.

It does NOT secretly take photos, disguise camera permission, or capture without the person's informed action.

## 1) Create a Telegram bot
1. Open Telegram and message **@BotFather**.
2. Send `/newbot` and follow the steps.
3. Copy the bot token.

## 2) Get your Telegram numeric chat ID
1. Open your new bot and press Start.
2. Temporarily run the project, then message `/start`.
3. For the administrator ID, message **@userinfobot** and copy your numeric ID.
   (Use your own numeric Telegram ID as `ADMIN_CHAT_ID`.)

## 3) Deploy on an HTTPS host
The camera works only on HTTPS (or localhost). Upload `app.py` and `requirements.txt` to a Python hosting service that supports a persistent web process.

Set these environment variables in the host:
- `BOT_TOKEN` = token from BotFather
- `ADMIN_CHAT_ID` = your numeric Telegram user ID
- `PUBLIC_URL` = your deployed HTTPS address, e.g. `https://your-app.example.com`

Set the start command to:
`python app.py`

The service must keep running. The free tier of some hosts may sleep, so delivery may be delayed.

## 4) Use it
1. Open your bot and send `/start`.
2. The bot replies with a one-time link.
3. Share it only with someone who has agreed to submit a selfie.
4. Their photo is sent to the administrator chat.

## Important
- Do not post the link publicly or use it to trick anyone.
- Links are one-time and held in memory; restarting the app invalidates outstanding links.
- This starter version is for a small test. It does not include user accounts, persistent storage, or rate limiting.
