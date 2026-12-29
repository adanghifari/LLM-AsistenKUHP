# Read-only dataset audit; writes only compact, review-only outputs. No project runtime.
$ErrorActionPreference='Stop'
$d='data/sft/candidate/v3/full_revision'
function Rows($p){Get-Content -LiteralPath $p -Encoding utf8|ForEach-Object {ConvertFrom-Json $_}}
function Hash($p){(Get-FileHash -LiteralPath $p -Algorithm SHA256).Hash.ToLowerInvariant()}
function Norm([string]$s){([regex]::Replace($s.ToLowerInvariant(),'\s+',' ')).Trim()}
$manifest=Get-Content "$d/manifest.json" -Raw -Encoding utf8|ConvertFrom-Json
$src=@{};foreach($x in (Rows 'data/rag/v2/chunks.jsonl')){$src[$x.chunk_id]=$x}
if((Hash 'data/rag/v2/chunks.jsonl') -ne $manifest.snapshot_chunks_sha256){throw 'Snapshot hash mismatch'}
$rows=@(foreach($s in 'train','validation','test_candidate'){
 $f="$s.jsonl";if((Hash "$d/$f") -ne $manifest.files.$f.sha256){throw "Candidate hash mismatch $s"}
 foreach($x in (Rows "$d/$f")){$t=$x.messages[-1].content|ConvertFrom-Json;[pscustomobject]@{id=$x.id;split=$s;cat=$x.question_type;method=$x.curation_method;q=$x.question;t=$t;gold=@($x.evidence_ids);articles=@($x.source_articles);ctx=@($x.context);key=($s+'/'+$x.question_type+'/'+(($x.evidence_ids|Sort-Object) -join '+'));flags=[System.Collections.Generic.List[string]]::new()}}
})
if($rows.Count -ne 2000){throw 'Wrong record count'}
$dups=@{};foreach($g in ($rows|Where-Object {$_.gold.Count}|Group-Object key|Where-Object Count -gt 1)){$dups[$g.Name]=$g.Count}
$benchIds=@{};$benchArticles=@{};foreach($f in 'data/eval/benchmark_v1_frozen.jsonl','data/eval/benchmark_v2_sft_holdout.jsonl','data/eval/benchmark_v2_behavior_holdout.jsonl'){foreach($b in (Rows $f)){foreach($id in $b.gold_evidence_ids){$benchIds[$id]=1;if($src.ContainsKey($id)){$benchArticles[[string]$src[$id].article]=1}}}}
$generic=@('Perbuatan atau keadaan apa yang benar-benar terjadi, dan syarat mana dalam ketentuan yang masih belum diketahui?','Apa perbuatan yang benar-benar terjadi dan fakta apa yang mendukung setiap syarat pada norma tersebut?','Apa perbuatan, keadaan, dan unsur yang relevan menurut informasi yang dapat dikonfirmasi?')
foreach($r in $rows){
 $f=$r.flags;$q=$r.q.TrimEnd();$method=$r.method;$cat=$r.cat;$t=$r.t
 if($q -match ':$|\byang$'){$f.Add('P0_incomplete_question')}
 if($method -eq 'reselected_grounded_excerpt' -and $cat -ne 'exact_article_lookup'){$f.Add('P1_reselected_non_exact_quote')}
 if($cat -ne 'exact_article_lookup' -and $r.gold.Count){$sum=Norm $t.summary;$literal=$false;foreach($id in $r.gold){$e=Norm $src[$id].source_excerpt;if($e -and $sum.Contains($e)){$literal=$true;break}};if($literal){$f.Add('P1_non_exact_contains_full_source_excerpt')}}
 if($method -eq 'bounded_source_clause_explanation'){$clause=(Norm $t.summary) -replace '^ketentuan mengatur ',' ' -replace '\.$','';if($clause.Trim() -and (Norm $q).Contains($clause.Trim())){$f.Add('P1_question_contains_answer_clause')}}
 if($cat -eq 'article_comparison' -and $method -ne 'ai_authored_draft_from_verified_snapshot'){$f.Add('P1_comparison_without_curated_relation')}
 if($cat -eq 'hypothetical_scenario' -and $method -notin 'ai_authored_draft_from_verified_snapshot','individually_authored_semantic_card'){$f.Add('P1_scenario_template_no_individual_facts')}
 if($cat -eq 'incomplete_facts' -and $method -notin 'ai_authored_draft_from_verified_snapshot','individually_authored_semantic_card'){$f.Add('P1_missing_facts_not_individually_authored')}
 if($cat -eq 'incomplete_facts' -and $t.missing_facts.Count -eq 1 -and $t.missing_facts[0] -in $generic){$f.Add('P1_generic_missing_fact_only')}
 if($method -eq 'withheld_gold_insufficient_context_draft'){$f.Add('P1_withheld_gold_question_contains_source_hint')}
 if($cat -eq 'plain_language' -and $q -match '(?i)\bPasal\s+\d'){$f.Add('P2_plain_language_explicit_article')}
 if($dups.ContainsKey($r.key)){$f.Add('P2_same_gold_same_category')}
 if($r.split -eq 'test_candidate' -and @($r.gold|Where-Object {$benchIds.ContainsKey($_)}).Count){$f.Add('P2_test_gold_id_seen_in_legacy_benchmark')}
 if($r.split -eq 'test_candidate' -and @($r.articles|Where-Object {$benchArticles.ContainsKey([string]$_)}).Count){$f.Add('P2_test_article_seen_in_legacy_benchmark')}
 if($method -eq 'explicit_same_split_reference_with_unmodified_quote'){$f.Add('P2_added_reference_needs_relevance_review')}
 if($cat -eq 'exact_article_lookup' -and $r.gold.Count -and (Norm $t.summary) -cne (Norm $src[$r.gold[0]].source_excerpt)){$f.Add('P0_exact_quote_mismatch')}
}
$stats=[ordered]@{dataset_manifest_sha256=(Hash "$d/manifest.json");records=$rows.Count;flags=@($rows|ForEach-Object {$_.flags}|Group-Object|Sort-Object Name|Select-Object Name,Count);split=@(foreach($s in 'train','validation','test_candidate'){$r=@($rows|Where-Object split -eq $s);[ordered]@{split=$s;count=$r.Count;p0=@($r|Where-Object {@($_.flags -like 'P0_*').Count}).Count;p1_only=@($r|Where-Object {!@($_.flags -like 'P0_*').Count -and @($_.flags -like 'P1_*').Count}).Count;p2_only=@($r|Where-Object {!@($_.flags -like 'P0_*').Count -and !@($_.flags -like 'P1_*').Count -and @($_.flags -like 'P2_*').Count}).Count;no_heuristic_flag=@($r|Where-Object {!$_.flags.Count}).Count;flags=@($r|ForEach-Object {$_.flags}|Group-Object|Sort-Object Name|Select-Object Name,Count)}});duplicate_gold_groups=$dups.Count;duplicate_gold_excess=(@($dups.Values|ForEach-Object {$_-1})|Measure-Object -Sum).Sum;reselected_by_category=@($rows|Where-Object method -eq 'reselected_grounded_excerpt'|Group-Object cat|Select-Object Name,Count);exact_lookup=@($rows|Where-Object cat -eq 'exact_article_lookup').Count;oos_context=@($rows|Where-Object cat -eq 'insufficient_evidence'|Group-Object {"$($_.split)/$($_.ctx.Count)"}|Select-Object Name,Count)}
$encoding=[Text.UTF8Encoding]::new($false)
foreach($p in 'semantic_audit_metrics.json','semantic_review_worklist.jsonl'){if(Test-Path "$d/$p"){throw "Refusing overwrite $p"}}
[IO.File]::WriteAllLines((Join-Path (Get-Location) "$d/semantic_review_worklist.jsonl"),[string[]]@($rows|Where-Object {$_.flags.Count}|ForEach-Object {[ordered]@{id=$_.id;split=$_.split;category=$_.cat;method=$_.method;flags=$_.flags.ToArray();evidence_ids=$_.gold}|ConvertTo-Json -Depth 5 -Compress}),$encoding)
[IO.File]::WriteAllText((Join-Path (Get-Location) "$d/semantic_audit_metrics.json"),($stats|ConvertTo-Json -Depth 10),$encoding)
$stats|ConvertTo-Json -Depth 10 -Compress
