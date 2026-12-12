"""Clothing panels, braces, asymmetrical infection and skinned accessory surfaces."""
from wardrobe import *
from rig import xyz,segments

def accessories(mutant):
    m=Mesh()
    if not mutant:
        # Hip belt and a rolled weatherproof collar.
        for y,w,h,d,c,b in [(.907,.367,.078,.321,DARK,0),(.927,.369,.008,.324,EDGE,0),
                            (1.344,.261,.079,.228,'#373934',3),(1.364,.252,.047,.237,'#5a604f',3)]:
            ell(m,b,(0,y,.008),(w,h,d),c,pow=.62,steps=18,wave=.026)
        for k in range(3):
            v=np.linspace(-1.28,1.28,29)
            cord(m,3,[(.12*sin(a),1.359-.009*k-.031*cos(a-.25*k),-.115*cos(a)) for a in v],.006,'#454d3e',6)
        for s,j in [(-1,5),(1,13)]:
            # Pad backing, moulded knee cap and ridges
            for y in [.365,.465]:
                ell(m,j+1 if y<.43 else j,(s*.141,y,.01),(.153,.036,.17),DARK,pow=.63)
            for z,w,h,d,c in [(-.066,.143,.186,.066,'#45493f'),(-.087,.12,.126,.062,'#282f30')]:
                ell(m,j+1,(s*.144,.424,z),(w,h,d),c,turn(.06),.59)
            for i in range(3):ell(m,j+1,(s*.144,.398+.024*i,-.117),(.081,.011,.007),'#4c4e49',pow=.53,steps=8)
            for y in [.128,.15]:ell(m,j+1,(s*.172,y,.014),(.134,.015,.144),'#3d372c',pow=.66)
            ell(m,j+6,(s*.237,1.057,.105),(.126,.14,.067),DARK,pow=.72)
            ell(m,j+6,(s*.242,1.057,.128),(.098,.095,.042),'#454639',pow=.59)
            # Shoulder patch with sewn bars
            ell(m,j+5,(s*.262,1.229,.041),(.026,.107,.096),'#403f34',turn(z=-s*.13),.47)
            for k in range(3):m.box(s*.276,1.24-k*.014,.041,.006,.007,.056-.01*k,j+5,EDGE)
            # Pouches with snap fasteners
            for x,z in [(.103,-.127),(.173,.043),(.131,.142)]:
                ell(m,0,(s*x,.877,z),(.095,.135,.082),'#42483d',pow=.37)
                ell(m,0,(s*x,.914,z-.015),(.102,.059,.077),'#66654e',pow=.36)
                ell(m,0,(s*x,.901,z-.054),(.017,.017,.006),DARK,steps=8)
            for x in [.074,.128]:
                ell(m,2,(s*x,1.174,-.124),(.056,.124,.059),'#494c3c',pow=.32)
                m.box(s*x,1.177,-.156,.046,.011,.005,2,'#726846')
                ell(m,2,(s*x,1.217,-.151),(.057,.03,.027),'#4a4a37',pow=.43,steps=8)
                for y in [1.132,1.196]:m.box(s*x,y,-.157,.046,.002,.003,2,'#a49977')
            cord(m,2,[(s*.154,1.305,-.078),(s*.136,1.262,-.133),(s*.129,1.243,-.149),(s*.082,1.096,-.131)],.007,'#555340')
            for y in [.854,.887]:m.box(s*.101,y,-.168,.081,.004,.003,0,'#72664c')
            for y in [.105,.121]:m.box(s*.175,y,-.054,.067,.012,.018,j+2,'#3b3027')
        m.box(0,.91,-.154,.078,.054,.018,0,'#878475')
        m.box(0,.91,-.166,.058,.036,.009,0,DARK)
        for i in range(4):m.box(0,1.13+.03*i,-.132,.061,.01,.013,2,OLIVE)
    else:
        # Worn safety harness, interrupted reflective bands and torn hem.
        for s,j in [(-1,5),(1,13)]:
            for x,y,z,w,h,d,clr in [(.094,1.20,-.114,.126,.306,.052,'#a1451f'),
                                      (.091,1.198,.134,.158,.327,.043,'#924424'),
                                      (.098,1.208,-.142,.031,.289,.009,'#8d815a'),
                                      (.091,1.204,.157,.039,.3,.01,'#968955')]:
                ell(m,2,(s*x,y,z),(w,h,d),clr,turn(z=-s*.106),.43,10,.052)
            for y in [1.086,1.136]:
                ell(m,2,(0,y,.011),(.369,.034,.307),'#a09f7a',pow=.52)
            for k in range(4):
                x=s*(.064+k*.029)
                pipe(m,0,[(x,.99,-.112),(x+.01,.877,-.149),(x-.024,.732+.029*((k+int(s))%4),-.14)],[.028,.024,.002],'#783924',6,.32)
            for y in [.892,.969]:
                ell(m,j+6,(s*.235,y,.048),(.139,.024,.153),'#78442c',pow=.54,steps=8,wave=.085)
            # Longer fingers with an open silhouette for distant NPCs.
            wrist=xyz[j+7]
            ell(m,j+7,wrist+[0,-.042,0],(.084,.13,.081),'#837253',pow=.81,steps=9)
            for k in range(5):
                x=s*(k-2)*.014;z=-.031+.014*k
                tip=.205-.011*abs(2-k)-(.058 if not k else 0)
                pipe(m,j+7,wrist+np.array([[x,-.064,z],[1.6*x,-.102,1.5*z],[1.88*x,-tip+.036,z-.013],[x,-tip,z-.058]]),[.015,.013,.01,.0008],'#76503b' if k%2 else '#a78e63',6)
        # Spore fans follow the head, left deltoid and back. Intentionally asymmetric.
        random=np.random.default_rng(872)
        for joint,center,spread,amount,size in [(4,(-.052,1.554,-.052),(.022,.082,.055),20,.048),
            (4,(-.014,1.629,.014),(.065,.029,.052),9,.059),(10,(-.218,1.326,.042),(.061,.048,.079),25,.094),
            (2,(-.083,1.272,.152),(.094,.111,.028),24,.097),(19,(.267,1.024,.077),(.051,.109,.048),10,.061)]:
            origin=np.array(center)
            anchor=origin.copy()
            anchor[1]-=.029
            anchor[0]*=.81
            anchor[2]*=.76
            ell(m,joint,anchor,np.array(spread)*[1.76,1.89,1.91],'#492f24',pow=.74,steps=12,wave=.14)
            for k in range(amount):
                p=np.array(center)+random.uniform(-1,1,3)*spread
                w=size*random.uniform(.35,1.14)
                a=turn(random.uniform(-.45,.61),random.uniform(-.87,.84),random.uniform(-.6,.52))
                c=['#643f2b','#99522d','#ad713c','#704329'][k%4]
                pipe(m,joint,[anchor,(anchor+p)*.5+a[:,1]*w*.1,p],[w*.34,w*.24,w*.18],'#513d2b',6)
                ell(m,joint,p,(w,w*.348,w*.91),c,a,.8,10,.169)
                if k%4==1:
                    for k2 in [-1,1]:
                        cord(m,joint,[anchor,p-a[:,1]*w*.16,p+a[:,2]*w*.36+a[:,0]*k2*.105*w],w*.045,'#ad8961',5)
                if k%3:ell(m,joint,p+a[:,1]*w*.14,(w*.81,w*.169,w*.72),'#a16a36',a,.73,8,.093)
        for i in [-1,1]:
            for j in range(4):
                line=[(.058*i,1.56,-.067),(.065*i,1.526,-.075),(.046*i,1.48,-.101),(.032*i,1.45,-.103)]
                cord(m,4,[(x+i*j*.002,y+.003*j,z+sin(y*113+j)*.004) for x,y,z in line],.0017,'#725136',5)
        for i in range(9):
            a=i*.73
            cord(m,2,[(-.076+.112*cos(a+j*.093),1.34-.025*j,.142+.027*sin(a+j*.32)) for j in range(10)],.005+(i%3)*.002,'#563626',5)
        for s in [-1,1]:
            ell(m,4,(s*.03,1.53,-.097),(.033,.018,.018),'#462e25',steps=8)
            ell(m,4,(s*.03,1.53,-.104),(.016,.012,.009),'#f9c461',steps=8)
    return m

