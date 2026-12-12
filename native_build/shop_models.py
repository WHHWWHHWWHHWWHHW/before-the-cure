from materials import *
sizes=json.loads((DATA/'props.json').read_text())
M.update(json.loads((DATA/'materials.json').read_text()))
for k,h in [('CashRegister_01',.42),('metal_trash_can',.77),('WoodenChair_01',.93)]:
    sizes[k.lower()]=art_model(k,h,1)
dump(DATA/'materials.json',M);dump(DATA/'props.json',sizes)
