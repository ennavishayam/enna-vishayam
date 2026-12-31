# Enna Vishayam: setup (about 45 minutes, once, ₹0, no card)

Do steps 1-4 first. The agent then sends finished posts to your phone.
Connect Instagram (step 5) after you are happy with the posts.

NEVER paste a key or token in a chat, a file or the code. Keys go ONLY in GitHub Secrets.

## 1. Telegram remote
1. In Telegram open **@BotFather**, send `/newbot`, follow it. Keep the token = `TELEGRAM_TOKEN`
2. Open your new bot and press **Start**
3. Open **@userinfobot**. The Id number it shows = `TELEGRAM_CHAT_ID`

## 2. Free AI
1. Go to aistudio.google.com, choose **Get API key**, create one = `GEMINI_API_KEY`. Do not add billing.
2. Optional spare: console.groq.com, create an API key = `GROQ_API_KEY`

## 3. GitHub (the free computer)
1. On github.com create a **Public** repository named `enna-vishayam`
   (public = free minutes, and Instagram can fetch the pictures; everyone can see the code, not your secrets)
2. Upload everything from this folder, including the hidden `.github` folder
3. Settings > Secrets and variables > Actions > **New repository secret**: add each key above by its exact name
4. Actions tab > enable workflows > **Enna Vishayam agent** > **Run workflow**
5. Within a few minutes a post should reach your Telegram. If not, open the run and read its log.

## 4. The 10-minute timer
GitHub's own timer can run hours late, so use cron-job.org (free).
1. GitHub > Settings > Developer settings > Fine-grained tokens > new token, ONLY for this repository.
   Permissions: Actions = Read and write. This is the timer token.
2. cron-job.org > Create cronjob, every 10 minutes:
   - URL: `https://api.github.com/repos/YOUR_NAME/enna-vishayam/actions/workflows/agent.yml/dispatches`
   - Method: POST. Body: `{"ref":"main"}`
   - Headers: `Authorization: Bearer YOUR_TIMER_TOKEN` and `Accept: application/vnd.github+json`
   A 200 or 204 answer means it works.

## 5. Instagram (Meta's setup since late 2026: "Unified login")
1. Instagram account: Professional and public.
2. developers.facebook.com/apps > **Create app** > use case **Manage messaging & content on Instagram** > connect or create a business portfolio.
3. Use cases > **Customize** > **API setup with Unified login** > **Create new configuration** > Create from template. Expiry: never.
4. **Generate access tokens** > Add account > add the page as **Instagram Tester**. Accept on instagram.com (computer): Settings > Website permissions > Apps and websites > Tester invites.
5. **Generate token**, tick the page's account, copy the key and save it as the GitHub secret `IG_TOKEN`. Nothing else is needed: the agent finds the account itself and accepts only the one named in `HANDLE`.
An older key that starts with `IG` also works, but lasts 60 days. For automatic renewal save a fine-grained token with Secrets = Read and write as `GH_PAT`.

## Talk to your agent
Type anything to your bot, in English, Tamil or Tanglish: "what topics should we cover?", "more cinema, less gold price",
"find something about Jallikattu", "captions should be funnier", "never post about X".
It gives its honest opinion, changes its settings, and shows a "🔧 Changed" line for every real change.
It also learns from your Post and Skip taps, and sends its own plan every Sunday morning.
- Series posts (several pictures in one post): the bot makes one by itself only when a story has enough facts. Reply "make it 6 slides", "only 3" or "one picture" to change it. Send a photo with the caption "slide 3" to put it on that slide.
- Your own info: type or paste the facts and add "make this a series post". It looks for reports that confirm them, and tells you if there are none. For crime, deaths, politics and medical claims it needs 2 links.
- The first reply can take up to about 10 minutes (it wakes at the next round). After that it answers quickly until you are quiet for 5 minutes.
- It can't switch off the safety checks, and /auto works only as a typed command.
- The repository is public, so your settings and style notes are visible there. Your chat text is not saved. Don't share secrets in the chat.

