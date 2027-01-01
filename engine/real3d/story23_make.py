import json
S_='school'; K='kitchen'; D='door'; C=lambda w,s,st,m,mu,fx=(),**k: dict(cam='close',who=w,say=s,set=st,mood=m,pause=k.pop('pause',.4),music=mu,sfx=[list(f) for f in fx],**k)
S=lambda w,s,st,m,mu,pp,fx=(),**k: dict(C(w,s,st,m,mu,fx,**k),cam='scene',people=pp)
sh=[C('zoe','Somebody hides a note in my coat every test day!',S_,'nervous','tense',[('sting',.1)],clip='note',title='BUT WHO?',title_y=235,pause=.5),
S('zoe','Maya! Is it you?',S_,'nervous','tense',[['zoe',330,.84,'nervous'],['maya',770,.84,'happy']]),
C('maya','Nope! But look at that little star.',S_,'happy','tense',[('paper',.1)],clip='star',lead=.2,pause=.5),
C('zoe',"Wait. Grandma's list has the same star!",K,'shock','tense',[('ding',.9)],clip='list',lead=.5,pause=.6),
S('zoe','Grandma! The notes are from you!',K,'happy','soft',[['zoe',330,.82,'happy'],['grandma',770,.86,'happy']]),
C('grandma','Every test day. I did it for your mom, too.',K,'happy','soft',[('heart',.3)],pause=.6),
S('grandma','Well, wish me luck. Today is my driving test!','living','nervous','soft',[['zoe',320,.82,'happy'],['grandma',770,.86,'nervous']],lead=.35),
C('grandma',"Oh! There's a note in my coat!",'living','shock','soft',[('paper',.1),('sparkle',1.0)],clip='gnote',lead=.3,pause=.8),
S('zoe','Every test day, Grandma.','living','happy','soft',[['zoe',330,.82,'happy'],['grandma',770,.86,'happy']],[('heart',.2)],pause=2.0,title_at=1.9,title='WHO WOULD YOU LEAVE A NOTE FOR?',title_y=235)]
json.dump(dict(ep=23,part=150,series='The Note',banner='THE NOTE',auto=False,clues=[],shots=sh),open('../drama/story23.json','w'),indent=1)
