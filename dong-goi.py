"""Soát du-lieu.json rồi đóng gói thành game.html mở được ngay, không cần mạng.
Dùng: python dong-goi.py <thư mục chứa du-lieu.json> [thư mục khác...]
Có dòng LỖI thì không tạo game. Sửa du-lieu.json rồi chạy lại, không sửa file trong khung/."""
import base64,html,json,mimetypes,random,re,sys
from pathlib import Path
KHUNG=Path(__file__).with_name('khung')

LON=('hanh-trinh','dieu-tra','dieu-hanh','dau-tri','duong-dai')
MON=('bo-sai','do-don','gap-doi','doi-cau','them-tin')

def tim(o,k):
    if isinstance(o,dict):
        if k in o: yield o
        for b in o.values(): yield from tim(b,k)
    elif isinstance(o,list):
        for b in o: yield from tim(b,k)

def khop(n,cs,co):
    n=n or {}
    return all(a<=cs[i]<=b for i,(a,b) in (n.get('chiSo') or {}).items()) and all(x in co for x in n.get('co') or []) and not any(x in co for x in n.get('khong') or [])

def mo_phong(d,cach,R,buoc=None):
    """Chơi một ván duong-dai. cach: mã một cách chơi, 'bua' chọn bừa, 'truoc-mat' luôn lấy lợi ngay. Luật phải khớp với nguon/kieu/D-duong-dai.js.
    Trả về (thắng?, tên kết, các lựa chọn, tình huống đã gặp, chỉ số cuối)."""
    C={c['id']:c for c in d['chiSo']}; cs={i:c['dau'] for i,c in C.items()}; co=set(); cho=[]; pham=0; di=[]; gap=set(); n=len(d['luot'])
    def cong(doi,k=1):
        for i,v in (doi or {}).items(): cs[i]=max(0,min(C[i].get('lon',100),cs[i]+v*k))
    def hen(ds,i,k=1): cho.extend((i+h['sau'],h,k) for h in ds or [])
    def den(i,het=False):
        o=sorted([x for x in cho if het or x[0]==i],key=lambda x:x[0]); cho[:]=[x for x in cho if not(het or x[0]==i)]
        for _,h,k in o:
            if not khop(h.get('neu'),cs,co) or ('may' in h and R.random()>=h['may']): continue
            cong(h.get('doi'),k); co.update(h.get('co') or [])
    def thua(): return next((c for c in C.values() if c.get('thua') and cs[c['id']]<=0),None)
    def ngay(doi): return sum(v/C[i].get('lon',100) for i,v in (doi or {}).items() if not C[i].get('an'))
    def xong(c): return False,'thua:'+c['id'],di,gap,dict(cs)
    for i,u in enumerate(d['luot']):
        if i: cong(d.get('troiLuot'))
        den(i)
        if thua(): return xong(thua())
        if u.get('tro'):
            cong(u.get('troDuoc') if cach not in('bua',) or R.random()<.5 else u.get('troMat'))
            if thua(): return xong(thua())
        m,t=next((m,t) for m,t in enumerate(u['tinhHuong']) if khop(t.get('neu'),cs,co)); gap.add((i,m))
        if t.get('chia'):
            K=t['chia']; X=K['cho']; a={x['id']:0 for x in X}
            if buoc: a.update(buoc[i])
            elif cach in (K.get('mau') or {}): a.update(K['mau'][cach])
            else:
                for _ in range(K['tong']):
                    v=[x for x in X if a[x['id']]<x.get('max',K['tong'])]; a[(max(v,key=lambda x:ngay(x.get('doi'))) if cach=='truoc-mat' else R.choice(v))['id']]+=1
            di.append(tuple(a.items()))
            for x in X:
                k=a[x['id']]; c=x.get('can')
                if k:
                    cong(x.get('doi'),k)
                    if not c or k>=c['it']: hen(x.get('hau'),i,k)
                if c and k<c['it']: cong(c.get('doi')); hen(c.get('hau'),i)
                if c and k>=c['it']: co.update(c.get('co') or [])
        else:
            v=[x for x in t['chon'] if khop(x.get('neu'),cs,co)]
            x=t['chon'][buoc[i]] if buoc else R.choice(v) if cach=='bua' else max(v,key=lambda x:ngay(x.get('doi'))) if cach=='truoc-mat' else next((x for x in v if cach in (x.get('cach') or [])),None) or R.choice(v)
            di.append(x['t']); cong(x.get('doi')); co.update(x.get('co') or []); pham+=bool(x.get('pham')); hen(x.get('hau'),i)
        if thua(): return xong(thua())
    i=n; den(n,True)
    if thua(): return xong(thua())
    k=next(k for k in d['ket'] if khop(k.get('neu'),cs,co)); tot=k['loai']=='tot'
    if tot and pham>=d.get('gioiHanPham',1): return False,'vuotRanh',di,gap,dict(cs)
    return tot,k['tieu'],di,gap,dict(cs)

def can_bang(d,loi,nhac):
    """Cho máy chơi nhiều ván để bắt game lệch: mẹo tham vẫn thắng, chỉ có một đường thắng, kết thúc không bao giờ tới."""
    R=random.Random(7); N=400; ds=d['cach']; kq={}
    for c in [x['id'] for x in ds]+['truoc-mat']: kq[c]=[mo_phong(d,c,R) for _ in range(N)]
    kq['bua']=[mo_phong(d,'bua',R) for _ in range(4000)]
    tl={c:sum(v[0] for v in k)/len(k) for c,k in kq.items()}
    print('  cân bằng (máy chơi thử): '+', '.join(f'{c} thắng {round(t*100)}%' for c,t in tl.items()))
    for x in ds:
        t=tl[x['id']]
        if x.get('thang') and t<.7: loi.append(f'cách chơi "{x["ten"]}" đáng lẽ về đích tốt nhưng mới thắng {t:.0%}, cần từ 70%')
        if not x.get('thang') and t>.15: loi.append(f'cách chơi "{x["ten"]}" là thói quen cần sửa mà vẫn thắng {t:.0%}, tối đa 15%')
    if tl['truoc-mat']>.15: loi.append(f'luôn chọn thứ lợi ngay trước mắt vẫn thắng {tl["truoc-mat"]:.0%}, tối đa 15%. Cho lựa chọn đó hậu quả về sau')
    if tl['bua']>.5: loi.append(f'bấm bừa cũng thắng {tl["bua"]:.0%}, tối đa 50%')
    if tl['bua']<.02: nhac.append(f'chọn ngẫu nhiên gần như không bao giờ thắng ({tl["bua"]:.1%}), có thể quá khó')
    tot=[x['id'] for x in ds if x.get('thang')]
    for i,a in enumerate(tot):
        for b in tot[i+1:]:
            p,q=kq[a][0][2],kq[b][0][2]; k=sum(x!=y for x,y in zip(p,q))
            if k<len(d['luot'])/3: loi.append(f'hai cách thắng "{a}" và "{b}" chỉ khác nhau {k} lượt, thực ra là một')
    ra=[v for k in kq.values() for v in k]; toi={v[1] for v in ra}; gap=set().union(*(v[3] for v in ra))
    for k in d['ket']:
        if k['tieu'] not in toi: loi.append(f'kết thúc "{k["tieu"]}" không ván nào tới được')
    for i,u in enumerate(d['luot']):
        for m,t in enumerate(u['tinhHuong']):
            if (i,m) not in gap: loi.append(f'lượt {i+1}: tình huống "{t["ten"]}" không ván nào gặp')

