"""All the settings you may want to change are in this one file."""
HANDLE = "@ennavishayam"

# RULE: a story is posted ONLY if at least two unconnected sources report the same event.
# The chat can't add or remove sources: change these lists by hand.
# (name, feed address, base score, real website, hours to subtract if the feed writes Indian time without saying so)
FEEDS = [
    # Tamil channels and papers
    ("Polimer News",         "https://www.polimernews.com/rss", 3, "polimernews.com", 0),
    ("Puthiya Thalaimurai",  "https://www.puthiyathalaimurai.com/stories.rss", 3, "puthiyathalaimurai.com", 0),
    ("Daily Thanthi",        "https://www.dailythanthi.com/stories.rss", 3, "dailythanthi.com", 0),
    ("OneIndia Tamil",       "https://tamil.oneindia.com/rss/feeds/tamil-news-fb.xml", 2, "oneindia.com", 0),
    # English newsrooms
    ("DT Next",          "https://www.dtnext.in/stories.rss", 3, "dtnext.in", 0),
    ("NDTV",             "https://feeds.feedburner.com/ndtvnews-south", 3, "ndtv.com", 0),
    ("NDTV",             "https://feeds.feedburner.com/ndtvnews-top-stories", 1, "ndtv.com", 0),
    ("NDTV",             "https://feeds.feedburner.com/ndtvnews-india-news", 1, "ndtv.com", 0),
    ("Deccan Herald",    "https://www.deccanherald.com/stories.rss", 1, "deccanherald.com", 0),
    ("Deccan Chronicle", "https://www.deccanchronicle.com/google_feeds.xml", 1, "deccanchronicle.com", 0),
    ("The Hans India",   "https://www.thehansindia.com/feeds.xml", 0, "thehansindia.com", 0),
    ("The Federal",      "https://thefederal.com/feeds.xml", 1, "thefederal.com", 0),
    ("Gadgets 360",      "https://feeds.feedburner.com/gadgets360-latest", 0, "gadgets360.com", 0),
    ("ScienceDaily",     "https://www.sciencedaily.com/rss/top/science.xml", 0, "sciencedaily.com", 0),
    # more newsrooms, so that a good story finds its second source
    ("The News Minute",  "https://www.thenewsminute.com/stories.rss", 2, "thenewsminute.com", 0),
    ("Vikatan",          "https://www.vikatan.com/stories.rss", 2, "vikatan.com", 0),
    ("Maalaimalar",      "https://www.maalaimalar.com/stories.rss", 2, "maalaimalar.com", 0),
    ("OneIndia",         "https://www.oneindia.com/rss/feeds/oneindia-fb.xml", 0, "oneindia.com", 0),
    ("Onmanorama",       "https://www.onmanorama.com/news/kerala.feeds.onmrss.xml", 0, "onmanorama.com", 0),
    ("DNA India",        "https://www.dnaindia.com/feeds/india.xml", 0, "dnaindia.com", 0),
    ("Free Press Journal","https://www.freepressjournal.in/stories.rss", 0, "freepressjournal.in", 0),
    ("Telangana Today",  "https://telanganatoday.com/feed", 0, "telanganatoday.com", 0),
    ("The Siasat Daily", "https://www.siasat.com/feed/", 0, "siasat.com", 0),
    # human stories, clever ideas, nature, science (they still need a second source like every other story)
    ("The Better India", "https://thebetterindia.com/feed", 2, "thebetterindia.com", 0),
    ("Mongabay India",   "https://india.mongabay.com/feed/", 1, "mongabay.com", 0),
    ("Good News Network","https://www.goodnewsnetwork.org/feed/", 1, "goodnewsnetwork.org", 0),
    ("Phys.org",         "https://phys.org/rss-feed/breaking/", 0, "phys.org", 0),
    ("NDTV",             "https://feeds.feedburner.com/ndtvnews-offbeat-news", 1, "ndtv.com", 0),
    # official
    ("RBI",              "https://www.rbi.org.in/pressreleases_rss.xml", 3, "rbi.org.in", 5.5),
    ("NASA",             "https://www.nasa.gov/news-release/feed/", 0, "nasa.gov", 0),
]
# Read through YouTube's official free API (needs the free key YOUTUBE_API_KEY). Used only to CONFIRM a story: we see the video title, not the report.
# (name, YouTube handle, words the channel's own name must contain)
YOUTUBE = [
    ("Sun News",        "@sunnewstamil",   "sun news"),
    ("BBC News Tamil",  "@bbcnewstamil",   "bbc"),
    ("BBC News",        "@BBCNews",        "bbc"),
    ("Hindustan Times", "@hindustantimes", "hindustan times"),
    ("Times of India",  "@timesofindia",   "times of india"),
]
# Second source for a good story that only one feed has: the open GDELT news index (gdeltproject.org, free for any use) is searched,
# and ONLY these websites count. Used only to CONFIRM: we see their headline, not their report.
CONFIRM = {"thehindu.com":"The Hindu","hindutamil.in":"Hindu Tamil Thisai","indianexpress.com":"The Indian Express","newindianexpress.com":"The New Indian Express",
 "timesofindia.indiatimes.com":"Times of India","economictimes.indiatimes.com":"The Economic Times","hindustantimes.com":"Hindustan Times","indiatoday.in":"India Today","thenewsminute.com":"The News Minute",
 "bbc.com":"BBC News","bbc.co.uk":"BBC News","reuters.com":"Reuters","apnews.com":"AP","theguardian.com":"The Guardian","cnn.com":"CNN","dinamani.com":"Dinamani","dinamalar.com":"Dinamalar",
 "smithsonianmag.com":"Smithsonian Magazine","space.com":"Space.com","nationalgeographic.com":"National Geographic","newscientist.com":"New Scientist","polimernews.com":"Polimer News","puthiyathalaimurai.com":"Puthiya Thalaimurai",
 "timesnownews.com":"Times Now","samayam.com":"Samayam","thedailyjagran.com":"The Daily Jagran","abplive.com":"ABP News","news18.com":"News18","moneycontrol.com":"Moneycontrol","livemint.com":"Mint","business-standard.com":"Business Standard",
 "businesstoday.in":"Business Today","theprint.in":"ThePrint","tribuneindia.com":"The Tribune","telegraphindia.com":"The Telegraph","theweek.in":"The Week","etvbharat.com":"ETV Bharat","news7tamil.live":"News7 Tamil","thanthitv.com":"Thanthi TV","outlookindia.com":"Outlook"}
