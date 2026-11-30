"""Trích Phụ lục 04 của QĐ 3416/QĐ-UBND (danh sách & địa chỉ trạm y tế, điểm y tế) ra CSV.

Chạy:  py scripts/parse_qd3416.py "references/Quyết định 3416....pdf" data/raw/qd3416_tram_y_te.csv

PDF là bản in trang luatvietnam: không có đường kẻ ô, chữ trong ô căn giữa theo chiều dọc.
Cách làm: tách cột theo toạ độ x; trong cột Tên và cột Trụ sở, gom các dòng thành từng ô
(theo từ mở đầu / đuôi "Hồ Chí Minh"); rồi ghép Tên–Trụ sở–STT–X theo tâm dọc gần nhất.
"""
import csv
import re
import sys
from collections import Counter

import pdfplumber

COLS = [(175, 'S'), (310, 'N'), (545, 'A'), (9999, 'X')]  # STT | Tên | Trụ sở | Trạm (X)
PAGE_H = 730  # vùng nội dung mỗi trang ~ top 30..760, nối liền để tâm ô qua ngắt trang vẫn đúng
SECTION = re.compile(r'^([A-C]|[IVXL]+)$')
STT = re.compile(r'^\d+(\.\d+)?$')
NAME_START = re.compile(r'^(Trạm|Điểm|Trung tâm)', re.I)
NOISE = re.compile(r'^(STT|Tên trạm y tế và điểm y tế|Trụ sở làm việc|Số|Trạ|Y tế|Y t|ạ|ế|\d+)$')


def col_of(x):
    return next(c for lim, c in COLS if x < lim)


def read_lines(pdf, first_page):
    """Các dòng {y, page, S, N, A, X}; gom chữ cùng dòng với dung sai 2.5 px."""
    out = []
    for pi in range(first_page, len(pdf.pages)):
        words = sorted((w for w in pdf.pages[pi].extract_words(x_tolerance=1.5) if 30 < w['top'] < 760),
                       key=lambda w: w['top'])
        groups = []
        for w in words:
            if groups and w['top'] - groups[-1][-1]['top'] <= 2.5:
                groups[-1].append(w)
            else:
                groups.append([w])
        for g in groups:
            line = {'y': pi * PAGE_H + g[0]['top'] - 30, 'page': pi + 1, 'S': '', 'N': '', 'A': '', 'X': ''}
            for w in sorted(g, key=lambda w: w['x0']):
                c = col_of(w['x0'])
                line[c] = (line[c] + ' ' + w['text']).strip()
            txt = ' '.join(line[c] for c in 'SNAX')
            line['X_raw'] = line['X']
            if 'luatvietnam' in txt or 'Quyết định 3416' in txt:
                continue  # footer trình duyệt
            for c in 'SNAX':  # bỏ phần tiêu đề bảng lặp lại, số trang
                if NOISE.match(line[c]) and not (c == 'S' and STT.match(line[c])):
                    line[c] = ''
            if txt.replace(' ', '').isdigit() and not line['S']:
                continue
            if any(line[c] for c in 'SNAX'):
                out.append(line)
    return out


# 2 dòng bị cắt mất chữ ở ngắt trang (trang 28, 42), sửa theo bản đọc được trên luatvietnam
CLIPPED = {'phường Hò Hư Thành phố': 'phường Hòa Hưng, Thành phố',
           'ã X â Thới S': 'xã Xuân Thới Sơn', 'xã Xuân Thới S Thành phố': 'xã Xuân Thới Sơn, Thành phố'}


def clean(s):
    s = re.sub(r'\s+', ' ', s).strip(' ,-.')
    s = re.sub(r'(th[àa]\s*n?\s*h\s*p?\s*h?ố\s*)*Hồ\s*Ch[íi]\s*Mi\s*n?\s*h', 'Thành phố Hồ Chí Minh', s, flags=re.I)
    for a, b in CLIPPED.items():
        s = s.replace(a, b)
    return s.replace('Trạm Y tế Trạm Y tế', 'Trạm Y tế')  # QĐ lặp chữ ở điểm y tế xã Long Sơn


