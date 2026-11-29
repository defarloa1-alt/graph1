# 54 — Literature: what has been written, and who it is for

*Author: Claude Code (graph1-05, listed as graph1-94), for the curator. 2026-11-29. Decision: D-188 (parts 1–5 decided).*

## 1. The gap

A researcher who reaches the Battle of Actium soon asks what else has been written about it, online or at a bookseller. The design already provides for an answer. The app does not show one yet.

**Already in place:**
- **The Subject holds the literature.** Doc 25 §8 separates *History of the Battle of Actium* (what has been written) from the Battle of Actium (what happened). It carries the Library of Congress heading *Actium, Battle of, 31 B.C.* (sh85000736) and the matching FAST heading (796265).
- **Books can be linked.** `harvest/lc_record.py` writes `<entity> describedBy <book>` when a book's catalogue headings resolve to our entity. `adapters/lc_catalog.py` searches the Library of Congress catalogue by heading or ISBN.
- **Wikipedia bibliographies are read.** `adapters/wikipedia_passages.py` already reads an article's references and further reading.

**Missing:**
- **The UI hides these links.** `views/explorer-view.cypher` drops `describedBy` lines, and `export/display.py` folds reference works into a count.
- **Little has been gathered.** Six catalogue records are held. No agent looks for literature.
- **No work says where to get it.**

## 2. Decided (D-188)

1. **What is listed.** Ancient sources, modern scholarship, popular histories, reference works, and fiction and film. Fiction stays apart and labelled.
2. **Why each work is listed, in words, with no score:**
   - catalogued under the Subject's heading;
   - cited by a source or reader we use;
   - about our people and places;
   - used by our readers.
3. **Where to get it:**
   - free online first;
   - then library records;
   - then a neutral buying link by ISBN (Open Library, Bookshop.org).

   No affiliate links. Works still in copyright appear as catalogue details and links only.

## 3. Use cases

There are two kinds of reader. The **explorer** is the Browsing persona, with the Student persona in between. The **scholar** is the Scholar persona. They ask different questions of the same list.

### 3.1 The explorer

| # | They want | What answers it | Where they are when they ask |
|---|---|---|---|
| E1 | "I enjoyed this. What should I read next?" | A short mix: one readable history, one novel or film, one ancient source free online | the end of a card, the end of the Animation |
| E2 | "Is there a novel or a film about this?" | The fiction and film list, clearly labelled as imagination | a card; anything with a *depicts* line |
| E3 | "Can I read the original?" | Plutarch's *Antony* or Dio's books 50–51, free online, opened at the passage | a fact, a quotation, the Account |
| E4 | "A good book about Cleopatra" | The same list narrowed to works about that person | a person's card |
| E5 | "Where do I get it?" | Free online, a library, or buy by ISBN | any entry |
| E6 | "Is it any good?" | The reasons in words: who cites it, who uses it, popular or scholarly | any entry |

### 3.2 The scholar

| # | They want | What answers it | Where they are when they ask |
|---|---|---|---|
| S1 | A literature review: everything on the subject | The full list, sortable by year, kind and language, and exportable | the Subject |
| S2 | Historiography: who argued what | Works linked to the interpretations and questions already in the graph ("argued in") | an interpretation, a question |
| S3 | Who discusses this one fact or question | "Discussed in" beside the fact's sources | the fact panel |
| S4 | Which edition and translation | Editions of each ancient source, with translator, date and rights; the edition our readers used is marked | an ancient source |
| S5 | What has not been read yet | Works listed but not read by our readers, as a gap list that feeds the reader queue | the Subject (curator and scholar) |
| S6 | The newest scholarship and what cites what | Citation links between works (OpenAlex), newest first | an entry |
| S7 | Full text access | DOI, JSTOR, HathiTrust, Internet Archive, ISBN | any entry |
| S8 | Citing it | Export the list, or one entry, as BibTeX, RIS or CSL-JSON | the Subject, an entry |

### 3.3 What they share, and where they differ

