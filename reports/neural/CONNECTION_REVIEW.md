# Review of 25 returned graph connections

The assistant read both exact returned passages for every sampled path, together with the question and source context. This is **not independent human annotation**. Selection used stable hashes and included five event candidates per corpus: 15 MultiHop-RAG and 10 SciFact packed paths from `event_graph_rerank`. It is a diagnostic sample, not a corpus-wide precision estimate.

There are 22 distinct questions, 25 distinct undirected passage pairs and 23 distinct undirected document pairs. Target passages were **useful in 7 cases, partial in 5, and unsupported in 13** under the rubric below. Only two selected pairs themselves answer or refute the full question. This does not evaluate all other results retrieved for those queries.

**Useful** means that the target directly supports or refutes at least one explicit query clause, including corroboration or an alternative source. **Partial** means relevant context without a specified relation/detail. **Unsupported** means the target lacks the requested fact. Entity identity and event interpretation are reviewed separately; a correct shared name does not make a link useful.

The entity findings include one cross-sport referent collision, three non-entity fragments, two incomplete Arp2/3 labels and one malformed radiation label. These categories must not be collapsed into a single false-merge percentage. Among the ten event-stratum paths, shared action words also link different actors, hypothetical versus completed acts, or words inside scientific names.

Source offsets and hashes are in [review_spans.json](review_spans.json); full structured annotations are in [connection_review.json](connection_review.json). Quoted source passages are not republished here. To re-read a case, reproduce the corresponding packed benchmark and match its `sample_key` in `artifacts/neural/<dataset>/packed/review_context.json`. That file contains both exact passages and the question. The committed source offsets refer to Unicode code points in the normalized documents, with exclusive end positions; the collector independently reconstructed and checked every sampled span.

| Case | Query | Entity | Target support | Entity assessment |
|---:|---|---|---|---|
| 1 | mhr-q1330 | chatgpt | unsupported | same_referent |
| 2 | mhr-q1802 | eu | useful | same_referent |
| 3 | mhr-q1738 | espn | unsupported | same_referent |
| 4 | mhr-q2144 | openai | partial | same_referent |
| 5 | mhr-q2377 | los angeles dodgers | useful | same_referent |
| 6 | mhr-q1231 | manchester united | unsupported | same_referent |
| 7 | mhr-q1243 | world cup | unsupported | different_referents |
| 8 | mhr-q1020 | update | unsupported | non_entity |
| 9 | mhr-q1989 | old trafford | partial | same_referent |
| 10 | mhr-q0520 | ftx | partial | same_referent |
| 11 | mhr-q2030 | inter miami | useful | same_referent |
| 12 | mhr-q1948 | superdraft | useful | same_referent |
| 13 | mhr-q2001 | travis kelce | unsupported | same_referent |
| 14 | mhr-q0186 | sports writers blog | partial | non_entity |
| 15 | mhr-q2144 | greg brockman | useful | same_referent |
| 16 | sci-q967 | arp2 | useful | underspecified_identifier |
| 17 | sci-q1385 | csmac | useful | same_referent |
| 18 | sci-q1014 | mtor | unsupported | same_referent |
| 19 | sci-q1216 | gpcrs | unsupported | same_referent |
| 20 | sci-q1175 | mda5 | partial | same_referent |
| 21 | sci-q1175 | n- | unsupported | non_entity |
| 22 | sci-q967 | arp2 | unsupported | underspecified_identifier |
| 23 | sci-q721 | sle | unsupported | same_referent |
| 24 | sci-q775 | ir- | unsupported | same_concept_malformed_label |
| 25 | sci-q275 | kras | unsupported | same_referent |

## Case 1: chatgpt

The source covers OpenAI's product updates; the target describes competing chatbots. Its launch is Google's Bard launch, not ChatGPT's launch, and it does not supply the queried vision/app-store evidence.

