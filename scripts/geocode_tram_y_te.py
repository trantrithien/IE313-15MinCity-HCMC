"""Geocode trạm y tế + điểm y tế của TP.HCM cũ (22 quận/huyện) từ data/raw/qd3416_tram_y_te.csv.

Chạy:  py scripts/geocode_tram_y_te.py
Ra:    data/raw/tram_y_te_hcm_cu.csv

Thứ tự phương pháp (geo_method, từ chính xác nhất):
  manual            toạ độ nhập tay trong data/raw/geocode_manual.csv (ưu tiên tuyệt đối)
  osm_dung_so_nha   đối tượng "trạm y tế" trên OSM có cùng số nhà + tên đường
  osm_cung_duong    đối tượng "trạm y tế" trên OSM cùng tên đường, cách điểm Nominatim <= 500 m
  duong_trong_phuong  đoạn đường (Nominatim) nằm trong đúng phường/xã -> sai số vài trăm m
  tam_phuong        tâm phường/xã -> sai số lớn, cần sửa tay
Nominatim không khớp số nhà ở VN nên bậc 3–4 chỉ là xấp xỉ. Kết quả gọi API được cache.
"""
import io
import json
import math
import re
import sys
import time
import unicodedata
import urllib.parse
import urllib.request
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd
import shapely

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / 'data/raw/qd3416_tram_y_te.csv'
OSM = ROOT / 'data/osm-checks/tram_y_te_overpass_export.geojson'
GADM_URL = 'https://geodata.ucdavis.edu/gadm/gadm4.1/json/gadm41_VNM_2.json.zip'
GADM_ZIP = ROOT / 'data/raw/gadm41_VNM_2.json.zip'  # bị .gitignore (*.zip); tải 1 lần rồi dùng lại
MANUAL = ROOT / 'data/raw/geocode_manual.csv'
CACHE = ROOT / 'data/raw/geocode_cache.json'
OUT = ROOT / 'data/raw/tram_y_te_hcm_cu.csv'

# TTYT khu vực (nhóm A, I–XXII) -> quận/huyện cũ, theo tên phường trung tâm của mỗi TTYT
TTYT_QUAN_CU = {
    'Sài Gòn': 'Quận 1', 'Nhiêu Lộc': 'Quận 3', 'Xóm Chiếu': 'Quận 4', 'Chợ Lớn': 'Quận 5',
    'Phú Lâm': 'Quận 6', 'Tân Hưng': 'Quận 7', 'Bình Đông': 'Quận 8', 'Hòa Hưng': 'Quận 10',
    'Bình Thới': 'Quận 11', 'Tân Thới Hiệp': 'Quận 12', 'Bình Tân': 'Bình Tân', 'Bình Thạnh': 'Bình Thạnh',
    'Gò Vấp': 'Gò Vấp', 'Phú Nhuận': 'Phú Nhuận', 'Tân Bình': 'Tân Bình', 'Tân Phú': 'Tân Phú',
    'Thủ Đức': 'TP. Thủ Đức', 'Bình Chánh': 'Bình Chánh', 'Cần Giờ': 'Cần Giờ', 'Củ Chi': 'Củ Chi',
    'Hóc Môn': 'Hóc Môn', 'Nhà Bè': 'Nhà Bè',
}
# tên GADM (NAME_2) -> tên quận dùng trong dataset (giống bảng DISTRICTS trong notebook thu thập)
GADM_TEN = {
    'Quận1': 'Quận 1', 'Quận3': 'Quận 3', 'Quận4': 'Quận 4', 'Quận5': 'Quận 5', 'Quận6': 'Quận 6',
    'Quận7': 'Quận 7', 'Quận8': 'Quận 8', 'Quận10': 'Quận 10', 'Quận11': 'Quận 11', 'Quận12': 'Quận 12',
    'PhúNhuận': 'Phú Nhuận', 'BìnhThạnh': 'Bình Thạnh', 'GòVấp': 'Gò Vấp', 'TânBình': 'Tân Bình',
    'TânPhú': 'Tân Phú', 'BìnhTân': 'Bình Tân', 'ThủĐức': 'TP. Thủ Đức', 'Quận2': 'TP. Thủ Đức',
    'Quận9': 'TP. Thủ Đức', 'BìnhChánh': 'Bình Chánh', 'HócMôn': 'Hóc Môn', 'CủChi': 'Củ Chi',
    'NhàBè': 'Nhà Bè', 'CầnGiờ': 'Cần Giờ',
}
UA = {'User-Agent': 'IE313-course-project-geocoder/0.1'}  # chính sách Nominatim: UA riêng, <= 1 req/s
VIEWBOX = '106.36,11.17,107.03,10.37'  # TP.HCM cũ


