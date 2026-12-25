"""Yüz ifadeleri. 2. sürüm: küçük ekranda duygu okunsun diye belirgin."""
M={
'idle':dict(),'smile':dict(smile=.8,brow=4),'happy':dict(smile=1.25,brow=9,blink=-1,p=-3),
'grin':dict(smile=1.6,brow=8,eee=8),'laugh':dict(smile=1.5,aaa=95,blink=-10,p=-9,r=6,brow=8),
'wink':dict(wink=26,smile=1.1,r=8,brow=5,blink=3),
'surprised':dict(blink=12,brow=26,aaa=70,woo=9,smile=-.5,p=-3),
'shocked':dict(blink=16,brow=30,aaa=125,smile=-.7,p=-6),
'scared':dict(blink=14,brow=24,eee=24,aaa=25,smile=-1.0,p=5,y=9,r=-4),
'sad':dict(smile=-1.5,brow=26,blink=-3,gy=-9,p=11,r=4),
'worry':dict(smile=-1.2,brow=24,blink=2,eee=8,p=4,r=5),
'shy':dict(smile=.75,gy=-15,gx=10,p=12,r=10,brow=14),
'angry':dict(brow=-18,low=22,smile=-.7,blink=2,p=9,aaa=55,eee=10),
'stern':dict(brow=-14,low=14,smile=-.8,blink=3,p=10,gy=6),
'think':dict(gy=17,gx=15,smile=-.7,woo=8,brow=10,r=-10,y=9,skew=12),
'doubt':dict(brow=-12,low=10,blink=-7,skew=26,smile=-.8,r=11,y=-9),
'proud':dict(p=-14,smile=1.0,blink=-6,brow=8),
'sleepy':dict(blink=-12,smile=-.7,p=11,r=12,brow=16,aaa=18),
'relief':dict(blink=-17,smile=1.0,p=-8,brow=12,woo=4),
'talk':dict(aaa=62,brow=8,smile=.15),'explain':dict(aaa=85,brow=17,y=10,smile=.45,p=-3),
'ooh':dict(woo=24,brow=22,blink=8,smile=-.4),
'aside':dict(gx=-20,y=-13,smile=.25,brow=-5,skew=-10),
'eyeroll':dict(gy=26,smile=-.9,brow=14,p=-7,r=-8,skew=10),
'smirk':dict(smile=.75,skew=-34,brow=-7,blink=-4,y=8,r=5),
'dream':dict(gy=16,smile=1.0,p=-11,r=9,brow=14),
'cringe':dict(eee=28,brow=-22,blink=-13,smile=-.5,y=12,r=6),
}
SALIH={k:{'ea':-8,'eb':11} for k in M};SALIH['aside'].update(ea=-3,eb=6)
# Muaz'ın sakin yüzü zaten gülümser: olumsuz duygularda ağız daha çok aşağı
MUAZ={'idle':dict(smile=-.35)};
for k in('sad','worry','scared','think','doubt','sleepy','eyeroll','cringe','ooh','surprised','shocked'):MUAZ[k]=dict(smile=M[k]['smile']-.4)
MUAZ['stern']=dict(smile=-1.2);MUAZ['angry']=dict(smile=-1.1)
