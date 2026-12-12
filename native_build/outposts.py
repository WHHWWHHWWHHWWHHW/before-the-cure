"""Place original roadside shelters on the flattest in-bounds sites off each public route."""
import numpy as np,math
def add_outposts(lots,roads,locations,base,W,H):
    result=[]
    for road,name,key,x,z in locations:
        choices=[]
        for a,b,n,k,width in roads:
            if n!=road:continue
            u=np.subtract(b,a);ln=np.linalg.norm(u)
            if ln<3.:continue
            u/=ln;v=np.array([-u[1],u[0]])
            for sg in [-1,1]:
                front=v*sg;c=(np.array(a)+b)*.5-front*(width*.5+15)
                pts=[c+u*dx+front*dz for dx in [-9,-5,0,5,9] for dz in [-11,-5,0,5,11]]
                ys=[float(base[round(q[1]/H*(base.shape[0]-1)),round(q[0]/W*(base.shape[1]-1))]) for q in pts if 20<q[0]<W-20 and 20<q[1]<H-20]
                if len(ys)<len(pts):continue
                dist=math.dist(c,[x,z]);slope=max(ys)-min(ys)
                choices.append((dist+slope*96,c,front,ys))
        score,c,f,ys=min(choices,key=lambda t:t[0])
        width,depth={'lodge':(13,16),'supply':(13,15),'garage':(14,16),'craft':(10,12),'cafe':(12,14)}[key]
        u=np.array([f[1],-f[0]])
        corners=[(c+u*i*width*.5+f*j*depth*.5).tolist() for i,j in [(-1,-1),(1,-1),(1,1),(-1,1)]]
        id=4000+len(result)
        lots.append({'id':id,'kind':'shelter','preset':key,'yaw':math.atan2(f[0],f[1]),'x':float(c[0]),'z':float(c[1]),'w':width,'d':depth,'sx':1.,'sz':1.,'poly':corners,'area':width*depth,'fill':1.,'pad':round(sum(ys)/len(ys),3),'road':road})
        spot=c+f*(depth*.5+4.6)
        result.append({'name':name,'id':'outpost'+str(id),'site':id,'x':round(float(spot[0]),2),'z':round(float(spot[1]),2)})
    return result
sites=[('State Route 530 Northeast','西部公路驿站','cafe',955,2520),('North Mountain Road','北山林场','lodge',4550,825),('Dans Creek Road','丹斯溪仓库','garage',10570,3180),('Mountain Loop Highway','南峡谷补给站','supply',8100,8090),('Gold Hill Road','金山林屋','craft',10300,7405),('Sauk Prairie Road','河谷牧场','craft',9650,1890)]
