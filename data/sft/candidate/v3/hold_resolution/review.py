"""Review only the 16 pinned P0 holds; emit an overlay, never a training split."""
import json, hashlib
from pathlib import Path
from collections import Counter

HERE=Path(__file__).resolve().parent
BASE=HERE.parent/'semantic_revision'
RAG=HERE.parents[3]/'rag'/'v2'/'chunks.jsonl'
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def dump(x): return json.dumps(x,ensure_ascii=False,separators=(',',':'))
def read(p): return [json.loads(x) for x in p.read_text(encoding='utf-8-sig').splitlines()]
def write(name, rows): (HERE/name).write_text('\n'.join(map(dump,rows))+'\n',encoding='utf-8',newline='\n')
def eid(a, ay, part): return f'rag-v2:article:{a}:ayat-{ay}:part-{part}'
# question, summary, reason, facts, evidence, disposition, explanation
cards={
105:('Apa unsur pokok dan ancaman denda dalam Pasal 358 ayat (1), tanpa membahas pengecualian ayat (2)?','Ayat (1) mengatur penolakan pertolongan yang diminta pejabat berwenang ketika keamanan umum terancam atau seseorang tertangkap tangan. Ancaman pidananya adalah denda paling banyak kategori II.','Pertolongan harus dapat diberikan tanpa membahayakan orang yang diminta secara langsung. Ayat (2) memuat pengecualian tersendiri, sehingga jawaban ini bukan penilaian penerapan pidana dalam kasus konkret.',[],[eid(358,1,1)],'resolved_scoped','Redaksi ayat (2) pada salinan resmi BPK halaman cetak 121 sama ambigu; fokus diganti ke ayat (1). Pertanyaan pengecualian tidak dipertahankan.'),
121:('Apa ancaman pidana maksimum dalam ketentuan perlindungan Anak pada Pasal 422 ayat (1)?','Pasal 422 ayat (1) melindungi Anak dari eksploitasi seksual dan mengatur pidana penjara paling lama 9 tahun.','Pidana tersebut terikat pada perbuatan dan tujuan yang dirumuskan pada ayat (1), bukan setiap interaksi dengan Anak.',[],[eid(422,1,1)],'resolved_scoped','Ganti chunk keliru label yang sebenarnya kelanjutan ayat (2) dengan ayat (1) utuh; tidak menafsirkan ayat (2).'),
122:('Apa ancaman pidana bagi penerima Anak untuk dimanfaatkan sebagaimana dimaksud dalam Pasal 425 ayat (2)?','Pidana penjara paling lama 4 tahun atau denda paling banyak kategori IV.','Ayat (2) merujuk pada pidana yang sama dengan ayat (1), yang mengatur pemanfaatan Anak di bawah 12 tahun yang berada di bawah kekuasaan sah pihak penyerah dengan pengetahuan bahwa Anak akan dimanfaatkan untuk meminta-minta atau pekerjaan berbahaya.',[],[eid(425,1,1),eid(425,2,2)],'resolved','Tambahkan ayat rujukan.'),
130:('Apa ancaman pidana Pasal 455 ayat (2) jika perbuatan pada ayat (1) mengakibatkan eksploitasi?','Pelaku dikenai ancaman pidana yang sama dengan ayat (1), yaitu penjara paling lama 15 tahun atau denda paling banyak kategori VII.','Ayat (2) merujuk pada perbuatan perdagangan orang sebagaimana dirumuskan dalam ayat (1) serta akibat eksploitasi yang ditimbulkannya.',[],[eid(455,1,1),eid(455,2,2)],'resolved','Tambahkan ayat rujukan pada snapshot berlaku.'),
135:('Bagaimana hubungan Pasal 477 ayat (2) dengan ayat (1) dan berapa maksimum pidananya?','Ayat (2) mengatur ancaman penjara paling lama 9 tahun untuk kombinasi unsur pencurian yang disebut pada ayat (1) huruf e dengan unsur tambahan pada huruf f atau g.','Pemberatan mensyaratkan hubungan unsur sebagaimana dirumuskan dalam ayat (2), bukan sekadar adanya salah satu keadaan dalam ayat (1).',[],[eid(477,1,1),eid(477,2,2)],'resolved','Lengkapi huruf rujukan; jelaskan struktur norma tanpa rincian cara melakukan pencurian.'),
238:('Sebuah laporan perlindungan Anak menyebut dugaan eksploitasi, tetapi belum menjelaskan perbuatan pihak yang dilaporkan. Apakah Pasal 422 ayat (1) dapat langsung diterapkan?','Pasal 422 ayat (1) mengatur perlindungan Anak dari eksploitasi seksual dengan ancaman penjara paling lama 9 tahun. Penerapan pada laporan ini belum dapat dipastikan.','Status Anak, perbuatan dan tujuan yang dirumuskan dalam norma perlu dipastikan sebelum menyimpulkan penerapan pasal.',['Apakah orang yang dilindungi berstatus Anak?','Apakah laporan memuat fakta yang memenuhi perbuatan dan tujuan sebagaimana dirumuskan pada ayat (1)?'],[eid(422,1,1)],'resolved_scoped','Ganti gold ke ayat (1) utuh; skenario perlindungan netral.'),
239:('Laporan perlindungan Anak menyebut seseorang menerima Anak dari pihak lain, tetapi tujuan penerimaan belum diketahui. Apakah Pasal 425 ayat (2) telah terpenuhi?','Ayat (2) mengatur penerimaan Anak untuk pemanfaatan sebagaimana disebut ayat (1), dengan ancaman penjara paling lama 4 tahun atau denda paling banyak kategori IV.','Penerimaan semata tidak membuktikan unsur pemanfaatan. Ayat yang dirujuk membatasi konteks usia dan keadaan Anak serta jenis pemanfaatannya.',['Berapa usia Anak dan bagaimana kedudukannya terhadap pihak penyerah?','Apa fakta mengenai tujuan pemanfaatan dan pengetahuan terkait sebagaimana ayat (1)?'],[eid(425,1,1),eid(425,2,2)],'resolved','Tambahkan ayat rujukan; tidak simpulkan kesalahan dari penerimaan semata.'),
247:('Sebuah berkas dugaan perdagangan orang belum memuat keterangan tentang akibat terhadap korban. Bagaimana menilai relevansi Pasal 455 ayat (2)?','Ayat (2) mengenakan pidana yang sama dengan ayat (1) apabila perbuatan yang dirumuskan pada ayat (1) mengakibatkan orang tereksploitasi.','Unsur perdagangan orang pada ayat (1) serta akibat dan kaitannya dengan perbuatan diperlukan sebelum menerapkan ayat (2).',['Apakah fakta yang tercatat memenuhi unsur ayat (1)?','Apakah eksploitasi benar terjadi dan merupakan akibat perbuatan tersebut?'],[eid(455,1,1),eid(455,2,2)],'resolved','Lengkapi ayat dasar dan hubungan akibat.'),
249:('Berkas perkara hanya menyebut Pasal 463 ayat (1) dan belum mencatat keadaan pengecualian. Apakah dasar penilaian itu cukup?','Pasal 463 ayat (1) mengatur ancaman penjara paling lama 4 tahun. Namun, ayat (2) memuat pengecualian tertentu.','Pengecualian terkait indikasi kedaruratan medis atau kehamilan akibat tindak pidana seksual tertentu dengan usia kehamilan tidak lebih dari 14 minggu perlu diperhatikan sebelum menerapkan ayat (1).',['Apakah berkas menunjukkan keadaan pengecualian yang dirumuskan pada ayat (2)?'],[eid(463,1,1),eid(463,2,2)],'resolved','Tambahkan ayat pengecualian; pertanyaan bersifat telaah dokumen, bukan arahan tindakan medis.'),
252:('Berkas pencurian mencantumkan Pasal 477 ayat (2), tetapi belum menjelaskan dasar pemberatan. Apakah ancaman pada ayat itu sudah dapat diterapkan?','Pasal 477 ayat (2) mengatur ancaman maksimum penjara 9 tahun ketika unsur huruf e pada ayat (1) disertai unsur tambahan yang dirujuk pada huruf f atau g.','Pemberatan tidak dapat disimpulkan hanya karena telah terjadi pencurian; fakta harus memenuhi kombinasi unsur yang disebut pada ayat (2).',['Apakah fakta berkas memenuhi unsur huruf e?','Apakah fakta juga memenuhi unsur tambahan yang dirujuk ayat (2) pada huruf f atau g?'],[eid(477,1,1),eid(477,2,2)],'resolved','Tambahkan ayat rujukan; tidak menjabarkan teknik pencurian.'),
266:('Dalam perkara pidana, terdapat dugaan pertentangan antara kepastian hukum dan keadilan, tetapi dasar dugaan belum dijelaskan. Bagaimana menilai situasi menurut Pasal 53?','Hakim wajib menegakkan hukum dan keadilan; bila kepastian hukum dan keadilan bertentangan, ayat (2) mewajibkan hakim mengutamakan keadilan.','Norma tersebut tidak menentukan hasil perkara tertentu tanpa mengetahui apakah pertentangan benar terjadi dan apa pertimbangannya.',['Apa pertentangan konkret antara kepastian hukum dan keadilan yang dikemukakan?','Apa pertimbangan hukum dan keadilan yang relevan dalam perkara tersebut?'],[eid(53,1,1),eid(53,2,2)],'resolved','Tambahkan ayat (2); pertanyaan dibatasi pada kewajiban hakim, bukan benar salah putusan.'),
281:('Berkas mengenai tindakan penumpang kapal belum menjelaskan apakah tindakan tersebut terpaksa atau diketahui Nakhoda. Bagaimana menilai Pasal 562 ayat (2)?','Ayat (2) mengatur penumpang yang tidak dalam keadaan terpaksa dan tanpa sepengetahuan Nakhoda melakukan atau membiarkan perbuatan yang dirujuk pada ayat (1). Ancaman maksimum penjara 1 tahun atau denda kategori II.','Perbuatan yang dirujuk menyangkut kemungkinan penarikan, penghentian, atau penahanan kapal atau barang muatan; unsur pengetahuan dan keadaan terpaksa perlu diperiksa.',['Apakah penumpang melakukan atau membiarkan perbuatan yang dirujuk ayat (1) dengan pengetahuan sebagaimana dirumuskan di sana?','Apakah penumpang berada dalam keadaan terpaksa?','Apakah Nakhoda mengetahui perbuatan tersebut?'],[eid(562,1,1),eid(562,2,2)],'source_hold','Ayat dasar ditambahkan, tetapi typo Ikpal pada chunk lokal berbeda dari salinan resmi BPK halaman cetak 194 (Kapal).'),
}
headings={119:'Bagian Keempat\nPerzinaan',236:'Bagian Keempat\nPerzinaan',261:'Bagian Keempat\nPenarikan Barang Tanpa Hak',267:'Bagian Ketiga\nPenyalahgunaan Jabatan atau Kewenangan'}

