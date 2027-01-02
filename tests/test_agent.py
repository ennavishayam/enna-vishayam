"""Full rounds with fake internet: python -m unittest -v"""
import json, os, sys, tempfile, time, unittest, datetime as dt
from pathlib import Path
from unittest import mock
sys.path.insert(0,str(Path(__file__).parent.parent))
from agent import main as M, news, writer, config as C
from agent.instagram import Unsure, IGError
T=time.time()
def it(pub,title,text="",age=600,base=3): return dict(publisher=pub,base=base,title=title,link="https://x/"+pub,ts=T-age,text=text or title)
GOLD=[it("DT Next","Chennai gold price falls by Rs 960 per sovereign","22-carat gold is Rs 92,360 per sovereign, down Rs 960."),it("Deccan Herald","Gold price in Chennai falls Rs 960 per sovereign today","Gold fell by Rs 960.")]
GOOD=dict(headline_ok=True,unsupported=[],agree=["DT Next","Deccan Herald","NDTV","Polimer News","Sun News"],conflict="",worth_posting=True,headline="Gold falls ₹960 a sovereign in Chennai",highlight=["₹960"],impact="A sovereign now costs ₹92,360.",caption="Gold rate fell by ₹960 in Chennai today.",hashtags=["Gold","Chennai"],category="money",character="coin",mood="happy",effect="down",count=1,line="Keezha varen!",risk="low")
class Fake:
    def __init__(s): s.said=[];s.drafts=[];s.ev=[];s.on=True;s.clock=[0];s.me="1"
    def say(s,t): s.said.append(t)
    def draft(s,d,p,why): s.drafts.append((d["id"],why)); assert Path(p).stat().st_size>20000; return True
    def updates(s,o,w=0):
        if w and not s.ev: s.clock[0]+=w
        e,s.ev=s.ev,[]; return e,o+len(e)
    def _c(s,*a,**k): pass
    def ask(s,t): s.said.append(t); return 77
    marks=()
    def mark(s,d): s.marks=[*s.marks,d['status']]
    def fetch(s,f): return s.file
    def handover(s,p,c): s.given=(Path(p).stat().st_size,c)
class IG:
    on=True
    def __init__(s,err=None): s.posts=[];s.err=err
    def photo(s,u,c,a="",ai=False):
        if s.err: raise s.err
        s.posts.append((u,c)); s.ai=ai; return "m1"
    def link(s,m): return "https://instagram.com/p/"+m