def segments(lines, col, is_start, is_end=lambda t: False):
    """Gom các dòng liên tiếp của 1 cột thành ô: [{text, y0, y1, page}]."""
    segs, cur = [], None
    for l in lines:
        t = l[col]
        if not t:
            continue
        if cur is None or is_start(t, cur) or cur['closed']:
            cur = {'parts': [], 'y0': l['y'], 'page': l['page'], 'closed': False}
            segs.append(cur)
        cur['parts'].append(t)
        cur['y1'] = l['y']
        cur['closed'] = is_end(' '.join(cur['parts']))
    for s in segs:
        s['text'] = clean(' '.join(s['parts']))
        s['yc'] = (s['y0'] + s['y1']) / 2
    return segs


def name_start(t, cur):
    prev = cur['parts'][-1]
    return bool(NAME_START.match(t)) and not re.search(r'(Trạm Y tế|của)$', prev, re.I)


ADDR_END = re.compile(r'Ch[íi]\s*Mi\s*n?\s*h\s*\.?\)?$|\)$')  # "Mi h": dòng bị cắt ở ngắt trang


def addr_end(t):
    return bool(ADDR_END.search(t))


def addr_start(t, cur):
    return bool(re.match(r'-?\s*Trụ sở', t))


def phuong_xa(dia_chi):
    """Phường/xã mới (sau 01/07/2025) đầu tiên trong địa chỉ."""
    m = re.search(r'\b(phường|xã|đặc khu)\s+(.+?)\s*(?:,|\||Thành phố)', dia_chi, re.I)
    return f'{m[1].lower()} {m[2]}' if m else ''


