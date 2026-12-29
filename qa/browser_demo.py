"""Run only on a temporary demo. Needs Playwright and Chromium."""
import os
from playwright.sync_api import sync_playwright
from time import time
from tempfile import TemporaryDirectory
from pathlib import Path
from docx import Document
tmp=TemporaryDirectory()
cv=str(Path(tmp.name)/'cv.docx')
doc=Document();doc.add_paragraph('Python SQL and 2 years experience');doc.save(cv)
with sync_playwright() as w:
 b=w.chromium.launch(headless=True,executable_path=os.getenv('TEST_CHROME'),args=['--disable-dev-shm-usage'])
 def click(s):p.get_by_role('button',name=s,exact=True).first.click()
 def fill(k,v):p.locator('[name='+k+']').first.fill(v)
 def wait(t):p.get_by_text(t,exact=False).filter(visible=True).first.wait_for()
 def link(t):p.get_by_role('link',name=t,exact=True).first.click()
 stamp=str(int(time()))
 errors=[]
 def enter(role,reg=True):
  global p
  p=b.new_page();p.set_default_timeout(10000);p.on('pageerror',lambda e:errors.append(str(e)))
  p.add_init_script("localStorage.setItem('tb-theme','dark')")
  p.add_init_script("""sessionStorage.setItem('tb-voice-ok','yes');window.SpeechRecognition=class { start(){setTimeout(()=>{this.onresult({results:[[{transcript:"hi"}]]});this.onend()},120)} abort(){} stop(){this.onend()} }""")
  p.goto('http://127.0.0.1:8000/portal/')
  p.get_by_role("button",name="Recruiter example").click();wait("Three applications for Junior");p.get_by_role("button",name="Candidate example").click()
  p.locator('.hero .actions a').filter(has_text=role).click()
  vals=[stamp+'.'+role+'@example.com','Demo@12345']
  if reg:
   link('Create an account');wait('Confirm password')
   vals=['Demo Person']+(['Orbit Co'] if role=='recruiter' else [])+vals+['Demo@12345']
  for i,v in enumerate(vals):p.locator('form input').nth(i).fill(v)
  p.locator('form .btn').click()
  if reg:
   wait("Check your email")
   assert not p.evaluate("sessionStorage.tb")
   assert p.locator("#resend").is_disabled()
   p.locator('[name=code]').fill(Path(os.environ['QA_MAILBOX']).read_text())
   p.get_by_text("Verify and sign in",exact=False).click()
   print(role,'email verification passed')
  wait('Hiring overview' if role=='recruiter' else 'Welcome back,')
  click('Hiring assistant' if role=='recruiter' else 'Career assistant')
  p.evaluate("""()=>{window.confirm=()=>true;window.turns=[];speechSynthesis.speak=u=>{turns.push(u.text);setTimeout(()=>u.onend(),50)}}""")
  click("Talk to Pip")
  p.wait_for_function("turns.length>=2")
  click("End voice")
  p.wait_for_timeout(550)
  assert p.evaluate("turns.length===2 && turns[0].includes('Pip')")
  click("Clear chat")
  print("Hands-free conversation passed",role)
  click('Dictate a message');wait('Check the transcript');assert p.get_by_label('Ask Pip').input_value()=='hi'
  click('Send message');p.locator('.typing').wait_for();wait('Hey!');p.get_by_label('Ask Pip').fill('Daily brief');click('Send message');p.locator('.tbanswer b').first.wait_for();click('Close chat')
  print(role,'register' if reg else 'login','passed')
  p.set_viewport_size({'width':375,'height':740});click('Hiring assistant' if role=='recruiter' else 'Career assistant');box=p.locator('.tbwindow').bounding_box();assert box['x']>=0 and box['x']+box['width']<=375 and box['y']>=0;click('Close chat');p.set_viewport_size({'width':1280,'height':820})
  return p
 try:
  r=enter('recruiter');link('Manage jobs ↗');click('Post a job +')
  click('Hiring assistant');click('Who needs review?');wait('You’re caught up.');click('Close chat')
  title='Test Analyst '+stamp
  for k,v in dict(title=title,location='Bengaluru',requiredSkills='Python, SQL',description='Analyze time series and document results').items():fill(k,v)
  click('Publish job');wait(title);click('Dashboard');wait(title)
  c=enter('candidate');assert not p.locator('.orb').count();link('Profile & résumé');fill('location','Pune');fill('headline','Engineer');click('Save profile');wait('Profile saved')
  p.locator('[name=file]').set_input_files(cv);click('Upload and merge skills');wait('skills identified')
  assert p.locator(".skillSet span").first.evaluate("el=>getComputedStyle(el).backgroundColor")== "rgb(32, 75, 74)"
  click("Career assistant")
  p.get_by_label("Ask Pip").fill("I actually don't like your voice");click("Send message");wait("switch to text")
  p.get_by_label("Ask Pip").fill("hi can you find me jobs related to python");click("Send message")
  p.locator(".tbanswer").filter(has_text=title).first.wait_for()
  click("Close chat")
  print("Voice feedback and conversational Python search passed")
  calls=[]
  p.on('request',lambda req: calls.append((req.url,req.post_data_json)) if '/agents/' in req.url else None)
  click('Career assistant');p.get_by_label('Ask Pip').fill('Find Python jobs in Bengaluru');click('Send message');p.locator('.tbanswer').filter(has_text='% fit').nth(1).wait_for()
  p.get_by_label('Ask Pip').fill('What about Pune?');click('Send message')
  p.locator('.typing').wait_for(state='hidden')
  assert len(calls)==2 and all(url.endswith('/agents/run') for url,_ in calls),calls
  assert calls[-1][1]['keyword']=='Python' and calls[-1][1]['location']=='Pune',calls
  for phrase in ['Find Python and SQL jobs in Bengaluru','Remote only','For freshers','What about Pune?','Clear filters']:
   p.get_by_label('Ask Pip').fill(phrase)
   with p.expect_response(lambda r:r.url.endswith('/agents/run'),timeout=5000):
    click('Send message')
   p.locator('.typing').wait_for(state='hidden')
   assert calls[-1][1]['keyword']=='Python and SQL',calls
  assert calls[-2][1]['remote'] and calls[-2][1]['fresher'] and calls[-2][1]['location']=='Pune'
  assert not any(calls[-1][1][k] for k in ('remote','fresher','location'))
  print('Multi-skill search, remote, fresher, city and clear passed')
  print('City follow-up retained Python, bypassed model twice')
  click('Close chat')
  click('Dashboard');wait(title)
  fill('years','1.5');click('Save experience');wait('Saved to your profile')
  p.reload();wait(title);assert float(p.locator('[name=years]').input_value())==1.5
  click("Check fit");wait("Your profile lists 1.5 yr");click("✕")
  print("Experience saved across reload and fit refreshed")
  row=p.locator('.item').filter(has_text=title)
  row.get_by_text('Save',exact=True).click();row.get_by_text('Unsave').wait_for()
  row.locator('h3').click();p.locator('dialog[open]').get_by_role('button',name='Apply',exact=True).click(); click('Confirm application');row.get_by_text('Applied',exact=False).wait_for()
  if os.getenv("TEST_PASSPORT"):
   link('Passport');wait('Show your work')
   p.get_by_placeholder('github-user/project').fill('sample/demo');click('Scan repository')
   wait('Scan saved privately');wait('Import · main.py')
   p.get_by_text('Manage sharing',exact=False).first.click();click('Share project');wait('Revoke access')
   click('Defend my project')
   for i in range(5):
    wait('Question '+str(i+1)+' of 5')
    if not i:
     click("Dictate a message");wait("Check the transcript")
     assert p.get_by_label("Your defense answer").input_value()=="hi"
    p.get_by_label("Your defense answer").fill("I built an API to return data. I would test empty input and expect an error.")
    click("Next question" if i!=4 else "Finish interview")
   wait("Practice summary");click("Share summary");wait("Revoke summary")
   print("Five rounds, voice edit and report sharing passed")
   click('Career assistant');p.get_by_label('Ask Pip').fill('my github evidence');click('Send message');wait('Open Passport');click('Close chat')
   click('Dashboard');wait('Welcome back,')
   print('Scan, share and Pip passed')
  p=r;click('↻ Refresh');p.locator('.item').filter(has_text='Pune').first.wait_for();click('Compare ↗');wait('Compare applicants');click('✕');click('Review →');click('Start review');wait('In review');p.locator('.item .main').first.click();click('Shortlist');p.locator('.item .pill').filter(has_text='Shortlisted').first.wait_for()
  if os.getenv("TEST_PASSPORT"):
   p=r;link("Manage jobs ↗");wait("Your openings");click('Review (1)')
   p.locator('.proofview summary').first.click();wait('Import · main.py');wait('Practice summary');assert 'I built an API' not in p.locator('body').inner_text()
   p=c;link('Passport');p.locator('.passport select').select_option(index=1);wait('Required skills with matching labels');wait('Python · SQL')
   p=c;p.get_by_text('Manage sharing',exact=False).first.click();click('Revoke access');wait('Sharing stopped')
   p=r;p.locator('.proofview summary').first.click();p.locator('.proofview summary').first.click();wait('No projects shared')
   p=c;click('Dashboard');wait('Welcome back,')
   print('Recruiter access and revocation passed')
  p=c;link('Track applications ↗');wait('shortlisted');p.get_by_text('Track application',exact=True).first.click();wait('In review');print('Shortlist visible')
  p.get_by_text("Check fit",exact=True).first.click();wait("estimated fit")
  click("Career assistant");p.get_by_label("Ask Pip").fill("Find jobs in Atlantis");click("Send message");wait("I couldn’t find results for Atlantis")
  click("What skills am I missing?");wait("your profile covers");click("Close chat")
  print("Application fit and skill follow-up after empty city search passed")
  assert p.locator('.tbSteps .done').count()==3 and p.locator('.tbSteps li').count()==6
  click("Contact recruiter");p.get_by_label("Message text").fill("What are the next steps?");click("Send");wait("What are the next steps?");click("Close inbox")
  p=r;click("Notifications");p.locator(".ibRow").filter(has_text="New message").first.click();wait("What are the next steps?")
  p.get_by_label("Message text").fill("Please share availability");click("Send");wait("Please share availability");click("Close inbox")
  p=c;click("Contact recruiter");wait("Please share availability");click("Close inbox")
  click("Career assistant");p.get_by_label("Ask Pip").fill("help me with my application");click("Send message");wait("Prepare one example");click("Close chat")
  print("Timeline, inbox, alert and contextual application help passed")
  click('Readiness');wait('Strong skills')
  click('Simulator');p.locator('[name=original]').set_input_files(cv);click('Analyze');wait('%');print('Simulation passed')
  for role in ['candidate','recruiter']:
   p=enter(role,False);click('Sign out');p.locator('.hero').wait_for();assert not p.evaluate('sessionStorage.getItem("tb")')
  p=r
  if not os.getenv("TEST_PASSPORT"):link("Manage jobs ↗");wait("Your openings")
  for tab in [r,c]:
   token=tab.evaluate("sessionStorage.tb")
   tab.locator('.brandHome').click()
   tab.locator('a.logo').wait_for()
   tab.locator('a.logo').click()
   tab.locator('.hero').wait_for()
   assert tab.url.endswith('/dashboard.html') and token and tab.evaluate("sessionStorage.tb")==token
   tab.goto("http://127.0.0.1:8000/portal/#how")
   assert tab.locator("header .brand").get_attribute("href")=="./dashboard.html"
   tab.locator("header .brand").click()
   tab.locator("a.logo").wait_for()
   assert token==tab.evaluate("sessionStorage.tb")
  print('Home links passed')
  assert not errors,errors
 except Exception:
  print(errors,p.locator('body').inner_text()[:500]);raise
