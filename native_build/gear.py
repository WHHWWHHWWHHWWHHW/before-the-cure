"""Pack, supplies and driver cabin. Coordinates relative to rig or chassis."""
from meshkit import *
def finish(name):m.save(MODELS/(name+'.msh'))
def tube(points,w,d,mat,col):
    for a,b in zip(points,points[1:]):m.beam(a,b,w,d,mat,col)
def shell(x,y,z,w,h,d,mat,col,power=.54,ripple=.011):
    # Soft rounded, tapered cloth panels with continuously shaded curved edges
    U=36;V=26
    a,b=np.meshgrid(np.linspace(-np.pi,np.pi,U+1),np.linspace(-np.pi*.5,np.pi*.5,V+1))
    def sp(t):return np.sign(t)*np.abs(t)**power
    swell=1+ripple*(np.sin(6*a+np.sin(b*17))+np.cos(31*b+a*2))
    xyz=np.stack([x+w*.5*sp(np.sin(a))*sp(np.cos(b))*swell,y+h*.5*sp(np.sin(b)),z+d*.5*sp(np.cos(a))*sp(np.cos(b))*swell],2)
    normal=np.cross(np.gradient(xyz,axis=1),np.gradient(xyz,axis=0))
    normal[0]=[0,-1,0];normal[-1]=[0,1,0]
    normal/=np.maximum(np.linalg.norm(normal,axis=2,keepdims=True),1e-9)
    uvs=np.stack([a*.33,-b*.29],2)
    idx=[]
    for j in range(V):
        for i in range(U):
            k=j*(U+1)+i;idx.extend([k,k+U+1,k+1,k+1,k+U+1,k+U+2])
    m.array(mat,xyz.reshape(-1,3),normal.reshape(-1,3),uvs.reshape(-1,2),[rgba(col)]*xyz[:,:,0].size,idx)
m=Mesh();strap='#46493f';tan='#ac9871';olive='#918963';dark='#262822'
shell(0,1.12,.222,.356,.522,.218,'canvas',olive)
shell(0,1.285,.237,.37,.18,.24,'canvas','#a29470')
shell(0,1.07,.32,.292,.274,.112,'canvas','#a69572')
shell(0,.904,.224,.32,.109,.209,'leather',strap)
for sign in (-1,1):
    i=sign*.105
    tube([(i,1.285,.24),(i,1.39,.138),(i,1.422,.032),(i,1.39,-.077),(sign*.154,1.265,-.125),(sign*.155,1.08,-.096),(sign*.171,1.053,.095),(i,.96,.21)],.039,.024,'canvas',strap)
    tube([(i,1.36,.307),(i,1.31,.356),(i,1.22,.351),(i,1.17,.372),(i,1.,.369),(i,.902,.32)],.026,.013,'canvas',strap)
    m.box(i,1.232,.362,.042,.06,.022,'metal',dark)
    m.box(i,1.232,.375,.029,.022,.009,'metal','#808074')
    for j in range(5):m.box(i,1.045+j*.024,.378,.027,.01,.005,'trim','#b7a980')
    m.box(i,.955,.365,.043,.028,.022,'metal','#3c3e37')
    m.box(i,.955,.377,.028,.012,.005,'metal','#988767')
    tube([(sign*.149,.978,.333),(sign*.146,1.16,.335),(sign*.105,1.195,.354),(0,1.204,.356)],.005,.006,'trim',dark)
    for y in (1.053,1.185):
        m.box(sign*.176,y,.219,.027,.025,.199,'canvas',strap)
shell(-.169,1.017,.231,.113,.184,.143,'canvas','#787759')
m.post(.182,.945,.209,.052,.19,'metal','#96a59b',20)
m.post(.182,1.135,.209,.052,.03,'metal','#98a99a',20,.033)
m.post(.182,1.165,.209,.034,.028,'trim',dark,16)
shell(.182,.981,.209,.118,.126,.128,'canvas','#6d7254')
m.box(0,1.28,.362,.115,.057,.009,'canvas','#414334')
tube([(-.047,1.266,.368),(-.016,1.297,.368),(.01,1.266,.368)],.006,.006,'trim','#f3dfb7')
tube([(0,1.277,.369),(.017,1.293,.369),(.043,1.266,.369)],.006,.006,'trim','#fdac39')
for yy in (1.02,1.06,1.10,1.14):
    m.box(0,yy,.38,.17,.019,.006,'canvas','#68654d')
    for x in (-.045,0,.045):m.box(x,yy,.384,.004,.02,.002,'trim','#c2af8d')
