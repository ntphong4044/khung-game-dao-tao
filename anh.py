"""Lập kế hoạch ảnh rồi tự gắn ảnh vào game. Không cần cài thêm gì.
python anh.py ke <thư mục>    đọc du-lieu.json, ghi ke-anh.json và in danh sách ảnh cần tạo
python anh.py gan <thư mục>   gắn những ảnh đã có trong thư mục vào du-lieu.json (jpg, png, webp, svg đều được)"""
import json,re,sys
from pathlib import Path
import importlib.util
_s=importlib.util.spec_from_file_location('dg',Path(__file__).with_name('dong-goi.py')); _m=importlib.util.module_from_spec(_s); _s.loader.exec_module(_m); kich_thuoc=_m.kich_thuoc
def nguoi_canh(d):
    """(đường dẫn, tên, mô tả, có biểu cảm) của từng người; (đường dẫn, tên, mô tả, trường) của từng nơi."""
    k=d['kieu']; N=[]; C=[]; R=[]
    def ng(p,o,bc): N.append((p,f"{o.get('ten')}, {o.get('vai','')}".strip(', '),o.get('ta',''),bc))
    def no(p,o,t,ten): C.append((p,o.get(ten,''),o.get('ta',''),t))
    if k=='hanh-trinh':
        ng('cuoi.nhanVat',{**d['cuoi']['nhanVat'],'ten':d['cuoi']['ten']},True)
        for i,x in enumerate(d['nhanVat']): ng(f'nhanVat.{i}',x,False)
        for i,x in enumerate(d['chang']):
            no(f'chang.{i}',x,'anhPhong','noi')
            if x['kieu']=='soi-loi': R.append((f'chang.{i}','anh',x.get('noi'),x.get('moTaAnh') or x.get('ta','')))
        no('cuoi',d['cuoi'],'anhPhong','noi')
    elif k=='dieu-tra':
        ng('nguoiGiao',d['nguoiGiao'],True)
        for i,x in enumerate(d['nhanChung']): ng(f'nhanChung.{i}',x,True)
        for i,x in enumerate(d['canh']): R.append((f'canh.{i}','anhCanh',x['ten'],x.get('ta') or 'phải thấy rõ: '+', '.join(v['ten'] for v in x['vat'])))
    elif k=='dieu-hanh':
        ng('quanLy',d['quanLy'],True)
        for i,x in enumerate(d['doi']): ng(f'doi.{i}',x,False)
        for i,x in enumerate(d['viTri']): no(f'viTri.{i}',x,'anhCanh','ten')
    elif k=='dau-tri':
        for i,x in enumerate(d['doiThu']): ng(f'doiThu.{i}',x,True)
        ng('nguoiChoi',d['nguoiChoi'],False)
    elif k=='duong-dai':
        ng('nguoiDan',d['nguoiDan'],True)
        for i,x in enumerate(d['nhanVat']): ng(f'nhanVat.{i}',x,True)
        for i,x in enumerate(d['canh']): no(f'canh.{i}',x,'anhCanh','ten')
    elif k=='soi-loi': R.append(('','anh',d['tieuDe'],d.get('moTaAnh','')))
    def tim(x,p): # khách trong trò Tiếp khách, kể cả khi trò nằm trong game lớn
        if isinstance(x,dict) and x.get('kieu')=='tiep-khach' and 'khach' in x: ng('.'.join(p+['khach']),x['khach'],False)
        for a,b in x.items() if isinstance(x,dict) else enumerate(x) if isinstance(x,list) else (): tim(b,p+[str(a)])
    tim(d,[])
    return N,C,R