def norm(s):
    """Chuẩn hoá để so tên đường: NFC, thường, bỏ 'đường', thống nhất 'hoà'/'hòa'."""
    s = unicodedata.normalize('NFC', str(s or '')).lower()
    for a, b in {'oà': 'òa', 'oá': 'óa', 'oả': 'ỏa', 'oã': 'õa', 'oạ': 'ọa', 'uỳ': 'ùy', 'uý': 'úy', 'uỷ': 'ủy'}.items():
        s = s.replace(a, b)
    s = re.sub(r'^(số\s+)?(đường|đ\.)\s+', '', s.strip())
    return re.sub(r'\s+', ' ', s).strip(' ,.')


def split_address(dia_chi):
    """'Số 72 đường Đinh Tiên Hoàng, phường Tân Định, ...' -> ('72', 'Đinh Tiên Hoàng')."""
    parts = [p.strip() for p in dia_chi.split(',')]
    first = parts[0]
    if re.match(r'(?i)^số\s+\S+$', first) and len(parts) > 1:  # "Số 43, đường Bình Chiểu"
        first = first + ' ' + parts[1]
    m = re.match(r'(?i)^(?:số\s+)?([0-9a-z][0-9a-z/\-\.]*)\s+(?:đường\s+)?(.+)$', first)
    if m and re.search(r'\d', m[1]) and not re.match(r'(?i)^(ấp|khu|tổ|thôn)', first):
        return m[1].rstrip('.'), m[2]
    m = re.match(r'(?i)^(?:đường|hẻm)\s+(.+)$', first)
    return '', (m[1] if m else '')


def place_of(dia_chi):
    """Ấp/khu phố/khu dân cư đầu địa chỉ, dùng khi không có tên đường."""
    first = dia_chi.split(',')[0].strip()
    return first if re.match(r'(?i)^(ấp|khu|thôn)\s', first) else ''


class Nominatim:
    def __init__(self):
        self.cache = json.loads(CACHE.read_text(encoding='utf-8')) if CACHE.exists() else {}

    def search(self, q):
        if q not in self.cache:
            params = {'q': q, 'format': 'jsonv2', 'countrycodes': 'vn', 'limit': 5,
                      'viewbox': VIEWBOX, 'bounded': 1}
            url = 'https://nominatim.openstreetmap.org/search?' + urllib.parse.urlencode(params)
            for attempt in range(3):
                try:
                    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=30) as r:
                        self.cache[q] = [{k: x[k] for k in ('lat', 'lon', 'addresstype', 'display_name')}
                                         for x in json.load(r)]
                    break
                except Exception as e:  # mạng chập chờn: thử lại, hết lượt thì bỏ qua câu này
                    print('  lỗi Nominatim:', e, '| thử lại', attempt + 1)
                    time.sleep(5)
            time.sleep(1.1)
            CACHE.write_text(json.dumps(self.cache, ensure_ascii=False, indent=0), encoding='utf-8')
        return self.cache.get(q, [])


def in_ward(hit, ward):
    return norm(ward) in norm(hit['display_name'])


def haversine_m(lat1, lon1, lat2, lon2):
    p = math.pi / 180
    a = math.sin((lat2 - lat1) * p / 2) ** 2 + math.cos(lat1 * p) * math.cos(lat2 * p) * math.sin((lon2 - lon1) * p / 2) ** 2
    return 2 * 6371000 * math.asin(math.sqrt(a))


def load_osm():
    feats = json.loads(OSM.read_text(encoding='utf-8'))['features']
    out = []
    for f in feats:
        p, g = f['properties'], f['geometry']
        if not re.search(r'y\s*t[eế]', p.get('name', ''), re.I) or p.get('highway') or p.get('public_transport'):
            continue  # bỏ trạm xe buýt tên "Trạm Y tế ..."
        lon, lat = g['coordinates'] if g['type'] == 'Point' else np.mean(np.array(g['coordinates'][0]), axis=0)
        out.append({'id': p['@id'], 'name': p['name'], 'lat': float(lat), 'lon': float(lon),
                    'hn': norm(p.get('addr:housenumber', '')), 'street': norm(p.get('addr:street', ''))})
    return out