tube([(-.06,1.337,.227),(-.046,1.406,.227),(.046,1.406,.227),(.06,1.337,.227)],.016,.013,'canvas',strap)
finish('ruck')
m=Mesh()
shell(0,.177,.003,.193,.125,.209,'canvas','#68695d',.79)
shell(0,.159,-.104,.19,.016,.151,'canvas','#5b5f55')
m.post(0,.232,.003,.011,.011,'trim','#414336',14)
finish('cap')
for key,col in [('aid','#b0432b'),('wrap','#ccbaa1')]:
    m=Mesh();shell(0,.074,0,.32,.147,.212,'canvas',col)
    for i in (-1,1):m.box(i*.106,.075,0,.023,.15,.205,'canvas','#424238')
    for w,d in ((.104,.028),(.028,.11)):m.box(0,.151,0,w,.004,d,'trim','#f6f6d6' if key=='aid' else '#82412d')
    finish(key)
for name,r,h,col in [('drink',.049,.21,'#297096'),('beans',.061,.14,'#c49138')]:
    m=Mesh();m.post(0,0,0,r,h,'metal','#c2cbba',28)
    m.post(0,.012,0,r+.001,h-.026,'paint',col,28)
    m.post(0,h*.53,0,r+.0015,.022,'trim','#f5e7cf',28)
    if name=='drink':
        m.post(0,h,0,r,.046,'metal','#aebfc7',28,.026)
        m.post(0,h+.046,0,.027,.027,'paint','#e4cc9b',20)
    else:m.box(0,h+.003,0,.016,.006,.037,'metal','#72756a')
    finish(name)
m=Mesh();shell(0,.197,0,.32,.39,.157,'trim','#993720',.29,.003)
tube([(-.081,.376,0),(-.074,.452,0),(.059,.452,0),(.086,.371,0)],.024,.028,'trim','#863322')
m.post(.114,.379,0,.03,.037,'metal',dark)
for s in (-1,1):
    for x in (-1,1):m.beam((-.117,.196+x*.128,s*.08),(.117,.196-x*.128,s*.08),.015,.015,'trim','#c95129')
finish('fuel')
# Interior with separate steering column. Driver looks down local -Z.
m=Mesh();dash='#2f3334';black='#15191a';seam='#a3a6a1'
shell(0,.829,-.514,1.737,.325,.62,'leather','#565959',.34,.003)
shell(-.352,.935,-.415,.523,.229,.43,'trim','#242725',.58,0)
m.box(0,.813,-.19,1.68,.018,.022,'metal','#777976')
for x in (-.70,.0,.66):
    m.box(x,.896,-.202,.221,.087,.048,'trim',black)
    for i in range(4):m.box(x,.861+i*.018,-.174,.206,.008,.012,'metal','#626664')
for x in (-.451,-.255):
    for i in range(26):
        a=-.84+i*.192
        m.beam((x+.073*math.cos(a),.933+.073*math.sin(a),-.192),(x+.085*math.cos(a),.933+.085*math.sin(a),-.192),.004,.004,'lamp','#d5e0d0')
    m.beam((x,.933,-.188),(x-.049,.971,-.188),.008,.008,'trim','#dc643b')
m.box(.011,.724,-.161,.29,.17,.082,'trim',black)
m.box(.011,.726,-.115,.22,.126,.015,'trim','#475358')
for side in (-1,1):
    m.beam((side*.813,.87,-.726),(side*.775,1.542,-.019),.078,.09,'trim',dash)
    m.box(side*.867,.71,.42,.105,.51,1.86,'trim',dash)
    m.box(side*.85,1.187,.808,.139,.622,.163,'trim',dash)
    m.box(side*.91,.998,-.226,.2,.125,.088,'trim',black)
    m.box(side*.91,.998,-.178,.172,.101,.014,'metal','#899393')
    m.box(side*.338,1.499,-.088,.494,.039,.185,'trim','#5b5b57')
    m.beam((side*.037,1.005,-.812),(side*.726,1.007,-.762),.009,.013,'metal','#242628')