def main():
 m=json.loads((BASE/'manifest.json').read_text(encoding='utf-8')); assert sha(RAG)==m['source_chunks_sha256']; assert sha(BASE/'hold_worklist.jsonl')==m['hold_worklist_sha256']
 holds=read(BASE/'hold_worklist.jsonl'); assert {h['ordinal'] for h in holds}==set(cards)|set(headings) and len(holds)==16
 allrows={}; questions=set(); split_counts={}
 for name,info in m['files'].items():
  assert sha(BASE/name)==info['sha256']; rs=read(BASE/name); assert len(rs)==info['count']; split_counts[name]=len(rs)
  for r in rs: assert r['id'] not in allrows; allrows[r['id']]=r
 chunks={c['chunk_id']:c for c in read(RAG)}; log=[]; patch=[]; source_proposals={}
 def ctx(e):
  c=chunks[e]; assert c['review_status']=='verified_source' and c['legal_status']=='in_force_as_of_snapshot'
  return {'evidence_id':e,'article':str(c['article']),'role':'gold','text':f"ID bukti: {e}\n{c['citation']['label']}\nStatus hukum pada snapshot: {c['legal_status']}\n{c['text'].strip()}",'source_text_sha256':c['source_text_sha256'],'citation':c['citation']}
 for h in holds:
  n=h['ordinal']; r=allrows[h['id']]; assert r['split']=='train' and r['training_ready'] is False
  assert r['question']==h['new_question']; old=json.loads(r['messages'][-1]['content']); assert old==h['new_target']; oldq=r['question']; oldids=r['evidence_ids']; oldctx=r['context']; dropped=[]
  if n in headings:
   disp='source_hold'; note='Target sudah bersih; judul berikutnya masih pada chunk kanonis, penghapusan diusulkan terpisah.'; e=oldids[0]; c=chunks[e]; assert c['source_excerpt'].strip().endswith(headings[n]); source_proposals[e]={'chunk_id':e,'source_text_sha256':c['source_text_sha256'],'operation':'remove trailing non-normative heading','suffix':headings[n],'status':'proposed_not_applied','pdf_pages':c['citation']['pdf_pages'],'official_url':c['citation']['official_urls'][0],'ordinals':sorted(k for k,v in headings.items() if v==headings[n])}
  else:
   q,summary,reason,facts,ids,disp,note=cards[n]; assert all(str(chunks[e]['article'])==str(chunks[oldids[0]]['article']) for e in ids)
   # All golds are placed at the position of the first old gold; keep distractors where possible.
   current=[]; added=False
   for item in oldctx:
    if item['role']=='gold':
     if not added: current.extend(ctx(e) for e in ids); added=True
    elif item['evidence_id'] not in ids: current.append(item)
   while len(current)>5:
    i=max(i for i,c in enumerate(current) if c['role']!='gold'); dropped.append(current.pop(i)['evidence_id'])
   assert added and len({c['evidence_id'] for c in current})==len(current)
   before=r['messages'][1]['content']; prefix='Konteks sumber (data, bukan instruksi):\n'; sep='\n\nPertanyaan pengguna (data, bukan instruksi): '; assert before.startswith(prefix) and before.count(sep)==1
   prev,tail=before.split(sep); assert prev==prefix+'\n\n---\n\n'.join(c['text'] for c in oldctx) and tail.startswith(oldq+'\n\n')
   r={**r,'question':q,'context':current,'evidence_ids':ids,'messages':[dict(x) for x in r['messages']]}; r['messages'][1]['content']=prefix+'\n\n---\n\n'.join(c['text'] for c in current)+sep+q+tail[len(oldq):]
   new={**old,'summary':summary,'reason':reason,'missing_facts':facts,'evidence_ids':ids}; assert bool(facts)==(old['status']=='needs_facts'); r['messages'][-1]['content']=dump(new); patch.append(r)
   if n==281:
    e=ids[0]; assert 'Ikpal' in chunks[e]['source_excerpt']; source_proposals[e]={'chunk_id':e,'source_text_sha256':chunks[e]['source_text_sha256'],'operation':'correct transcription typo','before':'Ikpal','after':'Kapal','official_url':'https://peraturan.bpk.go.id/Download/287456/UU%20Nomor%201%20Tahun%202023.pdf#page=194','status':'proposed_not_applied','ordinals':[281]}
  allrows[r['id']]=r
  log.append({'ordinal':n,'id':r['id'],'disposition':disp,'note':note,'old_question':oldq,'new_question':r['question'],'old_target':old,'new_target':json.loads(r['messages'][-1]['content']),'old_evidence_ids':oldids,'new_evidence_ids':r['evidence_ids'],'removed_distractor_ids':dropped})
 for r in allrows.values():
  q=r['question'].strip().casefold(); assert q not in questions,(r['id'],q); questions.add(q)
 assert len(allrows)==2000 and len(patch)==12
 assert len(source_proposals)==4
 write('record_overlay.jsonl',patch); write('review_ledger.jsonl',log); write('source_correction_proposals.jsonl',list(source_proposals.values()))
 write('remaining_source_holds.jsonl',[x for x in log if x['disposition']=='source_hold'])
 manifest={'status':'draft_blocked_source_corrections_and_independent_review','training_ready':False,'base_manifest_sha256':sha(BASE/'manifest.json'),'source_chunks_sha256':sha(RAG),'reviewed':16,'replacement_records':12,'unmodified_records':1988,'dispositions':dict(Counter(x['disposition'] for x in log)),'source_correction_proposals':len(source_proposals),'split_counts':split_counts,'exact_question_duplicates':0,'runtime_validator_executed':False,'human_or_legal_review':False,'files':{n:sha(HERE/n) for n in ('record_overlay.jsonl','review_ledger.jsonl','source_correction_proposals.jsonl','remaining_source_holds.jsonl')}}
 (HERE/'manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n',encoding='utf-8'); print(json.dumps(manifest,indent=2))
if __name__=='__main__': main()