def soat(d,tm):
    loi,nhac=[],[]
    def can(o,ks,cho):
        for k in ks:
            if not isinstance(o,dict) or o.get(k) in (None,'',[]): loi.append(f'{cho}: thiếu "{k}"')
    def dai(s,n,cho):
        if isinstance(s,str) and len(s)>n: nhac.append(f'{cho}: dài {len(s)} ký tự, nên dưới {n}')
    def quy(o,cho): can(o,['ten','muc','cau'],cho); dai(o.get('cau'),140,cho+' câu quy định')
    def ds(k,it):
        v=d.get(k)
        if not isinstance(v,list) or not v: loi.append(f'thiếu danh sách "{k}"'); return []
        if len(v)<it: nhac.append(f'"{k}" mới có {len(v)}, nên có ít nhất {it}')
        if d.get('moiLuot',0)>len(v): loi.append(f'moiLuot lớn hơn số mục trong "{k}"')
        return v
    def trung(v,k,cho):
        x=[i.get(k) for i in v]
        for a in {a for a in x if x.count(a)>1}: loi.append(f'{cho}: "{k}" bị trùng: {a}')
    def nho(x,c,link='#soat'):
        if x.get('kieu') in LON: loi.append(c+': không lồng game lớn vào game lớn'); return
        a,b=soat({'nguon':d.get('nguon'),**x},tm); loi.extend(f'{c}: {t}' for t in a); nhac.extend(f'{c}: {t}'.replace('#soat',link) for t in b)
    def ketq():
        for z in ('tot','xau'): can((d.get('ket') or {}).get(z),['tieu','t'],f'ket.{z}')
    def lua(q,c,n=(2,3,4)):
        z=q.get('chon') or []
        if len(z) not in n or sum(bool(t.get('dung')) for t in z)!=1: loi.append(f'{c}: cần {n[0]} tới {n[-1]} lựa chọn, đúng một cái "dung": true')
        for t in z: can(t,['t','vi'],c); dai(t.get('t'),75,c+' lựa chọn')
        return bool(z) and bool(max(z,key=lambda t:len(t.get('t',''))).get('dung'))
    def doan(ds):
        if len(ds)>3 and sum(ds)>len(ds)*.6: nhac.append(f'{sum(ds)}/{len(ds)} câu có đáp án đúng dài nhất, dễ đoán. Viết các lựa chọn dài ngang nhau')
    can(d,['kieu','tieuDe','boiCanh','nguon'],'đầu file'); dai(d.get('tieuDe'),45,'tieuDe'); dai(d.get('boiCanh'),190,'boiCanh')
    k=d.get('kieu')
    if k=='soi-loi':
        can(d,['anh','rong','cao','loi'],'đầu file'); v=ds('loi',5)+(d.get('nhieu') or []); trung(v,'id','soi-loi')
        if len(d.get('nhieu') or [])<3: nhac.append('nên có ít nhất 3 chỗ đúng quy định trong "nhieu", không thì chỉ cần chạm bừa')
        for i in v:
            c=f'vật "{i.get("id")}"'; quy(i,c); can(i,['id','thay'],c)
            if not all(isinstance(i.get(z),(int,float)) for z in 'xywh'): loi.append(c+': x, y, w, h phải là số phần trăm'); continue
            if i['x']<0 or i['y']<0 or i['w']<=0 or i['h']<=0 or i['x']+i['w']>100 or i['y']+i['h']>100: loi.append(c+': khung nằm ngoài ảnh')
        for a in range(len(v)):
            for b in v[a+1:]:
                try:
                    p=v[a]; w=min(p['x']+p['w'],b['x']+b['w'])-max(p['x'],b['x']); h=min(p['y']+p['h'],b['y']+b['h'])-max(p['y'],b['y'])
                    if w>0 and h>0 and w*h>.4*min(p['w']*p['h'],b['w']*b['h']): nhac.append(f'hai khung "{p["id"]}" và "{b["id"]}" đè lên nhau nhiều')
                except KeyError: pass
        nhac.append('soi-loi: phải mở game.html#soat và nhìn từng khung xem có ôm đúng vật trong ảnh')
    elif k=='trac-nghiem':
        v=ds('cauHoi',5); lo=0
        for n,q in enumerate(v,1):
            c=f'câu {n}'; quy(q,c); can(q,['canh','chon'],c); dai(q.get('canh'),170,c); ch=q.get('chon') or []
            if len(ch) not in (2,3,4): loi.append(c+': cần 2 tới 4 lựa chọn')
            if sum(bool(x.get('dung')) for x in ch)!=1: loi.append(c+': phải có đúng một lựa chọn "dung": true')
            for x in ch: can(x,['t','vi'],c); dai(x.get('t'),75,c+' lựa chọn')
            if ch and max(ch,key=lambda x:len(x.get('t','')) ).get('dung'): lo+=1
        if len(v)>3 and lo>len(v)*.6: nhac.append(f'{lo}/{len(v)} câu có đáp án đúng dài nhất, người chơi đoán được. Viết các lựa chọn dài ngang nhau')
    elif k=='duyet-nhanh':
        can(d.get('nhan'),['trai','phai'],'nhan'); v=ds('the',8)
        for n,t in enumerate(v,1):
            c=f'hồ sơ {n}'; quy(t,c); can(t,['noiDung','hauQua'],c); dai(t.get('noiDung'),70,c)
            if t.get('dung') not in ('trai','phai'): loi.append(c+': "dung" phải là "trai" hoặc "phai"')
            if any(not isinstance(r,list) or len(r)!=2 for r in t.get('chiTiet') or []): loi.append(c+': mỗi dòng chiTiet là ["nhãn","giá trị"]')
        p=sum(t.get('dung')=='phai' for t in v)
        if v and not .25<=p/len(v)<=.75: nhac.append('một bên chiếm quá nhiều, vuốt một chiều cũng đạt')
    elif k=='tiep-khach':
        can(d.get('khach'),['ten'],'khach'); N=d.get('nut') or {}; K=d.get('ket') or {}
        if not N or not K: loi.append('cần có "nut" và "ket"')
        if d.get('batDau') not in N: loi.append('batDau không trỏ tới nút nào')
        if set(N)&set(K): loi.append('nut và ket trùng tên: '+', '.join(set(N)&set(K)))
        for i,n in N.items():
            can(n,['loi','chon'],f'nút {i}'); dai(n.get('loi'),150,f'nút {i}'); ch=n.get('chon') or []
            if len(ch) not in (2,3): loi.append(f'nút {i}: cần 2 hoặc 3 cách đáp')
            if not any(x.get('dung') for x in ch): loi.append(f'nút {i}: không có cách đáp đúng')
            if ch and all(x.get('dung') for x in ch): loi.append(f'nút {i}: cách đáp nào cũng đúng')
            for x in ch:
                can(x,['t','toi','muc','cau']+([] if x.get('dung') else ['ten']),f'nút {i}'); dai(x.get('t'),100,f'nút {i} cách đáp')
                if x.get('toi') not in N and x.get('toi') not in K: loi.append(f'nút {i}: "toi": {x.get("toi")} không tồn tại')
        for i,x in K.items():
            can(x,['loai','tieu','t'],f'kết {i}')
            if x.get('loai') not in ('tot','xau'): loi.append(f'kết {i}: loai phải là "tot" hoặc "xau"')
        if not any(x.get('loai')=='tot' for x in K.values()): loi.append('không có kết "tot"')
        if not loi:
            thay,vong=set(),[]
            def di(i,duong):
                if i in duong: vong.append(i); return
                if i in thay: return
                thay.add(i)
                for x in N.get(i,{}).get('chon',[]): di(x['toi'],duong|{i})
            di(d['batDau'],frozenset())
            if vong: loi.append('hội thoại đi vòng tròn ở nút: '+', '.join(vong))
            for i in (set(N)|set(K))-thay: nhac.append(f'"{i}" không bao giờ tới được')
            def dung(i): return i in K and K[i]['loai']=='tot' or i in N and any(x.get('dung') and dung(x['toi']) for x in N[i]['chon'])
            if not vong and not dung(d['batDau']): loi.append('đáp đúng hết vẫn không tới được kết "tot"')
    elif k=='sap-xep':
        for n,q in enumerate(ds('quyTrinh',2),1):
            c=f'quy trình {n}'; can(q,['ten','muc','cau','buoc'],c); bs=q.get('buoc') or []; trung(bs,'t',c)
            if not 3<=len(bs)<=6: loi.append(c+': cần 3 tới 6 bước')
            for j,x in enumerate(bs):
                can(x,['t'],c); dai(x.get('t'),60,c)
                if j and not x.get('som'): nhac.append(f'{c}, bước {j+1}: nên có "som" nói hậu quả khi làm quá sớm')
    elif k=='phan-loai':
        nh=ds('nhom',2); ids=[x.get('id') for x in nh]; trung(nh,'id','nhom'); mo=ds('mon',8)
        if not 2<=len(nh)<=4: loi.append('cần 2 tới 4 nhóm')
        for x in nh: can(x,['id','ten'],'nhom'); dai(x.get('ten'),22,'tên nhóm')
        for n,x in enumerate(mo,1):
            c=f'món {n}'; quy(x,c); can(x,['t','hauQua'],c); dai(x.get('t'),60,c)
            if x.get('nhom') not in ids: loi.append(c+': nhom không tồn tại')
        for i in ids:
            if not any(x.get('nhom')==i for x in mo): loi.append(f'nhóm {i} không có món nào')
    elif k=='ghep-cap':
        v=ds('cap',6); can(d,['cotA','cotB'],'ghep-cap (tên hai cột, ví dụ "Tình huống" và "Cách xử lý")'); dai(d.get('cotA'),24,'cotA'); dai(d.get('cotB'),24,'cotB'); trung(v,'id','cap'); trung(v,'a','cap'); trung(v,'b','cap')
        if (d.get('moiLuot') or len(v))%4==1: loi.append('số cặp chia 4 dư 1, màn cuối chỉ còn một cặp. Thêm hoặc bớt một cặp')
        for n,x in enumerate(v,1): c=f'cặp {n}'; quy(x,c); can(x,['id','a','b'],c); dai(x.get('a'),45,c); dai(x.get('b'),45,c)
    elif k=='con-so':
        for n,x in enumerate(ds('so',5),1):
            c=f'con số {n}'; quy(x,c); can(x,['hoi','donVi'],c); dai(x.get('hoi'),110,c)
            try:
                b=x.get('buoc',1)
                if not x['nho']<=x['dung']<=x['lon']: loi.append(c+': đáp án nằm ngoài khoảng')
                if abs((x['dung']-x['nho'])/b-round((x['dung']-x['nho'])/b))>1e-6: loi.append(c+': bước nhảy không tới được đáp án')
                if (x['lon']-x['nho'])/b<2: loi.append(c+': khoảng nho đến lon phải rộng ít nhất hai bước')
                elif (x['lon']-x['nho'])/b<8: nhac.append(c+': khoảng quá hẹp, dễ đoán')
                if x['dung'] in (x['nho'],x['lon']): nhac.append(c+': đáp án nằm ngay đầu mút')
            except (KeyError,TypeError,ZeroDivisionError): loi.append(c+': nho, lon, dung, buoc phải là số')
    elif k=='hanh-trinh':
        can(d,['noi','nguoiToi','moDau','nhanVat','chang','cuoi'],'đầu file'); can(d.get('nguoiToi'),['ten','moc'],'nguoiToi'); can(d.get('moDau'),['ai','t'],'moDau')
        if not 3<=len((d.get('nguoiToi') or {}).get('moc') or [])<=4: loi.append('nguoiToi.moc: cần 3 hoặc 4 mốc')
        if len(d.get('nhanVat') or [])!=2: loi.append('nhanVat: cần đúng 2 vai để chọn')
        for x in d.get('nhanVat') or []: can(x,['ten','vai'],'nhanVat')
        ch=d.get('chang') or []; C=d.get('cuoi') or {}
        if not 3<=len(ch)<=8: loi.append('cần 3 tới 8 chặng')
        if len({x.get('kieu') for x in ch})<min(3,len(ch)): nhac.append('các chặng lặp lại một trò quá nhiều, nên có ít nhất 3 trò khác nhau')
        for n,x in enumerate(ch,1):
            c=f'chặng {n}'; can(x,['noi','thuong'],c); can(x.get('thuong'),['ten','loai'],c+' thuong'); dai(x.get('noi'),18,c+' tên phòng')
            if (x.get('thuong') or {}).get('loai') not in MON: loi.append(c+': thuong.loai phải là một trong '+', '.join(MON))
            nho(x,c,f'#soat{n}')
        can(C,['ten','gioiThieu','noi','chao','toiSom','khen','che','ket','cauHoi'],'cuoi')
        for z in ('tot','xau'): can((C.get('ket') or {}).get(z),['tieu','t'],f'cuoi.ket.{z}')
        ky={i.get('muc') for x in ch for i in tim(x,'muc')}
        for n,q in enumerate(C.get('cauHoi') or [],1):
            c=f'câu màn cuối {n}'; quy(q,c); can(q,['hoi','chon'],c); dai(q.get('hoi'),130,c); z=q.get('chon') or []
            if q.get('do') not in (1,2,3): loi.append(c+': "do" phải là 1, 2 hoặc 3')
            if len(z)!=3 or sum(bool(t.get('dung')) for t in z)!=1: loi.append(c+': cần 3 lựa chọn, đúng một cái "dung": true')
            for t in z: can(t,['t','vi'],c); dai(t.get('t'),75,c+' lựa chọn')
            if q.get('muc') not in ky: nhac.append(c+f': mục {q.get("muc")} chưa xuất hiện ở chặng nào, người chơi chưa được học')
        z=C.get('cauHoi') or []; lo=sum(bool(max(q['chon'],key=lambda t:len(t.get('t',''))).get('dung')) for q in z if q.get('chon'))
        if z and lo>len(z)*.6: nhac.append(f'màn cuối: {lo}/{len(z)} câu có đáp án đúng dài nhất, dễ đoán')
        for m in (1,2,3):
            if sum(q.get('do')==m for q in z)<4: loi.append(f'màn cuối: độ khó {m} cần ít nhất 4 câu')
    elif k=='dieu-tra':
        can(d,['nguoiGiao','vuViec','canh','nhanChung','ketLuan'],'đầu file'); can(d.get('nguoiGiao'),['ten','vai','loi'],'nguoiGiao'); ketq(); C=ds('canh',2); N=ds('nhanChung',2); Q=ds('ketLuan',3)
        dai(d.get('vuViec'),170,'vuViec'); V=[v for c in C for v in c.get('vat') or []]; co=[v.get('id') for v in V if v.get('giu')]; trung(C,'id','canh'); trung(N,'id','nhanChung')
        for c in C:
            z='cảnh "%s"'%c.get('ten'); can(c,['id','ten','vat'],z)
            if not c.get('anhCanh'): nhac.append(z+': chưa có anhCanh, đang dùng hình vẽ tạm')
            if c.get('tro'): nho(c['tro'],z+' mở khóa')
            if len([v for v in c.get('vat') or [] if not v.get('giu')])<2: nhac.append(z+': nên có ít nhất 2 thứ không liên quan để người chơi phải suy nghĩ')
            for v in c.get('vat') or []:
                y=f'{z}, vật "{v.get("id")}"'; quy(v,y); can(v,['id','thay','vi'],y); dai(v.get('ten'),34,y+' tên')
                if not all(isinstance(v.get(i),(int,float)) for i in 'xywh') or v['x']<0 or v['y']<0 or v['x']+v['w']>100 or v['y']+v['h']>100: loi.append(y+': x, y, w, h phải là phần trăm và nằm trong ảnh')
        ids=list(co); them=[]
        for n in N:
            z=f'nhân chứng {n.get("ten")}'; can(n,['id','ten','vai','chao','khai'],z); kh=n.get('khai') or []
            if len(kh)<2: nhac.append(z+': nên có ít nhất 2 lời khai, trong đó có câu thật')
            if not any(x.get('sai') for x in kh): nhac.append(z+': không có lời khai nào sai. Tài liệu có lời khai mâu thuẫn thì thêm, không có thì để nguyên, đừng bịa cho người có thật')
            for x in kh:
                can(x,['id','t'],z); dai(x.get('t'),120,z+' lời khai')
                if x.get('sai'):
                    quy(x['sai'],z); can(x['sai'],['bang','vi','lo'],z); lo=x['sai'].get('lo') or {}; can(lo,['t'],z+' lo')
                    if lo.get('id'): can(lo,['ten'],z+' lo'); them.append(lo['id'])
        trung([{'id':i} for i in ids+them],'id','bằng chứng'); trung([x for n in N for x in n.get('khai') or []],'id','lời khai')
        # phải bắt được mọi mâu thuẫn bằng thứ đã có
        co_=set(ids); cho=[x['sai'] for n in N for x in n.get('khai') or [] if x.get('sai')]
        while True:
            duoc=[x for x in cho if set(x.get('bang') or [])&co_]
            if not duoc: break
            for x in duoc: cho.remove(x); (x.get('lo') or {}).get('id') and co_.add(x['lo']['id'])
        for x in cho: loi.append(f'lời khai sai "{x.get("ten")}": không có bằng chứng nào bắt được')
        dn=[]
        for n,q in enumerate(Q,1):
            z=f'kết luận {n}'; quy(q,z); can(q,['hoi','bang'],z); dn.append(lua(q,z))
            for i in q.get('bang') or []:
                if i not in set(ids+them): loi.append(f'{z}: bằng chứng "{i}" không tồn tại hoặc không được giữ')
        doan(dn)
        for i in set(ids)-{i for q in Q for i in q.get('bang') or []}-{i for n in N for x in n.get('khai') or [] if x.get('sai') for i in x['sai'].get('bang') or []}: nhac.append(f'bằng chứng "{i}" không dùng vào việc gì')
        nhac.append('dieu-tra: phải mở game.html#soat1, #soat2... và nhìn từng khung xem có ôm đúng vật trong ảnh')
    elif k=='dieu-hanh':
        can(d,['quanLy','chiSo','nhom','doi','viTri','ca','suCo','nangCap'],'đầu file'); can(d.get('quanLy'),['ten','vai','loi'],'quanLy'); ketq()
        CS=ds('chiSo',2); NH=ds('nhom',3); DO=ds('doi',3); VT=ds('viTri',4); CA=ds('ca',3); SC=ds('suCo',12); NC=ds('nangCap',3); I=lambda v:{x.get('id') for x in v}
        for v,t in ((CS,'chiSo'),(NH,'nhom'),(DO,'doi'),(VT,'viTri'),(SC,'suCo')): trung(v,'id',t)
        if not 2<=len(CS)<=3: loi.append('chiSo: cần 2 hoặc 3 chỉ số')
        if not 3<=len(DO)<=5: loi.append('doi: cần 3 tới 5 người')
        if len(VT) not in (4,6): loi.append('viTri: cần 4 hoặc 6 khu vực')
        for x in CS: can(x,['id','ten'],'chiSo'); dai(x.get('ten'),12,'tên chỉ số')
        for x in DO:
            can(x,['id','ten','vai','gioi'],'doi')
            for g in x.get('gioi') or []:
                if g not in I(NH): loi.append(f'{x.get("ten")}: nhóm "{g}" không tồn tại')
        for x in VT: can(x,['id','ten'],'viTri'); dai(x.get('ten'),16,'tên khu vực')
        for x in NC:
            can(x,['ten','loai'],'nangCap')
            if x.get('loai') not in ('nhanh','cham','do','hoi','da-nang'): loi.append('nangCap.loai phải là nhanh, cham, do, hoi hoặc da-nang')
        dn=[]
        for x in SC:
            z=f'sự cố "{x.get("ten")}"'; can(x,['id','viTri','ten','t','nhom','mat','duoc','buoc'],z); dai(x.get('ten'),30,z+' tên'); dai(x.get('t'),150,z)
            if x.get('viTri') not in I(VT): loi.append(z+': viTri không tồn tại')
            if x.get('nhom') not in I(NH): loi.append(z+': nhom không tồn tại')
            elif not any(x['nhom'] in (n.get('gioi') or []) for n in DO): loi.append(z+': không ai trong đội giỏi nhóm này')
            for a,b,dau in (('mat',x.get('mat') or {},-1),('duoc',x.get('duoc') or {},1)):
                for i,n in b.items():
                    if i not in I(CS): loi.append(f'{z}: {a} có chỉ số lạ "{i}"')
                    elif n*dau<=0: loi.append(f'{z}: {a} phải là số '+('âm' if dau<0 else 'dương'))
            for n,q in enumerate(x.get('buoc') or [],1): quy(q,z); dn.append(lua(q,f'{z} bước {n}'))
        doan(dn); dung=[]
        for n,c in enumerate(CA,1):
            can(c,['ten','t','suCo'],f'ca {n}'); dung+=c.get('suCo') or []
            if not 3<=len(c.get('suCo') or [])<=9: loi.append(f'ca {n}: cần 3 tới 9 sự cố')
            if c.get('tro'):
                nho(c['tro'],f'ca {n} thử thách')
        for i in set(dung)-I(SC): loi.append(f'ca dùng sự cố không tồn tại: {i}')
        for i in I(SC)-set(dung): nhac.append(f'sự cố "{i}" không nằm trong ca nào')
    elif k=='dau-tri':
        can(d,['nguoiChoi','the','doiThu','duong'],'đầu file'); can(d.get('nguoiChoi'),['ten','vai','loi'],'nguoiChoi'); ketq(); TH=ds('the',8); DT=ds('doiThu',4); DU=ds('duong',5)
        trung(TH,'id','the'); trung(DT,'id','doiThu'); it={x.get('id') for x in TH}; co={x.get('id') for x in TH if x.get('co')}
        if len(co)<5: loi.append('cần ít nhất 5 thẻ có sẵn ("co": true)')
        for x in TH:
            z=f'thẻ "{x.get("ten")}"'; quy(x,z); can(x,['id','t'],z); dai(x.get('t'),95,z); dai(x.get('ten'),26,z+' tên')
            if x.get('gia',1) not in (1,2): loi.append(z+': gia phải là 1 hoặc 2')
        for x in DT:
            z=f'đối thủ {x.get("ten")}'; can(x,['id','ten','vai','mau','chao','thua','cau'],z)
            for q in x.get('cau') or []:
                quy(q,z); can(q,['t','the','vi'],z); dai(q.get('t'),130,z+' câu nói')
                for i in q.get('the') or []:
                    if i not in it: loi.append(f'{z}: thẻ "{i}" không tồn tại')
            if sum(bool(set(q.get('the') or [])&co) for q in x.get('cau') or [])<3: loi.append(z+': cần ít nhất 3 câu trả lời được bằng thẻ có sẵn')
        for x in TH:
            if not any(x.get('id') in (q.get('the') or []) for k_ in DT for q in k_.get('cau') or []): nhac.append(f'thẻ "{x.get("ten")}" không trả lời được câu nào')
        for n,h in enumerate(DU,1):
            if not isinstance(h,list) or not 1<=len(h)<=3: loi.append(f'chặng {n}: cần 1 tới 3 ngả'); continue
            for x in h:
                if x.get('loai') not in ('dau','nghi','luyen','hoc','tro'): loi.append(f'chặng {n}: loai không hợp lệ')
                if x.get('loai')=='dau' and x.get('doiThu') not in {i.get('id') for i in DT}: loi.append(f'chặng {n}: doiThu không tồn tại')
                if x.get('loai')=='tro':
                    if x.get('tro'): nho(x['tro'],f'chặng {n} thử thách')
                    else: loi.append(f'chặng {n}: thiếu "tro"')
        if DU and not (len(DU[-1])==1 and DU[-1][0].get('loai')=='dau'): loi.append('chặng cuối phải là một trận đấu duy nhất')
    elif k=='duong-dai':
        can(d,['nguoiDan','donViLuot','chiSo','cach','canh','nhanVat','luot','ket','vuotRanh'],'đầu file'); can(d.get('nguoiDan'),['ten','vai','loi'],'nguoiDan'); can(d.get('vuotRanh'),['tieu','t'],'vuotRanh')
        CS=ds('chiSo',3); CH=ds('cach',3); CN=ds('canh',2); NV=ds('nhanVat',2); LU=ds('luot',6); KT=ds('ket',4); I=lambda v:{x.get('id') for x in v}; da=len(loi)
        for v,t in ((CS,'chiSo'),(CH,'cach'),(CN,'canh'),(NV,'nhanVat')): trung(v,'id',t)
        if not 2<=len(CS)<=5: loi.append('chiSo: cần 2 tới 5 chỉ số')
        if sum(not c.get('an') for c in CS)>4: loi.append('chiSo: tối đa 4 chỉ số hiện ra')
        if len(LU)>12: loi.append('luot: tối đa 12 lượt')
        if not any(c.get('an') for c in CS): nhac.append('chưa có chỉ số ẩn ("an": true). Thứ người ta hay bỏ quên nên để ẩn')
        for c in CS:
            can(c,['id','ten','dau'],'chiSo'); dai(c.get('ten'),20,'tên chỉ số')
            if c.get('thua'): can(c.get('ketThua'),['tieu','t'],f'chỉ số "{c.get("ten")}" có thua nên cần ketThua')
        for x in CH: can(x,['id','ten'],'cach')
        if sum(bool(x.get('thang')) for x in CH)<2: loi.append('cach: cần ít nhất 2 cách có "thang": true, để không chỉ có một đáp án')
        if all(x.get('thang') for x in CH): loi.append('cach: cần ít nhất 1 cách là thói quen cần sửa (không có "thang")')
        CO=set(); HOI=[]
        def dk(n,z):
            if not n: return
            for i,g in (n.get('chiSo') or {}).items():
                if i not in I(CS): loi.append(f'{z}: neu có chỉ số lạ "{i}"')
                if not(isinstance(g,list) and len(g)==2 and g[0]<=g[1]): loi.append(f'{z}: neu.chiSo phải là [từ, đến]')
            HOI.extend((c,z) for c in (n.get('co') or [])+(n.get('khong') or []))
        def doi(o,z):
            for i,v in (o or {}).items():
                if i not in I(CS): loi.append(f'{z}: chỉ số lạ "{i}"')
                elif not isinstance(v,int): loi.append(f'{z}: thay đổi phải là số nguyên')
        def hau(v,z):
            for h in v or []:
                can(h,['sau','tin'],z+' hau'); doi(h.get('doi'),z); dk(h.get('neu'),z); CO.update(h.get('co') or []); dai(h.get('tin'),190,z+' tin')
                if not isinstance(h.get('sau'),int) or h['sau']<1: loi.append(z+': sau phải từ 1 lượt trở lên')
                if 'may' in h and not 0<h['may']<1: loi.append(z+': may phải nằm giữa 0 và 1')
        doi(d.get('troiLuot'),'troiLuot')
        for n,u in enumerate(LU,1):
            can(u,['tinhHuong'],f'lượt {n}'); TT=u.get('tinhHuong') or []
            if u.get('tro'): nho(u['tro'],f'lượt {n} thử thách'); doi(u.get('troDuoc'),f'lượt {n}'); doi(u.get('troMat'),f'lượt {n}')
            if TT and TT[-1].get('neu'): loi.append(f'lượt {n}: tình huống cuối danh sách phải không có "neu", để lúc nào cũng có việc xảy ra')
            for t in TT:
                z=f'lượt {n} "{t.get("ten")}"'; can(t,['ten','t','canh'],z); dk(t.get('neu'),z); dai(t.get('t'),260,z); dai(t.get('loi'),170,z+' lời nói')
                if t.get('canh') not in I(CN): loi.append(z+': canh không tồn tại')
                if t.get('nguoi') and t['nguoi'] not in I(NV): loi.append(z+': nguoi không tồn tại')
                if t.get('chia'):
                    K=t['chia']; X=K.get('cho') or []; can(K,['tong','donVi','cho','mau'],z+' chia'); can(t,['dap','vi'],z); trung(X,'id',z)
                    if not 2<=len(X)<=5: loi.append(z+': chia cho 2 tới 5 chỗ')
                    if sum(x.get('max',K.get('tong') or 0) for x in X)<(K.get('tong') or 0): loi.append(z+': tổng max nhỏ hơn số phải chia, không bao giờ chia hết')
                    for x in X:
                        can(x,['id','ten','t'],z); doi(x.get('doi'),z); hau(x.get('hau'),z); c=x.get('can')
                        if c: can(c,['it'],z+' can'); doi(c.get('doi'),z); hau(c.get('hau'),z); CO.update(c.get('co') or [])
                    for h in CH:
                        a=(K.get('mau') or {}).get(h.get('id'))
                        if not a: loi.append(f'{z}: chia.mau thiếu cách "{h.get("id")}"')
                        elif set(a)-I(X) or sum(a.values())!=K.get('tong') or any(a.get(x['id'],0)>x.get('max',99) for x in X): loi.append(f'{z}: chia.mau "{h["id"]}" sai tên hoặc tổng khác {K.get("tong")}')
                else:
                    O=t.get('chon') or []
                    if not 2<=len(O)<=4 or sum(not x.get('neu') for x in O)<2: loi.append(z+': cần 2 tới 4 lựa chọn, ít nhất 2 cái không kèm "neu"')
                    for x in O:
                        can(x,['t','dap','vi'],z); dai(x.get('t'),95,z+' lựa chọn'); doi(x.get('doi'),z); dk(x.get('neu'),z); hau(x.get('hau'),z); CO.update(x.get('co') or [])
                        if 'dung' in x: loi.append(z+': game này không có "dung". Dùng "pham" cho lằn ranh cứng')
                        if x.get('pham'): quy(x['pham'],z+' pham')
                        for h in x.get('cach') or []:
                            if h not in I(CH): loi.append(f'{z}: cách lạ "{h}"')
                    for h in CH:
                        if not any(h.get('id') in (x.get('cach') or []) for x in O): nhac.append(f'{z}: không lựa chọn nào thuộc cách "{h.get("id")}", máy sẽ chọn bừa')
        for x in KT:
            can(x,['loai','tieu','t'],'ket'); dk(x.get('neu'),'ket')
            if x.get('loai') not in ('tot','xau'): loi.append('ket.loai phải là tot hoặc xau')
        if KT and KT[-1].get('neu'): loi.append('ket: kết thúc cuối danh sách phải không có "neu"')
        if sum(x.get('loai')=='tot' for x in KT)<2: loi.append('ket: cần ít nhất 2 kết thúc "tot" khác nhau')
        for c,z in HOI:
            if c not in CO: loi.append(f'{z}: hỏi cờ "{c}" nhưng không chỗ nào đặt cờ này')
        if d.get('camKet'): can(d['camKet'],['hoi','goiY'],'camKet')
        if len(loi)==da and LU: can_bang(d,loi,nhac)
    else: loi.append(f'kieu "{k}" không có trong khung')
    def anh(o):
        if isinstance(o,dict):
            for a,b in o.items():
                if a=='anh':
                    if not isinstance(b,str) or not (tm/b).is_file(): loi.append(f'không thấy ảnh {b}')
                    elif (tm/b).stat().st_size>1.5e6: nhac.append(f'ảnh {b} nặng {(tm/b).stat().st_size/1e6:.1f} MB, nên lưu JPG rộng 1600 px')
                else: anh(b)
        elif isinstance(o,list):
            for b in o: anh(b)
    cho={'dieu-tra':d.get('canh'),'dieu-hanh':d.get('ca'),'duong-dai':d.get('luot'),'dau-tri':[x for h in d.get('duong') or [] if isinstance(h,list) for x in h]}.get(k) or []
    for o in tim({a:b for a,b in d.items() if a!='tro'},'tro'):
        if not any(o is c for c in cho): loi.append(f'"tro" đặt sai chỗ ở "{o.get("ten") or o.get("tieuDe") or o.get("id")}", game sẽ không bao giờ hiện trò này. Xem mục "Ghép ở đâu" trong chon-game.md')
    if not .5<=(d.get('dat') or .6)<=1: loi.append('dat phải từ 0.5 tới 1, ví dụ 0.6 là đúng 60% mới đạt')
    if 'tro' in d: loi.append('"tro" đặt sai chỗ ở đầu file, game sẽ không bao giờ hiện trò này')
    anh(d); return loi,nhac