NEED_TEXT = {"RBI", "NASA"}      # skip their items that have no text
# Same company = one source, not two.
OWNER = {"Gadgets 360": "NDTV", "DT Next": "Thanthi group", "Daily Thanthi": "Thanthi group", "Maalaimalar": "Thanthi group", "OneIndia Tamil": "OneIndia", "BBC News Tamil": "BBC", "BBC News": "BBC", "Hindu Tamil Thisai": "The Hindu", "The Economic Times": "Times group", "Times of India": "Times group", "The New Indian Express": "TNIE", "Dinamani": "TNIE", "Times Now": "Times group", "Samayam": "Times group", "The Telegraph": "ABP News", "Moneycontrol": "News18", "Mint": "Hindustan Times", "Business Today": "India Today", "The Week": "Onmanorama", "Thanthi TV": "Thanthi group"}
AGENCIES = ("PTI", "ANI", "IANS", "UNI", "Reuters", "AFP", "AP", "Bloomberg")
# Fact-checkers. If they call something false, the agent won't post it, and warns you if it already did.
FACT_CHECKERS = [("BOOM", "https://www.boomlive.in/feeds.xml")]
# Weak stories, even from a good source: never drafted.
WEAK_TITLE = r"(?i)\b(viral (videos?|photos?|pics?|posts?|clips?|trends?|reels?|memes?|on)|netizens?|internet (reacts|can't|is)|social media (reacts|users?|buzz)|reddit|horoscope|astrolog\w+|numerology|zodiac|opinion|editorial|column|sponsored|advertorial|partner(ed)? content|brand ?(connect|studio|spotlight)|press release|quiz|(best|top) deals|deals on|coupon|discount|best \d+|top \d+|rumou?rs?|gossip|good news in history)\b|^APOD|^Money Market Operations|\bauction\b.*\b(cut-?off|repo|treasury|state government securities)\b|^Weekly Statistical"
WEAK_LINK = r"(?i)/(opinion|editorials?|columns?|blogs?|brand[\w-]*|partner[\w-]*|sponsored|press-release|astrology|horoscope|web-?stories|ampstories|deals|trending|cryptocurrency)/"

