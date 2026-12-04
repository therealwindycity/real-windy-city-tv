"""Level 3: hand-verified investigations. Every clip time and caption below was checked against the meeting
captions word by word; speaker names are only those stated on the recording (self-introductions, the chair
recognizing a member, or the roll call). Run: python -m rwcads.investigations  -> appends specs to specs.jsonl."""
import json, html
from .core import CFG, path

def T(s):
    h, m, x = s.split(':'); return int(h) * 3600 + int(m) * 60 + float(x)

J8 = 'City_Council_-_06-08-26'
CC = 'Cheyenne City Council'
CITY_SRC = f'SOURCE: CITY OF {CFG["city"].upper()} MEETING VIDEO · CAPTIONS CHECKED AGAINST THE RECORDING'

def clip(key, a, b, tag, name, date, caps, bw=False, timer=None, src=CITY_SRC):
    a, b = T(a), T(b)
    segs = [dict(t0=round(T(t) - a, 2), text=x) for t, x in caps]
    d = dict(kind='clip', media=key, start=a, end=b, tag=tag, name=name, date=date, segs=segs, bw=bw, src=src)
    if timer: d['timer'] = dict(timer, **{'from': timer.get('from', 0)})
    return d

def anim(body, vo, src='', tail=1.0, js=''):
    return dict(kind='anim', body=body, vo=vo, src=src, tail=tail, js=js)

def card(body, vo, src='', tail=0.8, **k):
    return dict(kind='card', body=body, vo=vo, src=src, tail=tail, **k)

def ledger(rows, title, kick):
    """rows: (item, what, duration 'm:ss', public, council, flag)"""
    secs = lambda d: int(d.split(':')[0]) * 60 + int(d.split(':')[1])
    mx = max(secs(r[2]) for r in rows)
    out = ''
    for i, (item, what, dd, pub, cnc, flag) in enumerate(rows):
        dl = .7 + .55 * i; w = max(3, 100 * secs(dd) / mx)
        out += (f'<div class="a" style="animation-delay:{dl:.2f}s;margin:0 0 20px">'
                f'<div style="display:flex;justify-content:space-between;align-items:baseline"><div style="font:800 27px Inter">{item} &middot; {what}</div>'
                f'<div style="font:400 46px Anton;color:{"#e11d2a" if flag else "#fbbf24"}">{dd}</div></div>'
                f'<div class="gt" style="height:14px;margin:6px 0 6px"><div class="gb {"r" if flag else ""}" style="width:{w:.1f}%;animation-delay:{dl+.15:.2f}s"></div></div>'
                f'<div style="font:600 21px Inter;color:#94a3b8">Public: {pub} &nbsp;&middot;&nbsp; Council comments: {cnc}</div></div>')
    return f'<div class="k a">{kick}</div><div class="t s a" style="margin-bottom:26px">{title}</div>{out}'