def kich_thuoc(p):
    b=p.read_bytes()
    if b[:8]==b'\x89PNG\r\n\x1a\n': return [int.from_bytes(b[16:20],'big'),int.from_bytes(b[20:24],'big')]
    if b[:2]==b'\xff\xd8':
        i=2
        while i<len(b)-9:
            if b[i]!=255: i+=1; continue
            m=b[i+1]
            if 0xC0<=m<=0xCF and m not in (0xC4,0xC8,0xCC): return [int.from_bytes(b[i+7:i+9],'big'),int.from_bytes(b[i+5:i+7],'big')]
            i+=2 if m in (0xFF,1) or 0xD0<=m<=0xD9 else 2+int.from_bytes(b[i+2:i+4],'big')
    if b[:4]==b'RIFF' and b[8:12]==b'WEBP':
        t=b[12:16]
        if t==b'VP8X': return [1+int.from_bytes(b[24:27],'little'),1+int.from_bytes(b[27:30],'little')]
        if t==b'VP8 ': return [int.from_bytes(b[26:28],'little')&16383,int.from_bytes(b[28:30],'little')&16383]
        n=int.from_bytes(b[21:25],'little'); return [1+(n&16383),1+(n>>14&16383)]
    m=re.search(rb'viewBox="[\d.-]+[ ,]+[\d.-]+[ ,]+([\d.]+)[ ,]+([\d.]+)"',b[:3000])
    return [float(m[1]),float(m[2])] if m else [1600,900]