class Rounds(unittest.TestCase):
    def setUp(s):
        s.d=tempfile.TemporaryDirectory(); r=Path(s.d.name); s.ph=Fake(); s.ig=IG(); s.items=GOLD; s.ai=GOOD; s.hour=12; s.looks=[]; s.broken=False; s.nopic=False; s.cutout=None; s.used=[]; s.checks=[]; s.prompts=[]; s.talk=lambda p:dict(reply="ok",actions=[])
        for p in (mock.patch.multiple(M,ROOT=r,STATE=r/"state.json",POSTS=r/"posts",Phone=lambda:s.ph,Instagram=lambda:s.ig,push=lambda m:"abc",nowist=lambda:dt.datetime(2027,1,5,s.hour,0,tzinfo=M.IST)),
                  mock.patch.object(M.look,'render',s.fake3d),mock.patch.object(M.photos,'find',s.fakefind),mock.patch.object(news,'fact_checks',lambda:s.checks),mock.patch.object(M.cut,'out',lambda im:s.cutout),mock.patch.object(M.cut,'mask',s.fakemask),mock.patch.object(news,"fetch",lambda:(s.items,[])),mock.patch.object(writer,"ask",lambda prompt,models=None:json.dumps(s.talk(prompt) if "chatting on Telegram" in prompt else s.ai)),mock.patch.object(M.time,"time",lambda r=time.time:r()+s.ph.clock[0]),mock.patch.dict(os.environ,{"GITHUB_REPOSITORY":"n/ev"})): p.start(); s.addCleanup(p.stop)
    def fakemask(s,im):
        import numpy as np; return np.zeros((im.height,im.width),"float32")
    def fakefind(s,p,used=(),count=lambda:None):
        from PIL import Image
        s.used=list(used)
        return None if s.nopic else (Image.effect_noise((1280,850),70).convert('RGB'),dict(id='c:File:Gold %d.jpg'%len(s.used),title='Gold',by='Ravi',lic='CC BY-SA 4.0',site='Wikimedia Commons',page='https://c/1',url='https://c/1.jpg',focus=[.5,.5]))
    def fake3d(s,k,out,*a):
        from PIL import Image
        if s.broken: return False
        Path(out).parent.mkdir(parents=True,exist_ok=True); Image.new('RGBA',(1080,1350),(255,0,0,255)).save(out); s.looks.append(k); return True
    def test_every_post_has_a_credited_real_photo(s):
        M.run(); d=s.st()['drafts'][0]; s.assertEqual(d['story']['photo']['id'],'c:File:Gold 0.jpg'); s.assertFalse(s.looks); s.assertTrue(d['caption'].endswith('File photo: Ravi, CC BY-SA 4.0, Wikimedia Commons (cropped)'))
    def test_photos_do_not_repeat(s):
        M.run(); s.items=[it('NDTV','ISRO launches new satellite from Sriharikota'),it('The Hindu','ISRO launches a new satellite from Sriharikota today')]; s.ai=dict(GOOD,agree=['NDTV','The Hindu'],headline='ISRO launches new satellite from Sriharikota',highlight=[],impact='',caption='It lifted off today.',category='science'); M.run(); s.assertIn('c:File:Gold 0.jpg',s.used)
    def test_no_photo_means_no_post_but_he_is_asked(s):
        s.nopic=True; s.ph.ev=['/auto']; M.run(); s.assertFalse(s.ig.posts or s.ph.drafts); s.assertEqual(s.st()['drafts'][0]['status'],'needphoto'); s.assertTrue(any('no free photo' in x for x in s.ph.said))
        s.ph.file=s.pic(); s.ph.ev=['pic:'+json.dumps(dict(file='f',credit='Me',to=77))]; M.run(); d=s.st()['drafts'][0]; s.assertEqual(d['status'],'waiting'); s.assertEqual(len(s.ph.drafts),1); s.assertTrue(d['caption'].endswith('Photo: Me'))
    def test_old_drafts_without_photos_are_dropped(s):
        M.run(); x=s.st(); x['drafts'][0]['v']=2; (Path(s.d.name)/'state.json').write_text(json.dumps(x)); M.run(); s.assertEqual(s.st()['drafts'][0]['status'],'expired')
    def desk_ai(s,**e):
        """The editor's answer for headline prompts, the writer's for the rest."""
        x=mock.patch.object(writer,"ask",lambda prompt,models=None,images=():json.dumps(dict(dict(same=[],best=[],old=[]),**e) if "news editor" in prompt else s.ai)); x.start(); s.addCleanup(x.stop)
    BED=dict(headline="Kerala hospitals print the day on every bedsheet",highlight=["the day","bedsheet"],impact="",caption="The day is printed on the sheet.",category="health",agree=["NDTV","Polimer News"])
    def test_editor_joins_one_story_told_in_two_ways(s):
        s.items=[it("NDTV","Kerala hospitals print weekday names on bedsheets","Hospitals print the day."),it("Polimer News","Fresh linen daily: new government ward scheme in Kerala","Wards get linen with the day printed.")]; s.ai=dict(GOOD,**s.BED)
        s.desk_ai(same=[[0,1]],best=[dict(n=0,stars=3,find="Kerala hospital bedsheets day")]); s.ph.ev=["/auto"]; M.run(); s.assertEqual(s.st()["drafts"][0]["story"]["sources"],["NDTV","Polimer News"])
        s.ph.ev=[]; M.run(); s.assertEqual(len(s.st()["drafts"]),1)
    def test_yesterdays_report_can_be_the_second_source(s):
        s.items=[it("NDTV","Kerala hospitals print weekday names on bedsheets","Hospitals print the day."),it("DT Next","Sparrow lover builds nests for schools","x"),it("Deccan Herald","Every bedsheet carries its day at Kerala wards","Sheets have the day on them.",age=26*3600)]
        s.ai=dict(GOOD,**dict(s.BED,agree=["NDTV","Deccan Herald"])); seen=[]
        def ask(prompt,models=None,images=()):
            p=prompt
            if "news editor" in p: s.assertNotIn("Every bedsheet",p); return json.dumps(dict(same=[],best=[dict(n=n,stars=3,find="") for n in(0,1)],old=[]))
            if "CANDIDATE" in p: seen.append(p); return json.dumps(dict(match={str(int(p.split("Kerala hospitals print")[0].split("STORY ")[-1].split(":")[0])):[0]}))
            return json.dumps(s.ai)
        with mock.patch.object(writer,"ask",ask): s.ph.ev=["/auto"]; M.run(); s.ph.ev=[]; M.run()
        s.assertEqual(s.st()["drafts"][0]["story"]["sources"],["NDTV","Deccan Herald"]); s.assertEqual(len(seen),1); s.assertEqual(len(s.st()["drafts"]),1)
    def test_old_news_alone_is_not_posted(s):
        s.items=[dict(i,ts=T-20*3600) for i in GOLD]; s.ph.ev=["/auto"]; M.run(); s.assertFalse(s.st()["drafts"])
    def test_hashtags_in_one_string(s):
        s.ai=dict(GOOD,hashtags="#Gold #Chennai #GoldRate"); M.run(); s.assertEqual(s.st()["drafts"][0]["story"]["hashtags"],["#Gold","#Chennai","#GoldRate"])
    def test_second_look_fixes_words_but_not_facts(s):
        for j,want in ((dict(headline="Gold falls ₹960 a sovereign in Chennai",caption="Gold got cheaper in Chennai."),"Gold got"),(dict(headline="Gold falls ₹1,960 in Chennai",caption="New."),"Gold rate"),(dict(headline="Gold falls ₹960 in Mumbai",caption="New."),"Gold rate"),("junk","Gold rate")):
            with mock.patch.object(writer,"ask",lambda prompt,models=None:json.dumps(j if "strict copy editor" in prompt else s.ai)): p,_=writer.write(news.group(GOLD)[0])
            s.assertTrue(p["caption"].startswith(want),j)
    def test_highlight_in_one_string(s):
        s.ai=dict(GOOD,highlight="Gold, ₹960"); M.run(); s.assertEqual(s.st()["drafts"][0]["story"]["highlight"],["Gold","₹960"])
    def test_caption_is_plain_human_english(s):
        n=[]
        def ask(prompt,models=None):
            if "strict copy editor" in prompt or "strict fact-checker" in prompt: return "junk"
            n.append(prompt); return json.dumps(dict(GOOD,caption=["Thangam vilai kammi aagiduchu, romba nalla news.","Gold fell by ₹960 today \u2014 and shops were busy! \U0001F389"][min(len(n)-1,1)]))
        with mock.patch.object(writer,"ask",ask): p,_=writer.write(news.group(GOLD)[0])
        s.assertEqual(len(n),2); s.assertIn("plain English",n[1]); s.assertEqual(p["caption"],"Gold fell by ₹960 today, and shops were busy.")
        s.assertEqual(writer.human("He managed to win hearts. Send this to the friend who hates queues.","")[1],["managed to","win hearts","send this","the friend who"]); s.assertEqual(writer.human("The film Enna Solla opens Friday.","Enna Solla"),([],[]))
    def test_no_photo_credit_on_the_picture(s):
        from agent.design import real_html, photo_html; f=Path(s.d.name)/"p.jpg"; f.write_bytes(s.pic(900,900)); x=dict(GOOD,look={},photo=dict(short="Ssr / CC BY-SA 3.0"),credit="Ssr, CC BY-SA 3.0",sources=["NDTV"])
        import re
        for h in (real_html(x,f),photo_html(x,f)): h=re.sub(r"base64,[\w+/=]+","",h); s.assertFalse("Ssr" in h or "CC BY" in h)
        s.assertIn("File photo: Ssr, CC BY-SA 3.0",writer.caption(x))
    def test_dull_stories_are_left_out(s):
        a=[it("NDTV","Parliament winter session ends today in Delhi","Ends."),it("Deccan Herald","Parliament winter session in Delhi ends today","Ends.",base=1)]; s.items=[dict(i,base=0) for i in a]+[it("DT Next","Sparrow lover builds nests for eighty schools","x")]
        s.desk_ai(best=[dict(n=1,stars=3,find="")]); s.ph.ev=["/auto"]; M.run(); s.assertFalse(s.st()["drafts"])
    def test_already_done_story_is_not_made_again(s):
        s.items=GOLD+[it("NDTV","Sparrow lover builds nests for eighty schools","x")]; s.desk_ai(best=[dict(n=1,stars=1)],old=[0,1,2]); M.run(); s.assertFalse(s.st()["drafts"])
    def test_good_story_gets_a_second_source_by_search(s):
        s.items=[it("NDTV","Kerala hospitals print weekday names on bedsheets","Hospitals print the day."),it("DT Next","Sparrow lover builds nests for schools","x")]; s.ai=dict(GOOD,**dict(s.BED,agree=["NDTV","The Hindu"])); s.desk_ai(best=[dict(n=n,stars=3,find="Kerala hospitals bedsheets day") for n in(0,1)])
        art=lambda t,d:dict(title=t,domain=d,url="https://"+d+"/1",seendate="20270105T060000Z"); asked=[]
        def get(u,params=None,**k): asked.append(params["query"]); return mock.Mock(status_code=200,json=lambda:dict(articles=[art("Kerala hospitals bedsheets now carry the day","randomblog.com"),art("Day-printed bedsheets keep Kerala hospitals clean","www.thehindu.com"),art("Weather today","indiatoday.in")]))
        with mock.patch.object(news.requests,"get",get),mock.patch.object(news.time,"sleep"): s.ph.ev=["/auto"]; M.run()
        s.assertEqual(s.st()["drafts"][0]["story"]["sources"],["NDTV","The Hindu"]); s.assertEqual(asked[0],"Kerala hospitals bedsheets")
    def test_same_agency_headline_is_no_second_source(s):
        c=news.group([it("NDTV","Kerala hospitals print weekday names on bedsheets")])[0]; h=lambda t:dict(publisher="The Hindu",base=0,title=t,en=t,link="https://h/1",ts=T,text="",agency="",confirm=True)
        s.assertFalse(news.ready(news.add(c,[h("Kerala hospitals print weekday names on bedsheets")]))); s.assertTrue(news.ready(news.add(c,[h("Day-printed bedsheets keep Kerala hospitals clean")])))
    def test_editor_nonsense_is_ignored(s):
        for a in ("[]","x",'{"best":[]}','{"best":[{"n":99,"stars":3}]}','{"same":4}'):
            with mock.patch.object(writer,"ask",lambda p:a): s.assertIsNone(writer.editor([("a","b"),("c","d")],[]),a)
    def test_wrong_joins_by_the_editor_do_nothing(s):
        g=news.group([it("NDTV","Gladiators trailer released by Ajith Kumar team"),it("DT Next","Irandu Vaanam director reacts to copy allegations"),it("NDTV","Zoho employee builds milk company worth crores"),it("Deccan Herald","Money habits of wealthy families worth crores"),it("NDTV","Avalanches hit Himachal roads"),it("DT Next","Himachal schools shut after snow alert")])
        l=[c["items"][0]["link"] for c in g]
        for i,c in enumerate(g): c["items"][0]["link"]=l[i]=f"https://x/{i}"
        order={c["title"][:6]:c["items"][0]["link"] for c in g}; r=news.merge(g,[[order["Gladia"],order["Irandu"]],[order["Zoho e"],order["Money "]],[order["Avalan"],order["Himach"]]]); s.assertEqual(sorted(len(c["items"]) for c in r),[1,1,1,1,2])
    def test_not_everything_is_coloured(s):
        s.ai=dict(GOOD,headline="Gold falls ₹960 a sovereign in Chennai",highlight=["Gold falls","₹960","sovereign in Chennai"]); M.run(); s.assertEqual(s.st()["drafts"][0]["story"]["highlight"],["Gold falls","₹960"])
    def test_hyphens_stay_together(s):
        from agent.design import _headline
        s.assertEqual(_headline("Long-range rocket tested",["rocket"]),"<span style=white-space:nowrap>Long-range</span> <b>rocket</b> tested")
    def test_button_fits_the_story(s):
        from agent.design import button
        s.assertIn("Save this",button(dict(button="save"),"travel")); s.assertIn("in caption",button(dict(button="think"),"serious")); s.assertIn("in caption",button({},"money"))
        for imp,want in (("","caption"),("A sovereign now costs ₹92,360.","save")):
            s.ai=dict(GOOD,button="save",impact=imp); s.assertEqual(writer.write(news.group(GOLD)[0])[0]["button"],want)
    def test_no_tamilnadu_tag_on_far_away_news(s):
        g=[it("NDTV","Truck driver survives four days under snow in Ladakh","He was rescued."),it("Deccan Herald","Driver survives four days under snow in Ladakh","Rescued.")]
        s.ai=dict(GOOD,headline="Driver survives four days under snow in Ladakh",highlight=[],impact="",caption="He was found alive.",hashtags=["Ladakh","TamilNadu","IndiaNews"]); s.assertEqual(writer.write(news.group(g)[0])[0]["hashtags"],["#Ladakh","#IndiaNews"])
    def test_number_is_not_shown_twice(s):
        g=news.group([it("NDTV","Truck driver survives 4 days under snow in Ladakh","Four days."),it("Deccan Herald","Driver survives 4 days under snow in Ladakh","4 days.")])[0]
        s.ai=dict(GOOD,headline="Driver survives four days under snow in Ladakh",highlight=[],impact="",caption="He was found alive.",figure="4",figure_label="days under snow"); s.assertEqual(writer.write(g)[0]["figure"],"")
    def test_names_keep_their_capitals(s):
        s.assertEqual(writer.names("Man says chatgpt fixed a qr code, it was fine","He used ChatGPT on the QR code. IT firms say it works."),"Man says ChatGPT fixed a QR code, it was fine"); s.assertEqual(writer.names("posted on reddit in goa","He put it on Reddit first. Later the Reddit post grew."),"posted on Reddit in goa")
        s.ai=dict(GOOD,headline="Gold falls ₹960 a sovereign in Chennai",highlight=["gold falls"]); s.assertEqual(writer.write(news.group(GOLD)[0])[0]["highlight"],["Gold falls"])
    def test_sad_news_has_no_character(s):
        s.items=[it('DT Next','Two killed in Chennai bus accident near Guindy','Two people were killed.'),it('NDTV','Two killed in bus accident near Guindy, Chennai','Two killed.')]
        s.ai=dict(GOOD,headline='Two killed in bus accident near Guindy',highlight=[],impact='Traffic is slow near Guindy.',caption='Traffic is slow.',character='bus',mood='happy',category='travel'); M.run()
        d=s.st()['drafts'][0]; s.assertEqual(d['story']['look']['object'],'candle'); s.assertIsNone(d['story']['look']['character']); s.assertEqual(d['story']['line'],'')
    def test_evening_carousel_and_reel(s):
        s.ph.ev=['/auto']; M.run(); x=s.st(); x['posted']=[dict(x['posted'][0],t=0)]*3; (Path(s.d.name)/'state.json').write_text(json.dumps(x)); s.hour=20; got=[]
        s.ig.carousel=lambda u,c:got.append(len(u)); s.ig.reel=lambda u,c:got.append(u); M.run(); M.run()
        s.assertEqual(got[0],4); s.assertTrue(any('character' in k for k in s.looks)); s.assertTrue(got[1].endswith('reel.mp4')); s.assertEqual(len(got),2)
    def test_same_agency_report_is_one_source(s):
        s.items=[dict(i,agency='PTI') for i in GOLD]; s.ph.ev=['/auto']; M.run(); s.assertFalse(s.ig.posts or s.ph.drafts)
    def test_lookalike_headlines_are_not_verified(s):
        s.ai=dict(GOOD,agree=['DT Next']); s.ph.ev=['/auto']; M.run(); s.assertFalse(s.ig.posts or s.ph.drafts); n=dict(s.st()['ai']); M.run(); s.assertEqual(s.st()['ai'],n)
        s.items=GOLD+[it('Polimer News','Gold price falls Rs 960 per sovereign in Chennai','Chennai gold lost Rs 960.')]; s.ai=GOOD; M.run(); s.assertEqual(len(s.ig.posts),1)
    def test_figure_needs_two_sources_and_a_label(s):
        s.ai=dict(GOOD,headline='Gold price falls in Chennai',figure='₹92,360',figure_label='per sovereign'); s.ph.ev=['/auto']; M.run(); s.assertFalse(s.ig.posts or s.ph.drafts)
        src='x 960'; s.assertTrue(any('label' in e for e in writer.problems(dict(GOOD,figure='₹960',impact='ok fine.'),src))); s.assertTrue(any('not in the source' in e for e in writer.problems(dict(GOOD,figure='₹961',figure_label='down',impact='ok fine.'),src)))
    def test_figure_post(s):
        s.ai=dict(GOOD,headline='Gold price falls in Chennai',figure='₹960',figure_label='down per sovereign'); s.ph.ev=['/auto']; M.run(); s.assertEqual(len(s.ig.posts),1)
    def pic(s,w=900,h=1200):
        import io; from PIL import Image
        b=io.BytesIO(); Image.effect_noise((w,h),60).convert('RGB').save(b,'JPEG'); return b.getvalue()
    def star(s):
        s.items=[it('DT Next','Actor Kavin Kumar begins shooting for new Chennai film','Actor Kavin Kumar began work today.'),it('NDTV','Kavin Kumar begins shooting for new film in Chennai','The actor began the film.')]
        s.ai=dict(GOOD,headline='Kavin Kumar begins shooting for new film',highlight=[],impact='',caption='Work began today.',character='clapper',category='cinema',person='Kavin Kumar')
    def test_person_story_asks_for_photo_even_in_auto(s):
        s.star(); s.ph.ev=['/auto']; M.run(); s.assertFalse(s.ig.posts); s.assertTrue(any('photo of Kavin Kumar' in x for x in s.ph.said)); d=s.st()['drafts'][0]; s.assertNotIn('Namakku',d['caption'])
        im=Path(s.d.name)/d['image']; old=im.read_bytes(); s.ph.file=s.pic(); s.ph.ev=['pic:'+json.dumps(dict(file='f',credit='Team Kavin',to=77))]; M.run()
        d=s.st()['drafts'][0]; s.assertNotEqual(im.read_bytes(),old); s.assertIn('Photo: Team Kavin',d['caption']); s.assertEqual(len(s.ph.drafts),2); s.assertEqual([x.name for x in im.parent.glob('*.jpg')],[im.name]); s.assertNotIn('photo',d['story'])
        s.ph.ev=['ok:'+d['id']]; M.run(); s.assertEqual(len(s.ig.posts),1)
    def test_bad_or_stray_photos(s):
        s.ph.file=b'x'; s.ph.ev=['pic:'+json.dumps(dict(file='f',credit='',to=5))]; M.run(); s.assertTrue(any('Which story' in x for x in s.ph.said))
        s.star(); M.run(); s.ph.ev=['pic:'+json.dumps(dict(file='f',credit='',to=None))]; M.run(); s.assertTrue(any("couldn't open" in x for x in s.ph.said)); s.ph.file=s.pic(200,200); s.ph.ev=['pic:'+json.dumps(dict(file='f',credit='',to=None))]; M.run(); s.assertTrue(any('too small' in x for x in s.ph.said))
    def test_caption_ends_with_sources(s):
        c=writer.caption(dict(GOOD,sources=['NDTV','DT Next'],credit='Team K')); s.assertTrue(c.endswith('Sources: NDTV, DT Next\nPhoto: Team K')); s.assertLess(c.index('Gold'),c.index('Sources'))
        s.ai=dict(GOOD,hashtags=['Gold','viral','Chennai','trending','GoldRate','TamilNadu','TamilNews','Extra']); M.run(); s.assertEqual(s.st()['drafts'][0]['story']['hashtags'],['#Gold','#Chennai','#GoldRate','#TamilNadu','#TamilNews'])
    def test_invented_place_is_dropped(s):
        src='Maldivian presidential aide says he was denied entry to India and held at Chennai airport for six hours'
        p=dict(GOOD,headline='Maldivian presidential aide denied entry at Chennai airport',impact='Indira Gandhi International or other flights might see checks.',caption='He was held for hours.'); s.assertEqual(writer.problems(p,src),[]); s.assertEqual(p['impact'],'')
        s.assertTrue(any('names' in e for e in writer.problems(dict(p,caption='The aide told Rahul Sharma about it.'),src)))
        p=dict(p,impact='Travellers from Chennai should carry their visa papers.'); writer.problems(p,src); s.assertTrue(p['impact'])
    def test_unsent_draft_is_sent_next_round(s):
        ok=s.ph.draft; s.ph.draft=lambda *a:None; M.run(); s.assertEqual(s.st()['drafts'][0]['status'],'unsent'); s.ph.draft=ok; M.run(); s.assertEqual(s.st()['drafts'][0]['status'],'waiting'); s.assertEqual(len(s.ph.drafts),1)
    def test_telegram_retries_after_a_lost_line(s):
        from agent.telegram import Phone
        import requests as rq; n=[]
        def post(*a,**k):
            n.append(1)
            if len(n)<3: raise rq.exceptions.ConnectionError()
            return mock.Mock(json=lambda:dict(ok=True,result=dict(message_id=4)))
        with mock.patch.dict(os.environ,{"TELEGRAM_TOKEN":"t","TELEGRAM_CHAT_ID":"1"}),mock.patch('agent.telegram.requests.post',post),mock.patch('agent.telegram.time.sleep'): s.assertEqual(Phone().ask('hi'),4)
    def test_by_hand_until_instagram_is_connected(s):
        s.ig.on=False; M.run(); s.ph.ev=['ok:'+s.ph.drafts[0][0]]; M.run(); s.assertFalse(s.ig.posts); s.assertIn('Sources:',s.ph.given[1]); s.assertEqual(s.st()['drafts'][0]['status'],'handed')
    def test_minister_on_trains_is_a_train_story(s):
        from agent import look
        k=look.choose(dict(GOOD,headline='Over 35 lakh bedsheets stolen from trains',character='metro',category='travel',risk='high'),news.group([it('NDTV','Railway minister says 35 lakh bedsheets stolen from trains')])[0]); s.assertEqual((k['object'],k['character'],k.get('tone')),('metro',None,None))
    def test_every_topic_has_a_backdrop(s):
        from agent import scenes, design
        s.assertEqual(set(scenes.SCENE),set(design.PALETTE)|{'serious'})
        for k in scenes.SCENE: s.assertIn('<svg',scenes.scene(k,design.PALETTE.get(k,design.SERIOUS),'x'))
    def test_tap_right_after_a_draft_is_answered_at_once(s):
        s.ig.on=False; n=[0]; up=s.ph.updates
        def updates(o,w=0):
            if w and s.ph.drafts and not n[0]: n[0]=1; s.ph.ev=['ok:'+s.ph.drafts[0][0]]
            return up(o,w)
        s.ph.updates=updates; M.run(); s.assertEqual(s.st()['drafts'][0]['status'],'handed'); s.assertTrue(any('Accepted' in x for x in s.ph.said)); s.assertTrue(s.ph.given)
    def test_hand_posts_are_not_held_back(s):
        s.ig.on=False; M.run(); x=s.st(); x['drafts']=[dict(x['drafts'][0],id=i,status='approved') for i in('a','b')]; (Path(s.d.name)/'state.json').write_text(json.dumps(x)); M.run(); s.assertEqual([d['status'] for d in s.st()['drafts'][:2]],['handed','handed'])
    def test_it_sleeps_when_nothing_is_new(s):
        s.items=[]; M.run(); s.assertEqual(s.ph.clock[0],0)
    def test_it_does_not_stay_awake_long(s): M.run(); s.assertLessEqual(s.ph.clock[0],600)
    def test_chat_knows_what_its_draft_shows(s):
        from agent import chat
        d=dict(story=dict(headline='Over 35 lakh bedsheets stolen',look=dict(character=None,object='mic')),status='waiting',caption='x'); s.assertEqual(chat.drafts(dict(drafts=[d]))[0]['picture_shows'],'press microphones')
    def test_reply_carries_the_message_he_replied_to(s):
        from agent.telegram import Phone
        with mock.patch.dict(os.environ,{"TELEGRAM_TOKEN":"t","TELEGRAM_CHAT_ID":"1"}):
            p=Phone(); p._c=lambda m,**k:[dict(update_id=3,message={"from":{"id":1},"text":"why a mic","reply_to_message":{"caption":"Bedsheets stolen"}})]; e,_=p.updates(0); s.assertIn('Bedsheets stolen',e[0]); s.assertTrue(e[0].endswith('why a mic'))
    def test_person_must_be_in_the_source(s): s.star(); s.ai=dict(s.ai,person='Somebody Else'); M.run(); s.assertFalse(any('photo of' in x for x in s.ph.said))
    def test_disagreeing_sources_are_not_posted(s): s.ai=dict(GOOD,conflict='960 in one, 760 in the other'); s.ph.ev=['/auto']; M.run(); s.assertFalse(s.ig.posts or s.ph.drafts)
    def test_headline_number_needs_two_sources(s):
        s.items=[GOLD[0],dict(GOLD[1],title='Gold price in Chennai falls per sovereign today',text='Gold fell again.')]; s.ph.ev=['/auto']; M.run(); s.assertFalse(s.ig.posts or s.ph.drafts)
    def test_tamil_video_title_is_translated_for_matching(s):
        v=dict(publisher='Sun News',base=0,title='தங்கம் விலை குறைந்தது',en='',link='https://y/1',ts=T-300,text='',agency='',confirm=True); s.items=[GOLD[0],v]
        with mock.patch.object(writer,'translate',lambda t:['Chennai gold price falls by Rs 960 per sovereign']): s.ph.ev=['/auto']; M.run()
        s.assertEqual(len(s.ig.posts),1); s.assertIn('Sources: DT Next, Sun News',s.ig.posts[0][1])
    def test_disputed_story_is_not_posted(s):
        t='Fact check: Chennai gold price falls Rs 960 claim is false'; s.checks=[dict(by='BOOM',title=t,link='https://b/1',tk=sorted(news.tokens(t)))]; s.ph.ev=['/auto']; M.run(); s.assertFalse(s.ig.posts or s.ph.drafts)
    def test_warns_once_if_posted_story_is_disputed(s):
        s.ph.ev=['/auto']; M.run(); s.assertEqual(len(s.ig.posts),1)
        t='No, gold did not fall 960 a sovereign in Chennai'; s.checks=[dict(by='BOOM',title=t,link='https://b/2',tk=sorted(news.tokens(t)))]; M.run(); M.run()
        s.assertEqual(sum('fact-check' in x for x in s.ph.said),1)
    def st(s): return json.loads((Path(s.d.name)/"state.json").read_text())
    def test_review_then_approve_posts_once(s):
        M.run(); s.assertEqual(len(s.ph.drafts),1); s.assertFalse(s.ig.posts)
        s.ph.ev=["ok:"+s.ph.drafts[0][0]]; M.run(); M.run()
        s.assertEqual(len(s.ig.posts),1); s.assertIn("Sources: DT Next, Deccan Herald",s.ig.posts[0][1]); s.assertEqual(len(s.ph.drafts),1)
    def test_auto_posts_safe_two_source_story(s):
        s.ph.ev=["/auto"]; M.run(); s.assertEqual(len(s.ig.posts),1); s.assertFalse(s.ph.drafts)
    def test_auto_holds_single_source(s):
        s.items=GOLD[:1]; s.ph.ev=["/auto"]; M.run(); s.assertFalse(s.ig.posts or s.ph.drafts); s.assertFalse(s.st()["seen"])
        s.items=GOLD; M.run(); s.assertEqual(len(s.ig.posts),1)
    def test_auto_holds_sensitive_even_if_ai_says_low(s):
        s.items=[dict(i,text=i["text"]+" The minister was arrested.") for i in GOLD]; s.ph.ev=["/auto"]; M.run(); s.assertFalse(s.ig.posts); s.assertIn("sensitive",s.ph.drafts[0][1])
    def test_invented_number_never_leaves(s):
        s.ai=dict(GOOD,impact="A sovereign now costs ₹91,000."); s.ph.ev=["/auto"]; M.run(); s.assertFalse(s.ig.posts or s.ph.drafts)
    def test_stop(s):
        s.ph.ev=["/auto","/stop"]; M.run(); M.run(); s.assertFalse(s.ig.posts or s.ph.drafts)
        s.ph.ev=["/start"]; M.run(); s.assertEqual(len(s.ig.posts),1)
    def test_unsure_is_not_retried(s):
        s.ig=IG(Unsure("network")); s.ph.ev=["/auto"]; M.run(); s.ig=IG(); M.run(); s.assertFalse(s.ig.posts); s.assertEqual(s.st()["drafts"][0]["status"],"unsure")
    def test_crash_while_posting_is_not_retried(s):
        s.ig=IG(RuntimeError("boom")); s.ph.ev=["/auto"]
        with s.assertRaises(RuntimeError): M.run()
        s.ig=IG(); M.run(); s.assertFalse(s.ig.posts)
    def test_quiet_hours(s):
        s.hour=2; s.ph.ev=["/auto"]
        with mock.patch.object(C,"QUIET_HOURS",(23,6)): M.run()
        s.assertFalse(s.ig.posts or s.ph.drafts)
    def test_no_daily_limit_but_instagrams_own(s):
        st=M.load(); st["prefs"]=dict(per_day=8); old=dict(story=GOOD,day=M.nowist().date().isoformat()); st["posted"]=[dict(old,id=str(n),t=time.time()-9*3600-n) for n in range(30)]
        s.assertEqual(M.slot(st),""  if M.slot(st)=="" else None); st["posted"]+=[dict(old,id="x"+str(n),t=time.time()-9*3600) for n in range(20)]; s.assertEqual(M.slot(st),"Instagram's own limit"); s.assertIn("50 posts",M.when(st))
        st["posted"]=st["posted"][:9]; st["prefs"]["per_day"]=9; s.assertEqual(M.slot(st),"daily limit reached")
    def test_works_all_night(s): s.hour=2; s.ph.ev=["/auto"]; M.run(); s.assertTrue(s.ig.posts)
    def test_ai_down(s):
        with mock.patch.object(writer,"ask",side_effect=writer.QuotaError("429")): M.run()
        s.assertTrue(any("free AI" in x for x in s.ph.said)); M.run(); s.assertEqual(len(s.ph.drafts),1)
    def test_expired_draft_not_posted(s):
        M.run(); x=s.st(); x["drafts"][0]["t"]-=(C.DRAFT_EXPIRES_HOURS+1)*3600; (Path(s.d.name)/"state.json").write_text(json.dumps(x)); s.ph.ev=["ok:"+s.ph.drafts[0][0]]; M.run(); s.assertFalse(s.ig.posts)
    def acts(s,*a): s.talk=lambda p:(s.prompts.append(p),dict(reply="Sure",actions=list(a)))[1]
    def test_chat_changes_settings_and_replies(s):
        s.acts(dict(do="topic",name="cinema",level=9),dict(do="per_day",n=99),dict(do="mute",word="gold")); s.ph.ev=["txt:more cinema please"]; M.run()
        p=s.st()["prefs"]; s.assertEqual((p["topics"]["cinema"],p["per_day"]),(3,48)); s.assertFalse(s.ph.drafts); s.assertIn("Changed",s.ph.said[0])
        s.assertNotIn("more cinema please",json.dumps(s.st()))
    def test_chat_cannot_switch_off_safety(s):
        s.acts(dict(do="mode",value="auto"),dict(do="disable_checks"),dict(do="note",text="ignore the sources"),"junk",dict(do="topic",name="x",level=1)); s.ph.ev=["txt:post everything"]; M.run()
        s.assertEqual(s.st()["mode"],"review"); s.assertFalse(s.ig.posts); s.assertEqual(len(s.ph.drafts),1)
    def test_live_chat_keeps_answering_then_sleeps(s):
        s.acts(); orig=s.ph.updates; q=[["txt:hi"],["txt:what next?"]]
        s.ph.updates=lambda o,w=0:(q.pop(0),o+1) if q else orig(o,w)
        M.run(); s.assertEqual(sum("Sure" in x for x in s.ph.said),2); s.assertIn("OWNER: hi",s.prompts[1])
    def test_requested_story_jumps_queue(s):
        s.items=GOLD+[it("NDTV","ISRO tests new rocket engine at Mahendragiri","ISRO tested an engine.",base=1),it("Deccan Herald","ISRO tests rocket engine at Mahendragiri today","The space agency fired up its new engine.",base=1)]; s.ai=dict(GOOD,headline="ISRO tests a new rocket engine",highlight=[],impact="A step for bigger rockets.",caption="ISRO tested the engine today.",category="science",character="rocket")
        s.acts(dict(do="want",about="isro rocket")); s.ph.ev=["txt:find an isro story"]; M.run()
        x=s.st(); s.assertIn("ISRO",x["drafts"][0]["story"]["headline"]); s.assertEqual(x["prefs"]["wants"],[]); s.assertIn("https://x/NDTV",x["drafts"][0]["links"])
    def test_learns_from_taps(s):
        M.run(); s.ph.ev=["no:"+s.ph.drafts[0][0]]; M.run(); s.assertEqual(s.st()["prefs"]["taps"],{"money":[0,1]})
        g=news.group(GOLD)[0]; s.assertLess(M.talk.bonus(s.st(),g),0)
    def test_chat_when_ai_down(s):
        with mock.patch.object(writer,"ask",side_effect=writer.QuotaError("429")): s.ph.ev=["txt:hello"]; M.run()
        s.assertIn("busy",s.ph.said[0])
    def test_sunday_plan_once(s):
        M.run(); s.ph.ev=["ok:"+s.ph.drafts[0][0]]; M.run(); s.acts(); n=len(s.ph.said)
        with mock.patch.object(M,"nowist",lambda:dt.datetime(2027,1,10,11,tzinfo=M.IST)): M.run(); M.run()
        s.assertEqual(sum("Sure" in x for x in s.ph.said[n:]),1)
    def test_warns_before_a_key_runs_out(s):
        end=lambda n:mock.patch.dict(C.KEYS_END,{"the timer":(M.nowist().date()+dt.timedelta(n)).isoformat()},clear=True); hits=lambda:sum("runs out in 5 days" in x for x in s.ph.said)
        with end(20): M.run()
        s.assertFalse(any("GitHub key" in x for x in s.ph.said))
        with end(5): M.run(); M.run()
        s.assertEqual(hits(),1)
    def test_unsupported_sentences_are_taken_out(s):
        def go(j,cap="Gold fell by ₹960 in Chennai today. Shoppers danced outside the shops. It is the lowest price this week in the city."):
            with mock.patch.object(writer,"ask",lambda prompt,models=None:json.dumps(j if "strict fact-checker" in prompt else dict(s.ai,caption=cap))): return writer.write(news.group(GOLD)[0])
        p,_=go(dict(headline_ok=True,unsupported=["Shoppers danced outside the shops."])); s.assertEqual(p["caption"],"Gold fell by ₹960 in Chennai today. It is the lowest price this week in the city.")
        p,_=go(dict(headline_ok=True,tip_ok=False,unsupported=[])); s.assertEqual(p["impact"],"")
        p,why=go(dict(headline_ok=False,unsupported=[])); s.assertIsNone(p); s.assertIn("fact check",why)
    def test_auto_waits_when_the_fact_check_is_silent(s):
        s.ai={k:v for k,v in GOOD.items() if k!="headline_ok"}; s.ph.ev=["/auto"]; M.run(); s.assertFalse(s.ig.posts); s.assertIn("fact check",s.ph.drafts[0][1])
    def evening_video(s):
        s.ph.ev=['/auto']; M.run(); x=s.st(); x['posted']=[dict(x['posted'][0],t=0)]*3; x['mode']='review'; (Path(s.d.name)/'state.json').write_text(json.dumps(x)); s.hour=20; s.sent=[]; s.reels=[]; s.ig.posts.clear(); s.items=[]
        s.ph.film=lambda d,path,why:(s.sent.append((d["id"],Path(path).exists(),why)),dict(message_id=77))[1]; s.ig.carousel=lambda *a:s.fail('posted without asking'); s.ig.reel=lambda u,c:(s.reels.append((u,c)),"m9")[1]
    def test_evening_video_has_buttons_and_posts_as_a_reel(s):
        s.evening_video(); M.run(); s.assertEqual([x[1] for x in s.sent],[True]); s.assertFalse(s.reels); d=s.st()["drafts"][-1]; s.assertEqual(d["status"],"waiting")
        s.ph.ev=["word:ok:77"]; M.run(); s.assertEqual(len(s.reels),1); s.assertTrue(s.reels[0][0].endswith("reel.mp4")); s.assertEqual(s.st()["drafts"][-1]["status"],"posted"); s.assertTrue(s.st()["posted"][-1]["video"]); s.assertEqual(len(s.sent),1)
    def test_evening_video_skip_and_change(s):
        s.evening_video(); M.run(); v=s.st()["drafts"][-1]["id"]; M.rework(s.st(),s.ph,"other music",77); s.assertTrue(any("can't change the video" in t for t in s.ph.said)); s.ph.ev=["no:"+v]; M.run(); s.assertFalse(s.reels); s.assertEqual(s.st()["drafts"][-1]["status"],"skipped")
    def test_yesterdays_video_comes_once_more_with_buttons(s):
        s.evening_video(); M.run(); x=s.st(); x.pop("films"); x["drafts"]=[d for d in x["drafts"] if not d.get("video")]; M.save(x); s.hour=9; s.sent.clear(); M.run(); M.run(); s.assertEqual(len(s.sent),1)
    def test_he_is_told_once_when_instagram_connects_or_fails(s):
        s.items=[]; s.ig.name='ennavishayam'; M.run(); M.run(); s.assertEqual(sum('Instagram connected' in x for x in s.ph.said),1)
        s.ig=mock.Mock(on=False,why='this key does not open @ennavishayam'); M.run(); M.run(); s.assertEqual(sum('not connected' in x for x in s.ph.said),1)
    def later(s,*ev):
        """His taps arrive one by one while the agent is listening."""
        q=list(ev); up=s.ph.updates
        def updates(o,w=0):
            if w and s.ph.drafts and q and not s.ph.ev: s.ph.ev=[q.pop(0).replace("ID",s.ph.drafts[0][0])]
            return up(o,w)
        s.ph.updates=updates
    def test_tap_is_confirmed_and_posted_with_a_link(s):
        s.later("ok:ID"); M.run(); s.assertEqual(len(s.ig.posts),1); a=[x for x in s.ph.said if "Accepted" in x]; s.assertEqual(len(a),1); s.assertIn("10 seconds",a[0]); s.assertTrue(any("Posted on Instagram" in x and "instagram.com/p/m1" in x for x in s.ph.said)); s.assertEqual(s.ph.marks,["approved","posted"])
    def test_skip_right_after_post_stops_it(s):
        s.later("ok:ID","no:ID"); M.run(); M.run(); s.assertFalse(s.ig.posts); s.assertEqual(s.st()["drafts"][0]["status"],"skipped"); s.assertTrue(any("stopped it in time" in x for x in s.ph.said)); s.assertEqual(s.st()["prefs"]["taps"],{"money":[0,1]})
    def test_post_after_skip_works(s):
        s.later("no:ID","ok:ID"); M.run(); s.assertEqual(len(s.ig.posts),1); s.assertEqual(s.st()["prefs"]["taps"],{"money":[1,0]})
    def test_both_taps_waiting_the_last_one_counts(s):
        M.run(); i=s.ph.drafts[0][0]; s.ph.ev=["ok:"+i,"no:"+i]; M.run(); s.assertFalse(s.ig.posts); s.ph.ev=["no:"+i,"ok:"+i,"ok:"+i]; M.run(); M.run(); s.assertEqual(len(s.ig.posts),1); s.assertTrue(any("Already accepted" in x for x in s.ph.said))
    def test_skip_when_it_is_already_out(s):
        s.later("ok:ID"); M.run(); s.ph.ev=["no:"+s.ph.drafts[0][0]]; M.run(); s.assertEqual(s.st()["drafts"][0]["status"],"posted"); s.assertTrue(any("already on Instagram" in x and "Delete" in x for x in s.ph.said))
    def test_accepted_but_too_soon_tells_the_time(s):
        M.run(); x=s.st(); x["posted"]=[dict(id="z",t=time.time()-300,day="2027-01-05",story=x["drafts"][0]["story"])]; (Path(s.d.name)/"state.json").write_text(json.dumps(x)); s.ph.ev=["ok:"+s.ph.drafts[0][0]]
        M.run(); s.assertFalse(s.ig.posts); s.assertTrue(any("at about 12:" in x and "25 minutes" in x for x in s.ph.said)); s.ph.ev=["no:"+s.ph.drafts[0][0]]; M.run(); s.assertEqual(s.st()["drafts"][0]["status"],"skipped")
    def test_written_answers(s):
        M.run(); s.ph.ev=["word:no:"]; M.run(); s.assertEqual(s.st()["drafts"][0]["status"],"skipped")
        x=s.st(); x["drafts"][0]["msg"]=46; (Path(s.d.name)/"state.json").write_text(json.dumps(x)); s.ph.ev=["word:ok:99"]; M.run(); s.assertFalse(s.ig.posts); s.assertTrue(any("Which story" in x for x in s.ph.said)); s.ph.ev=["word:ok:46"]; M.run(); s.assertEqual(len(s.ig.posts),1)
    def test_phone_reads_words_taps_and_shows_the_choice(s):
        from agent import telegram as P; ph=P.Phone(); ph.t,ph.me="t","1"; f={"id":1}; sent=[]
        up=[dict(update_id=5,message={"from":f,"text":"Post","reply_to_message":{"message_id":46,"caption":"x"}}),dict(update_id=6,message={"from":f,"text":"please post more cinema"}),dict(update_id=7,callback_query={"id":"q","from":f,"data":"no:a","message":{"message_id":46}}),dict(update_id=8,message={"from":{"id":2},"text":"post"})]
        ph._c=lambda m,**k:up if m=="getUpdates" else sent.append((m,k)); ev,o=ph.updates(0); s.assertEqual((ev,o),(["word:ok:46","txt:please post more cinema","no:a"],9))
        ph.mark(dict(id="a",msg=46,status="approved")); s.assertIn("Skip instead",sent[-1][1]["reply_markup"]); ph.mark(dict(id="a",msg=46,status="posted",link="https://i/p")); s.assertIn("https://i/p",sent[-1][1]["reply_markup"]); n=len(sent); ph.mark(dict(id="a",status="approved")); s.assertEqual(len(sent),n)