def dress(j,pr,attr,acc,mutant,buffer):
    ids=segments(False)
    a=pr['attributes'];p=attr(a['POSITION']).copy()
    idx=attr(pr['indices']).reshape(-1,3)
    skip=[1209,1625]
    if mutant:
        skip+=[x for x in np.unique(ids) if x<788 or x==4131]
        # Narrow the face, skew the jaw and distress the jacket hem.
        mask=ids==1671
        p[mask,0]*=.922
        p[mask,2]-=.027*np.clip((1.53-p[mask,1])/.074,0,1)
        mask=(ids==2612)&(p[:,1]<.872)&(np.abs(p[:,0])<.183)
        p[mask,1]+=.031*np.sin(p[mask,0]*112)
        a['POSITION']=acc(p.astype('f4'),5126,'VEC3',True)
    idx=idx[~np.isin(ids[idx],skip).any(1)]
    pr['indices']=acc(idx.flatten().astype('u2'),5123,'SCALAR')
    c=np.ones((len(ids),3))
    for k,base,infected in [(1671,[1,.91,.82],[.73,.85,.69]),(2612,[.74,.86,.72],[.87,.53,.42]),
                (3443,[.41,.52,.56],[.38,.5,.49]),(3716,[.41,.52,.56],[.38,.5,.49]),(3025,[.7,.68,.58],[.55,.54,.45]),(2788,[.45,.51,.42],[.71,.38,.17]),(1696,[.55,.62,.54],[.62,.41,.33])]:
        c[ids==k]=infected if mutant else base
    if mutant:
        c*=.86+.14*np.sin(p[:,0:1]*74)*np.cos(p[:,1:2]*83)
        c*=1.-.21*np.sin(p[:,2:3]*97+p[:,1:2]*83)**4
    c*=.76+.24*np.clip((p[:,1:2]-.087)/.55,0,1)
    a['COLOR_0']=acc((c**2.2).astype('f4'),5126,'VEC3')
    m=accessories(mutant)
    merged=Mesh();bones=[]
    for bone,s in m.s.items():
        merged.array(0,*s)
        bones.extend([[bone,0,0,0]]*len(s[0]))
    p,n,uv,c,idx=merged.s[0]
    x=np.array(c)[:,:3]*np.clip(.947+.06*np.cos(np.array(p)[:,1:2]*150),.85,1.)
    attrs={'POSITION':acc(np.array(p,'f4'),5126,'VEC3',True),'NORMAL':acc(np.array(n,'f4'),5126,'VEC3'),
        'TEXCOORD_0':acc(np.asarray(uv,'f4'),5126,'VEC2'),'COLOR_0':acc((x**2.2).astype('f4'),5126,'VEC3'),'JOINTS_0':acc(np.array(bones,'u2'),5123,'VEC4'),
        'WEIGHTS_0':acc(np.tile(np.array([1,0,0,0],'f4'),(len(p),1)),5126,'VEC4')}
    j['materials'].append({'name':'Mycelium' if mutant else 'Canvas','doubleSided':True,'pbrMetallicRoughness':{'metallicFactor':.036,'roughnessFactor':.78}})
    # Use the same scanned microstructure for the body and camera-space clothing.
    mat=j['materials'][-1]
    image=TEX/('pbr_leather_n.jpg' if mutant else 'pbr_canvas_n.jpg')
    j['images'].append({'mimeType':'image/jpeg','bufferView':buffer(image.read_bytes())})
    j['textures'].append({'source':len(j['images'])-1})
    mat['normalTexture']={'index':len(j['textures'])-1,'scale':.61}
    j['meshes'][0]['primitives'].append({'attributes':attrs,'indices':acc(np.array(idx,'u4').reshape(-1,3)[:,::-1].flatten(),5125,'SCALAR'),'material':len(j['materials'])-1})
    print('extra vertices',len(bones))
