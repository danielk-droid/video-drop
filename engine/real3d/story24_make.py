import json
R='classroom'; C=lambda w,s,st,m,mu,fx=(),**k: dict(cam='close',who=w,say=s,set=st,mood=m,pause=k.pop('pause',.4),music=mu,sfx=[list(f) for f in fx],**k)
S=lambda w,s,st,m,mu,pp,fx=(),**k: dict(C(w,s,st,m,mu,fx,**k),cam='scene',people=pp)
sh=[C('zoe','I got a zero for cheating, but I never cheated!',R,'nervous','tense',[('sting',2.6)],clip='zero',title='SO WHO COPIED?',title_y=235,pause=.45),
S('hale','Two tests, with the same five answers. One of you copied.',R,'angry','tense',[['zoe',190,.78,'nervous'],['hale',545,.84,'angry'],['brianna',895,.80,'happy']]),
C('brianna','It was her! She looked at my test!',R,'angry','tense',pause=.4),
C('zoe','Then read number five, Ms. Hale.',R,'nervous','tense',pause=.4),
C('hale','Number five says, my grandma is Rose. You both wrote it.',R,'nervous','tense',[('paper',.1)],clip='rose',lead=.3,pause=.6),
C('hale',"Brianna, what is your grandma's name?",R,'angry','tense',pause=.7),
C('brianna','Um... Linda?',R,'shock','tense',[],lead=.35,pause=.9),
C('hale','I was wrong, Zoe. You earned this.',R,'happy','soft',[('paper',.1)],clip='ten',lead=.3,pause=.7),
S('zoe','Next time, just ask me. We can study together.',R,'happy','soft',[['zoe',330,.82,'happy'],['brianna',770,.84,'nervous']],[('heart',2.85)],pause=2.0,title_at=3.0,title='WOULD YOU HELP BRIANNA?',title_y=235)]
json.dump(dict(ep=24,part=151,series='The Zero',banner='THE ZERO',auto=False,clues=[],shots=sh),open('../drama/story24.json','w'),indent=1)