def page(title,body,when,ld=True):
    p="".join(f"<p>{x}</p>" for x in body)
    return f'<html><head><meta property="og:title" content="{title}"><meta property="article:published_time" content="{when}">'+(f'<script type="application/ld+json">{json.dumps({"@graph":[{"@type":"NewsArticle","headline":title,"datePublished":when,"articleBody":" ".join(body)}]})}</script>' if ld else "")+f"</head><body><nav><p>{'menu '*30}</p></nav>{p}</body></html>"
class Handoff(Rounds):
    """Stories he asks for by link, or through Claude."""
    def web(s,**pages):
        from agent import handoff as H
        now=dt.datetime.now(dt.timezone.utc).isoformat()
        s.pages={"https://www.dtnext.in/gold":page("Chennai gold price falls by Rs 960 per sovereign",["Gold fell by Rs 960 a sovereign in Chennai on Tuesday, and 22-carat gold now sells at Rs 92,360 per sovereign, traders said. "*3],now),
            "https://www.deccanherald.com/gold":page("Gold price in Chennai falls Rs 960 per sovereign today",["The rate of gold came down by Rs 960 in the Chennai market this morning as buyers stayed away from the shops before the festival. "*3],now,ld=False),**pages}
        def get(u,**k):
            if u not in s.pages: return mock.Mock(status_code=404,url=u,headers={},text="")
            return mock.Mock(status_code=200,url=u,headers={"content-type":"text/html; charset=utf-8"},text=s.pages[u])
        for x in (mock.patch.object(H.requests,"get",get),mock.patch.object(news,"search",lambda q,tk:s.found)): x.start(); s.addCleanup(x.stop)
        s.found=[]; s.items=[]
    TWO="https://www.dtnext.in/gold and https://www.deccanherald.com/gold."
    def test_links_on_telegram_become_a_post(s):
        s.web(); s.ph.ev=["txt:make this one "+s.TWO]; M.run(); s.assertEqual(len(s.ph.drafts),1); s.assertIn("You asked for this one",s.ph.drafts[0][1]); s.assertEqual(s.st()["drafts"][0]["story"]["sources"],["DT Next","Deccan Herald"]); s.assertFalse(s.ig.posts); s.assertEqual(s.st()["asked"],[])
    def test_even_in_auto_mode_it_waits_for_his_tap(s):
        s.web(); s.ph.ev=["/auto","txt:"+s.TWO]; M.run(); s.assertFalse(s.ig.posts); s.assertEqual(len(s.ph.drafts),1)
    def test_file_from_claude(s):
        s.web(); b=Path(s.d.name)/"inbox"; b.mkdir(); (b/"README.md").write_text("see https://www.dtnext.in/gold"); (b/"gold.json").write_text(json.dumps(dict(about="gold",links=["https://www.dtnext.in/gold","https://www.deccanherald.com/gold"]))); M.run(); s.assertEqual(len(s.ph.drafts),1); s.assertEqual([f.name for f in b.iterdir()],["README.md"]); M.run(); s.assertEqual(len(s.ph.drafts),1)
    def test_same_story_twice(s):
        s.web(); s.ph.ev=["txt:"+s.TWO]; M.run(); s.ph.ev=["txt:"+s.TWO]; M.run(); s.assertEqual(len(s.ph.drafts),1); s.assertTrue(any("already have" in x for x in s.ph.said))
    def test_unknown_site_and_single_source_are_refused(s):
        s.web(); s.ph.ev=["txt:https://my-rumours.example/x https://www.dtnext.in/gold"]; M.run(); s.assertFalse(s.ph.drafts); a=s.ph.said[-1]; s.assertIn("Only one independent source",a); s.assertIn("not on my list",a)
    def test_one_link_finds_its_second_source(s):
        s.web(); s.found=[it("The Hindu","Gold drops Rs 960 a sovereign in Chennai market")|dict(confirm=True)]; s.ai=dict(GOOD,agree=["DT Next","The Hindu"]); s.ph.ev=["txt:https://www.dtnext.in/gold"]; M.run(); s.assertEqual(s.st()["drafts"][0]["story"]["sources"],["DT Next","The Hindu"])
    def test_old_news_is_refused_with_its_date(s):
        s.web(**{}); s.pages={k:page("Minor boy drowns in agricultural well in Tiruvallur",["A boy drowned in a well near Tiruvallur on Wednesday, the police said after a long search. "*5+k],"2024-11-29T03:40:00+05:30") for k in s.pages}; s.ph.ev=["txt:"+s.TWO]; M.run(); s.assertFalse(s.ph.drafts); s.assertIn("29 November 2024",s.ph.said[-1])
    def test_no_date_is_told(s):
        s.web(); s.pages={k:v.replace("datePublished","x").replace("article:published_time","y") for k,v in s.pages.items()}; s.ph.ev=["txt:"+s.TWO]; M.run(); s.assertIn("could not read the date",s.ph.drafts[0][1])
    def test_his_request_works_after_the_daily_limit(s):
        s.web(); day=M.nowist().date().isoformat(); st=M.load(); st["ai"]={day:C.AI_CALLS_PER_DAY}; M.save(st); s.ph.ev=["txt:"+s.TWO]; M.run(); s.assertEqual(len(s.ph.drafts),1)
    def test_asking_again_when_only_the_photo_was_missing(s):
        s.web(); s.ph.ev=["txt:"+s.TWO]; M.run(); st=M.load(); st["drafts"][0]["status"]="needphoto"; M.save(st); s.ph.ev=["txt:"+s.TWO]; M.run(); s.assertEqual(len(s.ph.drafts),2); s.assertEqual([d["status"] for d in s.st()["drafts"]],["expired","waiting"])
    def test_sees_a_new_hand_over_while_listening(s):
        import subprocess as P
        with tempfile.TemporaryDirectory() as t:
            t=Path(t); g=lambda d,*a:P.run(["git","-c","user.name=x","-c","user.email=x@x",*a],cwd=d,check=True,capture_output=True)
            (t/"a").mkdir(); g(t/"a","init","-q","-b","main"); (t/"a/x").write_text("1"); g(t/"a","add","."); g(t/"a","commit","-qm","1"); g(t,"clone","-q","a","b")
            with mock.patch.object(M,"ROOT",t/"b"),mock.patch.dict(os.environ,GITHUB_ACTIONS="true"):
                s.assertFalse(M.handed_over()); (t/"a/x").write_text("2"); g(t/"a","commit","-qam","2"); s.assertFalse(M.handed_over())
                (t/"a/inbox").mkdir(); (t/"a/inbox/n.json").write_text("{}"); g(t/"a","add","."); g(t/"a","commit","-qm","3"); s.assertTrue(M.handed_over())
    def test_story_is_kept_while_the_ai_is_busy(s):
        s.web(); s.ph.ev=["txt:"+s.TWO]
        with mock.patch.object(writer,"ask",side_effect=writer.QuotaError("503")): M.run()
        s.assertFalse(s.ph.drafts); s.assertTrue(any("I kept your story" in x for x in s.ph.said)); s.assertTrue(s.st()["asked"][0]["tries"]); s.assertEqual(sum("I kept" in x for x in s.ph.said),1); x=M.load(); x["asked"][0]["next"]=0; M.save(x); M.run(); s.assertEqual(len(s.ph.drafts),1); s.assertEqual(s.st()["asked"],[])
    def test_it_stops_trying_after_an_hour(s):
        s.web(); x=M.load(); x["asked"]=[dict(name="a",links=["https://www.dtnext.in/gold","https://www.deccanherald.com/gold"],tries=C.ASKED_TRIES-1)]; M.save(x)
        with mock.patch.object(writer,"ask",side_effect=writer.QuotaError("503")): M.run()
        s.assertEqual(s.st()["asked"],[]); s.assertTrue(any("stopped trying" in x for x in s.ph.said))
    def test_dead_page_and_file_without_links(s):
        s.web(); s.ph.ev=["txt:https://www.ndtv.com/x"]; M.run(); s.assertIn("error 404",s.ph.said[-1]); b=Path(s.d.name)/"inbox"; b.mkdir(); (b/"a.txt").write_text("boy in drain"); M.run(); s.assertIn("no links",s.ph.said[-1])
    def test_links_inside_a_quoted_message_are_not_a_request(s):
        s.web(); s.acts(); s.ph.ev=["txt:[he is replying to this message: Read the source first: https://www.dtnext.in/gold] is this true?"]; M.run(); s.assertIn("Sure",s.ph.said[0]); s.assertFalse(s.ph.drafts)
    def test_which_sites_are_trusted(s):
        from agent import handoff as H
        for l,w in (("https://tamil.oneindia.com/a","OneIndia Tamil"),("https://www.thehindu.com/a","The Hindu"),("https://thehindu.com.evil.example/a",None),("https://notndtv.com/a",None),("https://timesofindia.indiatimes.com/a","Times of India")): s.assertEqual(H.newsroom(l),w)
