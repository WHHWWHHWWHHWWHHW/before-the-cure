from pathlib import Path
from PIL import Image,ImageDraw
p=Path(__file__).resolve().parents[1]/'native_project'
i=Image.new('RGBA',(512,512),(0,0,0,0));d=ImageDraw.Draw(i)
d.rounded_rectangle((12,12,500,500),radius=99,fill='#243a33')
d.ellipse((113,95,393,373),fill='#c5ad7d')
d.polygon([(54,343),(172,163),(222,222),(278,122),(461,345),(460,423),(51,423)],fill='#415c50')
d.polygon([(90,350),(187,223),(224,269),(287,178),(394,323),(340,296),(293,227),(244,292),(209,265),(169,279)],fill='#d4cead')
d.polygon([(44,360),(166,291),(231,316),(341,278),(466,330),(466,423),(45,423)],fill='#243a33')
d.polygon([(182,425),(282,339),(254,326),(302,301),(283,319),(303,338),(243,421)],fill='#d0b884')
i=i.resize((256,256),Image.Resampling.LANCZOS);i.save(p/'icon.png');i.save(p/'icon.ico',sizes=[(16,16),(24,24),(32,32),(48,48),(64,64),(128,128),(256,256)])
