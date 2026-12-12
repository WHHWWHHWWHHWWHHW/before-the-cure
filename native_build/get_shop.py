from get_art import *
keys=['CashRegister_01','metal_trash_can']
for key in keys:
    fetch('https://api.polyhaven.com/files/'+key,CACHE/(key+'.json'))
    batch(model_jobs(key),6)