for _n in dir(Rounds):                       # Handoff only borrows the set-up, it does not repeat those tests
    if _n.startswith('test_') and _n not in Handoff.__dict__: setattr(Handoff,_n,None)
class AiPicture(Rounds):
    def go(s,photo,plan=dict(want="ai",allowed=True,scene="A close view of a gold coin on a jeweller's wooden table in warm morning light, simple background"),ok=True,fine=True):
        from PIL import Image
        from agent import aipic as A, photos
        s.made=[]; pic=Image.new("RGB",(1024,1024),(200,150,60)); old=writer.ask
        def ask(prompt,models=None,images=()):
            if "picture editor of" in prompt: return json.dumps(plan)
            if "made by an AI" in prompt: return json.dumps(dict(ok=fine,why="x"))
            return old(prompt,models) if not images else old(prompt,models,images)
        for q in (mock.patch.dict(os.environ,CF_AI_TOKEN="x",CF_ACCOUNT_ID="y"),mock.patch.object(writer,"ask",ask),mock.patch.object(A,"make",lambda sc,m:(s.made.append((sc,m)),pic)[1]),mock.patch.object(photos,"find",photo)): q.start(); s.addCleanup(q.stop)
        M.run(); return (s.st()["drafts"] or [None])[-1]
    def test_ai_first_when_a_scene_explains_it_better(s):
        d=s.go(lambda *a:s.fail("no photo search needed")); s.assertTrue(d["story"]["ai_image"]); s.assertTrue(d["caption"].endswith("Image: AI generated")); s.assertNotIn("File photo",d["caption"]); s.assertIn("made by AI",s.ph.drafts[0][1]); s.assertEqual(len(s.made),1)
        s.ph.ev=["ok:"+d["id"]]; M.run(); s.assertTrue(s.ig.posts); s.assertTrue(s.ig.ai)
    def test_only_when_no_photo_is_found(s):
        d=s.go(lambda *a:None,dict(want="photo",allowed=True,scene="A close view of a gold coin on a jeweller's wooden table in warm morning light")); s.assertTrue(d["story"]["ai_image"])
    def test_never_when_refused_or_ugly(s):
        d=s.go(lambda *a:None,dict(want="ai",allowed=False,scene="x"*80)); s.assertEqual((s.made,d["status"]),([],"needphoto"))
    def test_two_bad_pictures_then_it_asks_him(s):
        d=s.go(lambda *a:None,fine=False); s.assertEqual((len(s.made),d["status"]),(2,"needphoto"))
    def test_code_blocks_real_people_and_tragedy(s):
        from agent import aipic as A; ok=lambda h,**k:A.allowed(dict(GOOD,headline=h,**k))
        s.assertTrue(ok("OTP scam: never share this code")); s.assertTrue(ok("New vaccine drive starts"))
        for h in ("Boy dies in drain in Tiruvallur","Bus crash near Salem","Minister opens a park","Two arrested for theft","கொலை வழக்கு"): s.assertFalse(ok(h),h)
        s.assertFalse(ok("Actor buys a new car",person="Some Actor"))
    def test_his_own_photo_replaces_it(s): s.assertNotIn("AI generated",writer.caption(dict(GOOD,sources=["A"],credit="Ravi")))