# ------------------------------------------------------------------ 67 SECONDS: THE QUIET VOTES
def quiet_votes():
    J = f'{CC} · June 8, 2026'
    rows = [('ITEM 8', 'Solid waste fees, +1% / +3% (final)', '1:07', 'none', 'none heard', True),
            ('ITEM 9', 'HR Ranch rezoning (final)', '1:29', 'none (applicant\'s agent available)', 'none heard', True),
            ('ITEM 10', 'FY2027 budget, $83M general fund (final)', '16:24', '2 people, 3 comments', '3 members, plus the mayor', False),
            ('ITEM 11', 'I-80 business park rezoning (final)', '5:51', '1 caller', '1 member', False),
            ('ITEM 12', 'Water &amp; sewer +5%, service fee +3% (final)', '9:28', '1 caller', '4 members, plus the mayor', False),
            ('ITEM 13', 'Police employment terms, 3% (2nd reading)', '0:44', 'none', 'none heard', True)]
    sc = [
     clip(J8, '1:27:13', '1:28:09.5', 'A FEE INCREASE, <span class="hl">START TO FINISH</span>', 'Mayor Patrick Collins, presiding', f'{J} · Item 8, third reading', [
        ('1:27:13', 'CHAIR: "This is our annual review of our solid waste fees..."'),
        ('1:27:16', '"...it\'s a 1% increase in residential, 3% for commercial."'),
        ('1:27:19', '"We\'ll go out to the audience, see if anybody\'s here to speak to our solid waste fee schedule."'),
        ('1:27:23', '"All right. <span class="hl">Hearing none.</span>"'),
        ('1:27:32', '"Mr. Mayor, the recommendation of the finance committee is to approve on third and final reading. And I so move."'),
        ('1:27:38', 'CHAIR: "Comments on the fee schedule by the members of the governing body."'),
        ('1:27:48', '"Okay. <span class="hl">Hearing none.</span> Madame Clerk."'),
        ('1:27:51', '[ROLL CALL]'),
        ('1:28:06', 'CLERK: "The ordinance is approved on third and final reading, with Mr. Moody voting no."')],
        timer={'from': 14, 'label': 'SINCE THE ITEM WAS CALLED'}),
     card('<div class="t" style="font-size:230px;color:#fbbf24">67</div><div class="t m">SECONDS.</div>'
          '<div class="lbl" style="margin-top:24px">Called, moved, voted, final. No one from the audience. No council comment heard.</div>',
          "Sixty-seven seconds. That's how long it took, on June eighth, to give final approval to a solid waste fee increase. No one from the audience spoke. No council comment was heard. One no vote.",
          src='ITEM CALLED 1:26:59 · RESULT ANNOUNCED 1:28:06 · CITY COUNCIL VIDEO, JUNE 8, 2026'),
     anim('<div class="k a">An investigation &middot; The Real Windy City</div><div class="t a" style="font-size:150px;animation-delay:.2s">THE QUIET<br><span class="hl">VOTES</span></div>'
          '<div class="lbl a" style="animation-delay:1.2s;margin-top:28px;font-size:34px">What passes in Cheyenne when the room is empty, and what happens when it isn\'t.</div>',
          "The quiet votes. What passes in Cheyenne when the room is empty. And what happens when it isn't."),
     anim(ledger(rows, 'ONE NIGHT. SIX VOTES.', 'June 8, 2026 &middot; Cheyenne City Council &middot; items 8 to 13'),
          "One night. Six votes. A fee increase: one minute, seven seconds. A rezoning: a minute and a half. A police contract with a three percent raise, on second reading: forty-four seconds. "
          "The city's budget, eighty-three million dollars in the general fund: sixteen minutes, with one caller, and one man who rode his bicycle in.",
          src='TIMES FROM ITEM CALLED TO RESULT ANNOUNCED · CITY COUNCIL VIDEO, JUNE 8, 2026 · COUNTS AS HEARD ON THE RECORDING', tail=1.6),
     clip(J8, '1:29:54', '1:30:15', 'THE <span class="hl">$83 MILLION</span> QUESTION', 'Mayor Patrick Collins, presiding', f'{J} · Item 10, third reading', [
        ('1:29:54', '"Well, hopefully tonight is the last step in our fiscal 2027 budget process."'),
        ('1:30:01', '"...before us now is about an <span class="hl">$83 million general fund budget</span> for the city of Cheyenne."'),
        ('1:30:12', '"We\'ll go out to the audience and see if anybody has any comments or questions about our budget."')], bw=True),
     clip(J8, '1:33:13', '1:33:47', 'ONE CALLER. <span class="hl">THREE MINUTES.</span>', 'Charles Miller, by phone · then the chair', f'{J} · Item 10, third reading', [
        ('1:33:13', 'MILLER: "Third, you are appropriating over 22.7 million from the optional 1% sales tax fund..."'),
        ('1:33:23', 'CHAIR: "Mr. Miller, <span class="hl">your time\'s up.</span> Thank you for calling."'),
        ('1:33:36', 'CHAIR: "Anybody else in the audience want to speak to the budget? All right..."'),
        ('1:33:44', '"...may we have a motion, please?"')]),
     anim('<div class="k a">Then, on the floor</div><div class="t s a" style="margin-bottom:30px">$1,000,000 FROM RESERVES</div>'
          '<div class="tl">'
          '<div class="ev a" style="animation-delay:.8s"><div class="d">+ $250,000 &middot; FLEET GENERATOR</div><div class="x">Audience: hearing none. Council: no comments. Voice vote.</div></div>'
          '<div class="ev a" style="animation-delay:2.4s"><div class="d">+ $750,000 &middot; PARK PAVEMENT</div><div class="x">Two speakers. Approved, Mr. Moody voting no.</div></div>'
          '<div class="ev a" style="animation-delay:4.0s"><div class="d">+ 1 ATTORNEY POSITION</div><div class="x">Funded by cutting the council\'s discretionary line. Approved.</div></div></div>',
          "Then, three amendments made on the floor. Two hundred fifty thousand dollars from reserves for a generator: no one from the audience, no council comment, a voice vote. "
          "Seven hundred fifty thousand for park pavement: two speakers, approved. And a new attorney position.",
          src='CITY COUNCIL VIDEO, JUNE 8, 2026, 1:33:54 TO 1:41:23 · AMOUNTS AS STATED IN THE MOTIONS', tail=1.4),
     clip(J8, '1:41:22.5', '1:41:30.5', '"A LITTLE <span class="hl">BIT BIGGER</span>"', 'Mayor Patrick Collins, presiding', f'{J} · Item 10', [
        ('1:41:22.5', '"All right. That third amendment is approved, and we\'re back on the main motion..."'),
        ('1:41:26.5', '"...which is the budget, which is <span class="hl">a little bit bigger now.</span>"')], bw=True),
     clip(J8, '1:45:43', '1:46:09.5', 'FINAL <span class="hl">PASSAGE</span>', 'Roll call', f'{J} · Item 10', [
        ('1:45:43', 'CHAIR: "And with that, Madam Clerk, if you take the vote."'),
        ('1:45:47', 'CLERK: "Mayor Collins—"  MAYOR: "<span class="hl">Heck yes.</span>"'),
        ('1:45:50', '[ROLL CALL]'),
        ('1:46:05', 'CLERK: "This budget is approved on third and final reading as amended."')], bw=True),
     clip(J8, '1:36:45', '1:37:13', 'THE CITY\'S <span class="hl">ANSWER</span>', 'Mayor Patrick Collins, presiding', f'{J} · during public comment', [
        ('1:36:45', '"Mr. Miller, you realize <span class="hl">we did this in committee</span>, right? So, this is not the first time this governing body or the public has heard about this."'),
        ('1:37:04', '"...it\'s already been through one public hearing. This is a second one. <span class="hl">We didn\'t spring this on anybody.</span>"')], bw=True),
     card('<div class="k">Fair point. So check it.</div><div class="t m">COMMITTEE FIRST.<br>COUNCIL SECOND.</div>'
          '<div class="q s" style="margin-top:30px">If the real debate happens in committee, the public record of it should be easy to find, and easy to attend. <span class="hl">Is it?</span></div>',
          "Fair point. These items do go through committee first. So if the real debate happens there, the record of it should be easy to find, and easy to attend. Is it?"),
     anim('<div class="k a">When the public does show up</div>'
          '<div class="row a" style="animation-delay:.3s"><div class="num rd">37</div><div class="lbl">minutes on the inspection-warrants ordinance, Feb. 9<br>(36 at the Jan. 26 reading, then postponed)</div></div>'
          '<div class="row a" style="animation-delay:1.5s"><div class="num">50</div><div class="lbl">of every 100 council meetings in 2026 had<br>"your time is up" (27 elsewhere)</div></div>'
          '<div class="row a" style="animation-delay:2.7s"><div class="num">70</div><div class="lbl">had a "point of order"<br>(14 elsewhere)</div></div>',
          "And when the public does show up? The inspection-warrants ordinance: thirty-seven minutes. The clock comes out: your time is up, in half of this year's meetings. Points of order, in seventy percent.",
          src='MINUTES ESTIMATED FROM CAPTIONS · PHRASE COUNTS: THE REAL WINDY CITY CAPTION INDEX, 20 CHEYENNE MEETINGS VS. 9,059 U.S. COUNCIL MEETINGS OF 3+ HOURS', tail=1.4),
     clip('City_Council_-_06-08-26', '1:12:03', '1:12:07.5', 'WHEN YOU <span class="hl">SHOW UP</span>', 'The chair', f'{J}', [('1:12:03', '"I apologize, but <span class="hl">your time is up</span>, sir. Thank you."')], bw=True),
     clip('City_Council_-_05-11-26', '0:55:13', '0:55:16.5', 'WHEN YOU <span class="hl">SHOW UP</span>', 'The chair', f'{CC} · May 11, 2026', [('0:55:13', '"<span class="hl">Time is up</span>, sir. Thank you. Anybody else?"')], bw=True),
     card('<div class="t m">WHEN NOBODY\'S WATCHING,<br>IT TAKES <span class="hl">A MINUTE.</span></div><div class="t m" style="margin-top:26px">WHEN YOU SHOW UP,<br>YOU GET <span class="hl">THREE.</span></div>',
          "When nobody's watching, it takes a minute. When you show up, you get three.", tail=1.4),
     card(f'<div class="k">The data center ordinance has had two readings</div><div class="cta">BE IN<br>THE ROOM.<br><span class="hl">{CFG["next_meeting"].split(" · ")[0]}</span></div>'
          f'<div class="em">{CFG["next_meeting_place"]}</div><div class="ph">{CFG["contact_phone"]}</div>',
          f"The new data center ordinance has had two readings. Be in the room. {CFG['next_meeting_spoken']} Or call {CFG['contact_name']}: {CFG['contact_phone_spoken']}.",
          src='SECTION 5.7.1 DATA CENTERS: 1ST READING NOV. 9, 2ND READING NOV. 23, 2026 (READING LIST). CONFIRM THE AGENDA WITH THE CITY CLERK.', tail=1.2),
     dict(kind='end')]
    return dict(id='investigation-quiet-votes', template='investigation', topic='quiet_votes', title='67 Seconds: The Quiet Votes',
                post_text=(f'67 seconds. That is how long Cheyenne City Council took on June 8 to give final approval to a solid waste fee increase: '
                           f'no one from the audience, no council comment heard. The same night: an $83 million general fund budget, one caller, cut off at three minutes, '
                           f'and $1 million added from reserves on the floor. Watch the record and decide: {CFG["facebook_url"]} #Cheyenne #Wyoming #PublicRecord'),
                review=['All clips: City_Council_-_06-08-26 (plus 05-11-26 0:55:13). Times and captions hand-checked.'], notes='hand-verified', scenes=sc)