def geocode(row, nomi, osm):
    hn, street = split_address(row['dia_chi'])
    ward = row['phuong_xa_moi']
    if hn and street:  # 1. OSM cùng số nhà + đường
        for o in osm:
            if o['hn'] == norm(hn) and o['street'] and o['street'] == norm(street):
                return o['lat'], o['lon'], 'osm_dung_so_nha', o['id'], o['name']
    if street:  # 2–3. đoạn đường trong phường qua Nominatim
        q = f'{street}, {ward}, Thành phố Hồ Chí Minh'
        hits = [h for h in nomi.search(q) if in_ward(h, ward)]
        if hits:
            h = hits[0]
            lat, lon = float(h['lat']), float(h['lon'])
            near = [o for o in osm if o['street'] == norm(street) and haversine_m(lat, lon, o['lat'], o['lon']) <= 500]
            if near:
                o = min(near, key=lambda o: haversine_m(lat, lon, o['lat'], o['lon']))
                return o['lat'], o['lon'], 'osm_cung_duong', o['id'], o['name']
            return lat, lon, 'duong_trong_phuong', q, h['display_name']
    place = place_of(row['dia_chi'])
    if place:  # ấp / khu phố trong xã (Cần Giờ, Củ Chi... nhiều địa chỉ chỉ ghi ấp)
        q = f'{place}, {ward}, Thành phố Hồ Chí Minh'
        hits = [h for h in nomi.search(q) if in_ward(h, ward)]
        if hits:
            return float(hits[0]['lat']), float(hits[0]['lon']), 'ap_khu_trong_xa', q, hits[0]['display_name']
    q = f'{ward}, Thành phố Hồ Chí Minh'  # 4. tâm phường/xã
    hits = [h for h in nomi.search(q) if in_ward(h, ward)]
    if hits:
        return float(hits[0]['lat']), float(hits[0]['lon']), 'tam_phuong', q, hits[0]['display_name']
    return None, None, 'khong_tim_thay', '', ''


def load_districts():
    """Ranh giới 22 quận/huyện cũ từ GADM 4.1 (cùng nguồn với notebook thu thập) -> [(tên, polygon)]."""
    if not GADM_ZIP.exists():
        urllib.request.urlretrieve(GADM_URL, GADM_ZIP)
    with zipfile.ZipFile(GADM_ZIP) as z:
        feats = json.load(io.TextIOWrapper(z.open(z.namelist()[0]), encoding='utf-8'))['features']
    nfc = lambda s: unicodedata.normalize('NFC', s)
    out = {}
    for f in feats:
        p = f['properties']
        if nfc(p['NAME_1']) == 'HồChíMinh':
            ten = GADM_TEN[nfc(p['NAME_2'])]  # KeyError nếu GADM đổi tên: cố ý, để không gán sai quận
            out[ten] = shapely.union(out[ten], shapely.geometry.shape(f['geometry'])) if ten in out else shapely.geometry.shape(f['geometry'])
    assert len(out) == 22, len(out)
    return out


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    src = pd.read_csv(SRC, keep_default_na=False)
    src['id'] = src.index  # id = số dòng trong qd3416_tram_y_te.csv
    src['ttyt_ngan'] = src.ttyt_khu_vuc.str.replace('Trung tâm Y tế khu vực ', '', regex=False)
    pts = src[src.ttyt_ngan.isin(TTYT_QUAN_CU) & src.loai.isin(['tram_y_te', 'diem_y_te'])].copy()
    pts['quan_cu_ky_vong'] = pts.ttyt_ngan.map(TTYT_QUAN_CU)
    print(len(pts), 'điểm TP.HCM cũ', pts.loai.value_counts().to_dict())

    manual = pd.read_csv(MANUAL).set_index('id') if MANUAL.exists() else pd.DataFrame()
    nomi, osm = Nominatim(), load_osm()
    res = []
    for i, r in enumerate(pts.to_dict('records')):
        if r['id'] in manual.index:
            m = manual.loc[r['id']]
            res.append((m.lat, m.lon, 'manual', '', m.get('ghi_chu', '')))
        else:
            res.append(geocode(r, nomi, osm))
        if i % 25 == 0:
            print(f'  {i}/{len(pts)}', r['ten'][:45], '->', res[-1][2])
    pts[['lat', 'lon', 'geo_method', 'geo_query', 'geo_match']] = pd.DataFrame(res, index=pts.index)

    # quận cũ theo toạ độ: điểm nằm trong đa giác GADM nào (ngoài mọi đa giác -> để trống, bị gắn cờ)
    pts['quan_cu_theo_toa_do'] = None
    for ten, poly in load_districts().items():
        pts.loc[shapely.contains_xy(poly, pts.lon.fillna(0).values, pts.lat.fillna(0).values), 'quan_cu_theo_toa_do'] = ten
    pts['khop_quan'] = pts.quan_cu_theo_toa_do == pts.quan_cu_ky_vong
    pts['can_kiem_tra'] = (~pts.khop_quan & (pts.geo_method != 'manual')) | pts.geo_method.isin(['tam_phuong', 'khong_tim_thay'])

    cols = ['id', 'loai', 'ten', 'dia_chi', 'phuong_xa_moi', 'ttyt_khu_vuc', 'quan_cu_ky_vong', 'lat', 'lon',
            'geo_method', 'quan_cu_theo_toa_do', 'khop_quan', 'can_kiem_tra', 'geo_query', 'geo_match']
    pts[cols].to_csv(OUT, index=False, encoding='utf-8-sig')
    print(pts.geo_method.value_counts().to_string())
    print('khớp quận kỳ vọng:', int(pts.khop_quan.sum()), '/', len(pts), '| cần kiểm tra:', int(pts.can_kiem_tra.sum()))
    assert len(pts) == 290, len(pts)


if __name__ == '__main__':
    main()
