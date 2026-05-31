from db_config import get_database

# Test updating event's participant list

db = get_database()
sukien = db['sukien']
sinhvien = db['sinhvien']

print('Events masks:', [e.get('mask') for e in sukien.find()])
mask = 'SK001'

event = sukien.find_one({'mask': mask})
print('Before:', event.get('mask'), 'slthamgia=', event.get('slthamgia'), 'num participants=', len(event.get('dssinhvien_thamgia', [])))

# choose a student to add
sv = sinhvien.find_one({'mssv': '2051012005'})
print('Student to add:', sv)

# prepare new list
new_list = event.get('dssinhvien_thamgia', []).copy()
# avoid duplicate
if sv and not any(x.get('mssv') == sv.get('mssv') for x in new_list):
    new_entry = {
        'mssv': sv.get('mssv'),
        'hoten': sv.get('hoten'),
        'lop': sv.get('lop'),
        'nganh': sv.get('nganh'),
        'tgiancheck_in': None,
        'tgiancheck_out': None,
        'trangthai': 'Chưa điểm danh',
        'trangthai_chkin': None
    }
    new_list.append(new_entry)
    res = sukien.update_one({'mask': mask}, {'$set': {'dssinhvien_thamgia': new_list, 'slthamgia': len(new_list)}})
    print('Update result:', getattr(res, 'modified_count', None))
else:
    print('Student already in list or not found')

# Fetch updated
updated = sukien.find_one({'mask': mask})
print('After:', updated.get('mask'), 'slthamgia=', updated.get('slthamgia'), 'num participants=', len(updated.get('dssinhvien_thamgia', [])))
print('Participants mssv:', [x.get('mssv') for x in updated.get('dssinhvien_thamgia', [])])