## Phone commands
`/ideas` (its suggestions)  `/plan` (your saved settings)
`/status`  `/stop`  `/start`  `/auto` (safe topics post by themselves)  `/review` (you approve everything; this is the default)

A tap or command takes effect at the next round, so allow up to about 10 minutes.

## What /auto will and won't do
Posts by itself only when the story is cross-verified (see below), no sensitive word appears, the AI marks it low risk,
and every number in the post is found in the source. Everything else waits for your tap.

## The look
**Posts: professional.** A clear headline with 2 or 3 coloured key phrases, one real free-licence photo, a small button, and "நமக்கு என்ன?" only when it matters.
Now and then the main thing stands without its background, or one small sticker is added; never on serious news, never twice in a row.
If no real photo fits, or a scene explains it better, a free AI (Cloudflare Workers AI) makes the picture. The caption then ends with "Image: AI generated". Never for deaths, crimes, accidents, politics, religion or real people.
Reply to a draft with what you want changed ("shorter headline", "another photo", "no sticker", "cut out the background") and the new version comes back with its buttons.
Send a photo with the words "cut out" and it is used without its background.
Cut-outs: IS-Net (Apache 2.0). Stickers: Microsoft Fluent Emoji (MIT).
Each topic has its own colour. The sources are at the end of the caption.
**Evening reel: characters.** The same objects come alive and say one line (`agent/three/cast.py`). The reel has no sound.
- Deaths, crime, politics, religion and anything risky get a quiet dark card, in posts and in the reel.
- The big number must be given by two sources. Eight cards appear only if the news says 8.
- The first run downloads Blender (430 MB, free) and keeps it. After that a picture takes about 1 to 3 minutes. The evening reel takes longer.
- If Blender fails, the same design goes out without the picture.
- Needs Python 3.13. If pictures are too slow, set `RENDER_SCALE = 0.7` in `agent/config.py`.

## Where the news comes from
**Rule: nothing is drafted or posted unless at least two unconnected sources report the same event.**
1. The agent matches headlines across all sources, Tamil and English.
2. The AI reads the reports and names the sources that really describe the same event. If they disagree on the main facts, the story is dropped.
3. Code checks again: a number in the headline must appear in two sources.
4. The same PTI/IANS report in two papers, or two brands of one company (DT Next and Daily Thanthi, NDTV and Gadgets 360), count as ONE.
5. BOOM's fact-checks are read every round. A disputed story is not posted; if it is already out, you get a warning.
A story with one source simply waits, up to 10 hours, for a second one.

Full reports: Polimer News, Puthiya Thalaimurai, Daily Thanthi, OneIndia Tamil, DT Next, NDTV, Deccan Herald, Deccan Chronicle,
The Hans India, The Federal, The News Minute, Vikatan, Maalaimalar, OneIndia, Onmanorama, DNA India, Free Press Journal, Telangana Today, The Siasat Daily, Gadgets 360, ScienceDaily, The Better India, Mongabay India, Good News Network, Phys.org, RBI, NASA.
An AI editor reads all headlines about twice an hour: it joins one story told in different words and gives stars to the ones people would send to a friend.
If a good story has only one source, the agent searches the open news index of the [GDELT Project](https://www.gdeltproject.org/) and accepts only the newsrooms listed under `CONFIRM` in `agent/config.py`.
Confirmation only, by YouTube video titles: Sun News, BBC News Tamil, BBC News, Hindustan Times, Times of India.

**For those five you need one more free key:** console.cloud.google.com > new project > enable **YouTube Data API v3** >
Credentials > Create API key (restrict it to that API). Save it in GitHub Secrets as `YOUTUBE_API_KEY`. Without it the rest still works.

The sources are named in the caption, not on the picture.

## Change things
All settings are in `agent/config.py`: news sources, posts per day, gap, quiet hours, sensitive words.
Check each publisher's terms before the page earns money; many free feeds are for non-commercial use.

## Rehearsal
Actions > **Photo check** > Run workflow makes sample posts from today's news in `posts/check`. It sends and posts nothing.

## Test
`pip install -r requirements.txt && playwright install chromium && python -m unittest discover -s tests`