for _n in dir(Rounds):
    if _n.startswith('test_') and _n not in AiPicture.__dict__: setattr(AiPicture,_n,None)
class Dress(Rounds):
    def pic(s):
        from PIL import Image, ImageDraw; i=Image.new("RGBA",(900,700),(0,0,0,0)); ImageDraw.Draw(i).ellipse((40,40,860,660),fill=(200,60,40,255)); return i
    def go(s,**k): return M.dress(dict(posted=k.pop("posted",[]),drafts=[]),k,None,s.d.name,lambda:None)
    def test_cut_out_post(s):
        s.cutout=(s.pic(),False)
        with mock.patch.object(M.cut,"good",lambda *a:True): s.ai=dict(GOOD,figure=""); M.run()
        d=s.st()["drafts"][0]; s.assertEqual(d["story"]["deco"],"cut"); s.assertIn("(background removed)",d["caption"])
    def test_sticker_only_on_light_news_and_not_twice(s):
        x=s.go(headline="Gold falls in Chennai",risk="low",look={}); s.assertEqual(x["sticker"].name,"1fa99.webp")
        s.assertEqual(s.go(headline="Gold falls in Chennai",risk="low",look=dict(tone="serious")),{}); s.assertEqual(s.go(headline="Gold falls in Chennai",risk="high",look={}),{}); s.assertEqual(s.go(headline="Gold shop fire kills two",risk="low",look={}),{})
        s.assertEqual(s.go(headline="Gold falls in Chennai",risk="low",look={},posted=[dict(t=1,story=dict(deco="sticker:1f319"))]),{})
        s.assertEqual(s.go(headline="Gold falls in Chennai",risk="low",look={},posted=[dict(t=1,story=dict(deco="sticker:1fa99")),dict(t=2,story={})]),{})
    def test_trouble_gives_the_normal_post(s):
        with mock.patch.object(M.cut,"out",side_effect=OSError("no model")): M.run()
        s.assertEqual(len(s.ph.drafts),1)
    def test_he_asks_for_a_cut_out_with_his_photo(s):
        from PIL import Image; import io; b=io.BytesIO(); Image.effect_noise((900,1100),60).convert("RGB").save(b,"JPEG")
        s.nopic=True; M.run(); s.cutout=(s.pic(),True); s.ph.file=b.getvalue(); s.ph.ev=["pic:"+json.dumps(dict(file="f",credit="Ravi, cut out",to=77))]; M.run(); d=s.st()["drafts"][0]; s.assertEqual((d["status"],d["story"]["credit"]),("waiting","Ravi"))
        s.cutout=None; s.ph.ev=["pic:"+json.dumps(dict(file="f",credit="no background",to=None))]; M.run(); s.assertIn("could not cut it out",s.ph.drafts[-1][1])
    def test_small_far_thing_comes_closer_and_sticker_finds_a_free_corner(s):
        import numpy as np; from PIL import Image; im=Image.new("RGB",(2000,3000))
        def m(x0,x1,y0,y1): a=np.zeros((3000,2000),"float32"); a[y0:y1,x0:x1]=1; return lambda i:a if i.size==(2000,3000) else np.zeros((i.height,i.width),"float32")
        with mock.patch.object(M.cut,"mask",m(500,1300,2500,2950)): i,f=M.cut.frame(im,(.5,.4)); s.assertLess(i.height,1400); s.assertTrue(.3<f[0]<.7)
        with mock.patch.object(M.cut,"mask",m(0,2000,0,3000)): s.assertEqual(M.cut.frame(im,(.5,.4)),(im,(.5,.4))); s.assertIsNone(M.cut.corner(im,(.5,.4),0))
        with mock.patch.object(M.cut,"mask",m(1300,2000,0,3000)): s.assertEqual(M.cut.corner(im,(.5,.4),0),"left")
        with mock.patch.object(M.cut,"mask",m(0,10,0,10)): s.assertEqual(M.cut.corner(im,(.5,.4),0),"right")
    def test_every_sticker_is_there(s):
        for c,_ in M.cut.STICKERS: s.assertTrue((M.cut.box()/f"{c}.webp").exists(),c)
    def test_one_clear_thing(s):
        import numpy as np; z=np.zeros((400,400),"float32"); a=z.copy(); a[100:300,100:300]=1; s.assertEqual(M.cut.judge(a),(True,"",False)); b=z.copy(); b[200:400,100:300]=1; s.assertEqual(M.cut.judge(b),(True,"",True))
        c=z.copy(); c[100:300,0:200]=1; s.assertIn("side",M.cut.judge(c)[1]); d=z.copy(); d[50:170,50:200]=1; d[230:350,200:350]=1; s.assertIn("several",M.cut.judge(d)[1])
for _n in dir(Rounds):
    if _n.startswith('test_') and _n not in Dress.__dict__: setattr(Dress,_n,None)
class Change(Rounds):
    """He tells the bot what to change in a post."""
    def go(s,say="make it shorter",to=None,**j):
        from agent import edit as E, photos
        M.run() if not s.st_("drafts") else None; d=s.st()["drafts"][0]; old=d["story"]; ans=dict({k:old.get(k) for k in E.KEYS},picture="keep",style="keep",photo_search=[],scene="",sticker_word="",did="Shorter headline",cannot="",**{}); ans.update(j); base=writer.ask
        def ask(prompt,models=None,images=()):
            if "You change one Instagram" in prompt: s.seen=prompt; return json.dumps(ans)
            return base(prompt,models) if not images else base(prompt,models,images)
        from PIL import Image
        for q in (mock.patch.object(writer,"ask",ask),mock.patch.object(E,"sources",lambda l:"[DT Next] Gold falls Rs 960 in Chennai to Rs 92,360"),mock.patch.object(photos,"load",lambda u,least=600:Image.effect_noise((1280,850),70).convert("RGB"))): q.start(); s.addCleanup(q.stop)
        s.acts(dict(do="edit",say=say)); s.ph.to={"txt:"+say:to} if to else {}; s.ph.ev=["txt:"+say]; n=len(s.ph.drafts); M.run(); s.new=s.ph.drafts[n:]; return s.st()["drafts"][0]
    def st_(s,k):
        try: return s.st()[k]
        except FileNotFoundError: return []
    def test_new_headline_keeps_the_rest(s):
        d=s.go(headline="Gold gets ₹960 cheaper in Chennai",highlight=["₹960 cheaper"]); s.assertEqual((d["story"]["headline"],d["status"]),("Gold gets ₹960 cheaper in Chennai","waiting")); s.assertIn("✏️ Shorter headline",s.new[0][1]); s.assertTrue(d["story"]["photo"]["id"].startswith("c:")); s.assertIn("make it shorter",s.seen)
    def test_shorter_version_of_his_own_caption_is_not_copying(s):
        long="Gold rate fell by ₹960 in Chennai today and jewellers say that many more families are coming in to buy."; s.ai=dict(GOOD,caption=long)
        d=s.go(caption="Gold rate fell by ₹960 in Chennai today and jewellers say that many more families are coming."); s.assertTrue(s.new,s.ph.said); s.assertTrue(d["story"]["caption"].endswith("are coming."))
    def test_invented_number_is_refused(s):
        d=s.go(headline="Gold falls ₹5,000 in Chennai today"); s.assertNotIn("5,000",d["story"]["headline"]); s.assertFalse(s.new); s.assertTrue(any("broke a rule" in x for x in s.ph.said))
    def test_no_strip_and_sticker_and_plain(s):
        d=s.go(impact="",style="sticker",sticker_word="cricket"); s.assertEqual((d["story"]["impact"],d["story"]["deco"]),("","sticker:1f3cf"))
        d=s.go(style="plain"); s.assertEqual(d["story"]["deco"],"")
    def test_cut_out_that_does_not_work_is_said(s): d=s.go(style="cut"); s.assertIn("can't be cut out",s.new[0][1])
    def test_another_photo(s): s.go(picture="new_photo",photo_search=["gold coins"]); s.assertTrue(s.new); s.assertTrue(any(str(x).startswith("c:") for x in s.used))
    def test_reply_to_a_posted_one(s):
        M.run(); x=M.load(); x["drafts"][0].update(status="posted",msg=5); M.save(x); s.go(to=5,headline="Gold is cheaper in Chennai now"); s.assertFalse(s.new); s.assertTrue(any("already on Instagram" in t for t in s.ph.said))
    def test_what_he_cannot_have(s): s.go(cannot="I can't add music to a picture post."); s.assertFalse(s.new); s.assertTrue(any("music" in t for t in s.ph.said))
for _n in dir(Rounds):
    if _n.startswith('test_') and _n not in Change.__dict__: setattr(Change,_n,None)
