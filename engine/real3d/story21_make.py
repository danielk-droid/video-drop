import json
K='kitchen'; C=lambda w,s,st,m,mu,fx=(),**k: dict(cam='close',who=w,say=s,set=st,mood=m,pause=k.pop('pause',.2),music=mu,sfx=[list(f) for f in fx],**k)
S=lambda w,s,st,m,mu,pp,fx=(),**k: dict(C(w,s,st,m,mu,fx,**k),cam='scene',people=pp)
sh=[C('maya','Someone already cut my birthday cake!',K,'shock','tense',[('sting',.1)],clip='cake',title='WHO TOOK A SLICE?'),
S('maya','The party starts in an hour. Who did this?',K,'angry','tense',[['chloe',230,.78,'nervous'],['maya',540,.8,'angry'],['mom',860,.86,'nervous']]),
C('chloe','Not me! I only licked the spoon.',K,'nervous','tense',[('rimshot',2.3)]),
C('maya','Wait. Look at the crumbs.',K,'nervous','tense',[('tick',.2)],clip='crumbs',pause=.35),
C('maya','There it is! But why two forks?',K,'nervous','soft',[('sparkle',.2)],clip='slice',pause=.3),
S('dad','One is for me. I have to work tonight, so I will miss your party.',K,'sad','soft',[['maya',310,.8,'nervous'],['dad',760,.9,'sad']]),
C('dad','I wanted the first slice to be with you.',K,'happy','soft',[('heart',.3)]),
S('maya','Then my party starts right now.',K,'happy','soft',[['maya',310,.8,'happy'],['dad',760,.9,'happy']]),
C('maya','Who would you save the first slice for?',K,'happy','soft',title='TELL ME BELOW',pause=.4)]
json.dump(dict(ep=21,part=148,series='The Missing Slice',banner='THE MISSING SLICE',auto=False,clues=[],shots=sh),open('story21.json','w'),indent=1)
