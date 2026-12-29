"""Persist the explicit, record-by-record Batch 001 context review only."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
def read(name):
    return [json.loads(line) for line in (ROOT / name).read_text(encoding='utf-8').splitlines()]
def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

NOTES = '''Definisi nakhoda tersedia dan awak kapal tersedia; pembeda anak buah kapal belum lengkap, tetapi abstention total berisiko mengabaikan dukungan parsial.
Definisi anak buah kapal dan nakhoda bersama-sama memberi dukungan parsial mengenai awak kapal; abstention total perlu ditelaah kembali.
Awak kapal dan pengecualian nakhoda dalam definisi anak buah kapal tersedia; kedudukan nakhoda tidak lengkap, tetapi konteks tidak sepenuhnya tidak relevan.
Pasal 19 membahas pengecualian percobaan yang berbeda; Pasal 17 dan 14 tidak menyediakan syarat Pasal 18 yang ditanyakan.
Konteks kosong; definisi pesawat udara tidak tersedia.
Definisi dinas penerbangan berbeda dari dalam penerbangan; norma keselamatan tidak menetapkan awal dan akhir periode yang ditanyakan.
Definisi dalam penerbangan bukan batas waktu dinas penerbangan; Pasal 582 hanya memakai istilah tersebut.
Definisi penerbangan, dinas penerbangan dan pesawat udara tidak mendefinisikan malam.
Definisi korban dan akibat pada norma lain tidak menjelaskan larangan Pasal 188.
Norma denda, pengulangan dan perbuatan lain tidak mengatur percobaan dalam Pasal 19.
Konteks kosong; ketentuan pemberontakan tidak tersedia.
Pidana tambahan, pidana pengganti dan kode akses tidak menjelaskan hubungan luar negeri dalam Pasal 195.
Permufakatan umum dan informasi pertahanan tidak menyediakan rujukan khusus Pasal 196.
Rahasia negara dalam Pasal 208 merupakan norma berbeda; larangan khusus Pasal 197 tidak tersedia.
Perekrutan tentara asing dan pengecualian personel tidak menetapkan tanggung jawab perunding Pasal 198.
Penuntutan ekstrateritorial, perekrutan dan pejabat sipil tidak menyediakan norma Pasal 199 yang diminta.
Konteks kosong; hukum yang hidup dalam masyarakat tidak tersedia.
Perundingan, rahasia negara dan pengecualian personel bukan ketentuan perekrutan Pasal 201.
Klaim kekuatan gaib dan dokumen pendaftaran kapal tidak menjawab kerahasiaan informasi negara.
Pemalsuan surat, sitaan dan perkawinan tidak menetapkan perbuatan terhadap rahasia negara Pasal 208.
Penyebaran penawaran tindak pidana, penerbitan dan pencemaran tertulis tidak boleh digeneralisasi menjadi unsur khusus Pasal 219.
Percobaan dan pertimbangan pemidanaan tidak menetapkan syarat pengulangan Pasal 23.
Konteks kosong; bendera negara sahabat tidak tersedia.
Lagu kebangsaan dan bendera negara sahabat berbeda dari lambang negara dalam Pasal 236.
Pasal 239 mengatur bentuk komersial, berbeda dari perubahan lagu dengan maksud menghina pada Pasal 238; norma yang diminta tidak tersedia.
Pasal 238 mengatur perubahan dengan maksud menghina, bukan bentuk komersial Pasal 239; kesamaan objek lagu tidak cukup.
Alternatif pidana dan permufakatan bukan penetapan delik aduan dalam Pasal 24 ayat (2).
Definisi waktu penerbangan, malam dan batas usia tidak menetapkan akibat profesi Pasal 243 ayat (2).
Konteks kosong; larangan Pasal 249 tidak tersedia.
Penyebaran penghinaan, penerbitan, pencetakan dan definisi elektronik tidak membuktikan penawaran sarana tindak pidana Pasal 250.
Perkawinan dan rahasia negara tidak menjelaskan klaim kekuatan gaib Pasal 252.
Pesta atau keramaian umum dalam Pasal 274 berbeda dari demonstrasi Pasal 256; tidak boleh menyamakan izin dengan pemberitahuan.
Sitaan, perlindungan lokasi saksi, makam dan kewajiban saksi tidak menyediakan perlindungan komunikasi elektronik Pasal 258.
Pengaduan korban meninggal dan bentuk pengaduan tidak menetapkan pihak pengadu pada pengampuan Pasal 26.
Konteks kosong; penyebaran berita bohong tidak tersedia.
Pasal 263 mensyaratkan berita diketahui bohong; ini tidak menjelaskan berita tidak pasti atau tidak lengkap dalam Pasal 264.
Kegaduhan sidang dan gangguan pemakaman berbeda dari rapat umum yang sah dalam Pasal 266.
Peradilan, keramaian, rapat umum dan kebebasan bergerak tidak menyediakan norma jalan masuk atau upacara pemakaman Pasal 268.
Tanda batas tanah dan alat pengamanan penerbangan bukan perlindungan makam Pasal 269.
Keluarga pengadu pada Pasal 26 ayat (3) terkait keadaan lain; tidak boleh dipindahkan menjadi ketentuan korban meninggal Pasal 27.
Konteks kosong; keramaian tempat umum tidak tersedia.
Pemberian informasi, pertolongan, demonstrasi dan minuman bukan pemberian barang kepada narapidana Pasal 276.
Sitaan dan lagu kebangsaan tidak menjelaskan batas memasuki tanah Pasal 277.
Gangguan banjir, kerumunan dan maklumat tidak menetapkan ketertiban sidang Pasal 279.
Penarikan dan pihak pengadu bukan cara pemberitahuan dan permohonan penuntutan Pasal 28.
Pemeriksaan jenazah dan hak saksi berkaitan dengan peradilan, tetapi tidak menyediakan unsur memaksa atau membujuk pejabat Pasal 281.
Konteks kosong; pemeriksaan jenazah untuk peradilan tidak tersedia.
Lokasi perlindungan saksi, jabatan dan maklumat bukan kewajiban hadir atau memberikan keterangan Pasal 285.
Hak saksi, putusan tetap, perbarengan dan keluarga pengadu tidak menetapkan kewajiban dalam kepailitan Pasal 286.
Kewajiban saksi dan kepailitan adalah panggilan dengan kapasitas berbeda; tidak menjawab panggilan pengampuan Pasal 288.'''.splitlines()

def main():
    manifest_path = ROOT / 'manifest.json'
    manifest = json.loads(manifest_path.read_text(encoding='utf-8'))
    for name, digest in manifest['files'].items():
        assert sha(ROOT / name) == digest, name
    selected = [r['id'] for r in read('change_ledger.jsonl') if r['phase'] == 'batch_001']
    records = {r['id']: r for r in read('record_overlay.jsonl')}
    chunks = {r['chunk_id']: r for r in read('chunks.corrected.jsonl')}
    assert len(selected) == len(NOTES) == 50 and len(set(selected)) == 50
    results = []
    for i, (rid, note) in enumerate(zip(selected, NOTES)):
        record = records[rid]
        assert rid.endswith(f'{71+i:04d}')
        target = json.loads(record['messages'][-1]['content'])
        assert target['status'] == 'out_of_scope' and target['evidence_ids'] == []
        assert record['question'] in record['messages'][1]['content']
        for context in record['context']:
            chunk = chunks[context['evidence_id']]
            assert chunk['text'].strip() in context['text']
            assert context['text'] in record['messages'][1]['content']
            assert chunk['source_text_sha256'] == context['source_text_sha256']
        results.append(dict(id=rid, question=record['question'],
            record_sha256=hashlib.sha256(json.dumps(record,ensure_ascii=False,sort_keys=True).encode()).hexdigest(),
            context_evidence_ids=[c['evidence_id'] for c in record['context']],
            assessment='partial_support_hold' if i < 3 else 'insufficient_for_requested_scope',
            disposition='hold_target_context_alignment' if i < 3 else 'retain_abstention_in_draft',
            rationale=note, reviewer_type='owner_delegated_ai', independent_legal_review=False,
            target_modified=False))
    output = ROOT / 'batch001_context_review.jsonl'
    assert not output.exists(), 'Review already exists; inspect before replacing.'
    output.write_text(''.join(json.dumps(r,ensure_ascii=False,separators=(',',':'))+'\n' for r in results),encoding='utf-8',newline='\n')
    manifest.update(p1_batch001_semantic_review_complete=True,
        p1_batch001_context_review={'reviewed':50,'retain_abstention_in_draft':47,
            'partial_support_hold':3,'independent_legal_review':False,'batch_ready':False},
        status='draft_batch001_context_reviewed_3_alignment_holds',training_ready=False)
    manifest['files'][output.name] = sha(output)
    manifest['files'][Path(__file__).name] = sha(Path(__file__))
    manifest_path.write_text(json.dumps(manifest,indent=2)+'\n',encoding='utf-8',newline='\n')
    print(json.dumps(manifest['p1_batch001_context_review']))

if __name__ == '__main__':
    main()
