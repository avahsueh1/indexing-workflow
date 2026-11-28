# Independent connection review

**Pending.** Record your judgments in [judgments.csv](judgments.csv). Do not consult mapping_for_analysis.json or provisional labels before reviewing. This packet mixes returned candidates and missed reference pairs without showing checker identities.

Choose corroboration, joint_refutation, conflicting_accounts, possible_development, unrelated, or uncertain. Check who acted, what happened, scope, dates, and whether each passage supports the statement. A shared name alone is insufficient. Separate event dates from publication dates.

## C-42a102942b

Statement: Butch Wilmore sold a Boeing patent for 17 million dollars.

[NASA Decides to Bring Starliner Spacecraft Back to Earth Without Crew](https://www.nasa.gov/news-release/nasa-decides-to-bring-starliner-spacecraft-back-to-earth-without-crew/)

> NASA will return Boeing’s Starliner to Earth without astronauts Butch Wilmore and Suni Williams aboard the spacecraft, the agency announced Saturday. The uncrewed return allows NASA and Boeing to continue gathering testing data on Starliner during its upcoming flight home, while also not accepting more risk than necessary for its crew.
> 
> Wilmore and Williams, who flew to the International Space Station in June aboard NASA’s Boeing Crew Flight Test, have been busy supporting station research, maintenance, and Starliner system testing and data analysis, among other activities.
> 
> “Spaceflight is risky, even at its safest and most routine. A test flight, by nature, is neither safe, nor routine. The decision to keep Butch and Suni aboard the International Space Station and bring Boeing’s Starliner home uncrewed is the result of our commitment to safety: our core value and our North Star,” said NASA Administrator Bill Nelson. “I’m grateful to both the NASA and Boeing teams for all their incredible and detailed work.”

Document news-starliner-decision, characters 0–1024.

[NASA, Boeing Welcome Starliner Spacecraft to Earth, Close Mission](https://www.nasa.gov/news-release/nasa-boeing-welcome-starliner-spacecraft-to-earth-close-mission/)

> NASA astronauts Butch Wilmore and Suni Williams launched on June 5 aboard Starliner for the agency’s Boeing Crewed Flight Test from Cape Canaveral Space Force Station in Florida. On June 6, as Starliner approached the space station, NASA and Boeing identified helium leaks and experienced issues with the spacecraft’s reaction control thrusters. Following weeks of in-space and ground testing, technical interchange meetings, and agency reviews, NASA made the decision to prioritize safety and return Starliner without its crew. Wilmore and Williams will continue their work aboard station as part of the Expedition 71/72 crew, returning in February 2025 with the agency’s SpaceX Crew-9 mission.

Document news-starliner-return, characters 1735–2430.

## C-6ffbfbcac6

Statement: DPR uses two BERT encoders.

[BERT: Pre-training of Deep Bidirectional Transformers for Language Understanding](https://aclanthology.org/N19-1423.pdf)

> to make it as close to
> GPT as possible so that the two methods could be
> minimally compared. The core argument of this
> work is that the bi-directionality and the two pretraining tasks presented in Section 3.1 account for
> the majority of the empirical improvements, but
> we do note that there are several other differences
> between how BERT and GPT were trained:
> • GPT is trained on the BooksCorpus (800M
> words); BERT is trained on the BooksCorpus (800M words) and Wikipedia (2,500M
> words).
> • GPT uses a sentence separator ( [SEP]) and
> classiﬁer token ( [CLS]) which are only introduced at ﬁne-tuning time; BERT learns
> [SEP], [CLS] and sentence A/B embeddings during pre-training.
> • GPT was trained for 1M steps with a batch
> size of 32,000 words; BERT was trained for
> 1M steps with a batch size of 128,000 words.
> • GPT used the same learning rate of 5e-5 for
> all ﬁne-tuning experiments; BERT chooses a
> task-speciﬁc ﬁne-tuning learning rate

Document paper-bert, characters 55144–56079.

[Leveraging Passage Retrieval with Generative Models for Open Domain Question Answering](https://aclanthology.org/2021.eacl-main.74.pdf)

> results on the open domain test set (left), and on
> the hidden test set (right), competitions.codalab.org/competitions/17208#results).
> Retrieval. For the retrieval of support passages,
> we consider two methods: BM25 (Robertson et al.,
> 1995) and DPR (Karpukhin et al., 2020). In BM25,
> passages are represented as bag of words, and the
> ranking function is based on term and inverse document frequencies. We use the implementation
> from Apache Lucene1 with default parameters, and
> tokenize questions and passages with SpaCy.2 In
> DPR, passages and questions are represented as
> dense vector representations, computed using two
> BERT networks. The ranking function is the dot
> product between the query and passage representations. Retrieval is performed using approximate
> nearest neighbors with the FAISS library.3
> Reading. Our generative model for open domain
> QA is based on a sequence-to-sequence network,
> pretrained on unsupervised data, such as T5 or
> BART (Raffel et al., 2020; Lewis et al., 2020a).
> The model takes as input the question, as well as
> the support passages,

Document paper-fid, characters 8570–9635.

## C-3f834c01ad

Statement: SQLite permits reading and writing concurrently in WAL mode.

[Isolation In SQLite](https://sqlite.org/isolation.html)

> WAL mode permits simultaneous readers and writers. It can do this because changes do not overwrite the original database file, but rather go into the separate write-ahead log file. That means that readers can continue to read the old, original, unaltered content from the original database file at the same time that the writer is appending to the write-ahead log. In WAL mode , SQLite exhibits "snapshot isolation". When a read transaction starts, that reader continues to see an unchanging "snapshot" of the database file as it existed at the moment in time when the read transaction started. Any write transactions that commit while the read transaction is active are still invisible to the read transaction, because the reader is seeing a snapshot of database file from a prior moment in time.

Document docs-sqlite-isolation, characters 4497–5294.

[SQLite RETURNING](https://sqlite.org/lang_returning.html)

> While SQLite does guarantee that all database changes will occur before any RETURNING output is emitted, it does not guarantee that the order of individual RETURNING rows will match the order in which those rows were changed in the database. The output order for the RETURNING rows is arbitrary and is not necessarily related to the order in which the rows were processed internally.
> 
> 2.2. Self-Referential Subqueries Are Indeterminate
> 
> SQLite guarantees that all database changes will occur before any RETURNING output is emitted , but SQLite makes no guarantees about the order in which database changes occur nor when the RETURNING output is computed in relation to those database changes. RETURNING clause outputs are all computed and placed in temporary storage during the first call to sqlite3_step() but the specific order of when those outputs are computed and the order in which database changes occur is unspecified. The order can change from one query to the next.

Document docs-sqlite-returning, characters 3308–4283.

## C-5faa23f574

Statement: SLS lifted off from Launch Pad 39B for Artemis I.

[Liftoff! NASA's Artemis I Mega Rocket Launches Orion to Moon](https://www.nasa.gov/news-release/liftoff-nasas-artemis-i-mega-rocket-launches-orion-to-moon/)

> Following a successful launch of NASA’s Space Launch System (SLS), the most powerful rocket in the world, the agency’s Orion spacecraft is on its way to the Moon as part of the Artemis program. Carrying an uncrewed Orion, SLS lifted off for its flight test debut at 1:47 a.m. EST Wednesday from Launch Pad 39B at NASA’s Kennedy Space Center in Florida.
> 
> The launch is the first leg of a mission in which Orion is planned to travel approximately 40,000 miles beyond the Moon and return to Earth over the course of 25.5 days. Known as Artemis I , the mission is a critical part of NASA’s Moon to Mars exploration approach, in which the agency explores for the benefit of humanity. It’s an important test for the agency before flying astronauts on the Artemis II mission.

Document news-artemis-launch, characters 0–768.

[Splashdown! NASA's Orion Returns to Earth After Historic Moon Mission](https://www.nasa.gov/centers-and-facilities/hq/splashdown-nasas-orion-returns-to-earth-after-historic-moon-mission/)

> NASA’s Orion spacecraft for the Artemis I mission splashed down in the Pacific Ocean at 9:40 a.m. PST on Sunday, Dec. 11, after a 25.5 day mission to the Moon. NASA Splashdown is the final milestone of the Artemis I mission that began with a successful liftoff of NASA’s Space Launch System (SLS) rocket Nov. 16, from Launch Pad 39B at NASA’s Kennedy Space Center in Florida. Over the course of 25.5 days, NASA tested Orion in the harsh environment of deep space before flying astronauts on Artemis II . “The splashdown of the Orion spacecraft – which occurred 50 years to the day of the Apollo 17 Moon landing – is the crowning achievement of Artemis I. From the launch of the world’s most powerful rocket to the exceptional journey around the Moon and back to Earth, this flight test is a major step forward in the Artemis Generation of lunar exploration,” said NASA Administrator Bill Nelson. “It wouldn’t

Document news-artemis-return, characters 276–1184.

## C-d514d73eac

Statement: DPR uses two BERT encoders.

[Sentence-BERT: Sentence Embeddings using Siamese BERT-Networks](https://aclanthology.org/D19-1410.pdf)

> depicted in Table 7.
> Model CPU GPU
> Avg. GloVe embeddings 6469 -
> InferSent 137 1876
> Universal Sentence Encoder 67 1318
> SBERT-base 44 1378
> SBERT-base - smart batching 83 2042
> Table 7: Computation speed (sentences per second) of
> sentence embedding methods. Higher is better.
> On CPU, InferSent is about 65% faster than
> SBERT. This is due to the much simpler network architecture. InferSent uses a single BiLSTM layer, while BERT uses 12 stacked transformer layers. However, an advantage of transformer networks is the computational efﬁciency
> on GPUs. There, SBERT with smart batching
> is about 9% faster than InferSent and about 55%
> faster than Universal Sentence Encoder. Smart
> batching achieves a speed-up of 89% on CPU and
> 48% on GPU. Average GloVe embeddings is obviously by a large margin the fastest method to compute sentence embeddings.
> 8 Conclusion
> We showed that BERT out-of-the-box maps sentences to a vector space that is rather unsuitable to be used with common similarity measures
> like cosine-similarity.

Document paper-sbert, characters 30914–31927.

[Leveraging Passage Retrieval with Generative Models for Open Domain Question Answering](https://aclanthology.org/2021.eacl-main.74.pdf)

> results on the open domain test set (left), and on
> the hidden test set (right), competitions.codalab.org/competitions/17208#results).
> Retrieval. For the retrieval of support passages,
> we consider two methods: BM25 (Robertson et al.,
> 1995) and DPR (Karpukhin et al., 2020). In BM25,
> passages are represented as bag of words, and the
> ranking function is based on term and inverse document frequencies. We use the implementation
> from Apache Lucene1 with default parameters, and
> tokenize questions and passages with SpaCy.2 In
> DPR, passages and questions are represented as
> dense vector representations, computed using two
> BERT networks. The ranking function is the dot
> product between the query and passage representations. Retrieval is performed using approximate
> nearest neighbors with the FAISS library.3
> Reading. Our generative model for open domain
> QA is based on a sequence-to-sequence network,
> pretrained on unsupervised data, such as T5 or
> BART (Raffel et al., 2020; Lewis et al., 2020a).
> The model takes as input the question, as well as
> the support passages,

Document paper-fid, characters 8570–9635.

## C-6465395a16

Statement: SQLite's authors sold a WAL patent to a foreign government.

[Isolation In SQLite](https://sqlite.org/isolation.html)

> Since version 3.7.0 (2010-07-21), SQLite also supports " WAL mode ". In WAL mode, changes are not written to the original database file. Instead, changes go into a separate "write-ahead log" or "WAL" file. Later, after the transaction commits, those changes will be moved from the WAL file back into the original database in an operation called "checkpoint". WAL mode is enabled by running " PRAGMA journal_mode=WAL ".

Document docs-sqlite-isolation, characters 3211–3629.

[SQLite RETURNING](https://sqlite.org/lang_returning.html)

> While SQLite does guarantee that all database changes will occur before any RETURNING output is emitted, it does not guarantee that the order of individual RETURNING rows will match the order in which those rows were changed in the database. The output order for the RETURNING rows is arbitrary and is not necessarily related to the order in which the rows were processed internally.
> 
> 2.2. Self-Referential Subqueries Are Indeterminate
> 
> SQLite guarantees that all database changes will occur before any RETURNING output is emitted , but SQLite makes no guarantees about the order in which database changes occur nor when the RETURNING output is computed in relation to those database changes. RETURNING clause outputs are all computed and placed in temporary storage during the first call to sqlite3_step() but the specific order of when those outputs are computed and the order in which database changes occur is unspecified. The order can change from one query to the next.

Document docs-sqlite-returning, characters 3308–4283.

## C-7702c42a6e

Statement: Orion splashed down in the Pacific Ocean during Artemis I.

[Splashdown! NASA's Orion Returns to Earth After Historic Moon Mission](https://www.nasa.gov/centers-and-facilities/hq/splashdown-nasas-orion-returns-to-earth-after-historic-moon-mission/)

> NASA’s Orion spacecraft for the Artemis I mission splashed down in the Pacific Ocean at 9:40 a.m. PST on Sunday, Dec. 11, after a 25.5 day mission to the Moon. NASA Splashdown is the final milestone of the Artemis I mission that began with a successful liftoff of NASA’s Space Launch System (SLS) rocket Nov. 16, from Launch Pad 39B at NASA’s Kennedy Space Center in Florida. Over the course of 25.5 days, NASA tested Orion in the harsh environment of deep space before flying astronauts on Artemis II . “The splashdown of the Orion spacecraft – which occurred 50 years to the day of the Apollo 17 Moon landing – is the crowning achievement of Artemis I. From the launch of the world’s most powerful rocket to the exceptional journey around the Moon and back to Earth, this flight test is a major step forward in the Artemis Generation of lunar exploration,” said NASA Administrator Bill Nelson. “It wouldn’t

Document news-artemis-return, characters 276–1184.

[NASA to Discuss Findings from Successful Artemis I Moon Mission](https://www.nasa.gov/news-release/nasa-to-discuss-findings-from-successful-artemis-i-moon-mission/)

> NASA will hold a media teleconference at 12 p.m. EST Tuesday, March 7, to provide an update on data analyzed thus far on the agency’s Artemis I Moon mission, the first integrated flight test of the agency’s Space Launch System (SLS) rocket, uncrewed Orion spacecraft, and associated ground systems.
> 
> Audio of the call will livestream on the agency’s website at:
> 
> NASA’s Orion spacecraft splashed down in the Pacific Ocean, Dec. 11, completing the Artemis I flight test after traveling nearly 270,000 miles from our home planet at its farthest distance – more than 1,000 times farther than where the International Space Station orbits Earth – to intentionally stress systems before flying crew. The mission began with a successful liftoff of NASA’s SLS rocket Nov. 16, from Launch Pad 39B at NASA’s Kennedy Space Center in Florida.
> 
> Teleconference participants include:
> 
> Jim Free, associate administrator, Exploration Systems Development Mission Directorate
> 
> Howard Hu, manager, Orion Program
> 
> John Honeycutt, manager, SLS Program

Document news-artemis-review, characters 0–1029.

## C-c68926e432

Statement: BERT's authors sold a patent to a foreign government.

[Sentence-BERT: Sentence Embeddings using Siamese BERT-Networks](https://aclanthology.org/D19-1410.pdf)

> use siamese and triplet network structures to derive semantically meaningful sentence embeddings that can be compared using cosine-similarity. This reduces the
> effort for ﬁnding the most similar pair from 65
> hours with BERT / RoBERTa to about 5 seconds with SBERT, while maintaining the accuracy from BERT.
> We evaluate SBERT and SRoBERTa on common STS tasks and transfer learning tasks,
> where it outperforms other state-of-the-art
> sentence embeddings methods.1
> 1 Introduction
> In this publication, we present Sentence-BERT
> (SBERT), a modiﬁcation of the BERT network using siamese and triplet networks that is able to
> derive semantically meaningful sentence embeddings2. This enables BERT to be used for certain
> new tasks, which up-to-now were not applicable
> for BERT. These tasks include large-scale seman1Code available: https://github.com/UKPLab/
> sentence-transformers
> 2With semantically meaningful we mean that semantically
> similar sentences are close in vector space.
> tic similarity comparison, clustering, and information retrieval via semantic search.
> BERT set new state-of-the-art performance on
> various sentence classiﬁcation and sentence-pair
> regression tasks. BERT

Document paper-sbert, characters 1172–2345.

[SimCSE: Simple Contrastive Learning of Sentence Embeddings](https://aclanthology.org/2021.emnlp-main.552.pdf)

> SimCSE on the
> combination of MNLI and SNLI datasets (314k).
> More training details can be found in Appendix A.
> 9There is an MLP layer over [CLS] in BERT’s original
> implementation and we keep it with random initialization.

Document paper-simcse, characters 25451–25671.

## C-e0d42250a8

Statement: SQLite RETURNING costs 999 dollars per query.

[Isolation In SQLite](https://sqlite.org/isolation.html)

> Transactions in SQLite are SERIALIZABLE. Changes made in one database connection are invisible to all other database connections prior to commit. A query sees all changes that are completed on the same database connection prior to the start of the query, regardless of whether or not those changes have been committed. If changes occur on the same database connection after a query starts running but before the query completes, then it is undefined whether or not the query will see those changes. If changes occur on the same database connection after a query starts running but before the query completes, then the query might return a changed row more than once, or it might return a row that was previously deleted. For the purposes of the previous four items, two database connections that use the same shared cache and which enable PRAGMA read_uncommitted are considered to be the same database connection, not separate database connections.

Document docs-sqlite-isolation, characters 10634–11582.

[SQLite Write-Ahead Logging](https://sqlite.org/wal.html)

> So in the vast majority of cases, applications need not worry about the WAL file at all. SQLite will automatically take care of it. But it is possible to get SQLite into a state where the WAL file will grow without bound, causing excess disk space usage and slow query speeds. The following bullets enumerate some of the ways that this can happen and how to avoid them.
> 
> Disabling the automatic checkpoint mechanism. In its default configuration, SQLite will checkpoint the WAL file at the conclusion of any transaction when the WAL file is more than 1000 pages long. However, compile-time and run-time options exist that can disable or defer this automatic checkpoint. If an application disables the automatic checkpoint, then there is nothing to prevent the WAL file from growing excessively.

Document docs-sqlite-wal, characters 18113–18907.

## C-7c1e384f7a

Statement: SLS lifted off from Launch Pad 39B for Artemis I.

[Liftoff! NASA's Artemis I Mega Rocket Launches Orion to Moon](https://www.nasa.gov/news-release/liftoff-nasas-artemis-i-mega-rocket-launches-orion-to-moon/)

> Carrying an uncrewed Orion, SLS lifted off for its flight test debut at 1:47 a.m. EST Wednesday from Launch Pad 39B at NASA’s Kennedy Space Center in Florida.
> 
> 

Document news-artemis-launch, characters 194–354.

[Splashdown! NASA's Orion Returns to Earth After Historic Moon Mission](https://www.nasa.gov/centers-and-facilities/hq/splashdown-nasas-orion-returns-to-earth-after-historic-moon-mission/)

> NASA’s Orion spacecraft for the Artemis I mission splashed down in the Pacific Ocean at 9:40 a.m. PST on Sunday, Dec. 11, after a 25.5 day mission to the Moon. NASA Splashdown is the final milestone of the Artemis I mission that began with a successful liftoff of NASA’s Space Launch System (SLS) rocket Nov. 16, from Launch Pad 39B at NASA’s Kennedy Space Center in Florida. Over the course of 25.5 days, NASA tested Orion in the harsh environment of deep space before flying astronauts on Artemis II . “The splashdown of the Orion spacecraft – which occurred 50 years to the day of the Apollo 17 Moon landing – is the crowning achievement of Artemis I. From the launch of the world’s most powerful rocket to the exceptional journey around the Moon and back to Earth, this flight test is a major step forward in the Artemis Generation of lunar exploration,” said NASA Administrator Bill Nelson. “It wouldn’t

Document news-artemis-return, characters 276–1184.

## C-a9d477c9a7

Statement: ColBERTv2 uses residual compression.

[BERT: Pre-training of Deep Bidirectional Transformers for Language Understanding](https://aclanthology.org/N19-1423.pdf)

> to have the same model
> size as OpenAI GPT for comparison purposes.
> Critically, however, the BERT Transformer uses
> bidirectional self-attention, while the GPT Transformer uses constrained self-attention where every
> token can only attend to context to its left.4
> 1https://github.com/tensorﬂow/tensor2tensor
> 2http://nlp.seas.harvard.edu/2018/04/03/attention.html
> 3In all cases we set the feed-forward/ﬁlter size to be 4H,
> i.e., 3072 for the H = 768 and 4096 for the H = 1024.
> 4We note that in the literature the bidirectional Trans-

Document paper-bert, characters 11623–12152.

[Sentence-BERT: Sentence Embeddings using Siamese BERT-Networks](https://aclanthology.org/D19-1410.pdf)

> depicted in Table 7.
> Model CPU GPU
> Avg. GloVe embeddings 6469 -
> InferSent 137 1876
> Universal Sentence Encoder 67 1318
> SBERT-base 44 1378
> SBERT-base - smart batching 83 2042
> Table 7: Computation speed (sentences per second) of
> sentence embedding methods. Higher is better.
> On CPU, InferSent is about 65% faster than
> SBERT. This is due to the much simpler network architecture. InferSent uses a single BiLSTM layer, while BERT uses 12 stacked transformer layers. However, an advantage of transformer networks is the computational efﬁciency
> on GPUs. There, SBERT with smart batching
> is about 9% faster than InferSent and about 55%
> faster than Universal Sentence Encoder. Smart
> batching achieves a speed-up of 89% on CPU and
> 48% on GPU. Average GloVe embeddings is obviously by a large margin the fastest method to compute sentence embeddings.
> 8 Conclusion
> We showed that BERT out-of-the-box maps sentences to a vector space that is rather unsuitable to be used with common similarity measures
> like cosine-similarity.

Document paper-sbert, characters 30914–31927.

## C-49e3ef3e25

Statement: SQLite permits multiple simultaneous writers in WAL mode.

[Isolation In SQLite](https://sqlite.org/isolation.html)

> WAL mode permits simultaneous readers and writers. It can do this because changes do not overwrite the original database file, but rather go into the separate write-ahead log file. That means that readers can continue to read the old, original, unaltered content from the original database file at the same time that the writer is appending to the write-ahead log. In WAL mode , SQLite exhibits "snapshot isolation". When a read transaction starts, that reader continues to see an unchanging "snapshot" of the database file as it existed at the moment in time when the read transaction started. Any write transactions that commit while the read transaction is active are still invisible to the read transaction, because the reader is seeing a snapshot of database file from a prior moment in time.

Document docs-sqlite-isolation, characters 4497–5294.

[SQLite Write-Ahead Logging](https://sqlite.org/wal.html)

> The database file format is unchanged for WAL mode. However, the WAL file and the wal-index are new concepts and so older versions of SQLite will not know how to recover a crashed SQLite database that was operating in WAL mode when the crash occurred. To prevent older versions of SQLite (prior to version 3.7.0, 2010-07-22) from trying to recover a WAL-mode database (and making matters worse) the database file format version numbers (bytes 18 and 19 in the database header ) are increased from 1 to 2 in WAL mode. Thus, if an older version of SQLite attempts to connect to an SQLite database that is operating in WAL mode, it will report an error along the lines of "file is encrypted or is not a database".
> 
> One can explicitly change out of WAL mode using a pragma such as this:
> 
> PRAGMA journal_mode=DELETE;

Document docs-sqlite-wal, characters 26103–26914.

## C-79cbce700b

Statement: SLS lifted off from Launch Pad 39B for Artemis I.

[Splashdown! NASA's Orion Returns to Earth After Historic Moon Mission](https://www.nasa.gov/centers-and-facilities/hq/splashdown-nasas-orion-returns-to-earth-after-historic-moon-mission/)

> NASA’s Orion spacecraft for the Artemis I mission splashed down in the Pacific Ocean at 9:40 a.m. PST on Sunday, Dec. 11, after a 25.5 day mission to the Moon. NASA Splashdown is the final milestone of the Artemis I mission that began with a successful liftoff of NASA’s Space Launch System (SLS) rocket Nov. 16, from Launch Pad 39B at NASA’s Kennedy Space Center in Florida. Over the course of 25.5 days, NASA tested Orion in the harsh environment of deep space before flying astronauts on Artemis II . “The splashdown of the Orion spacecraft – which occurred 50 years to the day of the Apollo 17 Moon landing – is the crowning achievement of Artemis I. From the launch of the world’s most powerful rocket to the exceptional journey around the Moon and back to Earth, this flight test is a major step forward in the Artemis Generation of lunar exploration,” said NASA Administrator Bill Nelson. “It wouldn’t

Document news-artemis-return, characters 276–1184.

[NASA to Discuss Findings from Successful Artemis I Moon Mission](https://www.nasa.gov/news-release/nasa-to-discuss-findings-from-successful-artemis-i-moon-mission/)

> NASA will hold a media teleconference at 12 p.m. EST Tuesday, March 7, to provide an update on data analyzed thus far on the agency’s Artemis I Moon mission, the first integrated flight test of the agency’s Space Launch System (SLS) rocket, uncrewed Orion spacecraft, and associated ground systems.
> 
> Audio of the call will livestream on the agency’s website at:
> 
> NASA’s Orion spacecraft splashed down in the Pacific Ocean, Dec. 11, completing the Artemis I flight test after traveling nearly 270,000 miles from our home planet at its farthest distance – more than 1,000 times farther than where the International Space Station orbits Earth – to intentionally stress systems before flying crew. The mission began with a successful liftoff of NASA’s SLS rocket Nov. 16, from Launch Pad 39B at NASA’s Kennedy Space Center in Florida.
> 
> Teleconference participants include:
> 
> Jim Free, associate administrator, Exploration Systems Development Mission Directorate
> 
> Howard Hu, manager, Orion Program
> 
> John Honeycutt, manager, SLS Program

Document news-artemis-review, characters 0–1029.

## C-69d07b90a5

Statement: DPR does not use BERT encoders.

[Dense Passage Retrieval for Open-Domain Question Answering](https://aclanthology.org/2020.emnlp-main.550.pdf)

> Gray, 2012). As our ablation study
> ﬁnds other similarity functions perform comparably (Section 5.2; Appendix B), we thus choose
> the simpler inner product function and improve the
> dense passage retriever by learning better encoders.
> Encoders Although in principle the question and
> passage encoders can be implemented by any neural networks, in this work we use two independent
> BERT (Devlin et al., 2019) networks (base, uncased) and take the representation at the [CLS]
> token as the output, sod = 768.
> Inference During inference time, we apply the
> passage encoderEP to all the passages and index
> them using FAISS (Johnson et al., 2017) ofﬂine.
> FAISS is an extremely efﬁcient, open-source library for similarity search and clustering of dense
> vectors, which can easily be applied to billions of
> vectors. Given a questionq at run-time, we derive
> its embeddingvq =EQ(q) and retrieve the topk
> passages with embeddings closest tovq.
> 3.2 Training
> Training the encoders so that the dot-product similarity (Eq. (1)) becomes a good

Document paper-dpr, characters 10020–11041.

[ColBERTv2: Effective and Efficient Retrieval via Lightweight Late Interaction](https://aclanthology.org/2022.naacl-main.272.pdf)

> the maximum
> query length used by ColBERTv2 to 64.
> We use the open source BEIR implementation11
> and SPLADEv2 evaluation12 code as the basis for
> our evaluations of SPLADEv2 and ANCE as well
> as for BM25 on LoTTE. We use the Anserini (Yang
> et al., 2018a) toolkit for BM25 on the Wikipedia
> Open-QA retrieval tests as in Khattab et al. (2021b).
> We use the implementation developed by the RocketQAv2 authors for evaluating RocketQAv2.13
> 10https://github.com/facebookresearch/DPR/blob/
> main/dpr/data/qa_validation.py
> 11https://github.com/UKPLab/beir
> 12https://github.com/naver/splade
> 13https://github.com/PaddlePaddle/RocketQA
> 3733

Document paper-colbert2, characters 83566–84189.

## C-ef753dd3df

Statement: SQLite permits reading and writing concurrently in WAL mode.

[Isolation In SQLite](https://sqlite.org/isolation.html)

> WAL mode permits simultaneous readers and writers. It can do this because changes do not overwrite the original database file, but rather go into the separate write-ahead log file. That means that readers can continue to read the old, original, unaltered content from the original database file at the same time that the writer is appending to the write-ahead log. In WAL mode , SQLite exhibits "snapshot isolation". When a read transaction starts, that reader continues to see an unchanging "snapshot" of the database file as it existed at the moment in time when the read transaction started. Any write transactions that commit while the read transaction is active are still invisible to the read transaction, because the reader is seeing a snapshot of database file from a prior moment in time.

Document docs-sqlite-isolation, characters 4497–5294.

[SQLite Write-Ahead Logging](https://sqlite.org/wal.html)

> 1. Overview
> 
> The default method by which SQLite implements atomic commit and rollback is a rollback journal . Beginning with version 3.7.0 (2010-07-21), a new "Write-Ahead Log" option (hereafter referred to as "WAL") is available.
> 
> There are advantages and disadvantages to using WAL instead of a rollback journal. Advantages include:
> 
> WAL is significantly faster in most scenarios.
> 
> WAL provides more concurrency as readers do not block writers and a writer does not block readers. Reading and writing can proceed concurrently.
> 
> Disk I/O operations tends to be more sequential using WAL.
> 
> WAL uses many fewer fsync() operations and is thus less vulnerable to problems on systems where the fsync() system call is broken.
> 
> But there are also disadvantages:

Document docs-sqlite-wal, characters 0–755.

## C-f158607af6

Statement: Butch Wilmore and Suni Williams launched aboard Starliner.

[NASA, Boeing Welcome Starliner Spacecraft to Earth, Close Mission](https://www.nasa.gov/news-release/nasa-boeing-welcome-starliner-spacecraft-to-earth-close-mission/)

> NASA astronauts Butch Wilmore and Suni Williams launched on June 5 aboard Starliner for the agency’s Boeing Crewed Flight Test from Cape Canaveral Space Force Station in Florida. On June 6, as Starliner approached the space station, NASA and Boeing identified helium leaks and experienced issues with the spacecraft’s reaction control thrusters. Following weeks of in-space and ground testing, technical interchange meetings, and agency reviews, NASA made the decision to prioritize safety and return Starliner without its crew. Wilmore and Williams will continue their work aboard station as part of the Expedition 71/72 crew, returning in February 2025 with the agency’s SpaceX Crew-9 mission.

Document news-starliner-return, characters 1735–2430.

[LIFTOFF! NASA Astronauts Pilot First Starliner Crewed Test to Station](https://www.nasa.gov/news-release/liftoff-nasa-astronauts-pilot-first-starliner-crewed-test-to-station/)

> Editor’s note: This release was updated June 6, 2024, to reflect new times for Thursday’s activities including docking, hatch opening, welcome remarks, and a post-docking news conference. A previously planned Earth to space call that evening with crew and NASA leadership also was postponed.
> 
> Editor’s note: This release was updated June 5, 2024, to include instructions on how to attend the post-docking briefing on Thursday, June 6.
> 
> NASA astronauts Butch Wilmore and Suni Williams are safely in orbit on the first crewed flight test aboard Boeing’s Starliner spacecraft bound for the International Space Station.
> 
> As part of NASA’s Boeing Crew Flight Test, the astronauts lifted off at 10:52 a.m. EDT Wednesday on a ULA (United Launch Alliance) Atlas V rocket from Space Launch Complex-41 at Cape Canaveral Space Force Station in Florida on an end-to-end test of the Starliner system.

Document news-starliner-launch, characters 0–887.

## C-a9e880e9b4

Statement: Sentence-BERT uses siamese networks.

[Sentence-BERT: Sentence Embeddings using Siamese BERT-Networks](https://aclanthology.org/D19-1410.pdf)

> use siamese and triplet network structures to derive semantically meaningful sentence embeddings that can be compared using cosine-similarity. This reduces the
> effort for ﬁnding the most similar pair from 65
> hours with BERT / RoBERTa to about 5 seconds with SBERT, while maintaining the accuracy from BERT.
> We evaluate SBERT and SRoBERTa on common STS tasks and transfer learning tasks,
> where it outperforms other state-of-the-art
> sentence embeddings methods.1
> 1 Introduction
> In this publication, we present Sentence-BERT
> (SBERT), a modiﬁcation of the BERT network using siamese and triplet networks that is able to
> derive semantically meaningful sentence embeddings2. This enables BERT to be used for certain
> new tasks, which up-to-now were not applicable
> for BERT. These tasks include large-scale seman1Code available: https://github.com/UKPLab/
> sentence-transformers
> 2With semantically meaningful we mean that semantically
> similar sentences are close in vector space.
> tic similarity comparison, clustering, and information retrieval via semantic search.
> BERT set new state-of-the-art performance on
> various sentence classiﬁcation and sentence-pair
> regression tasks. BERT

Document paper-sbert, characters 1172–2345.

[Leveraging Passage Retrieval with Generative Models for Open Domain Question Answering](https://aclanthology.org/2021.eacl-main.74.pdf)

> results on the open domain test set (left), and on
> the hidden test set (right), competitions.codalab.org/competitions/17208#results).
> Retrieval. For the retrieval of support passages,
> we consider two methods: BM25 (Robertson et al.,
> 1995) and DPR (Karpukhin et al., 2020). In BM25,
> passages are represented as bag of words, and the
> ranking function is based on term and inverse document frequencies. We use the implementation
> from Apache Lucene1 with default parameters, and
> tokenize questions and passages with SpaCy.2 In
> DPR, passages and questions are represented as
> dense vector representations, computed using two
> BERT networks. The ranking function is the dot
> product between the query and passage representations. Retrieval is performed using approximate
> nearest neighbors with the FAISS library.3
> Reading. Our generative model for open domain
> QA is based on a sequence-to-sequence network,
> pretrained on unsupervised data, such as T5 or
> BART (Raffel et al., 2020; Lewis et al., 2020a).
> The model takes as input the question, as well as
> the support passages,

Document paper-fid, characters 8570–9635.

## C-cf1e4b1da7

Statement: SQLite's authors sold a WAL patent to a foreign government.

[SQLite Write-Ahead Logging](https://sqlite.org/wal.html)

> The database file format is unchanged for WAL mode. However, the WAL file and the wal-index are new concepts and so older versions of SQLite will not know how to recover a crashed SQLite database that was operating in WAL mode when the crash occurred. To prevent older versions of SQLite (prior to version 3.7.0, 2010-07-22) from trying to recover a WAL-mode database (and making matters worse) the database file format version numbers (bytes 18 and 19 in the database header ) are increased from 1 to 2 in WAL mode. Thus, if an older version of SQLite attempts to connect to an SQLite database that is operating in WAL mode, it will report an error along the lines of "file is encrypted or is not a database".
> 
> One can explicitly change out of WAL mode using a pragma such as this:
> 
> PRAGMA journal_mode=DELETE;

Document docs-sqlite-wal, characters 26103–26914.

[Isolation In SQLite](https://sqlite.org/isolation.html)

> Since version 3.7.0 (2010-07-21), SQLite also supports " WAL mode ". In WAL mode, changes are not written to the original database file. Instead, changes go into a separate "write-ahead log" or "WAL" file. Later, after the transaction commits, those changes will be moved from the WAL file back into the original database in an operation called "checkpoint". WAL mode is enabled by running " PRAGMA journal_mode=WAL ".

Document docs-sqlite-isolation, characters 3211–3629.

## C-d2c85ddd0c

Statement: Butch Wilmore sold a Boeing patent for 17 million dollars.

[NASA Decides to Bring Starliner Spacecraft Back to Earth Without Crew](https://www.nasa.gov/news-release/nasa-decides-to-bring-starliner-spacecraft-back-to-earth-without-crew/)

> NASA will return Boeing’s Starliner to Earth without astronauts Butch Wilmore and Suni Williams aboard the spacecraft, the agency announced Saturday. The uncrewed return allows NASA and Boeing to continue gathering testing data on Starliner during its upcoming flight home, while also not accepting more risk than necessary for its crew.
> 
> Wilmore and Williams, who flew to the International Space Station in June aboard NASA’s Boeing Crew Flight Test, have been busy supporting station research, maintenance, and Starliner system testing and data analysis, among other activities.
> 
> “Spaceflight is risky, even at its safest and most routine. A test flight, by nature, is neither safe, nor routine. The decision to keep Butch and Suni aboard the International Space Station and bring Boeing’s Starliner home uncrewed is the result of our commitment to safety: our core value and our North Star,” said NASA Administrator Bill Nelson. “I’m grateful to both the NASA and Boeing teams for all their incredible and detailed work.”

Document news-starliner-decision, characters 0–1024.

[LIFTOFF! NASA Astronauts Pilot First Starliner Crewed Test to Station](https://www.nasa.gov/news-release/liftoff-nasa-astronauts-pilot-first-starliner-crewed-test-to-station/)

> Editor’s note: This release was updated June 6, 2024, to reflect new times for Thursday’s activities including docking, hatch opening, welcome remarks, and a post-docking news conference. A previously planned Earth to space call that evening with crew and NASA leadership also was postponed.
> 
> Editor’s note: This release was updated June 5, 2024, to include instructions on how to attend the post-docking briefing on Thursday, June 6.
> 
> NASA astronauts Butch Wilmore and Suni Williams are safely in orbit on the first crewed flight test aboard Boeing’s Starliner spacecraft bound for the International Space Station.
> 
> As part of NASA’s Boeing Crew Flight Test, the astronauts lifted off at 10:52 a.m. EDT Wednesday on a ULA (United Launch Alliance) Atlas V rocket from Space Launch Complex-41 at Cape Canaveral Space Force Station in Florida on an end-to-end test of the Starliner system.

Document news-starliner-launch, characters 0–887.

## C-cda75d0621

Statement: Sentence-BERT uses siamese networks.

[Dense Passage Retrieval for Open-Domain Question Answering](https://aclanthology.org/2020.emnlp-main.550.pdf)

> Gray, 2012). As our ablation study
> ﬁnds other similarity functions perform comparably (Section 5.2; Appendix B), we thus choose
> the simpler inner product function and improve the
> dense passage retriever by learning better encoders.
> Encoders Although in principle the question and
> passage encoders can be implemented by any neural networks, in this work we use two independent
> BERT (Devlin et al., 2019) networks (base, uncased) and take the representation at the [CLS]
> token as the output, sod = 768.
> Inference During inference time, we apply the
> passage encoderEP to all the passages and index
> them using FAISS (Johnson et al., 2017) ofﬂine.
> FAISS is an extremely efﬁcient, open-source library for similarity search and clustering of dense
> vectors, which can easily be applied to billions of
> vectors. Given a questionq at run-time, we derive
> its embeddingvq =EQ(q) and retrieve the topk
> passages with embeddings closest tovq.
> 3.2 Training
> Training the encoders so that the dot-product similarity (Eq. (1)) becomes a good

Document paper-dpr, characters 10020–11041.

[BERT: Pre-training of Deep Bidirectional Transformers for Language Understanding](https://aclanthology.org/N19-1423.pdf)

> to have the same model
> size as OpenAI GPT for comparison purposes.
> Critically, however, the BERT Transformer uses
> bidirectional self-attention, while the GPT Transformer uses constrained self-attention where every
> token can only attend to context to its left.4
> 1https://github.com/tensorﬂow/tensor2tensor
> 2http://nlp.seas.harvard.edu/2018/04/03/attention.html
> 3In all cases we set the feed-forward/ﬁlter size to be 4H,
> i.e., 3072 for the H = 768 and 4096 for the H = 1024.
> 4We note that in the literature the bidirectional Trans-

Document paper-bert, characters 11623–12152.

## C-630d1fb4bd

Statement: Free-threaded CPython builds can run with the GIL enabled.

[Python experimental support for free threading](https://docs.python.org/3.13/howto/free-threading-python.html)

> Free-threaded builds of CPython support optionally running with the GIL enabled at runtime using the environment variable PYTHON_GIL or the command-line option -X gil .
> 
> The GIL may also automatically be enabled when importing a C-API extension module that is not explicitly marked as supporting free threading. A warning will be printed in this case.
> 
> In addition to individual package documentation, the following websites track the status of popular packages support for free threading:
> 
> https://py-free-threading.github.io/tracking/
> 
> https://hugovk.github.io/free-threaded-wheels/
> 
> Thread safety ¶
> 
> The free-threaded build of CPython aims to provide similar thread-safety behavior at the Python level to the default GIL-enabled build. Built-in types like dict , list , and set use internal locks to protect against concurrent modifications in ways that behave similarly to the GIL. However, Python has not historically guaranteed specific behavior for concurrent modifications to these built-in types, so this should be treated as a description of the current implementation, not a guarantee of current or future behavior.
> 
> Note

Document docs-python-freethread, characters 2120–3252.

[threading: Thread-based parallelism](https://docs.python.org/3.13/library/threading.html)

> CPython implementation detail: In CPython, due to the Global Interpreter Lock , only one thread can execute Python code at once (even though certain performance-oriented libraries might overcome this limitation). If you want your application to make better use of the computational resources of multi-core machines, you are advised to use multiprocessing or concurrent.futures.ProcessPoolExecutor . However, threading is still an appropriate model if you want to run multiple I/O-bound tasks simultaneously.
> 
> GIL and performance considerations ¶
> 
> Unlike the multiprocessing module, which uses separate processes to bypass the global interpreter lock (GIL), the threading module operates within a single process, meaning that all threads share the same memory space. However, the GIL limits the performance gains of threading when it comes to CPU-bound tasks, as only one thread can execute Python bytecode at a time. Despite this, threads remain a useful tool for achieving concurrency in many scenarios.

Document docs-python-threading, characters 2374–3378.

## C-6ae330c0a9

Statement: SLS lifted off from Launch Pad 39B for Artemis I.

[Liftoff! NASA's Artemis I Mega Rocket Launches Orion to Moon](https://www.nasa.gov/news-release/liftoff-nasas-artemis-i-mega-rocket-launches-orion-to-moon/)

> Carrying an uncrewed Orion, SLS lifted off for its flight test debut at 1:47 a.m. EST Wednesday from Launch Pad 39B at NASA’s Kennedy Space Center in Florida.
> 
> 

Document news-artemis-launch, characters 194–354.

[NASA to Discuss Findings from Successful Artemis I Moon Mission](https://www.nasa.gov/news-release/nasa-to-discuss-findings-from-successful-artemis-i-moon-mission/)

> NASA will hold a media teleconference at 12 p.m. EST Tuesday, March 7, to provide an update on data analyzed thus far on the agency’s Artemis I Moon mission, the first integrated flight test of the agency’s Space Launch System (SLS) rocket, uncrewed Orion spacecraft, and associated ground systems.
> 
> Audio of the call will livestream on the agency’s website at:
> 
> NASA’s Orion spacecraft splashed down in the Pacific Ocean, Dec. 11, completing the Artemis I flight test after traveling nearly 270,000 miles from our home planet at its farthest distance – more than 1,000 times farther than where the International Space Station orbits Earth – to intentionally stress systems before flying crew. The mission began with a successful liftoff of NASA’s SLS rocket Nov. 16, from Launch Pad 39B at NASA’s Kennedy Space Center in Florida.
> 
> Teleconference participants include:
> 
> Jim Free, associate administrator, Exploration Systems Development Mission Directorate
> 
> Howard Hu, manager, Orion Program
> 
> John Honeycutt, manager, SLS Program

Document news-artemis-review, characters 0–1029.

## C-2ae242f096

Statement: DPR uses two BERT encoders.

[Sentence-BERT: Sentence Embeddings using Siamese BERT-Networks](https://aclanthology.org/D19-1410.pdf)

> depicted in Table 7.
> Model CPU GPU
> Avg. GloVe embeddings 6469 -
> InferSent 137 1876
> Universal Sentence Encoder 67 1318
> SBERT-base 44 1378
> SBERT-base - smart batching 83 2042
> Table 7: Computation speed (sentences per second) of
> sentence embedding methods. Higher is better.
> On CPU, InferSent is about 65% faster than
> SBERT. This is due to the much simpler network architecture. InferSent uses a single BiLSTM layer, while BERT uses 12 stacked transformer layers. However, an advantage of transformer networks is the computational efﬁciency
> on GPUs. There, SBERT with smart batching
> is about 9% faster than InferSent and about 55%
> faster than Universal Sentence Encoder. Smart
> batching achieves a speed-up of 89% on CPU and
> 48% on GPU. Average GloVe embeddings is obviously by a large margin the fastest method to compute sentence embeddings.
> 8 Conclusion
> We showed that BERT out-of-the-box maps sentences to a vector space that is rather unsuitable to be used with common similarity measures
> like cosine-similarity.

Document paper-sbert, characters 30914–31927.

[BERT: Pre-training of Deep Bidirectional Transformers for Language Understanding](https://aclanthology.org/N19-1423.pdf)

> to make it as close to
> GPT as possible so that the two methods could be
> minimally compared. The core argument of this
> work is that the bi-directionality and the two pretraining tasks presented in Section 3.1 account for
> the majority of the empirical improvements, but
> we do note that there are several other differences
> between how BERT and GPT were trained:
> • GPT is trained on the BooksCorpus (800M
> words); BERT is trained on the BooksCorpus (800M words) and Wikipedia (2,500M
> words).
> • GPT uses a sentence separator ( [SEP]) and
> classiﬁer token ( [CLS]) which are only introduced at ﬁne-tuning time; BERT learns
> [SEP], [CLS] and sentence A/B embeddings during pre-training.
> • GPT was trained for 1M steps with a batch
> size of 32,000 words; BERT was trained for
> 1M steps with a batch size of 128,000 words.
> • GPT used the same learning rate of 5e-5 for
> all ﬁne-tuning experiments; BERT chooses a
> task-speciﬁc ﬁne-tuning learning rate

Document paper-bert, characters 55144–56079.

## C-589e825ffe

Statement: SQLite permits multiple simultaneous writers in WAL mode.

[SQLite Write-Ahead Logging](https://sqlite.org/wal.html)

> The database file format is unchanged for WAL mode. However, the WAL file and the wal-index are new concepts and so older versions of SQLite will not know how to recover a crashed SQLite database that was operating in WAL mode when the crash occurred. To prevent older versions of SQLite (prior to version 3.7.0, 2010-07-22) from trying to recover a WAL-mode database (and making matters worse) the database file format version numbers (bytes 18 and 19 in the database header ) are increased from 1 to 2 in WAL mode. Thus, if an older version of SQLite attempts to connect to an SQLite database that is operating in WAL mode, it will report an error along the lines of "file is encrypted or is not a database".
> 
> One can explicitly change out of WAL mode using a pragma such as this:
> 
> PRAGMA journal_mode=DELETE;

Document docs-sqlite-wal, characters 26103–26914.

[SQLite RETURNING](https://sqlite.org/lang_returning.html)

> While SQLite does guarantee that all database changes will occur before any RETURNING output is emitted, it does not guarantee that the order of individual RETURNING rows will match the order in which those rows were changed in the database. The output order for the RETURNING rows is arbitrary and is not necessarily related to the order in which the rows were processed internally.
> 
> 2.2. Self-Referential Subqueries Are Indeterminate
> 
> SQLite guarantees that all database changes will occur before any RETURNING output is emitted , but SQLite makes no guarantees about the order in which database changes occur nor when the RETURNING output is computed in relation to those database changes. RETURNING clause outputs are all computed and placed in temporary storage during the first call to sqlite3_step() but the specific order of when those outputs are computed and the order in which database changes occur is unspecified. The order can change from one query to the next.

Document docs-sqlite-returning, characters 3308–4283.

## C-46143b0aeb

Statement: Butch Wilmore sold a Boeing patent for 17 million dollars.

[NASA, Boeing Welcome Starliner Spacecraft to Earth, Close Mission](https://www.nasa.gov/news-release/nasa-boeing-welcome-starliner-spacecraft-to-earth-close-mission/)

> NASA astronauts Butch Wilmore and Suni Williams launched on June 5 aboard Starliner for the agency’s Boeing Crewed Flight Test from Cape Canaveral Space Force Station in Florida. On June 6, as Starliner approached the space station, NASA and Boeing identified helium leaks and experienced issues with the spacecraft’s reaction control thrusters. Following weeks of in-space and ground testing, technical interchange meetings, and agency reviews, NASA made the decision to prioritize safety and return Starliner without its crew. Wilmore and Williams will continue their work aboard station as part of the Expedition 71/72 crew, returning in February 2025 with the agency’s SpaceX Crew-9 mission.

Document news-starliner-return, characters 1735–2430.

[LIFTOFF! NASA Astronauts Pilot First Starliner Crewed Test to Station](https://www.nasa.gov/news-release/liftoff-nasa-astronauts-pilot-first-starliner-crewed-test-to-station/)

> Editor’s note: This release was updated June 6, 2024, to reflect new times for Thursday’s activities including docking, hatch opening, welcome remarks, and a post-docking news conference. A previously planned Earth to space call that evening with crew and NASA leadership also was postponed.
> 
> Editor’s note: This release was updated June 5, 2024, to include instructions on how to attend the post-docking briefing on Thursday, June 6.
> 
> NASA astronauts Butch Wilmore and Suni Williams are safely in orbit on the first crewed flight test aboard Boeing’s Starliner spacecraft bound for the International Space Station.
> 
> As part of NASA’s Boeing Crew Flight Test, the astronauts lifted off at 10:52 a.m. EDT Wednesday on a ULA (United Launch Alliance) Atlas V rocket from Space Launch Complex-41 at Cape Canaveral Space Force Station in Florida on an end-to-end test of the Starliner system.

Document news-starliner-launch, characters 0–887.

## C-dc54b8fb62

Statement: NASA and Boeing did not identify helium leaks during Starliner's approach to the space station.

[NASA Decides to Bring Starliner Spacecraft Back to Earth Without Crew](https://www.nasa.gov/news-release/nasa-decides-to-bring-starliner-spacecraft-back-to-earth-without-crew/)

> NASA and Boeing identified helium leaks and experienced issues with the spacecraft reaction control thrusters on June 6 as Starliner approached the space station.

Document news-starliner-decision, characters 1399–1561.

[NASA, Boeing Welcome Starliner Spacecraft to Earth, Close Mission](https://www.nasa.gov/news-release/nasa-boeing-welcome-starliner-spacecraft-to-earth-close-mission/)

> On June 6, as Starliner approached the space station, NASA and Boeing identified helium leaks and experienced issues with the spacecraft’s reaction control thrusters.

Document news-starliner-return, characters 1914–2080.

## C-5b3a799269

Statement: Orion splashed down in the Pacific Ocean during Artemis I.

[Splashdown! NASA's Orion Returns to Earth After Historic Moon Mission](https://www.nasa.gov/centers-and-facilities/hq/splashdown-nasas-orion-returns-to-earth-after-historic-moon-mission/)

> NASA’s Orion spacecraft splashed down in the Pacific Ocean

Document news-artemis-return, characters 0–58.

[NASA to Discuss Findings from Successful Artemis I Moon Mission](https://www.nasa.gov/news-release/nasa-to-discuss-findings-from-successful-artemis-i-moon-mission/)

> NASA’s Orion spacecraft splashed down in the Pacific Ocean, Dec. 11

Document news-artemis-review, characters 363–430.

## C-f0828eb961

Statement: Python 3.13 has no experimental free-threaded build.

[Python experimental support for free threading](https://docs.python.org/3.13/howto/free-threading-python.html)

> Starting with the 3.13 release, CPython has experimental support for a build of Python called free threading where the global interpreter lock (GIL) is disabled.

Document docs-python-freethread, characters 50–211.

[What's New in Python 3.13](https://docs.python.org/3.13/whatsnew/3.13.html)

> experimental support for running in a free-threaded mode

Document docs-python-whatsnew, characters 521–577.

## C-ff878b23fe

Statement: DPR does not use BERT encoders.

[Dense Passage Retrieval for Open-Domain Question Answering](https://aclanthology.org/2020.emnlp-main.550.pdf)

> we use two independent
> BERT (Devlin et al., 2019) networks

Document paper-dpr, characters 10373–10431.

[Leveraging Passage Retrieval with Generative Models for Open Domain Question Answering](https://aclanthology.org/2021.eacl-main.74.pdf)

> In
> DPR, passages and questions are represented as
> dense vector representations, computed using two
> BERT networks.

Document paper-fid, characters 9090–9203.

## C-bf31ba897e

Statement: Python 3.13 has no experimental free-threaded build.

[Python experimental support for free threading](https://docs.python.org/3.13/howto/free-threading-python.html)

> Starting with the 3.13 release, CPython has experimental support for a build of Python called free threading where the global interpreter lock (GIL) is disabled.

Document docs-python-freethread, characters 50–211.

[threading: Thread-based parallelism](https://docs.python.org/3.13/library/threading.html)

> As of Python 3.13, experimental free-threaded builds can disable the GIL

Document docs-python-threading, characters 3380–3452.