# ------------------------------------------------------------------ THANK YOU FOR CALLING
def thank_you_for_calling():
    J = f'{CC} · June 8, 2026'
    sc = [
     clip(J8, '1:33:19', '1:33:36', '"THANK YOU <span class="hl">FOR CALLING</span>"', 'Charles Miller, by phone · then the chair', f'{J} · $83M budget, final reading', [
        ('1:33:19', 'MILLER: "...this is the exact fund..."'),
        ('1:33:23', 'CHAIR: "Mr. Miller, <span class="hl">your time\'s up.</span> Thank you for calling."')]),
     anim('<div class="k a">An investigation &middot; The Real Windy City</div><div class="t a" style="font-size:140px">THANK YOU<br><span class="hl">FOR CALLING</span></div>'
          '<div class="lbl a" style="animation-delay:1.2s;margin-top:28px;font-size:34px">How Cheyenne\'s council treats the people who speak to it, in its own words.</div>',
          "Thank you for calling. How Cheyenne's council treats the people who speak to it. In its own words."),
     anim('<div class="k a">The clock, by the numbers</div>'
          '<div class="row a" style="animation-delay:.3s"><div class="num rd">50</div><div class="lbl">of every 100 Cheyenne council meetings in 2026:<br>"your time is up"</div></div>'
          '<div class="row a" style="animation-delay:1.4s"><div class="num gy">27</div><div class="lbl">at long council meetings elsewhere</div></div>'
          '<div class="row a" style="animation-delay:2.5s"><div class="num rd">70</div><div class="lbl">of every 100: "point of order"<br>(14 elsewhere)</div></div>',
          "Half of this year's Cheyenne council meetings: your time is up. Elsewhere, about a quarter. Points of order: seventy percent here, fourteen elsewhere.",
          src='THE REAL WINDY CITY CAPTION INDEX · 20 CHEYENNE COUNCIL MEETINGS, 2026, VS. 9,059 U.S. COUNCIL MEETINGS OF 3+ HOURS · MACHINE CAPTIONS'),
     clip(J8, '1:36:45', '1:37:37.5', 'MID-COMMENT, <span class="hl">QUESTIONED</span>', 'Mayor Patrick Collins, presiding · Charles Miller, by phone', f'{J} · during his three minutes', [
        ('1:36:45', 'CHAIR: "Mr. Miller, you realize we did this in committee, right?"'),
        ('1:36:52', 'MILLER: "Uh, well, so these amendments..."'),
        ('1:36:54', 'CHAIR: "Mr. Miller, <span class="hl">are you aware of that?</span>"'),
        ('1:37:01', 'MILLER: "Would I be able to finish my..."'),
        ('1:37:04', 'CHAIR: "<span class="hl">I just asked you a question, sir.</span> ...We didn\'t spring this on anybody."'),
        ('1:37:20', 'MILLER: "If you have questions for me, I would be able to answer them when my three minutes is..."'),
        ('1:37:27', 'CHAIR: "I\'ll add a couple seconds to your time. I asked you a simple question, sir..."'),
        ('1:37:35', 'CHAIR: "That\'s okay. You don\'t have to answer. <span class="hl">I think we know the answer.</span>"')], bw=True),
     clip('City_Council_-_04-27-26', '3:11:29', '3:11:37.5', 'APRIL 27: <span class="hl">"TELL CHATGPT"</span>', 'Mayor Patrick Collins, presiding', f'{CC} · April 27, 2026', [
        ('3:11:29', '"My whole council is saying point of order. Mr. Miller, you\'re not on the postponement."'),
        ('3:11:32', '"You need to tell <span class="hl">ChatGPT</span> you got to get focused on what we\'re talking about here."')], bw=True),
     clip(J8, '1:57:30', '1:57:46', 'FROM THE <span class="hl">DAIS</span>', 'Council member', f'{J} · after a caller\'s comment on water rates', [
        ('1:57:30', '"...So while we\'re being damned on one hand for having reserves, and damned on the other hand for not spending enough money..."'),
        ('1:57:42', '"...<span class="hl">I\'m not sure how we\'re going to make Mr. Miller happy</span> at this point."')], bw=True),
     clip(J8, '1:51:12', '1:51:31', '"SET THE <span class="hl">RECORD STRAIGHT</span>"', 'Council member', f'{J} · after a caller\'s questions on a rezoning', [
        ('1:51:12', '"...and that simply isn\'t the case. And I think that every time the <span class="hl">misinformation</span> goes out during public comment, or during a committee meeting..."'),
        ('1:51:21', '"...we need to make sure that we <span class="hl">set the record straight.</span>"')], bw=True),
     card('<div class="k">The caller\'s questions, that night</div><div class="q s">"What specific future enterprise, developer or infrastructure project is this rezoning preemptively accommodating? '
          'Are there any pending unstated agreements, memorandums, or municipal tax incentives tied to this new BP classification?"</div><div class="by">Charles Miller, by phone, June 8, 2026</div>',
          "The questions that drew that answer: what project is this rezoning for, and are there any agreements or tax incentives tied to it? Questions. Not claims.",
          src='CITY COUNCIL VIDEO, JUNE 8, 2026, 1:48:03 TO 1:48:27 · CAPTIONS CHECKED AGAINST THE RECORDING'),
     clip(J8, '1:28:43', '1:28:59', 'MEANWHILE, <span class="hl">THE APPLICANT</span>', 'Brandon Swain, agent for the applicant · the chair', f'{J} · Item 9, rezoning', [
        ('1:28:43', 'CHAIR: "Mr. Swain."'),
        ('1:28:46', 'SWAIN: "Good evening, mayor, members of the council. Brandon Swain, agent for the applicant..."'),
        ('1:28:50', '"...just wanted to make myself available for any questions before the final vote this evening."'),
        ('1:28:53', '"Thank you."  "<span class="hl">I don\'t see any, Brandon. Thank you.</span>"  "Thank you very much."')]),
     card('<div class="t m">APPLICANT:<br><span class="hl" style="background:#475569">"THANK YOU, BRANDON."</span></div><div class="t m" style="margin-top:30px">RESIDENT:<br><span class="hl">"YOUR TIME\'S UP."</span></div>',
          "The applicant: thank you, Brandon. The resident: your time's up.", tail=1.2),
     clip('City_Council_-_06-22-26', '0:15:22', '0:15:30', 'IT DOESN\'T <span class="hl">HAVE TO BE THIS WAY</span>', 'Council member Aldrich', f'{CC} · June 22, 2026', [
        ('0:15:22', '"Every citizen in our community has a right to make a comment on any item on our agenda."'),
        ('0:15:26.8', '"That\'s why we have <span class="hl">open meeting laws.</span>"')]),
     card('<div class="k">The question</div><div class="t m">RESPECT ISN\'T<br>A <span class="hl">TIME LIMIT.</span></div>'
          '<div class="lbl" style="margin-top:26px">How should Cheyenne\'s government treat the people it works for?</div>',
          "Respect isn't a time limit. How should Cheyenne's government treat the people it works for? Watch the meetings, and decide."),
     card(f'<div class="k">Tell {CFG["contact_name"]}</div><div class="cta">LISTEN<br><span class="hl">TO CHEYENNE.</span></div><div class="ph">{CFG["contact_phone"]}</div><div class="em">{CFG["contact_email"]}</div>',
          f"Tell {CFG['contact_name']}: listen to Cheyenne. {CFG['contact_phone_spoken']}.", tail=1.2),
     dict(kind='end')]
    return dict(id='investigation-thank-you-for-calling', template='investigation', topic='treatment', title='Thank You For Calling',
                post_text=(f'"Mr. Miller, your time\'s up. Thank you for calling." How Cheyenne\'s council treats the people who speak to it, in its own words: '
                           f'questioned mid-comment, "tell ChatGPT", "misinformation" — and "thank you, Brandon" for the applicant. Watch and decide: {CFG["facebook_url"]} #Cheyenne #Wyoming #PublicRecord'),
                review=['Speaker names only as stated on the recording. Two council remarks are labelled "Council member" because the speaker is not named on the audio.'],
                notes='hand-verified', scenes=sc)


# ------------------------------------------------------------------ SICK AND TIRED OF SHOWING UP (Sept. 28 final annexation)
S28 = 'City_Council_-_09-28-26-nwoFTXVqsH8'