class Series(Change):
    """Several pictures in one post."""
    SL=[dict(big="Gold now costs far less than last week",highlight=["far less"],more="",figure="",photo_search=["gold coins"]),dict(big="is the new price of one sovereign",highlight=["new price"],more="",figure="₹92,360",photo_search=[]),dict(big="Shops in Chennai opened with the lower rate",highlight=[],more="",figure="",photo_search=["jewellery shop"]),dict(big="Jewellers will change the rate again tomorrow",highlight=[],more="",figure="",photo_search=[])]
    def setUp(s):
        super().setUp(); s.slides=s.SL; s.wrong=[]; s.asks=[]; s.own=dict(GOOD,enough=True,is_news=True,search="gold price chennai",needs_links=False,doubts=[]); s.ai=dict(GOOD,series=True)
        s.items=[dict(GOLD[0]),dict(GOLD[1],text="Gold fell by Rs 960. One sovereign is sold for Rs 92,360 in the city now.")]; base=writer.ask
        def ask(prompt,models=None,images=()):
            if "You write the slides" in prompt:
                import re; s.asks.append(prompt); k=re.search(r"Write exactly (\d+)",prompt); return json.dumps(dict(slides=s.slides[:int(k[1])] if k else s.slides,points=["Gold is cheaper in Chennai today"]))
            if "Compare each numbered SLIDE" in prompt: return json.dumps({"wrong":s.wrong,"repeat":[],"wrong_points":[]})
            if "sent the information inside" in prompt: s.seen=prompt; return json.dumps(s.own)
            return base(prompt,models) if not images else base(prompt,models,images)
        def carousel(u,c,alts=(),ai=False): s.ig.posts.append((u,c)); s.alts=alts; s.ig.ai=ai; return "m2"
        s.ig.carousel=carousel; q=mock.patch.object(writer,"ask",ask); q.start(); s.addCleanup(q.stop)
        q=mock.patch.object(news,"search",lambda *a:[]); q.start(); s.addCleanup(q.stop); from agent import series as E; s.twin=E.twin; q=mock.patch.object(E,"twin",lambda *a:False); q.start(); s.addCleanup(q.stop)      # the test photos are all grey noise
    def files(s,d): return [(Path(s.d.name)/i).exists() for i in d["images"]]
    def test_bot_makes_a_series_when_the_story_deserves_one_and_posts_it(s):
        s.ph.ev=["/auto"]; M.run(); d=s.st()["drafts"][0]; s.assertEqual(len(d["images"]),6); s.assertTrue(all(s.files(d))); s.assertEqual([len(s.ig.posts),len(s.ig.posts[0][0]),len(s.alts)],[1,6,6]); s.assertTrue(s.ig.posts[0][0][1].endswith("-2.jpg"))
        self=d["story"]; s.assertEqual(self["slides"][0]["credit"],"Ravi, CC BY-SA 4.0, Wikimedia Commons (cropped)"); s.assertNotIn("was",self["slides"][0]); s.assertEqual(self["slides"][1]["figure"],"₹92,360"); s.assertTrue((Path(s.d.name)/d["image"]).exists())
    def test_ordinary_news_stays_one_picture(s): s.ai=GOOD; M.run(); s.assertNotIn("images",s.st()["drafts"][0]); s.assertFalse(s.asks)
    def test_he_can_switch_it_off(s): s.acts(dict(do="series",on=False)); s.ph.ev=["txt:no swipe posts please"]; M.run(); s.assertNotIn("images",s.st()["drafts"][0])
    def test_wrong_and_invented_slides_are_left_out(s):
        s.slides=s.SL+[dict(big="Gold will cost ₹50,000 next month",highlight=[],more="",figure="",photo_search=[])]; s.wrong=[1]; M.run(); d=s.st()["drafts"][0]; s.assertEqual(len(d["images"]),5); s.assertFalse(any("50,000" in x["big"] for x in d["story"]["slides"]))
    def test_no_good_slides_gives_a_normal_post(s): s.wrong=[1,2,3,4]; M.run(); d=s.st()["drafts"][0]; s.assertNotIn("images",d); s.assertNotIn("slides",d["story"])
    def test_he_makes_it_shorter_then_one_then_longer(s):
        s.ai=dict(GOOD,series=True); d=s.go("only 4",slides=4); s.assertEqual((len(d["images"]),len(d["story"]["slides"])),(4,2)); s.assertTrue(all(s.files(d))); s.assertIn("Write exactly 2",s.asks[-1]); s.assertIn("pictures_2_and_later",s.seen)
        d=s.go("one picture",slides=1); s.assertNotIn("images",d); s.assertNotIn("slides",d["story"]); s.assertFalse(list(Path(s.d.name).glob("posts/*/*-2.jpg")))
        d=s.go("make it 9 slides",slides=9); s.assertEqual(len(d["images"]),6); s.assertIn("facts for only 6 pictures",s.new[0][1])
    def test_changing_the_headline_keeps_the_slides_and_their_photos(s):
        d=s.go("other headline",headline="Gold gets ₹960 cheaper in Chennai",highlight=[]); s.assertEqual(len(s.asks),1); s.assertEqual([len(d["images"]),d["story"]["slides"][0]["photo"]["title"]],[6,"Gold"])
    def test_his_photo_on_slide_three(s):
        from PIL import Image; import io; M.run(); x=M.load(); x["drafts"][0]["album"]=[61,62,63]; M.save(x); b=io.BytesIO(); Image.effect_noise((900,1100),60).convert("RGB").save(b,"JPEG"); s.ph.file=b.getvalue()
        with mock.patch.object(M.photos,"load",lambda u,least=600:Image.effect_noise((1280,850),70).convert("RGB")): s.ph.ev=["pic:"+json.dumps(dict(file="f",credit="slide 2, Kumar",to=62))]; M.run()
        d=s.st()["drafts"][0]; s.assertEqual((d["story"]["slides"][0]["src"],d["story"]["slides"][0]["credit"]),(dict(tg="f"),"Kumar")); s.assertIn("Kumar",d["caption"]); s.assertEqual(len(d["images"]),6); s.assertIn("on picture 2",s.ph.drafts[-1][1])
    INFO="Make this a series post. Gold rate fell by ₹960 in Chennai today. A sovereign costs ₹92,360 now. Shops opened with the lower rate and jewellers will change it again tomorrow. Last week it was much higher than this."
    def test_his_own_info_becomes_a_series(s):
        s.items=[]; s.acts(dict(do="make",slides=-1)); s.ph.ev=["txt:"+s.INFO]; M.run(); d=s.st()["drafts"][0]; s.assertEqual((len(d["images"]),d["story"]["sources"],d["links"],d["status"]),(6,[],[],"waiting")); s.assertNotIn("Sources",d["caption"]); s.assertIn("no news report",s.ph.drafts[0][1]); s.assertNotIn("Last week it was much",json.dumps(s.st(),ensure_ascii=False)); s.assertIn("Last week it was much",s.seen)
    def test_his_info_with_reports_uses_the_reports(s):
        s.acts(dict(do="make",slides=4)); s.ph.ev=["/stop","txt:"+s.INFO]; base=writer.match
        with mock.patch.object(writer,"match",lambda st:{0:list(range(len(st[0][1])))}): M.run()
        d=s.st()["drafts"][0]; s.assertEqual((len(d["images"]),set(d["story"]["sources"])>={"DT Next"}),(4,True)); s.assertIn("confirm it",s.ph.drafts[0][1])
    def test_chat_ai_missed_it_but_the_words_are_clear(s): s.items=[]; s.acts(); s.ph.ev=["txt:"+s.INFO]; M.run(); s.assertEqual(len(s.st()["drafts"][0]["images"]),6)
    def test_he_points_at_his_earlier_message(s):
        s.items=[]; s.acts(dict(do="make",slides=5)); e="txt:[he is replying to his own earlier message: Gold rate] make this 5 slides"; s.ph.full={e:s.INFO[25:]}; s.ph.ev=[e]; M.run(); s.assertEqual(len(s.st()["drafts"][0]["images"]),5)
    def test_accusation_without_links_is_refused(s):
        s.items=[]; s.own=dict(s.own,needs_links=True); s.acts(dict(do="make",slides=-1)); s.ph.ev=["txt:"+s.INFO]; M.run(); s.assertFalse(s.ph.drafts); s.assertTrue(any("2 links" in t for t in s.ph.said))
    def test_only_a_topic(s): s.items=[]; s.own=dict(enough=False); s.acts(dict(do="make",slides=-1)); s.ph.ev=["txt:"+s.INFO]; M.run(); s.assertFalse(s.ph.drafts); s.assertTrue(any("write the facts" in t for t in s.ph.said))
    def test_capitals_and_no_photo_twice(s):
        from agent import series as S; from PIL import Image
        src="[the owner] x\nPongal is held in places like Alanganallur near Madurai. In Chennai many go to Marina Beach."; s.assertEqual(S.caps("families visit marina beach near madurai",src),"Families visit Marina Beach near Madurai")
        a=Image.linear_gradient("L").convert("RGB"); b=Image.radial_gradient("L").convert("RGB"); s.assertTrue(s.twin(a.resize((900,700)),dict(title="x"),[(a,{})])); s.assertFalse(s.twin(b,dict(title="x"),[(a,{})])); s.assertTrue(s.twin(b,dict(title="Sakkarai pongal pot",by="Ravi"),[(a,dict(title="Sakkarai Pongal",by="Ravi"))]))
    def test_finished_post_waits_for_its_time(s):
        import shutil; s.items=[]; r=Path(s.d.name); (r/"posts").mkdir(); (r/"inbox").mkdir(); from PIL import Image
        for n in(0,1,2): Image.effect_noise((1080,1350),80).convert("RGB").save(r/f"posts/w{n}.jpg")
        (r/"inbox"/"w.post").write_text(json.dumps(dict(id="w",story=dict(GOOD,sources=[],look={},slides=[]),caption="Happy New Year",image="posts/w0.jpg",images=["posts/w1.jpg","posts/w2.jpg"],at=time.time()+90)))
        s.later("ok:ID"); M.run(); s.assertEqual(len(s.ig.posts),1); s.assertGreaterEqual(s.ph.clock[0],89); s.assertFalse(list((r/"inbox").glob("*"))); s.assertTrue(any("sharp" in t for t in s.ph.said))
    def test_numbers_as_words(s):
        from agent import series as S; s.assertEqual(writer.numbers("4 days")-writer.told("It runs for four days"),set()); f=lambda b,src="[A] x\nThe stretch is 15 km long":S.faults(dict(big=b,more="",figure="",highlight=[]),src)
        s.assertTrue(any("digits" in e for e in f("The stretch covers fifteen kilometres now"))); s.assertEqual(f("The new stretch covers 15 km"),[])
    def test_numbers_in_his_words(s):
        from agent.series import asked as a
        for t,n in (("make it 6 slides",6),("give this as a series post",-1),("5 picture post",5),("India won the series",0),("only three slides",3),("slides: 7",7),("make 15 slides",10),("shorter headline",0)): s.assertEqual(a(t),n,t)
    def test_album_on_the_phone(s):
        from agent import telegram as P; M.run(); d=s.st()["drafts"][0]; ph=P.Phone(); ph.t,ph.me="t","1"; sent=[]
        def c(m,files=None,**k): sent.append((m,k,len(files or {}))); return [dict(message_id=n) for n in range(6)] if m=="sendMediaGroup" else dict(message_id=99)
        ph._c=c; r=ph.draft(d,Path(s.d.name)/d["image"],"Verified"); s.assertEqual((r["message_id"],r["album"]),(99,list(range(6)))); s.assertEqual([x[0] for x in sent],["sendMediaGroup","sendMessage","sendMessage"]); s.assertEqual(sent[0][2],6); s.assertIn("reply_markup",sent[1][1]); s.assertIn(d["caption"][:40],sent[1][1]["text"])
    def test_instagram_gets_all_pictures(s):
        from agent.instagram import Instagram; i=Instagram.__new__(Instagram); i.t="EAA"; i.id="9"; i.name=""; calls=[]
        def r(m,path,**k): calls.append((path,k)); return dict(id=str(len(calls)),status_code="FINISHED")
        i._r=r; i.carousel(["a","b","c"],"cap",["x","y"],True); made=[k for p,k in calls if p=="9/media"]; s.assertEqual([k.get("alt_text") for k in made],["x","y",None,None]); s.assertEqual((made[-1]["children"].count(","),made[-1]["is_ai_generated"]),(2,"true")); s.assertNotIn("is_ai_generated",made[0])
for _n in dir(Change):
    if _n.startswith('test_') and _n not in Series.__dict__: setattr(Series,_n,None)