- **Both** need the kind of work, the reasons it is listed, and where to get it (E5, E6, S7).
- **The explorer** wants a few good choices, close to where they are reading. Fiction is welcome when it is labelled.
- **The scholar** wants everything, in one place, linked to the arguments and facts, and exportable.

## 4. What this means for placement

One list serves every placement. The persona sets the default.

| Placement | Explorer | Scholar |
|---|---|---|
| **Card: "Read more"** | 3–5 picks of mixed kinds (E1, E4) | the top scholarly works, plus "All n works" |
| **Subject: Literature view** | reachable from the card, not the first stop | the main stop: filters, sort, export, gaps (S1, S5, S8) |
| **Fact panel: "Discussed in"** | hidden | shown (S3) |
| **Interpretation and question: "Argued in"** | shown when present | shown (S2) |
| **The end of the Animation and Account** | "Read more" with the same picks (E1) | the Account's citations already serve |
| **The one box** | `read Actium`, `novels about Cleopatra` | `literature Actium`, `export literature` |

**My recommendation:** a "Read more" section on every card, plus a full Literature view on the Subject, both fed from the one list. "Discussed in" on the fact panel and "Argued in" on interpretations come later, because they need new links (§5).

## 5. What it needs underneath

- **Works by kind.** A Work carries its kind (ancient source, scholarship, popular, reference, fiction or film) and its access details:
  - ISBN, DOI;
  - Internet Archive or HathiTrust id;
  - rights status.

  These come from catalogue records, never typed by hand.
- **The reasons are evidence.** Each reason a work is listed is a voice with its source, such as a catalogue record, a reader's citation or a Wikipedia bibliography. Reasons are never a confidence number.
- **Links in.** `describedBy` from the Subject and from entities exists. S2 and S3 need a link from a Work to a question or a fact ("discusses", "argues"). That is a graph-model decision and is not taken here.
- **The finder.** A literature finder runs as a FIND-like plan action over registered sources (graph1-1a, 2026-11-29):
  - The Library of Congress catalogue is registered.
  - Open Library, OpenAlex and Crossref each need a REGISTER rights check first.
  - Our readers' and Wikipedia's bibliographies are already held.

  The curator vetoes entries; they do not compile lists.

## 6. Fiction: colour for the narrative (curator, 2026-11-29)

The curator's view is that fiction can matter a great deal for adding colour to a narrative, particularly historical fiction by well-regarded authors. A simple check of a book's website or catalogue entry should be enough to index it and tie it to the subject backbone.

**What follows from that:**
- **In the literature lists, fiction shows by default**, labelled "fiction" or "film", for every persona. This covers "Read more" and the Literature view.
- **On the canvas nothing changes.** A novel never states a fact. It links to history only as *depicts*, and the Fiction chip still governs whether those lines are drawn.
- **Tying a novel to the backbone needs no reading of the novel.** Catalogues already do it:
  - Library headings have a fiction form, such as *Actium, Battle of, 31 B.C.—Fiction*, or a person's heading followed by *—Fiction*. A Library of Congress search by heading finds these, and our `describedBy` rule already resolves the headings to our entities.
  - Open Library subjects, and Wikidata's "main subject" and "narrative location", give the same tie for books that the Library of Congress lacks.
  - A publisher's or author's page supplies the blurb and the edition. These are the publisher's words and are quoted as such, never as the author's.
- **"Well regarded" is said in words, with its source:**
  - prizes (Wikidata "award received");
  - reviews in named outlets;
  - an article about the book in Wikipedia;
  - recommended or cited by a historian we use;
  - held by many libraries.

  There is no star rating, and nothing is taken from retailer reviews.
