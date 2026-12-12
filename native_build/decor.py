"""Architectural joinery and furnishings, in model-space metres."""
import math
def interior_details(inside,ext,kind,W,D,F,H,props,coll):
    left,right,front,back=-W/2,W/2,D/2,-D/2
    home=kind in ['craft','gable','lodge'];cafe=kind=='cafe';shop=kind=='supply';garage=kind=='garage'
    def b(x,y,z,w,h,d,mat,c='#ffffff',hit=False):
        inside.box(x,y,z,w,h,d,mat,c)
        if hit:coll.append([x,y,z,w,h,d])
    def decal(x,y,z,w,h,mat,side='back'):
        if side=='floor':
            vs=[(x-w/2,y,z+h/2),(x+w/2,y,z+h/2),(x+w/2,y,z-h/2),(x-w/2,y,z-h/2)];n=(0,1,0)
        elif side=='right':
            vs=[(x,y-h/2,z-w/2),(x,y-h/2,z+w/2),(x,y+h/2,z+w/2),(x,y+h/2,z-w/2)];n=(-1,0,0)
        else:
            vs=[(x-w/2,y-h/2,z),(x+w/2,y-h/2,z),(x+w/2,y+h/2,z),(x-w/2,y+h/2,z)];n=(0,0,1)
        inside.face(mat,vs,[(0,1),(1,1),(1,0),(0,0)],normal=n)
    def picture(x,y,z,w,h,mat,side='back'):
        if side=='right':b(x,y,z,.065,h+.12,w+.12,'timber','#76644f');decal(x-.04,y,z,w,h,mat,side)
        else:b(x,y,z,w+.12,h+.12,.065,'timber','#76644f');decal(x,y,z+.04,w,h,mat)
    def cup(x,y,z,c='#d4d7c8'):
        inside.post(x,y+.008,z,.085,.013,'paint','#cecfc2',16);inside.post(x,y+.016,z,.046,.078,'paint',c,16,.056)
        inside.post(x,y+.094,z,.046,.002,'paint','#554333',16);b(x+.06,y+.06,z,.034,.041,.012,'paint',c)
    def pendant(x,z,y=2.83):
        inside.post(x,y+.1,z,.012,H-y-.11,'metal','#474e49',7)
        inside.post(x,y,z,.26,.19,'metal','#627361',18,.075)
        inside.post(x,y-.007,z,.234,.012,'lamp','#c8ac7f',18)
    def woodrail(y):
        for s in [-1,1]:
            x=s*(W*.5-.15);b(x,y,0,.07,.15,D-.28,'timber','#9b8771')
            b(0,y,back+.15,W-.3,.15,.072,'timber','#9b8771') if s==-1 else None
            ww=W*.5-.89;b(s*(.81+ww*.5),y,front-.15,ww,.15,.073,'timber','#9b8771')
    woodrail(F+.085)
    if home:
        woodrail(F+3.33)
        decal(0,F+.013,front-1.32,1.24,2.17,'rug','floor')
        decal(1.50,F+3.265,-.1,1.35,2.15,'rug','floor')
        picture(right-.17,F+2.64,-.15,1.22,.86,'trail_print','right')
        picture(-1.1,F+5.85,back+.18,1.03,.65,'trail_print')
        # Books, linen and personal objects keep the landing and bedside at human scale.
        x=right-1.02;z=back+1.08;y=F+3.25
        b(x,y+.32,z,.81,.64,.48,'timber','#ab8c67',True);b(x,y+.66,z,.87,.065,.52,'floorboard')
        for j,c in enumerate(['#596e65','#b8996c','#955c4e']):b(x-.12,y+.72+j*.035,z,.28,.028,.22,'cloth',c)
        inside.post(x+.21,y+.69,z-.035,.085,.055,'metal','#807969',16)
        inside.post(x+.21,y+.745,z-.035,.025,.27,'metal','#716f61',12)
        inside.post(x+.21,y+1.01,z-.035,.16,.22,'cloth','#ceb98d',20,.115)
    else:
        # Paneled lower walls finish below window sills; the front doorway stays clear.
        for s in [-1,1]:
            xx=s*(W*.5-.143);b(xx,F+.28,0,.045,.50,D-.28,'siding','#8a8068' if cafe else '#90968a')
            b(xx-s*.035,F+.55,0,.062,.078,D-.28,'timber','#9b8b72')
        b(0,F+.28,back+.15,W-.25,.5,.05,'siding','#9c927c')
        b(0,F+.55,back+.17,W-.27,.078,.075,'timber','#988c73')
    if cafe:
        picture(-.8,H-.75,back+.18,2.85,1.24,'cafe_menu')
        picture(right-.18,H-.76,.45,1.84,1.26,'trail_print','right')
        for x in [.30,right-1.48]:
            for z in [1.8,-1.87]:
                pendant(x,z)
                # The scanned table top is 76 cm high.
                cup(x+.16,F+.801,z+.08);cup(x-.14,F+.801,z-.12,'#b6c7bd')
                b(x-.21,F+.812,z+.13,.18,.018,.13,'cloth','#c4b198')
        # Espresso machine and cups on the serving counter.
        x=left+1.48;z=front-2.48;y=F+1.085
        b(x,y+.18,z,.59,.34,.37,'metal','#73827b');b(x,y+.32,z+.04,.62,.11,.44,'chrome')
        b(x,y+.14,z+.22,.44,.18,.04,'rubber');b(x,y+.025,z+.24,.48,.035,.21,'metal','#babbb0')
        for sg in [-1,1]:
            inside.post(x+sg*.13,y+.09,z+.26,.038,.075,'paint','#ded9c3',14);b(x+sg*.13,y+.205,z+.25,.095,.035,.10,'chrome')
        for j in range(3):cup(x-.1,y,z-.53-j*.16)
        decal(-1.,F+.015,front-1.08,1.15,1.48,'rug','floor')
    if shop or cafe:
        props.append(['cashregister_01',left+1.48,F+1.071,front-1.72,.5*math.pi,.86])
        props.append(['metal_trash_can',left+.58,F+.015,front-.89,.7,.80])
    if shop:
        picture(0,H-.77,back+.19,2.15,1.15,'trail_print')
        for z in [-2.25,1.86]:
            pendant(1.5,z,3.14)
        for t in range(3):
            x=right-.82;z=front-1.18-t*.65
            b(x,F+.25,z,.86,.5,.56,'timber','#a78961',True)
            for j in range(4):b(x,F+.08+j*.11,z+.293,.9,.075,.029,'timber','#b39164')
    if garage:
        picture(1.05,H-.95,back+.19,2.12,1.07,'service_sign')
        x=right-.76;z=1.38
        b(x,F+.54,z,.85,1.04,1.65,'metal','#8b4e42',True);b(x,F+1.09,z,.93,.085,1.72,'chrome')
        for k in range(6):b(x-.441,F+.19+k*.139,z,.045,.029,1.43,'metal','#b4b2a4')
        for j in range(3):inside.post(x,F+1.14,z-.40+j*.32,.076,.22,'metal',['#807f6e','#8d9c93','#8c7a61'][j],12)
    props.append(['clock',1.45 if not garage else -2.12,F+2.33,back+.20,0,.89])
    if garage:
        for j in range(2):props.append(['drum',left+.66,F,back+.68+j*.60,j,1.])
        props.append(['field_crate',right-.79,F+1.132,2.02,.14,.74])
    elif shop:
        for j in range(2):props.append(['milkcrate',right-.82,F+.506,front-1.16-j*.66,.2-j*.25,.87])
    elif not cafe:
        props.append(['suitcase',right-1.8,F,front-.42,2.95,.93])
    # Downspouts, meter box, porch light and a distinct street number.
    ext.box(right+.13,F+1.43,front-1.3,.18,.56,.34,'metal','#737f77')
    for yy in [F+.78,F+2.05]:ext.post(right+.12,yy,front-1.31,.027,.65,'metal','#737d74',9)
    ext.box(-1.08,F+2.03,front+.17,.16,.29,.16,'metal','#505950')
    ext.box(-1.08,F+2.05,front+.24,.11,.13,.06,'lamp','#cac4a7')
    if shop or cafe or garage:
        props.append(['metal_trash_can',right-.65,F-.04,front+1.15,1.2,.90])
        # A storefront bench, board and entry mat leave the doorway and aisle clear.
        if not garage:
            xx=left+2.35;zz=front+.73
            for k in range(5):ext.box(xx,F+.44,zz-.18+k*.088,1.77,.06,.073,'timber','#a88e69')
            for k in range(3):ext.box(xx,F+.65+k*.115,zz-.22,1.77,.082,.051,'timber','#a88e69')
            for sg in [-1,1]:
                ext.box(xx+sg*.65,F+.21,zz,.11,.43,.39,'metal','#575f55')
                ext.box(xx+sg*.65,F+.64,zz-.21,.07,.55,.07,'metal','#575f55')
            coll.append([xx,F+.42,zz,1.80,.85,.52])
            props.append(['potted_plant_01',right-1.07,F-.04,front+.75,.8,1.33])
            xx=right-2.05;zz=front+1.56
            for sg in [-1,1]:
                ext.beam((xx-.33,F-.04,zz+sg*.39),(xx-.33,F+.91,zz),.055,.055,'timber','#977350')
                ext.beam((xx+.33,F-.04,zz+sg*.39),(xx+.33,F+.91,zz),.055,.055,'timber','#977350')
            ext.box(xx,F+.55,zz+.17,.69,.66,.06,'timber','#a38a68')
            ext.face('cafe_menu' if cafe else 'trail_print',[(xx-.28,F+.26,zz+.211),(xx+.28,F+.26,zz+.211),(xx+.28,F+.82,zz+.211),(xx-.28,F+.82,zz+.211)],[(0,1),(1,1),(1,0),(0,0)],normal=(0,0,1))
            coll.append([xx,F+.42,zz,.72,.89,.61])
        if shop:
            for j in range(3):
                x=left-.77;z=front-1.7-j*.94;y=F-.23
                ext.box(x,y+.31,z,.88,.60,.78,'timber','#b49773')
                for mark in [-.25,.25]:ext.box(x-.451,y+.30,z+mark,.037,.61,.06,'metal','#788175')
