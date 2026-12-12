from meshkit import *
# Clusters of individual curved blades, interspersed with low-density seedheads
rng=np.random.default_rng(681)
for kind,count,rad in [('field',101,.54),('meadow_low',48,.53),('pasture',92,.51)]:
    m=Mesh()
    for i in range(count):
        if i%6==0:
            a=rng.uniform(0,math.tau);reach=rng.uniform()**.6*rad;cx,cz=math.cos(a)*reach,math.sin(a)*reach
        x=cx+rng.normal()*.045;z=cz+rng.normal()*.045
        a=rng.uniform(0,math.tau);side=np.array([math.sin(a),0,math.cos(a)])
        height=rng.uniform(.077,.245)*(.7 if kind=='meadow_low' else 1.57 if kind=='pasture' else 1.)
        lean=np.array([math.cos(a),0,-math.sin(a)])*rng.uniform(.24,1.1)*height
        p=np.array([x,-.061,z]);w=side*rng.uniform(.005,.014)
        mid=p+lean*.34+[0,height*.72,0];tip=p+lean+[0,height+.04,0]
        normal=norm(np.array([.4*math.cos(a),.84,-.4*math.sin(a)]))
        color=rng.random()
        m.array('blades',[p-w,p+w,mid-w*.71,mid+w*.71,tip],[normal]*5,[(0,0),(1,0),(0,.5),(1,.5),(.5,1)],[(0,color,0,1)]*2+[(.62,color,0,1)]*2+[(1,color,0,1)],[0,1,2,1,3,2,2,3,4])
    m.save(MODELS/(kind+'.msh'))