def ke(tm):
    d=json.loads((tm/'du-lieu.json').read_text(encoding='utf-8-sig')); N,C,R=nguoi_canh(d); A=[]
    bc=[n for n in N if n[3]]; th=[n for n in N if not n[3]]
    for i in range(0,len(bc),3):
        g=bc[i:i+3]; h=3 if len(g)==3 else 2
        A.append({'file':f'bieu-cam-{i//3+1}','tiLe':'1:1' if h==3 else '3:2','luoi':[3,h],'o':[{'o':[c,r],'cho':p,'truong':t,'ta':f'{ten}. {ta} Nét mặt: {m}'} for r,(p,ten,ta,_) in enumerate(g) for c,(t,m) in enumerate((('vui','hài lòng'),('','bình thường'),('gat','khó chịu')))]})
    if A: # người không cần biểu cảm điền vào hàng còn trống
        a=A[-1]
        while th and len(a['o'])<a['luoi'][0]*a['luoi'][1]:
            p,ten,ta,_=th.pop(0); j=len(a['o']); a['o'].append({'o':[j%3,j//3],'cho':p,'truong':'','ta':f'{ten}. {ta}'})
    for i in range(0,len(th),6):
        g=th[i:i+6]; ti,co,ha=('1:1',1,1) if len(g)==1 else ('16:9',2,1) if len(g)==2 else ('3:2',3,2); A.append({'file':f'chan-dung-{i//6+1}','tiLe':ti,'luoi':[co,ha],'o':[{'o':[j%co,j//co],'cho':p,'truong':'','ta':f'{ten}. {ta}'} for j,(p,ten,ta,_) in enumerate(g)]})
    for i in range(0,len(C),4):
        g=C[i:i+4]; A.append({'file':f'boi-canh-{i//4+1}','tiLe':'16:9','luoi':[2,2],'o':[{'o':[j%2,j//2],'cho':p,'truong':t,'ta':f'{ten}. {ta}'} for j,(p,ten,ta,t) in enumerate(g)]})
    for i,(p,t,ten,ta) in enumerate(R,1): A.append({'file':f'hien-truong-{i}','tiLe':'16:9','luoi':[1,1],'o':[{'o':[0,0],'cho':p,'truong':t,'ta':f'{ten}. {ta}'}]})
    if d['kieu'] in ('dieu-tra','dieu-hanh','dau-tri','duong-dai'): A.append({'file':'anh-bia','tiLe':'16:9','luoi':[1,1],'o':[{'o':[0,0],'cho':'','truong':'anhBia','ta':d['boiCanh']}]})
    (tm/'ke-anh.json').write_text(json.dumps(A,ensure_ascii=False,indent=1),encoding='utf-8')
    print(f'{len(A)} ảnh cần tạo:')
    for a in A:
        print(f"\n{a['file']}  tỉ lệ {a['tiLe']}  lưới {a['luoi'][0]} cột x {a['luoi'][1]} hàng")
        for o in a['o']: print(f"  cột {o['o'][0]+1} hàng {o['o'][1]+1}: {o['ta']}")
        for i in range(len(a['o']),a['luoi'][0]*a['luoi'][1]): print(f"  cột {i%a['luoi'][0]+1} hàng {i//a['luoi'][0]+1}: để nền trơn")
def gan(tm):
    f=tm/'du-lieu.json'; d=json.loads(f.read_text(encoding='utf-8-sig')); thieu=[]; n=0
    for a in json.loads((tm/'ke-anh.json').read_text(encoding='utf-8')):
        t=[p for p in tm.iterdir() if p.stem==a['file'] and p.suffix.lower() in ('.jpg','.jpeg','.png','.webp','.svg')]
        if not t: thieu.append(a['file']); continue
        for o in a['o']:
            x=d
            for b in filter(None,o['cho'].split('.')): x=x[int(b)] if b.isdigit() else x[b]
            v={'anh':t[0].name}
            if a['luoi']!=[1,1]: v['o']=[*o['o'],*a['luoi']]
            if o['truong']=='anh': x['anh']=t[0].name; x['rong'],x['cao']=map(round,kich_thuoc(t[0]))
            elif o['truong']: x[o['truong']]=v
            else: x.update(v)
            n+=1
    f.write_text(json.dumps(d,ensure_ascii=False,indent=1),encoding='utf-8'); print(f'Đã gắn {n} chỗ.'+(' Chưa có ảnh: '+', '.join(thieu) if thieu else ' Đủ ảnh.'))
if __name__=='__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    if len(sys.argv)!=3 or sys.argv[1] not in ('ke','gan'): sys.exit(__doc__)
    {'ke':ke,'gan':gan}[sys.argv[1]](Path(sys.argv[2]))
