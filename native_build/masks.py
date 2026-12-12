from get_art import *
jobs=[]
for key,k in [('fern_02','Alpha'),('shrub_03','Alpha'),('potted_plant_01','leaves_alpha')]:
    j=json.loads((CACHE/(key+'.json')).read_text());a=j[k]['1k'];jobs.append((verified,(a.get('png') or a['jpg'],CACHE/(key+'_alpha.png'))))
batch(jobs)