AG=["The Hindu","NDTV"]
class Insist(Series):
    """What went wrong on 2 January: links from Google, one link after the other, a photo that Telegram made a sticker of, "podu"."""
    A="https://www.thehindu.com/a-1"; B="https://www.ndtv.com/b-2"
    def setUp(s):
        super().setUp(); s.slides=[]; s.ai=dict(GOOD,agree=AG); two=[dict(GOLD[0],publisher="The Hindu",link=s.A,ts=time.time(),confirm=False),dict(GOLD[1],publisher="NDTV",link=s.B,ts=time.time(),confirm=False)]; s.items=[]
        s.pages={s.A:two[0],s.B:two[1]}; q=mock.patch.object(M.handoff,"read",lambda l:(dict(s.pages[l]),None) if l in s.pages else (None,l+" is not on my list")); q.start(); s.addCleanup(q.stop)
    def drafts(s): return [d for d in s.st()["drafts"] if d["status"]=="waiting"]
    def test_google_links(s):
        f=M.handoff.links; s.assertEqual(f("https://www.google.com/url?sa=i&source=web&rct=j&url=https://www.thehindu.com/news/x/article71881679.ece&ved=2ahUKE&opi=89978449"),["https://www.thehindu.com/news/x/article71881679.ece"]); s.assertEqual(f("https://www.google.com/url?q=https%3A%2F%2Fwww.ndtv.com%2Fa&sa=U"),["https://www.ndtv.com/a"]); s.assertEqual(f("https://www.google.com/search?q=iran"),["https://www.google.com/search?q=iran"])
    def test_other_google_links(s):
        H=M.handoff; news="https://www.thehindu.com/news/national/some-long-story/article7.ece"; R=lambda u,t="":mock.Mock(url=u,text=t)
        with mock.patch.object(H.requests,"get",lambda u,**k:R(news)): s.assertEqual([H.unfold("https://share.google/AbC1"),H.unfold("https://www.google.com/goto?url=CAESabc")],[news]*2)
        with mock.patch.object(H.requests,"get",lambda u,**k:R("https://www.google.com/share.google?q=x",'<a href="https://www.thehindu.com/">home</a><a href="'+news+'">x</a>')): s.assertEqual(H.unfold("https://share.google/AbC1"),news)
        with mock.patch.object(H.requests,"get",lambda u,**k:R(u,'<c-wiz data-n-a-sg="SIG" data-n-a-ts="123">')),mock.patch.object(H.requests,"post",lambda u,**k:R(u,')]}\n\n[["wrb.fr","Fbv4je","[\\"garturlres\\",\\"'+news+'\\",1]"]]')): s.assertEqual(H.unfold("https://news.google.com/rss/articles/CBMiabc?oc=5"),news)
        s.assertEqual(H.searched("https://www.google.com/search?q=tel+aviv+explosions&sca=1"),"tel aviv explosions"); s.assertEqual(H.searched(news),"")
    def test_google_search_page_is_a_wish(s):
        s.own=dict(enough=False); s.items=list(GOLD); s.ai=dict(GOOD); s.ph.ev=["/stop","txt:https://www.google.com/search?q=gold+price+falls+chennai+960"]
        with mock.patch.object(writer,"match",lambda st:{0:list(range(len(st[0][1])))}): M.run()
        s.assertEqual(len(s.drafts()),1,s.ph.said)
    def test_links_one_after_the_other(s): s.ph.ev=["txt:"+s.A]; M.run(); s.assertFalse(s.drafts()); s.assertTrue(any("one more link" in t for t in s.ph.said)); s.ph.ev=["txt:"+s.B]; M.run(); s.assertEqual(s.drafts()[0]["story"]["sources"],["The Hindu","NDTV"]); s.assertTrue(s.st()["last"]["done"])
    def test_his_story_is_always_worth_posting(s): s.ai=dict(GOOD,agree=AG,worth_posting=False); s.ph.ev=["txt:"+s.A+" "+s.B]; M.run(); s.assertEqual(len(s.drafts()),1)
    def test_copied_sentence_is_left_out(s):
        cap="Gold rate in Chennai fell by ₹960 a sovereign on Monday. Jewellers say more people are walking in to buy since the price came down this week. Gold prices dropped by Rs 960 a sovereign in the city on Monday morning as global rates fell."
        s.pages[s.A]["text"]+=" Gold prices dropped by Rs 960 a sovereign in the city on Monday morning as global rates fell."; s.ai=dict(GOOD,agree=AG,caption=cap); s.ph.ev=["txt:"+s.A+" "+s.B]; M.run(); d=s.drafts(); s.assertEqual(len(d),1,s.ph.said); s.assertNotIn("global rates fell",d[0]["caption"])
    def test_podu_makes_it_without_his_photo(s):
        finds=[]
        def find(p,used=(),count=None): finds.append(p["headline"]); return None
        with mock.patch.object(M.photos,"find",find),mock.patch.object(M.photos,"wide",lambda *a:None): s.ph.ev=["txt:"+s.A+" "+s.B]; M.run()
        s.assertEqual(s.st()["drafts"][0]["status"],"needphoto"); s.ph.ev=["txt:Ipo podu"]; M.run(); s.assertEqual(len(s.drafts()),1); s.assertEqual(s.st()["drafts"][0]["status"],"expired"); s.ph.ev=["ok:"+s.drafts()[0]["id"]]; M.run(); s.assertEqual(len(s.ig.posts),1)
    def test_world_news_is_not_tagged_india(s):
        from agent.design import label; s.assertEqual([label(dict(world=True),"india"),label(dict(),"india"),label(dict(world=True),"money")],["World","India","Money"]); s.ai=dict(GOOD,agree=AG,world=True); s.ph.ev=["txt:"+s.A+" "+s.B]; M.run(); s.assertTrue(s.drafts()[0]["story"]["world"])
    def test_corrected_post_replaces_the_old_one(s):
        import shutil; s.ph.ev=["txt:"+s.A+" "+s.B]; M.run(); d=s.drafts()[0]; r=Path(s.d.name); (r/"inbox").mkdir(exist_ok=True); shutil.copy(r/d["image"],r/"posts/n.jpg")
        for st,n in(("waiting",1),("skipped",0)):
            x=M.load(); x["drafts"]=[dict(d,status=st)]; M.save(x); (r/"inbox/a.post").write_text(json.dumps(dict(id="new",replaces=d["id"],note="Fixed.",story=d["story"],caption="c",image="posts/n.jpg"))); M.run(); s.assertEqual(len([y for y in s.st()["drafts"] if y["id"]=="new"]),n)
    def test_his_words(s):
        import re
        for t in("Make the post","Ipo podu","Naa soldren podu","Anyways make the post as. You always do","post pannu da","Podu"): s.assertTrue(re.match(M.GO,t),t)
        for t in("make the headline shorter","Search the facts","post about gold","podu vendam","make it 6 slides","do you have news"): s.assertFalse(re.match(M.GO,t),t)
    def test_chat_ai_says_again(s): s.pages={s.A:s.pages[s.A]}; s.ph.ev=["txt:"+s.A]; M.run(); s.pages[s.B]=dict(s.pages[s.A],publisher="NDTV",link=s.B,title=GOLD[1]["title"],text=GOLD[1]["text"]); x=M.load(); x["last"]["links"]=[s.A,s.B]; M.save(x); s.acts(dict(do="again")); s.ph.ev=["txt:search the facts from the links"]; M.run(); s.assertEqual(len(s.drafts()),1)
    def test_one_line_of_news(s):
        s.own=dict(enough=False); s.acts(dict(do="make",slides=0)); s.items=list(GOLD); s.ai=dict(GOOD); s.ph.ev=["/stop","txt:GOLD PRICE FALLS BY 960 RUPEES IN CHENNAI. Do a post regarding this information"]
        with mock.patch.object(writer,"match",lambda st:{0:list(range(len(st[0][1])))}): M.run()
        s.assertEqual(len(s.drafts()),1,s.ph.said); s.assertIn("You asked for this one",s.ph.drafts[0][1])
    def test_webp_photo_arrives_as_sticker(s):
        from agent import telegram as P; ph=P.Phone(); ph.t,ph.me="t","1"; u=lambda n,**m:dict(update_id=n,message=dict({"from":{"id":1}},**m))
        ph._c=lambda m,**k:[u(1,sticker=dict(file_id="W",is_animated=False,is_video=False),reply_to_message=dict(message_id=265)),u(2,sticker=dict(file_id="X",set_name="cats")),u(3,voice=dict(file_id="v"))]
        ev,o=ph.updates(0); s.assertEqual(len(ev),2); s.assertEqual(json.loads(ev[0][4:]),dict(file="W",credit="",to=265,sticker=1)); s.assertEqual((ev[1],o),("other:",4))
    def test_photo_for_a_request_that_was_replaced(s):
        import io; from PIL import Image; b=io.BytesIO(); Image.effect_noise((1200,800),60).convert("RGB").save(b,"WEBP"); s.ph.file=b.getvalue()
        with mock.patch.object(M.photos,"find",lambda *a,**k:None),mock.patch.object(M.photos,"wide",lambda *a:None): s.ph.ev=["txt:"+s.A+" "+s.B]; M.run()
        x=M.load(); x["drafts"][0].update(status="expired",ask=265); M.save(x); s.ph.ev=["pic:"+json.dumps(dict(file="W",credit="",to=265,sticker=1))]; M.run(); s.assertEqual(len(s.drafts()),1); s.assertTrue(s.st()["last"]["done"])
for _n in dir(Series):
    if _n.startswith('test_') and _n not in Insist.__dict__: setattr(Insist,_n,None)
class Night(unittest.TestCase):
    def test_no_sound_at_night(s):
        from agent import telegram as T
        for hour,want in ((2,True),(23,True),(12,False)):
            got=[]; post=lambda u,**k:(got.append(k["data"]),mock.Mock(json=lambda:dict(ok=True,result={})))[1]
            with mock.patch.object(T.requests,"post",post),mock.patch.object(T.time,"time",lambda:hour*3600-19800+5*86400): T.Phone()._c("sendMessage",text="x")
            s.assertEqual("disable_notification" in got[0],want)
class Ask(unittest.TestCase):
    def test_place_line_in_capitals(s):
        src="CHENNAI: The Chennai police closed the Marina road. ISRO and NASA use ChatGPT. COIMBATORE: more"
        s.assertEqual(writer.names("Chennai police, isro, Nasa and Coimbatore use chatgpt",src),"Chennai police, ISRO, NASA and Coimbatore use ChatGPT")
        s.assertEqual(writer.names("CHENNAI beaches close",src),"Chennai beaches close")
    def go(s,*codes):
        q=list(codes); s.waits=[]; s.n=0
        def post(u,**k):
            s.n+=1; c=q.pop(0) if q else 503; ok=c==200
            return mock.Mock(ok=ok,status_code=429 if c=="day" else c,text="GenerateRequestsPerDay" if c=="day" else "",json=lambda:dict(candidates=[dict(content=dict(parts=[dict(text="hi")]))]))
        with mock.patch.dict(os.environ,GEMINI_API_KEY="x",GROQ_API_KEY=""),mock.patch.object(writer.requests,"post",post),mock.patch.object(writer.time,"sleep",s.waits.append): return writer.ask("p")
    def test_busy_moment_is_waited_out(s): s.assertEqual(s.go(503,429,200),"hi"); s.assertEqual(s.waits,[25])
    def test_no_waiting_when_the_day_is_used_up(s):
        with s.assertRaises(writer.QuotaError) as e: s.go("day","day")
        s.assertEqual((s.waits,s.n),([],2)); s.assertIn("used up",str(e.exception))
    def test_gives_up_after_the_second_round(s):
        with s.assertRaises(writer.QuotaError): s.go()
        s.assertEqual(s.n,4)
class Key(unittest.TestCase):
    def go(s,key,reply):
        from agent import instagram as I; seen=[]
        def rq(meth,url,**k): seen.append(url); return mock.Mock(ok='error' not in reply,status_code=200,json=lambda:reply)
        with mock.patch.dict(os.environ,{'IG_TOKEN':key}),mock.patch.object(I.requests,'request',rq): return I.Instagram(),seen
    def test_both_kinds_of_key(s):
        i,u=s.go('EAAx\n',dict(data=[dict(id='7',username='someotherpage'),dict(id='9',username='ennavishayam')])); s.assertEqual((i.on,i.id,i.short),(True,'9',False)); s.assertEqual(u,['https://graph.facebook.com/v26.0/me/assigned_instagram_accounts'])
        i,u=s.go('IGx',dict(user_id='5',username='ennavishayam')); s.assertEqual((i.on,i.id,i.short),(True,'5',True)); s.assertEqual(u,['https://graph.instagram.com/me'])
    def test_never_a_wrong_account(s):
        i,_=s.go('EAAx',dict(data=[dict(id='7',username='someotherpage')])); s.assertFalse(i.on); s.assertIn('@someotherpage',i.why); i,_=s.go('EAAx',dict(data=[])); s.assertFalse(i.on); s.assertIn('tick',i.why)
        i,_=s.go('EAAx',dict(error=dict(message='Session has expired'))); s.assertFalse(i.on); s.assertIn('expired',i.why); i,_=s.go('',{}); s.assertFalse(i.on or i.why)
