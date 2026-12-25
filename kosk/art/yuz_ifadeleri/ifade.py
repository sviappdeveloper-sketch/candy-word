# ad: (ortak ayar, yalnız Salih, yalnız Muaz)
M={
'smile':dict(smile=.55),
'grin':dict(smile=1.25,brow=4),
'laugh':dict(smile=1.2,aaa=55,blink=-6,p=-6,r=4),
'wink':dict(wink=22,smile=.6,r=4),
'surprised':dict(blink=9,brow=16,aaa=45,woo=5,smile=-.15),
'shocked':dict(blink=15,brow=18,aaa=95,smile=-.25,p=-4),
'scared':dict(blink=13,brow=12,eee=14,smile=-.35,p=4,y=6),
'sad':dict(smile=-.4,brow=14,blink=-4,gy=-8,p=8),
'shy':dict(smile=.35,gy=-12,gx=8,p=9,r=6,brow=6),
'angry':dict(brow=-18,smile=-.45,p=4),
'stern':dict(brow=-9,smile=-.25,blink=-1),
'think':dict(gy=14,gx=12,smile=-.2,woo=5,brow=6,r=-6,y=6),
'doubt':dict(brow=-8,blink=-5,skew=18,smile=-.2,r=7,y=-6),
'proud':dict(p=-9,smile=.55,blink=-4,brow=5),
'sleepy':dict(blink=-9,smile=-.2,p=7,r=7,brow=6),
'relief':dict(blink=-16,smile=.6,p=-5),
'talk':dict(aaa=35,brow=3),
'explain':dict(aaa=55,brow=10,y=7,smile=.2),
'ooh':dict(woo=16,brow=12,blink=5),
'aside':dict(gx=-16,y=-9,smile=.2),
'eyeroll':dict(gy=18,smile=-.25,brow=8,p=-3,r=-5),
'smirk':dict(smile=.45,skew=-22,brow=-3,blink=-3,y=5),
'dream':dict(gy=12,smile=.7,p=-7,r=6,brow=6),
'cringe':dict(eee=16,brow=-13,blink=-9,smile=-.1,y=8),
}
M['worry']=dict(brow=14,smile=-.7,blink=2,eee=4,p=3,r=3)
SALIH={k:{} for k in M}
MUAZ={k:{} for k in M}
SALIH.update(sad=dict(smile=-.7,blink=1,gy=-6),angry=dict(smile=-.7,brow=-20),shocked=dict(blink=10),scared=dict(blink=9,smile=-.7),doubt=dict(blink=-3))
MUAZ.update(sad=dict(smile=-1.0,blink=1,gy=-6),angry=dict(smile=-1.0,brow=-22),stern=dict(smile=-.8,brow=-11),shocked=dict(blink=9),scared=dict(blink=8,smile=-.9),
 doubt=dict(smile=-.8),think=dict(smile=-.7),sleepy=dict(smile=-.6),eyeroll=dict(smile=-.7),wink=dict(smile=.35,blink=4),worry=dict(smile=-.95))

# asıl çizimde Salih'in göz bebekleri buruna kayıktı: her yüzde düzeltilir
M['idle']={};M['happy']=dict(smile=1.0,brow=5,p=-2)
for k in M: SALIH[k]={**SALIH.get(k,{}),'ea':-8,'eb':11}
MUAZ['idle']={};MUAZ['happy']=dict(smile=.9)
SALIH['aside'].update(ea=-3,eb=6)