def sick_and_tired():
    J = f'{CC} · Sept. 28, 2026'
    sc = [
     clip(S28, '0:09:26', '0:10:16', '"SICK AND TIRED <span class="hl">OF SHOWING UP</span>"', 'Rolling Hills resident', f'{J} · public hearing, final reading', [
        ('0:09:26', '"You asked where all the other people who were opposing this annexation and rezoning were at..."'),
        ('0:09:36', '"I\'m here to inform you this is not the case. Your <span class="hl">dismissive nature and flippant attitude</span> towards the residents of Laramie County... has wore many of us down."'),
        ('0:09:51', '"We are busy working, raising families... and many have totally, completely given up on you."'),
        ('0:10:01', '"Frankly, we are tired. <span class="hl">Sick and tired of showing up,</span> speaking, emailing, and calling only to see it fall on deaf ears."'),
        ('0:10:12', '"It is very obvious your decision was made months ago."')]),
     anim('<div class="k a">An investigation &middot; The Real Windy City</div><div class="t a" style="font-size:132px">SICK AND TIRED<br><span class="hl">OF SHOWING UP</span></div>'
          '<div class="lbl a" style="animation-delay:1.1s;margin-top:26px;font-size:32px">The final vote on annexing land west of Roundtop Road, by Happy Jack Road: the data center site. One night, two rooms in one.</div>',
          "Sick and tired of showing up. September twenty-eighth: the final vote to annex land west of Roundtop Road, by Happy Jack Road. The data center site."),
     anim('<div class="k a">The road to the final vote</div><div class="tl">'
          '<div class="ev a" style="animation-delay:.5s"><div class="d">APR. 13</div><div class="x">First reading</div></div>'
          '<div class="ev a" style="animation-delay:1.3s"><div class="d">APR. 27</div><div class="x">Second reading. Then postponed to September.</div></div>'
          '<div class="ev a" style="animation-delay:2.1s"><div class="d">SEPT. 14</div><div class="x">Second reading, again</div></div>'
          '<div class="ev a" style="animation-delay:2.9s"><div class="d" style="color:#e11d2a">SEPT. 28</div><div class="x">Third and final reading: 53 minutes, speaker after speaker</div></div></div>',
          "First reading in April. Second reading. Postponed to September. Second reading again. Then, September twenty-eighth: the final reading. Fifty-three minutes, speaker after speaker.",
          src='READING LIST: THE REAL WINDY CITY ORDINANCE INDEX AND CITY COUNCIL VIDEO (MAY 11: "WE POSTPONED THE ANNEXATION AND THE ZONING TILL THE 14TH") · CONFIRM WITH THE CITY CLERK', tail=1.2),
     dict(kind='vs', head='SAME PODIUM. <span class="hl">SAME NIGHT.</span>',
          top=dict(media=S28, start=T('0:06:27'), end=T('0:06:53'), label='Tom Glymire (in support)', date='Sept. 28, 2026',
                   segs=[dict(t0=0.0, text='"My name is Tom Glymire... I am in support of the annexation and the proposed project."'),
                         dict(t0=9.0, text='"I would like to first express my <span class="hl">appreciation to this council</span>, this governing body, for its leadership over the last six months..."'),
                         dict(t0=21.0, text='"I think it\'s very admirable."')]),
          bot=dict(media=S28, start=T('0:16:05'), end=T('0:16:31'), label='Resident (opposed)', date='Sept. 28, 2026',
                   segs=[dict(t0=0.0, text='"You keep making the excuse that you\'re listening to everyone..."'),
                         dict(t0=11.0, text='"...your job is to represent, not just listen and <span class="hl">disregard the people who don\'t have dollar signs</span> and prestige associated with them..."'),
                         dict(t0=20.0, text='"Where are these elusive people you say you\'re listening to?"')])),
     clip(S28, '0:16:36', '0:16:52', '"FIRED FOR <span class="hl">SPEAKING UP</span>"', 'Resident (opposed)', f'{J}', [
        ('0:16:36', '"The people who have everything to lose and nothing to gain are sitting in this room, week after week."'),
        ('0:16:45', '"Some of us wonder if we\'ll be <span class="hl">fired for speaking up</span>, myself included..."')]),
     clip(S28, '0:26:00', '0:26:28', 'WHAT IT\'S <span class="hl">LIKE NEXT DOOR</span>', 'Mity Jones, Happy Valley', f'{J}', [
        ('0:26:00', '"My mother-in-law, she just turned 85 yesterday, and she <span class="hl">lives near a data center</span> that interferes with the peace and quiet of her home."'),
        ('0:26:15', '"So now, as she\'s recovering from a heart attack, she is having trouble sleeping because of the noise. They can\'t go outside."')]),
     clip(S28, '0:32:41', '0:33:24', 'THE CALLER, <span class="hl">INTERRUPTED</span>', 'Mayor Patrick Collins, presiding · Charles Miller, by phone', f'{J}', [
        ('0:32:41', 'CHAIR: "Mr. Miller. Hey, I asked you to call the office so we could have a conversation, but you haven\'t done that. Are you planning on calling me?"'),
        ('0:32:48', 'MILLER: "Uh, yeah, I could probably reach out to you via email... Charles Miller, for the record..."'),
        ('0:33:05', 'MILLER: "...you are attempting a final reading of an annexation that includes a city-owned parcel that is electing to annex itself to create contiguity for a private trust..."'),
        ('0:33:18', 'CHAIR: "<span class="hl">Sir, that\'s not true.</span> ...Mr. Miller. That\'s not true."')], bw=True),
     dict(kind='vs', head='TWO COUNCIL MEMBERS. <span class="hl">TWO VIEWS.</span>',
          top=dict(media=S28, start=T('0:37:50'), end=T('0:38:04'), label='Council member Aldrich (yes)', date='Sept. 28, 2026',
                   segs=[dict(t0=0.0, text='"I am going to be a yes vote on this this evening."'),
                         dict(t0=5.0, text='"I have sat, as many of you have, through multiple public service committee meetings... I\'ve sat through multiple city council meetings..."')]),
          bot=dict(media=S28, start=T('0:44:40'), end=T('0:45:06'), label='Council member Wolf (no)', date='Sept. 28, 2026',
                   segs=[dict(t0=0.0, text='"...processes that we need when we interact with data centers? <span class="hl">We haven\'t spent a moment on it.</span>"'),
                         dict(t0=6.0, text='"I\'ve been on the council now only... since November, but that has never happened, and doesn\'t seem to be planned."'),
                         dict(t0=14.0, text='"<span class="hl">Every one of these decisions is made ad hoc.</span> Somebody comes in front of us, they want to be annexed, they want to be rezoned, we do it."')])),
     clip(S28, '0:42:20', '0:42:36', '"BILLION-DOLLAR <span class="hl">DECISIONS</span>"', 'Council member Wolf', f'{J}', [
        ('0:42:21', '"We should never make decisions based on the personalities of the people who come before us, who represent the developers."'),
        ('0:42:27', '"We\'re making <span class="hl">billion-dollar decisions</span> that will have long-term impacts..."')]),
     clip(S28, '0:59:17', '0:59:26', 'THE <span class="hl">RESULT</span>', 'The clerk', f'{J}', [
        ('0:59:17', '"This ordinance is <span class="hl">approved on third and final reading</span>, with Mr. Wolf and Mr. Moody voting no."')], bw=True),
     card('<div class="k">The question</div><div class="t m">THE ROOM WAS FULL.<br>THE DEVELOPER SAID THANK YOU.<br><span class="hl">WHO WAS THE COUNCIL<br>LISTENING TO?</span></div>',
          "The room was full. The developer said thank you. So who was the council listening to?", tail=1.4),
     card(f'<div class="k">Show up anyway</div><div class="cta">THEY COUNT<br>WHO\'S IN<br><span class="hl">THE ROOM.</span></div><div class="em">{CFG["next_meeting"]} &middot; {CFG["next_meeting_place"]}</div>',
          f"They notice who's in the room. Show up anyway. {CFG['next_meeting_spoken']}", tail=1.2),
     dict(kind='end')]
    return dict(id='investigation-sick-and-tired', template='investigation', topic='contrast', title='Sick and Tired of Showing Up',
                post_text=('"Frankly, we are tired. Sick and tired of showing up." Sept. 28: the developer thanked the council for its leadership; residents said they were not being heard; '
                           'a council member warned "every one of these decisions is made ad hoc." The Roundtop/Happy Jack annexation passed on final reading, two no votes. '
                           f'Watch the record: {CFG["facebook_url"]} #Cheyenne #Wyoming #DataCenters'),
                review=['City_Council_-_09-28-26: speaker names only as stated on the recording (Glymire and Jones self-identified; Aldrich and Wolf recognized by the chair).'],
                notes='hand-verified', scenes=sc)

