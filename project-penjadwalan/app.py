from flask import Flask, render_template, request, redirect, url_for, flash

app = Flask(__name__)
app.secret_key = "secret_key_rizki"

data_master = {"lab": [], "praktikum": [], "dosen": [], "waktu": []}
hasil_jadwal = []
conflict_log = "" 

@app.route('/')
def index():
    return render_template('index.html', data=data_master, hasil=hasil_jadwal, log=conflict_log)

@app.route('/add_<type>', methods=['POST'])
def add_data(type):
    item = request.form.to_dict()
    data_master[type].append(item)
    flash(f"Data {type} berhasil ditambahkan!", "success")
    return redirect(url_for('index'))

@app.route('/delete/<type>/<int:index>')
def delete_data(type, index):
    if 0 <= index < len(data_master[type]):
        data_master[type].pop(index)
        flash(f"Data {type} berhasil dihapus!", "warning")
    return redirect(url_for('index'))

@app.route('/reset')
def reset():
    global data_master, hasil_jadwal, conflict_log
    data_master = {"lab": [], "praktikum": [], "dosen": [], "waktu": []}
    hasil_jadwal = []
    conflict_log = ""
    return redirect(url_for('index'))

@app.route('/send_wa/<dosen>/<slot>/<lab>/<ruangan>/<gender>')
def send_wa(dosen, slot, lab, ruangan, gender):
    sapaan = "Bapak" if gender == "Pria" else "Ibu"
    pesan = (f"Assalamulaikum warahmatullahi wabarakatuh {sapaan} {dosen}, "
            f"jadwal praktikum telah diatur pada: {slot} di {lab} (Ruangan: {ruangan}). "
            f"Mohon kehadirannya tepat waktu. Terima kasih.")
    return redirect(f"https://wa.me/?text={pesan}")

@app.route('/delete_jadwal/<int:index>')
def delete_jadwal(index):
    global hasil_jadwal
    if 0 <= index < len(hasil_jadwal):
        data_hapus = hasil_jadwal.pop(index)
        dosen = data_hapus['dosen']
        sapaan = "Bapak" if data_hapus['gender'] == "Pria" else "Ibu"
        pesan = f"PEMBERITAHUAN: Halo {sapaan} {dosen}, jadwal praktikum {data_hapus['praktikum']} di {data_hapus['ruangan']} TELAH DIHAPUS."
        flash(f"Jadwal dibatalkan.", "warning")
        return redirect(f"https://wa.me/?text={pesan}")
    return redirect(url_for('index'))

def is_valid(assignment, praktikum, lab, dosen, slot):
    global conflict_log
    # Hindari jam istirahat (contoh jam 12)
    if "12:" in slot['jam_mulai']: return False
    
    slot_identitas = f"{slot['hari']}, {slot['jam_mulai']}-{slot['jam_selesai']}"
    
    for scheduled in assignment:
        # VALIDASI BENTROK RUANGAN: Ruangan yang sama tidak boleh dua jadwal di jam yang sama
        if scheduled['ruangan'] == lab['ruangan'] and scheduled['slot'] == slot_identitas:
            conflict_log = f"Bentrok Ruangan: Ruangan {lab['ruangan']} sudah terisi pada {slot_identitas}"
            return False
        
        # VALIDASI BENTROK DOSEN: Satu dosen tidak bisa di dua tempat pada jam yang sama
        if scheduled['dosen_id'] == dosen['nama_dosen'] and scheduled['slot'] == slot_identitas:
            conflict_log = f"Bentrok Dosen: {dosen['nama_dosen']} sudah mengajar di jam lain pada {slot_identitas}"
            return False
    
    # Validasi Kapasitas
    if int(lab['kapasitas']) < int(praktikum['jumlah_mahasiswa']):
        conflict_log = f"Kapasitas: Ruangan {lab['ruangan']} terlalu kecil untuk {praktikum['nama_praktikum']}"
        return False
        
    # Validasi Jenis Lab
    if lab['jenis_lab'].strip().lower() != praktikum['jenis_lab'].strip().lower():
        return False
    return True

def solve_backtracking(praktikum_list, assignment):
    if not praktikum_list: return assignment
    prak = praktikum_list[0]
    
    for lab in data_master['lab']:
        for dosen in data_master['dosen']:
            # Pencocokan keahlian
            if prak['nama_praktikum'].strip().lower() in dosen['keahlian'].strip().lower():
                for slot in data_master['waktu']:
                    if is_valid(assignment, prak, lab, dosen, slot):
                        is_critical = int(lab['kapasitas']) - int(prak['jumlah_mahasiswa']) <= 5
                        slot_str = f"{slot['hari']}, {slot['jam_mulai']}-{slot['jam_selesai']}"
                        new_assignment = assignment + [{
                            'praktikum': prak['nama_praktikum'], 'lab': lab['nama_lab'],
                            'ruangan': lab['ruangan'], 'lab_id': lab['nama_lab'], 
                            'dosen': dosen['nama_dosen'], 'dosen_id': dosen['nama_dosen'], 
                            'slot': slot_str, 'hari': slot['hari'], 
                            'critical': is_critical, 'gender': dosen['gender']
                        }]
                        result = solve_backtracking(praktikum_list[1:], new_assignment)
                        if result: return result
    return None

@app.route('/generate')
def generate():
    global hasil_jadwal, conflict_log
    conflict_log = ""
    solusi = solve_backtracking(data_master['praktikum'], [])
    if solusi:
        hasil_jadwal = sorted(solusi, key=lambda x: x['hari'])
        flash("Jadwal Berhasil Dioptimasi!", "success")
    else:
        hasil_jadwal = []
        if not conflict_log: conflict_log = "Tidak ditemukan kombinasi yang sesuai."
        flash("Gagal: Bentrok aturan!", "danger")
    return redirect(url_for('index'))

if __name__ == '__main__':
    app.run(port=3000, debug=True)