MAX_AGE_HOURS   = 10     # older than this is not news any more
SLOW_FEEDS      = {"NASA": 30, "ScienceDaily": 36, "RBI": 12, "The Better India": 36, "Mongabay India": 40, "Good News Network": 40, "Phys.org": 36}
MAX_POSTS_DAY   = 0      # 0 = no limit of our own
INSTAGRAM_PER_24H = 48   # Instagram itself refuses more than about 50 posts in 24 hours
MAX_WAITING     = 20     # it stops looking for stories only when this many wait for his tap
MIN_GAP_MINUTES = 25
QUIET_HOURS     = None        # it works and posts day and night. (23, 6) = nothing from 11 pm to 6 am
SILENT_HOURS    = (23, 6)     # at night its Telegram messages arrive without a sound
DRAFT_EXPIRES_HOURS = 8       # long enough for a night draft to be still there in the morning
ASK_PHOTO_PER_DAY   = 4       # verified stories without a free photo: how often it may ask you for one
NEW_DRAFTS_PER_RUN  = 1
TRIES_PER_RUN       = 5       # stories it may try to write before giving up until the next round
EDITOR_EVERY_MIN    = 25      # how often the AI editor reads all headlines: finds the same story in different words, and picks the best
EDITOR_PER_DAY      = 100     # reading headlines and comparing similar ones
CONFIRM_HOURS       = 48      # an older report may still be the second source of a fresh story
LOOKUPS_PER_RUN     = 2       # good stories with one source: how many it searches a second source for, each round
TRANSLATE_PER_DAY   = 90      # Tamil video titles turned into English so stories can be matched
AI_CALLS_PER_DAY    = 450     # stays well inside the free quota (about 500 a day for each of the two small models)
AI_CALLS_ASKED      = 60      # extra calls kept only for stories he asks for
ASKED_TRIES         = 12      # the AI is busy: a story he asked for is tried again this often, every ASKED_WAIT minutes
ASKED_WAIT          = 5
DIGEST_HOUR     = 20          # evening round-up (24h clock)

GEMINI_MODELS = ["gemini-3.5-flash-lite", "gemini-3.1-flash-lite"]
CHAT_MODELS   = ["gemini-3.8-flash", "gemini-3.6-flash"] + GEMINI_MODELS   # smarter one first for talking
WRITER_MODELS = CHAT_MODELS                             # when the smarter one has no free calls left today, the others take over
CHAT_IDLE_MINUTES = 5     # after your last message it stays awake this long
CHAT_MAX_MINUTES  = 20
LISTEN_MINUTES    = 30    # after a new draft it keeps listening for his tap this long (Telegram forgets a tap after 150 seconds)
UNDO_SECONDS      = 10    # after Post he can still tap Skip for this long
IDEAS_WEEKDAY     = 6     # Sunday: it sends its plan for the week
GROQ_MODEL    = "openai/gpt-oss-120b"
SERIES_PER_DAY      = 10    # swipe posts it makes by itself. What he asks for is not counted
SERIES_PHOTOS       = 3     # photos it looks for on the slides of one post, or half of the slides if that is more
AI_PICTURE_MODELS   = ["@cf/black-forest-labs/flux-2-klein-9b","@cf/black-forest-labs/flux-2-klein-4b"]      # free: 10,000 units a day. The first costs about 1,360 a picture, the second about 110
AI_PICTURES_BEST    = 6
AI_PICTURES_PER_DAY = 18
AI_PICTURE_FINE     = "scam fraud virus vaccine disease cancer cure drug drugs hospital medicine body missing".split()      # sensitive words that are still fine for an AI picture
KEYS_END      = {"the Claude News desk connector": "2027-12-31"}      # GitHub keys and their last day: it warns a week before. Change the date after renewing. The key of the 10-minute timer has no end date.