# ------------------------------------------------------------------ TWO ROOMS (empty vs full)
def two_rooms():
    col = lambda k, head, rows, res, c: (f'<div class="a" style="flex:1;border-top:6px solid {c};padding-top:18px;animation-delay:{k}s">'
                                         f'<div style="font:400 44px Anton;color:{c}">{head}</div>' +
                                         ''.join(f'<div style="font:600 25px Inter;color:#cbd5e1;margin-top:14px;line-height:1.3">{r}</div>' for r in rows) +
                                         f'<div style="font:400 52px Anton;margin-top:24px">{res}</div></div>')
    sc = [
     anim('<div class="k a">Two rooms &middot; Cheyenne City Council, 2026</div><div class="t s a" style="margin-bottom:30px">EMPTY ROOM VS. FULL ROOM</div>'
          '<div style="display:flex;gap:40px">'
          + col(.5, 'JUNE 8', ['Solid waste fee increase,<br>final reading', 'Public: no one', 'Council: no comment heard', 'Called to result: <b>1:07</b>'], 'APPROVED', '#64748b')
          + col(1.6, 'SEPT. 28', ['Roundtop data-center<br>annexation, final reading', 'Public: speaker after speaker', 'Council: debate, two no votes', 'Called to result: <b>53:36</b>'], 'APPROVED', '#e11d2a')
          + '</div>',
          "Two rooms. June eighth: a fee increase on final reading. No one from the public, no council comment, sixty-seven seconds. Approved. "
          "September twenty-eighth: the data center annexation on final reading. Speaker after speaker, debate, two no votes, fifty-three minutes. Approved.",
          src='CITY COUNCIL VIDEO, JUNE 8 (ITEM 8) AND SEPT. 28 (ITEM 6), 2026 · TIME FROM ITEM CALLED TO RESULT ANNOUNCED', tail=1.6),
     dict(kind='vs', head='THE EMPTY ROOM <span class="hl">VS.</span> THE FULL ROOM',
          top=dict(media=J8, start=T('1:27:19'), end=T('1:27:26'), label='June 8 · the chair', date='Solid waste fees, final reading', bw=True,
                   segs=[dict(t0=0.0, text='"We\'ll go out to the audience, see if anybody\'s here to speak to our solid waste fee schedule. All right. <span class="hl">Hearing none.</span>"')]),
          bot=dict(media=S28, start=T('0:10:01'), end=T('0:10:16'), label='Sept. 28 · a resident', date='Roundtop annexation, final reading',
                   segs=[dict(t0=0.0, text='"Frankly, we are tired. <span class="hl">Sick and tired of showing up,</span> speaking, emailing, and calling only to see it fall on deaf ears."'),
                         dict(t0=11.0, text='"It is very obvious your decision was made months ago."')])),
     card('<div class="t m">EMPTY ROOM:<br><span class="hl" style="background:#475569">APPROVED.</span></div><div class="t m" style="margin-top:30px">FULL ROOM:<br><span class="hl">APPROVED.</span></div>',
          "Empty room: approved. Full room: approved.", tail=1.4),
     card('<div class="k">But not always</div><div class="q s">March 9: a resident asked the council to repeal the stormwater fee. The council adopted a substitute that <span class="hl">repeals the fee</span>, and passed it on second reading.</div>'
          '<div class="lbl" style="margin-top:24px">Showing up is not wasted. It is the record.</div>',
          "But not always. On March ninth, a resident asked the council to repeal the stormwater fee. The council adopted a version that repeals it, and passed it on second reading. Showing up is not wasted. It is the record.",
          src='CITY COUNCIL VIDEO, MARCH 9, 2026, ITEM 12: SUBSTITUTE "WOULD REPEAL THE STORM RUNOFF FEE" ADOPTED; "APPROVED ON SECOND READING AS AMENDED" · THIRD READING NOT IN THIS ARCHIVE'),
     card('<div class="k">The question</div><div class="t m">IF THE ANSWER<br>IS THE SAME EITHER WAY,<br><span class="hl">WHAT IS THE<br>HEARING FOR?</span></div>',
          "If the answer is the same either way, what is the hearing for?", tail=1.2),
     card(f'<div class="k">Fill the room</div><div class="cta">{CFG["next_meeting"].replace(" · ", "<br><span class=hl>")}</span></div><div class="em">{CFG["next_meeting_place"]}</div><div class="ph">{CFG["contact_phone"]}</div>',
          f"Fill the room. {CFG['next_meeting_spoken']}", tail=1.2),
     dict(kind='end')]
    return dict(id='investigation-two-rooms', template='investigation', topic='contrast', title='Two Rooms',
                post_text=('Empty room: a fee increase approved in 67 seconds, no one from the public, no council comment. Full room: the data-center annexation, 53 minutes, speaker after speaker. Approved. '
                           f'If the answer is the same either way, what is the hearing for? {CFG["facebook_url"]} #Cheyenne #Wyoming'),
                review=['June 8 item 8 and Sept. 28 item 6; March 9 item 12 result as announced.'], notes='hand-verified', scenes=sc)


# ------------------------------------------------------------------ ONE PERSON (the Nov. 27, 2026 Mayor's Minute, claim by claim)
N23 = 'City_Council_-_11-23-26-i9PUQ0MmFC0'; N09 = 'City_Council_-_11-09-26-LspPbRmg9xg'; F421 = 'Finance_Committee_-_04-21-26'
MINUTE_SRC = "THE MAYOR'S MINUTE FROM MAYOR PATRICK COLLINS, NOV. 27, 2026 · CHEYENNECITY.ORG"
EST_SRC = ('THE REAL WINDY CITY ESTIMATE FROM CITY VIDEO CAPTIONS, 20 CITY COUNCIL MEETINGS, JAN.-NOV. 2026: TIMES CALLED ON BY THE CHAIR OR SELF-IDENTIFIED; '
           'SPEAKING TIME FROM CAPTION TURNS. NOT OFFICIAL TIMES.')

def _miller_rows():
    import os
    f = os.path.join(os.path.dirname(__file__), '..', 'data', 'miller_time.json')
    return json.load(open(f))

def _bars(rows, key, fmt, hi, unit):
    mx = max(r[key] for r in rows) or 1; out = ''
    for i, r in enumerate(rows):
        h = max(4, 520 * r[key] / mx); c = '#e11d2a' if r[key] >= hi else '#fbbf24'
        out += (f'<div style="display:flex;flex-direction:column;align-items:center;justify-content:flex-end;width:40px">'
                f'<div class="a" style="font:400 22px Anton;color:{c};animation-delay:{.5 + .09 * i + .4:.2f}s">{fmt(r[key])}</div>'
                f'<div style="width:30px;height:{h:.0f}px;background:{c};transform-origin:bottom;animation:grow .5s ease both;animation-delay:{.5 + .09 * i:.2f}s"></div>'
                f'<div style="font:700 15px Inter;color:#94a3b8;margin-top:8px">{int(r["date"][5:7])}/{int(r["date"][8:])}</div></div>')
    return f'<div style="display:flex;align-items:flex-end;gap:7px;height:620px;margin-top:20px">{out}</div><div class="lbl" style="font-size:20px;margin-top:6px">{unit}</div>'