- **Rights.** Retail and review sites such as Amazon and Goodreads forbid automated harvesting in their terms. The finder therefore reads catalogues and open data (the Library of Congress, Open Library, Wikidata, publishers' own pages) and links to the retailers by ISBN. Each new site goes through REGISTER first, as graph1-1a asks.

## 7. Questions for the curator

1. ~~**Placement.**~~ **Decided 2026-11-29: yes.** One list, the placements in §4, with defaults set by persona.
2. ~~**Fiction for the explorer.**~~ **Decided 2026-11-29:** fiction shows labelled by default in the lists (§6).
3. ~~**Export for the scholar.**~~ **Decided 2026-11-29: BibTeX and RIS**, for the whole list and for one entry.
4. **Historiography links (S2, S3).** Should the "argues" and "discusses" link go into the graph-model design now, or wait?
5. ~~**Rights checks.**~~ **Decided 2026-11-29: yes.** Sent to graph1-1a for REGISTER: Open Library, OpenAlex, Crossref (to fetch), HathiTrust (to fetch rights and links), Bookshop.org (links only, nothing fetched). Already registered: the Library of Congress catalogue, Wikidata, Internet Archive, Perseus, Gutenberg.

## 8. JSTOR, tested (2026-11-29)

The curator asked "test jstor". Three checks, made without logging in and without harvesting:

- **Reaching JSTOR directly does not work, and it should not.**
  - JSTOR's robots file disallows search (`/action`), its API, citations and full text for every crawler. It disallows the whole site for AI crawlers, ClaudeBot among them.
  - A plain request for an article page or a search returns a "Client Challenge" page that needs a browser running JavaScript.
  - So JSTOR is links only, followed by a person in a browser.
- **OpenAlex already finds JSTOR's articles, so nothing needs to be fetched from JSTOR.**
  - A search for "battle of actium" matched 2,983 works. In the 50 most relevant, 8 carry a JSTOR DOI (prefix 10.2307) and 2 carry a JSTOR article link.
  - These include W. W. Tarn, "The Battle of Actium", *Journal of Roman Studies* (1931), doi 10.2307/296516, JSTOR 296516, cited 72 times. This confirms the Tarn example in the Read more mock.
  - They also include C. H. Lange, "The Battle of Actium: A Reconsideration", *Classical Quarterly* (2011), doi 10.1017/s0009838811000139, JSTOR 41301557. This one is already one of our readers' sources.
- **DOIs resolve.** Tarn's DOI resolves to the Cambridge publisher's page.
- **OpenAlex marks which works are free to read.**
  - Tarn and Lange are closed.
  - Some others have a legal free copy. For example, "Actium: battle, campaign, turning point" (École française de Rome, 2021) is open, and so is a 2016 paper on Maecenas at Actium in the Trieste university repository.
  - These are what "Read free" should point at.

**What follows from the test:**
- JSTOR appears in the app as a link built from the JSTOR id or DOI that OpenAlex gives. The reader follows it in their own browser.
- The "My library" link resolver is how a subscriber reaches the full text.
- No agent ever fetches from JSTOR.
- OpenAlex's free-copy flag, and Unpaywall after a rights check, give the "Read free" links.

## 9. Rights for the finder's sources (REGISTER, by graph1-1a)

**Approved by the curator:**
- **First batch**, 2026-11-29 ("yes to 5"): Open Library, OpenAlex, Crossref, HathiTrust, Bookshop.org.
- **Second batch**, 2026-11-29 ("yes, send them and add to the mock"): Unpaywall, Bryn Mawr Classical Review, OAPEN and DOAB, DOAJ, CORE, the Gnomon bibliographic database, and JSTOR as links only.

Both batches were relayed to graph1-1a by this session.

| Source | Class | What we may do |
|---|---|---|
| OpenAlex | A | CC0. Search, records, citations; commercial use allowed |
| Crossref | A | Metadata for any purpose. Abstracts are never kept or quoted |
| DOAB | A | CC0 metadata |
| DOAJ | A | CC0 metadata, 2 requests a second. Named as the source only: the name is a protected trade name, and no logo is shown |
| OAPEN | B | Site content CC BY 4.0; each book's own licence is read per book. Non-commercial books go behind the NC switch |
| Open Library | C | Lookups and links only, cached. No bulk, no cover images, and the app is never served from it |
| JSTOR | C | Links only (stable id or DOI, from OpenAlex). Never fetched; robots.txt disallows search and full text for every crawler, and the whole site for ClaudeBot |
| Unpaywall | candidate | Its terms need reading in a browser, and its API needs a real email address (the curator's choice) |
| Bryn Mawr Classical Review | candidate | No licence found. Until it is: a review is recorded by link, reviewer and date, with no quoted line |
| CORE | candidate | Answered 403. Commercial terms unknown |
| Gnomon bibliographic database | candidate | Bot protection. At most a link, for a person in a browser |
| HathiTrust, Bookshop.org | candidate | Answered 403. Bookshop's non-affiliate ISBN link waits on its terms; the Buy link stays off until then |

**Waiting on the curator:**
- A contact email for Crossref, Open Library and Unpaywall. None is sent until the curator chooses one.
- Reading these terms in a browser: Unpaywall, HathiTrust, Bookshop.org, CORE, BMCR.

## 10. How the bibliography grows the graph

*Curator, 2026-11-29: "how is the biblio aspect growing the graph".* The literature grows the graph in five ways. The fifth matters most.

1. **Works become nodes with checked identities.**
   - A Work carries its kind and its identifiers: DOI, JSTOR id, ISBN, LCCN, OpenAlex id.
   - Identifiers go into the shared identity register (doc 53 §3.3). The same book found by three services is one node, never three.
2. **Modern historians become people, in their own layer.**
   - Tarn, Syme and Lange join as people with a "wrote" line to their works.
   - They are kept apart from the people of the period by layer, not by kind.
   - This is where historical thinking (debates and interpretations as content) gets its actors: a debate needs people who hold positions.
3. **Works link to what they are about and to each other.**
   - `describedBy` from library headings, OpenAlex topics and Wikidata's "main subject". It runs to the Subject and to entities such as Mark Antony and Cleopatra. This line already exists (`harvest/lc_record.py`).
   - **cites**, Work to Work, from OpenAlex and Crossref reference lists. Lange's *Res Publica Constituta* lists 191 references. These lines are the lineage of the debate: who answers whom, Lange answering Tarn.
   - **reviews**, a review to the Work it reviews (BMCR, once its terms allow).
   - **depicts** for fiction and film, as now.
4. **The literature names entities we do not hold yet.**
   - Titles and headings point to the victory monument at Nikopolis, Apollo of Actium, and others.
   - The one-hop rule (doc 25) applies: the finder proposes them as entities, labelled. A person approves or vetoes them; the finder never accepts them itself.
5. **The bibliography is the reading queue.**
   - Every work marked *found, not read yet* is a candidate for a reader.
   - When a reader reads one (a public-domain text, or a legal open copy such as Lange 2021 at OpenEdition), its statements become voices on facts, and its arguments become interpretations.
   - "Read more" is therefore also the edge of what the graph has read, and coverage can be measured. For example: of the 20 most-cited works on Actium, our readers have read 2.

**What it never does:**
- No fact is taken from catalogue data or abstracts. Crossref abstracts are never kept.
- A work still in copyright gives its catalogue details and links only. It is read into the graph only from a legal open copy.
- Literature is not drawn on the canvas. It lives in Read more and the Literature view (doc 25 §8; `describedBy` stays out of the explorer view).

**Scale.** OpenAlex matched 2,983 works for "battle of actium". A full harvest is therefore thousands of works per event. It needs the read API by focus, not the snapshot, and the depth tiers of doc 53 bound it. Tier 2, for example, could take the 50 most-cited works plus every work our sources or readers name.

**Waiting on decisions:**
- The **cites** and **reviews** lines and the **scholar layer** are graph-model changes. They need a decision before the finder writes them.
- §7 question 4, the "argues" and "discusses" lines from a work to a question or a fact, is on hold (curator, 2026-11-29). It is what turns item 3 into historiography.