def nhung(d,tm):
    """Mỗi file ảnh chỉ nhúng một lần dù dùng nhiều chỗ."""
    ds=[]; kho=[]
    def di(o):
        if isinstance(o,dict): return {a:tim(b) if a=='anh' else di(b) for a,b in o.items()}
        return [di(b) for b in o] if isinstance(o,list) else o
    def tim(b):
        if b not in ds:
            ds.append(b); p=tm/b; kho.append({'d':'data:'+(mimetypes.guess_type(b)[0] or 'image/svg+xml')+';base64,'+base64.b64encode(p.read_bytes()).decode(),'kt':kich_thuoc(p)})
        return f'@{ds.index(b)}'
    r=di(d)
    if kho: r['_anh']=kho
    return r

def _mau(s):
    s=s.strip().lower()
    if not re.fullmatch(r'#([0-9a-f]{3}|[0-9a-f]{6})',s): return None
    h=s[1:]; h=''.join(c*2 for c in h) if len(h)==3 else h
    v=[int(h[i:i+2],16)/255 for i in (0,2,4)]; v=[c/12.92 if c<=.03928 else ((c+.055)/1.055)**2.4 for c in v]
    return .2126*v[0]+.7152*v[1]+.0722*v[2]

def ao(d,tm):
    """Đọc giao-dien.css của đơn vị: chặn thứ làm hỏng game, đo độ tương phản, nhúng ảnh và font."""
    p=tm/'giao-dien.css'; loi=[]; nhac=[]
    if not p.exists(): return '',[],['chưa có giao-dien.css, game đang mặc giao diện mặc định']
    s=re.sub(r'/\*.*?\*/','',p.read_text(encoding='utf-8-sig'),flags=re.S)
    if '<' in s: loi.append('giao-dien.css: chỉ viết CSS, không có thẻ HTML')
    if s.count('{')!=s.count('}'): loi.append('giao-dien.css: thiếu hoặc thừa ngoặc nhọn')
    if '@import' in s or re.search(r'url\(\s*["\']?(https?:)?//',s): loi.append('giao-dien.css: không gọi file trên mạng, tải ảnh và font về thư mục game rồi dùng url(ten-file)')
    if re.search(r'pointer-events|@layer',s): loi.append('giao-dien.css: không dùng pointer-events hay @layer, dễ làm nút không bấm được')
    if re.search(r'(#ht|#phieu|#vung|#man|\.man)[^{},]*\{[^}]*(overflow\s*:\s*(hidden|clip)|display\s*:\s*none)',s): loi.append('giao-dien.css: không khóa cuộn hay ẩn #ht, #phieu, #vung, #man')
    if re.search(r'(^|[},;\s])(#ht|#man|\.man|\.lonT)\s*(,[^{}]*)?\{[^}]*(?<![\w-])(max-width|width)\s*:',s): loi.append('giao-dien.css: bỏ width, max-width ở #ht, #man, .lonT. Khung tự trải theo màn hình, đặt cứng thì bảng chơi dồn về bên trái và trống bên phải')
    for ch,th in re.findall(r'([^{}]+)\{([^{}]*)\}',s):
        if re.search(r'(^|;)\s*(background(-color|-image)?|color)\s*:',th) and any(re.fullmatch(r'\.nd_(\s+(h1|\.nho|p|b|span))?',c.strip()) for c in ch.split(',')): loi.append(f'giao-dien.css: bỏ background và color ở {ch.strip()}. Khối chữ này dùng chung cho màn mở đầu và màn kết, tô nền riêng thì điểm số và danh sách cần đọc lại ở màn kết bị chìm. Có ảnh mở đầu thì khung tự đặt chữ trên mảng --chinh')
        if re.search(r'(^|;)\s*color\s*:',th) and any(re.fullmatch(r'(\.nut)?\.vien(\.trang)?',c.strip()) for c in ch.split(',')): loi.append('giao-dien.css: bỏ "color" ở .nut.vien. Nút phụ nằm cả trên nền trang lẫn trên thẻ, tô một màu thì có chỗ chữ chìm mất. Khung tự lấy màu chữ của nơi đặt nút')
    b={'chinh':'#14323a','chu-chinh':'#ffffff','nhan':'#f2b632','chu-nhan':'#1d2529','chu-nen':'#182024','giay':'#ffffff','muc':'#182024','mo':'#5b666c','tam':'#ffffff','chu-tam':'#182024','sai':'#c2301d','dung':'#17734f',**(d.get('mau') or {})}
    for r in re.findall(r':root\s*\{([^}]*)\}',s): b.update({k:v for k,v in re.findall(r'--([\w-]+)\s*:\s*([^;]+)',r)})
    for c,n,t in (('chu-nen','nen','chữ trên nền trang'),('muc','giay','chữ trên thẻ'),('muc','trong','chữ trên ô chọn'),('mo','giay','chữ phụ trên thẻ'),('chu-nhan','nhan','chữ trên nút chính'),('chu-tam','tam','chữ trên thanh đầu trang'),('chu-chinh','chinh','chữ trên mảng màu thương hiệu')):
        x,y=_mau(b.get(c,'')),_mau(b.get(n,''))
        if x is None or y is None: continue
        k=(max(x,y)+.05)/(min(x,y)+.05)
        if k<4.5: loi.append(f'giao-dien.css: {t} khó đọc, --{c} trên --{n} mới đạt {k:.1f}, cần 4.5')
    def nh(m):
        f=m[1]
        if f.startswith(('data:','#')): return m[0]
        q=tm/f
        if not q.is_file(): loi.append(f'giao-dien.css: không thấy file {f}'); return m[0]
        ma={'.woff2':'font/woff2','.woff':'font/woff','.svg':'image/svg+xml'}.get(q.suffix) or mimetypes.guess_type(f)[0] or 'application/octet-stream'
        return f'url("data:{ma};base64,{base64.b64encode(q.read_bytes()).decode()}")'
    return re.sub(r'url\(\s*["\']?([^"\')]+?)["\']?\s*\)',nh,s),loi,nhac