- Query: `mhr-q1330`; target rank: 7; link: `related_event_candidate` / `different_events`.
- Origin: [ChatGPT: Everything you need to know about the AI-powered chatbot](https://techcrunch.com/2023/09/28/chatgpt-everything-to-know-about-the-ai-chatbot/), `mhr-0048:c0001`, characters 775–1691 (end exclusive).
- Target: [One year later, ChatGPT is still alive and kicking](https://techcrunch.com/2023/11/30/one-year-later-chatgpt-is-still-alive-and-kicking/), `mhr-0047:c0002`, characters 1694–2465 (end exclusive).

## Case 2: eu

The target directly describes EU concerns about illegal content and disinformation on X, supplying one side of the comparison. The lexical event trigger comes from the noun reports in general regulatory obligations. No GPT-4 toxicity comparison is present in this pair.

- Query: `mhr-q1802`; target rank: 10; link: `related_event_candidate` / `nominal_trigger`.
- Origin: [EU fires urgent warning at Elon Musk’s X over illegal content and disinformation following Hamas attacks](https://techcrunch.com/2023/10/10/eu-dsa-warning-elon-musk-x/), `mhr-0025:c0000`, characters 0–979 (end exclusive).
- Target: [After warning, the EU opens investigation into X over alleged disinformation](https://techcrunch.com/2023/10/12/eu-x-investigation/), `mhr-0024:c0003`, characters 2807–3788 (end exclusive).

## Case 3: espn

ESPN is the same publisher, but the source concerns football discipline and the target baseball free agency. Neither discusses Van Niekerk's cricket injury; the benchmark labels this query unsupported.

- Query: `mhr-q1738`; target rank: 2; link: `related_event_candidate` / `publisher_only_different_events`.
- Origin: [Michigan sign-stealing scandal news: Latest updates on possible Jim Harbaugh suspension from NCAA cheating investigation](https://www.sportingnews.com/us/ncaa-football/news/michigan-sign-stealing-scandal-updates-jim-harbaugh-suspension/4072ec7b8f79e8a6a3251892), `mhr-0180:c0017`, characters 15018–15987 (end exclusive).
- Target: [Shohei Ohtani rumors tracker: Latest news, updates on Dodgers, Cubs & more as free agency short list emerges](https://www.sportingnews.com/us/mlb/news/shohei-ohtani-rumors-tracker-free-agency-updates/5749c16d66b36883ecd888d9), `mhr-0426:c0007`, characters 6325–7209 (end exclusive).

## Case 4: openai

The source explicitly describes Brockman's resignation. The target concerns a conditional staff threat and demands for board resignations, plus a possible return. It supplies related context but not the requested completed resignation or the Francona comparison.

- Query: `mhr-q2144`; target rank: 8; link: `related_event_candidate` / `different_actors_and_modality`.
- Origin: [How the OpenAI fiasco could bolster Meta and the ‘open AI’ movement](https://techcrunch.com/2023/11/21/how-the-openai-fiasco-could-bolster-meta-and-the-open-ai-movement/), `mhr-0054:c0000`, characters 0–820 (end exclusive).
- Target: [A timeline of Sam Altman’s firing from OpenAI — and the fallout](https://techcrunch.com/2023/11/18/a-timeline-of-sam-altmans-firing-from-openai-and-the-fallout/), `mhr-0415:c0005`, characters 3848–4640 (end exclusive).

## Case 5: los angeles dodgers

Both passages describe Ohtani joining the Dodgers, with a 10-year $700 million contract. This is a plausible corroborating event connection and a direct contract fact. Neither selected passage gives Gurriel's contract, so the requested comparison remains incomplete.

- Query: `mhr-q2377`; target rank: 10; link: `related_event_candidate` / `plausibly_same_event`.
- Origin: [M.L.B. Superstar Shohei Ohtani to Sign $700 Million Deal With Dodgers](https://theathletic.com/5106526/2023/12/09/shohei-ohtani-signs/), `mhr-0531:c0000`, characters 0–541 (end exclusive).
- Target: [MLB free agency tracker: Live updates on news, rumors, signings and trades after 2023 Winter Meetings](https://www.sportingnews.com/us/mlb/news/mlb-free-agency-tracker-live-updates-news-rumors-signings/f95a54a4cbf46030b9f1ecd6), `mhr-0422:c0023`, characters 19057–19894 (end exclusive).

## Case 6: manchester united

Manchester United is correctly matched, but the target describes a Galatasaray draw instead of the West Ham loss involving Bowen and Kudus. It supplies neither the queried match facts nor the Saints evidence.

- Query: `mhr-q1231`; target rank: 5; link: `shared_entity_candidate` / `different_matches`.
- Origin: [Manchester divided as ten Hag pressure mounts after United Hammered, Ange-ball pays off again as Spurs sink Everton](https://www.theroar.com.au/2023/12/24/manchester-divided-as-ten-hag-pressure-mounts-after-united-hammered-ange-ball-pays-off-again-as-spurs-sink-everton/), `mhr-0438:c0000`, characters 0–1029 (end exclusive).
- Target: [Leaky defence ‘isn’t good enough’ and ‘scars’ grow from throwing away leads – It’s all going wrong for Manchester United in Europe](https://talksport.com/football/1659923/man-utd-defending-scars-champions-league/), `mhr-0012:c0000`, characters 0–899 (end exclusive).

## Case 7: world cup

The source's World Cup is cricket; the target concerns rugby's Springboks and All Blacks. The same words do not identify the same competition, and the target lacks the queried cricket preparation/player evidence.

- Query: `mhr-q1243`; target rank: 3; link: `shared_entity_candidate` / `cross_sport_name_collision`.
- Origin: [ICC World Cup 2023: India at Cricket World Cup semi-finals so far](https://www.zeebiz.com/trending/sports/news-icc-world-cup-2023-india-at-cricket-world-cup-semifinals-so-far-indias-journey-in-world-cup-semifinals-rohit-sharma-sachin-tendulkar-kohli-ind-vs-sa-australia-eden-gardens-wankhede-south-africa-england-sri-lanka-262883), `mhr-0133:c0008`, characters 6716–7599 (end exclusive).
- Target: [Legacy vs ego: The Springboks are playing for South Africa, the All Blacks are playing for themselves](https://www.theroar.com.au/2023/10/27/legacy-vs-ego-the-springboks-are-playing-for-south-africa-the-all-blacks-are-playing-for-themselves/), `mhr-0176:c0000`, characters 0–981 (end exclusive).

## Case 8: update

UPDATE is a publishing label, not an entity. The passages discuss other injured quarterbacks and receivers rather than Kenneth Walker's oblique injury or the rookie opportunity.

- Query: `mhr-q1020`; target rank: 8; link: `shared_entity_candidate` / `formatting_artifact`.
- Origin: [Fantasy Football QB Rankings Week 14: Who to start, best sleepers at quarterback](https://www.sportingnews.com/us/fantasy/news/fantasy-football-qb-rankings-week-14-quarterback-sleepers/800a53cfcb378f32c12b80cd), `mhr-0553:c0007`, characters 5699–6561 (end exclusive).
- Target: [Fantasy Football WR PPR Rankings Week 14: Who to start, best sleepers at wide receiver](https://www.sportingnews.com/us/fantasy/news/fantasy-football-wr-ppr-rankings-week-14-wide-receiver/61c46f5567ecacb64e039100), `mhr-0197:c0006`, characters 4875–5828 (end exclusive).

## Case 9: old trafford

The target describes Bayern's victory at Old Trafford and United failing to advance to the last 16. It does not establish exclusion from all European competitions or the seven early wins over Chelsea; those historical wins are also absent from the selected origin passage.

- Query: `mhr-q1989`; target rank: 5; link: `shared_entity_candidate` / `venue_only`.
- Origin: [Man United vs Chelsea head to head record, all-time results between Premier League giants](https://www.sportingnews.com/us/soccer/news/man-united-vs-chelsea-head-head-record-all-time-results-between-premier-league-giants/b22c86de60fa22873714abc1), `mhr-0204:c0000`, characters 0–975 (end exclusive).
- Target: [Ten Hag’s Manchester United stand up and die at club stuck in the past tense | Barney Ronay](https://www.theguardian.com/football/blog/2023/dec/12/ten-hags-manchester-united-stand-up-and-die-at-club-stuck-in-the-past-tense), `mhr-0370:c0004`, characters 2920–3578 (end exclusive).

## Case 10: ftx

The target supplies testimony about assurances separating FTX and Alameda funds. It is relevant background about the same person and firms, but lacks the age, personal-gain allegation and withdrawal-revenue rule required by the query.

- Query: `mhr-q0520`; target rank: 8; link: `shared_entity_candidate` / `organization_only`.
- Origin: [Today the FTX jury suffered through a code review](https://www.theverge.com/2023/10/6/23906899/ftx-alameda-sam-bankman-fried-trial-gary-wang-testimony), `mhr-0305:c0008`, characters 5675–6083 (end exclusive).
- Target: [Sex, Signal messages, and sabotaging FTX's code: SBF execs and Bahamas roommates tell all in court](https://www.cnbc.com/2023/10/06/sex-signal-messages-and-sabotaging-ftxs-code-sbf-criminal-trial.html), `mhr-0226:c0015`, characters 11469–12306 (end exclusive).

## Case 11: inter miami

The target directly supplies the October 7 report that Messi could play for Inter Miami. The origin is a later preseason article, and neither selected passage provides the October 12 Argentina youth-movement evidence.

- Query: `mhr-q2030`; target rank: 2; link: `shared_entity_candidate` / `team_only`.
- Origin: [Inter Miami friendly matches for 2024 preseason: Lionel Messi to play Newell's Old Boys, China tour cancelled](https://www.sportingnews.com/us/soccer/news/inter-miami-friendly-matches-2024-preseason-lionel-messi/4c4d6891ade0c8ddd2512bf7), `mhr-0535:c0000`, characters 0–716 (end exclusive).
- Target: [Inter Miami vs FC Cincinnati live score, result, updates, highlights with Lionel Messi's MLS playoffs on line](https://www.sportingnews.com/us/soccer/news/inter-miami-vs-fc-cincinnati-live-score-result-highlights-mls/6288f57a14a413f02512e266), `mhr-0088:c0025`, characters 20314–21216 (end exclusive).

## Case 12: superdraft

The target directly recommends a SuperDraft lineup based on continuing high performance, matching the query's generic recommendation clause. It is a different week and lineup from the gold article, and neither passage supplies the CBS under-pressure statistics; this is alternative partial evidence, not a completed comparison.

- Query: `mhr-q1948`; target rank: 4; link: `shared_entity_candidate` / `platform_only`.
- Origin: [NFL DFS picks Week 15: Best sleepers, value players for FanDuel, DraftKings, SuperDraft lineups](https://www.sportingnews.com/us/fantasy/news/dfs-picks-week-15-draftkings-fanduel-sleepers-value-lineup/49b050404a7a45697029c296), `mhr-0544:c0000`, characters 0–886 (end exclusive).
- Target: [DraftKings Picks Week 14: Best NFL DFS lineup advice for daily fantasy football tournaments](https://www.sportingnews.com/us/fantasy/news/draftkings-picks-week-14-nfl-dfs-lineup-advice-daily-fantasy/5b73c016f4a94135b9041952), `mhr-0331:c0012`, characters 7812–8158 (end exclusive).

## Case 13: travis kelce

The shared person is correct, but both passages concern Taylor Swift media coverage. The target is dominated by newsletter/form boilerplate and does not discuss Super Bowl wins or the queried performance expectations.

- Query: `mhr-q2001`; target rank: 5; link: `shared_entity_candidate` / `person_only`.
- Origin: [Taylor Swift-Travis Kelce timeline: Everything to know about rumored romance between pop star, Chiefs TE](https://www.cbssports.com/nfl/news/taylor-swift-travis-kelce-timeline-everything-to-know-about-rumored-romance-between-pop-star-chiefs-te/), `mhr-0059:c0014`, characters 10954–11738 (end exclusive).
- Target: [Travis Kelce admits the NFL is overdoing it with their Taylor Swift coverage](https://www.independent.co.uk/life-style/travis-kelce-nfl-taylor-swift-coverage-b2423936.html), `mhr-0559:c0000`, characters 0–890 (end exclusive).

## Case 14: sports writers blog

Sports Writers Blog is a source-description fragment shared in metadata. The source is an unrelated cricket article. The target names the rugby finalists and wet conditions, but lacks the queried safe handling, blitz defence and prior Argentina defeat.

- Query: `mhr-q0186`; target rank: 10; link: `shared_entity_candidate` / `publisher_metadata_only`.
- Origin: [UK View: ‘A bridge too far’ – Boycott, former greats tear into ‘dysfunctional’ Poms with World Cup defence all but dead](https://www.theroar.com.au/2023/10/27/uk-view-a-bridge-too-far-boycott-former-greats-tear-into-dysfunctional-poms-with-world-cup-defence-all-but-dead/), `mhr-0132:c0000`, characters 0–668 (end exclusive).
- Target: [THE GREATEST! Boks beat All Blacks in instant classic to claim record FOURTH RWC in controversial, dramatic final](https://www.theroar.com.au/2023/10/29/the-greatest-boks-beat-all-blacks-in-instant-classic-to-claim-record-fourth-rwc-in-controversial-dramatic-final/), `mhr-0022:c0000`, characters 0–903 (end exclusive).

## Case 15: greg brockman

The target says researchers resigned after Brockman, locally corroborating the source's explicit Brockman resignation. Neither selected passage covers Francona; the bridge corroborates one person rather than connecting both sides of the requested comparison.

- Query: `mhr-q2144`; target rank: 3; link: `shared_entity_candidate` / `person_corroboration`.
- Origin: [How the OpenAI fiasco could bolster Meta and the ‘open AI’ movement](https://techcrunch.com/2023/11/21/how-the-openai-fiasco-could-bolster-meta-and-the-open-ai-movement/), `mhr-0054:c0000`, characters 0–820 (end exclusive).
- Target: [A timeline of Sam Altman’s firing from OpenAI — and the fallout](https://techcrunch.com/2023/11/18/a-timeline-of-sam-altmans-firing-from-openai-and-the-fallout/), `mhr-0415:c0013`, characters 10499–11380 (end exclusive).

## Case 16: arp2

The target reports CK666 changing lamellipodial actin architecture and cell shape, directly relevant to the claim. The arp2 key truncates the Arp2/3 complex name; the origin discusses other inhibitors, so matching inhibition does not establish one experiment or event.

- Query: `sci-q967`; target rank: 1; link: `related_event_candidate` / `process_topic_only`.
- Origin: [Characterization of two classes of small molecule inhibitors of Arp2/3 complex](https://huggingface.co/datasets/BeIR/scifact), `sci-2119889:c0000`, characters 0–1072 (end exclusive).
- Target: [Arp2/3 complex inhibition radically alters lamellipodial actin architecture, suspended cell shape, and the cell spreading process](https://huggingface.co/datasets/BeIR/scifact), `sci-8997410:c0000`, characters 0–1148 (end exclusive).

## Case 17: csmac

The target reports that enhancing cSMAC formation reduced the weak peptide's stimulatory capacity, useful refuting evidence. The activation trigger occurs inside the cluster's name, not an asserted shared activation event.

- Query: `sci-q1385`; target rank: 1; link: `related_event_candidate` / `action_word_inside_name`.
- Origin: [T cell receptor-proximal signals are sustained in peripheral microclusters and terminated in the central supramolecular activation cluster.](https://huggingface.co/datasets/BeIR/scifact), `sci-9283422:c0000`, characters 0–1101 (end exclusive).
- Target: [The stimulatory potency of T cell antigens is influenced by the formation of the immunological synapse.](https://huggingface.co/datasets/BeIR/scifact), `sci-306006:c0000`, characters 0–888 (end exclusive).

## Case 18: mtor

The target discusses rapamycin, miRNAs and human LAM/TSC-related cells, not fruit-fly triacylglycerols. A shared mTOR inhibition topic does not establish the requested organism and outcome.

- Query: `sci-q1014`; target rank: 2; link: `related_event_candidate` / `process_topic_only`.
- Origin: [Rapamycin passes the torch: a new generation of mTOR inhibitors](https://huggingface.co/datasets/BeIR/scifact), `sci-1227277:c0000`, characters 0–887 (end exclusive).
- Target: [MicroRNA-21 is Induced by Rapamycin in a Model of Tuberous Sclerosis (TSC) and Lymphangioleiomyomatosis (LAM)](https://huggingface.co/datasets/BeIR/scifact), `sci-2266471:c0000`, characters 0–1135 (end exclusive).

## Case 19: gpcrs

GPCRs denotes a broad receptor family. The target concerns GLP-1 receptor activation and signalling, not cleavage of TMEM27 in human beta cells.

- Query: `sci-q1216`; target rank: 6; link: `related_event_candidate` / `family_level_topic`.
- Origin: [Differential Requirement of the Extracellular Domain in Activation of Class B G Protein-coupled Receptors.](https://huggingface.co/datasets/BeIR/scifact), `sci-31107919:c0000`, characters 0–999 (end exclusive).
- Target: [Key interactions by conserved polar amino acids located at the transmembrane helical boundaries in Class B GPCRs modulate activation, effector specificity and biased signalling in the glucagon-like peptide-1 receptor.](https://huggingface.co/datasets/BeIR/scifact), `sci-21754541:c0000`, characters 0–1143 (end exclusive).

## Case 20: mda5

The target relates MDA5/RIG-I to an LGP2 homolog lacking a CARD, but does not establish two N-terminal CARD domains in MDA5. The activation match comes from cell-sorting terminology and a domain name rather than corresponding activation events.

- Query: `sci-q1175`; target rank: 9; link: `related_event_candidate` / `spurious_action_word`.
- Origin: [MDA5 and PTPN2, two candidate genes for type 1 diabetes, modify pancreatic β-cell responses to the viral by-product double-stranded RNA](https://huggingface.co/datasets/BeIR/scifact), `sci-16058322:c0000`, characters 0–1169 (end exclusive).
- Target: [Loss of DExD/H box RNA helicase LGP2 manifests disparate antiviral responses.](https://huggingface.co/datasets/BeIR/scifact), `sci-10627801:c0000`, characters 0–1074 (end exclusive).

## Case 21: n-

N- is a generic position fragment from N-terminal terminology. The source concerns cathelicidins and the target HIV Tat/CTIP2 interactions, with no MDA5 domain-count evidence.

- Query: `sci-q1175`; target rank: 4; link: `shared_entity_candidate` / `position_fragment`.
- Origin: [Purification and structural characterization of bovine cathelicidins, precursors of antimicrobial peptides.](https://huggingface.co/datasets/BeIR/scifact), `sci-22191759:c0001`, characters 1184–2222 (end exclusive).
- Target: [Recruitment of Tat to heterochromatin protein HP1 via interaction with CTIP2 inhibits human immunodeficiency virus type 1 replication in microglial cells.](https://huggingface.co/datasets/BeIR/scifact), `sci-22495397:c0001`, characters 1137–1927 (end exclusive).

## Case 22: arp2

The returned target contains only a five-word tail naming the Arp2/3 complex in living cells. It contains no CK666 treatment or lamellipodia result, despite the broader source article being about Arp2/3 inhibitors.

- Query: `sci-q967`; target rank: 7; link: `shared_entity_candidate` / `topic_only`.
- Origin: [Arp2/3 complex inhibition radically alters lamellipodial actin architecture, suspended cell shape, and the cell spreading process](https://huggingface.co/datasets/BeIR/scifact), `sci-8997410:c0000`, characters 0–1148 (end exclusive).
- Target: [Characterization of two classes of small molecule inhibitors of Arp2/3 complex](https://huggingface.co/datasets/BeIR/scifact), `sci-2119889:c0001`, characters 1073–1104 (end exclusive).

## Case 23: sle

The origin directly supports the curli/mouse-autoantibody claim. The target instead reports PD-1 expression in human SLE patients and controls; sharing the disease does not supply the queried exposure, population or outcome.

- Query: `sci-q721`; target rank: 8; link: `shared_entity_candidate` / `disease_only`.
- Origin: [Amyloid-DNA Composites of Bacterial Biofilms Stimulate Autoimmunity.](https://huggingface.co/datasets/BeIR/scifact), `sci-1834762:c0000`, characters 0–1155 (end exclusive).
- Target: [Upregulated PD-1 Expression Is Associated with the Development of Systemic Lupus Erythematosus, but Not the PD-1.1 Allele of the PDCD1 Gene](https://huggingface.co/datasets/BeIR/scifact), `sci-14938990:c0000`, characters 0–1090 (end exclusive).

## Case 24: ir-

The IR- key is a malformed exposure label. The origin studies Pol beta overexpression in CHO cells and the target Pol mu DNA repair; neither is evidence about defective polymerase I in mice.

- Query: `sci-q775`; target rank: 3; link: `shared_entity_candidate` / `malformed_exposure_tag`.
- Origin: [Deregulated DNA polymerase β strengthens ionizing radiation-induced nucleotidic and chromosomal instabilities](https://huggingface.co/datasets/BeIR/scifact), `sci-11569583:c0000`, characters 0–1077 (end exclusive).
- Target: [Association of DNA polymerase mu (pol mu) with Ku and ligase IV: role for pol mu in end-joining double-strand break repair.](https://huggingface.co/datasets/BeIR/scifact), `sci-27635177:c0000`, characters 0–995 (end exclusive).

## Case 25: kras

The origin directly describes the PI3K-pathway plus MEK combination in KRAS-mutant cancers. The target addresses prognosis, EGFR inhibitors and cytotoxic chemotherapy, not that combination.

- Query: `sci-q275`; target rank: 9; link: `shared_entity_candidate` / `gene_only`.
- Origin: [Effective Use of PI3K and MEK Inhibitors to Treat Mutant K-Ras G12D and PIK3CA H1047R Murine Lung Cancers](https://huggingface.co/datasets/BeIR/scifact), `sci-4961038:c0001`, characters 1134–1608 (end exclusive).
- Target: [Prognostic and Predictive Value of KRAS Mutations in Advanced Non-Small Cell Lung Cancer](https://huggingface.co/datasets/BeIR/scifact), `sci-17462437:c0001`, characters 1069–1803 (end exclusive).

## Known-case repairs and remaining work

The [prior audit](PRIOR_AUDIT.md) separately checks the original 25 development pairs: all nine known faulty entity-label cases were removed or corrected while the 16 originally correct labels were retained. That is regression checking, not fresh precision evidence. New failures here remain documented and were not used to retune this frozen run.

A second reviewer should label these same spans independently. Future changes should be assessed on new cases and should distinguish article text from publisher/navigation/form metadata, resolve sport and event types, preserve full biomedical identifiers, and test event participants and modality.