def parse(pdf_path):
    pdf = pdfplumber.open(pdf_path)
    first = next(i for i, p in enumerate(pdf.pages) if 'PHỤ LỤC 04' in (p.extract_text() or ''))
    lines = read_lines(pdf, first)
    start = next(i for i, l in enumerate(lines) if 'CỘNG' in ' '.join(l[c] for c in 'SNAX'))
    lines = lines[start + 1:]

    # chia theo dòng tiêu đề (A/B nhóm, I/II… TTYT khu vực)
    blocks, nhom = [], ''
    cur = None
    i = 0
    while i < len(lines):
        l = lines[i]
        i += 1
        if SECTION.match(l['S']):
            name = clean(l['N'] + ' ' + l['A'])
            if l['S'] in 'ABC':
                nhom = l['S']
                continue
            # ô tiêu đề gộp nhiều dòng, căn giữa quanh số La Mã: dòng ngay trên cũng thuộc tiêu đề
            if cur is not None and cur['lines'] and l['y'] - cur['lines'][-1]['y'] < 16                     and cur['lines'][-1]['N'].startswith('Trung tâm'):
                prev = cur['lines'].pop()
                name = clean(prev['N'] + ' ' + prev['A'] + ' ' + name)
            if ':' in name:  # "Trung tâm Y tế khu vực X: <địa chỉ>" -> đọc tiếp đến hết địa chỉ
                while not ADDR_END.search(name) and i < len(lines) and not lines[i]['S']:
                    name = clean(name + ' ' + lines[i]['N'] + ' ' + lines[i]['A'])
                    i += 1
            hq = ''
            if ':' in name:  # vd "Trung tâm Y tế khu vực Bà Rịa: Số 57 ..."
                name, hq = (clean(x) for x in name.split(':', 1))
            cur = {'nhom': nhom, 'ttyt': name, 'hq_inline': hq, 'roman': l['S'], 'n_tram': l['X_raw'], 'lines': []}
            blocks.append(cur)
            continue
        if cur is not None:
            cur['lines'].append(l)

    rows = []
    for b in blocks:
        names = segments(b['lines'], 'N', name_start)
        addrs = segments(b['lines'], 'A', addr_start, addr_end)
        # TTYT không có tên ở dòng tiêu đề -> lấy từ ô tên "Trung tâm Y tế khu vực ..."
        if not b['ttyt'] or b['ttyt'] in ('', 'Trung tâm Y tế khu vực'):
            b['ttyt'] = next((n['text'] for n in names if n['text'].startswith('Trung tâm')), b['ttyt'])
        if not names:
            continue
        for n in names:
            n.update(addr=[], stt='', x='')
        nearest = lambda y: min(names, key=lambda n: abs(n['yc'] - y))
        ttyt_seg = next((n for n in names if n['text'].startswith('Trung tâm')), None)
        for a in addrs:
            tgt = ttyt_seg if ttyt_seg and re.match(r'-?\s*Trụ sở', a['text']) else nearest(a['yc'])
            tgt['addr'].append(a['text'])
        for l in b['lines']:
            if STT.match(l['S']):
                n = nearest(l['y'])
                n['stt'] = n['stt'] or l['S']
            if l['X'] == 'X':
                nearest(l['y'])['x'] = 'X'
        for n in names:
            ten = n['text']
            if ten.startswith('Trung tâm'):
                loai, dia_chi = 'ttyt_khu_vuc', ' | '.join(
                    clean(a) for a in re.split(r'-?\s*Trụ sở[^:]*:', ' '.join(n['addr'])) if clean(a))
                dia_chi = dia_chi or b['hq_inline']
            else:
                # theo tên, không theo STT: QĐ đánh nhầm "1.1" cho Trạm Y tế phường Dĩ An
                loai = 'diem_y_te' if ten.lower().startswith('điểm') else 'tram_y_te'
                dia_chi = ' | '.join(n['addr'])
            px = phuong_xa(dia_chi)
            # tên trạm bị cắt ở ngắt trang ("Trạm Y tế xã Thường") -> bổ sung từ địa chỉ ("xã Thường Tân")
            t = re.match(r'Trạm Y tế (.+)$', ten, re.I)
            if loai == 'tram_y_te' and t and px.lower().startswith(t[1].lower()) and len(px) > len(t[1]):
                ten = f'Trạm Y tế {px}'
            rows.append({
                'nhom': b['nhom'], 'ttyt_khu_vuc': b['ttyt'], 'stt': n['stt'], 'loai': loai,
                'ten': ten, 'dia_chi': dia_chi,
                'phuong_xa_moi': px,
                'co_dau_X': n['x'] == 'X', 'trang_pdf': n['page'],
            })
        if b['hq_inline'] and not any(r['loai'] == 'ttyt_khu_vuc' and r['ttyt_khu_vuc'] == b['ttyt'] for r in rows):
            rows.append({'nhom': b['nhom'], 'ttyt_khu_vuc': b['ttyt'], 'stt': b['roman'],
                         'loai': 'ttyt_khu_vuc', 'ten': b['ttyt'], 'dia_chi': b['hq_inline'],
                         'phuong_xa_moi': phuong_xa(b['hq_inline']), 'co_dau_X': False, 'trang_pdf': ''})
    return rows, blocks


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    rows, blocks = parse(sys.argv[1])
    with open(sys.argv[2], 'w', encoding='utf-8-sig', newline='') as f:
        wr = csv.DictWriter(f, fieldnames=list(rows[0]))
        wr.writeheader()
        wr.writerows(rows)
    print(len(blocks), 'TTYT khu vực;', len(rows), 'dòng', Counter(r['loai'] for r in rows))
    tram = [r for r in rows if r['loai'] == 'tram_y_te']
    bad = [r for r in rows if r['loai'] != 'ttyt_khu_vuc' and (r['dia_chi'].count('|') or not r['dia_chi'])]
    for r in bad:
        print('CHECK:', r['stt'], r['ten'], '->', r['dia_chi'])
    for b in blocks:  # cột 4 của dòng tiêu đề = số trạm của TTYT
        k = sum(r['loai'] == 'tram_y_te' and r['ttyt_khu_vuc'] == b['ttyt'] for r in rows)
        if str(k) != b['n_tram']:
            print('CHECK số trạm:', b['nhom'], b['roman'], b['ttyt'][:50], 'QĐ ghi', b['n_tram'], 'parse', k)
    assert len(blocks) == 38, f'QĐ ghi 38 TTYT khu vực, parse được {len(blocks)}'
    assert len(tram) == 168, f'QĐ ghi 168 trạm y tế, parse được {len(tram)}'
    assert all(r['co_dau_X'] for r in tram), 'có trạm thiếu dấu X'