def one_person():
    R = _miller_rows(); R = [r for r in R if r['date'] >= '2026-01-01']
    tot_min = sum(r['min'] for r in R); tot_n = sum(r['spoke'] for r in R); tot_meet = sum(r['meeting_min'] for r in R)
    share = round(100 * tot_min / tot_meet); avg = round(60 * tot_min / max(1, tot_n))
    peak = max(R, key=lambda r: r['times']); peakm = max(R, key=lambda r: r['min'])
    med = sorted(r['min'] for r in R)[len(R) // 2]
    under10 = sum(1 for r in R if r['times'] < 10); hi16 = sum(1 for r in R if r['times'] >= 16)
    nice_d = lambda d: f'{["January","February","March","April","May","June","July","August","September","October","November","December"][int(d[5:7]) - 1]} {int(d[8:])}'
    claim = lambda n, q, vo: card(f'<div class="k">Claim {n} &middot; the Mayor\'s Minute</div><div class="q s">{q}</div>', vo, src=MINUTE_SRC, tail=0.9)
    CCx = 'Cheyenne City Council'
    sc = [
     card('<div class="k">The Mayor\'s Minute &middot; Nov. 27, 2026</div><div class="t m" style="font-size:84px">"IT\'S FRUSTRATING<br>THAT <span class="hl">ONE PERSON</span><br>COULD RUIN IT<br>FOR A WHOLE<br>COMMUNITY."</div>'
          '<div class="by" style="margin-top:22px">Mayor Patrick Collins, on remote public comment</div>',
          "It's frustrating that one person could ruin it for a whole community. Mayor Patrick Collins, November twenty-seventh.", src=MINUTE_SRC, tail=1.2),
     anim('<div class="k a">The Real Windy City &middot; checked against the meeting video</div><div class="t a" style="font-size:180px">ONE<br><span class="hl">PERSON</span></div>'
          '<div class="lbl a" style="animation-delay:1.1s;margin-top:24px;font-size:32px">The mayor wrote about one remote commenter. Here is the column, claim by claim, against the city\'s own video: the numbers, the words, and the mayor\'s side too.</div>',
          "The mayor wrote about one remote commenter. Here is the column, claim by claim, against the city's own video, including the mayor's side.", tail=1.2),
     card('<div class="k">April 2026 &middot; when the city turned off livestream comments</div><div class="q s">"If someone wants to talk to the governing body, <span class="hl">they can raise their hand.</span>"</div>'
          '<div class="by" style="margin-top:20px">Mayor Patrick Collins, to Cowboy State Daily</div><div class="lbl" style="margin-top:16px">"We take every person\'s comments." Public comment, he said, is open in person and on Zoom.</div>',
          "In April, when the city turned off livestream comments, the mayor said: if someone wants to talk to the governing body, they can raise their hand. We take every person's comments.",
          src='COWBOY STATE DAILY, APRIL 22, 2026, "SOME CALL FOUL AFTER COMMENTS TURNED OFF FOR CHEYENNE CITY COUNCIL LIVESTREAMS"', tail=1.0),
     claim(1, '"...when one person testifies <span class="hl">20 times a meeting</span> &ndash; and that is not unusual..."', 'Claim one. One person testifies twenty times a meeting, and that is not unusual.'),
     anim(f'<div class="k a">The record: times the remote commenter spoke, per council meeting</div>{_bars(R, "times", str, 16, "Red = 16 or more")}',
          f'The record. Twenty times, once: {nice_d(peak["date"])}, a meeting that ran {peak["meeting_min"] // 60} hours. Sixteen or more on {hi16 - 1} other nights. Fewer than ten at {under10} of {len(R)} meetings.',
          src=EST_SRC, tail=1.4),
     card(f'<div class="k">Claim 1 &middot; what the record shows</div><div class="t m"><span class="hl">20</span> ONCE.<br>16&ndash;17 ON {hi16 - 1} NIGHTS.<br>UNDER 10 AT {under10} OF {len(R)}.</div>'
          '<div class="lbl" style="margin-top:22px">Close at the peak. Not typical.</div>', 'Close at the peak. Not typical.', src=EST_SRC),
     claim(2, '"...it <span class="hl">adds an hour</span> to our meetings."', 'Claim two. It adds an hour to our meetings.'),
     anim(f'<div class="k a">The record: minutes of remote comment, per council meeting</div>{_bars(R, "min", lambda v: str(int(round(v))), 25, "Minutes. Red = 25 or more")}',
          f'The record. The most in one night: about {int(round(peakm["min"]))} minutes, {nice_d(peakm["date"])}. The middle of the year: about {int(round(med))} minutes. Each comment averaged about {avg} seconds.',
          src=EST_SRC, tail=1.4),
     anim(f'<div class="row a"><div class="num">{int(round(peakm["min"]))}</div><div class="lbl">minutes at the most,<br>in a single night</div></div>'
          f'<div class="row a" style="animation-delay:1s"><div class="num">{avg}s</div><div class="lbl">average comment.<br>The limit is 180</div></div>'
          f'<div class="row a" style="animation-delay:2s"><div class="num rd">{share}%</div><div class="lbl">of all council meeting time<br>this year</div></div>',
          f'At most about {int(round(peakm["min"]))} minutes in a night. An average comment of {avg} seconds, against a limit of one hundred eighty. About {share} percent of council meeting time this year.',
          src=EST_SRC, tail=1.2),
     claim(3, '"...one individual who uses the Zoom testimony option to comment <span class="hl">frivolously</span> on every item." And: "his participation is <span class="hl">within our current rules</span>."',
           'Claim three. He comments frivolously on every item. The same column says his participation is within the current rules.'),
     clip(N23, '2:10:04', '2:10:24', 'ITEM 15: <span class="hl">$74,695.86</span>', 'Charles Miller, by Zoom', f'{CCx} · Nov. 23, 2026', [
        ('2:10:08', '"Charles Miller, for the record, on item 15, discharging <span class="hl">$74,695.86</span> in uncollectible accounts. Under Wyoming statute 16-4-502, per the city treasurer\'s breakdown..."'),
        ('2:10:18', '"...more than half of this write-off, $40,886.50, is unpaid 2020 to 2022 parking..."')]),
     clip(N23, '2:31:33', '2:31:58', 'ITEM 17: <span class="hl">PAGES 2 TO 9</span>', 'Charles Miller, by Zoom', f'{CCx} · Nov. 23, 2026', [
        ('2:31:36', '"Speaking directly to <span class="hl">pages 2 through 9 of item 17</span>... Cheyenne needs housing. So nobody objects to residential density in concept."'),
        ('2:31:50', '"We object to signing an irrevocable 67-lot final plat... on an expedited shortcut when your own staff report prints five unresolved legal..."')]),
     clip(N23, '2:42:34', '2:42:55', 'ITEM 23A: <span class="hl">CONTRACT 8036</span>', 'Charles Miller, by Zoom', f'{CCx} · Nov. 23, 2026', [
        ('2:42:37', '"Speaking directly to item 23A, contract modification number three to <span class="hl">contract 8036</span> with Lotus Engineering."'),
        ('2:42:49', '"All they have to do is read the two pages of item 23A. Look at the numbers on page two."')]),
     card('<div class="k">Claim 3 &middot; what the record shows</div><div class="t m">ITEM NUMBERS.<br>PAGE NUMBERS.<br>DOLLAR AMOUNTS.</div><div class="t m" style="margin-top:22px"><span class="hl">FRIVOLOUS?</span><br>JUDGE FOR YOURSELF.</div>',
          'Item numbers. Page numbers. Dollar amounts. Frivolous? Judge for yourself.'),
     card('<div class="k">What remote commenters have been called</div><div class="t m">"THEY CAN<br>RAISE THEIR HAND."</div><div class="t m" style="margin-top:22px">THEN:</div>', 'They can raise their hand, the mayor said. Then:', tail=0.4),
     clip(F421, '1:29:52', '1:30:20', '"<span class="hl">REAL OR A BOT</span>"', 'A Finance Committee member', 'Finance Committee · April 21, 2026', [
        ('1:29:52', '"I think frankly Mr. Miller is <span class="hl">abusing his privileges on Zoom.</span>"'),
        ('1:30:01', '"I don\'t even know whether Mr. Miller is <span class="hl">real or a bot.</span>"'),
        ('1:30:08', '"...if Mr. Miller wants to speak to us... he ought to come to our meetings and appear in person. This is not a radio talk show. This is not a group therapy session."')], bw=True),
     clip(F421, '1:30:37', '1:30:57', '"A CHATGPT <span class="hl">ROBOT</span>"', 'A Finance Committee member', 'Finance Committee · April 21, 2026', [
        ('1:30:37', '"...I may ask the mayor at the full council meeting to instruct that Mr. Miller, if he wants to make comments to us, that he appear in person in council chambers..."'),
        ('1:30:47', '"...so that we can actually verify that he\'s <span class="hl">not just a ChatGPT robot.</span>"')], bw=True),
     clip('City_Council_-_04-27-26', '3:11:29', '3:11:37.5', 'SIX DAYS LATER: <span class="hl">THE CHAIR</span>', 'Mayor Patrick Collins, presiding', f'{CCx} · April 27, 2026', [
        ('3:11:29', '"My whole council is saying point of order. Mr. Miller, you\'re not on the postponement."'),
        ('3:11:32', '"You need to tell <span class="hl">ChatGPT</span> you got to get focused on what we\'re talking about here."')], bw=True),
     clip('City_Council_-_05-11-26', '2:31:31', '2:31:46', 'MAY 11: <span class="hl">FROM THE DAIS</span>', 'A council member, under other business', f'{CCx} · May 11, 2026', [
        ('2:31:32', '"Just a reminder... unlike the previous speaker under the public other business, <span class="hl">I don\'t have the ChatGPT script</span> to read..."')], bw=True),
     claim(4, '"I have tried to get the individual to speak with me about my concerns, but <span class="hl">he won\'t meet</span>."', "Claim four. I have tried to get the individual to speak with me, but he won't meet."),
     clip(S28, '0:32:41', '0:32:53', 'THE MAYOR\'S SIDE, <span class="hl">ON THE RECORD</span>', 'Mayor Patrick Collins, presiding · Charles Miller', f'{CCx} · Sept. 28, 2026', [
        ('0:32:41', 'CHAIR: "Mr. Miller. Hey, I asked you to call the office so we could have a conversation, but you haven\'t done that. <span class="hl">Are you planning on calling me?</span>"'),
        ('0:32:48', 'MILLER: "Uh, yeah, I could probably reach out to you... probably via email."')]),
     clip(S28, '4:41:52', '4:42:12', '"<span class="hl">I WILL CALL YOU</span>"', 'Mayor Patrick Collins, presiding · Charles Miller', f'{CCx} · Sept. 28, 2026', [
        ('4:41:52', 'CHAIR: "Anybody else in the audience?" ... "Mr. Miller, you can go ahead."'),
        ('4:42:00', 'CHAIR: "Mr. Miller, you\'re going to call me, right?" MILLER: "You got it."'),
        ('4:42:07', 'CHAIR: "Mr. Miller, are you going to call me?" MILLER: "<span class="hl">I will call you.</span>"')]),
     clip(N09, '2:39:50', '2:40:18', 'NOV. 9: <span class="hl">"YOU PROMISE?"</span>', 'Mayor Patrick Collins, presiding · Charles Miller', f'{CCx} · Nov. 9, 2026', [
        ('2:39:52', 'CHAIR: "You were going to call me. You said you would, and for now a couple months I\'ve been asking. You haven\'t done that."'),
        ('2:40:01', 'MILLER: "If we could maybe communicate via email, that would probably be..."'),
        ('2:40:08', 'CHAIR: "You have my email address, but I don\'t have yours, sir." MILLER: "I could get you my email." CHAIR: "<span class="hl">You promise?</span>"')]),
     clip(N23, '1:01:24', '1:01:45', 'NOV. 23: <span class="hl">DURING HIS TIME</span>', 'Mayor Patrick Collins, presiding · Charles Miller', f'{CCx} · Nov. 23, 2026', [
        ('1:01:26', 'CHAIR: "Mr. Miller, haven\'t you already spoke? Have you already spoken on this one?" MILLER: "No, no, I definitely have not."'),
        ('1:01:32', 'CHAIR: "Mr. Miller, you were going to call me or email me. <span class="hl">You made me a promise</span> you were going to do it and you still haven\'t done it, sir."')]),
     clip(N23, '1:02:13', '1:02:40', '"WOULD IT BE POSSIBLE FOR ME <span class="hl">TO FINISH</span>?"', 'Mayor Patrick Collins, presiding · Charles Miller', f'{CCx} · Nov. 23, 2026', [
        ('1:02:14', 'CHAIR: "Mr. Miller, we\'ve been talking about you calling me or emailing me so we can have a discussion, and for some reason <span class="hl">you just won\'t make that happen.</span>"'),
        ('1:02:29', 'MILLER: "Mr. Mayor, would it be possible for me to <span class="hl">finish my comment</span>... I would appreciate to be able to finish my comment. Thank you."')]),
     card('<div class="k">Claim 4 &middot; what the record shows</div><div class="q s">The mayor asked, on the record, at least five times. Mr. Miller said he would call or email. <span class="hl">Both are true.</span></div>'
          '<div class="t m" style="margin-top:26px">IF THE ISSUE IS PUBLIC COMMENT,<br><span class="hl">WHY SETTLE IT OFF THE RECORD?</span></div>',
          'The mayor asked, on the record, at least five times. Mr. Miller said he would call or email. Both are true. But if the issue is public comment, why settle it off the record?',
          src='CITY COUNCIL VIDEO: SEPT. 28 (0:32:41, 4:42:00), NOV. 9 (2:39:52, 3:17:57), NOV. 23 (1:01:32, 1:02:14), 2026', tail=1.2),
     claim(5, '"We have had folks who have waited to testify on issues important to them <span class="hl">leave out of exasperation</span> before their opportunity to speak."', 'Claim five. Folks waiting to testify have left out of exasperation before their opportunity to speak.'),
     card('<div class="k">Claim 5 &middot; what the record shows</div><div class="t m">ON EACH ITEM,<br>THE ROOM SPEAKS FIRST.<br><span class="hl">ZOOM COMES AFTER.</span></div>'
          '<div class="lbl" style="margin-top:22px">"Anybody else in the audience?" ... "Mr. Miller, you can go ahead." Remote comments do add time before items further down the agenda. The order of the agenda, and when hearings are held, is set by the city.</div>',
          'On each item, the room speaks first. Zoom comes after. Remote comments do add time before items further down the agenda. But the order of the agenda, and when hearings are held, is set by the city.',
          src='CITY COUNCIL VIDEO, E.G. SEPT. 28, 2026, 4:41:52 · ORDER OF COMMENT AS HEARD IN THE MEETINGS REVIEWED'),
     claim(6, '"I am concerned this incessant speaking will cause the Governing Body to <span class="hl">change our rules</span> to limit remote testimony or eliminate it."', 'Claim six. This incessant speaking will cause the governing body to change the rules, to limit remote testimony or eliminate it.'),
     card('<div class="k">Claim 6 &middot; what the record shows</div><div class="t m">ONE PERSON<br>CAN\'T CHANGE<br>THE RULES.</div><div class="t m" style="margin-top:22px"><span class="hl">ONLY A VOTE</span><br>OF THE GOVERNING BODY CAN.</div>',
          "One person can't change the rules. Only a vote of the governing body can."),
     card('<div class="k">The question</div><div class="t m">IF REMOTE COMMENT ENDS,<br><span class="hl">WHO VOTED<br>TO END IT?</span></div>', 'If remote comment ends, who voted to end it?', tail=1.4),
     card(f'<div class="k">Remote comment is on the line</div><div class="cta">{CFG["next_meeting"].replace(" · ", "<br><span class=hl>")}</span></div><div class="em">In the room or on Zoom. {CFG["next_meeting_place"]}</div>',
          f"Remote comment is on the line. Be heard, in the room or on Zoom. {CFG['next_meeting_spoken']}", tail=1.2),
     dict(kind='end')]
    return dict(id='investigation-one-person', template='investigation', topic='public_comment', title='One Person',
                post_text=('The Mayor\'s Minute (Nov. 27) says one remote commenter testifies "20 times a meeting," "adds an hour," and comments "frivolously." '
                           f'We checked it against the city\'s own video, claim by claim: 20 once, under 10 at most meetings; about {int(round(peakm["min"]))} minutes at the most in a night, about {share}% of council time this year; '
                           'item numbers, page numbers, dollar amounts. Plus the mayor\'s side on the record: "Are you going to call me?" If remote comment ends, who voted to end it? '
                           f'{CFG["facebook_url"]} #Cheyenne #Wyoming #OpenMeetings'),
                review=['Counts and minutes are caption-based estimates (data/miller_time.json); April 21 speaker not named because the recording does not name them; May 11 speaker likewise.'],
                notes='hand-verified', scenes=sc)

# ------------------------------------------------------------------ EVERY BODY (remote comment time across all 2026 public meetings)
def every_body():
    import os, collections
    R = json.load(open(os.path.join(os.path.dirname(__file__), '..', 'data', 'miller_time_all.json')))
    B = collections.OrderedDict()
    for name in ['City Council', 'Public Services Committee', 'Finance Committee', 'Planning Commission', 'Work Session', 'Historic Preservation Board', 'Board of Adjustment']:
        rs = [r for r in R if r['body'] == name]
        if rs: B[name] = dict(n=len(rs), att=sum(1 for r in rs if r['times'] > 0), mins=sum(r['min'] for r in rs), tot=sum(r['meeting_min'] for r in rs))
    allm = sum(r['min'] for r in R); allt = sum(r['meeting_min'] for r in R); alln = len(R); att = sum(1 for r in R if r['times'] > 0)
    pct = 100 * allm / allt
    rows = ''
    for i, (k, b) in enumerate(B.items()):
        sh = 100 * b['mins'] / max(1, b['tot'])
        rows += (f'<div class="a" style="animation-delay:{.5 + .35 * i:.2f}s;margin:0 0 16px"><div style="display:flex;justify-content:space-between;align-items:baseline">'
                 f'<div style="font:800 25px Inter">{html.escape(k)} <span style="color:#94a3b8;font-weight:600">&middot; {b["att"]} of {b["n"]} meetings</span></div>'
                 f'<div style="font:400 40px Anton;color:#fbbf24">{sh:.1f}%</div></div>'
                 f'<div class="gt" style="height:12px;margin-top:4px"><div class="gb" style="width:{max(1, sh * 10):.1f}%;animation-delay:{.65 + .35 * i:.2f}s"></div></div></div>')
    EST = EST_SRC.replace('20 CITY COUNCIL MEETINGS', f'{alln} PUBLIC MEETINGS')
    sc = [
     card('<div class="k">The Mayor\'s Minute &middot; Nov. 27, 2026</div><div class="t m">"...ADDS AN HOUR<br>TO OUR MEETINGS."</div>', 'Adds an hour to our meetings, the mayor wrote. So we checked every public meeting of the year.', src=MINUTE_SRC, tail=0.8),
     anim(f'<div class="k a">Every body, every 2026 meeting on video</div><div class="t s a" style="margin-bottom:26px">SHARE OF MEETING TIME:<br>THE REMOTE COMMENTER</div>{rows}'
          f'<div class="lbl a" style="animation-delay:{.5 + .35 * len(B) + .4:.1f}s;margin-top:10px;font-size:22px">Bar scale: full width = 10% of meeting time</div>',
          f'City Council: {100 * B["City Council"]["mins"] / B["City Council"]["tot"]:.0f} percent. Public Services: {100 * B["Public Services Committee"]["mins"] / B["Public Services Committee"]["tot"]:.0f} percent. Finance: {100 * B["Finance Committee"]["mins"] / B["Finance Committee"]["tot"]:.0f} percent. Planning: about one percent. Every other board: zero.',
          src=EST, tail=1.4),
     anim(f'<div class="row a"><div class="num">{alln}</div><div class="lbl">public meetings on video,<br>January to November</div></div>'
          f'<div class="row a" style="animation-delay:1s"><div class="num">{att}</div><div class="lbl">where he spoke at all</div></div>'
          f'<div class="row a" style="animation-delay:2s"><div class="num rd">{pct:.0f}%</div><div class="lbl">of all the meeting time</div></div>',
          f'{alln} public meetings this year. He spoke at {att} of them. About {pct:.0f} percent of all the meeting time.', src=EST, tail=1.2),
     card(f'<div class="k">The question</div><div class="t m">{pct:.0f}% OF THE CLOCK.<br><span class="hl">WHO HAS<br>THE OTHER {100 - pct:.0f}%?</span></div>',
          f'{pct:.0f} percent of the clock. Who has the other {100 - pct:.0f}?', tail=1.2),
     card(f'<div class="k">Remote comment is on the line</div><div class="cta">{CFG["next_meeting"].replace(" · ", "<br><span class=hl>")}</span></div><div class="em">In the room or on Zoom. {CFG["next_meeting_place"]}</div>',
          f"Be heard, in the room or on Zoom. {CFG['next_meeting_spoken']}", tail=1.2),
     dict(kind='end')]
    return dict(id='investigation-every-body', template='investigation', topic='public_comment', title='Every Body, Every Meeting',
                post_text=(f'"Adds an hour to our meetings." We checked all {alln} public meetings on video this year, every body: the remote commenter spoke at {att} of them, '
                           f'about {pct:.0f}% of total meeting time. Who has the other {100 - pct:.0f}%? {CFG["facebook_url"]} #Cheyenne #Wyoming #OpenMeetings'),
                review=['Caption-based estimates (data/miller_time_all.json); committee counts may miss comments where the speaker was not named.'], notes='estimate', scenes=sc)

# ------------------------------------------------------------------ ON THE TABLE: DECEMBER (preview from the city's Council Corner)
def on_the_table():
    J8x = 'City_Council_-_06-08-26'; M9 = 'City_Council_-_03-09-26'
    src = 'THE COUNCIL CORNER, NOVEMBER 2026 · CHEYENNECITY.ORG · CHECK THE POSTED AGENDA FOR ITEM NUMBERS AND DATES'
    chip = lambda t, c='#e11d2a': f'<span style="font:800 18px Inter;background:{c};padding:3px 10px;margin-right:12px;letter-spacing:.04em">{t}</span>'
    items = [('FINAL VOTE', 'Construction-site rules with data center requirements'), ('FINAL VOTE', 'Police terms of employment, from January 2027'),
             ('$10 MILLION', 'General Fund reserves to the stormwater account'), ('HEARING', 'Annexing 15.94 acres near U.S. 30 and Christensen Road'),
             ('HEARING', 'Ridge Urban Renewal Plan'), ('PURCHASE', 'Axon hardware and software for the police'),
             ('RESOLUTION', 'The 1960s airport terminal'), ('CONTRACTS', 'Transit services, Dry Creek, employee benefits, trucks')]
    led = ''.join(f'<div class="a" style="animation-delay:{.5 + .3 * i:.2f}s;margin:0 0 18px;font:700 27px Inter;display:flex;align-items:center">{chip(a, "#e11d2a" if a in ("FINAL VOTE", "$10 MILLION") else "#475569")}{html.escape(b)}</div>' for i, (a, b) in enumerate(items))
    sc = [
     anim('<div class="k a">Cheyenne City Council &middot; December 2026</div><div class="t a" style="font-size:150px">ON THE<br><span class="hl">TABLE</span></div>'
          '<div class="lbl a" style="animation-delay:1s;margin-top:24px;font-size:32px">What the city says is coming up in December, and what happened the last time.</div>',
          'On the table. What the city says is coming up in December, and what happened the last time.', tail=1.0),
     anim(f'<div class="k a">The December list, from the city</div>{led}', 'Final votes on data center standards and police terms. Ten million dollars from reserves to stormwater. An annexation hearing. An urban renewal plan. Police technology. And more.', src=src, tail=1.4),
     card(f'<div class="k">1 &middot; Final vote</div><div class="t m">DATA CENTER<br><span class="hl">STANDARDS</span></div><div class="lbl" style="margin-top:22px">Construction-site rules in the development code, now carrying data center requirements. Approved on second reading, as amended, Nov. 23.</div>',
          'One: the final vote on construction-site rules that now carry data center requirements. On November ninth, the council split on whether it had enough time.', src=src),
     clip('City_Council_-_11-09-26-LspPbRmg9xg', '2:52:43', '2:53:28', 'NOV. 9: <span class="hl">"ENOUGH TIME?"</span>', 'Council members, on a motion to postpone', f'{CC} · Nov. 9, 2026', [
        ('2:52:44', '"I just want to say I would <span class="hl">respectfully disagree</span> with my colleague from W1."'),
        ('2:52:51', '"This information was introduced two weeks ago... It\'s not like we have been all of a sudden piled information on us at the last minute."'),
        ('2:53:19', '"Mr. Wolf." WOLF: "We just got <span class="hl">[the] memo today.</span>"')]),
     card(f'<div class="k">2 &middot; Final vote</div><div class="t m">POLICE TERMS<br>OF <span class="hl">EMPLOYMENT</span></div><div class="lbl" style="margin-top:22px">The terms and conditions for sworn officers, starting January 2027.</div>',
          'Two: police terms of employment. The last annual terms, in June, took forty-five seconds on second reading.', src=src),
     clip(J8x, '2:01:32.8', '2:02:19', 'LAST TIME: <span class="hl">45 SECONDS</span>', 'Cheyenne City Council', 'June 8, 2026 · Item 13, second reading', [
        ('2:01:33', '"Number 13, ordinance, second reading, defining the terms and conditions of employment for sworn officers of the Cheyenne Police Department..."'),
        ('2:01:44', '"...this one includes a <span class="hl">3% market adjustment</span>, a new corporal rank, and some updated specialty pay."'),
        ('2:01:49', '"We\'ll go out to the audience if there\'s anybody wants to speak... <span class="hl">Hearing none.</span>"'),
        ('2:02:08', '"Comments from members of the governing body on the hearing? None. All those in favor..." "The ordinance is <span class="hl">approved</span>."')], timer={'from': 0, 'label': 'SINCE THE ITEM WAS CALLED'}),
     card(f'<div class="k">3 &middot; Resolution</div><div class="t m"><span class="hl">$10 MILLION</span><br>FROM RESERVES<br>TO STORMWATER</div><div class="lbl" style="margin-top:22px">A transfer from General Fund reserves to the stormwater runoff account.</div>',
          'Three: ten million dollars from general fund reserves to the stormwater account. In March, the council voted to repeal the stormwater fee on second reading.', src=src),
     clip(M9, '5:35:46', '5:36:24', 'MARCH 9: <span class="hl">THE FEE</span>', 'Cheyenne City Council', 'March 9, 2026 · Item 12, second reading', [
        ('5:35:46', 'CHAIR: "...a substitute before us that would... <span class="hl">repeal the storm runoff fee.</span> Are you guys ready for a vote?"'),
        ('5:36:02', '"...the substitute is adopted, and we\'re back on the main motion."'),
        ('5:36:18', '"The ordinance is <span class="hl">approved on second reading as amended</span>..."')]),
     card('<div class="k">Questions to bring</div><div class="q s" style="font-size:38px;line-height:1.35">1. Data centers: which noise and water limits are in the final text?<br>2. Police terms: what do they cost in 2027?<br>3. $10 million: what is left in reserves, and what pays for stormwater after?<br>4. Axon: how much, and what data does it collect?</div>',
          'Questions to bring. Which data center limits are in the final text? What do the police terms cost? What is left in reserves after ten million, and what pays for stormwater after that? And the Axon purchase: how much, and what data does it collect?', tail=1.4),
     card(f'<div class="k">Be there</div><div class="cta">{CFG["next_meeting"].replace(" · ", "<br><span class=hl>")}</span></div><div class="em">In the room or on Zoom. {CFG["next_meeting_place"]}</div>',
          f"Be there, in the room or on Zoom. {CFG['next_meeting_spoken']}", tail=1.2),
     dict(kind='end')]
    return dict(id='preview-on-the-table-december', template='preview', topic='preview', title='On the Table: December',
                post_text=('On the table in December, per the city: final votes on data center standards and police terms, $10M from reserves to stormwater, an annexation hearing, the Ridge Urban Renewal Plan, an Axon purchase. '
                           f'Last time police terms came up: 45 seconds. Bring questions. {CFG["facebook_url"]} #Cheyenne #Wyoming'),
                review=['Items from the Council Corner, Nov. 2026; check the posted Dec. 14 agenda for item numbers.'], notes='hand-verified', scenes=sc)

ALL = [quiet_votes, thank_you_for_calling, sick_and_tired, two_rooms, one_person, every_body, on_the_table]

def write():
    p = path('investigations.jsonl')
    with open(p, 'w') as f:
        for fn in ALL: f.write(json.dumps(fn()) + '\n')
    print(f'{len(ALL)} investigations -> {p}')

if __name__ == '__main__':
    write()