def do_phu(d,tm):
    """Đối chiếu danh sách ý kiến thức với câu hỏi trong game: ý bắt buộc nào chưa ai hỏi tới thì báo LỖI. Ghi bảng ra do-phu.md."""
    K=d.get('kienThuc')
    if not K: return [],['chưa có "kienThuc": chưa biết game hỏi hết tài liệu hay chưa']
    loi,nhac=[],[]; ma=[str(k.get('ma')) for k in K]; o={m:[] for m in ma}
    for m in {m for m in ma if ma.count(m)>1}: loi.append(f'kienThuc: mã "{m}" bị trùng')
    for k in K:
        for z in ('ma','y','muc'):
            if not k.get(z): loi.append(f'kienThuc "{k.get("ma")}": thiếu "{z}"')
        if k.get('bac') not in ('bat-buoc','nen','tra-cuu'): loi.append(f'kienThuc "{k.get("ma")}": bac phải là bat-buoc, nen hoặc tra-cuu')
    def di(x,duong):
        if isinstance(x,list):
            for i,y in enumerate(x,1): di(y,duong+[i])
        elif isinstance(x,dict):
            ph=x.get('phu'); ph=[ph] if isinstance(ph,str) else ph
            for m in ph if ph is not None else [x['muc']] if x.get('muc') in o else []:
                if m not in o: loi.append(f'"phu" ghi ý "{m}" không có trong kienThuc'); continue
                o[m].append((duong,next((str(x[z]) for z in ('hoi','canh','noiDung','a','t','thay','ten') if isinstance(x.get(z),str)),'')))
            for a,b in x.items(): di(b,duong+[a])
    # thẻ của dau-tri là đáp án cầm trên tay, không tính là câu hỏi
    di({a:b for a,b in d.items() if a not in ('kienThuc',)+(('the',) if d.get('kieu')=='dau-tri' else ())},[])
    ten={'bat-buoc':'bắt buộc','nen':'nên có','tra-cuu':'tra cứu'}; dong=['# Độ phủ kiến thức','','| Mã | Ý trong tài liệu | Mục | Bậc | Số lần gặp | Gặp ở đâu |','|---|---|---|---|---|---|']
    sach=lambda t:re.sub(r'\s+',' ',str(t)).replace('|','/')
    for k in K:
        m=str(k.get('ma')); g=o[m]; bo=k.get('bo'); b=k.get('bac')
        if b=='bat-buoc' and bo and not k.get('duyetBo'): loi.append(f'ý bắt buộc {m} bị bỏ ra: phải được người dùng đồng ý rồi mới thêm "duyetBo": true')
        elif b=='bat-buoc' and not bo and not g: loi.append(f'ý bắt buộc {m} chưa có câu nào hỏi tới: {sach(k.get("y"))[:80]}')
        elif b=='bat-buoc' and not bo and len(g)<2: nhac.append(f'ý bắt buộc {m} mới gặp một lần, nên gặp lại ở một màn khác')
        elif b=='nen' and not bo and not g: nhac.append(f'ý nên có {m} chưa dùng: thêm vào câu gần nhất, hoặc ghi lý do bỏ ở "bo"')
        cho='<br>'.join('.'.join(map(str,dd))+': '+sach(t)[:70] for dd,t in g) or (f'bỏ ra: {sach(bo)}' if bo else 'chưa dùng')
        dong.append(f'| {m} | {sach(k.get("y"))} | {sach(k.get("muc"))} | {ten.get(b,b)} | {len(g)} | {cho} |')
    dem=lambda b:(sum(bool(o[str(k.get("ma"))]) for k in K if k.get('bac')==b),sum(k.get('bac')==b for k in K))
    tom=', '.join(f'{ten[b]} {x}/{y}' for b in ten for x,y in [dem(b)] if y); dong[1]='\nĐã hỏi tới: '+tom+'\n'
    (tm/'do-phu.md').write_text('\n'.join(dong)+'\n',encoding='utf-8'); print(f'  độ phủ: {tom} (bảng ở do-phu.md)')
    return loi,nhac