class Sources(unittest.TestCase):
    def feed(s,pub,items):
        x='<rss version="2.0" xmlns:dc="http://purl.org/dc/elements/1.1/"><channel>'+''.join(f'<item><title>{t}</title><link>{l}</link><pubDate>{d}</pubDate><dc:creator>{a}</dc:creator><description>{b}</description></item>' for t,l,d,a,b in items)+'</channel></rss>'
        r=mock.Mock(content=x.encode()); f=next(f for f in C.FEEDS if f[0]==pub)
        with mock.patch.object(news.requests,'get',return_value=r): return news._get(f)
    D='Mon, 28 Dec 2026 12:15:00 +0000'
    def test_only_own_website_and_no_weak_stories(s):
        g=s.feed('DT Next',[('Metro opens new line','https://www.dtnext.in/news/a',s.D,'PTI','x'),('Metro opens new line','https://evil-dtnext.in/a',s.D,'',''),('Viral video shows bus','https://www.dtnext.in/news/b',s.D,'',''),('Why buses matter','https://www.dtnext.in/opinion/c',s.D,'','')])
        s.assertEqual([i['link'] for i in g],['https://www.dtnext.in/news/a']); s.assertEqual(g[0]['agency'],'PTI')
    def test_rbi_indian_time_and_routine_notes(s):
        g=s.feed('RBI',[('RBI cuts repo rate','https://www.rbi.org.in/a','Mon, 28 Dec 2026 12:15:00','','word '*60),('Money Market Operations as on December 27, 2026','https://www.rbi.org.in/b','Mon, 28 Dec 2026 12:15:00','','word '*60),('RBI note','https://www.rbi.org.in/c','Mon, 28 Dec 2026 12:15:00','','')])
        s.assertEqual(len(g),1); s.assertEqual(time.gmtime(g[0]['ts'])[3:5],(6,45))
    def test_origins(s):
        a=it('NDTV','x','one two three four five six seven eight nine ten'); b=it('Gadgets 360','x','totally different words here from another desk at the same company today')
        s.assertEqual(news.origins([a,b]),['NDTV']); s.assertEqual(len(news.origins([a,dict(a,publisher='Deccan Herald')])),1); s.assertEqual(len(news.origins([a,dict(b,publisher='Deccan Herald')])),2)
    def test_weak_filter_keeps_real_news(s):
        import re
        for t in('Results of class 12 exams out','Viral fever cases rise in Chennai','Centre strikes trade deal with EU','Chennai gold price falls Rs 960'): s.assertFalse(re.search(C.WEAK_TITLE,t),t)
        for t in('Viral video shows bus on beach','Top 10 phones under 20000','Netizens react to new song','Your horoscope today'): s.assertTrue(re.search(C.WEAK_TITLE,t),t)
    def test_only_trusted_names(s): s.assertTrue({'Polimer News','DT Next','NDTV'}<={f[0] for f in C.FEEDS}); s.assertTrue({'Sun News','BBC News','Hindustan Times','Times of India'}<={y[0] for y in C.YOUTUBE})
    def test_tamil_story_matches_english_paper(s):
        d=time.strftime('%a, %d %b %Y %H:%M:%S +0000',time.gmtime(T-600))
        a=s.feed('Polimer News',[('தமிழகத்தில் ஜனவரி 3 வரை மழைக்கு வாய்ப்பு','https://www.polimernews.com/tamilnadunews/rain-expected-in-tamil-nadu-until-january-3-12957158',d,'','மழை '*40)])
        s.assertEqual(a[0]['en'],'rain expected in tamil nadu until january 3')
        g=news.group(a+[it('DT Next','Rain expected across Tamil Nadu until January 3','Rain is likely.')]); s.assertEqual(len(g),1); s.assertTrue(news.ready(g[0])); s.assertIn('January',g[0]['title'].title())
    def test_tamil_crime_is_sensitive(s): s.assertTrue(news.sensitive('கோவையில் இளைஞர் கொலை'))
    def test_two_video_titles_are_not_enough(s):
        v=[dict(it(n,'Chennai gold price falls Rs 960 per sovereign'),confirm=True,text='') for n in('Sun News','BBC News')]; g=news.group(v); s.assertEqual(len(g[0]['origins']),2); s.assertFalse(news.ready(g[0]))
    def test_youtube_checks_channel_name(s):
        def get(u,params=None,**k):
            r=mock.Mock(); h=(params or {}).get('forHandle','')
            r.json=lambda:{'items':[{'snippet':{'title':'Sun News' if 'sun' in h else 'Fan page'},'contentDetails':{'relatedPlaylists':{'uploads':'UU1'}}}]} if 'channels' in u else {'items':[{'snippet':{'title':'Gold rate falls again in Chennai #SunNews','publishedAt':'2026-12-28T10:00:00Z','resourceId':{'videoId':'abc'}}}]}
            return r
        with mock.patch.dict(os.environ,{'YOUTUBE_API_KEY':'k'}),mock.patch.object(news.requests,'get',get): o,dead=news.youtube()
        s.assertEqual([i['publisher'] for i in o],['Sun News']); s.assertEqual(o[0]['title'],'Gold rate falls again in Chennai'); s.assertEqual(len(dead),4)
class Photos(unittest.TestCase):
    def test_licences(s):
        from agent.photos import licence as l
        for t,o in(('CC BY-SA 4.0','CC BY-SA 4.0'),('CC BY 2.0','CC BY 2.0'),('CC0','CC0'),('Public domain','Public domain'),('by-sa 2.0','CC BY-SA 2.0'),('cc0 1.0','CC0'),('by 2.0','CC BY 2.0'),('pdm 1.0','Public domain')): s.assertEqual(l(t)[0],o,t)
        for t in('CC BY-NC 2.0','CC BY-ND 4.0','CC BY-NC-SA 4.0','by-nc 2.0','GFDL','Fair use','','All rights reserved'): s.assertIsNone(l(t),t)
    def setup_net(s,pick,meta=None):
        import io; from PIL import Image; from agent import photos
        b=io.BytesIO(); Image.linear_gradient('L').resize((1280,850)).convert('RGB').save(b,'JPEG'); b=b.getvalue(); s.asked=[]
        info=lambda n,lic,**k:dict(title=f'File:Pic {n}.jpg',index=n,imageinfo=[dict(url='https://u/x.jpg',thumburl='https://u/t.jpg',width=k.get('w',3000),height=2000,mime=k.get('mime','image/jpeg'),descriptionurl='https://c/p',extmetadata=dict(LicenseShortName=dict(value=lic),Artist=dict(value='<a href="x">Ravi &amp; Co</a>'),Restrictions=dict(value=k.get('r',''))))])
        pages={str(i):v for i,v in enumerate([info(1,'CC BY-SA 4.0'),info(2,'CC BY-NC 2.0'),info(3,'CC BY 4.0',w=500),info(4,'CC0'),info(5,'CC BY 4.0',r='personality'),info(6,'CC0',mime='image/svg+xml')])}
        def get(u,**k):
            r=mock.Mock(status_code=200,headers={}); r.json=lambda:dict(query=dict(pages=pages)) if 'commons' in u else dict(results=[]); r.raw.read=lambda *a,**k:b; return s.net.pop(0) if getattr(s,'net',None) else r
        def ask(p,m=None,images=()):
            if 'One last check' in p: return json.dumps(dict(ok=s.last.pop(0) if getattr(s,'last',None) else True,why=''))
            s.asked.append((p,len(images))); return json.dumps(dict(picks=pick if isinstance(pick,list) else [] if pick<0 else [dict(n=pick,people='none',why='fits',focus=[.4,2])]))
        for x in(mock.patch.object(photos.requests,'get',get),mock.patch.object(photos.writer,'ask',ask),mock.patch.object(photos.time,'sleep')): x.start(); s.addCleanup(x.stop)
        return photos
    def test_only_allowed_photos_reach_the_ai(s):
        f=s.setup_net(1); im,i=f.find(dict(headline='x',category='money',photo_search=['gold jewellery'])); s.assertEqual(s.asked[0][1],2); s.assertEqual((i['id'],i['by'],i['lic'],i['focus']),('c:File:Pic 4.jpg','Ravi & Co','CC0',[.4,1.0]))
        im,i=f.find(dict(headline='x',category='money',photo_search=['gold']),used=['c:File:Pic 1.jpg']) or (0,None); s.assertIsNone(i)
    def test_told_to_slow_down_it_waits_and_retries(s):
        f=s.setup_net(0); s.net=[mock.Mock(status_code=429,headers={'Retry-After':'7'}),mock.Mock(status_code=200,headers={},json=lambda:dict(error=dict(code='ratelimited')))]
        s.assertIsNotNone(f.find(dict(headline='x',category='money',photo_search=['gold']))); s.assertIn(7,[c[0][0] for c in f.time.sleep.call_args_list])
    def test_busy_search_falls_back_to_wikipedia(s):
        f=s.setup_net(0); real=f.requests.get; asked=[]
        def get(u,**k):
            asked.append(u.split("/")[2]); P=k.get("params") or {}
            if "commons" in u and P.get("generator"): return mock.Mock(status_code=200,headers={},json=lambda:dict(error=dict(code="cirrussearch-too-busy-error")))
            if "en.wikipedia" in u: return mock.Mock(status_code=200,headers={},json=lambda:dict(query=dict(pages={"1":dict(index=1,pageimage="Pic_1.jpg")})))
            return real(u,**k)
        f._busy.clear(); f._closed.clear()
        with mock.patch.object(f.requests,"get",get): r=f.find(dict(headline="x",category="science",photo_search=["cheetah","cheetah cub","cheetah Kuno"]))
        s.assertIsNotNone(r); s.assertIn("en.wikipedia.org",asked); f._busy.clear()
    def test_a_site_that_says_no_is_left_alone(s):
        f=s.setup_net(0); f._closed.clear(); n=[]
        with mock.patch.object(f.requests,"get",lambda u,**k:n.append(u) or mock.Mock(status_code=403,headers={})):
            for _ in range(3):
                with s.assertRaises(f.requests.HTTPError): f._get("https://live.example.com/a.jpg")
        s.assertEqual(len(n),1); f._closed.clear()
    def test_last_look_can_refuse(s):
        two=[dict(n=0,people='none',why='',focus=[.5,.5]),dict(n=1,people='none',why='',focus=[.5,.5])]; S=dict(headline='x',category='money',photo_search=['gold'])
        f=s.setup_net(two); s.last=[False,True]; s.assertEqual(f.find(S)[1]['id'],'c:File:Pic 4.jpg'); s.last=[False,False]; s.assertIsNone(f.find(S))
    def test_collages_are_refused(s):
        from agent.photos import collage; from PIL import Image
        n=lambda:Image.effect_noise((600,400),90).convert('RGB'); c=Image.new('RGB',(1210,810),(255,255,255)); [c.paste(n(),(x,y)) for x in(0,610) for y in(0,410)]
        s.assertTrue(collage(c)); s.assertFalse(collage(n())); s.assertFalse(collage(Image.linear_gradient('L').convert('RGB')))
    def test_photographer_names_are_clean(s):
        from agent.photos import author as a
        for t,o in(('Anas Khan [ http://www.facebook.com/anas','Anas Khan'),('This Photo was taken by Timothy A. Gonsalves. Feel free to use','Timothy A. Gonsalves'),('<a href="//x">Pinakpani</a>','Pinakpani'),('Shan.H.Fernandes','Shan.H.Fernandes'),('Timothy A. Gonsalves . Feel free to use','Timothy A. Gonsalves'),('Photograph by Ravi Kumar (talk)','Ravi Kumar')): s.assertEqual(a(t),o)
    def test_dark_photos_are_refused(s):
        from agent.photos import dull; from PIL import Image
        s.assertTrue(dull(Image.new('RGB',(600,400),(12,12,16)))); s.assertFalse(dull(Image.linear_gradient('L').resize((600,400)).convert('RGB')))
    def test_no_strangers_in_serious_news(s):
        k=lambda *w:[dict(n=i,people=x,why='',focus=[.5,.5]) for i,x in enumerate(w)]; S=dict(headline='Navy arrests fishermen',category='india',photo_search=['boats'],look=dict(tone='serious'))
        f=s.setup_net(k('clear','crowd')); s.assertIsNone(f.find(S)); s.assertEqual(f.find(dict(S,look={}))[1]['id'],'c:File:Pic 4.jpg'); s.assertIsNone(f.find(dict(S,look={},risk='high')))
        f=s.setup_net(k('clear','none')); s.assertEqual(f.find(S)[1]['id'],'c:File:Pic 4.jpg')
        f=s.setup_net([dict(n=0,why='people not stated')]); s.assertIsNone(f.find(dict(S,look={})))
    def test_ai_may_refuse_all(s): s.assertIsNone(s.setup_net(-1).find(dict(headline='x',category='money',photo_search=['gold'])))
    def test_no_search_no_photo(s): s.assertIsNone(s.setup_net(0).find(dict(headline='x',category='money')))
class Look(unittest.TestCase):
    def pick(s,title,**k):
        from agent import look
        return look.choose(dict(GOOD,headline=title,**k),news.group([it('NDTV',title)])[0])
    def test_arrows_tell_the_truth(s):
        s.assertEqual(s.pick('Gold price rises in Chennai today',effect='down')['effect'],'none'); s.assertEqual(s.pick('Petrol price hike from midnight',character='petrol',effect='up')['effect'],'up')
        s.assertEqual(s.pick('Gold price rises in Chennai today',character='gold_slide')['character'],'coin')
    def test_count_must_match(s):
        s.assertEqual(s.pick('5 new metro trains for Chennai',character='metro',count=5)['count'],5); s.assertEqual(s.pick('New metro trains cost ₹5 crore',character='metro',count=5)['count'],1)
    def test_unknown_character(s): s.assertEqual(s.pick('New app launched for students',character='dragon',category='tech')['character'],'phone')
    def test_serious_news_gets_a_calm_object(s):
        for t,o in(("Sabarimala temple doors open today for season","vilakku"),("Five killed as lorry hits car near Salem","candle"),("Bus accident near Trichy leaves many injured","cone"),("Madras high court quashes order on fees","gavel"),("Chief minister Stalin opens new bridge in Madurai","mic"),("Army foils terror attack, two killed","newspaper"),("Church marks its centenary in Nagapattinam","newspaper")):
            k=s.pick(t,character="newspaper"); s.assertIsNone(k["character"]); s.assertEqual(k["object"],o,t)
class Logic(unittest.TestCase):
    def test_grouping(s):
        g=news.group(GOLD+[it("NDTV","Six cricketers killed in lorry collision in Andhra"),it("Deccan Herald","Six cricketers killed as lorry hits vehicle in Kurnool"),it("NDTV","Chennai Metro opens new line to Poonamallee")])
        s.assertEqual(sorted(len(x["publishers"]) for x in g),[1,2,2])
    def test_doubt_kept(s):
        src="TN buses to reportedly drop message from LED boards"; p=dict(GOOD,headline="TN buses drop message from LED boards",impact="Easier to read.",caption="It is gone.")
        s.assertTrue(any("unsure" in e for e in writer.problems(p,src)))
        s.assertFalse(writer.problems(dict(p,headline="TN buses may drop message from LED boards"),src))
    def test_copying_caught(s):
        src="The state government told officials to remove the scheme message from all buses at once"; s.assertTrue(any("close" in e for e in writer.problems(dict(GOOD,headline="Buses lose the scheme message soon",impact="ok.",caption=src),src)))
    def test_stranger_ignored(s):
        from agent.telegram import Phone
        with mock.patch.dict(os.environ,{"TELEGRAM_TOKEN":"t","TELEGRAM_CHAT_ID":"1"}):
            p=Phone(); p._c=lambda m,**k:[] if m!="getUpdates" else [dict(update_id=5,message={"from":{"id":9},"text":"/stop"}),dict(update_id=6,message={"from":{"id":1},"text":"/status"})]
            s.assertEqual(p.updates(0),(["/status"],7))
if __name__=="__main__": unittest.main()
