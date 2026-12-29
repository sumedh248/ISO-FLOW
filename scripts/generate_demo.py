"""Generate intentionally fictional PDF drawings and matching previews."""
from reportlab.pdfgen import canvas
from reportlab.lib.colors import HexColor
import fitz
from pathlib import Path
out=Path(__file__).resolve().parents[1]/'public'
for clean in (False,True):
    stem='cleaned' if clean else 'raw'
    c=canvas.Canvas(str(out/f'{stem}-demo.pdf'),pagesize=(820,580))
    c.setTitle('IsoFlow AI | '+stem+' demonstration drawing')
    c.setStrokeColor(HexColor('#344054'));c.setFillColor(HexColor('#344054'))
    def label(x,y,s,size=9):
        c.setFont('Helvetica',size);c.drawString(x,y,s)
    c.rect(20,20,780,540)
    label(34,539,'ISOFLOW AI  /  PIPING ISOMETRIC',13)
    label(34,522,'DEMO ONLY - NOT FOR CONSTRUCTION',10)
    c.line(20,507,800,507);c.line(580,80,580,507);c.line(20,80,800,80)
    c.setLineWidth(2.4)
    points=[(65,354),(225,262),(225,402),(365,483)]
    for a,b in zip(points,points[1:]):c.line(*a,*b)
    c.line(225,262,432,143);c.line(432,143,432,250);c.line(432,250,520,301)
    c.line(225,322,144,369)
    for x,y in [(225,262),(225,402),(432,143),(432,250)]:
        c.setFillColor(HexColor('#ffffff'));c.circle(x,y,4,stroke=1,fill=1)
    c.setFillColor(HexColor('#344054'));c.setLineWidth(.8)
    for x,y in [(155,302),(225,358),(338,197),(432,204)]:
        c.saveState();c.translate(x,y);c.rotate(30 if x in (155,338) else 90)
        c.line(-8,-5,8,5);c.line(-8,5,8,-5);c.line(-8,-5,-8,5);c.line(8,-5,8,5);c.restoreState()
    offsets=[(82,394),(240,440),(357,159),(466,265)] if clean else [(114,309),(214,370),(326,194),(418,245)]
    for i,(p,q) in enumerate(zip([(155,302),(225,358),(338,197),(432,204)],offsets),1):
        c.line(*p,*q);c.circle(*q,9);label(q[0]-2.5,q[1]-3,str(i),8)
    for a,b,txt in [((69,337),(218,251),'2400'),((244,273),(244,395),'1800'),((239,247),(421,142),'3200')]:
        c.setLineWidth(.5);c.line(*a,*b);label((a[0]+b[0])/2,(a[1]+b[1])/2+7,txt,9)
    label(37,98,'N');c.line(42,114,42,145);c.line(42,145,36,133);c.line(42,145,48,133)
    label(593,481,'BILL OF MATERIALS',11)
    for j,(num,desc,qty) in enumerate([('01','PIPE DN100','3'),('02','ELBOW 90 DEG','2'),('03','TEE DN100','1'),('04','VALVE','2')]):
        y=453-j*26;c.line(590,y-8,789,y-8);label(594,y,num);label(628,y,desc);label(765,y,qty)
    label(593,322,'WELD SCHEDULE',11)
    for j in range(4):
        y=296-j*22;label(594,y,f'W-{j+1:02d}');label(655,y,'SHOP' if j<2 else 'FIELD');c.line(590,y-8,789,y-8)
    label(593,175,'NOTES',11);label(593,155,'Illustrative geometry only.',9);label(593,140,'No DWG data is used.',9)
    c.line(580,20,580,80);c.line(700,20,700,80)
    label(34,58,'DEMONSTRATION LINE / ISO-001',12)
    label(34,38,'Reference drawing - '+('CLEANED SAMPLE' if clean else 'RAW SAMPLE'),10)
    label(593,58,'REVISION');label(593,38,'01' if clean else '00',13);label(712,58,'SHEET');label(712,38,'1 / 1',13)
    c.showPage();c.save()
    with fitz.open(out/f'{stem}-demo.pdf') as doc:doc[0].get_pixmap(matrix=fitz.Matrix(1.5,1.5)).save(out/f'{stem}-demo.png')
