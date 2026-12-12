from meshkit import *
from PIL import ImageDraw,ImageFont
import random
from decor import interior_details
BUNDLES={'craft':(10,12),'gable':(11,12),'lodge':(13,16),'supply':(13,15),'cafe':(12,14),'garage':(14,16)}
PROPS=json.loads((DATA/'props.json').read_text())
def build(kind,W,D):
    boxmesh=Mesh();interior=Mesh();ext=boxmesh;inside=interior;coll=[];props=[];doors=[];lights=[]
    home=kind in ['craft','gable','lodge'];store=kind in ['supply','cafe'];garage=kind=='garage'
    F=.27;story=3.25;H=story*2+.30 if home else (5.7 if garage else 5.15)
    left,right=-W/2,W/2;front,back=D/2,-D/2
    wallmat='siding' if home else 'brick' if kind=='supply' else 'stucco'
    tint={'craft':'#ddd6b7','gable':'#aebfc1','lodge':'#c5b183','supply':'#f2e1c8','garage':'#bac2bb','cafe':'#ddd0b3'}[kind]
    trim='#dfd9c6' if home else '#d2cab3';dark='#495d56' if home else '#43534f'
    def box(m,x,y,z,w,h,d,mat='paint',c='#ffffff',hit=False):
        m.box(x,y,z,w,h,d,mat,c)
        if hit:coll.append([x,y,z,w,h,d])
    def prop(n,x,y,z,yaw=0,scale=1,hit=True):
        props.append([n,x,y,z,yaw,scale])
        if hit:
            pw,ph,pd=[k*scale for k in PROPS[n]];co=abs(math.cos(yaw));si=abs(math.sin(yaw))
            coll.append([x,y+ph*.5,z,(pw*co+pd*si)*.90,ph,(pw*si+pd*co)*.90])
    def sign(x,y,z,w,h,mat):
        ext.face(mat,[(x-w/2,y-h/2,z),(x+w/2,y-h/2,z),(x+w/2,y+h/2,z),(x-w/2,y+h/2,z)],[(0,1),(1,1),(1,0),(0,0)],normal=(0,0,1))
    box(ext,0,F-.56,0,W,1.08,D,'concrete','#a4a498')
    box(inside,0,F-.045,0,W-.16,.09,D-.16,'floorboard' if home or kind=='cafe' else 'tile' if store else 'concrete')
    # Window openings are cut all the way through the structural wall, with interior plaster, glazing and individual stops.
    def facade(side):
        nx,nz={'front':(0,1),'back':(0,-1),'left':(-1,0),'right':(1,0)}[side];ux,uz=nz,-nx
        lineLen=W if nx==0 else D;X,Z=nx*W/2,nz*D/2
        def part(m,u,y,v,w,h,d,mat,c,hit=False):
            x,z=X+ux*u+nx*v,Z+uz*u+nz*v
            box(m,x,y,z,w if nx==0 else d,h,d if nx==0 else w,mat,c,hit)
        def panel(u1,u2,y1,y2):
            if u2-u1<.015 or y2-y1<.015:return
            u=(u1+u2)/2;y=(y1+y2)/2
            part(ext,u,y,0,u2-u1,y2-y1,.20,wallmat,tint,True)
            part(inside,u,y,-.114,u2-u1,y2-y1,.025,'plaster','#eee9db' if not garage else '#d9d7c9')
        def window(u,w,bottom,hh,shop=False):
            yy=bottom+hh*.5;edge='#b6bdac' if not shop else '#656c63'
            part(ext,u,yy,.002,w,hh,.027,'glass','#ffffff')
            for ss in [-1,1]:
                part(ext,u+ss*(w*.5+.025),yy,.025,.105,hh+.18,.30,'trim',trim)
                part(ext,u+ss*(w*.5-.038),yy,.065,.055,hh,.065,'metal',edge)
                part(ext,u,yy+ss*(hh*.5+.018),.025,w+.17,.11,.29,'trim',trim)
            part(ext,u,yy,.06,.052,hh,.072,'metal',edge);part(ext,u,bottom+hh*.64,.065,w,.042,.077,'metal',edge)
            part(ext,u,bottom-.073,.105,w+.25,.09,.34,'timber','#d8d2c1')
            if home:
                for sg in [-1,1]:
                    part(inside,u+sg*w*.36,yy,-.20,w*.16,hh+.10,.06,'cloth','#c8bb9c')
                    part(inside,u+sg*w*.36,yy,-.244,.021,hh,.015,'cloth','#aa9e85')
            if shop:
                part(inside,u,bottom+.16,-.23,w-.1,.085,.33,'timber','#ac9b77')
        stories=2 if home else 1
        for level in range(stories):
            y0=F+level*story;y1=F+(level+1)*story if home else H
            n=max(2,int((lineLen-.9)//2.9));openings=[]
            if side=='front' and level==0:
                dw=1.43;openings.append((0,dw,y0,2.41,'door'))
                if not garage:
                    for sg in [-1,1]:openings.append((sg*lineLen*.31,lineLen*(.245 if home else .285),y0+(.85 if home else .64),1.52 if home else 2.03,'window'))
                else:
                    for sg in [-1,1]:openings.append((sg*lineLen*.287,lineLen*.31,y0+.02,3.56,'bay'))
            else:
                for i in range(n):
                    u=(i+.5)*lineLen/n-lineLen*.5
                    openings.append((u,min(2.0 if home else 2.7,lineLen/n*.53),y0+.92,1.45 if home else 1.66,'window'))
            cur=-lineLen/2
            for u,w,b,hh,typ in sorted(openings):
                a=u-w/2;e=u+w/2;panel(cur,a,y0,y1);panel(a,e,y0,b);panel(a,e,b+hh,y1)
                if typ=='window':window(u,w,b,hh,not home and side=='front')
                elif typ=='door':
                    doors.append([X+ux*(u-w*.5),F,Z+uz*(u-w*.5),w,0])
                    for sg in [-1,1]:part(ext,u+sg*(w*.5+.03),b+hh/2,.02,.105,hh+.10,.34,'timber',trim)
                    part(ext,u,b+hh+.055,.015,w+.19,.13,.36,'timber',trim)
                else:
                    part(ext,u,b+hh/2,-.02,w,hh,.14,'metal','#99a8a8',True)
                    for r in range(11):part(ext,u,b+.13+r*.32,.08,w-.05,.025,.045,'metal','#747e79')
                    for off in [-.29,0,.29]:part(ext,u+w*off,b+2.45,.082,w*.21,.30,.047,'distantglass','#b7c4ba')
                cur=e
            panel(cur,lineLen/2,y0,y1)
        for u in [-lineLen*.5+.075,lineLen*.5-.075]:
            part(ext,u,(H+F)*.5,.12,.16,H-F,.12,'trim',trim)
        part(ext,0,F+.13,.12,lineLen,.24,.07,'timber',dark)
        if home:part(ext,0,F+story,.12,lineLen,.18,.10,'trim',trim)
    for side in ['front','back','left','right']:facade(side)
    def gable(m,cx,cz,w,d,eave,rise,roofmat='roof',roofcol='#d8d5c7',wallcol=tint):
        for sg in [-1,1]:
            x=cx+sg*w*.5
            pts=[(x,eave,cz-d*.5),(x,eave,cz+d*.5),(cx,eave+rise,cz+d*.5),(cx,eave+rise,cz-d*.5)]
            m.face(roofmat,pts,[(0,0),(d/2.2,0),(d/2.2,w/4.4),(0,w/4.4)],roofcol,(sg,.8,0))
            m.box(x,eave-.11,cz,.14,.23,d,'timber','#62645b')
            for zz in [cz-d*.5,cz+d*.5]:m.beam((x,eave-.06,zz),(cx,eave+rise-.06,zz),.19,.19,'timber',trim)
        for sg in [-1,1]:m.face(wallmat,[(cx-w*.5,eave-.03,cz+sg*(d*.5-.36)),(cx+w*.5,eave-.03,cz+sg*(d*.5-.36)),(cx,eave+rise-.08,cz+sg*(d*.5-.36))],col=wallcol,normal=(0,0,sg))
        m.box(cx,eave+rise+.02,cz,.16,.15,d+.05,'metal','#757773')
    if home:
        gable(ext,0,0,W+.96,D+.94,H,2.0 if kind=='craft' else 2.70)
        box(ext,W*.27,H+.82,-D*.2,.78,3.5,.91,'brick','#dbb7a2');box(ext,W*.27,H+2.6,-D*.2,.92,.14,1.04,'concrete','#afa998')
        # Front covered porch and a separately roofed upper dormer.
        porch=W*.74;porchD=2.13
        box(ext,0,F-.005,front+porchD*.5,porch,.17,porchD,'floorboard','#b7a78e')
        gable(ext,0,front+.85,porch+.50,3.05,F+2.72,1.05,roofcol='#bfbfb5')
        for sg in [-1,1]:
            x=sg*(porch*.5-.21);z=front+porchD-.16
            box(ext,x,F+.37,z,.54,.74,.54,'brick','#b3b0a0',True);box(ext,x,F+.77,z,.62,.14,.62,'concrete','#cdcaba')
            box(ext,x,F+1.75,z,.27,1.98,.27,'timber',trim,True);box(ext,x,F+2.61,z,.41,.16,.41,'trim',trim)
            width=porch*.5-1.12
            box(ext,sg*(1.05+width/2),F+.86,z,width,.10,.13,'timber',trim)
            for jj in range(max(2,int(width/.28))):box(ext,sg*(1.08+jj*.27),F+.42,z,.055,.76,.055,'timber',trim)
        box(ext,0,F-.15,front+porchD+.18,2.05,.18,.40,'concrete')
        box(ext,0,H-1.04,front+.15,1.15,.12,.36,'timber',trim)
        for sg in [-1,1]:box(ext,sg*.43,H-.9,front+.17,.1,.24,.26,'timber',dark)
    else:
        box(ext,0,H+.12,0,W+.48,.24,D+.55,'roof','#b2b1a2')
        for x in [left,right]:box(ext,x,H+.31,0,.24,.50,D+.47,wallmat,tint)
        for z in [front,back]:box(ext,0,H+.29,z,W+.3,.48,.23,wallmat,tint)
        box(ext,0,H+.55,front,W+.63,.16,.48,'metal','#aaa18c');box(ext,0,H+.54,back,W+.55,.13,.44,'metal','#aaa18c')
        box(ext,W*.22,H+.57,-D*.23,2.1,.91,1.60,'metal','#a4a69b')
        for i in range(10):box(ext,W*.22-.9+i*.2,H+.55,-D*.23+.82,.05,.66,.05,'metal','#646b65')
        sign(0,H-.84,front+.148,W*.81,1.29,kind+'_sign')
        if store:
            for i in range(18):
                x=(i+.5)*W*.93/18-W*.465;n=W*.93/18;z=front+.79
                pts=[(x-n/2,3.62,front+.09),(x+n/2,3.62,front+.09),(x+n/2,3.15,z+.74),(x-n/2,3.15,z+.74)]
                c='#526957' if kind=='supply' else '#996443';c=c if i%2 else '#dbd1b6'
                ext.face('cloth',pts,[(0,0),(1,0),(1,1),(0,1)],c,(0,1,.2));box(ext,x,3.05,z+.74,n+.005,.21,.04,'cloth',c)
        box(ext,0,F-.15,front+.80,W+1,.26,2.0,'concrete','#dad6c8')
    # Upper storey has a real opening in the landing slab matching the flight of 18 treads.
    stairx=left+1.22;stairw=1.28;startz=1.95;endz=startz-4.75
    if home:
        a=stairx-stairw/2-.06;b=stairx+stairw/2+.06
        for x0,x1,z0,z1 in [(left,a,back,front),(b,right,back,front),(a,b,back,endz),(a,b,startz,front)]:
            box(inside,(x0+x1)/2,F+story-.10,(z0+z1)/2,x1-x0,.20,z1-z0,'floorboard','#e7d7c2')
        for i in range(18):
            step=story*(i+1)/18;z=startz-(i+.5)*4.75/18
            box(inside,stairx,F+step-.055,z,stairw,.11,4.75/18+.045,'floorboard','#f1d9ad')
            box(inside,stairx,F+step-story/36,z+.117,stairw,story/18,.06,'timber','#af9c7f')
        for sg in [-1,1]:
            x=stairx+sg*(stairw/2+.015)
            inside.beam((x,F+.77,startz),(x,F+story+.77,endz),.065,.075,'timber','#b08a62')
            for i in range(9):
                z=startz-i*4.75/8;box(inside,x,F+story*i/8+.38,z,.049,.76,.049,'metal','#5c625c')
        box(inside,b,F+story+.48,(startz+endz)/2,.075,.96,(startz-endz),'timber',trim)
        box(inside,stairx,F+story+.48,startz,stairw,.96,.075,'timber',trim)
        box(inside,0,H-.065,0,W-.18,.12,D-.18,'plaster','#efece2')
    else:box(inside,0,H-.10,0,W-.1,.16,D-.14,'plaster','#e4e1d4')
    def partition(x,z,w,d,h=2.84,y=F):
        box(inside,x,y+h/2,z,w,h,d,'plaster','#e9e4d8',True)
        box(inside,x,y+.075,z,w+.04,.15,d+.04,'timber','#b2a188')
    def kitchen(x,z):
        for i in range(4):
            xx=x+i*.78
            box(inside,xx,F+.45,z,.77,.9,.64,'timber','#bbb29b',True);box(inside,xx,F+.87,z,.8,.065,.70,'counter')
            box(inside,xx,F+.45,z+.328,.65,.65,.025,'siding','#e0d9bf');box(inside,xx+.17,F+.66,z+.36,.17,.028,.045,'chrome')
            box(inside,xx,F+1.84,z-.05,.77,.75,.46,'timber','#c5bba5');box(inside,xx,F+1.84,z+.193,.67,.66,.025,'siding','#eee2c8')
        box(inside,x+1.15,F+1.23,z-.29,3.1,.64,.045,'tile')
        box(inside,x+.78,F+.91,z,.59,.05,.41,'chrome');box(inside,x+.78,F+.937,z,.45,.03,.30,'metal','#727e79')
        inside.post(x+.78,F+.92,z-.22,.029,.31,'chrome');box(inside,x+.78,F+1.21,z-.13,.055,.055,.20,'chrome')
        box(inside,x+2.37,F+.925,z,.65,.025,.53,'metal','#414846')
        for off in [-.145,.145]:
            for d in [-.13,.13]:inside.post(x+2.37+off,F+.95,z+d,.10,.015,'rubber')
        box(inside,x+3.32,F+.98,z,.79,1.95,.78,'metal','#d9dbd2',True);box(inside,x+3.64,F+1.18,z+.44,.03,.59,.06,'chrome')
    def lights_at(x,y,z):
        inside.post(x,y-.043,z,.22,.055,'metal','#a59b86',16);inside.post(x,y-.085,z,.185,.045,'lamp','#ffdfae',16)
        lights.append([x,y-.22,z])
    def bed(x,z,w):
        box(inside,x,F+story+.23,z,w,.37,2.09,'timber','#86684e',True);box(inside,x,F+story+.48,z,w-.05,.27,2.02,'cloth','#e9e1cc')
        box(inside,x,F+story+.65,z+.27,w-.055,.11,1.38,'cloth','#82968d');box(inside,x,F+story+.54,z-1.04,w+.05,.99,.09,'floorboard','#b19673')
        for sg in [-1,1]:box(inside,x+sg*w*.235,F+story+.66,z-.69,w*.40,.15,.41,'cloth','#eee6d6')
    if home:
        kitchen(-1.8,back+.52)
        partition(.10,1.25,W*.38,.13);partition(right-1.2,1.25,2.20,.13)
        prop('sofa_01',right-1.02,F+.02,front-2.20,-math.pi/2)
        prop('armchair_01',-.94,F+.02,front-1.58,.65)
        prop('wooden_table_02',right-2.58,F+.02,front-2.3,0,.76)
        prop('potted_plant_01',right-.63,F+.02,front-.70,0,1.32,False)
        prop('wooden_table_02',1.9,F+.02,-1.3,0,1.13)
        for sg in [-1,1]:prop('woodenchair_01',1.9,F+.02,-1.3+sg*.88,math.pi if sg<0 else 0,1.05)
        prop('painted_wooden_cabinet',left+.95,F+.02,front-1.32,math.pi/2,.88)
        prop('desk_lamp_arm_01',left+1.0,F+1.14,front-1.2,1,.8,False)
        # Upstairs bedroom, linen cabinet and separate bathroom, both with clear doorways from the landing.
        uy=F+story
        partition(.10,front-1.50,.13,2.8,2.86,uy);partition(.10,-1.30,.13,3.2,2.86,uy)
        partition(right-1.25,-1.8,2.35,.14,2.86,uy)
        bed(right-1.55,front-2.0,1.62)
        prop('painted_wooden_cabinet',right-.72,uy+.01,.95,-math.pi/2,.8)
        box(inside,right-1.43,uy+.03,back+1.83,2.67,.06,3.28,'tile')
        box(inside,right-.58,uy+.37,back+1.43,.93,.72,1.93,'paint','#ece8da',True)
        box(inside,right-.58,uy+.745,back+1.43,.74,.035,1.66,'counter','#8da8a5')
        box(inside,right-2.26,uy+.46,back+.60,.76,.9,.56,'timber','#baaa88',True)
        inside.post(right-2.26,uy+.88,back+.61,.32,.13,'paint','#eae8df',18)
        box(inside,right-2.26,uy+1.65,back+.16,.71,.77,.03,'distantglass','#a9bcc0')
        lights_at(1.25,F+story-.19,front-2.1);lights_at(1.1,F+story-.19,back+2.2);lights_at(1.2,H-.10,1.6)
    else:
        box(inside,left+1.49,F+.50,front-2.6,1.08,1.0,3.08,'siding','#ad987b',True)
        box(inside,left+1.49,F+1.035,front-2.6,1.24,.082,3.24,'counter')
        box(inside,left+1.5,F+1.13,front-2.84,.39,.14,.32,'metal','#535952')
        def shelves(x,z,w=1.2):
            for ss in [-1,1]:box(inside,x+ss*w*.48,F+.93,z,.06,1.84,.56,'metal','#626a60')
            for jj in range(4):
                y=F+.16+jj*.44;box(inside,x,y,z,w,.06,.57,'timber','#b29b77')
                for it in range(5):
                    k=jj*5+it;xx=x+(it-2)*w*.17;c=['#9e6f50','#c1b080','#87978c','#cbbba2','#899aaf'][k%5]
                    if k%3:box(inside,xx,y+.135,z,w*.136,.21+(k%2)*.06,.26,'paint',c);box(inside,xx,y+.145,z+.134,w*.125,.072,.01,'paint','#ddd5bc')
                    else:inside.post(xx,y+.03,z,.075,.20,'metal',c,12);inside.post(xx,y+.23,z,.077,.018,'chrome')
            coll.append([x,F+.9,z,w,1.8,.59])
        if kind=='supply':
            for x in [right-1.0,1.82]:
                for z in [-2.85,-.9,1.05]:shelves(x,z,1.7)
            for x in [-3.5,-1.55,.40,2.35]:shelves(x,back+.53,1.8)
            prop('painted_wooden_cabinet',left+.85,F+.02,-1.7,math.pi/2,.93)
            prop('potted_plant_01',left+.65,F+.02,front-.79,0,1.72,False)
        elif kind=='cafe':
            kitchen(-2.07,back+.58)
            for x in [0.3,right-1.48]:
                for z in [1.80,-1.87]:
                    prop('wooden_table_02',x,F+.01,z)
                    for sg in [-1,1]:prop('woodenchair_01',x+sg*.86,F+.01,z,sg*math.pi/2,1.10)
            prop('sofa_01',left+.92,F+.01,-1.5,math.pi/2,.92)
        else:
            for sg in [-1,1]:
                xx=sg*W*.29
                for off in [-1.16,1.16]:box(inside,xx+off,F+1.68,-1.25,.30,3.35,.39,'metal','#607f85',True)
                box(inside,xx,F+3.29,-1.25,2.58,.22,.42,'metal','#879996')
            for k in range(4):shelves(left+1.55+k*1.61,back+.64,1.52)
            for k in range(3):inside.post(right-1.05,F+k*.22,back+2.4,.38,.2,'rubber','#ffffff',18)
        for z in [-D*.26,D*.24]:
            for x in [-W*.22,W*.22]:lights_at(x,H-.22,z)
    for x in [left+.45,right-.45]:
        ext.post(x,F,back,.062,H-F,'metal','#969990')
        ext.post(x,F+.02,back-.08,.07,.30,'metal','#8a9089')
    interior_details(inside,ext,kind,W,D,F,H,props,coll)
    ext.save(MODELS/(kind+'_outside.msh'));inside.save(MODELS/(kind+'_inside.msh'))
    return {'w':W,'d':D,'height':H,'floor':F,'story':story if home else 0,'stairs':[stairx,stairw,startz,endz] if home else [],'boxes':np.round(np.array(coll),4).tolist(),'doors':doors,'props':props,'lights':lights,'porch':2.13 if home else 1.92}
if __name__=='__main__':
    dump(DATA/'architecture.json',{k:build(k,*wh) for k,wh in BUNDLES.items()})
    door=Mesh();door.box(.705,1.185,0,1.39,2.36,.087,'timber','#88775b')
    door.box(.705,1.68,.051,.99,.95,.014,'distantglass','#8fa4a3')
    for x in [.18,1.21]:door.box(x,1.68,.060,.04,1.01,.035,'trim','#b0a38c')
    for y in [1.18,2.17]:door.box(.705,y,.06,1.07,.052,.035,'trim','#a99b81')
    for z in [-.081,.081]:
        door.box(1.21,1.02,z,.075,.22,.046,'metal','#a9a998');door.box(1.15,1.04,z*1.38,.16,.033,.045,'chrome')
    door.save(MODELS/'door.msh')
    print('six architectural templates complete')