m.box(0,1.562,.56,1.71,.083,1.75,'trim','#595b56')
m.box(0,1.393,-.262,.273,.08,.049,'trim',black)
m.box(0,1.393,-.235,.255,.069,.007,'metal','#768382')
m.box(0,1.461,-.29,.021,.14,.037,'trim',black)
shell(0,.809,-1.355,1.75,.29,1.5,'metal','#515c59',.31,0)
finish('cab')
m=Mesh()
def ring(a):return (.187*math.cos(a),.187*math.sin(a),0)
for i in range(72):
    for j in range(12):
        def v(a,b):
            u=a*math.pi/36;s=b*math.pi/6;r=.186+.016*math.cos(s)
            n=(math.cos(u)*math.cos(s),math.sin(u)*math.cos(s),math.sin(s))
            return (r*math.cos(u),r*math.sin(u),.016*math.sin(s)),n
        p,n=zip(v(i,j),v(i+1,j),v(i+1,j+1),v(i,j+1))
        m.array('trim',p,n,[(0.,0.)]*4,[rgba('#272929')]*4,[0,2,1,0,3,2])
for a in (.08,3.06,4.712):
    m.beam((0,0,0),ring(a),.045,.039,'trim','#292d2d')
    m.beam((0,0,.022),ring(a),.009,.009,'metal','#7b807c')
shell(0,0,.009,.155,.127,.075,'leather','#535353')
m.box(0,0,.049,.05,.013,.006,'metal','#d6d1c4')
finish('steering')
m=Mesh()
shell(0,.071,0,.265,.131,.178,'metal','#6b7757',.32,0)
for x in [-.098,.098]:m.box(x,.07,0,.015,.14,.182,'trim','#272f22')
m.box(0,.139,0,.081,.004,.058,'paint','#cfb779');finish('ammo')
m=Mesh()
m.post(0,0,0,.052,.167,'metal','#76b1af',20)
m.post(0,.044,0,.053,.084,'paint','#ded8bd',20);m.post(0,.166,0,.045,.025,'trim','#323935',18)
finish('serum')
m=Mesh()
shell(0,.037,0,.158,.068,.258,'trim','#883432')
m.box(0,.074,0,.094,.005,.125,'paint','#bfb89c');m.box(.034,.033,-.123,.029,.03,.055,'metal','#bcc1af')
finish('blood')
# Fictional compact game prop and first-person gloved silhouette
m=Mesh()
shell(0,.003,-.059,.054,.068,.215,'metal','#373d3c',.24,0)
shell(0,-.057,-.012,.046,.132,.066,'leather','#494941',.31,0)
for s in (-1,1):
    m.box(.026*s,.008,-.084,.004,.023,.103,'trim','#887963')
    m.box(.016*s,.041,.017,.012,.015,.019,'trim','#181c1c')
    m.box(.016*s,.043,.028,.006,.006,.003,'lamp','#a5bc83')
for j in range(4):m.box(0,.007,.019-.01*j,.058,.045,.004,'metal','#171918')
finish('sidearm')
m=Mesh()
shell(0,-.079,-.011,.089,.116,.099,'leather','#554839')
for j in range(4):shell(-.003,-.04-.021*j,-.052,.076,.024,.046,'leather','#77664f',.6)
m.beam((.05,-.275,.29),(.006,-.101,.02),.106,.104,'canvas','#454c40')
finish('glove')
m=Mesh()
shell(0,0,0,.098,.056,.107,'paint','#857764')
for i in range(4):
    x=i*.022-.033;tip=-.15-abs(i-1.7)*-.014
    tube([(x,.009,-.026),(x*1.41,.04,tip*.64),(x*1.56,.006,tip)],.016,.018,'paint','#98816a')
    m.beam((x*1.56,.006,tip),(x*1.56,-.021,tip-.007),.014,.012,'trim','#553329')
m.beam((.066,-.128,.27),(0,0,.022),.079,.082,'canvas','#373c34')
finish('claw')
