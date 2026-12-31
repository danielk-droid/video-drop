import json
E='entry'; D='door'; C=lambda w,s,st,m,mu,fx=(),**k: dict(cam='close',who=w,say=s,set=st,mood=m,pause=k.pop('pause',.4),music=mu,sfx=[list(f) for f in fx],**k)
S=lambda w,s,st,m,mu,pp,fx=(),**k: dict(C(w,s,st,m,mu,fx,**k),cam='scene',people=pp)
sh=[C('chloe',"My mom won't let anyone turn off this lamp!",E,'nervous','tense',[('sting',.1)],clip='lamp',title='BUT WHY?',pause=.45),
S('chloe',"It's bedtime, Mom! Can I turn it off now?",E,'nervous','tense',[['chloe',440,.78,'nervous'],['mom',870,.86,'happy']]),
C('mom','Not yet. Count the keys.',E,'happy','tense',pause=.45),
C('chloe',"Mine is here. Yours is here. But Dad's hook is empty!",E,'nervous','tense',[('tick',.5),('tick',1.4)],clip='keys',lead=.3,pause=.7),
S('mom','He works late. I never want him to come home to the dark.',E,'happy','soft',[['chloe',440,.78,'sad'],['mom',870,.86,'happy']],[('key_turn',-.75)],pause=.8),
C('dad','You two waited up for me?',D,'happy','soft',[('door_open',.0),('door_close',.75)],lead=.6),
S('chloe','We left the light on for you!',D,'happy','soft',[['chloe',250,.78,'happy'],['dad',560,.9,'happy'],['mom',850,.86,'happy']]),
C('dad','You know what? That light is the best part of my day.',D,'happy','soft',[('heart',.3)],pause=.5),
C('chloe','Three keys! Now I can turn it off.',E,'happy','soft',fx=[('clunk',2.6)],clip='off',lead=.35,pause=2.6,hush=.35,title_at=2.95,title='WHO LEAVES A LIGHT ON FOR YOU?')]
json.dump(dict(ep=22,part=149,series='The Lamp',banner='THE LAMP',auto=False,clues=[],shots=sh),open('../drama/story22.json','w'),indent=1)