def goi(tm):
    try: d=json.loads((tm/'du-lieu.json').read_text(encoding='utf-8-sig'))
    except Exception as e: print(f'{tm.name}: LỖI đọc du-lieu.json: {e}'); return False
    loi,nhac=soat(d,tm); css,l2,n2=ao(d,tm); loi+=l2; nhac+=n2
    l3,n3=do_phu(d,tm); loi+=l3; nhac+=n3; d.pop('kienThuc',None)
    if (d.get('giaoDien') or {}).get('ten') and not d['giaoDien'].get('logo'): nhac.append('giaoDien chưa có "logo": đơn vị có thật thì lấy file logo chính thức')
    if not (d.get('giaoDien') or {}).get('ten'): nhac.append('chưa có "giaoDien": {"ten": tên đơn vị, "logo": {"anh": file}}')
    for x in nhac: print(f'{tm.name}: nhắc: {x}')
    for x in loi: print(f'{tm.name}: LỖI {x}')
    if loi: return False
    s=(KHUNG/(d['kieu']+'.html')).read_text(encoding='utf-8').replace('<title>Game đào tạo</title>','<title>'+html.escape(d['tieuDe'])+'</title>').replace('/*DU_LIEU*/',json.dumps(nhung(d,tm),ensure_ascii=False).replace('</','<\\/')).replace('/*AO*/',css)
    if '/*TRO ' in s:
        dung={x['kieu'] for x in tim(d,'kieu')}
        s=re.sub(r'/\*TRO ([\w-]+)\*/\n(.*?)/\*HET \1\*/\n',lambda m:m[2] if m[1] in dung else '',s,flags=re.S)
    (tm/'game.html').write_text(s,encoding='utf-8'); print(f'{tm.name}: XONG game.html {len(s.encode())//1024} KB'); return True

if __name__=='__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    if len(sys.argv)<2: sys.exit(__doc__)
    sys.exit(0 if all([goi(Path(a)) for a in sys.argv[1:]]) else 1)