LOCAL_WORDS = """chennai tamil tamilnadu nadu coimbatore madurai trichy tiruchi tiruchirappalli salem tirunelveli
vellore thanjavur kancheepuram chengalpattu tambaram guindy adyar kovai hosur ooty nilgiris kanyakumari rameswaram puducherry
thoothukudi erode tiruppur kollywood cmrl mtc tnpsc tneb jallikattu pongal""".split()
USEFUL_WORDS = """price prices gold petrol fare fee holiday exam results result recruitment jobs vacancy deadline alert
warning rain cyclone metro train trains bus flight closed diverted launch launched free scheme apply upi isro wins win record release""".split()

# If any of these appear, the post ALWAYS waits for your tap, even in auto mode.
SENSITIVE = """murder murdered kill killed kills killing dead death deaths dies died die suicide rape raped assault molest abuse
arrest arrested accused crash accident stampede fire blast bomb terror attack attacked riot communal caste temple mosque church hindu muslim christian
dalit religion religious election elections polls minister cm mla mp party bjp dmk aiadmk congress tvk aap modi stalin vijay gandhi
court judge judgment verdict lawsuit scam fraud virus vaccine disease cancer cure drug drugs hospital medicine victim body missing
protest strike war missile army border pakistan bangladesh china israel iran shooting shot injured minor harassment alleged alleges allegedly""".split()
# The same for Tamil text (any word containing these).
SENSITIVE_TAMIL = """கொலை மரண உயிரிழ பலி கைது விபத்து தற்கொலை பாலியல் முதலமைச்சர் முதல்வர் அமைச்சர் திமுக அதிமுக பாஜக தவெக காங்கிரஸ் நாம்தமிழர் நீதிமன்ற கோவில் கோயில் மசூதி தேவாலய சாதி மதம் போராட்ட தாக்குதல் வெடிகுண்டு காவல்துறை போலீஸ் தேர்தல்""".split()
# Never drafted at all.
BLOCKED = "suicide rape raped molest gurdwara-shooting".split()

# Used to match stories to topics before the AI reads them.
TOPIC_WORDS = {
 "money":"gold silver price prices rupee tax gst bank banks loan stock market sensex upi salary budget petrol",
 "tech":"phone smartphone ai app whatsapp instagram google apple samsung laptop gadget software chip launch launched robot",
 "safety":"scam fraud cyber cyberattack hack password alert warning",
 "sports":"cricket ipl odi t20 test match football chess kabaddi hockey tennis olympics csk trophy wicket innings medal",
 "science":"space isro nasa moon mars planet scientists study research telescope satellite rocket fossil",
 "tamilnadu":" ".join(LOCAL_WORDS),
 "travel":"metro train trains bus buses flight airport railway road traffic toll highway flyover",
 "cinema":"film movie actor actress director trailer teaser ott box kollywood song album",
 "weather":"rain rains cyclone monsoon heat heatwave temperature flood imd storm reservoir",
 "india":"india government parliament scheme passport aadhaar census",
 "jobs":"exam exams result results recruitment jobs vacancy admission neet jee gate upsc tnpsc cbse college students internship",
 "health":"health hospital dengue vaccine diet sleep doctor doctors",
}

# 3D pictures
BPY            = "bpy==5.3.1"
RENDER_SCALE   = 1.0      # 0.7 = faster, a bit softer
RENDER_SAMPLES = 40
