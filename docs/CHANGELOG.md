# A-Z+T Changelog

#UW priorities:
- sorting by click and drag
- check recording and transcription tasks are working normally
- ?other comparative wordlists

#Next up:
- rework USAGE.md
- Parsing:
  - Addition of second forms (primary data)
  - Parsing of lexeme forms (analysis)
  - writing of lexical categories (analysis)
  - Store affixes in entry and elsewhere (new settings file?)
  - Clarity for user wrt what is data (i.e. lc, pl, imp), and what is analysis (i.e., lx, ps) —in the presentation of the task itself, and in the documentation
- Migration to working on the appropriate form, synchronizing across frame definitions, etc.
- Catch up on translation
- make singleton reports run not in background, or give user more helpful info, if analysis isn't done.
- ?check on bug with getprofile in reports bringing up taskchooser; fixed in other tasks, but not reports?
- make showoriginalorthographyinreports a UI switch

# Version 1.15.71 (2026-12-16)

Confirmed by Kent (2026-12-16):
- **Sort page 'Other …' offers the letters already decided.** For consonants and vowels, it posts
  a small menu right there: the letters this lexicon already has that aren't a group on the page,
  then "Something else" (the next number, as before). A letter picked names the new group; the
  group joins that letter the usual way once it is verified. No letters yet: no menu, as before.

# Version 1.15.70 (2026-12-16)

Confirmed by Kent (2026-12-16):
- **Verify page: cards can be moved.** A card leaving the page (clicked out, or dragged onto
  another as the same word) leaves an empty space in its place; drag any card onto an empty space
  to move it there (its old place becomes the empty space). Layout only: nothing is re-sorted.

# Version 1.15.69 (2026-12-16)

Awaiting verification:
- **The log is much shorter** (audit of a 19-hour log: ~80% of lines expected to go).
  - Gone: success echoes ("Checking that removal worked", "Field removal succeeded"), "Going to
    wait for <Frame…>", "SGBF refresh called", and four finished diagnostics (DIAG-verify-wrap,
    -virt, -rowheight, -chartimg). "Leaving placement to the compositor" is said once per run.
  - Letter presort: one "letter ‘g’ ← item (+N pooled)" line per item, not one per pooled member;
    "‘g’ removed from verified list" only when it was verified (it said so ~8,000 times wrongly).
  - Form update: one "update forms: N words — …" summary per pass; every word changed or refused
    still has its own line. The per-word CHECK/OK/UNCHANGED lines need `--log-formconform`.
  - Webview window mechanics (show/hide, fits, page and widget waits) need `--log-windows`.
    Always logged: windows made, a fit that changed size, content wider than a fullscreen
    window, a page wait of 1 s or more, and layout faults (once per kind, then at 10×, 100×…).
  - Quieter: the polygraph notice (once per polygraph), "Stored … settings", "No sorted groups
    recorded yet", "Group added" (one line per page now), and the duplicate "Removing sense"
    from verify pages.
- **Long sessions no longer pile up windows** (webview; the cause of "Too many open files",
  2026-12-03 and 2026-12-14). Each sort, verify and join page, and each move to the next check,
  profile or category, closed its window, which webview only hides; the next page then made a new
  one, ~10 open files each, never freed. The window is now kept and reused for the next page.
  Also: the open-files limit is raised at startup (Linux/macOS), and if a session still gets near
  it, A-Z+T says so once and asks you to restart soon.
- **"Same vowels/consonants" pool codes drop " apart"**: `C1=C2=p`, `V1=V2=a`, as before pooling.
  Which pool a word joins is decided by its profile (CaCa's V1=V2 is pooled and stored in the pool
  field; Caa's is not, and stays in the CVV field). Codes stored as `… apart=x` are renamed once,
  on load; the log says how many words.
- A sorting page no longer offers the same word over and over after that word's profile changed
  in the same session (2026-12-16: "you", re-profiled CV → V on the syllable pages, came back on
  every final-vowel page, and each answer was stored where it was never read). A word whose
  profile is no longer the slice it was listed under is moved to its new profile's slice (or left
  out until the next load, if that slice isn't there yet); the log names each one.
- Letters are verified whole, from groups that are verified now (pooled: in every profile that
  has them). A verified letter with a member whose group is no longer verified (sent to be
  reverified, joined into, or its pool grew) is unverified, and comes up again once that group is
  verified; until then it isn't offered.
- Letter pages show each group's pool under its profile, as a code for now (`V1#C`, `V#`,
  `V1=V2`): the profile line is the shown word's own, which didn't say the group spans a pool.

Confirmed:
- **Dragging a sort group looks the same from any part of it.** Pressing the word or its picture
  outlines (dashed) and drags the whole group button, on single groups and on letters (pictures no
  longer drag as themselves). Both backends.
- A sort group under a dragged one gets the solid outline as one piece, not part by part.
- **The refresh (cycle) buttons start no drag**, including right after another drag. A drop on one
  still lands on its group.

# Version 1.15.68 (2026-12-03)

Confirmed by Kent (2026-12-16):
- **Pooled verification has its own field.** Every check that sorts a place in the word (first or
  last consonant or vowel, the first vowel of a consonant-initial word, inner places like the
  second vowel, and the "same vowels/consonants" checks whose slots are apart) is verified in one
  field per word, `<form> pool verification`, by place (`#C=k`, `C#=n`, `V2#C=e`,
  `V1=V2 apart=a`). A profile's own field keeps only what has no place: "same" checks whose slots
  touch (CVV's V1=V2) and tone codes. Everything that reads or writes verification still sees one
  list per profile, so sorting, verifying, status, letters and the form rebuild work as before.
- **The syllable-prep values are renamed** `#C` → `#_` and `C#` → `_#` (the value C/V says what;
  the name says where). Their old annotations, their codes in `<form> primitive verification`,
  status entries and a saved current check are renamed once, on load.

Awaiting verification:
- A code stands while the word still has that place: a profile change keeps it (CVC → CVCVC
  keeps first consonant, first vowel and final consonant), and a word whose final changes from
  consonant to vowel loses only its final-consonant code. "Not …" now clears only its profile's
  own codes; the edges its syllable-prep values still give stay verified.
- **Edge groups are stored by place** (`#C`, `C#`, `#V`, `V#`, `C1#V`, `V1#C`) instead of by the
  check that sorts them in the word's profile (`C2` of CVC). Reading and writing by check name
  works as before. On load, edge groups still under a check name move to their place, and edge
  groups at a place the word no longer has are cleared.
- **Words with no profile yet join the edge pools** by their profile class (`C1C`, from their
  syllable-prep values): they are sorted and verified at the first and last consonant/vowel with
  the words that have profiles. Their codes go in the pool field, never in the class's own
  `C1C lc verification` field (the syllable-profile sort's). They have no row on the status
  table.
- On load, the log says how many codes and groups moved or were dropped.
- (Found on the first run) A one-word group of a word with no profile was verified again on
  every lap ('ay'): the status clean-up dropped the word's class entry each time, verification
  and all. It keeps class entries now.
- "Not consonant final" (and the other "Not …" edges, one word or the whole group) now counts
  as verifying the word's new value: it no longer comes back to be heard again on the
  syllable-prep page. Words flipped before this still wait there, unverified.
- Two saves asked for at the same moment (one from sorting, one queued) no longer crash with
  "thread already started", and can no longer run two writes on the file at once: a save asked
  for while one is running waits its turn.

# Version 1.15.67 (2026-12-03)

Confirmed by Kent (2026-12-03):
- Pooled "same vowels/consonants" pages (V1=V2 …) no longer offer "Not …" (the button, or the
  right-click item on a word): there is no edge to name, and no useful "not a word with two
  vowels" to send a word to. The test suite passes.
- Joining two sort groups when only one of them already belongs to a letter: that one keeps its
  name, whichever way the groups were dragged and whatever the usual tiebreak says, so the
  alphabet is kept. A drag onto a group outside any letter removes the dropped-on group and grows
  the dragged one.
- Sorting groups of profiles: a word's only vowel, when it ends the word (CV, CCV …), now sorts
  with the other word-final vowels (V#), as CVC's last consonant sorts with the final consonants.
  It sorted with the first vowels of CVC, CVCV … (V1#C) until now. The first time V# is sorted,
  these words join it as newcomers: number-named groups are renamed apart, and their named groups
  are heard once more, pooled. A word moving between CV and CVC no longer keeps its vowel's
  verification (the vowel is in a different place). Letter items from these groups may be sent
  back to letter sorting if their letter now holds another V# group.

# Version 1.15.66 (2026-12-03)

Confirmed by Kent (2026-12-03):
- Sort page: the word being sorted shows its picture again when sorting groups of profiles. It
  showed one only if something had already loaded it, and pooled sorting skips the slice's picture
  preload; it now loads its own, as the group buttons do.

# Version 1.15.65 (2026-12-03)

Kent confirmed every 1.15.62 and 1.15.63 "Awaiting verification" entry (now listed as Confirmed there).

Confirmed by Kent (2026-12-03):
- Letters page: after dragging one letter onto another, the kept letter's row stays where it was,
  instead of moving to the end of the list.
- Sorting groups of profiles now pools the "same vowels/consonants" checks (V1=V2, C1=C2,
  V1=V2=V3 …) across every profile where the compared slots are separated by the other type
  (CVCV, VCV, CVCVC; CVC for C1=C2). Where two compared slots touch (CVV: a long vowel; CCV), the
  check stays unpooled, sorted one profile at a time. These checks still come after the single
  segments. As with any new pool, groups that were verified per profile are heard once more,
  pooled.
- Sorting groups of profiles, the letter pages offer a group only when it is verified across its
  whole pool. A group verified in one profile but not yet in another put its verified part on the
  letter pages, and "Reverify this group" on it did nothing, because the pool as a whole wasn't
  verified (V2 'o').
- Renaming a group no longer fails ("'StatusDict' object has no attribute '_task'") when no task
  has been set on the status yet. The pooled pair-rename added in 1.15.63 asked for the task
  unconditionally; three tests caught it (status rename, tone rename after a rebuild, tone
  transcription submit). The test suite passes.

# Version 1.15.64 (2026-12-01)

Confirmed by Kent (2026-12-01):

- **The letter step no longer stalls 12–17 s on every lap.** Checking each letter member for words
  repeated work the item refresh had just done, scanning the lexicon/pool per member; it now skips
  members the refresh already found. Pool lookups for letter items are cached and indexed too.
  Each lap logs "renew letter items: refresh …, prune …, kick …".

# Version 1.15.63 (2026-12-01)

Confirmed by Kent (2026-12-01):

- **Verified groups no longer come back after a join.** Pooled final-consonant sorting includes
  long words whose last consonant is C7 or C8; the status rebuild didn't accept checks past C6, so
  those words' verification was never read back from LIFT, and every group with such a word (here
  d, n, t) read unverified after each join. Any Cn/Vn is now a check.

Confirmed by Kent (2026-12-03):
- Webview: after naming letters, the update of group names and forms never ran — the wait showed
  "<generator object …>" and the flow cycled through blank pages. Its wait-and-work call took its
  two arguments in the opposite order from tkinter's and every caller's.
- Segmental sorting: the grammatical-category chooser offers "All grammatical categories" (it
  was only in an older dialog), the status line says so when chosen, and it is the default until a
  category is chosen. Tone keeps its categories and doesn't offer it. With All, the board reads
  "Progress for all" and its table combines every category: one row per profile (word counts
  summed), each cell's groups merged, verified only where every category holding a group has it
  verified.
- Messages window (webview): the list fills the window instead of a ~1/7-wide column in its
  middle, long item codes wrap instead of being cut off, and messages rewrap when the window is
  resized.
- Webview checkboxes show their setting: every box started empty whatever it held (the Digraphs
  and Trigraphs page showed every digraph off while all were on), and they now follow changes to
  it. A box's on/off values are honoured as in tkinter.
- Letters page: each letter's row is left-aligned beside its letter, not centred.
- Webview: dragging near the top or bottom edge of a scrolling list scrolls it, so a drop target
  below (or above) the visible part can be reached.
- A letter that becomes unverified (a group moved in or out) keeps its "different from" pairs
  with other letters, so they aren't all asked again; letters can still be joined later. Sort
  groups are unchanged (a group losing verification still loses its pairs).
- Letters page: drag one letter onto another to join them (the dropped-on letter keeps its name),
  to recover a join missed earlier. The kept letter becomes unverified, pairs naming the removed
  letter go, and the board redraws both rows. Conflicting groups refuse the join as before.
- Webview verify page: less jumping while the rest of the words load. Columns keep equal widths
  until the list is whole, then size to their words once (a longer word no longer pushes its
  neighbours sideways each batch); each picture's square is reserved before it loads, so rows no
  longer grow when pictures arrive. The reserved square applies to every square-fitted picture.
- Pooled naming: naming a letter no longer sends you back to distinguish its groups. A pooled
  "different" pair is stored in every profile of the pool, but a rename updated it only in the
  renamed group's own profile, so the pool read the renamed group as never compared. Renames now
  carry the pairs through the whole pool.
- Alphabet chart (webview): reordering letters by drag-and-drop no longer fails with
  "'Root' object has no attribute 'getvar'"; the drop reads its own variable.
- Webview: moving from one sort/verify/join page to the next no longer flashes the task window in
  between (closing a page revealed it, and the next page hid it again ~20 ms later).
- Pooled edge verify pages (initial/final consonant or vowel): right-click the title,
  instructions or OK → "All of these are vowel final" (or the like) marks the whole group at once,
  as the per-word item does for one word, and ends the page.
- With All, the profile chooser lists every category's profiles (counts summed), and choosing
  (or clicking) a profile that only another category has follows it there instead of being refused.
- Identical-spelling sets: a write no longer reaches the set's members in other grammatical
  categories unless sorting all categories together.
- Letter pages: a group's example comes from its own category (a Verb row showed a Noun word).
- Pooled: finishing a location no longer picks the same location as "next" (it did when one
  profile's own record still read unfinished), which restarted it every ~10 s.
- Long verify pages are measured to fit once, when complete, instead of every few seconds while
  they fill (webview; the page re-laid itself 30–40 times on a big list).

# Version 1.15.62 (2026-12-01)

Confirmed by Kent (2026-12-01):

- **Big verify pages show up after their first screenful** (24 words) instead of after the whole
  list; the rest load in batches of 25 while you work, and OK appears once every word is there (a
  line says so meanwhile). A 389-word CVC profile group took ~90s behind the wait. Known: the page
  flashes as each batch arrives.

Confirmed by Kent (2026-12-03):
- Pooled sorting, 'Not …' on a word: it was 'Not {page profile}' and removed the word from the
  PAGE's profile, so a word from another profile in the pool ('ewe') kept coming back. It now
  removes the word from its own profile, and names the EDGE the word really has ('consonant
  initial' on a page sorting the first consonant of vowel-initial words, 'consonant final' on a
  final-vowel page; 'Not CVC' when sorting one profile at a time).
- Sorting pooled, the sort and verify pages and the presort wait name the location they sort
  ('by final consonant', 'Other final consonant'), not the page profile's check ('First/only Consonant', 'Other C1' on a final-consonant
  page). When a pooled location is finished, the next is chosen word-initial first, then
  word-final, then the insides from the front. The edge value
  is flipped (back to unverified on the syllable-prep page) and the profile cleared.
- The status table redraws when you leave a sort page with work done; pooled sorting left new rows
  (other profiles' words) off it until the task was reopened.
- The letter step looped on a group it had no word to show for: the sort slices are now kept in
  step with the profile index status is built from, and such an item is skipped (with an ERROR
  line saying where its words are) instead of re-offered every ~37s.
- A profile joining an existing pool unverifies only its own words' copy of each shared group, not
  the whole pool's (forming a pool still has every shared group heard again).
- A word's segmental verification no longer survives a profile change, except where it stays in
  the same location pool: 'Not …' clears it, and on load the old profile's codes are dropped after
  carrying what applies. A word that returns to a profile is heard again.
- A newly named letter (e.g. 'æʷ') is readable at once, not only after a restart: updating forms
  in the same session dropped what it couldn't read ('cowrea' → 'cærea', losing 'ʷ'). And the
  form update never drops a character it can't classify any more; it leaves the form unchanged
  and logs "DIAG-formconform UNKNOWN".
- Reverify group (menu) while a join or verify page is open no longer lets the old page carry on
  into the new one (its next pair's buttons landed down the side of the new page).
- Big verify/sort row pictures that are very wide (e.g. 'lance') are scaled by width, so the row's
  text no longer wraps one letter per line.
- Leaving a sort page redraws the status table only when pooled work gave a profile its first row
  (a full redraw took 30+ s).
- Letters holding only one group are marked verified all at once, instead of one per ~7s restart
  with a blank page between (22 letters took ~2.5 minutes).

# Version 1.15.61 (2026-11-30)

Confirmed by Kent (2026-11-30):

- **"Resort this word" works again.** It crashed twice in a row: first on an
  empty check/profile, then with "setitemgroup() got multiple values for
  argument 'group'" (the group was passed both by position and by keyword).

Awaiting verification:
- "Reverify group" from a letter page moves the selection to that group's profile and check; the
  main window's prose and progress board now show the move (they kept the old cell, so Sort!
  seemed to ignore it). And the highlighted cell, and the rest of its pool, can be clicked again:
  their click had been switched off, so choosing the cell the board showed as current did nothing.
- Joining two letters (drag on the letter page) failed with "not enough values to unpack": the
  conflict check walked the characters of the letter's NAME instead of its members.
- Letter (macrosort) pages, pooled: the profile shown beside a word is now that word's own profile
  (it named another pool member's: flowɪr under CCVCCCVC). A letter's right cycle button steps
  through its POOLS, one per pool group, not through each profile of one pool. The letter VERIFY
  page likewise lists each pool group once ('ɪr' showed 'curse' eight times).
- "Nothing but Quit" after the join page: removing a pooled group from a letter (same-slice
  conflict) no longer fails on the unit's second item; errors in background (after()) threads now
  go to the log instead of the terminal only.

- **Sorting pooled: the next word comes up faster.** After each click, every
  group button's count was recomputed by scanning the whole lexicon once per
  pool member, twice per group, which left about 3 s with nothing in the log
  before the next word. Counts now read only each member's own slice, once.
  (Kent: "better".)
- **Sorting pooled: the page after a join or verify loads faster.** The status
  rebuild rebuilt the whole pool once for every check of the profile (6 s,
  silent); it now rebuilds the profile's own checks, then walks the current
  pool once. The log now gives the rebuild's time.
- **Sorting pooled: presorting happens once, not on every "Sort!".** The
  status cleanup deleted profiles with no groups yet, and with them the record
  that they had been presorted (and pooled); a pool almost always has such
  members. They are now kept. Losing them also re-ran the once-only pool
  reconcile (unverifying shared groups) and re-presorted hand-sorted words
  (malaria, tarantula back into 'a'). Presorting a pool now never touches a
  word that already has a group.
- **Sorting pooled: the join page moves on after "different".** Two groups
  that no profile in the pool has both of (e.g. '1' and 'ʲu') could never count
  as told apart, so the same pair came back after every answer.
- **Drag to sort.** On the sort page, the word being sorted can be dragged
  onto a group to put it there, as clicking the group does; on the macrosort
  page, likewise the group being sorted onto a letter. Clicking still works.

# Version 1.15.60 (2026-11-24)

Confirmed by Kent (2026-11-24):

- **A clause's careful take is the source for its ASR and word cuts.** Once a
  clause has a careful-speech take, Parse/ASR transcribe the take, words are
  cut and timed in it, and the text-word lexicon plays words from it.
  Recording a take drops the clause's old candidates.
- **Clauses can be joined.** "Join with next" after the split buttons on the
  clause page; on the split screen each piece has "Split in two" and "Join
  with next".
- **A whole-text page**, opened from the text's title on the texts board:
  every clause a line (▶, times, careful take), 2|3|4|5 to split a line at
  once, "Join with next" per line; the page scrolls and draws only the lines
  in view. Careful takes use record → ‣ play + × delete.
- **Splits and joins show a wait message** saying what is being done.

# Version 1.15.59 (2026-11-19)

Confirmed by Kent (2026-11-19):

- **Select ASR Settings saves its checkboxes as they change.** The window
  has no OK button, so a toggle followed by closing was lost. Models still
  load on "Reload Model", or by themselves when a bulk ASR run starts.
- **The list under "Language:" no longer pushes the window off the
  screen.** It is empty when the input is already a language code (for
  'en' it listed hundreds of name matches), otherwise at most 8 plus
  "…and N more".

AWAITING VERIFICATION:

- Text clause splitting (`texts.segment`, recordings opened from now on):
  a pause is 0.2 s or more (was 0.25); a sounding stretch shorter than
  0.3 s joins its neighbour across the shorter pause instead of being
  dropped (it was in no phrase at all).
- The ▶ word button plays the word's span with no padding (was 0.1 s each
  side), for now.
- Tests: after a localization failure, that test's other languages still
  run (`conftest.py`); padding test takes its pad explicitly; new
  `test_segment.py`. fr_FR and zh_CN drafts for 5 new strings.

# Version 1.15.58 (2026-11-13)

Confirmed by Kent (2026-11-13):

- **Syllable profile status no longer depends on part of speech.** The
  board and the 'done' rebuild kept it under the wordlist-wide slot
  (`SYLLABLE_PREP_PS`), while every lookup that defaulted to the current
  ps read and wrote under that ps (Noun). `StatusDict.status_ps` now keys
  all σ status on the shared slot; segmental and tone still key on ps.
- **Advanced → Reverify group (select) / (current group)** work on
  syllable profile sorts: (select) no longer asks for a check (the check
  is the form), and asks for a group of the current profile class.
- **The status panel's group dropdown lists the sorted groups** of the
  current profile class (it showed only "All groups").
- **Clicking a profile class on the board updates the status panel**
  ("Looking at … words" and the group field had kept the old class).

AWAITING VERIFICATION:

- Messages on syllable sorts no longer name a part of speech ("not done
  with … words", "don't have … lexemes grouped").
- A verify page closes only when no word is left on it, and a page that
  ends without OK isn't recorded as verified (`drop_row`,
  `_verify_ended_by`). A "verify page ending:" log line names whatever
  else closes it.
- Renaming a syllable profile group no longer un-verifies every syllable
  profile group (`updatebygroupsense` rebuilds 'done' from LIFT).
- WebKit "Unsupported result type" after batched JS (`0;` completion).

# Version 1.15.57 (2026-11-12)

Patch bump at Kent's direction. Test run 2026-11-12 11:42: 1255 passed,
22 skipped, 4 failed. Three of the failures were test stand-ins for
webview's `_js` that lacked the new `fire=` argument; those are updated
but not yet re-run. The fourth was a stale translation draft (below).

Confirmed by Kent (2026-11-12):

- **The "Same word" window closes as soon as a split leaves one member**
  in this slice. It used to wait for the page to redraw, 7-13 s on
  webview.
- **A split no longer takes ~12 s on a big verify page (webview).**
  Moving the later rows down one went one browser round trip per row
  (~26 ms each, 346 rows). They now go in one batch, through the new
  `ui.batched()`: 0.17 s for 344 rows. On tkinter, only rows near the
  screen move at once; the rest move when scrolled to (AWAITING
  VERIFICATION). Each added row logs its timings.

AWAITING VERIFICATION:

- **A split-off word goes right after its group,** not at the bottom of
  the verify page.
- **The verify page no longer jumps left and right** as long rows scroll
  in and out (tkinter).
- **The sort page no longer drops to zero height** between one
  presented word and the next.
- **The presented word's right-click menu appears under webview on GTK.**
- **"An empty page was skipped" is logged only,** no longer shown in
  Messages.
- **French and Mandarin drafts for the Texts strings** (74 each, fuzzy,
  for a speaker to check), in `translations/drafts/*_texts.po`.
- **`merge_drafts.py` retires drafts once merged:** a draft keeps only
  entries that still need a person, and is deleted when none are left.
  Old drafts were re-checked against each new `azt.pot`, so a string
  removed from the code failed a draft merged long before. A drafted
  string no longer in `azt.pot` is now merged anyway, with a note, since
  it may be used again; it was skipped before. Nothing removes catalogue
  entries. It does not extract: a cycle is extract, then draft, then
  merge.

# Version 1.15.56 (2026-11-06)

Patch bump at Kent's direction. **Everything below is AWAITING
VERIFICATION in the app.** Test run 2026-11-06 21:00: 1215 passed, 26
skipped, 1 failed. The failure is the translation template missing this
release's new strings; extraction is deferred. That run came before the
"Same word" Play all, the 0.1 s word padding and the right-click fixes.
Their tests (in `test_play_spans.py` and `test_webview_context_menus.py`)
have not been run yet.

Texts:

- **A Texts board replaces the clause page's whole-text buttons.** It
  lists one row per recording in `<project>/texts/`, with columns Length
  | Clauses | ASR | Parsed (words) | Transcribed by you.
  - Each row has "Parse" and "ASR only". Parse runs MMS, for each
    language in Transcription settings, on any clause that lacks it,
    then finds the words and updates the word lexicon. ASR only runs
    every model in settings, wherever it hasn't run yet.
  - "Process all" at the top parses every text in turn. Progress windows
    close themselves on success. Cancel stops the whole run; a failure
    skips to the next text, and a note says what happened.
  - The "Transcribed by you" cell opens the text clause by clause.
  - The table scrolls once it doesn't fit the page.
  - ASR has a tooltip ("Automatically transcribed by AI models").
- **One word lexicon for all texts:**
  `texts/<project>_text_words.lift`, reached by "Sort words from these
  texts" at the foot of the board.
  - The old per-text lexicons are taken into it on first build.
  - Its audio lives in `texts/`; careful-speech takes go to
    `texts/audio/`.
- **Text recordings live in `<project>/texts/`.** A recording that has
  moved is still found (by content), and its words' spans follow it,
  keeping their times.
- **"Find words" no longer fails on long clauses** ("Python integer 202
  out of bounds for int8", NumPy 2) — a fix in `azt_asr/wordbreaks.py`.

Playing words:

- **The play buttons are now ▶ (word) and [▶] (word in its phrase).**
  The row Play all is playing is marked ♪, and its border thickens.
- **[▶] plays the word with at most 1 s of its phrase on each side,** not
  the whole phrase (some were 15 s+).
- **▶ plays a word's span with 0.1 s more on each side,** clipped to its
  phrase, so it doesn't sound cut off.
- **Sort page: each group button gets ▶ / [▶] for its example word,**
  plus a "Play all" beside the instructions that works as the verify
  page's does. It stops when the next word comes up or you leave the
  page.
- **The "Same word" window (×N, to split one off) has its own "Play
  all".**

Right-click (webview):

- **Per-widget right-click menus open again,** for example the sort
  page's "Not {profile}" on the word being sorted. The webview event and
  menu lacked `x_root` and `winfo_exists`.
- **A widget's own right-click no longer also posts the page's menu over
  it.** This affected the play buttons' "open in Praat", among others.

Agenda: segmental sorting across comparable profiles (C1 over
CV/CVC/CVCV…) added as a planned item, with research and the merge
decision recorded.

# Version 1.15.55 (2026-10-19)

Patch bump at Kent's direction. **What is verified and what is not:** in
the app, the items marked VERIFIED below; the test suite covers the rest
(clean apart from the French/Mandarin coverage tests, which wait on the
latest drafts being merged). Everything not marked VERIFIED is AWAITING
VERIFICATION in the app.

Reports:

- **"Alphabet Report by Tone group" reports by tone group.** Every
  variant silently produced the plain alphabet report: the report setup
  switched the by-group setting off after the report type had switched it
  on. Behind that, the group list:
  - read the current slice's analysis, not the slice being reported;
  - didn't ask whether that analysis was current. Now it redoes a stale
    one, in the foreground only; a background report hands it back to
    the foreground rather than write the LIFT file from a second process;
  - leaves out groups under the minimum size on every path, not just one.
- **Multi-check alphabet reports run** (with or without tone groups).
  The report type declared its "scope of checks" flag under a different
  name from the one the page reads, so the scope choice never showed and
  the report died on "no attribute 'cvtstodo'". The V / C / CV buttons'
  own choice was also ignored; it is used now. The scope field, which
  had never run, then crashed the page reading a choice nobody had made
  yet; it falls back to the task's choice, then vowels. A report window
  no longer logs an error for drawing its button before the report is
  ready.
- **VERIFIED 2026-10-15** (Kent: "the report compiled fine this time,
  and tests are OK", for "Alphabet Report by Tone group (checks)"): the
  two items above.
- **Checking whether the tone analysis is current asks about the right
  frames.** It used the current category's checks on the current tier, so
  a report on another category, or an alphabet report, found no analysis
  and re-analysed every time. Test: `tests/test_report_by_uf_group.py`.
- **Report PDFs: the XLingPaper → TeX → PDF path is repaired** (still
  developer-only, as before: it runs only with dev settings). What stopped
  it:
  - The XLingPaper stylesheet and transform folders were looked for in
    `utilities/`, where they never were, so every report was written
    unstyled and the PDF step quit at once. This also means **reports are
    now written with the XLingPaper stylesheet attached**, as designed.
  - 60 calls to a Saxon-only function remained in the transforms; lxml
    stops on them. They now use the EXSLT equivalent, as the rest do.
  - TeX's special characters were escaped across the whole document,
    markup included, and the tags could not be restored (the next step
    failed to parse). Now only the text is converted, in one pass.
  - Ids with characters like ŋ or tone letters are converted for TeX,
    together with everything that refers to them.
  - The report is read with the shipped XLingPaper DTD, for its default
    attribute values.
  - Contents and index page numbers come in two rounds, as in XLingPaper:
    transform, xelatex (which writes the page numbers), transform again,
    xelatex again. The transform's scratch files start empty, since a
    missing one stopped it.
  - Each step logs whether it worked and stops the chain if not; xelatex's
    log is kept when it fails, and a missing xelatex is said plainly.
  - A table row ending in an empty cell stopped xelatex ("Extra alignment
    tab"): XLingPaper's column alignment took over the row-ending `\\`.
    Fixed in the transform (`\arraybackslash`), awaiting a run. That
    report's summary table was also captioned with the previous table's
    check ("V1xV2"); it now names the checks it holds.
  - **VERIFIED** for the tone report (log 2026-10-19 08:46, "PDF
    written"); the alphabet report by tone group awaits a run with the
    table fix.
  Test: `tests/test_xlp_pdf_pipeline.py` (runs the transforms to a .tex
  file; xelatex is not run there).
- **Every finished PDF** (reports, alphabet chart, booklet) opens in the
  system's PDF viewer, through one helper, and only if the file was
  actually written.

Translation:

- **Every status-page line is one translatable sentence again** (Kent,
  2026-10-19). Making the values clickable in place had split each line
  into fragments ("Using", "Meanings in", "and", "words ({count})") that a
  translator saw out of context and could not reorder, while the old whole
  sentences sat translated in the catalog, unused. Each line is now one
  template with a slot per clickable value ("Meanings in {lang} and
  {lang2}", "Looking at {profile} {ps} words ({count})"); the program cuts
  it in whatever order the translation puts the values, and punctuation
  touching a value (a comma, the quotes round a field name) stays tight
  against it. Where the old sentence still fits it is reused, so its
  existing translations come back. The nine methods that built the old
  sentences, with no callers left, are removed.
- **Task titles, check-type names ("Vowels" …) and the per-task "Working
  on …" line reach the translation template and are translated.** They
  were defined as plain text and translated later from a variable, or not
  at all, which `extract.py` can't see. They are now marked with `N_()`
  (and `extract.py` collects `N_` and "Translators:" comments). A dialog
  question built with an f-string inside `_()`, which could never match a
  translation, is fixed. Test: `tests/test_prose_sentences.py`.
- **Group and letter pickers ask why, in a whole sentence.** They used to
  drop an untranslated English word into "What {type} do you want to
  {purpose}?" ("…want to to work with?", "…want join?"). Now each reason
  has its own question and title: verify, join, name (transcribing tone
  groups), compare (the other letter, when naming letters); the status
  line's chooser keeps a general "Which {type} do you want to work with?".
- **"Vowels (only)" is one translatable string** (`"{kinds} (only)"`),
  and the check-scope line now shows exactly the words of the option
  chosen (it was named by a different function, without "(only)", and in
  whatever order the choice was stored).
- **French and Mandarin drafts** for every untranslated string (about
  650 and 1,280), merged marked fuzzy for a speaker to check
  (`translations/merge_drafts.py`, which never overwrites a translation;
  `translations/compile.py`'s `USE_FUZZY` decides whether users see them).
  The coverage test (`tests/test_translation_coverage.py`) follows
  `USE_FUZZY`, and catches a message defined twice.
- Two strings had a stray narrow no-break space in the source; fixed, and
  their translations kept.
- **The new-group button on the letters page is one string, "Other
  letter"**, not "Other" + a translated "Letter".
- **Transcribe Tone: "Next" and "Done" beside the name** replace the row
  "Use this name and go to: main screen / next group / next tone frame /
  next syllable profile / comparison group". Next goes to the next group in
  the frame (numbered ones first), then the next frame, then the next
  syllable profile, skipping only groups named since the task opened; when
  all are done it returns to the main screen. Both refuse a blank or taken
  name. Awaiting verification.
  Next and Done are large, right of the Other Groups list.
- **Transcribe Tone: "Compare with another group" works again.** It asked
  the letter picker, which has nothing for tone, so nothing opened; then
  the tone picker opened empty ("x not in list"); then the comparison
  showed "group … isn't in glyphs!", built as a letter group. Awaiting
  verification.
- **Status page, tone: the frame and the framed group are choosers on the
  line**, like every other check's, instead of labels that each opened a
  window. The line reads "Checking Tones, working on ‘Isolation’ tone frame
  (framed group: ‘[˥˥ ˨]’)"; the no-group choice reads "no framed group" in
  both the line and its list. A frame whose name has an "x" in it (e.g.
  "Exists") is no longer taken for a correspondence check there. With no
  frames defined, the old label (which leads to defining one) stays.
  Awaiting verification.
- **Right-click works on run windows** — the recording pages included —
  with the same menu as the task's window (Sound Settings; Transcription
  settings on Record). Only the task window had one, and the run window
  covers it. The "Sound Settings" entry is now translated. Sound Settings
  opened from a run window hides that window and returns to it, not to the
  task window behind it. Awaiting verification.
- **No more "something is removing the quiet parts" on healthy takes.**
  The gate detector counted the stream's own lead-in and tail — about one
  buffer of exact zeros, 21–27 ms at 44.1 kHz, over its 20 ms line — so
  most takes drew an "About the recording just made" notice. It now
  measures only silence with sound on both sides, which is what a gate
  makes. Awaiting verification.
- **Record Tone waits on each word for "Done/Next".** It showed each
  word's page and moved straight on, so it ran through every word in
  seconds and landed on "All done!" with nothing recorded. Awaiting
  verification.
- **A settings refresh no longer clears the tone group.** `makegroupok`
  asked for the slice's groups with no list type, which tone answers with
  None, so every refresh dropped the group (status line: "(no framed
  group)"). Awaiting verification.
- **webview: a button's text breaks at newlines**, as tkinter's does (the
  progress table stacked its groups one per line). Awaiting verification.
- **Glosses on new tone examples no longer read "‘gloss’(translation)"**: a
  new translation node took its tag as its type (`Translation.ftype`).
  Awaiting verification.
- **The unused "Change" menu is removed** (`Menus.change`, `languages`,
  `parameterslice`). Nothing built it, and every choice it offered is on
  the status page's lines.

Other:

- **Record Tone opens its pages.** It read the number of examples per group
  from the task instead of the settings, and stopped with "'RecordCitationT'
  object has no attribute 'examplespergrouptorecord'". Unset, it is 5.
- **Gloss languages keep the order the user sets.** After any change the
  two were put in an arbitrary order, so the user couldn't choose which
  comes first; and choosing the second language as the first dropped the
  old first one ("second only"). Choosing either language for the other
  slot now swaps them, and both menus mark that choice "(switch)"; the
  second-language menu now offers the first language for that. The menus
  also list languages in the same order every time. Test:
  `tests/test_glosslangs_order.py`.

# Version 1.15.54 (2026-10-14)

Patch bump when Kent confirmed the report fixes ("the report ran OK").
**What is verified and what is not:** in the app, only the three report
items marked VERIFIED below. Everything else in this section is AWAITING
VERIFICATION in the app; the test suite covers it.

Three faults found by the new drafter tests (`tests/test_tone_frame_drafter.py`):

- **A duplicate frame name is refused, and only a duplicate.** The check
  looked for the name among the parts of speech, so a second "Isolation"
  for Noun silently replaced the first, while a Noun frame named "Verb"
  was refused. It now checks that part of speech's frames. And the
  drafter, which carried on after a refusal as if the frame were saved
  (selected it, saved, closed), now says the name is taken and stays open.
- **A frame name containing "before" and "after" no longer crashes the
  drafter.** It told languages from other entries by searching for those
  words, so the name counted as a language.
- **Changing "Field to frame" moves the analysis-language row with it.**
  The row is keyed by the field (`xyz_lc` → `xyz_Plural`); the new row was
  added and the old one kept, so a plural frame was saved with a stale
  citation entry. What was typed now moves to the new key.

Tone sorting, transcription and UF analysis (found by
`tests/test_tone_sorting_real_lift.py` and the `test_tone_uf_*` tests; the
suite run of 2026-10-13 15:32 confirmed all eleven; suite clean with the
fixes at 16:00, 1095 passed; in the app, AWAITING VERIFICATION):

- **Transcribe Tone's OK writes the new group name to LIFT.** It renamed
  the group in the status file only; the words kept the old name.
- **Renaming a group keeps it verified if it was, and only then.** A
  verified group came out unverified, and an unverified one came out
  verified.
- **A tone rename after a status rebuild no longer crashes.** The rebuild
  stored the groups as a set, which a rename can't add to.
- **Re-sorting a word refreshes its frame translation** from the current
  gloss. It never did. Reviving that step exposed a second fault hidden
  inside it: the frame was passed where the form name belongs. The run
  of 15:58 crashed every re-sort on that; it is fixed too.
- **Verifying a group with no words touches no words.** It wrote the
  group's code on every word in the slice. The same fault reached letter
  renames for a letter with no members.
- **Tone verification codes go under the frame's own field** (Kent, D1:
  "use T.location.ftype as a key there"), e.g. a plural frame's codes go
  in `<profile> Plural verification`. The profile in that name is still
  the slice's, under the global form, until form switching returns.
- **UF drafts go in the machine tone form; joins and renames in the human
  one** (Kent, D3). A word's UF group is its join/rename if it has one,
  else its draft. Re-analysis clears joins (D5).
- **UF analysis:** a word sorted in no frame gets no UF group (all such
  words shared one empty group); reading UFs back reports only the
  category's frames; the analysis and join times are stamped on the slice
  analysed, not the current one; the analysis asks for tone frames
  whatever tier is current; a blank UF name is refused.

Also AWAITING VERIFICATION:

- **VERIFIED 2026-10-14** (Kent: "the report ran OK"; log 07:57: one
  background tone report, finished, no retry): the three items below, for
  the single-slice tone report under webview.
- **Background reports start under webview.** The report button's choice
  was passed into the report wrapper in place of the report itself:
  "'str' object is not callable". Test:
  `tests/test_background_report_command.py`.
- **A quick background report no longer runs twice.** A report that
  finished within 0.2 seconds counted as failed, and ran again in the
  foreground. Now only a report that exits with an error is retried. A
  background tone report that finds the analysis out of date now exits
  with an error, so it is still retried in the foreground.
- **A finished tone report no longer crashes at its last line.** It
  logged its run time through a helper that existed nowhere ("name
  'logfinished' is not defined"); the timed status refresh had the same
  call. Test: `tests/test_no_undefined_globals.py`, which checks the report,
  analysis, sorting and settings modules for any global a function reads
  that the module doesn't have. Its first run found eight more, now fixed:
  - **"Alphabet report by tone group"** read an undefined `analysis` (it
    now uses the report's own analysis, for the slice reported).
  - **Moving to the next category** (`nextps`) used a misspelled list.
  - **Second-form segments** with no category called a method without
    `self`.
  - **The tone "any word unsorted?" check** read an undefined frame, and
    asked the inverted question.
  - **Verify-selected outside the alphabet chart** raised a string; it now
    says plainly that it isn't built.
  - **The OpenClipart image search** (switched off) used two undefined
    names.
  - **Word collection with recordings** built a missing word form from a
    module the task file never imported, and put a new citation form in
    the lexeme's place.
  - Dead or script-only code with undefined names is listed in the test,
    each with its reason, rather than deleted.
- **Multi-check and multi-slice background reports start.** They had the
  same button-choice fault as above, and the multi-slice tone ones were
  wrapped for the background twice, so the report process failed at once.
- **Quitting under webview no longer closes the main window twice.** The
  second close printed `KeyError: 'master'` from pywebview at exit.
- **Two word-element tests check for a missing word, not an empty one**
  (the tone frame drafter's next word, and the profile sets), ahead of
  Python's change to element truth values.

# Version 1.15.53 (2026-10-13)

*Verified by Kent, 2026-10-13: "the switching is happening cleanly now."*

**The test version defaults to the webview screens.** Help → Try test
version now stores `program['webview_test']` (on) as this machine's
default in its preproject settings, and Revert to main stores
`program['webview_main']` (off); the next start reads it (Kent,
2026-10-13). A `--tkinter` or `--webview` switch still wins. Machines
already on the test version get the default the next time they switch.
The first build read the stored key through the `settings` package, whose
import runs `frontend/__init__` and so re-entered the backend decision
while it was being made: the key was written and never honoured. It is now
read straight from the preproject file. Tests:
`tests/test_ui_backend_request.py`.

# Unreleased — pre-workshop audit fixes, built 2026-10-12, AWAITING VERIFICATION

*Test suite clean (Kent, 2026-10-13 13:01: 971 passed, 6 skipped), covering
everything in this section; not yet confirmed in the app or on a user's
install.*

**Installed copies no longer run with developer settings.** Dev settings
were chosen by azt's parent folder being called `AZT` — and the Windows
installer puts azt at `%LOCALAPPDATA%\Programs\AZT\azt`. So every
installed copy ran as the developer's: Update pushed to a USB instead of
pulling (and could only ever ask for one), the project's data repository
got no commits, error screens were off, and a vowel sort opened at start.
Dev settings now need `--dev`, or the development checkout on the
development machine; `--user` still overrides. Copies already installed
get this only by updating, which their in-app Update can't do: re-run the
installer, or update by hand.

**The tone-frame form switching of 1.15.52 is withheld until verified.**
Unverified, it rebuilt the session's slices from a form nobody had
profiled and left them that way for the next task, hid other forms' frames
from reports and the UF analysis, and read the frame's stored field NAME
("Plural") as a form code. Which frames are offered and sorted is back to
1.15.51. What stays: a frame's examples are written with the frame's own
form, the field name now mapped to its code, and a word without that form
still gets its group instead of the write being lost.

**A project opens again when some words have no image folder.** Loading
the database crashed with "'Sense' object has no attribute 'cawln'"
(a user's screen, 2026-10-14): the sense attribute was renamed
`word_list_n`, and `slicebyerror` — which runs on every load and reports
words whose image folder can't be found — still read the old name. It
fires whenever any word lacks an image folder, which is exactly what a
failed or partial image-set download leaves. The same stale name in the
lc-to-gloss copy utility is fixed too. The notice for any such failure
no longer says "(non-XML) problem loading your database", which read as a
fault in the user's file: it now says the file was read as valid XML but
A−Z+T failed while reading its contents, shows the error, and asks for the
log.

**A tone frame on a plural or imperative field works, and uses exactly
that field.** Defining or using such a frame crashed: the frame stores the
field's NAME ("Plural"), and form lookups knew only codes ("pl"). Lookups
now find the code, or else exactly the entry field of that name — never
"whatever is the plural now", since a language can have two plural fields
and a frame built on one must not pick up the other (Kent, 2026-10-13).
The frame's analysis-language text, keyed by that field's name, matches
as before. (A first version of the 2026-10-12 work mapped the name to a
code; withdrawn for the same reason.) Tests:
`tests/test_second_form_by_name_or_code.py`.

**Renaming a second-form field offers to carry its tone frames along.** A
frame names its field (Kent: "the frame needs to refer to the field name,
not 'pl'"), and on a rename "that field name needs to be updated". But a
rename and a switch to a second, deliberately different field are the
same gesture in settings, so nothing moves on its own (Kent: "we can't
just rename here. we can offer the user to ask for that, but don't just do
it without the user's request"). When the old field holds no data any
more, a notice lists the frames built on it and offers "Move them to
‘<new>’", which moves each frame's field and its analysis-language text.
When the old field still holds data, there are two fields: the frames
stay, and the rename note names them. If the count can't be made, nothing
is offered.

**Quitting under webview ends the program.** Every window's close box
cancels the native close and hides the window instead (right for one
window); so quitting — or the old copy leaving after a restart — hid
everything and left the process running behind it, its flows still
showing windows and saving (Kent's logs, 2026-10-13). While the program
is quitting, closes now go through, a program quit ends the main loop
rather than only closing the root window, and if the toolkit still won't
let go the process leaves after ten seconds (writes are atomic, so that
can cut a save short but not corrupt a file).

**Updating the program never merges.** A user's Help → Update was a git
pull — a merge — and on any branch but main it first merged main into the
current branch, moved to main and deleted the old branch. That machinery
is for user DATA (keeping both people's work while a collaboration merge
is sorted out, the work_from_x branches) and it stays exactly as it was
for the data repository. For the program it merged main into a deliberate
testing copy, tried to move the user off it, and failed on shallow
clones with "refusing to merge unrelated histories". Update now makes the
current branch match its published version (local program edits are
overwritten, as Try/Revert already did; Kent: "that's fine, for users"),
and offline uses a USB copy only if it is newer than what is installed.
Try test version and Revert to main no longer start a second, threaded
Update while the restart is already under way.

**A renamed project folder can be reconnected to collaboration.** The
attach check compared the opened file's path with the one the
collaboration server has registered and called any difference "a
different copy", even when the registered folder no longer existed (Kent,
2026-10-13: wmg-new renamed to wmg-nopush). Now, when the registered
folder is gone, the notice says the project seems to have moved and
offers "Use this folder for collaboration"; that button and Advanced →
Reconnect re-register the project at the new folder. Asked, never silent:
an unplugged drive also makes the old folder vanish. And for a real
second copy, Reconnect no longer re-probes the server and restarts into
the same refusal — it says what would change the answer.
Tests: `tests/test_collab_moved_project.py`. The button itself did
nothing under webview at first: every notice's extra action button
(this one, "Try the server again now", "Restart Now", "Try Again", "USB
inserted", …) was wired to a bare '<ButtonRelease>' event that webview
never delivers. It is now an ordinary button command, as OK always was.

**After a restart, the old copy really leaves (webview).** Once the new
copy confirmed it was up, the old one asked its windows to close and
waited for its main loop to return — but under webview windows are hidden,
not destroyed, and the loop never returned, so the old copy stayed alive
with its "Restarting A−Z+T…" page on screen (Kent's log, 2026-10-13
12:12). It now forces its own exit if it is still there five seconds
after the hand-over; the new copy owns the project by then and the old
one has already saved.

**Setting digraphs no longer leaves two copies of A−Z+T running (webview).**
Clicking OK on the digraph/trigraph question closed the window before
recording the choice; under webview that released the waiting code at
once, which took the default "exit with no changes" path, found the
unsaved changes, decided the user had exited, and quit — while OK went on
to save and restart. The old copy then kept running behind its hidden
windows, re-showed its vowel sort, and saved status after the new copy
had started (Kent's log, 2026-10-13: two "Trier Voyelles" windows, the
start-up questions asked twice). The choice is now recorded before the
window closes, and the waiting code honours it.

**Words with no written form no longer re-trigger "Set up syllable
profiles?".** Audio-only words kept a machine profile from older data, so
the sort page counted them as words Trust could profile; Trust then had
no written form to annotate ("has no wmg form; can't apply"), they stayed
unprofiled, and the offer came back at every start (Kent, 2026-10-13: "if
they aren't eligible for machine profiling, they shouldn't trigger that
gate"). Trust and the offer now share one eligibility rule, which
requires a written form — and is Trust's own test: a word whose machine
profile, constrained to its confirmed syllable details, comes out empty or
invalid is one Trust skips, and the offer no longer counts it either (the
same 13 words were offered again after Trust). The offer now logs which
words it is counting. The same rule now keeps the start-up seeding of
#C/C#/syls and the Trust/back-fill writers off such words, which is what
logged "has no wmg form; can't apply …" twice per audio-only word at every
start. Tests: `tests/test_affirmable_needs_a_form.py`.

**Package installs wait longer on a slow connection.** pip's 15-second
read timeout failed a user's whole requirements sync on a field link
(2026-10-13), sending every package through the slow one-by-one backstop,
and again at each start. The app's pip calls now allow 120 seconds and 10
retries.

**The console now tells the person waiting what is happening.** On a slow
first start the console showed only pip's output and developer log lines,
so a user could not tell working from stuck (Kent, 2026-10-13: "But is it
working at all? we should report something to the user"). Framed plain
messages now say: installing the software it needs, which can take an
hour, leave the window open; not everything installed in one go, trying
piece by piece, still working; done; downloading a companion folder (with
its size note); a download took too long, starting without it and trying
again next time.

**Smaller fixes from the same audit:** the σ status migration is applied
where the live status is built, so it is no longer undone at every boot;
Update no longer crashes when a USB copy of the source is found; a pull
git refused is no longer reported as an update; with no git installed,
Update and sister-repo setup report it instead of "cannot unpack
non-iterable bool object"; choosing a tier a transcribe task has no page
for is refused instead of breaking the page, and "go back" can no longer
build a task from nothing; a letter losing verification drops its
"distinct from" pairs on its own tier; an ad hoc group naming a deleted
word no longer stops the program at start. Tests:
`tests/test_preworkshop_audit.py`, `tests/test_tone_location_ftype.py`.

# Version 1.15.52 (2026-10-12)

Patch bump at Kent's direction when "ftype as a setting" closed. **What is
verified and what is not:** the test suite is clean for everything below;
in the app, the frame-name suffix is confirmed (Kent: "Isolation-Verb
works", log: "proposing 'Isolation-Verb'"), and the rename note fired with
the right count (log: "20 entries have data in 'Plural'") though the
Messages window then vanished. Awaiting verification in the app: the
Messages-window fix, the dropdown fix, the drafter's full page under
webview, and the tone sort start with no frames on the current form. The
three tone-frame form entries wait on a plural-rich database
(agenda: "Verify tone frames on another form").

**Renaming a second-form field says what it leaves behind.** Changing the
plural or imperative field to another name orphans the old field's data,
by design: nothing is moved or deleted, the app just stops reading it as
that category's second forms. Now, if the old field holds forms, the
Messages window says so, with the count of entries, and that converting
them to the new field is the user's to do (Kent, 2026-10-12: *"we should
probably post a note that they should convert that data manually, if they
want to use it under the new field name"*). Counted from fields already
loaded, so it reads nothing new and creates no field. Tests:
`tests/test_second_form_rename_notice.py`.

**A tone frame reads and writes its own form.** Every frame is built on
one form (citation, plural, …), and all of a category's frames are offered
whatever form is being worked on. But two places used the global form
instead of the frame's: re-sorting a word whose example already existed
rewrote the example with the global form (so a plural frame, sorted while
working on citation forms, got citation forms in its examples), and the
sort and verify pages handed the global form to a formatter that refuses a
frame built on another form, so the word showed no text. Both now use the
frame's form, as new examples already did (Kent, 2026-10-12: *"make
everything write the location.ftype"*). Tests:
`tests/test_tone_location_ftype.py`.

**A tone frame's words are sliced and verified under the frame's form.**
The frame menu offers every frame of the category; choosing one built on
another form switches to that form, rebuilds the slices from that form's
profiles (keeping the category), and settles the check, group and page.
So a plural frame's words are grouped by their plural profile, and its
verification codes go into the plural verification field. The sort
itself works one form's frames at a time: the engine's frame list is only
the frames on the current form. The status rebuilt from LIFT files each
frame only under its own form's profiles. Moving on to another form's
frames is a frame choice from the menu, by design (Kent, 2026-10-12:
"sounds fine as-is").

*Status of the three 2026-10-12 entries above:* test suite clean (Kent,
2026-10-12); in-app behaviour not yet confirmed.

**A frame name another category already uses gets "-{category}".** In the
tone frame drafter, committing a name like "Isolation" on a Verb frame
when Noun already has an "Isolation" turns it into "Isolation-Verb" at
once, on the name button, where it can be edited to anything else. A name
the same category already has is left alone. Frame names are permanent
codes, and the other categories' frames are not shown in the drafter, so
the collision was easy to make without knowing (Kent, 2026-10-12). Tests:
`tests/test_frame_name_suffix.py`.

**The tone frame drafter shows its whole page under webview.** It stopped
after the frame name (Kent, 2026-10-12: "TFDP is just showing name,
nothing beyond that one field"; log: "Object of type ToneFrameDrafter is
not JSON serializable"). Its two text variables were built tkinter-style,
`StringVar(self, value)`; the webview StringVar takes the value first, so
the drafter window became the value. Both now pass `value=` by keyword, as
the rest of the code does. Guard: `tests/test_ui_vars_take_value_by_keyword.py`.

**The Messages window stays up under webview.** A message appeared and
then disappeared (Kent, 2026-10-12, with the rename note). The window is
built withdrawn; under webview it reported itself viewable anyway (the
toplevel answers from its layout, not from whether it was withdrawn), so
surfacing it sent no show, and the page's deferred replay re-asserted the
construction-time hide. It now asks the backend's own record of whether
the window is meant to be shown.

**Choosing from a dropdown in a settings line works again under tkinter.**
Clicking an option in an open dropdown, such as the second-form field
line, did nothing (Kent, 2026-10-12). The click-away watch added
2026-09-28 cancels an open field when a click lands outside it; a ttk
dropdown's option list is a Tk-internal window, so tkinter reports the
click with the window's path as text, the watch could not trace that back
to the field, and it cancelled the field before the choice landed. The
watch now treats any path inside the field's own box as inside. Tests:
`tests/test_dropdown_click_is_inside.py`.

**Opening the tone sort no longer crashes when the category has no frames
on the current form.** Every task opens on the citation form, and the
engine now lists only the current form's frames, so a category whose
frames are all on another form had none: the check was unset and the
group lookup raised `KeyError: None` out of task start (log, 2026-10-12,
Verb). Two changes: with no check there are no groups, instead of a
crash; and the tone sort moves to a form the category's frames are on
(the selected frame's, if the category has it, else its first), the same
switch choosing such a frame makes. A category with no frames at all
gets the existing "Define a New Tone Frame" page.

# Unreleased — built 2026-10-02, AWAITING VERIFICATION

*Verification waits on a fuller database (Kent, 2026-10-12); tracked with
the tone-frame checks in the agenda item "Verify tone frames on another
form".*

**An un-analysable word gets one syllable, not no count.** The presort
left `syls` empty for a form it could not read, with a note that "the
syls sort will ask for it"; there is no syls sort (prep is verify-only),
so such a word sat in no group and no slice, and prep completed around it
(logged as "prep unsorted in syls", deliberately not blocking since the
2026-08-28 livelock). Now it is seeded at 1, the cardinal type's minimum,
and Longer on the verify page raises it. Kent, 2026-10-02: *"just give
them 1 syl, and users can increase as needed."* Alongside, the sort page's
"Other" suppression now reads the data-type declaration (`!= 'open'`)
instead of naming the two boolean codes; the branch is unreachable for the
primitives, which never get a sort page, so nothing visible changes, and
two comments claiming syls "keeps a sort page" are corrected. Guard added
to `tests/test_primitive_data_types.py`. Watch for: a word whose spelling
the presort cannot read now appearing in the one-syllable list of the
count check.

# Version 1.15.51

**The syllable board comes back.** Since the syllable sort stopped being
per category (v1.15.4x, 2026-09-30) its status nodes have lived under the
sentinel ps `*`, but the board check in `maybeboard` still asked whether
the LIVE ps had a node, which for σ it never does, so the syllable task
fell through to "No Progress board" on every open. Found by Kent
verifying the σ migration (*"syllable profiles doesn't get a status table
… maybe that was already broken"*); it was, since 2026-09-30. For σ the
check now asks for the sentinel. Verified by Kent, 2026-10-02. Guard added
to `test_syllable_sort_is_not_per_ps.py`.

# Version 1.15.50

Verified by Kent, 2026-10-02, on the webview backend: the tier line
switches from Sort Vowels to Sort Word Syllables and back; a project last
used under `S` opened with its status migrated to `σ` (log: 16 nodes); and
check 3 below, the distinguished rule, *"clean"*. The data-type
declaration changes no behaviour and the glossary change is documentation.

**Choosing a tier no longer builds a class name out of the tier letter.**
Found by reading, not by a report: the tier switch made the new task's
class by string arithmetic (`task_base + choice`, f"Sort{cvt}"), and
`task_base()` recovered the family by stripping the cvt letters off the
class name. The syllable sort broke both — its class is `SortSyllables`
and its cvt was `'S'`, also the last letter of `SortS`, the segmental
base — so choosing `S` on a vowel sort would have opened the segmental
base, and choosing `V` on the syllable sort would have asked for
`SortSyllableV`. Now one table, `tasks.task_for_tier(family, tier)`, and a
declared `task_family` on `Sort` and `Transcribe`. A tier with no task
(CV or VC on a transcribe task) is a logged no-op instead of an
AttributeError.

**`SortS` → `SortCV`, `TranscribeS` → `TranscribeCV`.** Kent's S-codes
decision (2026-10-02): the segmental tier is the CV tier, so its base
class is `SortCV`, which `SortV` and `SortC` inherit; `S` alone is always
the sonorant class. A dormant `SortCV` stub stood beside `SortS`; this is
that name on the real body. Class names are not persisted anywhere, so no
data moves. New guard: `tests/test_task_for_tier.py`.

**The syllable tier's code is `σ`.** Same decision: σ is the standard
single-letter symbol for a syllable, and `S` alone now means only the
sonorant class (`rx.py`, `profiles.py`, the "Distinguish Sonorants"
setting), which is what it always meant there. Every `cvt == 'S'` test,
the `_cvts` and check-name tables, `SortSyllables.cvt`, the tier→task
table and the three theme-photo keys now say `σ`. Two stored places
carried the old code and migrate themselves: the status key in
`<project>.data.json` (`status['S']` → `status['σ']`, once, on load, then
saved; `settings.migrate_syllable_tier_code`) and a saved `cvt` of `S`,
which `CheckParameters.cvt()` reads as `σ` with a log line. The LIFT file
is untouched: no annotation or field name ever carried the tier code. New
guard: `tests/test_sigma_is_the_syllable_tier.py`. Watch for: the
syllable board and its prep status reappearing intact on first open of a
project last used before this build.

**A distinction dies with the verification it was made under.** The join
step records "these two verified groups are different" so the pair is not
offered again. That judgement was made against the members both groups
had at the time; when a group loses verification, because a new word was
sorted into it or the user asked to re-verify it, its members are about
to change, so every pair naming it is now void. Until now the pairs
survived, so a group re-verified with new members kept the "different
from" judgements of its old self. Kent, 2026-10-02: *"e<>ε shouldn't
stand if either group's members change"*, and on this rule, *"an extreme
position, but I think the correct one."* `StatusDict.update(verified=
False)` now drops every distinguished pair naming the group; the two
user-requested re-verify paths go through it instead of editing the done
list in place; the alphabet's `mark_glyph_not_done` does the same for a
letter. Renames still carry pairs along. Watch for: after sorting a new
word into a verified group and re-verifying it, the join page offering
that group's pairs again, once.

**The syllable primitives declare their data types.** `#C` and `C#` are
boolean, two answers and only two, with the stored labels `C` and `V`
unchanged (Kent, 2026-10-02: *"keep C/V as the two labels"*; "boolean" is
the arity of the location, not a Python bool, so nothing in the LIFT file
moves). `syls` is cardinal: any true result of `len()`. The declaration
is one dict on `CheckParameters`, and three places that used to know the
letters now read it: `is_syllable_boolean_check`, the escape hatch's flip
to "the other one" in `move_misfit`, and the repair of a stored syllable
count of 0, which the cardinal type now does (Kent: *"this would flow
from the data type, rather than needing to be stipulated elsewhere in the
code"*). No behaviour change; `syls` keeps its "Other" button for now,
since the code and the syllable design disagree about it and that is a
separate call. New guard: `tests/test_primitive_data_types.py`.

**Glossary (`CONTEXT.md`): `check` and `frame` are one term, `location`.**
"It identifies what we're looking at when we ask the question 'same or
different?'" (Kent, 2026-10-02): a position in the word for segments, a
syntactic frame for tone, a primitive or the form for syllables, each
with a scope and a data type. The word is the one LIFT already uses for a
tone frame. Code identifiers are unchanged and lag the glossary.

# Version 1.15.49

**`buttoncolumns` worked all along — on the next task open.** Reported
2026-07-31 as "the buttons parameter doesn't work, the one that puts buttons
in 1, 2, or 3 columns", open for two months, and the reason it stayed open
is that the report and the code disagreed about what "doesn't work" meant.
Kent's test, 2026-09-30: no change on the open page, correct after leaving
the task and coming back. *"buttoncolumns doesn't apply until you leave the
task and return, so this was not obvious to test."* From the user's chair
that is indistinguishable from a dead setting — worse, because the effect
turns up later attached to no cause.

**The cause is a copy nobody can see at the call site.**
`TaskDressing.inherittaskattrs` (`ui_shell.py:3227`) copies `buttoncolumns`
off `program.settings` onto the task window — "Make these directly
available" — when the WINDOW is built. `SortButtonFrame.__init__` reads
`self.task.buttoncolumns`, which resolves through the task→window bridge to
that copy, not to the setting; so does `Sort`'s own `self.buttoncolumns`
(`sorting_engine.py:208`, `:2028`). Nothing about the spelling
`self.buttoncolumns` suggests a snapshot on a window two bridges away.

That also explains the part that looked contradictory: the run window and
its button frame are rebuilt on every sort cycle — Kent's log shows run
window 163 destroyed and rebuilt, then 272, then 375 — and **every rebuild
re-read the stale copy**. Only building a new task window refreshed it.

Two changes, for the two cases:

- `setbuttoncolumns` refreshes the window's copy as well as the setting, so
  every later reader — each rebuilt frame included — sees the new value.
- `SortButtonFrame` keeps a registry of live frames and re-lays them in
  place, for buttons already on screen. The sweep is
  `regrid_group_buttons`, extracted unchanged from `removegroupbutton`,
  which needed the identical operation; macrosort and verify frames are
  pinned at one column deliberately and are skipped, which
  `_columns_from_setting` records at build time rather than re-deriving.

**STATE OF THIS, PLAINLY.** The first change was proven NOT to fix it: the
log read `button columns set to 1; re-laid 0 sort button frame(s)`, because
at that moment the run window had already died and the frame built
afterwards read the stale copy again. The second change was never run.
Closed on Kent's call (*"4 is done, then"*) — **"done" here means closed,
not seen working**, and the item says so too.

**The structural cause is open as its own item:** settings copied onto
windows with nothing keeping them in step. `glosslangs` is copied by the same
line, onto pages that stay open while settings change, and the decision —
delete the copies, or define what refreshes them — has not been made.

`tests/test_buttoncolumns_reaches_the_page.py`: the row/column maths, the
already-in-place skip, zero and junk column counts, the macrosort pin, dead
frames pruned from the registry, and a guard that fails if
`inherittaskattrs` ever stops copying `buttoncolumns` — at which point the
setter's refresh becomes dead code and should go with it.

# Version 1.15.48

**A fit that measured nothing cost three log lines and poisoned the next
one.** The splash reads `0x0` on its first fit and `10x10` when it is
re-shown after `usbcheck` — the page genuinely has nothing in it at that
moment — and each printed a count line, a detail line and the floor's own
"not resizing" line, and was then REMEMBERED, so the next real fit reported
a spurious `CHANGED … by +970x+742` against it.

A measurement of nothing now prints one line saying so and is not kept, so
the following fit compares against the last real measurement. The floor
already declines to resize and says why, which is the part worth logging.
The threshold is deliberately tiny (10px): 251x77 is a real window in this
app and must still be measured, compared and reported.

**Not yet seen in a run** — it is a logging change, so the next webview log
confirms it.

**Also closed with this bump: the webview window-sizing item**, on Kent's
check of the last thing outstanding in it (*"tabs look fine"*) — the task
chooser's tab strip, looked at after the content-measurement fix had made
every window smaller, which is the condition most likely to expose the
clipping that was seen on macOS. Not proven on macOS itself.

# Version 1.15.47

**The fit measured its two numbers in two different layouts — which is the
227x95 discrepancy, unexplained since 2026-09-15.**

The probe returns the larger of two measurements: `#root`'s own
scroll/bounding size, and the union of its children's boxes (a floor, for a
page whose root does not shrink-wrap). The `wv-measuring` class — which
releases the container chain to `max-content` so the content can state its
own size — was added before the first and **removed three lines later,
before the second**. So the probe measured released content while the union
measured the page laid out for READING, where a frame legitimately fills the
window it is in. `max()` then took the union, and the fit handed the window
its own height back as the size its content "needed": a measurement that can
never shrink, because it is reading the thing being computed.

The item recorded the symptom and could not find it: *"`.wv-measuring`
produces a layout ~227x95 smaller than the one the user gets, and reading
the CSS has not said why."* The CSS was right. The class was off.

**Found from Kent's screenshot of the Update (Git) output window** — text in
the top third, the rest empty. Window 174 in the log: `probe 510x496` beside
`tallest wv-frame[510x600 at 145,0]` in an 800x600 client, then
`[510x628 at 87,0]` once the window was 628. The frame tracked the viewport
exactly, both times, while the content wanted 496.

The class now comes off after the union, the widest/tallest/leaf picks and
the displacement check, so every number and every box the log prints
describes one layout.

**CONFIRMED, and the windows are markedly smaller** (Kent: *"I think this is
done"*):

| window | before | after |
|---|---|---|
| LiftChooser | 951x600 → 965x628 | 951x514, SAME on refit |
| task window | 931x1051 → 945x1079 → 938x1079 | 931x713, SAME across three fits |
| Update (Git) notice | 510x496 → 597x628 | 510x256, grown to 510x286 |

Every window reports `SAME` on re-fit. The one `content overflows by 0x30;
growing to 510x286 (1 of 3)` is `_grow_if_overflowing` working as designed:
a released layout does not wrap and a displayed one does, so the measurement
was 30 short and the DISPLAYED page corrected it in a single bounded pass.
That is the right way round — the prediction is checked against what
happened.

**Also in this bump:** the French update notice said `(Forteresse {name}
pour utiliser cette mise à jour)` — "Restart" translated as *fortress*. Kent
asked whether it was an old report; it was live at
`translations/fr_FR/LC_MESSAGES/azt.po:190`, and it was the only bad one —
every other `Restart` in that file was already `redémarrer`. Now
`(Redémarrer {name} …)`, matching the infinitive of the `Redémarrer
maintenant` button beside it. **The `.mo` still needs compiling** for it to
reach a user (`msgfmt` — the workflow's compile step is commented out, so
those are committed by hand), and if Crowdin owns these strings it wants
fixing there too.

**Unchanged and known:** the splash measures `0x0` on its first fit and
`10x10` when re-shown after `usbcheck`; the `_FIT_MIN` floor declines both.

# Version 1.15.46

**The webview fit no longer grows by 28px every time you ask it.** Two
independent faults that were harmless apart and a ratchet together.

**The measurement, made legible first.** Plan 2 of the window-sizing item
asked to "log every call with its trigger and make a second fit on the same
content idempotent", and the first half had to come first: the trigger was
logged when the fit was REQUESTED and the measurement three lines later,
with other windows' lines in between, so on a real log nobody could say
which trigger produced which number. Each fit now logs one line carrying the
count, the trigger and a verdict against the previous measurement —
`fit #3 by double-click measured 952x1107 — CHANGED from fit #2 (content
built) 945x1079, by +7x+28`. The trigger is recorded on the window when the
fit is asked for, and the page-load fit (which does not go through
`_request_refit`, having nothing to coalesce) names itself rather than
logging "unknown" — it is the one fit that runs before any resize, so it is
the only one using the chrome GUESS.

That immediately showed the fault, on Kent's run: window 47, two
double-clicks with NO rebuild between them, 1051 → 1079 → 1107 → 1135.
Width converged (+14, +7, +4); height grew by exactly `_FIT_PAD` every time.

**Fault 1 — `pad = max(guess, learned)` (`ui_webview.py`).** The fit learns
its real chrome from the last resize (`asked - client`) and logged *"window
chrome measures 0x0 … using it instead of the 28px guess"* — while `max()`
kept the guess, because the learned value is SMALLER. On client-side
decorations it is always 0x0: the client area is exactly what we asked for.
So the log asserted an action the code did not take, which is this port's
recurring bug class. It now replaces the guess. The scrollbar half of the
old allowance is given up deliberately: `_grow_if_overflowing` asks the
DISPLAYED page whether it overflows and grows by the shortfall, so a page
that needs one is corrected from what happened rather than from an allowance
every other window carries.

**Fault 2 — a grid item stretched to the window was measured as content
(`grid.css`).** `html.wv-measuring` releases `#root`, `.wv-window`,
`.wv-container`, `html` and `body` to `max-content`, but releasing a
CONTAINER does not stop a grid ITEM stretching to fill its track —
`align-self`'s default, and the block axis only. Window 21's second fit:
`probe 970x742, client 1088x849`, measured 844, `tallest DIV.wv-widget
wv-frame[960x839 at 64,5]` — 5+839=844 in an 849 client, while that frame's
own children ended at 791. Fifty-three pixels of stretch counted as content.
So the measurement read the window's height back to us, and adding any pad
grew it forever. `html.wv-measuring .wv-widget { align-self: start }`.

This is the rule at the top of that item — measure against something that
cannot change as a result of the measurement — and the block axis was the
last place breaking it. Width is untouched: it has always been definite and
already converged.

**CONFIRMED on the same page that failed** (Kent: *"pages look right"*):

    fit #2 by content built  945x1079
    fit #3 by double-click   938x1079   -7x+0
    fit #4 by double-click   938x1079   SAME as fit #3

and across four tab switches, `-27x+0`, `+196x+180`, `-118x+0`, `-32x+0` —
height stable except where the tab really is taller, and width now SHRINKING
toward content, which the fit advertised and could not do before. No
`content overflows by …` anywhere in the run, so nothing measured short and
needed rescuing — the one failure direction the `align-self` change could
have caused.

**Known and left:** the splash measures `0x0` on its first fit and `10x10`
when re-shown after `usbcheck`; the `_FIT_MIN` floor catches both and
declines to resize, and the same window read 1060x821 on an earlier run, so
its first measurement is simply unstable. Noise in the log, not a sizing
fault. Still unexplained in that item: the ~227x95 gap between
`.wv-measuring` and the drawn page, which may or may not be a relative of
this.

# Version 1.15.45

**The second-form flags audit is closed** (Kent: *"verify 5, 6 and 8, all is
done"*). Eight plans, filed 2026-09-17 from the question "what is current
usage, across all tasks? is the distinction warranted, and if so where?"

Confirmed with this bump:

- **Plan 5 — check names follow the field.** `pl`/`imp` checks are built only
  when their field is named (no more literal "Whole None Word Syllable
  Profile" offered as a choice), and naming or renaming a field rebuilds
  `_checknames`, `_checkcodes_by_cvt` and `_cvchecknames` together. The CODE
  never changes with a rename, which is what makes it safe — stored
  verification codes key on the code.
- **Plan 6 — the word check drives the form on the syllable sort.** Its shape
  changed twice while building: ftype was moved out of the check slot and
  back into it, ending where it started (`checks()` for cvt `S` is
  `[params.ftype()]`), with `makecheckok` realigning the check when the form
  changes and chaining into `makegroupok`. Kent settled it: *"ftype is fine
  for this, since we're talking about whole word checks"* — and the stored
  form is the evidence, `<annotation name="lc" value="CV"/>` with
  `['lc=CV']` inside `<field type="C_1_V lc verification">`.
- **Plan 8 — the stored `<unset>` is scrubbed on load.** `<unset>` is what the
  status line SHOWS when a second-form field has no value, and the free-text
  field committed it to `project.json` as `"Verb": "<unset>"` (Kent,
  2026-09-17: *"is that going to get us into trouble?"*). The setter's
  refusal could not reach a file already written, so `readsettingsdict` now
  routes `secondformfield` through `Settings.load_second_form_fields`, which
  applies the same predicate on the way in.

  **Dropped, not blanked.** `parser.pscheck` treats the dict's KEYS as the
  set of legal parts of speech, so an entry left behind with a blank value
  tells it "this ps is configured" while telling `secondformfieldset`
  "unset" — the split that fooled three consumers at once. Without the key,
  `secondformfields` falls through to `guess_*_secondformfield`, which is
  what an unanswered field has always done. Nothing is lost: the gate
  already read the placeholder as unset, so such a project was being asked
  for the field anyway. What it stops is the placeholder reaching LIFT as a
  field NAME — Parse indexes the dict directly, so it would have asked "what
  is the `<unset>` of x?" and written the answer into a field called
  `<unset>`.

  New: `tests/test_second_form_unset_scrub.py`.

**What the audit changed overall.** `show_second_fields` on `Segments` drew
the second-form line for eleven task families and was read by two; it is now
`whole_word_checks` on `WordCollection` and `Syllables` alone, with
`uses_second_forms` meaning the different thing it always should have ("this
task dies without the field") and belonging to Parse. The `Sort.runcheck`
gate — wired to the tasks that did not need it and absent from the ones that
did, so it could not fire in either direction — is gone, replaced by three
escalating cancellable asks on the Parse page. Four word-collection classes
and their base collapsed into one task with a form chooser (Kent: *"I think
that was the original intent, and still makes sense, for at least some
users"*), and eight dead second-form dialogs went with them, closing the
`lexicon_bare_after_nameerror` item on the way.

**Left open, noted on the item and not in this bump:** segmental status nodes
are keyed without a form while their membership is now form-dependent, so a
second form that gets profiled would read the other form's progress as its
own. See 1.15.44 for the half of that which already bit.

# Version 1.15.44

**The profile picture follows the chosen word form — and switching forms no
longer destroys the status built under another one.**

Two halves, the second caused by the first.

**1. `load_ps_profiles` takes the form it is meant to read.** Every CV profile
in the slice dicts comes off a `cvprofile_<ftype>` field, but three sites in
`io_put/lift.py` had the form wired to `'lc'`: `slicebyps_profile` called
`cvprofilevalue()` on its default, and `annotation_values_by_ps_profile`
passed the literal `'lc'` twice. So the rebuild that a form change triggers
rebuilt the citation picture whatever the user picked, which made
`Sort.reload_for_word_check` a no-op BY CONSTRUCTION — the chooser moved and
the board did not change. Kent: *"So the reload happens, but no idea what it
did. looks like it returned the same data."*

`slicebyps_profile`, `get_ps_profiles`, `load_ps_profiles` and
`annotation_values_by_ps_profile` now take an `ftype`; `'lc'` survives only as
the default, for LIFT load, before `params` exists. Callers that know the live
form pass `params.ftype()`: `generate_status_by_annotations` (for both the
annotation values and `verified_groups_by_ps_profile`), `reloadstatusdata`,
`Sort.reload_for_word_check`, `SortSyllables.reload_for_word_check` and
`ProfileAnalyzer.rebuild_slices`, which gained the same `ftype or
params.ftype()` resolution every other method in that module already had.

**Only `lc` has ever been profiled, so another form shows a near-empty board
until it is profiled.** That is the intended answer, confirmed before
building (Kent: *"near-emtpy: yes, that's what I expecte"* — and, on leaving
the dead `verification_values_by_ps_profile` hardcoded for a later pass,
*"truth is truth"*). Showing citation data under a Root heading is the
alternative, and it is a lie.

**2. AND THAT EXPOSED A DATA-INTEGRITY BUG, found by Kent on the first run:**
*"the reload brought us to an empty status table, but returning to Citation
didn't give us back our data. not sure if there was a wipe of actual data, or
something else."*

`reload_for_word_check` ends in `maybeboard()`, which calls
`StatusDict.cull()`. Cull's membership sweep deletes a profile node when the
profile is absent from `db.ps_profiles[ps]` — and an unprofiled form leaves
every ps key present with an EMPTY set, so it read "no member words" for
every profile and deleted all of them. Returning to Citation rebuilt the
slices; the nodes were already gone.

Segmental status nodes are keyed `(cvt, ps, profile, check)` — **the form is
not in the key** — while their `profile` membership is now form-dependent.
Two places read `ps_profiles` as ground truth and both now require POSITIVE
evidence before destroying anything:

- `cull()` skips the sweep when `ps_profiles[ps]` is empty. An empty set is no
  information, not "no members" — the same reasoning as the `is not None`
  test already beside it. A populated picture still culls a genuinely absent
  profile, so the sweep keeps working.
- `reloadstatusdata` refuses to run when no word carries a profile for the
  live form, and logs why. It clears every group BEFORE rebuilding, so on a
  form with nothing to rebuild from the clear would have stood alone. This
  exposure was introduced by half 1 above, an hour earlier the same day.

**No LIFT data was involved.** Nothing on that path writes LIFT —
`scrub_sorts_to_primitives` reads the chosen form's node, finds no
annotation, and skips every sense. Status is derived, and a project that lost
nodes rebuilds them with *Remake Status file (All)* on the Citation form.

**Confirmed by Kent** — *"I just moved to plural and back, with the table
disappearing, then reappearing"* — which is the whole behaviour: empty under
a form with no data, intact when you come back.

**STILL OPEN, and now the real shape of it:** the hazard is no longer
deletion but CONFLATION. Those nodes were built under Citation and the key
records no form, so once a second form is actually profiled, its `CVC` row
would read Citation's `CVC` node and present Citation's progress as its own —
empty-and-honest today, wrong-and-plausible later. Noted on the second-form
flags audit item. Related: `cull()`'s own docstring says *"Only do this when
you're cleaning up, not about to start new work"*, yet `maybeboard()` calls it
on every board draw; whether that call belongs there at all is the open
question.

**Tests.** `tests/test_profiles_follow_the_form.py` runs the real
`load_ps_profiles` against a fake `self` (ask for `pl`, get the plural
picture; ask for `lx`, get nothing) plus caller guards, and
`tests/test_form_switch_does_not_wipe_status.py` covers all four cull cases
and the reload's refusal. `tests/sourcescan.py` is new: ONE comment-stripper
for the source-scanning guards, after two failed the same afternoon by
matching the prose describing their own subject — including
`test_changing_the_form_realigns_the_check`, which found
`reload_for_word_check` in a comment fifteen lines above the call and so
reported a correctly-ordered branch as wrong. CLAUDE.md states the rule;
this is it in one place.

# Version 1.15.43

**The sort pages ask for a setting where the setting is, not in a window.**
(Kent: *"5 seems to be gone; don't know what happened, but mark it done"*.)

The last five window-raising lines became click-to-edit values: check type,
check, group, button columns, words per page. `setgroup` gained
`window=None` with them — a click-to-edit setter is called with one
argument, and without the default that is a TypeError inside `commit`,
caught and logged, so the value would change on screen and save nothing.

**One thing is resolved but not explained.** Clicking away from an open
field left it in edit mode; it was reported, and then reported gone, and
nothing changed in between touched `frontend/composites.py`. If it returns:
the shape is a READONLY (pick-only) field, and the two questions that
separate the causes are whether a SECOND click away closes it — which would
make it the dropdown's grab swallowing the first — and whether the log
carries `could not watch for a click away` or `could not close the open
field`.

Left as windows on purpose: `getgroup`'s CxV branch, which asks twice and is
already tracked as dead; and the `maxes` / `multicheckscope` lines on report
tasks.

# Version 1.15.42

**The settings line describes the page you are on. CONFIRMED** (Kent:
*"which has been done"*).

Every status label asks `get_ui_var` for its StringVar with the text it has
just computed — `get_ui_var('cvt_label', self.cvtlabel())` — and the cached
branch returned the existing var and dropped that text on the floor. The var
is made once per SESSION, so from the second task onward the settings line
froze at whatever wrote it first. Nothing repainted it on a plain task open
either: `update_all_labels` runs from `refreshattributechanges`, i.e. on
settings CHANGES.

Kent proved it was the LABEL and not the value: he opened Sort Consonants
and came back, and it still said "vowels" — on a page whose cvt is
unambiguously `'C'`, applied by `Task.__init__` before the window exists.

Second half, in `updatecvt`: it painted before it refreshed, so even an
explicit update rendered one step stale — `cvtlabel()` reads `self.cvt`, and
`makesliceattrs` is what re-reads it from `params`.

The family this affected is every prose label — `cvt_label`,
`cvcheck_label`, `ps_label`, `profile_label`, `fields<ps>_label` and the
rest — so it is likely behind a class of "the settings line says the wrong
thing" reports, not just this one.

# Version 1.15.41

**Syllable sorting is no longer done once per lexical category. CONFIRMED**
(Kent: *"I'm seeing all ps in sortSyllables, and SortV is still constrained
by ps, so let's call 1 done"*).

A word's cvprofile (`CVC`) and its profile class (`C2V`) are facts about the
FORM — two words that look the same have the same profile whatever their
part of speech — so establishing one is wordlist-wide work. The code sliced
and keyed it by ps anyway, so the same profile was presented and tracked once
per category: a word sorted under Noun stayed unsorted under Verb, and the
board said "Progress for Noun" over it.

The design already said otherwise. `SYLLABLE_PREP_PS = '*'` is documented "ps
re-enters only downstream as the (profile × ps) segmental slice", and the
prep stage honoured it while the profile sort did not. Kent, on being shown
the filter: *"NOTHING in SortSyllables does [vary by ps] … we shouldn't be
sorting by syllable profile for each ps."*

- `SliceDict.senses` for cvt `S` reads the whole wordlist, not
  `sensesbyps.get(ps)` — its own comment already claimed "'S' works the WHOLE
  ps wordlist".
- `rebuild_syllable_profile_done` buckets by profile class alone and writes
  one node under `SYLLABLE_PREP_PS`.
- `syllable_slices`, `unused_profiles_for_class`, the board's cells and its
  "has work" test all read that key, so the builder now agrees with
  `syllable_prep_complete`, which was already reading the sentinel and
  ignoring the ps it was handed.
- The board title is "Syllable profile progress"; the slice line shows the
  profile class with no category beside it.

**No migration was needed, and that was checked before anything was planned:**
`rebuild_syllable_profile_done` recomputes the `S` node entirely from LIFT —
the `lc` annotation for membership, `cvprofilevalue` for verification — so
the status node is a cache of that, not the record of it. Re-keying it loses
nothing.

One behaviour change rides along: the old rebuild skipped any sense with no
ps (33 of them in the demo file), so those words were invisible on every
board. They now count.

**Also in this version, NOT yet verified** — all of it built the same day and
none of it seen working except where noted:

- Word checks: one collection task with a form chooser, replacing four
  unreachable per-form classes; `sense.ftypes` now carries the named
  second-form fields, so `pl`/`imp` are readable for the first time.
- ftype has one owner (`params.ftype()`); no task keeps a copy.
- Status labels no longer freeze one task behind (`get_ui_var` was
  discarding the value it was handed on every call after the first).
  **Since CONFIRMED — see 1.15.42 above.**
- Five settings lines converted from windows to click-to-edit: check type,
  check, group, button columns, words per page. **Clicking away still leaves
  them in edit mode** — unresolved.
- `python main.py --help` exists, listing the switches from
  `utilities/switches.py`. It is a list, not a parser: an unknown switch is
  still ignored rather than refused.

# Version 1.15.40

**Restarting into a different database no longer leaves a dead "Please Wait"
on screen. CONFIRMED** (Kent: *"hang gone"*).

The predecessor handed over correctly and then, on its way out, built a new
window it could not drive. Ending the loop on this backend means destroying
windows — pywebview has no stop-the-loop call — and every destroy runs close
handling. The last window to close has nothing behind it BY DEFINITION, so
the handler for that case did what it is for and opened the task list, whose
wait then blocked on the loop that was shutting down. The log ended
mid-restart on "Getting your task list…".

Four changes, and the first is the one that matters:

- **Quitting says so before it closes anything.** Kent: the point is *"letting
  the program know that we're _going_ to close things, so backend logic (and
  new wait windows) can stop more cleanly."* The flag existed and is widely
  read — backend work gates on it all over — but it was never raised by this
  path, and nothing in the frontend consulted it anyway.
- **No new wait window while leaving.** Raising a wait means blocking on it,
  which is the worst thing to start during teardown.
- **Nothing is revealed on close while leaving.** A window closing because the
  app is going away is not a user finishing a task.
- **Our own window wrappers are marked closed.** Destroying pywebview's
  windows bypasses the handler that normally records it, so a wrapper kept
  reporting itself alive after its native side was gone — and the single
  reused wait window was then handed back dead, which is why the stale
  "Restarting A-Z+T" title stayed on screen. Kent's reading, and the reuse
  code bears it out.

**The general point is recorded rather than the fix alone**
(the exitFlag-names-its-scope item): backend code asks this flag whether to
CONTINUE, everywhere and correctly. Nothing in the frontend asks whether to
BEGIN. Scheduling a callback, starting a work chain and creating a window all
still start during teardown.

**Also: a dead dialog cluster removed.** Eight functions for choosing a
second-form field — three windows deep for one value — with no caller
anywhere: they only called each other. Two carried the docstring "Not called
anywhere?" and were right. This also retires a `NameError` waiting to happen,
since one of them called an `after()` that this module neither defines nor
imports; nothing but itself ever called it, so it never fired.

# Version 1.15.39

**The sound-card sweep now happens where it is needed, and not where it was
not.** 1.15.38 cut it from 6.83s to about 1 by skipping ALSA's `dmix`. This
moves what remains off the path that never wanted it.

It used to run in `SoundSettings.__init__`, which happens BEFORE the settings
file is read — so it could not know which device was stored, and had to
measure every device on the machine to be sure of covering it. Now the object
is built without probing, the file is loaded, and only then is the probe run,
narrowed to the stored device and the system defaults.

**The settings page sweeps instead, on every open that needs it.** That page
is the only thing that genuinely needs the whole table, because it is the
only place where the user chooses among devices rather than using one already
chosen. It carries a wait while it works, shown however the page was reached
— a failed validation DROPS people there, and those are the ones least able
to explain a page that has gone quiet.

**Which fixes something separate: a microphone plugged in while A-Z+T is
running is now offered.** It never was. The table was built once at startup
and never rebuilt, so the settings page listed whatever existed when the app
launched. It now compares the device list by name against the one last
probed, and re-sweeps only when that differs — enumeration is free where the
sweep is not, and the page rebuilds on every setting change.

**One trap found and avoided in the process.** A remembered device is
followed by NAME, and the lookup only accepts an index already present in the
probed table. Probing narrowly would therefore have made every stored
microphone look absent, and `resolve_cards` would have dutifully deleted the
setting on every start. The narrow path now builds the free, unprobed table
first, so names resolve before anything is narrowed.

**A floor worth knowing about:** the first real device open of a session costs
roughly a second whatever is asked of it — the same device measured 0.53s in
the first pass and 0.22s in the second. The cost is bringing up the sound
server connection, not the number of devices, so probing even fewer would buy
nothing. That also reconciles the two honest-looking measurements that
started this, since the timing harness averages three passes and diluted its
own warm-up.

# Version 1.15.38

**Opening a Parse task took over eight seconds, and almost all of it was one
ALSA plugin. CONFIRMED FIXED** (Kent: *"much better"*).

The wait was blamed on the affix parser for two reasons: it is the last thing
that writes to the log before the silence, and its wait screen is the only one
that ever appears. Measurement disagreed with both of us. A screencast put a
6.47 second gap AFTER the page had painted and BEFORE the affix load, and
timing the phases apportioned it:

| phase | time |
|---|---|
| task window built | 0.01s |
| **sound card probe** | **6.83s** |
| affix catalog | 0.38s |
| parser engine | 0.0000s |
| word page, including scanning 1699 entries | 0.19s |

Then per device: **ALSA's `dmix` output alone was 5.42s**, with every healthy
device under 0.26s. It is a software-mixing plugin sitting on hardware the
sound server already holds, so each open waits and then gives up.

Two changes, because they answer different questions:

- **`dmix`, `dsnoop` and `null` are no longer probed.** They are ALSA plugins
  rather than hardware, and `default` reaches the same card in 0.18s.
- **A time budget per device**, so one pathological PCM cannot own startup on
  a machine nobody has seen, where no list would have named it.

A list learned BY probing was considered and rejected, since it is circular
and useless on the next machine. These three names are ALSA's own vocabulary.

Two things this leaves open, both recorded: the probe still runs on the first
sound task rather than at startup behind the splash, which is where it was
decided to go and why the wait has no indicator; and the remaining second of
`SoundSettings.ensure` is loading the settings file and has never been looked
at.

**Parsing tasks now ask for the second-form fields, three times, and only the
third withholds anything.** Parsing indexes that setting directly by part of
speech, so a project whose database has none of the default field names
reached a KeyError. Nothing had asked for the value since the settings pane
stopped defining it as a side effect of drawing itself.

The field opens when the page loads, again on the first click into the word
entry, and again on Next. Only Next refuses, and what it refuses is the
advance rather than the page. The word can be typed either way, and the parse
rides on Next, so gating Next gates the parse — which is the thing that
actually needs the value. Kent: *"If a user wants to see the whole page first,
or not fill out that field yet, fine."*

This replaced a written design that held the first word back until both fields
were set. That design spent most of its length on what to do when the user
walks away; escalation dissolves the question instead of answering it.

**Clicking away from a settings field now closes it, and commits nothing.**
Two faults, one from the other. Nothing was bound to a click outside an open
editor at all, so only its OK button or opening a different field could close
one. And when it did close, it COMMITTED — which is how the display
placeholder `<unset>` was once handed to a setter and written to the project
file. Every field here has an explicit OK, so leaving one is abandonment, not
agreement. The placeholder refusal stays as a second line of defence for
project files that already carry it.

# Version 1.15.37

**MOST OF THIS IS AWAITING VERIFICATION, not fixed.** Two app changes and two
installer changes below have never been run: the installers need a fresh
machine, and the app changes need a Windows boot. Steps 7–9 of the new
non-regression check exist to settle them, and are queued in
the cross-platform-checks item §7. Only the documentation changes are
confirmed, because reading them is the whole test.

**"Add and parse words with audio" had no audio button under `--webview`, and
the cause was three removes from the symptom. Awaiting verification.** The
word page calls `updatereturnbind()` to decide whether Return should move to
the next word, and that asks the window `state()`. tkinter windows have
`state()` from `tkinter.Wm`; the webview ones never did, so it raised:

    AttributeError: 'WordCollectnParsewRecordings' object has no attribute
    'state'

`getword()` builds the record button eight lines after that call, so the page
came up complete except for the one control the task exists for, with no error
in front of the user. Kent: *"Add and parse words with audio has no audio
button?"* Nothing was wrong with the recording code, the sound settings or the
LIFT entry, all of which were searched first.

`Toplevel.state()` and `Root.state()` now answer in Tk's vocabulary, 'normal'
or 'withdrawn', from the visibility the backend already tracks.

**This is the SECOND missing Tk method found today**, after `Root.quit()`
crashed the restart handover, and they share a shape worth naming: a method
the app calls freely, present on tkinter by INHERITANCE rather than by
decision, absent on webview, and reached only on a path nobody had run there.
Both are now declared in `ui_interface.py`, and
`tests/test_root_surface_is_shared.py` asserts that every abstract name on
those interfaces exists on both backends. Inheriting a method is not the same
as promising one, and only the promise can be tested.

**And a sweep for the rest of them**, at Kent's suggestion: *"perhaps we should
be watching for other tkinter-specific methods in disguise."* In disguise is
exact — `self.state()` inside a backend mixin looks like the task's own
method, and nothing in `backend/` or `tasks/` mentions tkinter anywhere.
`tests/test_tkinter_methods_in_disguise.py` finds every call through the three
bridge receivers whose name tkinter defines and the webview backend does not,
deriving both name sets at run time so neither can drift.

Its first run flagged three. Two are permanent collisions with our own
vocabulary and are now exempted with reasons: `command`, which is the menu
helper here and a window-manager property in tkinter, and `group`, which is
this app's sort-group accessor and tkinter's window-group leader. The third
was real but quiet: `grab_current`, asked by the status window while logging
why a window may not have surfaced. The call is wrapped in try/except, so it
never crashed — it logged "unaskable" and the diagnostic was dead on the
backend whose surfacing is actually in question. It now answers None, which is
true, since a browser has no grabs.

**The language code now appears once you have typed something, not before. A
CHANGE, not a fix.** On the page that starts a new language, the "code: " line
sat above the entry box from the moment the page opened, with nothing after
the colon. That was deliberate and nothing about it was broken; Kent: *"it was
there intentionally, but I find it distracting."* It is now hidden until there
is something to show, and hidden again if the box is emptied — which the code
already intended (`_show_possibles` calls the updater with the comment "remove
code and button") but never did. Reverting is one deleted line, marked as
such. Unverified: nobody has opened the page since.

**The language list on that page now shows up to five matches, not four.**
Asked for as "max at 5 languages, not three" — and the gap between "three"
seen and four asked for is worth noting rather than papering over. On the
webview backend the row count is turned into a CSS `max-height` of
`rows × 1.5em`, so a row taller than 1.5em yields fewer visible rows than
requested. If five now shows as four, that conversion is why, and the number
to change is in `widgets.js`, not here. The territory list below it still caps
at four; it was not asked about.

**Every Windows install was warned that its own links were broken. Awaiting
verification.** `sister_repos.ensure_detail` asked `os.path.islink`, which
returns False for a Windows JUNCTION — and junctions are exactly what
`_make_link` creates there, since a real symlink on Windows needs Developer
Mode. So the app warned that images and lift templates were "a real directory,
not a link to a managed clone" and "can never be updated" about links it had
just made itself. Kent: *"the boot is still complaining that images and
templates can't be updated, which I understand to be false."* It was false.
The check now uses `_is_link`, which knows about junctions, and also accepts a
directory that is its own clone — updatable, just not by us. What still warns
is the case the message was written for: a real directory, no link, no `.git`,
which is the `cp -r` copy that dereferenced a symlink into real files.

**"Try testing version" now says WHY it could not. Awaiting verification.** It
could only ever say *"there is no published origin/testing to take it from"*,
which reads as permanent and is usually not. `fetch_tracking_branch` discarded
the fetch's output entirely and returned a bare boolean, so three quite
different situations arrived identically. They are now distinguished, because
they need different responses:

- **Could not reach the repository** — offline, a proxy, refused credentials.
  Says so, and invites a retry when online. Kent: this one *"will happen, and
  should be recoverable"*.
- **The published repository has no such branch** — which is what a RENAMED
  test branch looks like, and calling that a network fault would send the
  reader hunting in the wrong place.
- **Nothing was even tried**, because no known remote looked like an internet
  address. Rarer now: it falls back to `remote.origin.url`, the address the
  clone came from, which every clone has and which needs no settings.

**torch is pinned on both sides of python 3.14, so it cannot break there.**
`torch==2.7.1` predates 3.14 and has no wheel for it, so on 3.14 the pin would
resolve to nothing, fail the whole requirements install, withhold the
requirements stamp, and re-resolve on every boot thereafter. Four lines now
carry a `python_version` marker beside the existing platform and chip ones.
**The new lines are inert** — their marker excludes every python in use — so
nothing about any current install changes. The 2.14.0 figure is the top of a
measurement sweep rather than a known-good environment, and is expected to be
re-checked before anyone moves.

**The Linux installer now fills the virtual environment before it says it is
done. Awaiting verification; it has never been run.** Previously only the
macOS script did this; Linux left everything to first run, which meant
"installed" was not true when it was said. It now creates `env/`, installs
`requirements.txt` into it, and writes the requirements stamp — without which
the app re-resolves the whole file on first run anyway and the upfront install
buys nothing. The stamp is deliberately withheld when anything failed, so a
partial install still lets the app finish the job. `--no-deps` skips it. The
section runs LAST, so a failure leaves a complete, launchable install behind.

**Installers resolve their downloads instead of naming a version.** A pinned
download URL is a link that works until it does not, in a file nobody
revisits. The macOS script asked for one exact python; it now pins only the
MINOR and finds the newest patch of it that actually has a macOS installer,
walking backwards when the newest does not. It asks python.org nothing when a
usable python is already present. Three user-facing documents that handed out
a `python-3.12.4-amd64.exe` link now point at the per-minor latest page
instead. The reasoning is recorded as **ADR 0006**, along with the lookup
endpoints for every program the installers fetch, and the rule that matters
most in practice: read the asset name from the answer, because three of the
four GitHub projects involved do not name their files after their tags.

While in those documents, instructions that would simply fail if followed were
corrected: `pip install pyaudio`, gone since the 2026 move to `sounddevice`,
and `pip install tkinter`, which is not a package at all.

**ADR 0005 amended: python 3.14 is not reachable, and the reason is kivy, not
torch.** A sweep found kivy source-only on 3.14 across all four platforms, so
it is a wait on upstream rather than a decision anyone here can take. That
matters more than it sounds: kivy is checked at boot in the mandatory block,
so a 3.14 machine would attempt to COMPILE it twice on every start, forever.
The install target is therefore 3.13.15. A separate kivy virtual environment
was considered and rejected, because it would require users to have two
pythons installed to be worth anything.

**Tests.** `test_markers_are_passed_through_verbatim` asserted that
`requirements.txt` yields exactly two torch lines, so a correct change failed
it with `4 == 2`. The count is now derived from the file and compared by
value, so losing a line still fails while adding a platform or a python range
does not. Two guards were added for the split itself, which is otherwise
invisible until someone reaches 3.14.

**Also recorded:** `CLAUDE.md` now explains why branches added to a shallow
clone are islands, and that merging across them reports "refusing to merge
unrelated histories" although the histories are perfectly related. The app
never does this — both of its switch paths are checkouts, which need no common
ancestor — so the trap belongs to hand-git, and the documented hand procedure
is what creates it.

# Version 1.15.36

**Three modules that could not be imported at all now can.** Nothing
user-facing: `praatfns.py`, `setdefaults.py` and `utilities/openclipart.py`
each carried a bare `import logsetup` or `import urls` dating from before
those moved into `utilities/`, so they failed from any directory they would
be run from. `praatfns.py` had two such lines, and the second only surfaced
once the first was fixed.

The reason nothing noticed is the interesting part. All three sat in the
import smoke test's `EXPECTED_NOT_IMPORTABLE` list, described as "standalone
scripts" — an exemption from the one test that would have complained, with a
reason that was not true. `praatfns.py` is not even unused: `requirements.txt`
pins `praat-parselmouth` and `tgt` with comments naming it as their consumer,
so its dependencies have been installed on every machine while the module
itself would not load. That list now carries a note that an entry in it needs
a reason which will still be true later, since anything added there stops
being checked.

Suite: 757 passed, 6 skipped, up from 754 and 9.

# Version 1.15.35

**The webview now uses the toolkit your desktop is built on.** Confirmed on
Linux/GNOME, 2026-09-24: `--webview` with no engine named repaired the virtual
environment, restarted, and chose GTK because that is this desktop's own
toolkit. Before, the engine was whichever host happened to be importable
first, always trying GTK — so A-Z+T looked like a visitor on every KDE or LXQt
machine, and looked wrong on a GNOME one that happened to have Qt installed.
The desktop is read from the session's own environment, availability still
wins, and the log says which reason applied.

**And a recoverable GTK is no longer masked by an installed Qt.** The venv
repair fired only when NO host was available, so on a machine with Qt present,
`--engine=gtk` quietly got Qt while GTK sat one line of `pyvenv.cfg` away.
Naming an engine is asking for that engine; an installed alternative is not a
reason to stop trying to honour it. The repair now runs when GTK is wanted —
asked for by name, or nothing named on a GTK-native desktop, or nothing named
on an unrecognised desktop where Qt cannot run either. An explicit
`--engine=qt`, and an unrecognised desktop where Qt already works, are left
alone, because flipping that flag has a real cost and nothing there needs it.

**One decision, one log line, again.** "No engine specified; using gtk"
appeared twice per boot: the choice was derived, and announced, once per
caller across the five places that ask for it. Cached, like the backend
refusal two versions ago — the same fault one module over.

# Version 1.15.34

**Asking for the webview now GETS you the webview.** Confirmed on Linux/GTK,
2026-09-24: one command repaired the virtual environment, restarted itself,
installed pywebview and came up on GTK. Until now, asking for a backend that
was one pip install away produced a polite refusal and a tkinter session —
which is an opt-in, and as Kent put it when asked whether users would take it
one machine at a time, "which they WON'T, is the point." So the app now gets
what was asked for, when it can, and the whole question is whether it can.

Three things had to be knowable first, and two of them were not. Whether
`gi` imports was already answerable; whether the venv is even ALLOWED to see
system packages was too. Whether the GObject TYPELIBS are installed was not —
and `python3-gi` alone gives an importable `gi` that cannot render a web page,
because the WebKit typelib is a separate apt package and is the one usually
missing. Qt had the identical hole one layer up: `qtpy` is only a shim over
PyQt/PySide, so it can import with nothing behind it, and pywebview needs
QtWebEngine besides. Both are now tested the way pywebview itself tests them,
and a leftover empty directory from `pip uninstall` no longer counts as an
installed package.

With that known, the response fits the cause. A missing python package that
pip can supply is installed, in-process, with no restart — the backend is
decided before the frontend is imported, so the same run continues into it.
`--engine=qt` on a machine without Qt installs `pywebview[qt]`, which is pure
wheels. `--engine=gtk` never installs anything, because PyGObject is apt's
and pip would either fail to build it or shadow the system copy. And if the
only thing hiding a host is this venv's own `include-system-site-packages`,
that is corrected and the app restarts itself.

**That venv setting is repaired on demand, never set globally**, and the
reason is worth keeping: the flag's cost is that the venv stops being a
guarantee, since a package missing from it silently resolves to the system's
at whatever version the distribution ships. That is how apt's pywebview 5.0.5
stood in for the pinned 6.2.1. A Qt user gets nothing for that cost, and nor
does Windows or macOS. So it is paid only by someone about to use GTK, only
when it is the one thing in their way, and only when the base interpreter
demonstrably has PyGObject — which is checked by asking it, rather than
guessed.

Along the way: A-Z+T has never created a venv that can see system packages.
No installer and no code path passes `--system-site-packages`, so GTK could
never have worked on a fresh Linux install; the developer machine worked only
because of a hand edit in September. Fixing that at the source belongs to
the non-Windows install item.

Both engines confirmed the same day, with the page seen rendering in each
case. `--engine=gtk` repaired the venv, restarted and came up on GTK;
`--engine=qt` installed `pywebview[qt]` and came up on Qt. The Qt run did NOT
touch the venv, which is the design working: Qt needs nothing from the system,
so a Qt user never pays the cost of making system packages visible.

Not yet verified: every non-Linux platform.

# Version 1.15.33

**The tone playback panel goes away again, and the grab it relied on is
gone.** CONFIRMED by Kent, 2026-09-22 ("tkinter translation menu is good";
the panel belongs to the Transcriber). Under tkinter the panel never dismissed
at all (Kent, 2026-09-22, with a screenshot of two of them stacked: "the
tone playback configuration window doesn't go away (ever?)"), while the
webview one was fine: "not in gtk". The panel was built on the claim that a
local grab delivers outside presses to it, the way a Tk menu dismisses under
the grab `tk_popup` takes. That claim was wrong, and the screenshot is the
proof: opening the second panel takes a right-click, which is a press
outside the first panel, and the first panel was still there. What unposts a
Tk menu is Tk's own menu implementation running under that grab; a plain
toplevel calling `grab_set` inherits the grab's effect on delivery and none
of its dismissal, so the grab could only ever keep the press from reaching
anything that would act on it. With no title bar and no key binding there
was nothing else, so the panel was permanent. The grab is now gone, and two
independent ways out replace it: a press anywhere on the owning window,
through one binding on that toplevel that every widget in it carries in its
bindtags, and Escape. Panels are tracked, so opening one takes down any
other, which is why they used to stack. The bindings arm at idle rather than
at creation, because the press that opens a panel is still being dispatched
while the panel is built and the owning window's bindtags come after the
clicked widget's own, so a binding live immediately would dismiss the panel
on the very press that created it. The webview backend is untouched.
What is given up: a click on another application no longer dismisses the
panel, which a real context menu would. That is the trade for a panel that
goes away at all.

**Asking for a backend that cannot run now says so on the screen, not only
in the log.** CONFIRMED by Kent, 2026-09-22, on a machine with pywebview
removed from both the venv and apt ("the guard against no pywebviews seems
to work"); the wording change below is awaiting verification. `main.py
--webview` on a machine
without pywebview started a perfectly normal tkinter session and wrote one
line about it, which scrolled past among a hundred others (Kent, 2026-09-11:
"at some point, we're going to want to complain more loudly if someone asks
for webview and it isn't installed"). A whole session could be spent
believing the webview was under test while looking at tkinter — which under
ADR 0004's amendment, where the way back to tkinter is the entire safety
net, is exactly the confusion that must not happen. The refusal is now kept
and raised as a notice once there is a window to put it in, beside the
degraded-sound and unfinished-setup notices. It is the first of a third
tier: worth saying, not worth stopping for. Sound and bootstrap problems
block because a fieldworker must not record silence or trust a half-built
install; this one does not, because the app is completely usable and only
the toolkit drawing the windows is different. The message keeps what was
already good about it — it names the interpreter, which is the thing people
get wrong, and the exact pip line — and now names the request the way it was
actually made, `--webview` or `AZT_UI_BACKEND=webview`, since blaming a
switch the user never typed is the same fault in the other direction.
An engine asked for by name and quietly swapped (`--engine=qt` on a machine
with only GTK) is reported the same way, for the same reason: the point of
naming an engine is to measure that engine.
The notice now also NAMES WHAT IS RUNNING. The first version said what had
failed and then only that "the screen toolkit" was different, never which one
(Kent, 2026-09-22: "the UserNotice doesn't mention using tkinter … I think it
would be better to be more explicit"). A notice about a substitution that
does not name the substitute sends the reader to the log for the one fact it
exists to deliver. It now says plainly that tkinter is running, or, when an
engine rather than the backend was swapped, that the webview is running with
the substitute named above.

**The refusal was printed twice, and it was never two decisions.** Fix
awaiting verification. The duplicate looked like two places deciding one
thing, which is the shape of several real faults here, so it was worth
chasing; it was not that. `logsetup` attaches a `StreamHandler` on the real
stderr to the ROOT logger at import, formatted as the bare message, so
`log.warning` had already put the text on stderr by the time the following
`sys.stderr.write` put it there again. The comment claiming the log and
stderr were separate audiences was simply wrong about this program. The
second write is gone, a test asserts nothing is written to stderr there, and
the decision itself was always made exactly once.

# Version 1.15.32

**Renaming a tone group under webview no longer leaves no window at all.**
Fix awaiting verification. Kent clicked a group in Sort Tone within seven
seconds of opening the task and every window vanished, with the process
healthy. Two faults, read from the log. First, every run window's "please
wait" cover had been failing silently for six days: the code still named a
class attribute that had been turned into a method, the failure was caught
and logged, and under webview that cover is what reveals the run window,
so run windows were only ever shown by whatever came after. Second, what
came after died: the tone rename window read the task's sound settings
directly, and under webview the audio probe runs beside the UI and had not
finished, whereas tkinter blocks on it. The segmental glyph window already
tolerated a missing probe result; the tone one now does the same, through
one shared function, and the cover names the method. The general lesson,
recorded in the page walk: an except-and-log around something that must
happen is how a fault hides for a week.
The first version of that fix built the sound settings inside the click,
which ran the whole seven-second probe under the wait page (Kent: "Wow;
that took forever … I thought the wait page was broken") and, since the
task's own probe was still running, built a second object and ran a second
probe, 17.7 seconds under contention. Now: the click takes what is already
published or nothing; the tone beeps arrive when the probe finishes,
through a thread that shares the task's probe rather than starting another
(concurrent callers of `SoundSettings.ensure` now get one object); and the
Transcriber accepts its sound settings after construction, showing the play
button on the next keystroke.

**Configuring tone beeps is a small panel at the pointer.** Fix awaiting
verification. Right-clicking the transcriber's play button opened a whole
window titled "Configure Tone Beeps" holding six small buttons in one
corner and a Quit button in the other (Kent: "this should be a context
menu"). Six menu entries for what are three binary settings read as odd
too, so it is now a three-row panel, minus / setting / plus for pitch,
low-high spread and speed, at the pointer, on both backends. Each click
changes the setting and plays the melody as it now sounds; the panel
stays for the next adjustment and goes away on a click anywhere else,
like a context menu. Under tkinter that is an undecorated toplevel holding
a local grab, logged on acquire and release and released on destroy; under
webview an element inside the page, since a window there cannot be
placed. `ui.Popup` is available to any other page that has a handful of
controls belonging to one gesture. The transcriber still runs on its own
as a module. (Both backends' menus also gained a `sticky` option along the
way, kept for a menu that wants it.)

**No more `<unk>` in the French and Arabic interface.** Fix awaiting a
recompile (`translations/compile.py`) and a look. The tone rename page's
hint read "comme '[<unk> <unk> <unk> <unk> <unk> ]'" (Kent: "it's bad"). Not a
font or a page fault: the machine translation that produced those two
catalogues wrote `<unk>` for every character it did not know — the tone
letters in both example melodies, the glottal stop, two kinds of quotes,
`≠`, `←`, and the `|` of a menu path — sixteen entries in all. Each now has
the character its English original has, and a test fails if `<unk>` ever
returns. Two French entries that were not French at all ("Distinguish
glottal arrêter mot enfin") are translated while there.

**Character buttons insert at the caret under webview.** Fix awaiting
verification. On the tone transcribe page the buttons appended, wherever
the caret was (Kent: "only append, not input where the cursor is").
Python cannot know the caret; the page can. tkinter's `INSERT` is now
honoured by the page splicing at its own selection and reporting the new
value the way typing does, so the variable has one writer. A field the user
has never been in still appends, since a fresh field's caret is not a
choice anyone made.

**The new-language page's two lists are as tall as they ask to be.** Fix
awaiting verification (webview). The page builds its language list and its
territory list one row tall and resizes each to up to four rows once it
knows how many entries there are. tkinter did that natively; the webview
page had no handler for a listbox's `height` on reconfigure — it had one
for `width`, and for its own `max_height_em` — so the request went to a
console-only warning and both lists stayed at one row with a scrollbar in
it (Kent: "very difficult to use"). One rule now sets the row count at
creation and on configure. A `height` on any other kind of widget still
falls through to the warning rather than borrowing the list's rule.
That alone changed nothing on screen ("not fixed"): the page asks the list
for all its rows with `get(0, 'end')` before resizing, and the webview list
did not accept `'end'` as an index, so the resize was never reached. It
does now, and answers a tuple as Tk does.

**Three webview finds from one look around.** The third is FIXED (Kent,
2026-09-22: "staveless is working"); the first two await verification.
Opening any glyph or transcribe window died with `'App' object has no
attribute 'screenw'`: tkinter publishes the screen size at start-up and two
task builders size a frame against it, and the webview root never did. It
does now, from pywebview's screen list. Add-a-Word died on its first prompt
because the webview entry field had dropped tkinter's `rendered` label along
with the bitmap mechanism behind it, and the prompt grids that label itself;
the label is back, empty, gridded only when the page asks. And tone letters
showed their staves on every page because nothing ever asked the font to
hide them: the stylesheet had the classes and no page used one. The feature
is now asked for on every element, not only inherited from the root,
because the browser's own rules for entry fields and buttons reset it, and
those are where tone letters are typed and shown. So tone text is staveless
wherever the installed Charis can do it, which is what tkinter shows on a
machine with a `-tstv` file. Tone-number and Chinantec variants ask for
their own feature alone. Seeing it work also closed the tone gate's one
open question: the Charis this machine resolves for the browser does carry
cv92.

**A window grows when a page reveals something it had hidden.** Fix
awaiting verification (webview). The new-language page shows its dialect
and territory frame only once a language is chosen; it was built at the
start and hidden, so showing it created nothing, and a window refit is
asked for when widgets are created. The window kept its earlier size and
the new frame sat below the bottom edge, unreachable. Showing a hidden
widget now asks for the refit, on the same short fuse as switching a
notebook tab. Hiding one does not: shrinking a window under the user is
the flicker removed last week. Also observed on that page, and recorded
rather than fixed: content beyond the window that is not inside a scroller
does not scroll, the case the window-sizing item had marked as not yet
seen.

**The same page under tkinter had no title, no code, and a list that did
nothing when clicked.** Fix awaiting verification. Two faults, neither
new. The title and code frames were created with `gridwait` inherited
from a shared defaults dict, and nothing ever placed them; the title is
placed outright now and the code frame when a code exists. And the
tkinter ListBox kept its list of values only from the constructor's
option list, so a list filled afterwards with `insert()` — this page, the
alphabet comparison, the sound settings — raised IndexError inside Tk's
callback on every click, leaving the row highlighted and nothing else
done. `insert`/`delete` now keep values and rows in step, as the webview
list already did, and a selection falls back to the row's text if they
ever disagree.

**Changing database hides the page that asked.** Fix awaiting
verification. The change-database action hid the current task, which is
None when the request comes from the task chooser itself — so the LIFT
chooser opened over a visible task list, and on return the code tried to
re-show None. It hides the chooser in that case, and shows it again if no
new database was chosen.

**The record button stops when your finger comes off it, either way.** Fix
awaiting verification. Under the webview backend a mouse release is `click`
(needed so one click on the second-form combo stopped also activating the
label it uncovered), and `click` needs press and release on the same
element — so pressing Record, drifting off the button and releasing never
ran the stop, and the recording did not end. Kent: the metaphor is "finger
off the button", which includes off=up and off=sideways. Press-and-hold is
now one shared idiom, `composites.hold`, which binds press, release AND
leave, and runs the stop exactly once and only after a start (tkinter's
grab still delivers the release after a slide-off; two stops would have
built two play/delete pairs). Found in passing: the tkinter tooltip bound
`<Leave>` on its widget with a bare `bind`, and re-bound it wholesale
whenever the tip showed, wiping any `<Leave>` binding the widget's owner
had made. It binds additively now. Headless tests in
`tests/test_hold_binding.py`.

# Version 1.15.31

**The progress board shows which slice you are on again.** Fixed (Kent:
"current cell operation looks good"). The board marks the current
profile × check cell with the theme's active background, and has done all
along — `StatusFrame.activate_cell` is backend-neutral code that reads the
cell's colour and writes it back:

    cell.inactive_background = cell['background']
    cell.configure(background=cell['activebackground'])

Under tkinter that works because Tk keeps a value for every option of every
widget, from its own defaults and the theme. The webview backend knew only
what a caller had passed, so both reads answered `''` — and writing `''`
back CLEARS the inline style rather than setting one. The marker was
therefore doing nothing, silently, on a page where three different markers
are supposed to be distinguishable.

Three fixes in the option layer, leaving the board's own code alone:

- an option read falls back to the THEME for the options a theme defines,
  so asking a widget for a colour it was never given answers what tkinter
  would answer;
- `command` is readable, because `activate_cell` stores it and
  `deactivate_cell` puts it back — answering `''` there would have made the
  restore install nothing and left the cell permanently unclickable;
- `configure(command=…)` rebinds instead of being discarded for not being
  serialisable, and REPLACES the handler rather than adding a second one.
  So the current cell is inert while it is current, and clickable again when
  it is not.

**Windows know what they cover, separately from what owns them.** Fix
awaiting verification. A window's parent was carrying two unrelated jobs:
supplying its theme and root, and being the thing it covers — what closing
returns to. Those are now separate facts, which matters because the second
is the only window relationship a Wayland compositor will accept
(`xdg_toplevel.set_parent`), and the first belongs to the root.

A window closing with nothing underneath it now shows the task list. That
case previously left the screen empty and was noticed afterwards by two
safety nets, at 15 and 25 seconds; giving the close path an answer removes
the case rather than watching for it. The run window also declares itself
modal on its task, completing chooser ← task ← run window.

The immediate benefit is that a task no longer REQUIRES the chooser to have
a window in order to exist, which was the one thing preventing the chooser's
selection logic — none of which touches a widget — from running without its
UI. See the modal-window-stack item.

# Version 1.15.30

**One surface says what is happening, instead of screens flashing past.**
A 20fps recording of opening one sort task counted six distinct states
before the page appeared — an empty fullscreen window, an unthemed grey
flash, a dimmed window, a small wait dialog, and **two intervals with
nothing on screen at all**, the longer of them 3.6 seconds. Kent: "much
more than the presence of the bar, I'm concerned with the flashing of
screens."

Four changes, from the outside in:

- **A run window is reused, not destroyed and rebuilt.** Every page load
  built one fullscreen window for the flow that needed somewhere to work,
  then built a second and threw the first away unused. Fixed; the rule
  already existed one class up for the slice loop ("never destroy+recreate
  the kiosk-fullscreen window per slice") and is now applied where the churn
  came from.
- **The wait lives ON the page** under the webview backend, instead of
  raising a separate dialog over it. It covers the content area, carries the
  message and a progress bar, shows the app's card image, and is cleared
  when the wait ends, when the page is rebuilt, or when the window quits —
  with a timeout that removes it and says so, because a cover nobody clears
  is indistinguishable from a hung app. tkinter keeps the dialog: it has no
  cheap overlay, and painting during a build is where its known deadlocks
  live. The two backends now differ in form and agree in intent.
- **The wait is raised BEFORE the outgoing page is hidden.** Both blank
  intervals were the same ordering fault — the task window was withdrawn
  while the run window was still hidden, so nothing was on screen until
  something later revealed it. That also makes the long-standing
  "reveal something, anything" safety net unnecessary on this path rather
  than merely load-bearing.
- **One window, a stack of claims.** Two flows can want the shared wait at
  once (see below), so it records who raised it: a flow releasing a claim
  that is not the top one leaves the window up for whoever is using it,
  releasing the top one hands back to whoever is still waiting, and each
  flow reveals only the page it asked to reveal. A handover is logged as a
  fault to chase, not as normal operation.

**Work stops when its task closes.** The guard that was supposed to stop a
long build after the user navigates away asked whether its WINDOW still
existed — reliable under tkinter, where closing a window destroys it, and
wrong here, where windows are hidden and reused. Worse, it assumed the
click that closed the task was serviced *inside* the loop that was asking,
which is true of tkinter's single event loop and false of pywebview, where
every page event arrives on its own thread: two task flows simply run side
by side. So the affix catalogue went on loading while an unrelated task
started, and announced itself over it.

Being finished is now a fact a task records rather than something deduced
from a window, and the loops ask the task. Kent's report — "the parser work
shouldn't be continuing AFTER another unrelated task is already started" —
is what this is, and the guard now fires: *"affix catalog: the window closed
part way through loading (at 93%)"*.

The concurrency itself is filed as its own item
(the concurrent-webview-flows item), since it produced the JS-queue
overtaking and the two-concurrent-audio-streams faults earlier in the day
and was fixed as a one-off both times.

**Also**

- Progress bars appeared on neither wait surface after the first one built:
  `activate` hides the bar so a wait that never reports has none, and
  `progress()` only re-showed it the first time the bar was created. Both
  implementations had the same one-line omission.
- The default wait message was resolved at import time, where `_()` runs
  before the live translator is installed — it would have been English for
  the session whatever interface language was chosen.

# Version 1.15.29

**Windows keep the size they are given.** Under the webview backend on
Wayland, a window fitted to its content shrank the moment focus moved
elsewhere — losing exactly 52x89 pixels every time, cropping the page and
flashing as it went. Fixed (Kent: "window flashing resize looks fixed").

It was ours, and it was a units error. `resize()` asks in CLIENT pixels and
works. The two calls that make a size survive the next configure event — the
window's default size and its minimum-size hint — are answered in FRAME
pixels under client-side decorations, and were being handed the client
figure. So the window settled on that number as a frame, and the page came
out one window-decoration short. The minimum is now asked for in frame
units, measured per window from the toolkit rather than assumed.

Three earlier readings of this are worth recording as wrong, because all
three came from measuring the page and never the frame: that the compositor
was answering with the window's created size; that something below the app
clamped to 800x600; and that the decorations were growing into a frame that
stayed put. The app's own note had the arithmetic in it for three days — "a
window with a 998x770 request was configured to 946x681" — without anyone
doing the subtraction. 998-946 is 52; 770-681 is 89.

Two diagnostics came out of it and are staying:

- `--log-resizes` reports every resize sample, with the native frame and
  client boxes and the gap between them. The ordinary report is debounced,
  so it shows where a window settled and nothing of how it got there; four
  such samples are what produced the third wrong reading.
- `--no-frame-inset` asks in client units again, to measure against.

**Switching a notebook tab asks the window to re-fit.** Every refit in the
webview backend is triggered by a widget being created, and a tab switch
creates nothing — so the chooser's tabs were all measured against whichever
one happened to be showing, and selecting a fuller tab left its content
cropped off the right and bottom edges with no way to reach it. Fixed
(Kent: "notebook tag = size change fixed").

Both paths ask, and the second is the one that hides: the page reports a tab
change only for a USER click, while a programmatic `select()` deliberately
does not notify — and selecting the starting tab programmatically is exactly
what the chooser does, so a fix on the click path alone would have left the
startup case cropped.

**Exit on a run window no longer hangs the app** — it returns to the task,
as it does under tkinter. Fixed (Kent: "it's now coming back to task"). It
looked like the app closing, and was reported as exactly that; the log said
otherwise, since no quit was ever requested. Two faults on one path, both
webview-only.

The first is a **hang**. Around thirty places in the app wait on a *canary
widget* inside a window rather than on the window, because that widget's
destruction is the signal that a page has finished. Destroying a widget
released those waits correctly; quitting a window did not — it released only
the waits on the window itself and then hid it, and hiding is not
destroying. So the sort flow stayed blocked on a canary inside the closed
window, forever. tkinter never had this, because destroying a window
destroys everything in it. `wait_window` now also refuses to park inside a
window that has already quit, so a flow arriving late cannot re-create the
same hang.

The second is that **nothing took the screen**. tkinter's window-close
reveals the parent window; the webview backend had only the other half of
that method, so closing a child hid it and showed nothing. Since a run
window is handed over with its task window already withdrawn, that left an
empty screen. Revealed now with tkinter's three guards rather than a bare
reveal — a wait already covering the screen is left to do it, an empty
parent is reported and stays hidden, and only a parent with content is
shown — because revealing unconditionally produces the empty page whose
only control is Exit.

Found from a faulthandler dump.

**Simplified, not fixed:** the decoration measurement no longer calls
`gdk_window_get_frame_extents()`, whose rectangle is a caller-allocated
out-parameter in C, and reads the same number off the GdkWindow directly
instead. The only thing given up is the window's on-screen position, which
Wayland does not report anyway. This was briefly believed to explain a
segfault when the app is asked for a stack dump; it does not — that remains
unexplained and is tracked in the webview window-sizing item.

**Pages fit the window again: the double scroll is gone.** Fixed (Kent:
"now it's on page"). The sort page had two scrollbars — one for the page and
another for the word list inside it — plus an empty band below the list and
an Exit button about 1150px below the bottom of the screen. One fault, four
parts, all in the webview backend's translation of tkinter's grid.

- **`grid_rowconfigure`/`grid_columnconfigure` were bare `pass`**, with the
  comment "CSS Grid handles this automatically". They don't: `weight=1`
  means "this track takes the space left over", and a CSS Grid track is
  content-sized by default. Every weight in the app was accepted and
  discarded. They now emit real tracks.
- **A weighted row must be able to SHRINK.** Stating the track as
  `minmax(auto, Nfr)` looks equivalent to `Nfr` and is not: an `auto` floor
  means the row can never go below its content, so the weight has nothing
  to give away. `minmax(0, Nfr)` is both correct and the faithful reading of
  tkinter, whose grid shrinks its rows when the master is too small — where
  CSS Grid overflows instead. That difference is why the page grew rather
  than squeezing, and it is worth remembering generally.
- **The document needs a definite height** for any of it to resolve: a
  percentage of `auto` is not a constraint, so the whole chain from `html`
  down was indefinite. Released again while a window measures itself.
- **Two rows nobody weighted**, and these were the actual break: a page's
  content sits at row 1 of the window's outer frame, inside row 1 of the
  window, and neither was ever weighted. So every page overflowed its window
  before any of its own layout was consulted. tkinter weights one of the two
  and gets away with the other because Tk shrinks.

**Kiosk pages are born fullscreen** instead of being created at 800x600 and
fullscreened afterwards. Fixed (Kent: "better"). A 20fps recording of one
page load showed the cost: the run window appeared decorated at its creation
size, was resized four times as content arrived, and only then went
fullscreen — about 1.4 seconds of watching a window become correct. The
fullscreen request could not arrive any sooner, because pywebview defers it
until the page has loaded (visible in the log as `replaying deferred [...,
'toggle_fullscreen']`). A window created at the size it is going to be has
nothing to defer and nothing to change.

`getrunwindow` says `kiosk=True` and both backends honour it — under webview
as `create_window(fullscreen=True)`, under tkinter as the `-fullscreen`
attribute at the end of construction. The later `takekioskscreen()` call
stays: it is the fallback for a pywebview without `fullscreen=`, and it is
what binds Escape as the way out.

**And kiosk pages are centred again** (Kent: "centered now"). A page sat
hard against the left of a fullscreen window with the spare width beside it.
tkinter centres by weighting the empty spacer columns either side of the
content — not the content column itself — and only the latter would stretch
a page, so skipping the whole axis was one confusion too many. The spacers
carry the weight now, which leaves every page its own width.

Rows 0 and 2 stay unweighted, deliberately parting from tkinter: weighting
them would centre vertically too, and a kiosk page wants its list to use the
full height rather than sit in a band in the middle. tkinter can centre both
ways because Tk shrinks its tracks under pressure; CSS Grid overflows.
Neither change costs anything on a window fitted to its content — with no
leftover space, a spacer track resolves to zero.

Found with a new `--log-heights` switch, which reports the ancestor chain of
every scroller on a page — authored and computed height, max-height,
`grid-template-rows`, `align-content` — because a page with a double scroll
says the chain broke without saying where.

**Also:** `grid_size()` now counts spans instead of reporting `max(row) + 1`,
so a frame holding one widget with `rowspan=4` no longer reports a one-row
grid. `nrows()` is the consumer that matters — it is how the app finds the
row after everything, and too small a number puts the next widget on top of
existing content. `.grid()` as a method also normalises `colspan`/`r`/`c`
now, as the constructor always did.

# Version 1.15.28

**Nine windows gone from the status lines and the sound page.** Every value
on a task page's prose lines is now edited where it stands. Clicking
"Studying Kent's English" opens a chooser on the word itself instead of
raising a window; the same for the interface language, both gloss languages,
both second-form fields, the two parse levels and the sense being parsed.

Two of those replaced more than one window each:

- **the second form field** replaced THREE — pick from the database's
  fields, "other" for the defaults, "custom" to type a name. An editable
  combo is all three at once.
- **the sense picker** replaced TWO, and removed a workaround with them.
  Picking a sense asked "What letter does your sense start with?" over
  first-letter buckets and then listed that bucket's senses; the buckets
  were never the user's question, they existed because a flat list of every
  sense is too long to show as buttons. A field you can type into narrows
  the list directly, which is what the letters were approximating.

Along the way, three distinctions that the one-window-per-value shape had
been hiding:

- **Typing and choosing are different events.** The page reported both as
  `select`, so a field that closes when you pick a value closed on the first
  KEYSTROKE — you could not type a second character. Typing reports as
  `typed` now: the variable still tracks the text and the list still
  narrows, but only a pick runs the command.
- **Typing and inventing are different permissions.** The sense field is
  editable so it can be SEARCHED, but its codes are sense objects: a typed
  string matching nothing is a search that found nothing, not a new sense.
  The second form field is the opposite — its code IS the name. `editable`
  and `allow_new` are separate.
- **Prose and columns want opposite layout.** A settings page shares grid
  columns so names line up across rows; a sentence must not, or "Using" sits
  an inch from the language it names. Same composite, two modes — container,
  anchor and reserved width all differ.

**A caught exception is as invisible as a dropped option.** Every setter a
line can now drive took `(choice, window)` and closed that window as its
last act, so calling one with a single argument raised `TypeError` inside
`on_commit`, which is caught and logged. The value changed on screen and
nothing was saved — the second gloss language went on reading "just use
Kent's English" because `setglosslang2` had never run. They all take
`window=None` now.

**Windows on Wayland: we stop fighting the compositor.** A window does not
keep the size the fit gives it — the compositor re-configures a toplevel on
almost any focus change. Four mechanisms were tried and all are declined:
`move()` (forbidden by xdg-shell, and the attempt costs the window its
size), the default size, a widget minimum, and geometry hints with
`MIN_SIZE` (the call a compositor is obliged to respect). Correcting it
afterwards works and flickers on every click.

So the size is no longer put back: the window ends up a little smaller than
asked, the page scrolls, and everything stays reachable — step 3 of the
app's own layout order. `--keep-window-size` restores the correction.
Research found a candidate cause that is NOT ours — a GTK theme whose
`:backdrop` rules change window geometry, which would make this GTK's own
recalculation rather than the compositor's refusal — and `--gtk-theme=` is
the test for it. See the webview window-sizing item.

**The parser's load was a debug `print()`.** `getfromlift` yields a
percentage for every inflection-class trait in the file, and each one was
printed to stdout. Under `python -u` that is one unbuffered write syscall
per yield, thousands of them, each rendered by the terminal, with nothing
consuming the output. A caller can now pass `progress=` and drive the
"Loading Affixes" bar with it instead.

**Also fixed**

- A readonly combo box was a `<select>`, and a `<select>` fires `change`
  only when the value DIFFERS — so picking the option already selected
  reported nothing at all, and a field that closes on selection could not be
  closed by choosing what it already had. There is no native event meaning
  "the user chose this". Our own dropdown reports every click, so both
  states use it; `readOnly` is the only difference. It also needed a
  dropdown arrow drawn, since a readonly text box without one reads as
  somewhere to type.
- The two backends hand a combo box's command different things: webview the
  picked string, tkinter a `<<ComboboxSelected>>` Event. Trusting the
  argument put "<Event …>" in the field; reading the textvariable instead
  was one selection BEHIND, because ttk fires the event before that write
  lands. The widget's own `get()` is the only thing current at event time.
- `width` was dropped for every widget type but three. `case 'label'` in
  widgets.js never read it, so a label asked to reserve a width silently
  didn't — which is why two attempts at stopping a settings column resizing
  changed nothing.
- Two concurrent PortAudio streams on one device: changing the microphone
  records ~2s synchronously and the clicks arriving during it queue rather
  than being dropped. Guarded at both doors and, now, at the audio layer's
  own entry points (`check`, `resolve_cards`, `verify_fs` hold a re-entrant
  lock — re-entrant because they call each other).
- The settings window's dedup could not see a window still being BUILT:
  `self.soundsettingswindow` is assigned once the constructor returns, and
  the constructor runs a rate check first. Hence "flash open, then open it
  again", which was also producing the double rate check.

# Version 1.15.27

**Settings values are edited where they are, not in a window each.** Four
windows are gone from Sound Card Settings — Select Input Sound Card, Select
Output Sound Card, Select Audio Format, Select Sampling Frequency — each of
which was a title bar, a prompt and a list of buttons wrapped around a single
value. A row now reads `Rate: 192khz`, and clicking the value turns it into a
chooser in place. First delivery on the settings-prompts-in-one-window item,
which Kent moved to the top of the agenda for this.

The idiom behind it is now `frontend/composites.py` rather than a sixth copy
of itself. The alphabet chart and the comparison booklet had written
click-to-edit out five times with their own `edit_x`/`save_x` pairs, and
`gallery.py` had a sixth to have something to test; the gallery now calls the
shared one, so the harness exercises what the app runs. It is built around
the three kinds of field Kent named, because getting the kind wrong is how a
prompt ends up unable to express the answer:

| Kind | Control | Example |
|---|---|---|
| An absolute list | readonly combo (`choice_field`) | the sound card; typing would offer a rate the hardware refuses |
| Entry with typing | `entry_field` | the analysis language name |
| Previous values, but a new one allowed | editable combo (`history_field`) | **replaces two windows**: a readonly list cannot say "something else", so the app asks twice |

- **Picking is answering.** A list has nothing to confirm, so the pick-only
  fields commit on selection and carry no OK button; only the kinds that
  accept typing keep one.
- **One field open at a time.** Opening a field commits whatever else was
  open, so a page cannot accumulate editors — it was ending up as a column of
  open combo boxes with no labels left to read.
- **A readonly combobox is our own dropdown now, not a `<select>`.** A
  `<select>` fires `change` only when the value DIFFERS: picking the option
  already selected fires nothing at all, so a field that closes on selection
  could not be closed by picking the value it already had. There is no native
  event meaning "the user chose this".

**A fit that measured the window it was computing.** Every display cap in
`grid.css` was in `vw`/`vh` — the viewport, which for these windows is the
thing being sized to the content. So the measured content size was a function
of the window size, and `fit_to_content` computed a window from a number that
changed as a result: the Add-and-Parse page walked 654x605 → 1043 → 1282x707
over three fits and was cropped at every step, and a double-click re-fit of
the SAME page with no rebuild moved its right edge 966 → 1132. Each cap is now
a variable that is viewport-relative while the page is READ (so prose wraps
into whatever window it got, and nothing is cropped) and screen-relative for
the duration of a fit (so the measurement holds still). Two fits of the same
page now report the same numbers.

- `.wv-scrolling-frame` capped at `60vh`, which in a window sized to its own
  content threw away 40% of that window and scrolled anyway — the Sound Card
  Settings page cut its record button at ~450 of a 700px content area with
  240px of empty field below it. Bounded by its own box now.
- The fit log names the widest LEAF, not the outermost frame. `>` meant a
  parent and the child pushing it out tied and the parent won on document
  order, so four rounds of this item read `widest DIV.wv-widget wv-frame` and
  learned nothing.

**Two context menus that would not go away, one bug each.**

- tkinter's released the grab immediately after `tk_popup` ("don't do Tk
  redundant grab") — and that grab IS what dismisses the menu, so it sat there
  after the user had chosen and they clicked again. Already found and fixed
  once in the OTHER context menu: `sort_ui.py:179` carries the whole
  explanation and names this implementation as the one still doing it.
- webview's dismissed on `click`, and **a right-click never fires `click`** —
  it fires `contextmenu` — so a second menu appeared on top of the first with
  both left on screen. Dismisses on `mousedown`/`contextmenu` now, and
  `tk_popup` removes any previous element rather than orphaning it in the DOM.

**Two concurrent PortAudio streams on one device.** Changing the microphone
records ~2s synchronously, and the clicks that arrive during it queue rather
than being dropped — so under webview, where they arrive on the JS bridge's
thread, a second measurement could start while the first still held the
device. It became reachable because the UI got quicker, not because the audio
changed: switching cards used to cost a window open and close, and is now two
clicks. Guarded process-wide, and a click arriving mid-measurement is skipped
rather than queued.

The settings window's own dedup had the same door open from the other side:
`self.soundsettingswindow` is only assigned once the constructor RETURNS, so
for the whole of a build a second click saw no window to reuse — and each
click runs a rate check before building. `_configure_sound` now refuses
re-entry.

**Also fixed**

- `updateProp('text')` used `textContent`, which replaces every child — so
  setting the text on a widget carrying a picture DELETED the picture. The two
  cycle buttons on the sort page differed only in that one has its text
  reassigned after construction; that is why the same image drew on one and
  not the other.
- A `Button` built with `text=<Variable>` resolved it once and never tracked
  it, so the sort page's member count was whatever it happened to be at build
  time. `Label` has traced it for a while.
- `compound` arriving after `image` re-read the class it had just written and
  kept the default, stacking every sort row's picture above its word.
- `_applyGrid` tested `if (opts.ipadx)`, so **0 was read as "not asked"** and
  a caller asking for no padding got the stylesheet's. Python now sends those
  keys only when a caller asks, and `updateProp` handles them at all — it had
  no case for `padx`/`pady`/`ipadx`/`ipady`/`borderwidth` and no `default:`,
  so they were accepted and dropped. There is a `default:` now, which warns
  once per unknown option name.
- A widget could be evaluated in the page BEFORE its own parent: `_wv_loaded`
  and `_started` were set before their queues were drained, so anything built
  in the gap overtook the backlog and landed with nothing to attach to. That
  is the orphaned sort group that laid itself out against the page.
- A disabled control ignores its `bind()` handlers too, not just its command.
  `state='disabled'` stops a button's command but not a binding, in Tk as in
  the browser, so the greyed-out cycle button went on cycling on right-click.
- Tooltips: one per page rather than one per widget (several could be on
  screen at once), `position: fixed` so they sit on their widget on a scrolled
  page, and state-aware text — a disabled control no longer advertises what it
  refuses to do.

**Not fixed, and recorded as such**: a window on native Wayland does not keep
the size the fit gives it — the compositor re-configures a toplevel on almost
any click and GTK answers from the size the window was CREATED with, because
`resize()` is one-shot. Putting the size back afterwards works but flickers;
`set_default_size` was tried and does not hold; `move()` cannot work there at
all (xdg-shell has no toplevel positioning, by design) and is no longer
attempted. See the webview window-sizing item. Relatedly, the app has died
silently several times with no traceback, no signal and no shell message; two
concurrent-stream doors are now shut, but the cause is not established.

# Version 1.15.26

**The sort and macrosort pages work under webview, and one wrong keyword was
most of what was wrong.** `presenttosort` calls
`wait_window(window=self.sortitem)`; tkinter's parameter is `window`, this
backend's was `widget`, so the call raised, the loop caught it as "sort item
gone", and ran through every word without ever waiting. Three separate
symptoms, chased for most of a session, were all that:

* **no presented word** — the sort finished instantly, so the page you were
  left looking at was the FINISHED sort with nothing to present;
* **two presenters at once** — one sortitem built per word, all in the same
  cell;
* **a group's select button drawn full-width across the top of the page**,
  with the row it belonged to left showing a count and tag and no word.

A signature that differs only by a parameter NAME is the hardest port gap to
see: the call site reads correctly, the method exists, and the failure
surfaces as a caught exception three frames away. Both names are accepted
now.

Six more of the same family, each found in one log line and each previously
swallowed by its caller's `try/except` — so the page built WITHOUT the thing
and said so in a line naming the symptom rather than the cause:

| missing | what it cost |
|---|---|
| `drive_work` on Toplevel (it was on Root only) | `sorting_engine.py:666` calls it on the safe window, which is never the root — a sort check raised "PORT GAP" and stopped |
| `wrap_to_container(targets_parent=…)` | the sort page raised mid-build; a no-op that cannot be CALLED is not a no-op. `**kwargs` now, so a signature tkinter grows later is accepted rather than fatal |
| `master` on any widget | the scroll re-arm failed |
| `_root()` on any widget | the right-click menu was skipped |
| `_configure_interior` / `_do_configure_interior` | `SortButtonFrame.reflow` failed; needed on the BASE widget, since the caller holds a plain Frame as often as a scroller |
| `tk.call('tk','windowingsystem')` | the Aqua probe raised, so on macOS the context menu had no binding at all. Shimmed to answer that one question and to RAISE for any other Tcl call, rather than return None and make every future Tcl-shaped question silently wrong |

Also on those pages: the member count now draws INSIDE the cycle icon
(`compound='center'` is a stack, not a direction, and was the one compound
value flex could not express); the profile tag marks the checked position
again (`theme.css` had a class for every tkinter font except `bold` and
`boldunderline` — the two that exist only to mark part of a string); glyph
buttons take the full row height; an `image=…, text=''` widget is drawn as
an image rather than wrapped in a compound container it has no use for; and
the wait window builds its text in the CENTRED frame with the card image
tkinter has always shown, with its progress bar under the content instead of
in the outer left column.

New diagnostics, because four of the above were found by measurement after
being mis-read from screenshots: the fit probe reports the widest and
tallest elements by name, how many images have yet to decode, and any widget
drawn ABOVE OR LEFT of its own parent; a widget that asks for an image and
gets nothing says so; and `createWidget`'s orphan fallback reports to the
log rather than to a console nobody has open.

# Version 1.15.25

**Kiosk is for run windows only — and giving task windows their dressing
back uncovered a crash.** A task's FRONT page (its title, status lines and
start button) was taking the whole display to show half a dozen widgets in
the top-left corner. `TaskDressing.__init__` kiosked every task window, with
one exception carved out for the chooser last week; the rule is about which
KIND of window, not which task, so the run window `getrunwindow()` creates
still kiosks itself and nothing else does. Kiosk pages also centre their
content now, which tkinter has always done (`Window.post_tk_init` weights
rows and columns 0 and 2) and webview did not.

Three things that had been unreachable while those windows had no close box:

* **Closing a window SEGFAULTED the app** (`apport … -s11`). Every window's
  close box went to pywebview's own close, which DESTROYS the window, and
  destroying one mid-teardown is the crash documented in
  `_close_native_window`. tkinter has wired `WM_DELETE_WINDOW → on_quit` in
  one line since forever; this backend wired it only at three call sites.
* **`on_quit` never escalated for the main window.** tkinter:
  `if (to_root or getattr(self,'ismainwindow',False))`. Webview checked only
  `to_root`, so quitting the main window closed one window and left the app
  running with nothing visible.
* **`protocol()` added handlers instead of replacing them**, so a page
  setting its own close behaviour (the alphabet chart hands it to `gettask`)
  would have left both running.

**Windows fit their content, and nothing is clipped.** The fit computation
was broadly right and essentially unreachable — it ran at page load, before
any page has content, and on release-from-fullscreen. It now also runs when
content is built or rebuilt (asked for by the base widget, so no page can
forget), on reveal, and on a double-click from any window state. Four
distinct faults were in the way, each found from one log line after four
rounds of inferring from screenshots:

| fault | effect |
|---|---|
| `_FIT_MIN` clamped UP to | a fit on a bare page resized the window to the 420x260 floor — the chooser was left there holding a notebook of task buttons |
| hidden windows measured | `gettask` rebuilds the chooser while it is withdrawn, so every refit landed where nothing could be measured |
| undecoded images count as nothing | an `<img>` with no intrinsic size yet contributes no height, so a page with a card image measured short and grew past its window afterwards |
| a JS exception in the probe | `evaluate_js` waits for a result that never comes, so the fit's thread parked and the log showed "fit requested" with no outcome |

The measurement STILL under-reports by 227x95 on one page, so the clipping
is fixed by not trusting it: `_grow_if_overflowing` asks the DISPLAYED page
whether `scrollWidth > clientWidth` and grows by the shortfall, at most
three times, capped at the screen. The fit predicts; that verifies. The
discrepancy is recorded in the item rather than papered over.

Also: windows are born in the theme's colour and (where the compositor
allows positioning) off-screen rather than visible, so the startup no longer
flashes a grey window over the splash; the document starts transparent so
the window's own colour shows until the theme arrives; the debug window
badge moved to the bottom-left, out from under the Tasks button; and
`frontend/gallery.py` gained a Composites tab for the app's click-to-edit
idiom — label ↔ entry, ↔ list box, ↔ editable combobox — which is written
out five times in the alphabet pages and is a class nowhere.

# Version 1.15.24

**The LIFT load, 4.2 s → ~2.3 s, and the biggest piece of it was not a
comprehension.** Measured on Kent's Demo_en (1700 entries), same machine
throughout, by the boot profile plus new per-step timing in
`init_post_analang`:

| where | was | what it was doing |
|---|---|---|
| `Sense.getglosses` → `file.getfilesofdirectory` | **~2.2 s** | looked for a matching picture for EVERY sense, and `Path(dir).glob()` re-reads the directory each call — so `images/toselect/` was read once per sense and all ~1705 names fnmatched each time (2.9 M fnmatch calls) |
| `slicebylx`, `slicebylc`, `slicebypl` | ~1 s | keyed on one text per ENTRY rather than per distinct text, so every entry was rescanned once per entry: n² calls of `textvaluebylang` |
| `slicebyerror` | — | built the key set, then rescanned all senses once per key, re-evaluating two working properties each time |
| `fill_db_images`, `Exporter.report` | — | `.index()` to report progress — a full scan to find the item the loop had just handed over, and wrong on duplicates besides (`.index` returns the first match, so equal senses reported the same percentage and the bar stalled) |

The picture lookup took two rounds, and the first felt like the whole
answer: caching the directory listing removed the syscalls and left the
SCAN, which was the cost. Both patterns are anchored (`"{n}_{glosses}*"` is
a prefix, `"*_{glosses}"` a suffix), so a sorted index and a bisect replace
the scan. `getfilesofdirectory_cached` is deliberately separate from the
shared helper: other callers glob directories the app is writing to while it
runs, and a cache would hand them a stale answer.

New: **`tests/manual/rescan_sweep.py`**, which finds this shape by AST
rather than by reading — five rules, and its own first version printed 207
candidates (a broken tool, not a broken codebase) before the rules were
tightened to 77. And **`--profile-load`**, which profiles the LIFT load and
named the picture lookup in one run after per-step timing had narrowed it to
one function.

`io_put/lift.py::init_post_analang` carries temporary per-step timing
(`DIAG-liftload`), as `langtags.Languages.__init__` does; both come out when
the rescan-instead-of-grouping item closes.

**Nine webview faults, found by building one page that both backends draw.**
`frontend/gallery.py` (`python -m frontend.gallery [--webview]`) builds every
widget the five `ui_tkinter` testapps build, through `from frontend import
ui`, so running it twice makes any difference a backend difference rather
than a test difference. Roughly a third of what it surfaced was wrong in the
*gallery*, each time caught by the tkinter control disagreeing.

**Fixed and confirmed** (Kent, GTK, 2026-09-14):

| what | was |
|---|---|
| anchor, all nine positions | every cell was exactly as big as its text, so nothing could move in it — twice, first from `ipady` (which is padding, outside the content box) and then from a `"\n\n\n"` spacer (four lines in tkinter, nothing in a page: HTML collapses whitespace) |
| `sticky`, all four | same flaw, plus the border was on the cell and not on the label, so a stretched label and an unstretched one were both invisible boxes |
| drop events reaching the program | the gallery wired no drop handler at all and reported "(no drop yet)" from a label nothing could change |
| drag feedback under Qt | the ghost was the *engine's*: WebKitGTK drags a translucent snapshot, QtWebEngine draws nothing, so the same page looked alive on one engine and dead on the other. Feedback is now the stylesheet's — dashed outline on what is being dragged, solid on what it is over |
| an editable combobox — pick from the list OR type something that is not on it | `state` was ignored entirely, so there was no such control. Built on a `<datalist>` first, which **filters its suggestions by what is already in the field** — a combobox holding "choice 1" offered exactly one choice — so the dropdown is now ours: everything on open, narrowed as you type. Two things had to be fixed underneath it: `Combobox` never tracked its textvariable (read once at construction), and `focus_set` called `.focus()` on the widget element, which for a wrapper is not focusable — so the field never focused and its list never opened |

**Also fixed, and checked on the gallery's Controls and Text tabs the same
day:**

* **A list box's selection never reached Python.** `ListBox.insert` filled the
  display list and never `choices`, and `_on_select` guards on
  `0 <= idx < len(self.choices)` — so every pick was rejected, for the life of
  every list. The page highlighted the rows locally, which is exactly what a
  working list looks like.
* **`selectmode='extended'` behaved as `multiple`.** The page was told only
  "is this multiple?", so a plain click toggled instead of replacing and a
  selection could never be narrowed back down. All four tkinter modes now
  reach the page: plain click replaces, shift extends a run, ctrl/cmd toggles.
* **Option descriptions dropped from list rows** — tkinter folds them into the
  text (`"Name (12)"`, usually an item count); the webview copy of
  `regularize_choice` stopped one step short, so the same options read
  differently in a list than in a button frame on the same page.
* **The list callback got the last-clicked row** where tkinter passes the
  first selected (`choices[sel[0]]`).
* **`RadioButtonFrame` built nothing at all** — `optionlist` and `variable`
  popped and discarded, leaving an empty Frame. `ui_shell.py:4252` builds one.
* **`SearchableComboBox` was `pass`**, i.e. a plain combobox wearing the name
  of a searchable one. It raises now, as tkinter's does.
* **`Combobox(state=…)` was ignored.** ttk's `normal` (its default) is
  typeable — a value that is not in the list — and `readonly` is not. Asking
  for `state='normal'` now builds an `<input>` with a `<datalist>`, which also
  filters as you type; `readonly`/`disabled`/absent keep the `<select>`.
  Keeping `<select>` as the default diverges from ttk deliberately: it is the
  better control for the app's one call site (`tasks.py:1119`), and
  `<datalist>` support in WebKitGTK cannot be relied on.
* **The drag source's `dnd_end` was never called** under webview — the page's
  `dragend` was answered inline, so any override was dead code there. The
  target it landed on is now passed, as tkinter passes it.

Gallery itself: drop reporting, radio rows for `selectmode` and combobox
`state` that rebuild the widget, click reporting on the scrolling button
frame and list box, and a progress sweep that announces its reset and prints
the *commanded* value (the old one commanded 0 while the bars rested at 33
and 66, under a CSS transition four times longer than its step — so it drew a
slow fall that reversed, and never showed the sweep it claimed to).

# Version 1.15.23

**Boot to the task chooser: 53 seconds → 10.1.** Forty-two of those seconds
were three functions rescanning a list where a set or a grouping was wanted;
all three are now one pass. The LIFT XML parse they surround takes 0.1 s.

Measured on Kent's logs, same machine and project throughout: **53.0 s →
20.6 s → 10.1 s** as the three landed.

| where | was | shape |
|---|---|---|
| `LiftXML.getsensefieldnames` | **32.6 s** → 6 ms | grouping by rescanning |
| `langtags.dict_by` | **5.05 s**, called twice ≈ 8.9 s | grouping by rescanning |
| `TaskChooser.getcawlmissing` | **4.6 s** | `not in` against a list |

None of them raised, none logged, and all three were *correct* — so every
test passed and the slowness got attributed to the LIFT parse, to Tk, or to
the machine. They were found by timing, and two attempts to find the third
by reading guessed wrong before per-step timing named it in one run. Pattern
and the remaining sweep: the rescan-instead-of-grouping item.

`langtags.dict_by` grouped `iso.list` by running its outer loop over each of
~9582 distinct codes and rescanning all ~9582 entries for each — about 92
million iterations. `getcawlmissing` did 1700 lookups against a list of
~1700 (guarded on `str`, because if that value is ever a single string then
`in` means substring and a set would silently change which CAWL slots count
as missing).

## The first and largest: `getsensefieldnames`

`LiftXML.getsensefieldnames` builds the inventory of which field names carry
data in which language. Its dict comprehension had the loops inside out: the
**outer** loops ran over every `(sense, field, language)` triple — thousands
of them — and for each one the inner set rescanned every sense and every
field. Each triple sharing a language recomputed the identical set and
overwrote it, and the whole thing produced five keys. `getfieldnames`
immediately above has the right shape by accident: its outer loop is the ~11
languages, not the data.

Measured on Kent's log (2026-09-14), 1700 senses: **32.6 s**, ~19 ms per
sense — against **0.1 s** for the LIFT XML parse that precedes it. Now one
pass, 6 ms.

This is the cost that made every architectural option look bad: a webview
child that loads the project was unthinkable at 53 s a page. It is also,
almost certainly, a good part of why the app has felt slow generally — it is
on the load path for every project, in every mode, on every platform.

One behaviour preserved deliberately: the old outer loop did not test `if k`,
so a language reached only through a field with a falsy name still got a key,
with an empty set. `setdefault` keeps that rather than quietly changing what
callers see.

`tests/test_lift_field_inventory.py` pins the output, but the test that
matters measures **scaling** — 20 senses against 40, requiring the work to
roughly double. Every output test passes against the old code, because it was
correct, merely quadratic; only a pass count catches that. A first version of
that test asserted exactly one read per sense and failed at three, because
`sense.fields` is a property the loop re-read per field; the loop now binds
it once, and the test measures the shape rather than the detail.

### What is left of the 10.1 s

| | |
|---|---|
| LIFT load → field inventory (the `pylangs` conversion is ~4 s of it) | 4.3 s |
| settings | 2.0 s |
| served splash child, start to ready | 1.4 s |
| chooser build | 1.0 s |
| start → Tk root | 0.6 s |
| settings tail + CAWL (was 4.6 s) | 0.8 s |

The next candidate is inside the LIFT block, between `Using analang=en from
settings` and `looking to convert pylangs` — about 4 seconds with nothing
logged in between.

# Version 1.15.22

**Mixed mode is now the default: a tkinter host serving webview pages, one
page at a time.** The splash is the first, and it works — Kent, after the
first render: *"ugly, but there"*, then with sizing and the progress bar:
verified.

    python main.py              # Tk host + webview children for SERVED_PAGES
    python main.py --tkinter    # tkinter only. Serves nothing.
    python main.py --webview    # webview only, in-process. Serves nothing.

This is ADR 0004 **D7**, which has been written down since 2026-09-04 and
unbuilt: `webview.start()` and Tk's `mainloop()` both need the main thread, so
a mixed page runs as a child — **view model in, result out** — and the parent
keeps the mainloop, therefore keeps `VisibilityWatchdog`/`QuitOnlyGuard`, and
can time out, kill, and re-render the page in Tk.

**Nothing existing changes.** `SERVED_PAGES` holds one name; a page not in it
renders in Tk in every mode. `ServedSplash` wears `Splash`'s surface — the
`_NoSplash` null-object trick with a process behind it — so **no call site was
touched**, and `main.py` is three-way in fallback order: `--no-splash`,
served child, Tk `Splash`. Every refusal returns None and says why.

## The splash's view model is why it went first

Six strings, an image name and an integer, with no live objects at all, and
`progress()` the only update — so this exercises parent→child streaming and
the whole supervise/timeout/fall-back path with **no action protocol**. Kent:
*"How about we learn from the last experience, and just serve the splash
first"* — the last experience being that starting the in-process port at the
splash rather than the chooser separated visibility from layout.

`frontend/served_splash.py` is **runnable by hand** off one `echo | python -m`
line (in its docstring), which is what separates "the webview splash does not
render" from "the machinery does not work".

## Answers to three risks the ADR listed rather than hand-waved

- **Child startup latency: ~1.4 s.** Measured (`served splash: ready in
  1.4s`). That is added to every boot in the default mode, where the Tk
  splash was instant. Not yet judged worth it or not.
- **Where the child's log lines land: the parent's log**, relayed over
  stderr. The child explicitly DETACHES itself from the log file, because
  `logsetup`'s runid comes from an inherited environment variable — so a file
  handler in the child would open the parent's own part files and roll
  against them, corrupting the log the watchdogs are read from.
- **Transport, per process, in the log.** The host reports XWayland and the
  child reports `GdkWaylandDisplay` in the same run, so a mixed-transport app
  is now legible rather than inferred.

## Three faults found by running it

- **Readiness must be waited for SYNCHRONOUSLY.** `main.py` calls
  `splash.draw()` then runs all of boot without returning to the mainloop, so
  an `after()`-based readiness check would resolve after the thing it gates —
  the 400 ms wait-dialog delay's exact mistake.
- **`ui_backend.requested()` cannot answer "did anyone ask?"** It defaults to
  `'tkinter'`, so a bare `python -m main` read as `--tkinter` and refused to
  serve, blaming a switch that had not been typed. New `explicit()` returns
  None when nothing was asked for; `requested()` keeps its default for
  `chosen()`.
- **The child would not exit.** Webview's `Toplevel.destroy()` deliberately
  only hides ("freeing a pywebview window at the wrong moment is what crashes
  Qt"), so nothing ended the event loop and the parent killed the child two
  seconds later on every boot. It now hides, tears down pywebview's windows,
  and `os._exit(0)`s — the right brutality for a process that renders one
  page and holds no state.

`tests/test_served_pages.py` is weighted at the property that protects
everything else: a child that cannot start, never reports ready, dies, or
breaks its pipe must yield None — never an exception, never a hang. Those
tests are also what caught a four-specifier/three-argument log call in the
timeout path, which no ordinary run would ever have executed.

# Version 1.15.21

**Leaving a task page while it is still loading now works.** Clicking Tasks
during a slow page build used to crash, and then — once the crash was fixed —
left the screen with nothing on it at all. Both are fixed and **verified on
tkinter** (Kent: *"early exit to task manager is now working on tk"*).
Webview is unverified.

Two separate faults, which is why the first fix looked like it had made things
worse.

## Fault 1: work carried on into a window that was gone

The affix catalog kept loading after the user had left, then tried to build a
page into a destroyed window, and tkinter refused the parent:

    _tkinter.TclError: bad window path name
        ".!taskwindow.!taskwindow.!frame.!frame"

Kent's diagnosis and his rule for this class of bug: *"if there is backend
logic that relies on the frontend, it should test that it is there before
continuing. I used to have lots of code that would diesel on long after
tkinter had shut down, until I started asking about that… the answer here may
be more of a check the catalog to not return to a window that just isn't
there."*

`Senses._window_is_there()` (`backend/core/lexicon.py`) is that test, asked at
three points: **per iteration of the affix-loading loop** (the one that
diesels — `waitprogress` was tolerating a dead wait window *silently*, so
nothing stopped and the catalog ran to completion before anything noticed),
`getwords()`, and `Parse.showwhenready()`.

It asks about the **window**, not `ui.frame` and not `exitFlag`. The frame is
absent during construction as well as after teardown — the same observation,
and only one of them is a reason to stop. The window is created by
`Task.__init__` before any slow work and destroyed by `on_quit`'s final
`destroy()`, so `winfo_exists()` is false exactly when the work has nowhere to
go, and never merely early. It only stops on positive evidence: a missing or
unaskable window counts as present, because a page that never appears is a
worse failure than one that raises.

## Fault 2: the click was never honoured

With the crash gone, the app was left showing nothing. Clicking Tasks runs
`gettask()` *nested inside* the task's still-running `__init__` — the affix
load drains the event loop, so the click is serviced there. `gettask` quits
the task, rebuilds the chooser and reveals it. Then the stack unwound back
into `__init__`, whose next statement was `self.program.taskchooser.withdraw()`
— hiding the chooser the user had just asked for, with the task window already
destroyed.

`TaskBase.hide_chooser()` replaces that unconditional withdraw. `gettask`
clears `program.task` (`chooser.py:163`), so that is the test: if this is no
longer the live task, the chooser is where the user asked to be. It returns
False, which is also the caller's signal to stop building a page nobody is
waiting for. Four sites converted — `tasks.py` ×3 and `lexicon.py::getword`,
whose copy carried the comment `# not sure why necessary`.

## Also fixed in `Parse.showwhenready()`

Found while reading the same log. One `try` wrapped both the readiness test
AND the `deiconify`, so a *failed show* was misreported as "self.status not
found" and retried; the reason was never logged, so the line named the wrong
thing. Its 100 × 100 ms retry is correct and unchanged — that loop exists
because the status window is not ready yet — but only the first wait now logs
at info, instead of up to a hundred identical lines.

## `--console`: the webview devtools console is now OFF unless asked for

It followed the app's dev-settings flag, so it was on in a dev checkout
always, and `--user` was the only way off — which also drops the test lift,
the auto-opened task, the debug badge and the dev theme. Kent: *"rather than
calling it --no-i-really-do-want-the-console-this-time, let's just use
--console."*

One switch, one name. The two names that briefly existed on the way here
(`--webview-devtools`, `--no-webview-devtools`) are gone, and
`tests/test_webview_console_switch.py` asserts they do nothing — a default
that has moved twice is worth pinning, and half-working aliases are the
`mainwindow`/`ismainwindow` trap.

The console is no longer suppressed on Qt either. It is known to segfault
there (`show_inspector` garbage-collects inside a `resizeEvent`), but now
that it has to be asked for, asking is answered — with a warning in the log
rather than a silent refusal.

## Timing for the 37-second scroller passes

Kent, building the alphabet chart on tkinter: two passes of **37s and 42s**,
the second of which reads on screen as a nothing-but-Quit page. Both webview
engines build the same page in ~0s.

**And the cause is settled: it is not XWayland.** `utilities/display.py` now
logs which display stack each backend actually got, read from the toolkit —
tkinter is on XWayland, and both webview engines came up *native Wayland*, so
the fast/slow comparison was confounded. The new `--gdk-backend=x11` switch
broke the tie by putting GTK on XWayland with everything else unchanged: it
still built in ~0s. So Tk's 37-42s is Tk's own volume of synchronous geometry
calls, not the transport.

That kills the *slowness* half of the case for the blanket no-`update()` rule
in layout code. It does **not** touch the *deadlock* half, which rests on
faulthandler dumps of `update()` wedged mid-transition — a fast client says
nothing about whether a round-trip issued during a window-state change can
deadlock with mutter. `USING_WAYLAND` is a deadlock guard, not a performance
guard.

`ScrollingFrame.windowsize` now reports any pass over 2 seconds at `warning`,
splitting the time between `availablexy()` (which does a `grid_info()` per
sibling per grid level) and `content.update_idletasks()` (which runs every
pending idle callback, including other scrollers' `<Configure>` handlers), and
counting **how many sizing passes ran inside the slow one, across how many
distinct scrollers**. That last pair is the point: the `_sizing` guard stops a
scroller re-entering itself, so if the cascade hops between instances the
guard is the wrong shape, and the existing log lines are deduped on content
size so they could never show the count. See
the Wayland freeze audit, which also records that the webview
comparison does NOT by itself exonerate XWayland — GTK3 probably runs as a
native Wayland client, so the discriminating question is whether Qt is on
`xcb`.

## Notes for the record

- **`exitFlag` is per-window, and it takes three classes to see that.**
  `Childof.__init__` copies the parent's via `inherit()`
  (`ui_tkinter.py:916`), then `Exitable.__init__` replaces it with a fresh
  one (`:1529`). Child widgets — `Childof` but not `Waitable` — keep the
  copied reference and so share their toplevel's flag, which is what
  `inherit()` is for. The comment at `:3694` saying it "overwrites inherited
  exitFlag" means *class*-inherited; read as widget-inherited it produces a
  wrong diagnosis, as it did here. What has no name is the program-level
  flag, currently spelled `program.tk_root.exitFlag` —
  the exit-flag-names-its-scope item.
- The 400 ms wait-dialog delay from 1.15.20 was **reverted**: `after()` is not
  serviced while the main thread is held, so the dialog arrived last or never
  while the page stayed hidden — a 35-second blank screen.
  the wait-dialog-flicker item records it as attempted, not fixed.
- `tests/test_work_outliving_its_window.py` (28 tests) covers both faults,
  including which signals must NOT be used, and asserts that the three
  short-lived predicates written on the way to this one stay retired.

# Version 1.15.20

**The PyAudio→sounddevice port is finished: recording and playback are CONFIRMED on
Linux, Windows and macOS.** That was the port's own gate, and it is the thing that
matters — sound now installs from a wheel on all three platforms, with no compiler
anywhere. The rest of this release is the packaging and cleanup that the gate was
blocking, plus four faults found in the macOS screenshots taken while confirming it.

## Verified by running it (Kent, three machines)

- **Sound records and plays on all three platforms.** macOS was the whole point of the
  port: PyAudio could not be installed there at all without a compiler.
- **The Sound Card Settings window opens on macOS**, where it used to die on
  `'SoundSettings' object has no attribute 'asr_kwargs'`.
- Test suite green: **393 passed, 8 skipped**.

## Fixed — the macOS installer was sabotaging itself with dead PyAudio code

Three faults in one block, and the third is the one users felt:

1. It filtered `PyAudio` out of `requirements.txt` before installing — a no-op, since
   PyAudio left that file on 2026-09-09.
2. It then ran `pip install PyAudio` on its own, trying to BUILD from source on a Mac —
   exactly the failure the port was done to remove — and told the user
   **"A-Z+T will run WITHOUT sound"** on a machine where sound works.
3. **The requirements stamp was gated on that install succeeding.** So the guaranteed
   PyAudio failure withheld the stamp, and A-Z+T re-ran pip on EVERY startup. Kent
   asked why the install didn't stick ("should finish the install and no rerun pip on
   each open?"); this was the answer. The stamp now depends only on the requirements
   actually installing.

The separate PyAudio wheel-check in the `--check-wheels` section went with it, and the
summary line now names sounddevice.

## Fixed — installer and docs still described PyAudio as current

- `RunMetoInstall_Linux.sh` installed **`portaudio19-dev`**; it now installs
  **`libportaudio2`**. `-dev` supplies headers, which only PyAudio needed to compile
  against; sounddevice binds the runtime library through cffi. Machines set up the old
  way are unaffected — `-dev` depends on `libportaudio2`. The commented-out
  build-PortAudio-from-source lines are gone, and `pyaudio` is out of the script's
  system-python bootstrap, where a build failure would have stopped it before the clone.
- `CLAUDE.md` said sound needed `portaudio19-dev` and described the sound mixin as
  "PyAudio streams"; `main.py` logged "Problem importing Sound/pyaudio".

## Fixed — a new AudioInterface was being built on every record button

`sound_ui.py` tested the audio handle by calling `task.audio.get_format_from_width(1)`
inside a `try` — a PyAudio call chosen for its side effect, because PyAudio offered no
way to ask. `AudioInterface.usable()` was written to replace it and says so in its
docstring, but the call site was never changed, and the new class has no
`get_format_from_width`. So it raised **every time**, and the `except` branch replaced
`task.audio` with a brand-new interface on **every record button built** — the "new
AudioInterface conflicts with a Sound task that already opened a stream" hazard from
AUDIT_FINDINGS, firing always rather than occasionally.

It survived the port because of how it was written: nothing reads as broken when the
whole point of a line is that it might throw.

**One owner for the handle**, while there: `sort_buttons._playback` looked for it in
three places (`ss.audio or task.audio or program.audio`) under a comment recording the
attribute being missed three times in one evening. Both sites now ask
`SoundSettings.confirm_audio()`, which owns `program.audio` and is covered by tests.

## Fixed — the Sound Card Settings window, eight faults

The window Kent opened to check a microphone was unusable under webview. Each fault
hid the next, so they are listed with what each one actually did:

| fault | cause |
|---|---|
| nothing rendered at all (Qt) | a window created hidden never loads its page, so its JS queue never flushed and every widget sat in it unread |
| the four setting rows were blank | `Label` read a Variable once at build time; these are built empty and filled afterwards |
| the caveat ran off the window edge | `wrap()` sets an inline `maxWidth`, and an inline style beat the `92vw` stylesheet cap |
| the record button did nothing | `<ButtonPress-1>` was not in the event map, so `_start` was never bound |
| `'SoundFileRecorder' has no attribute 'file_write_OK'` | set in `start()`, so a stop-without-a-start raised instead of reporting nothing recorded |
| no icons | the webview image list was a short hand copy — 35 of 81 names missing, `record` among them |
| the wrong theme | the webview theme dict was a four-entry copy of a fifteen-entry one; `Kim` was absent and fell back to greygreen **in silence** |
| the wait dialog returned the user to the task | `wait()` withdraws and `waitdone()` reveals the window it is called on, and it was called on the task |

**Created-hidden is now off everywhere.** The capability probe measured whether `show()`
could MAP such a window and Qt said yes; the question that matters is whether it LOADS
ITS PAGE, and it does not. A window that appears blank is worse than one that never
appears — it reads as a bug in whatever was supposed to be inside it, which is how it
misled a whole afternoon's diagnosis through labels, Variables and images that were all
working. `--webview-hidden` still forces it for re-testing.

**`<Button-1>` now maps to `mousedown`, not `click`.** It and `<ButtonPress-1>` are
synonyms in tkinter, both meaning press; `click` fires after `mouseup`, so the two ran in
the wrong order relative to each other.

## Fixed — themes and images had two copies, and both were short (theme VERIFIED)

Kent, 2026-09-11: the theme now applies under both GTK and Qt. It took **two** fixes,
and the first alone changed nothing — see the `program.theme` note below.


`ui_webview.Theme` carried hand-copied subsets of `ui_tkinter.Theme`'s image list and
theme dict. Both now live in a new `frontend/theme_data.py` that **imports nothing** —
which is what lets `ui_webview` read it without dragging tkinter in, the constraint that
made copying look like the only option.

Missing from the image copy, all failing silently (`photo.get(name)` returns None, and
`image=None` draws nothing and logs nothing): `record`, every sort-board verb image
(`sort`, `join`, `join_same`, `verify`, `joinglyphs`…), the numbered C/V images, the
full-size comprehensive reports, and both alphabet-task icons. Missing from the theme
copy: eleven themes including the one in use.

An unknown theme name now logs a warning instead of falling back in silence.

**And the dictionary was only half of it.** `App.check_for_theme` stores the chosen
theme's NAME as a string at `program.theme`; `ui_webview.Theme` read
`program.theme_name` — an attribute nothing in the codebase sets, appearing twice, both
in that file. So the webview backend never learned the theme at all, and the fallback
could not warn, because the default is a valid theme name. `ui_tkinter.Theme` gets this
right (`:689-699`): read the string, *then* overwrite it with the Theme object.

Two faults in one line, which is why fixing the missing themes changed nothing on its
own. The theme now also LOGS itself — `theme in use: 'Kim' (asked for 'Kim')` — so a
mismatch is readable rather than something a user has to see.

13 tests, including the one that would have caught the first fault (every `taskicon` the
app asks for must exist, read from `tasks/` by AST) and two for the second.

## Fixed — Qt crashed at startup, and it was the devtools

`--webview --engine=qt` segfaulted during boot, reproducibly. `-X faulthandler` caught
the main thread mid-slot:

```
Garbage-collecting
qt.py:639 in resizeEvent
qt.py:208 in show_inspector          <-- only reached when debug=True
qt.py:737 in on_load_finished
```

`show_inspector` opens the Web Inspector as each page loads, its resize runs a Python GC
inside a Qt `resizeEvent`, and the collection frees something Qt still holds. That is the
same fault `_close_native_window` documented on 2026-09-07 ("garbage collected inside a
loadFinished slot"), now located exactly: it lives in the inspector path, so it only
happens with devtools on — which is why `--user` runs were fine.

Devtools are now off for Qt, with a log line saying so; `--webview-devtools` forces them
back for re-testing.

## New — a noise floor, without asking anyone to be quiet

Reported in both places it comes free: on every take (from the frames already kept for
ASR, bounded to ~5 s) and on every card switch (the rate check's own captures are silence
in an ordinary room). No prompt, no button — the floor is by definition the quietest part
of a capture, so an ordinary take supplies one.

It is an upper bound, which is the safe direction: a speaker who never pauses makes it
pessimistic, understating signal-to-noise rather than flattering the microphone. Digital
silence reports nothing rather than −inf dB, since all-zeros is a gate or a dropout and
`zero_runs` is the detector for that.

## Fixed — the diagnostic script contradicted the program it diagnoses

`probe_real_capability.py` called upsampled paths REAL where the app, `pw-metadata` and
the hardware all said otherwise. Its own `spectral_ceiling` estimates a noise floor from
the top octave — inside the very hole it looks for — so residue 120 dB below the signal
read as energy reaching Nyquist.

**This is the script we hand to other machines**, where no app measurement exists to
notice the disagreement, so anyone running it on a stock PipeWire desktop would have
concluded their 192 kHz was genuine. It now imports the app's own `rate_is_fake`, so the
two agree by construction.

Three further corrections followed from Kent reading the output:

- **No real-rate figure.** It was `ceiling × 2`, and produced "96000 Hz … really
  ~96000 Hz" under a heading saying the setting lies.
- **Every figure now comes from the detector that decided** — new `top_of_band_db()`
  returns the margin `rate_is_fake` had only logged, so no number sits beside a verdict it
  contradicts.
- **Two new verdicts.** `NOT PROVED` (nothing disproved it, too little to judge on) and
  `NOT TESTED` (the band test cannot address rates below 10 kHz — its mid band does not
  exist there). NO SIGNAL is about the room, NOT PROVED about the evidence, NOT TESTED
  about the test.

And the script no longer asks for noise: a quiet-room run produced peaks of 0.1–0.7% and
every verdict still formed. What proves a high rate is the converter's own noise reaching
Nyquist, which nothing in the room can supply.

## New — an audit that finds port gaps by reading source, not by waiting for a user

Ten gaps in the webview backend have been found by someone hitting them. `ContextMenu`
was the tenth, and it showed that the check this was going to use — each backend against
`ui_interface.py` — **would have passed it**: the stub implemented exactly the three
members its ABC declares and none of the three that make a menu work. The ABC does not
describe tkinter either.

So the reference is the backend that runs the app. `tests/test_backend_surface_parity.py`
compares the two modules' sources and asks two questions: what does `ui_tkinter` declare
that `ui_webview` does not, and which of tkinter's own API does the app call that
`ui_webview` has nowhere to land. Both filtered by whether the app actually names them,
because the unfiltered lists are 53 and 17 and mostly kwarg tables. Runs in 1.5 s,
imports nothing, and works without a display or pytest
(`../env/bin/python -um tests.test_backend_surface_parity`).

It found, and this release fixes:

- `winfo_ismapped` and `geometry` — both logging failures on every run
- `columnconfigure` / `rowconfigure` — the short spellings tkinter also accepts, used by
  the app, present only in the long form here, so those calls raised inside callbacks
  that swallow it
- `grid_forget`, `lower` (the pair of `lift`), `winfo_pointerxy`, `workarea`
- `cancel_drive_work`, `wait_and_drive_work` — webview had `drive_work` alone, so a
  caller cancelling a long build got an AttributeError instead of a stop
- `Image.prepare` — called on every card image in `sort_ui`
- `Theme.setfonts` — so `fonttheme='smaller'` did nothing under webview
- `grab_release`, `ScrollingFrame.suspend_configure` / `resume_configure` / `hwinfo` —
  implemented as **accepted-and-ignored with the reason stated**, not as stubs
- `WAIT_DELAY_MS` spelled two ways across the backends, which is exactly the kind of
  meaningless difference the audit exists to catch

Two fixes were NOT adding a method:

- `promotegridbkwargs` — `sort_buttons` reached into `ui_tkinter` for a pure dict
  transform and passed `True` as `self`. Adding it to webview too would propagate the
  dependency; it moved to the app code that uses the convention.
- the status window asked its scroller for a `canvas` to theme. tkinter scrolls on a
  Canvas, a browser scrolls a div — a third kind of gap, where the CALLER is written to
  one backend's mechanism, which no audit can see.

## Fixed — the wait dialog appeared for work that had already finished (VERIFIED)

Opening a task page hid the page, showed "Loading Affixes", and put the page back —
four window state changes for an operation the user could not perceive. Two faults:
`wait()` withdraws the window it is called on (right under tkinter, where it covers a
slow render; wrong under webview, where the page is already drawn), and the operation
was too short to deserve a dialog at all.

`wait()` now schedules the dialog 400 ms out and `waitdone()` cancels it if it has not
fired, so fast work shows nothing — no dialog, no hide, no restore. The withdraw moved
inside the timer, and webview does not withdraw at all.

Kent: *"even though it showed, it gave me a second to see the page, rather than just a
bunch of flashing."* Worth noting the dialog still appeared — the delay deferred it
rather than suppressing it, and the gain was seeing the page before being told to wait
for it.

Found in passing: `ui_webview` has two `wait()` definitions that mirror each other, and
they had drifted to `bool(x) or bool(y)` and `x | y` for the same intent — enough for a
search-and-replace to fix one and leave the other. A test now asserts there are exactly
two and that both schedule.

## Changed — the Sound Card Settings screen says what each row is

Speakers and Microphone first, then a "Recording settings" heading over Rate and Detail.
The rate and format rows used to show a bare value (`44.1khz`, `32 bit integer`) with
nothing naming them — the two settings this item exists to make honest.

That completes plan step 6 of the honest-sound-settings item, and with it the item's
plan. Layout and wording are Kent's; a first draft carried an explanatory line under each
row and he cut them.

## New — the rate list says what has been measured, and withholds nothing

The sound settings screen listed the rates a card *accepts* and said nothing about
what recording at them produced, so a rate disproved by the user's own last take was
offered again, unmarked, beside one that recorded cleanly. It now annotates:

- `48000 Hz — checked: records cleanly`
- `192000 Hz — checked: stretched from 48000 Hz`
- `96000 Hz` — unchanged, because nothing has been measured

**Every rate the card will open stays selectable.** That is the DETECT AND TELL, NEVER
SWITCH policy, which this screen had never inherited — the plan said to hide unverified
rates, and Kent caught it: *"we had problems with this proof, IIRC, so we were going to
let people continue without changing. Can we show users what we believe is true without
actually limiting options?"* A detector that was wrong four times in one day has earned
the right to say what it saw, not to remove an option.

One list, not two: there are three states and the common one is *never measured*, so a
verified/unverified split would put nearly everything in a column that reads as a wall
of rejects. Grouping also reorders, moving the option under the pointer between visits
to the same screen. And no explanatory line above the list (Kent: "leave this off") — if
a note needs a legend, the note is written wrong. Nothing is carried by colour.

Notes state the evidence, never a verdict, and they come **only from real takes** — not
from `measured_fs`'s probe, which sweeps rates back to back with no settle pause. That
is exactly the condition that produced a false "resampled" accusation in the manual
prober (finding 2b in the agenda item). Good enough to choose conservatively with; not
good enough to tell a user their device is lying.

## New — switching the microphone re-derives and measures it

Previously `choose_card` forgot the old card's rate checks — correctly, since they
described the old path — and then nothing re-measured, so switching cards could only
ever *lose* information. The rate and format were also left as the previous card's,
re-derived only if the new card couldn't do them at all.

Now, on an input-card change: take the new card's best rate and format, measure what it
really delivers, adopt that, and relabel everything. Kent's call on both halves — *"any
card switch legitimately implies other settings change; let's offer the best the newly
selected card has"* and *"running that on switching input cards would be preferable to
another button users have to hit"*, which replaces the planned "Check this microphone"
button.

Four details that make it safe:

- **Quieter than a button would be.** `verify_fs()` returns "couldn't tell — the room was
  too quiet" when it can't judge. On a button that answers a question the user asked; on
  every card switch it's a nag about something they didn't ask and can't act on. So it
  speaks only when there's news and logs the rest.
- **Not inside `choose_card`** — a low-level setter documented as the only safe way to
  set a card, where a second of audio recording would be silently acquired by any future
  caller on a startup path.
- **Input only.** Nothing about the speakers affects what gets recorded.
- **Wrapped in the wait dialog,** since it records on the click handler's own thread.

13 new tests in `tests/test_sound_ui_handlers.py`, including that an output-card switch
does *not* measure, that a can't-tell result doesn't interrupt, and that a partial
settings object turns a card click into a log line rather than a traceback.

## Fixed — the webview right-click context menu never existed (VERIFIED on GTK)

Kent, 2026-09-11: *"context works in gtk"* — so the route to Sound Settings is back
under GTK. WebKit and Qt are still unverified.


`ui_webview.ContextMenu` was a four-method stub whose methods all returned None.
Because nothing raised, every `setcontext()` in the app ran to completion against a
menu that was not there — and the cost was a route the user could not take: **Sound
Settings is reached by right-clicking a task window and has no other way in**
(`tasks/sound.py:33`).

`Menu` was never the problem — `add_command` and `tk_popup` (a positioned `.wv-menu`
div, dismissed on an outside click) have worked all along. Three things were missing
around it:

- **`parent.context = self` was never set.** `ui_tkinter.ContextMenu` does it
  (`:3714`), and both call sites depend on it: `ui_shell.py:2979` and `:3733` construct
  `ui.ContextMenu(self)` and discard the result, so everything afterwards reaches the
  object as `window.context`.
- **No `menuitem`** — the method every `setcontext()` calls to add its entries.
- **Nothing bound to right-click, and no `do_popup`** for a binding to reach.

Also mapped `<<ContextMenu>>` in `widgets.js`. That is the tkinter *virtual* event the
Tk version binds on the window, and unmapped names fall through to
`addEventListener('<<ContextMenu>>')` — a listener for an event nothing fires, the same
silent death `<Button-3>` had until 2026-09-09. (macOS needs nothing extra: browsers
fire `contextmenu` for Control-click, which is what Tk re-points the virtual event at
on Aqua.)

**Why nothing caught it:** `ui_interface.ContextMenuInterface` declares exactly
`menuinit`, `updatebindings` and `undo_popup` — the three the stub implemented. The two
methods that do the work, `menuitem` and `do_popup`, are absent from the contract, so
the stub was complete by the only standard it was checked against. The ABC does not
match the tkinter implementation either, which has no `updatebindings` at all.
13 tests in `tests/test_webview_context_menu.py`.

## Fixed — webview UI faults from the macOS run

- **`NameError: '_wv_window_for' is not defined`** — called at three places in
  `ui_webview.py` and defined nowhere; every other widget reads
  `getattr(self,'_wv_window',None)`. It killed `focus_set`, so the interface-language
  dialog could not put the caret in its field.
- **Newlines in messages were being thrown away.** The webview label set
  `white-space: normal`, which does only half of tkinter's Label contract: it wraps long
  lines but collapses the author's own line breaks. The transcription notice — a lead
  line, a bulleted list of what is missing, then a closing paragraph — arrived as one run
  of prose. Now `pre-wrap`, on every label rather than only ones with a `wraplength`,
  because tkinter honours `\n` unconditionally too.

## Filed, not fixed

- **macOS clicks land off the control** (the macOS clicks-land-below-the-pointer item)
  — seen on pages with a SINGLE button, which rules out every row/index explanation and
  makes it a displacement. The same session logged two screen heights, `1680x968` and
  `1680x1025`; that 57px is a menu bar, and it would read as "one row off" in a settings
  list and "aim off the button" on a one-button page. Deliberately NOT changed yet: Kent
  is testing whether the touchpad is at fault, and a code change now would muddy that.
- **The webview splash renders four of its seven parts** — the bottom three, including
  the progress bar, which is the only thing that moves during boot
  (the webview splash missing-parts item).
- **The webview image list is a short hand copy of tkinter's** — 35 names missing,
  including every sort-board verb image and the numbered C/V images, all failing silently
  (the stale image-list copy item).
- Card images on a lighter rectangle (the webview card-image-backing item); the Sound
  Card Settings caveat label wider than its window, added to
  the scroller-sizes-from-layout item.
- The language chooser's dicts are now **proved** to come from the call site, not the
  widget: the app logs `asking with these options: [{'code': 'ar', 'name': 'Arabic'}, …]`
  before any widget is involved (the language-options-show-objects item).

## Awaiting verification

Everything above marked Fixed is code-changed and unverified on Kent's machines, with one
exception worth stating plainly: **the macOS installer changes have not been run on a
clean Mac.** The stamp fix in particular can only be confirmed by installing fresh and
watching the second startup skip pip.

# Version 1.15.19

**A recording that is wrong now says so, to the user and not only to the log — and the
macOS install stops asking for a torch build that has never existed.** Sound diagnostics
were measured all day on three machines; the measuring code held up, and nearly every
fault was in what was done with its answers.

## Verified by running it

- **Per-take diagnostics reach the user.** `_report_take` collected its findings into the
  log and nothing else, so the app "detected" bad recordings while the linguist found out
  weeks later with the speaker gone. Problems now arrive as ONE `notify_user` message per
  take, each naming the problem and what to do: silent take, very quiet, wrong rate
  delivered, dropped samples, gated audio, and a file larger than its content.
- **A muted microphone finally reports itself.** Every test was guarded by `if frames`,
  and a muted input delivers none — so the single most likely reason a user gets nothing
  was the one case that said nothing. Distinguished from a quiet room, which needs a
  different action.
- **Exactly-zero runs are counted per take** (`sound.zero_runs`, carried across callback
  blocks). Analogue audio does not land on exactly zero repeatedly, so a long run is a
  gate, a mute or a dropout on any hardware — the one detector here with no threshold
  fitted to any machine. Measured on this hardware: a USB mic through `default` delivered
  13–100% of a quiet capture as exact zeros. That is PipeWire noise suppression, and it
  removes quiet speech first — breathy release, final devoicing, weak fricatives — while
  the waveform still looks clean.
- **The upsampling check had never run once**: `spectral_ceiling` was not imported into
  `io_put/sound.py`, and a broad `except` logged the `NameError` at `info` level, so its
  absence was indistinguishable from success. Now imported, and that class of error logs
  loudly.
- **Choosing a microphone sticks.** Identify-by-name was added so a renumbered index
  cannot silently point at a different device — then the settings window assigned the
  index directly, leaving the stored name stale, so `resolve_cards()` followed the old
  name and REDRAWING THE LABEL reverted the choice. All three sites now go through
  `SoundSettings.choose_card()`.
- **Rate findings inform, never act.** Detection stays; the automatic switch is gone. It
  produced a real-rate figure from a contaminated estimate, a self-contradicting notice,
  a mislabelled file, and a step-down walking 192000 → 96000 → 44100 toward 8000 Hz —
  past the 48000 the graph actually runs, because it stepped the rate and never the
  format. And "upsampled" is not "bad": a 44100 take resampled from a 48000 graph loses
  nothing a linguist needs.
- **PortAudio's ALSA spew is suppressed** where it comes from — `query_devices()`, which
  opens each PCM to discover its capabilities — not just at the per-combination checks.
  It writes to file descriptor 2 from C, so `redirect_stderr` cannot reach it.
- **`--extra-index-url` is additive, and was never the macOS problem** (an extra index
  finding nothing is a non-event). The failure was the explicit `+cpu` pin, which names a
  local version with no macOS build.

## Fixed, awaiting verification

- **macOS install.** `py_modules.py` held a hand-written package list beside
  `requirements.txt`, and a python list cannot carry a PEP 508 marker — so macOS was asked
  for `torch==2.7.1+cpu` (twice per pass, offline then online) while requirements.txt held
  the correct `torch==2.7.1; sys_platform == "darwin"` all along. **The list is deleted.**
  `requirements_one_at_a_time()` reads the file and hands each line to pip verbatim,
  keeping the one-package-per-invocation behaviour that makes the fallback useful —
  `pip install -r` is all-or-nothing, so one unavailable package otherwise costs the user
  numpy and sound as well. `drop_what_cannot_build()` keeps the one decision a marker
  cannot express: a source-only package on a Mac with no developer tools.
- **`pyautogui` dropped.** Installed on every fresh machine and imported nowhere — the
  only references are commented-out lines for an unfinished screenshot feature.
- **Device names persist.** They were added to the `soundsettings` attribute list but not
  to `DOMAIN_MAPPING`, which is what `storesettingsfile` filters against — so they were
  silently dropped on every save and identify-by-name worked only within a session.
- **The task chooser no longer takes the whole screen.** Kiosk is for work pages;
  `takefullscreen()` was tried first and falls back to kiosk on `TclError`, which
  XWayland raises.
- **`default_fs` no longer guesses.** Highest rate the input offers, minus any a real take
  proved upsampled. A 48000 fallback was added and rejected: a guessed default is a guess
  whichever number it picks.
- Windows: `test_path_encodes_to_string` asserted POSIX separators, so it failed where
  `Path("/tmp/x")` stringifies to `\tmp\x`. The encoder was right.
- macOS: seven `test_asr_draft_selection` tests failed for want of torch, where the app
  correctly degrades — they now skip.

## Sound diagnostics, measured on three machines

`tests/manual/sound_check/` — see its README for which to trust and what generalises.

- **`where_am_i.py`** (new) — standard library only, no venv, no packages, no `-um`. Every
  other script needed numpy and sounddevice, which is exactly what is missing when things
  will not start, so the diagnostics were unavailable precisely when they were needed.
- **`collect_audio_facts.py`** (new) — unattended, ~20 s, reports numbers and **judges
  nothing**, for running on other people's machines. A verdict would propagate the guess
  it exists to test.
- **`mic_check.py`**, **`mic_compare.py`** (new) — measure a microphone, and compare
  several by playing one generated signal so they are actually comparable.
- **`rate_is_fake()`** replaces `rate_is_real()` and **never returns False**. Genuine
  192 kHz hardware measured −25 dB at the top of the band; cheap linear interpolation
  −35 dB. Ten dB apart from two different sources is an overlap, not a separation, so no
  "this rate is real" verdict is available from level at all. What survives is
  one-directional: a hole 100+ dB down cannot be an ADC's broadband noise. **It is blind
  in int16** (quantisation noise fills the hole) — asserted in the tests so it cannot be
  forgotten.
- A mirror/imaging detector was attempted four ways and **abandoned**; the failure record
  is kept in `_mirror_test_abandoned_2026_09_10()` so it is not rebuilt from scratch.

## Tests

381 passing, 8 skipped, headless — no display, no audio device, no files, so they run on
all three platforms. New: `test_sound_settings_contracts.py`, `test_sound_ui_handlers.py`,
`test_take_diagnostics.py`, `test_sound_plumbing.py`, `test_dependency_specs.py`, plus
`zero_runs`/`rate_is_fake` units.

Every fault that reached the user today was in the **seam** between a UI handler and the
state it changes, or in **two lists holding one fact** — `DOMAIN_MAPPING` versus the
settings attributes, `requirements.txt` versus the backstop, and four filename setters
kept in sync by hand. None of it needed a display to catch, which is what the new tests
do.

# Version 1.15.18

**The webview backend puts pixels on the screen for the first time: the splash and the
task chooser both render.** Verified live on Linux/WebKitGTK — the chooser shows three
notebook tabs that switch, eight task buttons with their icons, and labels that wrap to
their cells; the splash shows its logo, version, progress bar and blurb. **The tkinter
backend is unaffected** except for one guarded line in `main.py` (splash construction).

Four faults kept every webview screen blank, and none of them was in the gap list the
port was planning from:

- **FIX (widgets were built and silently discarded).** `createWidget` resolved a widget's
  parent through the JS widget registry, but **a window is not a DOM widget** —
  `Toplevel`/`Root` create a pywebview window, never an element. So every widget parented
  directly to a task window failed the `if (parentEl)` guard and **was never appended**,
  taking its children with it: no error, empty console, blank themed window. An
  unresolved parent now falls back to the page root (in a window, the window *is* the
  page) and warns, so a genuinely missing parent can't hide the same way again.
- **FIX (window reveals were lost).** `_wv_call` deferred only on the *global*
  "webview has started" flag, never on the window's own page having loaded — unlike
  `_js()`, which has had a per-window queue all along. `show()` aimed at a window that
  existed but hadn't loaded evaporated, so a window that had been hidden stayed hidden
  forever. Now queued per window and replayed in order, with queued show/hide **collapsed
  to the net state** so the user never sees a window blink through states it was never
  meant to show.
- **FIX (`Toplevel.destroy()` left the window on screen).** It inherited the widget
  destroy, which removes DOM nodes and nothing else — so `tasks/chooser.py`'s
  `splash.destroy()` emptied the splash and left its window standing, still visible after
  Quit. It now retires the window too (by hiding: destroying a pywebview window crashes
  QtWebEngine, and A-Z+T reuses windows anyway).
- **FIX (root window flash).** The root is withdrawn immediately and never shown again,
  so it is now created hidden instead of appearing and vanishing at every startup.

Also filled in, all previously stubs or absent: **`ui.Style`** (ttk style names → CSS
selectors, `map()` states → pseudo-classes; it was a hard `AttributeError` and the reason
the chooser could not be built at all), **`Notebook`** add/select/index/tabs plus a `bind`
that translates `<<NotebookTabChanged>>` instead of swallowing every binding,
**`ToolTip`**, **`wait()`/`waiting()`/`waitdone()` on task windows** (they existed only on
the root, and the chooser calls them — `AttributeError` mid-boot), **`after_idle`**,
**`cget`**, **`bind_all`/`unbind_all`/`_root()`**, **`takekioskscreen`** and friends, and
**icons on `Label`/`Button`** (the `image=` kwarg was being discarded, and `Image` keeps
its data URI in `.scaled`, not `.img`).

- **FIX (theme images never loaded).** `Theme._load_images` looked in `../images/`, one
  level above the app. All 45 failed silently at DEBUG; there is now one WARNING, because
  all of them failing is a broken path rather than 45 missing files.
- **FIX (`title()` is a getter).** Called with no argument it returned `None`, so the
  ambient collab status (`main.py`, `w.title().split(SEP)`) raised on every 10-second poll
  for every visible window.
- **FIX (Variables rendered as their repr).** A `StringVar` passed as `text=`, or a
  `textvariable=`, reached the page as `<frontend.ui_variables.StringVar object at 0x…>`.
  It now resolves to the value. (It does not yet *track* changes — a real remaining gap.)
- **FIX (per-widget IPC).** Queued JS is sent in batches of 100 rather than one
  `evaluate_js` per statement; the first sort page queued 408, i.e. 408 synchronous round
  trips before it could paint. Each statement keeps its own try/catch in the page so one
  failure can't take its batch down.
- **FIX (backend selection had two deciders).** `main.py` read `AZT_UI_BACKEND` itself
  while `frontend/__init__` read it separately; that agreed only while neither could
  refuse. Now `utilities/ui_backend.py` decides once — and it *can* refuse, checking for
  pywebview **and** a GTK/Qt host on Linux, falling back to tkinter with the reason on
  both the log and stderr. Previously `AZT_UI_BACKEND=webview` without a host toolkit
  started the app with a backend that could never open a window, and with no watchdog
  running to notice.
- **NEW: `--webview` / `--tkinter` and `--engine=gtk|qt`.** The env var was the only way
  in; the engine flag matters because Qt segfaults on this stack while GTK is solid
  (upstream: pywebview 6.2.1 + Qt 6.11.0 — a refcount dealloc of pywebview's own Qt window
  wrapper inside a `loadFinished` slot; `tests/manual/webview_multiwindow/` holds the
  reproduction attempts). `webview.start(debug=…)` is now gated on `program.testing`
  rather than unconditionally opening a devtools port.

Known and deliberate: a debug badge naming each window is drawn in the corner of every
webview page, kiosk/fullscreen is off unless `AZT_WEBVIEW_KIOSK=1`, and hidden windows are
never freed (a leak, preferred over the QtWebEngine crash). `AZT_WEBVIEW_NO_SPLASH=1`
suppresses the splash.

Then the same day, the pages that follow: the **splash**, the **LIFT chooser** (on
**both** Linux engines) and a **sort board** render, and boot walks from the LIFT chooser
through settings to a task. What that took:

- **FIX (windows sized themselves wrongly).** `fit_to_content` measured `scrollWidth` of
  a box that fills the window — which reports the WINDOW's size, so it could only ever
  say "grow". It now measures the union of the children's bounding boxes, the real
  content extent, and **shrinks as well as grows** (clamped by a minimum and by the
  display, ignoring sub-8px differences). That surplus theme-coloured space below a short
  page was this.
- **FIX (headings wrapped with the window half empty).** A page's outermost grid columns
  are implicit, so they defaulted to sharing the available width; tkinter widens a column
  to its widest child. Top-level columns now size to `max-content`, with a 60em cap so no
  single string can demand a column wider than the display.
- **FIX (pictures clipped at the window edge).** `max-width: 100%` cannot help when the
  percentage is of a column sized to the image; images are now capped in viewport units
  with `object-fit: contain`, so a page looks right in whatever window it is given rather
  than depending on a resize.
- **FIX (`wait_window` deadlocked boot).** It ignored its argument and waited on an event
  only `on_quit` set, so the LIFT chooser — retired by `destroy()` — never released it.
  There is now a waiter registry keyed by widget id, on the base widget class where
  tkinter puts it, so both idioms work: waiting on a window, and the ~30 sites that wait
  on a **canary widget** because that widget's destruction is the signal.
- **FIX (`waiting()`/`wait()`/`waitdone()` on task windows)** — they existed only on the
  root, and the chooser calls them; plus **`cget`**, missing entirely.
- **FIX (list options showed object reprs).** `ListBox` JSON-encoded raw items, so
  language options arrived as `<... object at 0x...>`. tkinter renders these correctly, so
  this was a port defect.
- **The splash is centred** and its prose measured for reading, scoped by a new
  `data-page` attribute so each window can be styled for what it is — a title card and a
  dense board want opposite treatment.
- **The dock icon and application identity** are set (`GLib.set_prgname`, plus the icon
  file passed to `webview.start`); tkinter gets these from `Tk(className='azt')` and an
  explicit `iconphoto`, and webview set neither, so the dock showed "python3".

And the task pages, which needed four more fixes of the same family — a lookup that can
legitimately fail, answered with silence:

- **FIX (window-level bindings were all silently dropped).** `bindEvent` looked the target
  up in the JS widget registry and gave up if absent — and a window is not a DOM widget.
  So EVERY binding made on a window did nothing, including the Escape and double-click
  that leave kiosk mode: a fullscreen undecorated task window had **no exit**. Window
  bindings now attach to the document, where child events bubble to, as tkinter's
  window-level binds behave.
- **FIX (named keys never fired).** `<Escape>`, `<Return>`, `<Tab>`, the arrows, `<space>`,
  `<Delete>`, `<F11>` were passed to `addEventListener` as literal strings, which can
  never fire. They now map to `keydown` with a key filter, so any tkinter code binding a
  named key works.
- **FIX (kiosk and fit-to-content fought each other).** A task window went fullscreen and
  was then resized to its content, leaving it undecorated, not filling the screen and not
  resizable. Fullscreen now wins; leaving fullscreen refits the window, so Escape returns
  a window sized to its page.
- **FIX (content was clipped instead of scrollable).** `body { overflow: hidden }` threw
  away anything past the window edge — a `next` button and the last profile row of a sort
  board, reachable only by dragging the window bigger. A wrong window size is a bug;
  unreachable content is a trap, and they should not be the same failure.
- **FIX (`ListBox` showed values instead of labels).** Options arrive as strings, ints,
  dicts with `code`/`name`, or 2/3/4-tuples; they are now normalised through
  `regularize_choice` into parallel value and display lists, so the interface-language
  list reads `Spanish` rather than `{'code': 'es', 'name': 'Spanish'}`. Selection fires
  `command(code)` — with `window=` **only** when a window was given, matching
  `ui_tkinter.ListBox._on_select` exactly, because several call sites take one positional
  and read `curselection()` themselves.

**Engine selection is now decided here rather than inherited.** Unspecified means GTK if
its host is importable, else Qt (Linux), and `edgechromium` on Windows — because
pywebview's own order depends on what is installed, so the same command could run a
different engine on a different machine, and the engines are **not** equivalent. A named
engine that cannot run is **reported and then substituted**, never silently swapped and
never grounds for dropping all the way to tkinter; the engine actually in use is logged
from its own userAgent on every run. MSHTML is called out by name, since it has no CSS
Grid and would render these pages as rubbish rather than failing.

**Switches, not environment variables** (`--no-splash`, `--no-kiosk`, `--webview-hidden`,
`--engine=`), and **`--user`** runs a dev checkout as a user sees it: no devtools, no
debug badge, no test lift, no auto-opened task. Kiosk (fullscreen task windows) is **on**
by default, as under tkinter — it is the intended behaviour, not an accident of a stub.

**NEW `tests/manual/webview_multiwindow/`** — `platform_probe.py` walks every window
primitive the port needs and draws a PASS/FAIL table **in the page**, so a machine that
cannot paste text still reports by photograph. It found the one hard engine difference: a
window created hidden **never appears on GTK** and **does appear on Qt**. Nothing is
identified by colour.

**NEW `tests/manual/tone_feature_check/`** — the tone-rendering gate, and it **passed on
both engines**: adjacent tone letters join into contours with no feature at all,
`"cv92" 1` hides the staves and `"cv92" 0` restores them, `"cv91" 1` gives tone numbers,
and a `-tstv` build loaded from disk renders staveless. `render_pil_baseline.py` reports
every font file on the machine with its name records, Graphite/OpenType tables and
cv90/91/92 — which found two files both claiming the family "Charis SIL" with different
capabilities, and that the tuned builds carry their own family names (`Charis SIL tstv`),
so they can be asked for by name rather than only opened by path.

**FIX AWAITING VERIFICATION (the webview progress bar was red).** `grid.css` painted the
bar with `var(--highlight)`, and `highlight` is `'red'` in every theme in both backends —
the one theme entry **nothing else in the program reads** (`ui_tkinter.py:309` and on; the
only other reader was `ui_webview.py:1235`, which supplies the same default). tkinter
styles the real bar from `TProgressbar` (`ui_tkinter.py:300`): bar = theme `background`,
trough = `activebackground`. The webview bar now does the same, and carries a line at its
leading edge so how far along it is reads by **shape**, not by telling two greens apart.

**NEW `installfiles/RunMetoInstall_Mac.command`** — a first macOS install path,
**drafted, not yet run on a Mac**. macOS became a live target when the platform probe
passed every step there (WKWebView, pywebview 6.2.1, Darwin 22.6), leaving installation
as the only untested part. Built around what the tested machine showed: the Xcode
prompts it hit were **stub shims**, not compilation — macOS keeps stubs at
`/usr/bin/{git,clang,python3}` and merely running one pops the developer-tools dialog, so
the script never touches them while the tools are absent. git and python are installed
without Xcode (git-scm.com's binary installer; python.org's `.pkg`, checked for tkinter
rather than assumed — Homebrew can't help, since brew needs the tools itself), git is
symlinked into `/usr/local/bin` because `backend/core/vcs.py` runs it by bare name, and
PATH lines go into **both** `~/.zprofile` and `~/.bash_profile` — the Mac tested runs
zsh, so the bash-only advice in circulation would have done nothing. The clone is
shallow, per the standing decision. Both download URLs were checked by hand: python.org's
pattern is confirmed (and `python-3.13.15-macos11.pkg` confirms 3.13.15 is real, so it
replaces the 3.13.7 default copied from the Linux source build), while the git installer
still downloads but its project is marked **abandoned** and serves **git 2.6.2, from
2015** — it stays because Homebrew and MacPorts both need the Xcode tools. Checked against
what `vcs.py` actually invokes, and nearly all of it predates 2015; the exception is
`git init --initial-branch=main` (git 2.28), which `init()` already survives by retrying
as plain `git init` — but that creates `master` where the program says `main`, so a repo
**A-Z+T creates** on such a Mac lands on the wrong branch name. The installer detects git
&lt; 2.28 and says so. Untestable from here: whether a 2015 git can still negotiate TLS with
GitHub; the clone is itself that test, and its failure message now names TLS rather than
saying only "clone failed".
`--check-wheels` answers the real macOS question —
whether every requirement has a wheel, given no compiler — with a pip dry run that
installs nothing; the two known trouble spots are `torch==2.7.1+cpu` (that `+cpu` build
exists only for Linux/Windows) and `PyAudio`. Switches throughout, no environment
variables, and `--dry-run` for the first attempt. Details and open items in
the install-procedure rework.

**FOUND ON macOS, WORKED AROUND (not fixed): the venv relaunch dies under a terminal
launcher.** First real run on the Mac installed fine, printed `Relaunching inside the
virtual environment: …`, and then stopped — no window, no traceback. `ensure_venv()`
starts the venv python with `subprocess.Popen(...)` and immediately `sys.exit(0)`
(`py_modules.py:461-466`), never waiting; under a `.command` launcher that exiting process
**is** the launcher, so Terminal's appended `; exit;` ends the session and the orphaned
grandchild is SIGHUPed before it can print. Linux and Windows never showed it because
neither launches through a terminal that closes. The macOS installer now builds `env/`
itself and its launchers start `env/bin/python` **directly**, so `ensure_venv()` returns
at `py_modules.py:318` and never forks — which removes the need for the hop on that
platform but leaves the fragility in place. The real fix, deliberately not made in this
version, is `os.execv` on POSIX: it keeps the controlling terminal and the exit status and
cannot be orphaned. It is the shared bootstrap path with a history of hard-won Windows
fixes, so it wants its own change and a three-platform retest.

**macOS installs the python packages, and writes the stamp** — the first part of the
"installer, not first run" item below, done early because the relaunch bug forced building
`env/` anyway. Requirements go in with `--only-binary :all:` (no compiler, so anything
needing a build must fail and say so), `PyAudio` is attempted separately since sound is
optional, and `<venv>/azt_requirements.stamp` gets the sha256 of `requirements.txt` — the
stamp `sync_requirements()` checks at `py_modules.py:491` — but **only** when everything
installed cleanly, so a partial install still gets finished by the app on startup.

**The Desktop item now has an icon.** A `.command` is a shell script and Finder always
draws it with the generic script icon, whatever is done to the file — so macOS gets a real
`A-Z+T.app` bundle (a plain folder: `Info.plist`, a shell script, an `.icns`, no developer
tools involved). The `.icns` is built with `sips`, which is base-system, rather than
`iconutil`, which is not. The `.command` stays in the A-Z+T folder as the diagnostic
launcher, since Terminal showing the program's output is what made the relaunch failure
diagnosable at all. Both set `PATH` themselves — essential for the `.app`, because launchd
hands a GUI app a bare `PATH` and never reads `~/.zprofile`, so `which git` inside A-Z+T
would otherwise find the `/usr/bin` stub.

**No ASR engine is a no-brainer any more.** Three changes, all found on the Mac and all
about one engine's absence taking out more than itself:

- **`openai_whisper` is now marker-excluded on Intel macOS only** —
  `sys_platform != "darwin" or platform_machine != "x86_64"`. It publishes no wheel at all
  (sdist only, for years) and its `numba` dependency had no python-3.13 Intel-macOS wheel
  either, so on a Mac without a compiler it cannot be installed — and that one failure was
  failing the whole `-r requirements.txt`, so no requirements stamp was written and every
  boot re-resolved the lot. Deliberately **not** the blanket `allosaurus` treatment:
  Apple Silicon may have the wheels it needs, and that stays worth testing. Rosetta reports
  `x86_64` and is excluded, which is right — the wheels that matter follow the
  interpreter's architecture.

- **FIX (a missing engine disabled all eight).** `backend/asr.py` imported `whisper` at
  module scope, so openai-whisper's absence made the whole module unimportable — and
  openai-whisper simply cannot be installed on a Mac without a compiler: it publishes no
  wheel at all, and its own `numba` dependency had no python-3.13 Intel-macOS wheel
  either. Meanwhile `faster_whisper` installs there fine. The import now lives inside
  `load_whisper()`, matching `load_faster_whisper` and `load_allosaurus`, which already
  import their engines in the loader for exactly this reason (allosaurus is linux-only).
  Whisper is one engine of eight.
- **FIX (a failed load was recorded as a success).** `load_models_by_kwarg` called each
  loader bare, so the first failure — unbuildable package, dead model download, corrupt
  cache, unreachable hub — aborted the whole batch, skipping every engine after it; and
  the flag was then still set to enabled, so the app believed in a model it never loaded
  and hit `KeyError` on `self.models[repo]` later. Each load is now guarded: the engine is
  marked **off**, the reason is recorded in the new `ASR_PROBLEMS` (same shape as
  `SOUND_PROBLEMS`, kept in `asr.py` because `sound.py` imports it), and the other engines
  still load.

**macOS downloads the Charis fonts too**, rather than asking the user for a zip — the
first draft only asked because I had no verified URL, which was equally true of the python
and git downloads it was happily making. It tries candidate URLs, verifies each download
actually contains `.ttf` files before installing anything to `~/Library/Fonts`, and keeps
`--fonts=<zip>`, the new `--font-url=<URL>`, and a `~/Downloads` scan as fallbacks. **The
current release is looked up, not pinned:**
`api.github.com/repos/silnrsi/font-charis/releases/latest` names the release's assets, so
nothing needs editing when SIL publishes 7.001. That endpoint is anonymous for a public
repo — no account or token — and its only limit, 60 requests/hour per IP, is unreachable
for an installer. curl fetches and python only parses, deliberately: the python.org
installer leaves certificate installation to a separate step the user may never have run,
so a python-side HTTPS fetch can fail on an otherwise working machine. A
`releases/latest/download/<asset>` URL was tried first and does **not** work, because that
form redirects to a *fixed* asset name while this project's asset names embed the version —
asking the API what the names are is the way round it. One verified `software.sil.org` URL
stays as an availability net for GitHub being unreachable, **not** as version tracking
(pattern `downloads/r/<family>/<Family>-<version>.zip`, filename **case-sensitive** —
`Charis-7.000.zip` serves, `charis-7.000.zip` does not); the older `CharisSIL-6.101.zip`
was dropped as redundant, since it could only be reached in that same situation and brings
a different family name. Either family name is fine: the missing-font check accepts both.
This is not cosmetic: the tested Mac fell back to
`.AppleSystemUIFont`, whose metrics differ from every other machine — which is what the
odd wrapping and wrong-sized buttons in the first macOS screenshots actually were.

**A shallow clone can't check out another branch, and now says so.** `--depth 1` implies
`--single-branch`, so the clone's refspec covers only the default branch and
`git checkout testing` fails with "did not match any file(s) known to git" — no ref for it
can ever arrive. The fix is two commands that cost nothing (`git remote set-branches --add
origin <branch>`, then `git fetch --depth 1` for the branch tips), and the macOS installer
now runs them right after cloning — for **named** branches, not `'*'`: an install can only
ever reach `main` and `program['testversionname']` (`vcs.py:1126` toggles between exactly
those two), so `'*'` would drag in every work branch on the remote for nothing. The
installer reads that branch name out of `main.py` rather than hardcoding `'testing'`, and
re-adds the branch it actually cloned, since `set-branches` replaces the list rather than
appending. The protocol is written into `azt/CLAUDE.md` for hand work,
and the Linux/Windows installers and `sister_repos.py::ensure()` need the same line when
they go shallow. This settles the open question in the shallow-clone decision — something
downstream *did* need other branches. **In-app branch switching was never affected**:
`vcs.py::fetch_tracking_branch()` already fetches
`<branch>:refs/remotes/origin/<branch>` explicitly, and its docstring names this exact
case, which is why it surfaced as a hand-editing problem rather than a bug.

**AGENDA (decided, not yet done): the first dependency install belongs in the
installer** for Linux and Windows too. Every installer stops at `git clone` today, so the first double-click spends
minutes downloading dependencies — after the user was told the install had finished.
`sync_requirements`' stamp check stays on the startup path (it is the rollout mechanism);
the installers should do the first expensive pass so the stamp already matches.

# Version 1.15.17

**The webview question is answered on paper, and the first thing that could sink it is now a
test anyone can run.** Documentation and one manual test; **no application code changed**.

- **NEW `tests/manual/keyman_input_check/`** — a self-contained page (plus `run_edge.cmd`
  and `run_pywebview.py`) that asks whether **Keyman types consistently into a browser
  engine**, the way it already does into tkinter. It ships in the repo, so a machine that has
  done `git pull` has it; tier 1 is a double-click and installs nothing. No target string:
  you type your own orthography, record a line, type it again, and the page diffs the
  codepoints — the failure mode in the one unresolved SIL report is *sporadic*, so a
  single-character check would only give false confidence. `tests/README.md` gains a
  **Manual tests** section. Not collected by pytest (`tests` is already in the import
  smoke test's `EXCLUDE_DIRS` and absent from its `PACKAGES`).
- **NEW `docs/adr/0004-ui-backend-direction.md`** — eight decisions (D1–D8) that were
  previously implicit and mutually contradictory across `Electron_Conversion.md`,
  `UIvTasks.md`, `CLAUDE.md` and the code. The load-bearing ones: tkinter keeps shipping and
  the selector must **fall back**, not start windowless; the second backend is **view-model
  pages**, not a widget-parity port; a mixed-backend page runs in a **subprocess** because
  `webview.start()` and Tk's `mainloop()` both demand the main thread; fonts stay
  installed-only with tone behaviour driven by the **`cv92`** font feature; and nothing
  enters `requirements.txt` until a page has replaced its Tk counterpart in the field.
- **NEW `requirements-webview.txt`** — opt-in, deliberately *not* `requirements.txt`, which
  is the rollout mechanism. Records that pywebview 6.2.1 is pure-Python and that pythonnet
  ships cp313 Windows wheels, so the `allosaurus` failure mode (a missing Windows py3.13
  wheel taking down the whole `-r`) does not repeat here.
- **the webview-when-to-finish item rewritten** with the research it asked for. The item's
  own gating unknown — WebView2 on Windows — is **answered: not a blocker** (in-box on
  Win11, on "the vast majority" of Win10 devices per Microsoft, per-user installable without
  admin from a 2 MB bootstrapper, one registry read to detect, Fixed Version as a floor). The
  "trigger" it asked for is replaced by a **value:cost ledger**, per Kent: *"The trigger …
  is its value outweighing its cost, in my opinion."*
- **Corrected, on the record, why the tone `Renderer` exists**: **font features** — tone
  letters with ligatures and without staves — **not** combining-mark stacking. Tk can only
  name a font *family*, so it can never reach a tuned build; PIL opens a *path*, which is
  why `utilities/fonts.py` lists the `-tstv` files first. SIL exposes the same behaviour as
  OpenType `cv92` (hide tone contour staves), `cv91`, `cv90` — which CSS can request
  directly and Tk cannot express at all. The `-tstv` preference is **not** to be removed:
  machines that have such a file get stave-free output, and removing it would take that away
  from everyone who has it.
- **FIX `CLAUDE.md`** stated that `TaskDressing` implements `tasks/ui_protocol.py::TaskUI`.
  It does not — **nothing imports `TaskUI`**. It is Phase 0 of the TaskBase/TaskWindow split
  (`UIvTasks.md:105-155`, *"Risk: Zero — no existing code changes"*), and the later phases
  shipped without it because the `__getattr__` bridges let Tk's names keep working. Only
  `drive_work` was ever adopted. Now described accurately, with the finish-or-delete decision
  filed as an agenda item rather than left as a doc that misdescribes the seam.
- **Three agenda items filed** out of this work: the ui_protocol finish-or-kill item,
  the lexicon-bare-after-NameError item (verified: `backend/core/lexicon.py:2020-2022` calls a bare
  `after(10*100, callback=…)` inside a `while` — `after` is undefined in that module and not
  exported by `utilities/`, so it raises `NameError` if reached), and
  the tstv font-availability item.

# Version 1.15.16

**Scroller sizing and row wrapping now answer to ONE number.** Kent, on the sort-into-groups
page: *"everything seems to be working correctly."* Rows hug when short, grow into the page's
margins when long, and wrap at the viewport edge instead of being clipped mid-word.

Three faults, all of them the same fault — two parts of the layout sizing themselves from
different measurements:

- **The box never followed the canvas.** `_do_configure_interior` set the canvas's *requested*
  width, but the canvas is gridded `sticky='nsew'` in a weighted column, so its actual width
  is the box's inner width and the request is ignored. The log said so plainly once it was
  asked to: `canvas 1133→957` three passes running with the live width stuck at 1133, because
  the box stayed at 1150 and stretched the canvas to fill it. Cycling to a shorter word
  therefore never hugged. `_do_configure_interior` now calls `windowsize()` in the same pass,
  so box and canvas come from one `_caps()` result and cannot drift.
- **The wrap budget came from the window, not the viewport.** `wrap_to_container` measured
  `container`, which on this page is the entire 1920px task window, and granted a row at
  x=545 `1920-545-120 = 1255px` of text — inside a 1034px viewport with no horizontal
  scrollbar. That 220px is exactly the clipped `rɛgim 'regime (of bananas)'` row. Each target's
  budget is now additionally capped at `capw - scrollbar - (its offset inside the scroller)`.
  A cap only, never a widening, so it cannot bring back the over-wrapping it replaced.
- **It had to be `capw`, not the live viewport.** Budgeting from the current canvas width
  closes the loop content→box→viewport→wrap→content, and that loop is visible as a 1440↔1034
  oscillation (`cellw` 1040↔837) down the tail of the same log. `capw` is what the scroller
  *may* grow to — pinned at 1479 across every pass — so the wrap settles in one pass instead
  of chasing its own output. It is also Kent's rule in the correct order: expand into the
  available space first, then wrap against it.

Also: the `windowsize()` failure path inside `_do_configure_interior` was logging at level 2,
below INFO. A failing box re-size was therefore indistinguishable from one that never ran —
identical symptoms, no evidence either way. Now WARNING. A diagnostic that can fail invisibly
costs more than it saves.

Known and harmless: `box=` trails `content=` by one pass, so a shorter row can briefly sit in
a viewport slightly wider than it needs — blank space to the right, never a clip.

Still open, in `azt/the scroller-sizes-from-layout item`: the per-site `reserve` values
are still picked rather than derived, and `availablexy` still walks up through scrolling
ancestors, counting scrollable content as consumed screen space.

# Version 1.15.15

**Row wrapping confirmed fixed by Kent on the sort-into-groups page, the verify page and
`midrib`** — the original complaint from 2026-09-02. Rows that fit stay on one line, long
ones wrap inside the viewport, and every row keeps its profile tag on screen.

- **`wrap_to_container` now HUGS BEFORE IT WRAPS**, which is what made it finally work.
  Kent's rule: *"most scrollingframes should hug short, unwrapped content, and expand to
  available window/screen size as possible, before forcing wrapping. then they should wrap
  nicely on that most available space."* The helper had been imposing the cell width on
  every target unconditionally — so a label that already fitted got wrapped anyway, which is
  how one-word-per-line survived several rounds of "fixes". Now it sets `wraplength=0`, reads
  `winfo_reqwidth()` (computed by Tk without any flush, so no synchronous X round-trip), and
  leaves the target alone if it fits; only an over-long one gets the full budget and wraps
  to that.
- **It also never ran at all before that.** `_apply()` was called once at bind time, when the
  container is still 1px wide, so it bailed on `width<=1`; the container then reached its
  final size without emitting another `<Configure>`, so nothing re-fired. Added a settled-
  geometry pass via `after_idle`. The symptom was not a wrong width but the OLD behaviour
  persisting, which is why two boxes on one page wrapped at two different widths.
- **Container chosen by measurement rather than a fourth guess.** New `DIAG-verify-wrap`
  printed the chain: `content=615 canvas=1 scrollframe=1 runwindow.frame=1489 toplevel=1920`.
  The canvas and the ScrollingFrame never get a width at all — so binding to either could
  not have worked in any timing, which also corrects my earlier claim that a
  content↔canvas feedback loop was to blame. `content` has a width but it derives from its
  children, so sizing children from it is circular. `runwindow.frame` is the shallowest
  widget whose width comes from the layout, and a new `targets_parent` argument separates
  what is measured from what is wrapped.
- **The sort-into-groups page was never wired.** `build_sort_layout` is a separate builder
  from `build_verify_layout`, so `midrib` still ran off the edge there while the verify page
  was fixed. Wired to `groupsFrame` (grid column 1, weight 1) with `maxdepth=5`, since those
  rows nest deeper. `reserve=400` was an explicit guess and has landed about right.
- **Status window, first message: two remaining causes.** `_wraplength()` asked
  `self.scroll` BEFORE `self`, i.e. the one widget carrying `grid_propagate(0)` and therefore
  sitting at a small default, and accepted anything over **120px** as reality — ~140 passes,
  returns 100, one word per line. Window first now, floor raised to 400. And `_rewrap()` ran
  only from `_on_resize`, which bails when the size hasn't changed, so a window that reached
  its size and stayed there never repaired its first message; `add()` now schedules a rewrap
  after idle, debounced through the same job.
- **`Progressbar.current()`'s throttle removed.** It was making the wait dialog arrive late —
  *"showing half painted, then fully painting just before closing, making it not really do
  what it's there for"*. A late wait is worse than none: the user sees exactly the half-built
  page it exists to hide, and it now matters structurally because the empty-page guards
  depend on a live wait. Only the `update_idletasks()` → `update()` swap is kept.
- **`runcheck`'s preparation wait no longer asks to reveal.** Named by the guard's own new
  stack line — `EMPTY PAGE (waitdone) | the wait said 'Getting ready to sort…' | called
  from: … ← sorting_engine.py:651:runcheck`. That wait covers the presort and hands off to
  `maybesort`, which raises its own wait and builds; asking to reveal on completion asked to
  reveal a page it never fills. `thenshow=False`.
- **The empty-page report says something useful now.** `'Run Window'` is every run window's
  title, so the first version identified nothing (*"Wow; that's not very informative"*).
  Every occurrence logs at INFO with the **wait's own message** and the task; once per
  distinct **call path** a WARNING adds the azt-only caller trail. The task is found by
  walking up to four hops, since a run window is `ui.Window(task_window)` and the task hangs
  off its parent.
- **`availablexy`'s flooring message rewritten** after a full run showed the sibling total
  climbing monotonically, +126px per sort-group button, `1033 → 2671` against a 1170px
  screen, with maxheight following it through zero (`137 → 11 → −115 → … → −1501`). One
  condition, not two — an earlier same-day version of this line split on the sign and claimed
  a small positive value meant the page was genuinely full. It doesn't: eleven buttons at
  126px exceed the screen **because they are in a scroller**, where that is normal.
  `_measure_siblings` is subtracting scrollable CONTENT from the screen as though it were
  consumed real estate; its guard skips siblings whose immediate parent is a
  Canvas/ScrollingFrame, but the walk goes UP, so enclosing levels are still summed.
- **Tried and reverted the same session: capping `ScrollingFrame` from its parent's width.**
  It clipped the status board's progress table to ~110px. "Ask the parent" moves the
  content-drives-box circularity up one level rather than breaking it — a parent that is
  itself content-sized hands down a small number — and a `MIN_PLAUSIBLE=300` floor let a bad
  number through while looking like caution. Filed as
  `azt/the scroller-sizes-from-layout item`, whose first task is now establishing, by
  measurement per page, which widget has a layout-derived width all the way up.
- Logging: `PART_BYTES` back to **10MB** (settled by measurement — 3.5MB of parts compress
  22:1, so part size never governed emailability, only how big one file is to read);
  `restartmark.mark()` stamps **`'test': True`** via a now-public `logsetup.under_pytest()`,
  so a marker says it came from a test instead of leaving that to be inferred from a missing
  version.

# Version 1.15.14

`pytest` green. **Four NBQ pages were avoided in one of Kent's runs** — the first hard
evidence the guards catch real events rather than hypothetical ones. Everything here follows
from what that log then failed to tell him.

- **`Label.wrap()` no longer overrides a caller that measured its own width.** It took
  `min(asked, maxwidth)`, and `availablexy`'s maxwidth is screen-minus-siblings — the right
  question ONLY for a fullscreen kiosk page. Everywhere else the caller knows the box it is
  in, and `min()` discarded that knowledge whenever the screen-derived figure was smaller.
  **One line, three bugs in two days:**
  - the status window computed its own width in `_wraplength()` precisely to avoid the screen
    figure, set it, called `wrap()`, and had it overridden — with a comment asserting `min()`
    would "bound it to the window", which is not what `min()` does. Its `_rewrap()`, whose
    entire purpose is repairing the first message once the window is mapped, re-clobbered its
    own good value every time, which is why that repair never worked.
  - chooser labels wrapping at 3–4 letters inside full-width cells.
  - frames clamped to 200px boxes — the "unreachable buttons" half of the same warning.
  - Two call sites had hand-worked around it and a third documented the wrong model of it;
    that's the signal the DEFAULT was backwards, not that three callers were careless. Now an
    explicit `wraplength` wins outright and `maxwidth` is the fallback for callers with no
    better number. A label wider than its box is a visible, reportable bug; a label silently
    narrowed to a few characters looks like a font problem and has cost days.
- **Status window: the bad wrap was the FIRST message, not the last.** Kent corrected my
  reading — messages stack newest-on-top — which picks the *timing* cause over the
  sibling-accumulation one: before the window is mapped a `ScrollingFrame` sits at a small
  default, exactly as `_wraplength`'s own docstring warns. `add()` and `_rewrap()` both now
  set `wraplength` directly instead of via `wrap()`. Note this was NOT covered by the
  `maxwidth_measured` guard added the day before: that rescues a measurement below
  `MIN_AVAILABLE=200`, and an unmapped ScrollingFrame's default is wrong but plausible, so
  the floor never engages.
- **`wrap_to_container` was measuring the wrong widget on the verify page.** I bound it to
  `buttonframe.content` — the frame that scrolls *inside* the viewport. It carries
  `grid_propagate(0)` and is sized BY its children, so measuring it to size those same
  children is circular and settles small: rows collapsed to ~2 characters
  (`be/gg/a/—/'be/gg/ar'`). New `targets_parent` argument separates what is measured from
  what is wrapped; the verify page now measures `buttonframe.canvas`, the fixed viewport.
- **The empty-page report said nothing useful, twice over.** `'Run Window'` is every run
  window's title, and the site lines named the widget path
  (`.!taskwindow.!taskwindow.!window3`) — so four avoided pages produced four lines that
  identified none of them, and a single deduped report line. Kent: *"Wow; that's not very
  informative."* Rebuilt around what the caller is actually hunting:
  - Every occurrence now logs at INFO with the **wait's own message** and the task —
    `EMPTY PAGE (waitdone) | not revealed | the wait said 'Gathering groups' | task SortV,
    window 'Run Window'`. The wait message names the operation that finished with nothing to
    show, and it was already in `ww.l1['text']`.
  - Once per **distinct call path**, a WARNING adds the azt-only caller trail
    (`… ← sorting_engine.py:768:maybesort ← …`), which is what distinguishes one bug hit four
    times from four bugs. Dedupe was keyed on the site alone, which collapsed Kent's four
    events into one line and threw away three quarters of the evidence.
  - The user notice stays once per site: four notices for four pages in one run teaches the
    user to ignore it.
  - The sites' own log lines are deleted as duplicates. `NOTHING BUT QUIT` is kept — it is an
    established grep token in the docs and the agenda.
  - Own-module frames are dropped by FILENAME, not by a frame count, so the trail can't be
    silently shifted by an edit to the reporter.

# Version 1.15.13

`pytest` green. The logging build Kent is about to run one test against — the venv-part fix
and the 1MB cap are what that test is for.

- **The venv relaunch no longer starts a new log part.** Every run was leaving a ~370-byte
  `_001` holding exactly two lines — "Relaunching inside the virtual environment" and the
  restart marker — with the real run in `_002` (Kent 2026-09-03). The per-process rule is
  paid for by the CONFIRMED restart, where the predecessor deliberately stays alive until the
  successor signals and both log throughout; the venv relaunch is not that, since the parent
  writes those two lines and exits. So a new part bought nothing and cost noise in the
  directory plus an extra member in every pack. Gated on `AZT_VENV_RELAUNCHED`
  specifically — NOT `launched_by_restart()`, which is true for both kinds of continuation
  and only one of them is safe to share a file with. Safe because the handler opens
  `mode='a'`, so it appends after those two lines. Worst case is a two-line interleave in
  the moment between the parent's last write and its exit.
- **`PART_BYTES` temporarily 1MB** (was 10MB), so a rollover is observable in a normal
  session — at 10MB it needs a very long or very chatty run, which is why the rolling
  machinery had never actually been watched work. What 1MB proves is `_nextpart` allocating
  FORWARD and `sweep` keeping `RUNS_KEPT` runs, neither of which depends on the threshold,
  so this is a test convenience and not yet a policy decision. Kent to decide after the run;
  the trade is recorded in `azt/the modernize-logging-rotation item` (10MB = few large
  parts; 1MB = more parts per run, numbered forward, so a long day can reach `_020`).
- **An empty page now says so on screen**, not only in the log. New
  `visibility.report_empty_page(where, window, outcome)` logs `EMPTY PAGE` (the grep token)
  and posts one status-window notice per site per session, from all three detection points:
  `deiconify` (which still reveals), `waitdone` and `on_quit` (which now decline).
  - Kent's framing, and the reason this is worth more than another log line: NBQ ("nothing
    but Quit") and NWAA ("no window at all") are the same finding — an empty page — differing
    only in what the guard did about it. The useful distinction is whether **we noticed**:
    noticed means "go to the log and report the line", unnoticed means "find the stack trace
    and start from cold". A notice turns every remaining instance into the first kind.
  - It also accepts that the REMEDY is caller-specific — rebuild, skip, or reveal later
    depends on what the caller was attempting, and a guard cannot know that. Detection and
    notification are the guard's whole job.
  - Goes to the STATUS WINDOW, never into the page's `frame`: a notice gridded into `frame`
    would make `has_content()` read the page as built and hand the other two guards a
    legitimate-looking reveal target. Same reason `QuitOnlyGuard` raises a wait rather than
    gridding a message. User-facing text says the page was skipped, the data is fine, and to
    send the log.

# Version 1.15.12

- **Stopped predicting widths: one `<Configure>`-driven wrapper for both pages.** New
  `ui.wrap_to_container(container, cols, reserve)` binds on a container and, on each real
  width change, sets every descendant's `wraplength` to `width/cols − reserve`. The premise
  is that **a width predicted from anything other than the box the widget is actually in is
  a guess** — and both pages that needed it were guessing wrong in opposite directions:
  - the chooser asked `tk_root.winfo_width()`, the HIDDEN root, permanently 200×200 →
    53px wraps, breaking words mid-syllable. Substituting the window's own width then
    *overshot*, because the buttons live in a notebook narrower than the window (~763px of
    ~1140px in Kent's capture) — 304px of wrap in a 254px cell.
  - the verify page passed **no wraplength at all**, so each row was as wide as its string.
    A form plus two glosses ran ~1350px, off the right edge, taking its profile tag with
    it; and since that frame does not scroll horizontally (Kent), the text was simply
    unreachable. Kent's `midrib` row.
  - Reads each widget's own `columnspan` from `grid_info`, so the chooser's row-filling last
    button gets its full span without the caller tracking it. Subtracts an image's width
    only when `compound` is `left`/`right` — the verify page's row illustration costs text
    width, the chooser's `compound='top'` icon doesn't.
  - Three hazards handled, each of which would have made it useless or harmful: **8px
    hysteresis**, because setting `wraplength` relayouts and re-fires `<Configure>`;
    **target-count tracking**, because verify rows are STREAMED in by `drive_work` after the
    bind, so a width-only guard would wrap the first rows and none of the rest; and
    **`add='+'`** on the bind, so it can't displace `ScrollingFrame`'s own `<Configure>`
    handler. No `update()`/`update_idletasks()` inside it, per
    `azt/the Wayland freeze audit`.
  - No-op mirror added to `ui_webview`, which would otherwise `AttributeError` on the
    chooser: a browser wraps text in its containing box already, which is what the tkinter
    helper is emulating by hand.
  - Build-time `wraplength` values are kept as starting points, so a page that never gets a
    `<Configure>` still has something. `reserve=96` on the verify page is the one number
    picked rather than derived — it's the dial if `midrib` still clips or wraps early.
  - **Not changed:** verify row frames stay `sticky='w'`, so rows remain content-sized
    rather than uniform full-width. Wrapping alone should return `midrib` and its tag to the
    page; making rows uniform is a separate look-and-feel call.

# Version 1.15.11

`pytest` green.

- **THE CHOOSER WRAP IS SOLVED — from a screenshot, not the field log.** Kent's Zoom capture
  of OBT's screen showed the labels breaking **mid-word**: `Ajou/ter`, `Enre/gistr/er`,
  `sylla/bes`. A mid-word break means `wraplength` is narrower than one word — ~4-5
  characters, ~50px — and working back through `int(avail*.8/bpr)` puts `avail` at about
  **200**. 200 is **Tk's default root geometry**: `avail` was reading
  `self.program.tk_root.winfo_width()`, and since every real window in this app is a
  Toplevel, the Root has no children, never grows past 200×200, and reports 200 for the life
  of the process. The `if avail < 100` guard only ever caught the *unmapped* root (which
  reports 1).
  - Now reads `self.winfo_width()` — the chooser window the buttons actually live in — with
    the fallback threshold raised to 400px (no real chooser window is narrower, so anything
    smaller is Tk's default or a stale read from the withdrawn rebuild in `gettask`), and
    the fallback is the work area rather than the raw screen.
  - This is the cause `azt/the chooser wrap/xpad item` listed as the open question and
    `DIAG-chooser-xpad` was added to answer, so **the field round-trip is no longer needed
    for it** — though the DIAG stays, since it will now confirm the fix in one line
    (`avail` should come back as the window width, not 200).
  - Not yet done, and the remaining imprecision: the wraplength is still computed once at
    build time from a window width, so a resized window keeps the old wrap. Recomputing on
    `<Configure>` is the complete answer.

**This is the version going to the field**, so the number is here to be the one in OBT's
banner — the other fixes are described under 1.15.10, which never shipped; nothing is
duplicated here.

What the returning log should be read for, in order of what it settles:

- **`DIAG-chooser-xpad`** — one line per tab. The whole reason for the trip. `avail` small
  ⇒ the `avail < 100` threshold is the wrap bug; `maxwidth (unset — wrap() never ran)` ⇒
  `availablexy` was never involved for those buttons and the asked-for wraplength is the
  whole story. See `azt/the chooser wrap/xpad item` for the full reading table.
- **`Profile scrub: … is not a profile … clearing the sort and the confirmed profile`** —
  the `NAV` repair firing. Expect it for their 9 words, once each. Its absence means the
  scrub didn't run, not that the data was clean.
- **`waitdone: NOT revealing … nothing was built in its frame`** and
  **`not revealing … on the way out of …`** — the two NBQ guards declining. Each one is a
  page that would previously have been a fullscreen Exit-only screen.
- **`waitdone: revealed … without draining`** — Wayland only, so NOT expected from a
  Windows machine. If it appears there, display detection is wrong.
- **`Not a check, so not going into the status`** — now once per distinct name, and it no
  longer blames the collab daemon for azt's own `#C-slice`.
- **`availablexy floored …`** — still warns, but the floored value is no longer used as a
  layout number.
- One pack per run, named `azt_log_<runid>.tar.xz`, sharing the timestamp with
  `log_<runid>_00N.txt`.

# Version 1.15.10

- **BLACK SCREEN / HANG: `waitdone` now maps before draining on every display server.** Kent
  hit a completely black screen with the main thread wedged inside Tk's `update()` at the
  `else` branch of `waitdone` — and with **no Python frame above it**, so it was stuck in
  Tk's C code, not waiting on any of the app's own threads. That branch drains into a window
  that is still WITHDRAWN, which is exactly the shape the Wayland branch was written to
  avoid (faulthandler-confirmed once before, 2026-07-13, wedged revealing a verify page).
  - **CORRECTION, same day: the branch removal is NOT the fix for that hang.** I first read
    the `Display server: ? (USING_WAYLAND=False; …)` boot line as evidence and concluded the
    unsafe branch had been taken by fallback — but that line is from OBT's WINDOWS machine,
    while the traceback is from Kent's Linux box (`/usr/lib/python3.13`, `/home/kentr/…`).
    Reasoning across two machines, for the second time in one day. In the build where
    `waitdone` line 1600 was executable, 1600 is the `parent.update()` INSIDE
    `if USING_WAYLAND:` — i.e. after `deiconify()`, the map-first order. So that machine had
    `USING_WAYLAND=True`, already took the safe order, and `update()` deadlocked regardless.
    Kent then confirmed it directly: `Display server: wayland (USING_WAYLAND=True; Wayland
    update guard OFF)`.
    **`update()` can wedge in Tk's C code with the window already mapped**, which is what
    `WAYLAND_UPDATE_GUARD` exists for — and that toggle defaults OFF, so `UI.update` called
    straight through (visible as `ui_tkinter.py:1320 update` in the stack).
  - The branch removal is kept on its own merits — one order is simpler than two and
    map-first is safe everywhere — but it closes a hazard for machines whose display server
    is UNKNOWN, not the hang actually observed. Map-first is ordinary
    X11 practice — and the only argument for the other order was cosmetic (paint while
    hidden so no unpainted window shows), which doesn't apply: the wait dialog is still up
    and covering the screen, as the function's own header says. Nothing was left to weigh
    against a hang.
  - **On Wayland, `waitdone` no longer drains at all** — it reveals and lets Tk repaint from
    its own event loop, logging that it skipped the drain. Done at this call site rather
    than by flipping the `WAYLAND_UPDATE_GUARD` default, because a global rendering change
    deserves its own decision; but note the guard being OFF on Wayland is now implicated in
    two separate wedges (this one, and the `_configure_canvas → update_idletasks` freeze
    recorded at `ui_tkinter.py:1411-1415`), so that default is the standing hazard. Cost of
    the skip: a heavy page can show unpainted for a frame after the dialog goes, instead of
    being painted behind it. Not in the same category as a hung app.
  - Not the cause, but visible in the same traceback: two worker threads waiting in
    `socket.create_connection` for the collab daemon. The timeout IS passed
    (`urlopen(req, timeout=timeout)`), so they were not hung — but `rpc.call` defaults to
    300s, and for a **loopback** connect that is the wrong ceiling: `127.0.0.1` connects in
    microseconds or fails. Meanwhile the blocked thread is a LIFT write, so `self.writing`
    stays true for up to five minutes and the app's own write/restart paths wait on it. A
    short connect timeout with the long timeout kept for the response belongs in
    `azt_collab_client` (canonical, shared with the recorder and viewer) — not changed here.
- **NBQ producer #2: `waitdone` revealed a page before anyone knew there was anything in
  it.** From Kent's log — `waitdone: update+reveal 1.1s` revealed the sort window, and only
  THEN did `maybesort` find `'groups': []` for (Noun, CCVCVC, V1) and return without
  building anything and without withdrawing. `waitdone` now applies the same rule as
  `on_quit`'s parent reveal: no window is revealed whose `frame` is empty, and the skip is
  logged so a missing page is named rather than guessed at. The wait still deactivates
  either way — this changes WHICH window is left up, not whether the wait closes.
  - **That input is normal, not an anomaly** (Kent): a slice-check with `tosort=True` and no
    groups yet is how EVERY slice-check begins — groups come into existence as the user
    sorts. So the empty reveal was reachable in ordinary first-time use of any unsorted
    slice, not in some corner case. Both of Kent's sightings were the same slice reaching
    that state.
  - Fixed at the reveal rather than in `maybesort` because the ordering is the general
    shape: raise a wait, do the work, and only afterwards learn whether there was anything
    to show. Many callers have that shape; the reveal is the one place they all pass
    through.
- **A log line of mine named a cause it hadn't established.** The new
  "not a check" warning explained every rejected annotation as a collab merge marker — and
  the first one it actually reported was `#C-slice`, azt's own bookkeeping annotation
  (Kent saw it). Same fault as announcing an action before its gate: it points the reader
  the wrong way and costs a round trip. Now it reports the fact, adds the daemon note only
  when the name really is one of theirs, and speaks once per distinct NAME rather than once
  per run.
- **The log pack is named for the RUN, not for the moment it was made.** It used the current
  time, so a run whose parts were `log_2026-09-02T154319_001/_002.txt` produced
  `azt_log_2026-09-02T154553Z.tar.xz` — three different timestamps in one directory for one
  run, costing a moment each time to see they belong together (Kent 2026-09-02). Now
  `azt_log_<runid>.tar.xz`, sharing the id with its parts. Safe because **a later pack is a
  strict superset of an earlier one**: the bundle is `runfiles()` (every part of the run)
  plus any restart marker, so a second pack holds the same parts with more appended to the
  tail one. Nothing is lost by keeping one per run, and the newest is always the most
  complete — hence `tarfile` mode `'w'` instead of `'x'`, which would otherwise refuse the
  second pack and hand the caller the path of the older, smaller one.
- **`NAV`: root cause found, and it was laundering, not corruption.** Kent found it in this
  function's own log line — *"Syllable presort: NA → NAV to fit confirmed primitives
  (#C=C C#=V syls=1)"* — and reproduced it end to end on the word `to`. The chain: a user
  skips a word, which parks it in the `NA` group; `scrub_sorts_to_primitives` (a load-time
  pass) reads that sort annotation and hands it to `constrain_presort_profile` as the word's
  profile; the conformer makes it fit the confirmed primitives by appending the `V` that
  `C#=V` demands; and the result **passes validation**, because `_segment_type` reads
  anything that isn't `V`/`Ṽ` as a consonant — so `NAV` is C-initial, V-final, one vowel
  run, exactly the confirmed class. It was then written back as both the legal sort and the
  confirmed `…-x-cvprofile`, while `whole-word lc verification` still said `lc=CV`.
  - **The general lesson, worth more than the fix:** conforming an input that isn't of the
    expected KIND doesn't fail, it launders. The output satisfies every constraint we
    thought to check and is still nonsense — and it looks enough like a profile to survive
    review, which a crash would not have.
  - `constrain_presort_profile` now refuses by VOCABULARY at the door
    (`illegal_profile_symbols`, the same `profilelegit` test the machine path and the
    by-hand entry page apply), returning the input UNCHANGED rather than `Invalid`, because
    `NA` is a meaningful parking value and a skipped word must stay skipped.
  - `scrub_sorts_to_primitives` now skips `('NA','Invalid')` — the pair every other reader
    of a sort annotation uses (`sorting_engine.py:1337`). It had only `Invalid`, which is
    the whole bug at the caller: `NA` is not a profile to repair, it is a decision to leave
    alone.
  - **Repaired in this build, per Kent** ("ship the repair with this build"), so a field
    file self-heals on open rather than needing a second round trip.
    `scrub_sorts_to_primitives` gained a case (1b): a sort annotation that is not made of
    profile symbols has BOTH the annotation and the confirmed profile cleared, and the sense
    is named in the log. Necessary as a separate case because the new door guard returns
    such an input unchanged, so case (2) sees `legal == anno` and does nothing. The remedy
    is the one this pass already applies at (3) — the word loses its trusted profile, drops
    out of segmental slicing, and the profile-setup trigger asks the user — which is the
    honest state, since nothing ever legitimately sorted these words. The
    `'<profile> lc verification'` fields are left alone, as at (3).
  - **A silent no-op caught while writing that repair**, worth recording because it would
    have passed review: clearing the annotation with `False` does nothing.
    `Annotation.myvalue` clears only on `''` (`elif value == '':`), and `False == ''` is
    False in Python, so `False` falls through both branches and returns the unchanged value
    — while the log line above it claimed a repair. `cvprofilevalue(…, False)` IS the clear
    idiom on its own path, which is what makes the mistake easy. Two neighbouring APIs, two
    different sentinels.

**Ships to a field machine for a log — the DIAG line added in 1.15.9 is the point of this
build.** Two independent causes of early wrapping are fixed and one measurement is
deliberately left alone; the log says which was actually biting.

- **An unmeasurable `availablexy` result is no longer used as a layout number.** The floor
  (`MIN_AVAILABLE=200`) stopped absurd values reaching layout, but 200 then *became* the
  layout number — and nobody measured 200. `availablexy` now records
  `maxwidth_measured` / `maxheight_measured`, and the two places that laid out against the
  floored value stop doing so:
  - `Label.wrap()` — `min(asked, 200)` wraps text after 3–4 letters at the button font size
    while the button stays full width, leaving the label in a narrow strip with a large gap
    to the cell edge. When the measurement failed it now uses what the caller asked for
    (computed from the window or screen), falling back to the work area.
  - `Frame` auto-sizing — `min(200, content)` shrinks a frame to a 200px box whatever it
    holds, which is the *unreachable buttons* half of what that warning has been predicting
    since 2026-08-31. When unmeasured, the content decides; a frame bigger than the screen
    is a visible problem rather than a silent one.
  - **The measurement itself is untouched, on purpose.** `_measure_siblings` subtracts
    siblings from the SCREEN, so any page whose content is legitimately larger than the
    display (worst observed: 4689px of siblings against 1080) goes negative *by
    construction*. Budgeting against the parent's allocation instead is a real change to how
    every page sizes itself, and not something to do in the same build as a field
    diagnostic. Until then the honest thing is to know when the answer is unusable, which is
    what these flags provide. Raised by Kent after it came up three times in one day:
    *"can we not address those more directly?"*
- **The chooser's last button wrapped at a third of its own width.** `columnspan` is correct
  — item `n` sits at column `n%bpr`, so `bpr - n%bpr` columns remain — but `wraplength` was
  `screen_wrap/bpr` regardless, one cell's worth. On the Reports tab (13 items, `n=12`,
  column 0) that is a button spanning all three columns with text wrapped at ~512px of
  ~1900px. Now `screen_wrap*columnspan/bpr`; unchanged for every other button, whose span
  is 1.
- Removed a dead branch in `_populate_chooser_tab`: `elif optionlist_maxi > 9: bpr=3` set
  `bpr` to the value it already had, while reading as though 11+ items were a special case.
  Collapsed to one expression with the off-by-one stated — `optionlist_maxi` is the last
  INDEX, so `== 3` means FOUR items → a 2×2 grid.
- **Still unfixed, and the DIAG's main question:** `avail = tk_root.winfo_width()` with
  `if avail < 100` falling back to the screen. That threshold catches only an *unmapped*
  root (which reports 1). A root mapped at, say, 300px passes it and yields
  `int(300*.8/3) = 80px` — 3–4 letters, in a cell still a third of the screen wide. This is
  the closest match to the reported symptom, but changing the threshold on a guess would
  mask the evidence, so it waits for the log. `maxwidth` showing
  `(unset — wrap() never ran)` will mean `availablexy` was never involved for these buttons
  and the asked-for wraplength is the whole story.

# Version 1.15.9

Four field-diagnosed faults, all from OBT's nml project and Kent's own reproduction.

- **DIAG-chooser-xpad** (diagnostic, no behaviour change): chooser labels wrap after 3–4
  letters with a large gap to the cell edge on a field machine. Reading the code yields two
  candidate mechanisms it cannot separate — the wraplength `_populate_chooser_tab` asks for
  (`avail*.8/bpr`), versus what `Label.wrap()` reduces it to (`min(wraplength,maxwidth)`,
  where `availablexy` floors `maxwidth` at `MIN_AVAILABLE=200` after `_measure_siblings`
  counts the OTHER columns' buttons as consumers of this button's width). One line per tab
  now prints asked-vs-live wraplength, `avail`, the root width, `maxwidth` (or "wrap() never
  ran"), padx/ipadx, font size and requested width. An earlier guess that
  `uniform=category+str(c)` caused this is **withdrawn** — putting each column in its own
  uniform group of one does defeat the intended equal thirds, but that produces uneven
  columns, not a 3-letter wrap.

- **NBQ: found the producer, and closed the class.** A task on its way out re-reveals its
  parent — `ui_tkinter.py:1378`, `if not self.parent.iswaiting(): self.parent.deiconify()` —
  and `chooser.gettask` withdraws the chooser one line *before* calling the outgoing task's
  `on_quit`, so the chooser came straight back up with no notebook built and sat there for
  the whole `whatsdone()` + tab build (~2.8 s on a field machine) showing nothing but the
  `outsideframe` Exit button. Traced from a log where all three tab lists built
  successfully, which is what ruled out the build and pointed at the reveal; the
  `set TNotebook.Tab.background` lines identify it as the FIRST build, reached from
  `chooser.py:99`.
  - Fixed at the call site: the rebuild now runs inside `self.ui.waiting(…)`, so
    `iswaiting()` is true when `on_quit` gets there and the premature reveal is suppressed —
    the wait is load-bearing, not decoration, and the user gets a named wait instead of a
    blank page.
  - Fixed as a **class**, per Kent: *"we shouldn't be making pages visible, counting on them
    having meaning later."* That deiconify now also requires `has_content(parent)`, so no
    window is ever revealed with an empty `frame`. Reuses `visibility.has_content` — the
    same predicate `QuitOnlyGuard` uses for this exact question, and it tests `w.frame`
    because Exit lives in `outsideframe`; a second copy would drift the way `_is_syl_prep`
    already has between `ui_shell` and `alphabet_chart`. Imported in-function, since
    `visibility` does `from frontend import ui`. **The skip is logged**: a page that should
    have appeared and now doesn't is named in the log rather than becoming a silent
    no-window for the watchdog to describe vaguely. The webview backend needs no parallel
    change — its `on_quit` never deiconifies a parent.
- **The collab daemon's merge marker was showing up as a CHECK in the status field.** azt's
  checks are internally defined (`Analysis.renewchecks`), but the STATUS set is
  file-derived: `generate_status_by_annotations` reads annotation NAMES, and that name space
  is shared with `azt_collabd`, which stamps
  `<annotation name="azt-lift-conflict" value="ours|theirs"/>` on the parent of a merge
  conflict. Nothing reserved a namespace, so it arrived as a check with groups
  `ours`/`theirs` — and since no sense carries an `azt-lift-conflict=ours` code, as a slice
  that can NEVER verify: permanent outstanding work. Worse, `cvt_of_check` returns None for
  it and `checkslicetypecurrent` (`analysis.py:2062-2065`) DELETES None kwargs and
  substitutes the CURRENT value, so it was filed under whichever cvt happened to be selected
  — a real branch, participating in that cvt's `tosort`/`done` bookkeeping. Three layers,
  each doing something the others can't:
  - **Admission gate** — `generate_status_by_annotations` now refuses any name
    `cvt_of_check` can't place. That IS the allow-list Kent asked for; `_checkcodes_by_cvt`
    is the registry and needs no second list, and it fails CLOSED. Tone is unaffected
    (`generate_status_by_tone_groups` is separate and hardcodes `cvt='T'`). NB this also now
    excludes the `#C-slice`/`C#-slice`/`syls-slice` annotations, consistent with
    `_is_syl_prep` already stripping them from the board.
  - **Scrub** — `scrub_foreign_status` clears what is already stored, because the cycle
    cannot self-heal: `StatusDict.__init__` copies the stored dict in verbatim,
    `dictcheck`/`build` only ADD, and `storesettingsfile` dumps the whole object back over
    the JSON, so a bad node loaded at boot is written straight back out for ever.
    Deliberately NARROWER than the gate — it removes only names affirmatively known not to
    be ours (`is_foreign_annotation`), since a check code from an older build fails the gate
    too and may hold real work. **Fail closed on writes, conservative on deletes.**
  - **Read filter** — `allcheckswdata`/`allcheckswCVdata` filter at the two file-derived
    getters, covering the board, task check lists and reports in one edit, and keeping a
    stale board clean in the window before a refresh runs.
  - Reserved prefix `azt-` for tooling-written annotations (already the daemon's own
    practice), so the next marker it adds is ignored without another edit. Not `x-`: `-x-` is
    the private-use subtag in every lang tag here.
- **A hand-typed profile could be any letters at all** — the `NAV` hunt. Page 2 of the
  phase-2 profile picker validated SHAPE only, and `_segment_type` reads anything that isn't
  `V`/`Ṽ` as a consonant, so `profile_fits_class('NAV','C','1','V')` returns True: `NAV`
  reads as C-initial, V-final, one syllable. With `submit()`'s `.upper()`, a typed `nav`
  became a real sort group that 9 words were then sorted into (annotation `lc=NAV`, machine
  profile `CV`, nothing verified, and no `NA` anywhere in the file — so not a skip). New
  `params.illegal_profile_symbols` applies the SAME `profilelegit` test the machine path
  already applies (`profiles.py:336` clamps to `Invalid`), checked BEFORE the shape test,
  naming the offending characters: *"‘A’ is not C or V."* Ruled out along the way: skip
  (`setitemgroup` writes the group verbatim, and `:137-140` asserts the round-trip — Kent
  confirmed by deliberate skip, which wrote `lc="NA"`), and `_default_profile` (builds
  `'CV'*s` literally, only TESTS the edges).
  - **Still open**: `sorting_engine.py:326` writes a group name into `…-x-cvprofile` with no
    legality check. The entry page is now guarded, but that writer trusts whatever group
    exists — it is what turned a typo into stored profile data. And OBT's 9 words still
    carry `lc="NAV"`; this stops new ones and repairs nothing.
- **Skip did essentially nothing.** It wrote the parking group `NA` into the sort annotation
  and left the CONFIRMED `…-x-cvprofile` in place — and that is what slicing and
  verification read, so the word stayed a verified member of the profile it had just been
  skipped out of. The only observable effect was the Task-2 board drawing the cell unsorted
  (`sorting_engine.py:1337` reads the annotation): a visible contradiction with no
  substance. `NA` is documented as parking — *"NA parks unsortable words"*
  (`alphabet.py:333`), *"not this one now… so it comes back"* (`sorting_engine.py:1489`) —
  and neither held, because nothing thought the word had left. `marksortgroup` now clears
  the confirmed profile when parking a word in `NA` on the profile sort, the same write the
  verify path makes for an unverified group. Per Kent, the leftover `lc=<profile>` codes in
  the whole-word / profile-class fields are left alone: indistinguishable from the leftover
  verification any re-profiled word carries, which the design already acknowledges.

# Version 1.15.8

- **"No email program" still said nothing, watched live by Kent** (a user clicked send-log:
  folder opened, no mail client appeared, no message). Two independent faults, either
  sufficient:
  - **The detection was inferred from the dispatch, and on Linux that inference is wrong.**
    `xdg-open` does document exit 3 as "no application found", but in a desktop session it
    delegates to `gio open`/kde-open, which exit **0** whether or not anything handled the
    scheme — so we concluded "a client took it" and stayed quiet by design. New
    `utilities.mailto_configured()` ASKS instead: `xdg-mime query default
    x-scheme-handler/mailto` (the registration itself) on Linux, the
    `HKCR\mailto\shell\open\command` key on Windows (no subprocess), None on macOS where
    there is no cheap query and `open`'s exit code remains the only test. Exit 0 from
    xdg-open now reports *unknown*, not success. Asked BEFORE dispatching, so the answer
    also arrives before the click has had time to look ignored, rather than after a
    30-second wait on a desktop portal.
  - **The notice was built on the worker thread.** `open_mailto` runs off-thread (xdg-open
    can block for a long time) and its `on_result` therefore runs there too — and the
    handler called `NotifyUser` directly, which constructs a Toplevel and calls
    `winfo_exists`/`after_idle`. Tk is main-thread-only, so the window silently never
    appeared. Now the synchronous check reports on the calling thread, and the macOS
    fallback path marshals through `root.after(0, …)`. The docstring says so in capitals,
    because this is invisible in code review and produces no error.

- **FIX to 1.15.6: `fetch_tracking_branch` called a helper with UI side effects.** It used
  `findpresentremotes()`, which is not a read-only lookup — it offers the user a USB drive
  and does `self.program.taskchooser.withdraw()` — so a git primitive was reaching into UI
  that need not exist yet, and it raised `'App' object has no attribute 'taskchooser'`
  (Kent 2026-09-02). It failed SAFELY (logged, returned False, and the existing
  `origin/testing` carried the checkout) but silently skipped the refresh, which is the
  entire reason the call is there: on an install older than its clone, `origin/testing` is
  stale and you would be reset to old code with no sign of it. Now reads `remoteurls()` —
  the stored dict, no side effects — plus git's own remote NAMES, which are equally valid
  fetch targets and which `isinternet()` resolves to URLs.

- **`writelzma()` made two archives and returned the wrong one**, so every caller named a
  file holding a fraction of the evidence — spotted by Kent, seeing the email name
  `log_…Z.xz`. It wrote a plain-lzma copy of the CURRENT PART only (the original one-file
  assumption) *and* a tar of every part, the latter named `<already .xz> + '.tar.xz'`, hence
  the doubled extension. The return value was never updated when the tar was added. Now one
  archive, `azt_log_<timestamp>.tar.xz`, containing the run's parts and any restart marker,
  and that is what is returned and named. The single-file copy is deleted rather than fixed:
  its contents are a strict subset of the tar, nothing in azt ever opened it, and neither
  format opens natively in Windows Explorer, so there was no convenience argument for it
  either. NB anything globbing `log_*.xz` should look for `azt_log_*.tar.xz` now.
- Tightened with it: the tar is opened inside a `try`, and a file that fails to be added is
  logged WITH ITS NAME, so a locked or vanished part says which one instead of leaving an
  anonymous exception.
- **`IndentationError` at startup, same change, caught on testing by Kent.** Removing the
  single-file branch left three of its lines stranded after the `return`, which is a SYNTAX
  error, so `logsetup` could not be imported and the app could not start at all — the
  import happens in `py_modules`, before anything is on screen. `tests/test_imports.py`
  would have failed on it; run `pytest` before pushing to testing, always, because this
  class of error is invisible to reading and total in effect.
- Dropped the now-unused module-level `import lzma` from `logsetup` while there: on a
  hand-built CPython lacking `_lzma` (missing `liblzma-dev` at configure time) that import
  would likewise have killed startup, for the sake of a feature used only when bundling
  logs. `tarfile` pulls lzma in on demand, inside the `try` that already reports failure.

# Version 1.15.7

- **Creating a git data repo from scratch crashed startup** with `'App' object has no
  attribute 'liftfilename'`. That name belongs to `SettingsManager` (set FROM
  `program.filename`) and has never existed on `App`, so the line raised every time it was
  reached — it just wasn't reached often: only when a project has no git data repo yet AND
  git is installed. Collab projects let the daemon own the repo, so it took a fresh legacy
  project to hit it. Now `self.filename`, which `get_lift_file()` has already set;
  `self.settings.liftfilename` would not have worked either, since `repocheck()` runs
  before `Settings(self)` exists.
- **"Email my log to support" in the Help menu — you no longer have to crash first.** The
  only way to package a log was the error page, so a machine that merely MISBEHAVED (wrong
  page, dead button, a page with nothing but Quit) had no way to hand one over at all — and
  every field-diagnosis item on the agenda stalls on precisely that. Placed after Update and
  try/revert: those are what you try first, and this is what you do when they didn't help.
  Deliberately NOT gated on `source_repo` like its neighbours: it needs no repo, no internet
  and no daemon, and the moment you most need it is the moment something else is broken.
  Shared with the error page as `App.email_log()`.
- **The error page's mailto: link was malformed and reportedly did nothing.** Three faults,
  any one sufficient: **nothing was encoded**, while 50 raw log lines went into the query
  string — `&` ends the `body` parameter, `#` starts a fragment and drops the rest, a bare
  `%` is an invalid escape that makes handlers reject the whole URI, and spaces and newlines
  are illegal outright; it was **far too long**, 5–10 kB against the ~2 kB `ShellExecute` and
  browsers accept; and the lines were joined with `%0d%0a` when `readlines()` had already
  left a real newline on each. Subject and body are now `urllib.parse.quote`d and the log is
  out of the URL entirely — it cannot usefully go there, since **`mailto:` cannot attach a
  file**: RFC 6068 lists the headers a handler may honour and says attachment parameters
  must not be, because otherwise any web page could make a mail client exfiltrate a local
  file.
  - Kent: the 50-line excerpt "has been useful in the past", so the single most identifying
    line now goes in the **subject**, where it costs nothing and is better placed — the
    failure is visible in the inbox, so a report can be triaged and duplicates spotted
    without opening anything. The error page still displays all 50; the attachment has the
    whole run.
  - **The file is now revealed, not merely named.** New `utilities.reveal_file()` opens the
    containing folder with the file HIGHLIGHTED (`explorer /select,` on Windows, `open -R` on
    macOS, the freedesktop `FileManager1.ShowItems` interface on Linux with a folder-open
    fallback), so attaching is one drag with no searching. Naming a path in the body is not
    enough for a field user — Kent: "I can't count on people finding it on their own." The
    reveal happens BEFORE the mail dispatch, so the file is in front of the user whether or
    not a client exists.
  - **A missing mail client is now reported instead of doing nothing.**
    `webbrowser.open_new` can't tell us — it reports whether a browser launched, not whether
    anything handled the scheme — so on a machine with no mail client the click was silent
    and indistinguishable from the app ignoring it (Kent: "I've seen that silent error
    before"). New `utilities.open_mailto()` asks properly: `os.startfile` raises `OSError`
    (WinError 1155) on Windows, `open` exits nonzero on macOS, and `xdg-open` documents exit
    **3** as "no application found", distinct from 4 ("action failed"), so a missing client
    is separable from a broken one. Runs off the calling thread, because `xdg-open` can sit
    on a desktop portal. Reports only a DEFINITE failure — an ambiguous exit says nothing,
    since a false alarm here is worse than silence — and when it does, it names the two facts
    the user needs: where the file is and who to send it to.
- **FIX, same session: `availablexy`'s new burst summary crashed the app.** It scheduled
  its `after_idle` on THE WIDGET BEING MEASURED — page content, destroyed on every rebuild
  — and tkinter deletes an `after()` command AFTER running it, while `Misc.destroy()` sets
  `_tclCommands` to None. So a pending summary on a destroyed Label raised
  `AttributeError: 'NoneType' object has no attribute 'remove'` from inside
  `tkinter.callit`, which `tkintermod` re-raised straight out of `mainloop`, killing a live
  sort. Now scheduled on the ROOT, which outlives every page — the warning `guardvisible`
  already carried, in the likeliest possible place to ignore it. The same exposure in the
  tone frame page's new reflow retry (scheduled on the drafter window, which closes) was
  fixed with it.
- **The nothing-but-Quit guard now raises a WAIT instead of writing a notice into the
  page**, per Kent's ordering (2026-09-01): *"a full screen of nothing but theme color —
  nothing would be better than that, and a wait window would be better than nothing, if it
  is over ~3s."* So: blank themed page < no window < a wait window. A wait is the app's own
  sanctioned cover for a page that is not ready — it withdraws the window, so the blank
  page and its lone Exit leave the screen, and says something is happening. It also means
  the guard no longer puts anything in `frame`, which retires the hazard that made
  `has_content()` have to exclude it. Closed on real content via `waitdone()`, which also
  reveals the page — not optional: a wait nobody closes is the `tryNAgain` hole, and the
  guard uncovers only on CONTENT, never on "no longer looks quit-only", which is true the
  instant it covers something.
- **Recorded, because it explains a report we could not otherwise account for: neither
  guard can see a blank page during boot.** `after()` callbacks do not fire until
  `mainloop()` is entered, and all of `App._run_setup` — including `TaskChooser`'s own
  construction — runs before that. So a page blank during startup is invisible to
  `QuitOnlyGuard`, `VisibilityWatchdog` AND `guardvisible` regardless of when they are
  started, because no timer runs yet. Kent saw NBQ with nothing in the log and the tail
  showing the chooser being built; that is this. The remedy for boot-time blankness is a
  wait opened by the BUILDER, not a guard — the same conclusion `App.restart`'s
  `time.sleep` loop forced, for the same reason. Also worth knowing when reading a report:
  `ui.Window.deiconify()`'s `NOTHING BUT QUIT` line only fires for windows that actually
  have an `exitButton` (i.e. `exit=True`), so a window showing Exit by another route is
  invisible to it.
- **One log per RUN, five runs kept — because a cut field log is an undiagnosable one.**
  A log arrived from a field machine already rotated past its startup banner, so the
  version could not be established and the page under investigation was gone. Rotation
  stopped being a tidiness item at that point. Old scheme:
  `RotatingFileHandler(mode='w', maxBytes=500k, backupCount=5)` on a DATE-stamped name
  with an unconditional `doRollover()` at import — so rotation was driven by PROCESS
  STARTS, and six launches in a day pushed the first off the end. New scheme, per Kent's
  spec ("one log per run, not counting restarts for updates or venv; then keep five of
  those"):
  - `log_<YYYY-MM-DD>T<HHMMSS>_<NNN>.txt`. The run id is the fresh start's UTC time (no
    colons — illegal on Windows, and the old ISO-slicing existed only to strip them), and
    it sorts chronologically. Parts are numbered FORWARD and **never renamed**, which is
    the point: `RotatingFileHandler` shifts `.1→.2` so the newest is always the base name
    and the START of a run ends up wherever the shuffle left it. `_001` is immutable and
    always holds the banner.
  - **A restart inherits the run id** (`AZT_LOG_RUN`), gated on
    `restartmark.launched_by_restart()` — the same `--restart`/`AZT_VENV_RELAUNCHED`
    signal the restart marker uses, so "is this a new run?" has one definition in the app.
  - **One part per process**, not per run: since spawn-and-confirm, predecessor and
    successor are briefly alive together, and two processes appending to one file
    interleaves and risks a Windows lock. The boundary also marks where the restart was.
  - Retention keeps the newest five runs ENTIRE, then drops whole runs oldest-first above
    ~200 MB. Whole runs only — a run whose `_001` was deleted is worthless, and a test
    guards that invariant. The current run is never dropped.
  - A 10 MB per-part cap rolls FORWARD to a new part rather than truncating, so a runaway
    log is bounded into parts without overwriting its own beginning. Kent, correcting my
    first proposal: the tail is not the part he needs — the head is, to establish the
    version.
  - `logsetup.runfiles()` is new: one run is now several files, and callers that want the
    run rather than the current part should use it. **`writelzma()` now does**, which it
    had to: its old `glob(<current name>*)` worked when rollovers were siblings of one base
    name, but with per-run parts it would have bundled only the part being written and lost
    `_001` — the banner. A bundle without that is the exact failure that made the field log
    undiagnosable.
  - **`writelzma()` also includes any `restart_in_progress*.json`** (Kent 2026-09-02). A
    marker still present IS the evidence that a restart was attempted and never landed —
    it carries the reason, version, argv and time — and it is the only artefact that says
    so, because the process that would have logged it is gone. It sits in the same
    directory, so a bundle omitting it discards the one file that explains why the logs
    stop where they do.
- **The `lan_peer_sync` probe says its piece once, and stops.** That failure was an
  `AttributeError` — this install's `azt_collab_client` has no such function — which is a
  PERMANENT capability gap, not a transient. It shared one handler with genuine RPC
  failures, so both read identically in the log, and the 60 s cache kept re-asking a
  question whose answer cannot change in-process: the same INFO line over and over, which
  reads as something intermittent and worth waiting out. `AttributeError` is now caught
  separately, sets a flag that stops the probing, and logs ONCE at warning — naming which
  copy of the client is loaded (it is resolved at runtime by `_ensure_client_importable`
  from a symlink, an env var, or a sibling clone, so "which copy" is the whole question)
  and stating the consequence, which was otherwise silent: `_peers_known` keeps its
  initial `False`, so `ambient_status` renders `LAN:—`, whose meaning is "no paired peer
  shares this project". A user who HAS a paired peer was being told they do not — a
  definite claim made from a failed measurement. Genuine transients still keep the last
  answer and retry on the next tick, which is what the cache is for.
  NB `check_server_compat` already guards the DAEMON's version this way; nothing guarded
  client-side attribute availability, and that is the real gap this exposes.
- **A dedupe filter on the log — this is what actually ate the field log.** `availablexy`
  logged at INFO once per widget, dozens of byte-identical lines per page; so do
  `update_active_cell` and the `lan_peer_sync` probe. 500 kB was being spent on
  diagnostics nobody reads. A record identical to the one before it is now suppressed, and
  when the message finally changes the tally rides that line: `[previous line repeated
  86×] …`. Chosen over demoting those call sites because it needs no judgement about what
  matters, covers every present and future flood, and loses nothing — and 86 as a count is
  easier to read than 86 lines. Deliberately compares the FORMATTED message, so two calls
  with different arguments stay distinct. The tally is attached to the next line rather
  than flushed on a timer, so it cannot be stranded behind a crash — exactly when the log
  matters most.
- **`availablexy` now reports the burst, not each hit.** One line per page build:
  `availablexy floored maxheight on 12 widget(s); worst -3566 of 1080 (siblings measured
  100/3960)`. Strictly better evidence than a dozen near-identical lines, which say the
  same thing twelve times and bury the thirteenth, different one. Raised INFO→WARNING: a
  measurement claiming there is no room is a defect, and it has to survive a field
  installation's log level. Aggregated to the next idle, which is one page's worth of
  measuring.

# Version 1.15.6

- **"Cannot delete branch main" — caught in the act, both halves.** `try_pull_main` read
  `old_branch=self.branch` AFTER its pull returned; `pull()` calls `try_pull_main()` for
  every remote, and `try_pull_main` calls `pull()` — mutual recursion. The inner call
  checks out `main`, so the outer frame then read `self.branch` as `main` and asked to
  delete the branch it was standing on. That is the recursion AND the impossible delete
  from the 2026-08-31 field report, in one stack. It was the `remove_branch` guard added
  that same day — "THIS CALL SHOULD NOT HAPPEN", with a stack dump — that finally produced
  the evidence, on Kent's fresh copy. Fixed twice over: the branch is captured BEFORE the
  pull, and never deleted when it equals `main`; and `pull(..., _main_attempted=True)`
  stops the nested call from starting the dance again, since one attempt to get onto main
  is the entire point and repeating it per remote per recursion level is how it ran away.
- **`git pull u main`, `git pull s main`, `git pull s main`… — a URL was being iterated one
  character at a time.** `pull()` handed `try_pull_main` a single remote as a `str`, and
  `try_pull_main` handed that same string straight back to `pull(remotes=…)`, whose
  `for remote in remotes` then walked the URL letter by letter — one `fatal: 'u' does not
  appear to be a git repository` per character of `kent-rasmussen/azt`. Long-standing, and
  only visible when `self.branch != self.main`, since `try_pull_main` returns early on
  main. Fixed at the choke point with `_remotelist()` rather than at the one call site:
  `pull`, `push`, `fetch` and `share` all share that `for remote in remotes` shape, so any
  of them could be handed a single remote and none would complain — they would simply do
  something absurd.
- **…and it refreshes `origin/<branch>` EVERY time, not only when the ref is missing.**
  `hard_checkout` resets the working tree to `origin/<branch>`, and nothing else in the app
  ever updates a remote-tracking ref — `pull()` and `fetch()` are called with a URL, which
  writes `FETCH_HEAD` and leaves `origin/*` exactly as the original clone left it. So on any
  install more than a few days old, "try the testing version" would have reset you to a
  months-old `origin/testing` and reported success: the branch name is right and the switch
  works, so nothing looks wrong. Found because Kent asked "didn't pull?" on seeing testing
  come up as 1.13.21, five weeks old — which there was honest (that IS what is published),
  but only because the clone was hours old.
- **"Try the testing version" fetches the branch instead of inventing one.** Kent:
  *"knowing that trap is there isn't as good as fixing it proactively"* — and it is safe to
  fetch precisely because the name is OURS (`program.testversionname` / `main`), not a guess
  at a user's branch. `hard_checkout` now calls `fetch_tracking_branch()` when
  `origin/<branch>` is missing, with an explicit refspec
  (`<b>:refs/remotes/origin/<b>`, internet remotes only), and only then decides.
  - Found while writing it, and it is why this mattered more than it looked: **the app
    pulls and fetches BY URL** (`pull <url> <branch>`), which updates `FETCH_HEAD` and
    never a remote-tracking ref. So `origin/<branch>` was only ever as fresh as the
    original `git clone` — stale on any long-lived install, and absent entirely on a
    shallow one. A bare `fetch <url> <b>` would not have fixed it either: on a
    single-branch clone that writes no tracking ref, which is the hole itself.
  - **The fallback no longer invents a branch.** With no local branch, `checkout()` took
    its `-b` path and created it AT HEAD with no upstream, so "try testing" reported
    success — the caller only checks that the branch NAME matches — while running exactly
    the code it was already running. It now switches to a local branch of that name if one
    exists (saying plainly that it did NOT reset it to the published version), and
    otherwise refuses with a message naming the branch you are still on. Failing loudly
    beats lying about which code is running. Closes the live half of
    the checkout-b-from-HEAD item.
- **Sister repos clone shallow** (`--depth 1`, per-repo `depth` override in the table).
  Nothing reads their history — `update()` only ever `pull --ff-only`s the tip — and
  `images_CAWL` is a few hundred MB, so on a field connection this is the difference
  between a usable first run and a long one. Recorded at the clone site, because
  `--depth` implies `--single-branch` and that WOULD matter for the azt source clone:
  `hard_checkout` names `origin/<branch>` explicitly, so a single-branch source clone has
  no `origin/testing` and "try the testing version" silently runs main's code instead. The
  installer owns that clone, and the constraint is now written into its agenda item.
  `vcs.py`'s `clonetoUSB`/`clonefromUSB` stay FULL clones, with a docstring saying why:
  they serve data repos, where history is the user's own record and the base the collab
  three-way merge needs, and `clonetoUSB` makes a bare clone it then adds as a remote —
  depth on a two-way sync channel is a footgun, not an optimisation.
# Version 1.15.5

- **FIX to 1.15.4's confirmed restart: the predecessor never exited.** `sys.exit()` inside
  a Tk `after()` callback does not end the process — tkinter catches exceptions raised in a
  callback, and this app installs its own catcher (`frontend/tkintermod.py`) — so the
  `SystemExit` was swallowed and the callback merely returned. BOTH exit paths of
  `_confirm_restart` were affected, the confirmed one and the 300s backstop, so the old copy
  sat there indefinitely: the duplicate-process gate found two live copies, 1934s and 1216s
  old, on one project. That is the exact outcome the confirm loop was written to prevent,
  which made the handshake worse than none. All three hand-over points now go through
  `_leave_to_successor()`, which calls `tk_root.quit()` — ending the main loop so `App.run()`
  falls through to `sysshutdown()` at top level, where `sys.exit()` means something — and
  falls back to `os._exit(0)` if even that fails, since a wedged Tk must not be able to keep
  a superseded copy alive.
  - Related and worth knowing when testing this: **Ctrl-C does not kill either copy.** A Tk
    app parked in Tcl's event loop never acts on SIGINT (Python can only raise
    `KeyboardInterrupt` between bytecodes in the main thread), so an interrupted restart
    leaves both processes running and the next launch is correctly refused by the duplicate
    gate. `kill` them by pid.

# Version 1.15.4

- **A restart now holds a window and waits to be told the new copy is up.** Level 2 of
  the restart-recovery handshake item, verified live. `App.restart` used to withdraw both windows
  and then block on `while self.writing: time.sleep(1)` — every window hidden AND a dead
  main loop, so nothing could paint, run, or report. That pair *was* the "no window"
  failure. Both are gone: the write-wait is driven from `after(1000)`, and a
  **"Restarting A‑Z+T…" wait dialog** covers the handover — which does the same job
  honestly, since it blocks input, says what is happening, and is the one thing both
  visibility guards accept as evidence. `utilities.spawn_successor()` launches the
  successor and RETURNS (always `Popen`; a caller that has `exec`ed is gone by definition,
  which retires the last reason Linux was on `exec` for this path).
  - The signal is the restart marker from 1.15.1: the successor deletes it once a real
    work surface is on screen, so its disappearance means "I am up" — no second channel,
    and we wait on a usable window rather than on a process merely existing. Consequence
    Kent saw and accepted: the wait lasts until the task chooser paints, not until the
    successor's splash appears, because the splash is precisely the window in which the
    rest of boot can still fail.
  - Failure is detected with `poll()`, not a clock — a timeout would cry failure on a slow
    boot with a big lexicon. An exit only counts after a 15s grace period, because a
    successor may legitimately re-exec once (the venv relaunch `Popen`s and exits,
    orphaning a grandchild we cannot see).
  - The UI is handed back ONLY if the successor is dead. Alive but unconfirmed after the
    300s backstop, we exit anyway: two live copies on one project is worse than a long
    wait, and the successor owns the project from that point. Relatedly `_restarting` now
    gates `collab_poll`, since this process stays alive while the successor attaches to the
    same project — rescheduled rather than abandoned, so a failed restart leaves a live app
    that is still polling.
  - `restartmark.mark()` returns None when the write failed, because a confirmed restart
    waits for the marker to DISAPPEAR and an absent one would read as instant confirmation
    of a successor that has not started.
- **The update path left the screen empty for 25 s, and the new watchdog is how we know.**
  `updateazt`'s poll closes the update's wait BEFORE `updateaztdone` runs, and that tail
  bounces the collab daemon when `azt-collab` was updated — network work that can take tens
  of seconds, with every window withdrawn and nothing on screen. Caught on a fresh clone:
  `found no viewable window in 5 polls (25.0s)`, and the dump showed the Wait itself
  withdrawn with two task windows sitting there `content=True`, unrevealed. The daemon
  bounce now runs inside its own wait (`thenshow=True`, so closing it also puts a window
  back — the half that was missing), in a `try/finally` so a failing bounce cannot leave
  the dialog up. This is precisely the class the no-window item defined and the watchdog was
  built to name: nobody would have found it by reading, and it produced no evidence before.
- The update page's "Restart Now" passes `reason='after update'`. A restart after an update
  is the one whose failure to come back strands the user on a half-updated install, so it is
  the most worth naming; its marker previously said `unspecified`.
- `__version__` moved to the top of `main.py`, above the duplicate gate and the
  `utilities.py_modules` import. It is a bare string with no imports behind it, so nothing
  was gained by defining it later and something was lost: `ensure_venv()` runs DURING that
  import and writes a restart marker, which reads the version off `__main__` — so the
  first-run venv relaunch, the producer whose failures are hardest to diagnose, recorded
  `'version': None`. Observed on a fresh clone, 2026-09-01.
- **The venv relaunch leaves a breadcrumb too — and would have cried wolf without a second
  signal.** `py_modules.ensure_venv` is the other restart producer, and the earliest: a
  relaunch that failed to come back was completely silent. It now writes a marker with
  `reason='venv relaunch'`, which needed two supports. `restartmark._path()` gained a
  pathlib-only fallback, because that hop runs at import time in a process whose whole job
  is to obtain the dependencies `utilities.file` needs, so on a first boot that import can
  legitimately fail — the earliest producer should not be the one unable to leave a note.
  And `launched_by_restart()` now also accepts `AZT_VENV_RELAUNCHED`: this hop relaunches
  with `sys.argv` UNCHANGED, so keying only on `--restart` would have reported every
  successful venv relaunch as a restart that never landed. (`AZT_BOOTSTRAP_PARENT_PID`
  would be the more precise signal, but `duplicates.running_file` pops it at import time,
  long before this is asked.)
- The two branch-switch restarts — "revert to main" and "try testing" (`main.py`
  `run_problem`) — now use the CONFIRMED path (`App.restart`) rather than fire-and-forget.
  They change the source branch and then restart, which makes them the likeliest of all
  restart callers to fail to come back, so they are the ones that want a held window and
  an explanation. NB `App.restart` returns where `sysrestart` never did, so the
  `destroy()` after each call now actually runs — which is what it was always meant to do.
- **`os.execl` is gone: one restart path for every platform.** Level 3, and it turned out
  to be a deletion rather than a port — `spawn_successor` already IS the unified path, so
  `sysrestart` now delegates to it. What went away: `os.execl` on Linux (unrecoverable by
  construction, and it preserved the pid, so predecessor and successor were
  indistinguishable); a Windows-ONLY Popen branch, whose `AZT_PREDECESSOR_PIDS` handover
  was therefore also Windows-only — and that handover is now REQUIRED on Linux, because
  with Popen the predecessor lingers and the successor's duplicate gate would otherwise
  count it (it was never needed under exec, since no predecessor survived); and **a silent
  no-op on macOS**, where `platform.system()` matched neither branch, so a restart fell
  through to `sys.exit()` and the app simply quit without coming back. Also: if the launch
  fails, `sysrestart` no longer exits — an app that still works beats an app that quit into
  nothing, which is this item's whole lesson.
- **The three visibility guards now have a written contract, because two of them collided.**
  `frontend/visibility.py`'s docstring records which guard asks what and which may act:
  the scoped `guardvisible` reveals (it knows which run window belongs to the call in
  flight), `VisibilityWatchdog` only reports (its signal cannot separate "the user has
  nothing" from "I failed to find what they are looking at"), and `QuitOnlyGuard` acts on a
  signal whose innocent readings are excluded by `iswaiting()` and by strikes. Three rules
  keep them from fighting, and the first one is now enforced rather than incidental:
  **nothing a guard adds is content** — `has_content()` ignores QuitOnlyGuard's placeholder,
  so a filled-in empty page can never read to the other two as a legitimate page to reveal.
  It could not bite yet only because placeholders go on viewable windows while
  `has_content` is asked of withdrawn ones; guards must not depend on each other's timing.
- **First producer the new guard caught, and it was one of our own fixes.**
  `Sort._get_safe_window()` creates a run window and then deiconifies it, on the reasoning
  (2026-07-29) that "we are about to drive work in this window, so it has to be visible" —
  which cured "no window at all". But a window straight out of `getrunwindow()` has an
  EMPTY frame, and the Exit button lives in `outsideframe`, so what it actually revealed
  was a fullscreen page whose only control was Quit. One item's cure was the other item's
  cause; `QuitOnlyGuard` named it by window title on its first live run. It now opens a
  WAIT instead of revealing the bare window — visible, says what is happening, and the one
  thing both visibility guards accept as evidence. Safe to leave open because both callers
  `drive_work()` immediately, and `drive_work` closes the wait on `StopIteration` and on a
  `None` generator; a wait nobody closes is the `tryNAgain` hole, so that guarantee is the
  precondition for doing this here rather than a detail.

# Version 1.15.3

- **Global guard against the nothing-but-Quit page.** A fullscreen block of theme colour
  whose only control is Exit solicits the most destructive action available, at the moment
  the user is most confused, and it is the only thing they can do — Kent watched a user on
  a Zoom call come close to pressing it for exactly that reason. Hunting producers one at
  a time cannot finish (the shape is reachable by any page that reveals before it builds),
  so `QuitOnlyGuard` in `frontend/visibility.py` asks about the SCREEN instead, the way
  the visibility watchdog does: poll for a mapped window that has an Exit button, an empty
  content frame, and no wait dialog covering it.
  - **Why this one is allowed to act, where the watchdog is not.** The watchdog's signal
    conflates "the user has nothing" with "I failed to find what they are looking at", and
    acting on the second wrecked a live page in 1.14.3. This signal has two innocent
    readings — a page still building, and a page just torn down — and neither needs to be
    distinguished, because the remedy is the same and neither survives the filters:
    `iswaiting()` (a wait dialog is the sanctioned way to have an empty frame, and both
    innocent cases are supposed to use one) and three strikes at 1s (a teardown heading
    for a withdraw, or a rebuild that lands promptly, is over in milliseconds; three
    seconds of an empty page is the ~10s page that was actually reported).
  - **What it does is the safe action.** Not withdrawing the window, which would trade
    this symptom for its worse sibling, no window at all. Not disabling Exit, which leaves
    a blank page with no way out. It puts a sentence in the frame: Exit stops being the
    only thing on screen, the user is told this is a fault in the program rather than
    something they did, and nothing that was going to happen is prevented. The placeholder
    removes itself as soon as real content arrives.
- `ui.Window.deiconify()` now logs `NOTHING BUT QUIT` when it reveals a window whose frame
  is empty and which has an Exit button, with the window's title. It LOGS and does not
  refuse: refusing would trade this symptom for no-window wherever the caller has no
  retry, and this codebase has been wrong four separate times about when to reveal.
  `guardvisible` already declines to reveal an empty window, but an explicit `deiconify()`
  from a page builder had never said anything at all — so the producer was unnameable.
- **One producer found and fixed** by auditing `resetframe`'s callers against its own
  documented invariant ("never call this on a VIEWABLE window outside a `waiting()`
  block"): in the Record Dictionary Words task, the multi-group path wired its "Next
  Group" button straight to `resetframe`, so clicking it blanked the visible page and left
  Exit alone until the next group's page finished building. It now opens the wait first,
  and the next page's own wait reuses it — the handover already documented at
  `showentryformstorecordpage`'s head. The other four callers were already correct:
  two are inside waits, one runs pre-map in `__init__`, and the sound-settings window is
  built with `exit=False`, so it has no Quit button and an empty frame there is not this
  symptom.

# Version 1.15.2

- **Macrosort verify page: the OK button was outside the scrollregion, so the page could
  only be quit, never finished.** Field report from OBT's Windows machine (1.14.3, nml,
  SortC): on letter 'f' the group rows were there, no OK button, and the scrollbar was
  ALREADY AT ITS END — nothing to scroll to. The button was built and alive the whole
  time; it was simply outside the scrollable area. Nothing reflowed after the OK row was
  gridded into the scroll content: the only reflow armed for that page is scheduled at the
  END of `SortButtonFrame.__init__`, i.e. BEFORE the canary exists, so the FIFO idle queue
  could run `_do_configure_interior` on a stale `reqheight` and clamp the scrollregion to
  the last group button. Letter 'h' minutes earlier worked, which is what pointed at
  idle-queue ordering rather than anything about the letter — and removing one group row
  made the button appear, because that mutated the content and re-fired `<Configure>`.
  Now `buttonframe.reflow()` runs after the window's `update_idletasks()`, which is what
  makes `reqheight` true — `grid()` only queues that recompute as an idle task, exactly
  the trap `ScrollingFrame.reflow`'s own docstring documents. The non-macrosort branch has
  always done the equivalent via `resume_configure()` at the end of its word list.
  NOT fixed here, and tracked with the scaling work instead: on that machine `availablexy`
  computed a viewport of 69px out of 1080 (siblings measured as 2936px of a 1080px
  screen), floored to 200px against 136px rows — that is
  the UI-scaling (DPI and work-area) item + the buttons-excessive-ipadx item, and fixing it there
  touches this page's viewport too.

# Version 1.15.1

- **A restart that never lands now says so.** AZT restarts itself — after an update,
  after an `ensure_venv` re-exec, after a collab reconnect — and until now a restart
  that did not come back produced NO EVIDENCE AT ALL. That is the 2026-07-29 field
  report: console only, closing it lost everything, the machine had to be restarted,
  and nothing in the log named what had been attempted. Nothing could: `sysrestart` is
  `os.execl` on Linux, which REPLACES the process image, so Python, Tk, the event loop
  and every pending `after()` cease to exist inside that call; on Windows it is `Popen`
  then `sys.exit()`, where the predecessor leaves as soon as the successor is *launched*
  and never checks that it *started*. No in-process mechanism can observe that gap —
  the new visibility watchdog least of all — so the evidence has to outlive both
  processes. `utilities/restartmark.py` writes a marker (pid, UTC time, version, argv,
  and the REASON, which is the field that earns its keep: an update failing to come
  back is a different diagnosis from a branch switch failing) immediately before the
  restart, and the successor clears it once its UI is genuinely up. Level 1 of
  `azt/the restart-recovery-handshake item`; it makes the failure NAMEABLE, not yet
  survivable.
- Two things it took live testing to get right, both about *when* a marker means
  something:
  - **A marker is present in the successor too**, because the predecessor wrote it
    moments earlier and only a UI that comes up clears it — so a marker on its own means
    "a restart is in flight", not "a restart failed". The first version warned there,
    crying wolf on every successful restart. The question is whether THIS process is the
    one the restart launched: `--restart` in argv, the same signal
    `duplicates.running_file` already uses. If it is, nothing to report. If it is not,
    the user started this copy by hand while a marker was outstanding — which is exactly
    the field symptom.
  - **"The UI is up" is not "setup finished."** Clearing at the end of `_run_setup` was
    wrong twice: that method returns BEFORE `mainloop()` is entered, so it would claim
    success while the app could still wedge before ever painting; and if anything above
    it blocks — the chooser opening its own window — the line is never reached at all,
    so a restart that plainly worked kept its marker. The clear is now driven by the
    watchdog, which already computes "a window is viewable" from the event loop in order
    to arm itself. `first_viewable()` therefore returns the WINDOW rather than a bool,
    because one walk now answers two different questions.
  - Relatedly, `Splash` carries a new `boot_only` flag. It still counts for the
    visibility alarm (a visible splash *is* "something is happening") but not as "the
    app came up", because the whole of boot runs after it and that is the failure window
    the marker exists to describe. Distinct from `guard_ambient`, which means "never a
    work surface"; `boot_only` means "not usable yet". The clear waits for the chooser
    or a task window, and stays pending across polls rather than being spent on the
    splash.
- `report()` deliberately never clears, on either path: if this boot also fails, the
  next one must still find the marker. Guarded by `tests/test_restartmark.py`, along
  with the rule that nothing here may raise — a corrupt or unwritable marker must cost
  a log line, never a restart or a startup.
- **`--restart` no longer accumulates on Linux.** The de-duplication added in 1.3-era
  (2026-07-16) was only ever applied to `sysrestart`'s Windows branch; the `os.execl`
  branch appended the flag unconditionally, so a two-hop restart ran with
  `['main.py','--restart','--restart']` (visible in the new marker's own argv field,
  which is how it was spotted). Harmless to the duplicate gate, which does a membership
  test, but argv grew without bound across a restart chain and anything that COUNTED the
  flag would have been silently wrong. Deduped once, for both platforms.
- Fixed en route: `utilities/utilities.py` defines `log` only inside its `__main__`
  block, so the obvious `log.info` in `sysrestart`'s new handler would have raised
  `NameError` in the one place that must never raise.
- Noted for the next level of this work: `os.execl` PRESERVES the pid, so on Linux the
  predecessor and successor are the same process — a handshake cannot use pid identity to
  distinguish them, which is why the marker's discriminator is argv.

# Version 1.15.0

- **The tone frame definition page edits in place. Its four modal child windows are
  gone.** The frame name, each language's before/after text, and the field-type
  chooser each used to open a toplevel — and `promptwindow` created one and then
  **withdrew its own parent** ("Don't show status when asking for a value"), leaving a
  mapped window whose ancestor was hidden. That is not just confusing to users (Kent's
  words) but the state in which "which window is the user in?" has no answer, and it is
  what made the new global visibility watchdog reveal the task window on top of the page
  he was working in. `editable()` now builds a button AND a hidden entry in the same grid
  cell and swaps them with `grid()`/`grid_remove()` — the alphabet chart's idiom
  (`edit_title`/`_set_chart_title`), copied as behaviour rather than code, since TFDP is
  flat and has no counterpart to that page's levels. `self.active` holds the one open
  field and `edit()` closes whatever was open first, so one-field-at-a-time is structural
  rather than a convention. **This page no longer withdraws or deiconifies anything.**
  Return, Tab and OK all commit; Escape abandons and writes nothing, which is safe
  because `commit()` is now the only writer even in memory.
- **The page opens straight to the full form.** The name prompt demanded a name before
  showing anything — you had to name a thing before seeing what it was, and abandoning
  the prompt quit the whole drafter. Deleting it cost nothing, because the rule that
  matters was already enforced in the right place: `exemplified()` refuses an empty name,
  and the "Use this tone frame" button is built inside it, after that check. Two rules had
  been collapsed into one and only the wrong one was enforced up front. The surviving
  check now also rejects whitespace-only, which previously passed `in ['',None]` and would
  have stored a frame indistinguishable from another.
- **Word-break checkbox on the before/after fields.** Whether a frame form is separated
  from the neighbouring word by a space was invisible — leading, trailing and absent
  spaces all look identical — so it was acquired by accident and could not be audited.
  The box is now the authority: the stored value is composed from the typed text AND the
  box, and the form is separated by a space if and only if the box is checked, whatever
  was typed. The box is derived from the stored form on open, so it always describes the
  definition; a set break shows as `·` on the button (display only, never stored). Only
  the word-boundary edge is touched — `before` on its right, `after` on its left — and the
  far edge is left as typed. NB unchecking therefore REMOVES a space: that is what makes
  the box an authority rather than a hint, bounded by the fact that nothing is normalised
  until you open that field and commit, so existing frames are not rewritten behind you.
  Covered by `tests/test_tone_frame_wordbreak.py`, since it writes to the definition.
- Rebuild policy: `status()` rebuilds only for structural changes — the field type (it
  re-keys every analysis-language row through `analangftypecode()`) and add/skip language.
  A text commit updates the button in place, drops the examples and reflows. The examples
  must go on any change, deliberately: they illustrate the frame as defined, so examples
  outliving their frame are worse than none.
- Layout fixes on that page, each from a field screenshot:
  - Field-type chooser is a **dropdown**, not a row of buttons whose combined width ran
    off the scrolling frame. A dropdown is bounded by its widest label instead of by their
    sum. Labels map back to codes, so `'lc'` never becomes display text.
  - `ui_tkinter.CheckButton` now scales `selectimage` by `image_pixels` too. It never did,
    so asking for a smaller box produced a small unchecked box and a full-size checked one
    — a control that changed size when you clicked it. The word-break box uses this.
  - Editors are **sized to their content** (as the alphabet page does), with bounds that
    differ by kind: a frame name is a phrase and gets room, while a before/after fragment
    sits inline between a label and the `<word>` marker, where every character of width
    shoves the rest of the row — at the name's floor it pushed the 'after' button off the
    edge. The params row is `sticky='w'` so an editor grows into empty space instead of
    re-centring the row and sliding its own label sideways.
  - **The page was mis-laid-out until you typed a character.** Not reflow timing — it was
    `field.rendered`, the rendered-text preview: empty it reserves a default height, and
    the first keystroke makes the renderer draw and the label shrink to fit. It is no
    longer gridded. If a preview is wanted back for a non-Latin analysis orthography it
    needs a home whose height does not depend on whether it has rendered yet.
  - 'Get Example' output is built below the fold, so all three exits from `exemplified()`
    reflow and THEN scroll to the bottom (that order: `reflow()` is what sets the
    scrollregion). Its labels call `.wrap()`, which they never did, so long text was
    clipped at the canvas edge instead of wrapping.
- Deleted with the child windows, each recorded in a comment at its old site: the
  `'<no content>'` placeholder that swapped in and out on focus and could silently become
  the stored value; stashing a `StringVar` into `self.forms` for a missing key (which is
  why `status()` had to ask `isinstance(...,ui.StringVar)` to tell whether the user had
  actually answered); `status()`'s trailing `self.parent.withdraw()`, which ran on every
  rebuild and was already a no-op; and `promptstrings`'s hidden `self.glosslangs.append()`,
  which is now called once per language per rebuild for a tooltip and would have grown
  without bound (nothing reads it — the only reader is a different class's attribute,
  marked "unused; leads to broken lift fn").
- **Add Morpheme's OK button worked at last.** `command=self.submitform` passed no
  argument to `submitform(self,lang)`, so every click raised `TypeError` and the only way
  through the form was the `<Return>` binding, which does pass the language. Found while
  auditing the no-window holes on that page; a page whose OK button does nothing is close
  kin to a page you cannot see.
- **The global visibility watchdog reports but no longer reveals.** Shipped revealing in
  1.14.3 and immediately interrupted a live page: it could not find the tone frame drafter
  and deiconified the drafter's own parent over it. A global watchdog knows one thing — "I
  found no viewable window" — and cannot tell "the user has nothing" from "I failed to
  find what the user is looking at"; acting on the second destroys work the first would
  only stall. Its message now says *found no viewable window*, not *there is no window*,
  and it dumps the state of every window its walk reached, not just its reveal candidates
  — which is what the 1.14.3 occurrence lacked. The scoped `guardvisible` still reveals,
  because it knows which run window belongs to the call in flight.

# Version 1.14.3

- **GLOBAL no-window watchdog (`frontend/visibility.py`), the mechanism answer to
  the whole "app running with nothing on screen" class.** Enumerating producers
  cannot finish this job: `getrunwindow` has 16 call sites and a name, but the real
  class is *any* `withdraw()` whose matching `deiconify()` is not in a `finally`,
  and the ones that bite are the abandon/exception paths nobody exercises. So
  `VisibilityWatchdog` asks only "does the user have a window right now?", every 5 s,
  for the life of the app, and is indifferent to who hid what. Five deliberate
  choices, each paid for by an earlier attempt: it POLLS rather than firing once, so
  a second occurrence later in a session is still reported; it needs 5 consecutive
  misses (≈25 s), because a page legitimately withdraws one window before revealing
  the next, and because that is strictly LATER than the scoped guard's 15 s, which
  knows which run window belongs to the call in flight and must get first refusal (a
  test guards that ordering); it ARMS ON FIRST SIGHTING, since boot has no window on
  purpose; it reports ONCE PER EPISODE, so a stuck app cannot bury the first and most
  useful line; and it never reveals an empty window, but — unlike the scoped guard —
  does not get to decline, falling back to the task chooser, because after 25 s the
  user is owed a target. It logs the state of every candidate window before revealing
  anything: a user with no window cannot file a useful report, so the log must.
  What it is NOT: a cure for a wedged UI. It runs on `after()`, so it is dead
  whenever the main thread is blocked (`App.restart`'s `time.sleep` loop being the
  known case). It reports WITHDRAWN windows, never WEDGED ones.
- The "what counts as viewable" rule now lives in ONE place (`visibility.py`), shared
  by both guards. The `guard_ambient` discovery — that the always-open message window
  silently disabled the scoped guard for the whole 2026-08 hunt — was expensive to
  make once and must not be re-derived differently by two callers. Fixed en route: the
  shared check walks the toplevel TREE, where the old one looked at `root.winfo_children()`
  only. A run window is a child of its TASK window, so one level down cannot see it —
  the scoped guard escaped that only because it passes its own run window in by hand,
  and a global guard built the same way would have reported NO WINDOW with a run window
  on screen. The walk descends through toplevels only, never into frames, so page
  content does not make it expensive.

- **`getrunwindow` audit finished: four pages could leave the app with no usable
  window, all the same defect.** `getrunwindow()` builds the run window WITHDRAWN
  and withdraws the task window too, revealing something only if it opened a
  `thenshow` wait — which needs BOTH a `msg` AND a mature repo. Every caller that
  passes no msg therefore has to reveal for itself, and four did not. All four now
  use the idiom already documented at the join and glyph-rename pages: `waitdone()`
  (in case a wait covered the build), then a `deiconify()` + `update_idletasks()`
  guarded on `exitFlag`.
  - **Ad hoc sort group page** (`Categories.addmodadhocsort`): `runwindow.wait()`
    without `thenshow` sets `showafterwait = winfo_viewable()|thenshow`, which is
    False on a window just created withdrawn — so the `finally: waitdone()`
    revealed nothing and `wait_window(scroll)` blocked on a window the user could
    neither see nor dismiss. Byte-for-byte the defect the 1.3-era changelog records
    as fixed in `generator.getresults`; this copy was missed. The wait also showed
    "No Particular Reason" (no msg was passed) and now names what it is doing. The
    over-70-senses warning branch had the same hole one step earlier — its
    `waitdone()` ran before any wait existed, then it blocked on `wait_window(w)`.
  - **Add-morpheme prompt** (`Segments.promptwindow`): `lift()` cannot map an
    unmapped window and the `waitdone()` beside it was a no-op, so the form blocked
    invisibly — once per gloss language.
  - **Segment Interpretation page** (`setSdistinctions`): built the whole page and
    ended on a no-op `waitdone()`. It is an Advanced-menu command, so it returns
    straight to the event loop and nothing downstream reveals anything: this is a
    plain "no window at all" until `guardvisible` fires. Its
    language-not-in-segment-dictionary early return also left both windows hidden
    behind the notice, and now hands the screen back via `on_quit()`.
  - **`tryNAgain`'s no-check error branch**: builds an error page and returns. On a
    mature repo `getrunwindow(msg=…)` opened a wait that nobody ever closed — and a
    viewable wait window suppresses `guardvisible` by design, so the user sat on
    "Resetting unSorted items" forever, over a message they never saw. This was the
    one hole the watchdog could not have caught.

- **The same bug outside `getrunwindow`: a `withdraw()` whose `deiconify()` is not in
  a `finally`.** Kent's point, and correct — `getrunwindow` is the producer with a
  name, not the class. Two more found and fixed:
  - **`Tone.addframe`**: hid the task window for `ToneFrameDrafter`'s sake, and only
    the drafter's `submit` put it back. Abandon the drafter instead of submitting and
    both windows stayed hidden with nothing coming — reachable in two clicks from the
    ‘Add Tone frame’ menu item, needing no sort state at all.
  - **`Segments.parse_foreground`**: withdraw → parse → reveal was straight-line, so
    any exception out of the parse skipped the reveal: traceback to the log, blank
    screen to the user.
  Both now `try/finally`. NOT fixed, recorded in the agenda item as a decision:
  `App.restart` withdraws both windows and then waits on the write with
  `while self.writing: time.sleep(1)` on the Tk main thread — no window by design, and
  `guardvisible` (an `after()` callback) cannot fire at all while that loop sleeps, so
  a failed restart reproduces the original field report exactly, watchdog included.

# Version 1.14.2

- **UI scale is now the screen's DPI, not a ratio against one developer's laptop.**
  `Theme.setscale` computed `this screen ÷ Kent's 1920x1080 (286x508mm)` across four
  ratios — two pixel, two millimetre — and kept whichever deviated MOST from 1. Three
  things were wrong, and every previous fix here was a guard bolted onto the third: the
  reference was a MACHINE rather than a physical quantity; ONE number answered two
  independent questions (how big a glyph should be, and how much content fits — a 4K 15"
  laptop and a 4K 40" TV have identical pixel counts and opposite needs, which is why a
  big screen produced huge text instead of more text); and the rule MAXIMIZED, so any
  single bad reading dominated the whole UI. It is now `winfo_fpixels('1i')/96`, i.e. the
  platform's own DPI — which on Windows the user has already declared via display scaling,
  and which every other app on their desktop already obeys. Correct either way Tk is
  built: DPI-aware reports 192 at 200% and we scale by 2.0; DPI-unaware reports 96, we
  scale by 1.0, and Windows magnifies the window itself. The mm reading, the four-ratio
  min/max and the plausibility test are gone (nothing left to guard); a 48–480 dpi band,
  the 1% no-op and a 0.5–3.0 corruption clamp remain. The old computation is retained
  unreachable for one release. NB 2.0 is now a LEGITIMATE scale, so the ceiling went back
  up from the 1.5 that briefly guarded the old rule.
- **`availablexy` — the real-estate question — got a sound basis.** New `workarea()`
  prefers `wm_maxsize()` (on Windows the screen MINUS the taskbar) when it is a plausible
  reduction of the screen: a window cannot be dragged above the top edge there, so
  anything overflowing the bottom is unreachable rather than merely awkward. The 50/50/100
  chrome allowances now scale with the UI (a title bar really is ~100px at 200%). And
  there is a FLOOR: this subtracts `_measure_siblings`' total from the screen, which on a
  busy page can approach or exceed it and yield a tiny or negative `maxwidth` — and
  `Label.wrap()` takes `min(self.wraplength, self.maxwidth)`, so a tiny value wraps text
  at a few pixels, which is exactly the one-character-per-line button labels seen in the
  field. It now floors at 200px and logs the measurement instead of laying out against it.
- **FIX (update loop): two unbounded recursions in `vcs.py`.** `checkout` recursed with
  another `_` appended on every failed delete, forever, minting `work_from_x`,
  `work_from_x_`, `work_from_x__`… (now 3 attempts, then a log); `pull` called itself
  unconditionally on "Automatic merge failed", invoking `checkout` each pass (now one
  retry). Together these are the "recursive `cannot delete branch main`" a field machine
  reported — a one-line git failure turned into an unrecoverable spin.
- **FIX (update): branch deletion is scoped to the branch we generate.** `checkout`
  deleted ANY existing branch a caller named and let git's DWIM re-create it from
  `origin/` — an implicit `reset --hard` nobody asked for. Only the defaulted
  `work_from_<username>` is ours to recycle now. `remove_branch` additionally refuses
  `main` and the currently-checked-out branch, logging the caller with a stack, since both
  call sites already guarded `main` and yet the field saw it attempted.
- **`Try testing version` / `Revert to main` now reset properly** via new `hard_checkout`:
  `checkout -f -B <branch> origin/<branch>`. Deliberately destructive — this UI is used by
  people who don't use git, so local mess SHOULD be overwritten — and it retires the
  standing `need to also / git reset --hard origin/main` TODO. It works while standing on
  the branch (unlike delete), names the source explicitly (no DWIM), and discards
  working-tree changes, which delete-and-recreate never did: `branch -d` is the SAFE
  delete and refuses unmerged branches, so the old path destroyed nothing but also reset
  nothing. `switchbranches` (the maintainer's publish loop) deliberately does NOT use it —
  resetting there would discard the very commits it is about to push.
- **`share()` no longer churns branches with nowhere to push.** Under `program.me` both
  push loops iterate `localremotes()`, so with none present they do nothing — yet
  `switchbranches()` still ran twice, rewriting the working tree to the other branch and
  back. That was the entire observed effect of an update whose own log said `remotes: []`.
  Also removed ~17 lines of unreachable code after that method's `return`.
- **Right-click a word on the segmental/tone sort page → "Not {profile}"**, matching the
  verify page and the syllable pages' class escape. The sort page's button stays; same
  wording, same action (`itemstosort` → `unverify_profile` → advance).
- **The two profile pickers scroll.** `ask_group_rename` and `pick_syllable_profile`
  gridded up to twelve options plus "Other…" and "Cancel" flat into the window, so on a
  short or scaled screen the rows that fell off were the two ESCAPES — and both windows
  are `exit=False`, leaving no button at all. Options now scroll; the nav stays outside.
- FIX (`setprofile` never accepted the argument every caller passed): `SettingsUI.setprofile`
  lacked the `**kwargs` its sibling `setcheck` has, so `setprofile(toverify=True)` raised
  TypeError out of `drive_work`'s `on_done` and took the mainloop down on a field machine.

# Version 1.14.1

- **A LIFT that won't parse is now diagnosed, and repaired where it can be.** The load
  path was doing `except Exception: raise BadParseError(...)`, throwing the real error
  away — message, line and column with it — so an unopenable lexicon said nothing about
  why. It now logs the exception, the file's size / mtime / sha256, the failing line and
  column with its neighbours, the tail, and the **committed HEAD copy's** size, sha256 and
  last five lines. That last part is what separates "the corruption is in history" from
  "something broke the file since it was committed" — a distinction that had to be made by
  hand, and wrongly, before it existed.
  - Where the damage is a shape we recognise — an attribute value carrying unescaped
    quotes — `_repair_unparseable` fixes it in place, verifies by re-parsing BEFORE
    writing anything, keeps the original as `<name>.unparseable-<stamp>`, and says what it
    did. Repair beats the rollback originally planned for this: it discards nothing, and
    it works even when the bad bytes are also the committed ones.
  - Deliberately narrow. It only runs on a file that already failed to parse, aimed at the
    reported line; the pattern is anchored so the damaged attribute must be the LAST on
    its line with every earlier one well-formed. A line with several damaged attributes is
    refused rather than greedily rewritten — that could produce something that parses but
    MEANS something else, which is worse than failing to load. Bare `&` is escaped; an
    existing `&amp;` is left alone.
- **A failed `fsync` now fails the save.** It used to log a warning and carry on, which
  was worse than not trying: if the fsync fails with ENOSPC the tail may never reach the
  disk, but the save-time validation reads the file back through the PAGE CACHE, sees it
  complete, and replaces a good lexicon with one that is short after the next reboot.
  It now propagates, so `write_OK` is false and the existing notice tells the user —
  no silent "saved".
- **Inflection-class affix sets are stored as JSON**, not `str(tuple)`. `_tuplize` turns
  JSON's lists back into tuples, because the parser's `Catalog` uses the affix set as a
  `Counter` key and a list would silently miss every lookup. The reader takes both
  formats and always will: nothing migrates anything — a trait is only rewritten as JSON
  when its sense is re-parsed, so a lexicon holds both indefinitely. Verified on real
  data: `(('', ''), ('', 'z'))` and `[["", ""], ["'", "'"]]` in one file, both read, and a
  restart-plus-parse collapsed two identical JSON traits into ONE catalog option — which
  only holds if the reader returns hashable tuples.
- **Non-string values can no longer reach a LIFT attribute.** This is the root cause of
  the corruption above, and it is subtle: ElementTree's `_escape_attrib` is written as
  `if "&" in text: ...` inside a `try` that catches `TypeError`. Hand it a TUPLE and
  `"&" in text` is a MEMBERSHIP test — it returns False and raises nothing, so every
  escape is skipped, the tuple is returned untouched, and the serializer then writes
  `" %s=\"%s\"" % (name, value)`, i.e. `str(tuple)` — Python's repr, with Python's own
  quote-switching. A tuple whose member contains `'` therefore lands as a raw `"` inside a
  `"`-delimited attribute. Silently, at set time and at write time. Guarded at both doors
  into ET's attrib dict — `Node.__init__` and a new `Node.set` — refusing containers and
  coercing scalars with a log line. `ValueNode.myvalue` alone was the wrong altitude:
  `annotationvalue` builds an `Annotation` directly when none exists, and
  `annotationsupdate` calls `.set()` and the `Node` constructor straight from a dict.
- The status window's first message wrapped to about a fifth of the window. `_wraplength`
  was measuring `winfo_width()` before the window was mapped, and a `ScrollingFrame`
  carries `grid_propagate(0)`, so it reported some small default instead of the geometry
  we asked for. It now measures only when mapped, falls back to the requested width, and
  re-wraps shortly after the window appears — previously only a manual resize fixed it.
- Diagnostics kept, not behaviour: `rx.make` times every pattern compile and logs
  `SLOW REGEX COMPILE: …s for N chars [profile]` above 0.5s, with the profile named. The
  presort hang that prompted it did not reproduce (`CVCVCV`/`V1=V2=V3`, 32 vowel groups),
  and nothing in `rx.py` changed — so this stays as a tripwire rather than a fix.

# Version 1.14.0

- **Flipping a primitive on the class escape now records it as VERIFIED** — a deliberate,
  documented exception to the rule that verification is an independent step. Earlier in
  this release the flip merely DROPPED the contradicted code, leaving the primitive
  unconfirmed; that left a hole, because `profile_class_of_sense` reads the ANNOTATIONS,
  so the word moves to its new class immediately, while `syllable_prep_complete` — the
  single gate for the Task-1 board, the Task-2 board and `runcheck` — is only
  re-evaluated at a task boundary. A word could therefore be profile-sorted inside a
  class whose defining primitive nobody had confirmed. Admissible for PRIMITIVES ONLY
  (`#C`/`C#`/`syls`) because the user is stating the primitive's VALUE rather than placing
  a word — the one statement the prep verify page exists to collect — and the option set
  is too small to mean anything else: `#C`/`C#` are binary, so "not C" fully determines
  V, and `syls` comes from an explicit chooser. Commented at length in
  `escape_profile_class` as NOT to be copied: everywhere else, placing a word actively
  un-verifies it (`marksortgroup` calls `rmverification` unless told otherwise), and
  writing "verified" at the moment of the edit is exactly the conflation the rest of the
  codebase is built to avoid.
- **Single-item groups no longer auto-verify under an `=` check.** `verify` marked any
  group of one verified and moved on, so *nephew*, alone in `V1=V2=e`, was confirmed
  without ever being looked at. The shortcut is right that a group of one has no "do these
  belong together?" to ask — but under an `=` check the unasked question is whether
  `V1=V2` holds for that word *at all*, and the right answer may be to skip it as not
  applying. (AZT categorises before it describes: the group's VALUE is set later, which is
  why a new group can be born with an integer name and `V1=V2=1` is fine.) Gated with
  `_na_is_a_result`, the predicate that already decides NA's treatment in the same
  function, so there is one definition of "equality check"; every other check keeps the
  shortcut, and macrosort keeps it too, since verifying sort GROUPS against a letter is a
  different question.
- **Flagging the second-to-last member of a group no longer clears the group.** At two or
  fewer remaining, one "not this" used to remove every other member too, on the reasoning
  that a group this broken is best restarted. Easier joining makes that much less
  valuable, and it took the choice away from the user — so removing the penultimate
  member now removes only that word, leaving a group of one the user may keep or clear as
  they like. Verified live. The close-and-move-on half is KEPT, and only for the LAST
  member: with nothing left there is no group to verify, so the page ends — WITHOUT
  confirming it verified, since the OK button is what confirms. Gated rather than deleted
  (`Sort.REMOVE_REMAINDER_AT_PENULTIMATE = False`) in case it earns its way back; on
  `Sort`, so SortS/SortV/SortT share it. The old loop also mutated the list it iterated —
  the gated branch now iterates a copy.
- **The status window keeps the session's messages.** It always appended (newest first,
  one Label each) but `ScrollingFrame` sets `grid_propagate(0)`, so with no geometry the
  window shrank to about a line: the older messages were there, clipped, with nowhere to
  scroll. Now sized to 55%×60% of screen — deliberately not fullscreen, since it pulses
  `-topmost` on each message and must never cover the work. The Close button is restored
  and is now load-bearing: closing is the only thing that clears the list (the next
  message opens a fresh window), and `exit=False` means there is no Exit button.
- **The by-hand syllable-profile page fits on screen.** Its "already in play here" column
  was a plain Frame spanning the rows, so a class with many groups in play stretched the
  layout, pushed the buttons to the bottom of the page, and ran the list off it. Now a
  `ScrollingFrame`, which takes the size the grid gives it and scrolls its own content, so
  the buttons sit under the entry field where they belong.
- **Drag one group button onto another to join them**, on the sort page (macrosort or
  not). Verified live. The drop names only the pair and which side survives — dropping A
  on B keeps B, because the segmental tiebreak existed only for want of knowing the
  user's intent, and a deliberate drop *is* that intent. Syllable profiles still open
  `choose_join_direction`: there one direction corrupts real data, so the drop asks
  rather than answers. Afterwards the page repairs itself in place — A's button is
  removed, B refreshes — instead of closing.
  - `join()`'s `join_pair`/`_do_join` were closures over the join PAGE (its `buttons`,
    `check`, `buttonclass`, `current_pair`), so nothing else could join a pair. Lifted to
    `Sort.join_groups(pair, macrosort=False, keep=None, on_done=None)`; the join page
    still routes through it and behaves as before (verified separately before the drag
    layer went on top).
  - `ui_tkinter` gained an opt-in `dragthreshold`: `draggable_bindings` started the drag
    on `<ButtonPress-1>`, which eats the click of any *clickable* widget. With a
    threshold the press only arms, and the drag starts on the first motion past N pixels,
    so a click still sorts and a right-click menu still posts.
  - Two Tk details that made this fail silently in both the UI and the log:
    `tkinter.dnd.dnd_start` reads `event.num` to build its release binding, and a
    `<B1-Motion>` event carries `'??'`; and `DndHandler` binds `<Motion>` on the same
    widget whose `<B1-Motion>` we bind — the more specific pattern wins, so dnd's own
    motion handler never ran and no drop target was ever recorded.
  - `removegroupbutton` delists as well as destroys: `groupbuttonlist` feeds
    `updatecounts` and `groupvars` feeds `get_selected`. The repair also clears the
    example cache for BOTH groups, since a join moves membership through
    `updatebygroupsense`, which is not one of the paths that invalidates it.
- **Rename a misnamed syllable profile group.** A group can be internally consistent but
  wrongly named, and join can't fix it when the correct profile doesn't exist yet — which
  is the common case, the legal-profile space being far larger than the attested one.
  `Sort.rename_profile_group` renames through `Categories.rename_group`, and the chooser
  is `pick_syllable_profile`'s two pages with the verb changed. Offered by right-click on
  the verify page's **title, instructions and OK button** — every surface that shows the
  profile name. Afterwards it calls `reverify_group(new)`, so the page returns to the
  same group under its real name rather than moving on.
- **The check label reads on one line.** `CVCC` stacked over `V1` needed the user to
  combine the two; it now shows the profile with the check's own segment(s) in bold.
  `params.check_segments` maps a check to SEGMENT indices (via `_profile_segments`, so
  `Vː` stays one unit) and handles multi-position checks — `C1=C2` marks both. A Tk Label
  carries one font for its whole string, so each segment is its own Label. Checks that
  aren't positional keep the old two-line form rather than showing an unmarked profile.
  The marked segment is bold AND underlined — bold alone didn't carry at that size — and
  the letters sit flush: `Gridded.__init__` pops `padx`/`pady` into GRID padding before
  the Tk widget sees them, so the Label's own padding (1px a side, 2px between adjacent
  letters) is only reachable after construction.
- The group-button count no longer drifts low. `ExampleDict.prefetch` fills
  `nodes_by_code` once per boot and `clear_cache` had a single caller —
  `removeitemfromgroup`. Adding a word to a group never invalidated it, so buttons
  under-counted by however many words had been sorted in since boot (76 where a recompute
  said 84). `marksortgroup` now clears the entry it just changed.
- "Removing {items} from '{glyph}' to make room for {new}" was still an `ErrorNotice`
  with `wait=True`, blocking mid-macrosort to report a removal that happens regardless.
  Now a status-window notice (missed in the 2026-08-01 conversion pass).
- The no-window guard no longer fires on a slow build. It waited 2 s — less than a sort
  page takes — and revealed the bare run window: a fullscreen block of theme colour whose
  only content was its own exit button. Now 15 s, and it reveals only a window that has
  children, since a window offering nothing but "quit" is worse than none.

# Version 1.13.24

Consolidates the 1.13.22 and 1.13.23 bumps, which carried no notes.

- **The UI no longer freezes when the daemon stops answering.** `collab_poll` was calling
  `session.status()` on the Tk main thread, so a daemon that listened without answering
  blocked the whole app for `rpc.call`'s 300 s default — and because the poll can fire
  inside `wait_window`'s nested loop, the freeze could land mid-sort (Kent's faulthandler
  dump, 2026-08-21). Both daemon calls now run on a worker thread, `poll_remote_change`
  included: its own docstring says the `since_sha` enrichment is a *second* call once HEAD
  has moved, so leaving it behind would have kept half the hang. New `_collab_poll_done`
  does the widget work back on the UI loop, re-checking `self.collab is session` in case
  the project was disconnected while the RPC was in flight. `_collab_poll_busy` makes a
  tick skip while one is outstanding (one thread on a wedged daemon, not one per 10 s),
  and rescheduling moved into the tail's `finally`, so the cadence is 10 s after
  *completion* and the loop can't die. Interim visibility: the outage is now announced
  once to the status window, with a recovery line and elapsed minutes, since threading it
  otherwise made an unreachable daemon completely silent. Deliberately does not claim
  saves are unaffected — a wedged daemon may block those too.
- **`getrunwindow` can no longer return with every window hidden.** It reveals the run
  window only when a wait was started, and that needs a msg AND a mature repo, so any
  caller without a msg — and *every* caller on a new repo — depended on something later
  deiconifying. The 2026-07-29 field bug was a path where nothing did: console only, and
  closing it lost the app. New `guardvisible()` schedules a check 2 s out; if nothing is
  viewable (`self`, the run window, the root and its children, so an active wait or any
  open dialog counts) it reveals the run window and logs `NO WINDOW: nothing viewable …`
  at warning. Deferred rather than revealing unconditionally, to leave the fast path and
  XWayland's expensive deiconify alone. Uses only `ui_interface` methods, so it holds for
  the webview backend.
- **Three `UnboundLocalError`s of one shape: a branch chain with no `else`.**
  - `ui_shell.getgroup` had branches for `'V'/'C'/'CV'/'T'` only, so selecting a syllable
    profile to sort ("Sort Word profiles", cvt `'S'`) fell through to `return w` with `w`
    never assigned. `'S'` now has its own branch, titled from `syllable_check_name`
    ("Which word-initial sounds?"), and a residual `else` opens a generic picker while
    logging the cvt — a caller landing there may want a different picker.
  - `analysis.groups`'s theoretical-possibilities branch is documented "C or V only" and
    reached `todo=set(todo)|…` with `todo` unbound for anything else. `'S'` primitives
    take their groups from the node, so `todo` now starts empty and the existing union
    returns exactly the current groups.
  - Found en route, NOT fixed (filed as the CV-group-selection-dead item): the `'CV'` branch
    omits `_getgroup`'s required `window`, reads `status.group()` before the user has
    picked, and `groups()` returns `None` for CV/VC/T while `groups_visible` iterates it.
- **A primitive change now invalidates what it contradicts.** `escape_profile_class` wrote
  the annotation and nothing else, so marking `C#=False` left the sense's own
  `lc primitive verification` asserting `C#=C` while the annotation read `V` — and stored
  check values are authoritative, so every reader was right to trust the stale code and
  the word kept coming back in later tests (Kent 2026-08-21). It now drops that sense's
  code for the changed check (same rule as `analysis._set_confirmed`: check is everything
  before the first `=`), and the `lc` code under `SYLLABLE_SLICE_SENTINEL`, whose
  pseudo-profile is a constant a word cannot leave. Verification keyed by a profile or
  class the word HAS left is harmless residue and is left alone. (**Superseded within
  1.14.0** — see the primitive-flip entry above: it now REPLACES that code with the new
  value rather than dropping it.) Root cause worth
  keeping: `_set_confirmed` is only ever called from `mark_slice`, which iterates
  `members_in_slice` — the slice, not the mover — and `mark_for_reverify` deliberately
  preserves member confirmations, so a sense moving between groups never had its own code
  invalidated. Other move paths may need the same two calls.
- **The syllable class escape is a context menu on the word, on both pages.** It was a
  window reached from a button at the bottom of the sort page, and from a verify-page
  menu entry whose only job was to open it. `ask_class_escape` became
  `class_escape_items(task, sense, on_applied)`, returning `(label, cmd)` pairs for
  `attach_context_menu`; the verify page extends its menu with the moves themselves, and
  `build_present_sense` hangs them on the word Label with the sort page's gate and
  advance behaviour carried over. En route the labels stopped restating the whole
  destination class four times — each names only the axis it moves (`consonant initial`,
  `vowel final`, `Shorter`, `Longer`, three of them at one syllable), reusing the
  `profile_class_initial_name`/`_final_name` renderers that already existed.
- `profile_class_count_name` said "1 syllables". Now two whole msgids (`1 syllable` /
  `{n} syllables`), not a fragment plus an `s`, which fixes it everywhere the renderer is
  used.

# Version 1.13.21

- FIX the chosen chart word losing its picture, root cause found. The word
  picker's `optionlist` carries only `{'code': i.id}`, so `select_example`
  re-looked the id up in `db.sensedict` — which returns a DIFFERENT sense object
  for the same id, one whose `illustrationvalue()` is empty. Hence "No
  illustration value for <id>" for a word whose picture the picker had just
  displayed. The picker now hands back the object it showed
  (`selected_sense`, via an id→sense map built alongside `optionlist`), and
  `select_example` prefers it, falling back to the `sensedict` lookup. Those
  senses come from `alphabet.senses_for_glyph` filtered on
  `illustrationvalue()`, so the returned object is known to carry both the
  illustration and the compiled image.
- `select()`'s `print` became a log line.
- NOT a regression, for the record: more words now appear in the picker (9 where
  3 showed before) because it lists VERIFIED senses, and 1.13.8/1.13.9 stopped
  compound `=` checks deleting each other's verification codes. More words stay
  verified, so more are offered.

# Version 1.13.20

- `getimagelocationURI`'s two remaining `print()` calls are now `log.error` with
  the sense id, the resolved path, and the raw `illustrationvalue()`. Those two
  lines are the only account of WHY a word has no picture, and sending them to
  stdout in a GUI app meant they were lost. With this, the line immediately
  above "couldn't attach an image to the chosen word" always names the cause.

# Version 1.13.19

- FIX the chart picture that shows on the word-picker page and then not on the
  chart. `get_kwargs` re-scaled when `.scaled` was missing but gave up when
  `.image` itself was missing — and `.image` is only ever attached by
  `getimagelocationURI`, which runs over the PICKER's sense list. An example
  reaching the chart from a saved exid (or as a different object out of
  `db.sensedict`) therefore had no image at all, and fell through to "no usable
  image" with no attempt and no error. It now loads one, the same way the picker
  does. Diagnosis came from the field console: the "no usable image" line fired
  with no "couldn't scale" line beside it and no DIAG-chartimg, which places the
  call in `create_chart` and proves `img` was None rather than unscalable.

# Version 1.13.18

- FIX alphabet settings overwritten with DEFAULTS, and user values not reaching
  the file (field 2026-07-31). `alphabet.json` is the authoritative store, and
  `makesettingsdict` serialises it FROM the `alpha_*` accessors — but each of
  those answered a hardcoded default whenever its private `_alphabet_*` attr
  hadn't been populated this session (`alpha_copyright` returned the literal
  "Set Alphabet Copyright!"). So a save wrote that placeholder straight over the
  stored value. New `Settings._alpha` gives them one shape: set-if-given, then
  read the private attr, then **the domain store**, and only then the default.
  A save with nothing new to set is now idempotent — it rewrites what is already
  there instead of a placeholder. `alpha_ncolumns`, `alpha_chart_title`,
  `alpha_copyright`, `alpha_pagesize` use it; `alpha_exids` keeps its int-key
  normalisation and gains the same store-before-default rule, which stops an
  early save writing `{}` over the user's chosen example words.
- REVERT the 1.13.16 half of this. Routing `init_chart_data`'s reads through the
  `alpha_<k>()` accessors was wrong and made the clobber worse: it loaded the
  accessors' defaults into the chart, which `save_settings` then wrote back.
  Reads come from `mgr.get('alphabet_<k>')` again, and with the accessors now
  falling back to the same store the two agree either way.

# Version 1.13.17

- DIAG-chartimg (temporary, grep to remove): the chart's chosen picture shows on
  the word-picker page and then not on the chart, with nothing in the log or the
  console. Since the "no usable image" lines never fire, the bitmap is fine and
  the button DID receive an image — which points at a silent Tk failure
  (PhotoImage garbage-collected, or created in a different interpreter than the
  widget; there is a second "fakeroot" used for image scaling). `select_example`
  now logs both sides' identity: sense/image/photo ids, photo dimensions, the
  widget's `image` and `compound`, and each side's `tk` interpreter.

# Version 1.13.16

- FIX alphabet-chart settings not persisting (chart title, copyright — field
  2026-07-31). The chart SAVED through one store and LOADED from another:
  `AlphabetChart.save_settings` writes `settings.alpha_<k>(value)`, while
  `AlphabetChartData.init_chart_data` read
  `settings.mgr.get('alphabet_<k>')`. Anything whose value lives on the
  accessor therefore never came back, and the field reverted on every open.
  The read now goes through the same `alpha_<k>()` accessor it was written
  through; `mgr.get` remains only as the fallback for keys with no accessor.
  `copyright` also gained a default (it had none, so it loaded as `None`).

# Version 1.13.15

- `getimagelocationURI` (`frontend/alphabet_chart.py`) had a BARE
  `except Exception: return 1` around `ui.Image(di)` — the only branch there
  with no output, so a word silently became "not picturable" and the chart
  reported `0 picturable (diag=no_picture)` with nothing in the log or the
  terminal, on a PNG that opens and compiles fine standalone (field
  2026-07-31). It now logs the sense id, the resolved path, and the exception.
  - Why the exception gets there at all: `Image.__init__` catches its own OPEN
    failure (the "Exception opening image" line) but calls `compile()` OUTSIDE
    that try, so a `PhotoImage` failure propagates out of the constructor.

# Version 1.13.14

- The form-update conflict message is a NotifyUser, not a blocking ErrorNotice
  (`backend/core/lexicon.py`, both branches of `updateformtoannotations`). The
  form is left unchanged and the pass carries on, so it is worth saying and not
  worth stopping for.

# Version 1.13.13

- `SortGroupButtonFrame._playback` is permissive again. 1.13.4 introduced two
  new ways for it to report "no audio" — `SoundSettings.ensure()` raising (a
  machine with speakers but no mic hits `default_in`'s AttributeError) and a
  `check_missing_attrs()` gate — and each turns a play button into an inert
  LABEL, which reads as "the buttons don't work". The gate is gone, and an
  `ensure()` failure now falls back to whatever settings object already exists
  (task → program → program.settings) and to the task/program PyAudio handle.
  Only a total absence gives up. A play that fails at CLICK time is recoverable
  and says so; a label is a dead control.
- This was made in response to "buttons doesn't work for sort groups, at least
  not in tone" — which turned out to mean the `buttoncolumns` SETTING (1/2/3
  columns), not the button widgets. So this change fixes nothing that was
  reported. Kept because it only widens fallbacks and cannot break a path that
  worked. The actual report is `azt/the dead-sort-group-buttons item`, and it
  is untouched.

# Version 1.13.12

- FIX `AttributeError` on `image.scaled` in `OrderAlphabetUI.get_kwargs`
  (`frontend/alphabet_chart.py:61`). `.scaled` is a LAZY CACHE — `scale()` and
  `compile()` populate it, and `Image(compile_now=False)` skips it — so a
  picture that loads and displays fine elsewhere can still have no `scaled`, and
  reading it straight raised. `get_kwargs` now scales the image itself
  (`scale(1,pixels=100,scaleto='height')`, the same call the word picker uses)
  and only falls back to a word-without-picture if that fails. The user picked
  that word to see it; dropping the illustration is not an acceptable fallback.
- `select_example` clears the button's image when the new kwargs carry none —
  it UPDATES an existing button, so the previous pick's picture would otherwise
  stay under the new word.

# Version 1.13.10

- REVERT the 1.13.7 `_getgroup` hunk. Putting NA back in the to-verify list for
  `=` checks made NA verify pages reachable again, and an NA verify page's click
  action REMOVES the word from NA — which unsorts it and sends it back to the
  sort queue. Field 2026-07-31: "words are being presented to sort, which had
  been sorted NA… i.e., major regression". Losing sort work outranks being able
  to verify, so NA is out of that list again until the verify page's behaviour
  on NA is settled.
- This re-opens the 1.13.7 bug: an `=` check whose only remaining group is NA
  reports "you don't have {ps}-{profile} lexemes grouped in the ‘{check}’ check
  yet". That is the lesser harm, and it is now the open question — the NA verify
  page needs an action that is not "remove from group" before NA can ride the
  verify queue.
- KEPT: 1.13.8 and 1.13.9 (exact check matching in `modverification` and
  `confirmverificationgroup`). Those strictly narrow what a write touches and
  cannot unsort anything.

# Version 1.13.9

- FIX the second half of 1.13.8, which I had left in place on the grounds that it
  was unreachable. `Categories.confirmverificationgroup` now matches the check
  exactly, like `modverification`. Its old comment — "Length is relevant here
  because V1 must match V1=V2, if present" — was exactly backwards: a code's
  check part is everything before the LAST `=`, so `V1` and `V1=V2` are
  different checks with different groups, and treating one as the other is the
  bug.
- Scope of the 1.13.8/1.13.9 collision, correctly stated: it needs TWO checks in
  play where one's name is a prefix of the other's — `C1=C2` alongside
  `C1=C2=C3`, as in the field screenshot. Verifying the shorter deleted the
  longer's code. It is not specific to NA; NA is where it showed, because an NA
  code's check part is compound whenever the check is.

# Version 1.13.8

- FIX (compound `=` checks unverified each other forever — field screenshot
  2026-07-31 showing "Tous les groupes ‘CVCCV’ de la ‘C1=C2=C3’ check sont
  vérifiés et distincts!" cycling C1=C2=C3 → C1=C2 → C1=C2=C3 → C2=C3 → …).
  `Categories.modverification` found the code to replace with a SUBSTRING test,
  `check in '='.join(i.split('=')[:-1])`, where its own comment says "the *whole*
  current check". A verification code is `<check>=<group>` and checks are
  themselves compound, so verifying under `C1=C2` matched both its own
  `C1=C2=NA` and the sibling `C1=C2=C3=NA`: the loop replaced the first, set
  `add=None`, then took the `else: values.remove(code)` branch for the second and
  DELETED the longer check's verification. Every pass over the shorter check
  unverified the longer one. Now an equality test.
  - Asymmetric by construction: only the SHORTER check clobbers the LONGER one
    (`'C1=C2=C3' in 'C1=C2'` is False), which is why the damage looked like
    groups spontaneously reverting rather than like a write failing.
  - Most visible on NA, whose membership overlaps heavily across an `=` check
    and its compound siblings — hence "x=y=NA isn't keeping verification" while
    `={a,e,i…}` appeared to hold.
  - `confirmverificationgroup` had the same substring shape (`if check in i`) —
    fixed in 1.13.9, see below.

# Version 1.13.7

- FIX (REGRESSION from 1.13.3's NA work: verification died on every `=` check —
  C1=C2, V1=V2, CV1=CV2 — field 2026-07-31). `_getgroup` was switched to
  `groups_visible()` for ALL three of its flavours. That is right for `wsorted`
  and `torecord`, but the to-verify queue on an equality check is the one list
  where NA legitimately belongs: the presort partitions words into the equal
  group(s) and the not-equal remainder → NA, so NA IS that check's result set,
  and verifying it is how the user pulls genuine matches back out by hand.
  Stripping it meant that as soon as the real group was verified the list came
  back EMPTY, and `_getgroup` reported *"you don't have {ps}-{profile} lexemes
  grouped in the ‘{check}’ check yet"* and returned — so the whole check read as
  having nothing to verify. Where the presort had put everything in NA, that hit
  immediately.
  - The two rules were already written down and simply got crossed: rule C
    ("NA is never LISTED") governs lists you pick a TARGET from — sort buttons,
    the reassignment buttons on the verify page; rule B is the verify queue,
    whose gate `StatusDict.groups(toverify=True)` already applies itself via
    `_na_is_a_result`. `StatusDict.nextgroup`'s docstring even reserved itself
    for "a verification advance that legitimately needs NA on an '=' check" —
    which had no caller until now.
  - `_getgroup` now picks its list AND its advance together: `groups()` +
    `nextgroup()` when `toverify` and the check contains `=`, else
    `groups_visible()` + `nextgroup_visible()` exactly as before. The auto-pick
    branches must navigate the same list they were shown, or they can never land
    on the only group left.
  - Non-`=` checks are untouched: NA stays tracked, never listed, never
    presented (`sorting_engine.verify` keeps its own guard at the PRESENT site).

# Version 1.13.6

Fonts that ARE installed were reported missing. One shared table now answers
"what is this font called and where does it live" for Tk, PIL, the webview, and
ReportLab — `utilities/fonts.py`.

- FIX the big one: `register_fonts()` was all-or-nothing across BOTH families.
  The four Andika `registerFont` calls sat outside the per-family try, so a
  machine with Charis and no Andika raised into the outer handler and returned
  **False** — which both PDF generators read as "no fonts at all", logging "is
  Charis installed?" and producing a Helvetica chart. Neither installer ships
  Andika (`RunMeAsAdmin…bat`, `RunMetoInstall_Linux.sh` install Charis only), so
  that was the DEFAULT supported install. Families now register independently
  and `register_fonts()` is true if ANY succeeded — Charis alone is enough.
- FIX partial registration. Registering face by face let an exception abort
  mid-family, leaving `Charis-Regular` present, `Charis-Bold` absent and
  `registerFontFamily` never called — so `setFont("Charis-Bold")` died at DRAW
  time, long after the log line. `_register_one` resolves all four faces before
  committing anything to `pdfmetrics`.
- NEW `pdf_font()`: requested family → **Charis** → Helvetica, and
  `warn_if_downgraded()` says so in a user notice. Asking for Andika on a
  Charis-only machine now yields a real Unicode font instead of Helvetica, and
  the user is told which font the PDF actually used. `"using_helvetica"` still
  flows to the existing chart notice unchanged.
- FIX Charis v6 vs v7 at the family level. v6 is the family "Charis SIL"; v7
  renames it to plain "Charis". `ui_tkinter` hard-coded "Charis SIL", so a
  Charis-7 machine got Tk's silent substitute for every screen AND a blocking
  "Missing font!" notice at boot — on a machine where Charis is installed. The
  theme now probes the alias list and uses whichever resolves; only when NO
  alias resolves is the font recorded as missing.
- The v6/v7 file names were known in `ui_tkinter.charisfiles` but nowhere else:
  `ui_webview` knew only `CharisSIL-*`, and `pdf_fonts` tried its two spellings
  in a loop that could break early. All three now call
  `utilities.fonts.face_files`. DejaVu keeps its own suffix spelling
  (bare Regular, `Oblique` not `Italic`) via an explicit override, so a font
  that works today still works.
- `findfontfile` moved to `utilities/fonts.py` (re-exported from `ui_tkinter`,
  so its callers are unchanged) and ReportLab now uses it as a FALLBACK after
  its own `TTFSearchPath` — bare name first, absolute path second. Nothing is
  taken away from `TTFSearchPath`: the Windows entries and ReportLab's defaults
  are untouched, and the posix font dirs (never added — only Windows had a
  branch) are appended. Charis lives two levels down on Linux
  (`/usr/share/fonts/truetype/charis/`) where the existing one-level `'/*'` glob
  could not reach it.

# Version 1.13.5

A team project that boots without its server now SAYS SO, distinctly, every
time. Kent 2026-07-31: "we MUST see this, or we can't fix it" — field machines
were working whole sessions off the server with no way to tell.

- FIX the silent serverless boot. `collab.attach()` had eight paths that leave
  `program.collab = None`; seven were `log.*` only, and only the identity
  mismatch ever put anything on screen. All of them now go through `_decline()`,
  which records the cause on `program.collab_wanted` and shows a notice whose
  TITLE names that cause: settings unreadable / client software not found / no
  project code stored / server not answering / wrong copy of the project / could
  not hook the save path. Every notice states the fix, and every one ends with
  the same first fact — the work is safe, this session saves straight to disk.
- The ONE silent case left is a project that never opted in (`collab` unset).
  Its check stays first and alone, so a legacy project can't reach a notice via
  some later read raising — only "we can't tell whether this is a team project"
  is loud, and that one deserves to be.
- ADD Advanced → **"Reconnect to Collaboration server ({reason})"**, replacing
  the plain "Connect to Collaboration server" that a serverless team project used
  to show — the same label a never-connected legacy project shows, which is what
  made the outage invisible after the notice was dismissed. Next to it,
  "Why is collaboration off?" re-shows the boot notice.
- ADD `retry_connection()`, behind both the notice's "Try the server again now"
  button and the Reconnect menu item. It asks the daemon to restart itself first
  (`restart_server`), then re-probes `open_project`. A merely CONFUSED daemon is
  fixed by exactly this. A WEDGED one — up, holding the port, not answering —
  cannot accept the RPC by definition, so azt reports it and says to restart the
  server or its computer; recovering that is daemon-side work (agenda #1).
- Reconnect is a RESTART, not a hot swap. `attach()` is contractually required to
  run BEFORE `repocheck()` (which skips legacy VCS construction when a session
  exists), so hot-attaching mid-session would leave legacy repo objects built
  alongside a live collab session. Success takes the same restart path
  Connect/Disconnect already use.
- `backend/core` keeps zero frontend imports: the blocking acknowledge goes
  through `notify_error(..., wait=True)`, which carries the kwarg to
  `ErrorNotice`, rather than importing it. The "your work is safe" tail is a
  FUNCTION, not a module constant — a module-level `_()` would freeze the
  untranslated string at import, before `set_translator()` runs.

Still open (in `azt/the boot-without-server-access item`): no ⇅ title-bar state
for the outage, and no re-attach without a restart. Neither is needed to SEE the
problem, which is what this version is for.

# Version 1.13.4

Audio is a PROGRAM resource, and there is exactly one accessor for it:
`SoundSettings.ensure()`. Every place that reached for a piece of it raw is now
routed through that call. Shipped unverified — Kent verifies on live machines,
which needs a version to ship.

- FIX (the second half of the "'SortV' object has no attribute 'pyaudio'" bug,
  2026-07-31). `playbutton` needs TWO program-level things — the PyAudio handle
  and the device settings — and 1.13.2 only fixed the first, by hand-rolling
  `_audio_interface()`: task's own, else program's, else build one, a copy of
  `confirm_pyaudio`'s ordering living in the frontend. The settings argument
  stayed raw at `self.program.settings.soundsettings`, an attribute only ever
  created by `SoundSettings.ensure()` — which only the Sound task mixin runs. So
  a `SortV`/`SortC` verify page, which PLAYS but never records, missed it exactly
  as it had missed `pyaudio`, one argument to the right. `_audio_interface` is
  replaced by `_playback()`, which returns both halves from the single `ensure()`
  call: it stores the singleton at `program.settings.soundsettings` AND
  `program.soundsettings`, loads the persisted device choices from file, and via
  `confirm_pyaudio` in its `__init__` reuses or builds `program.pyaudio`.
- NOT a case for subclassing. `SortV`/`SortC` must NOT inherit the `Sound` mixin:
  `Sound` isn't "can play audio", it's "this task's job requires a validated
  CAPTURE device" — its `__init__` runs `soundcheck()`, which opens the mic-check
  window when the config doesn't validate, and it adds the Sound-settings menu
  item. A segmental sort would then interrupt sorting with a mic dialog on any
  machine with stale audio config, for a page that only plays. Playback has no
  per-task state; it stays a program singleton. The one asymmetry kept explicit
  in `_playback()`: a Sound task FIXES a bad config interactively, a sort page
  DEGRADES to a label.
- FIX two ways `_playback()` can now decline instead of crashing or building a
  dead player: a machine with speakers but no mic (`makedefaultifnot` →
  `default_in()` raises `AttributeError("audio_card_in")` even though playback
  needs no input card), and an output config that doesn't validate. The latter
  tests `check_missing_attrs()` — the OUTPUT-only `required_attrs` — deliberately
  NOT `soundcheck()`, whose `check()` MUTATES the card/rate choice: drawing a
  button must never reconfigure the audio device behind the user.
- `_playback()` passes the analang to `ensure()`. `ensure()` applies
  `analang_obj` only when it CONSTRUCTS, so whoever calls first decides; a sort
  page arriving first would otherwise leave ASR seeded with `sister_languages=
  ['en']` for the rest of the session.
- FIX the same shape in `frontend/transcriber.py` (found auditing the above).
  Two bugs, both silent: it built a fresh `AudioInterface()` for EVERY
  Transcriber — a second handle racing any stream an open Sound task already had
  (`AUDIT_FINDINGS.md:354`) — and its no-settings fallback,
  `SoundSettings(self.pyaudio)`, passed a PyAudio where the constructor wants
  `program`. That never raised, because `program` is only dereferenced in
  `load_from_file`/`store_to_file`; it quietly produced a THIRD handle and a
  second, never-persisted settings object divergent from `program.soundsettings`.
  The Transcriber now takes the handle off the settings object the caller passes,
  and `beeps=None` (hidden play button) is the no-audio answer.
- `tasks/transcribe_glyph.py` fed that fallback: it read
  `program.settings.soundsettings` raw and passed `None` whenever no Sound task
  had run this session. It now prefers the task's own, else `ensure()`.

# Version 1.13.3

The reload-prompt fixes below are the ones to deploy if a machine is still being
asked to take "team changes" it can't explain: 1.13.1 made the prompt SAY that it
couldn't tell, and this version stops raising it at all when the reason we can't
tell is that the probe failed, the session never had a base, or the work is ours.

- FIX (a failed `changes_since` probe could silence a REAL foreign change forever —
  caught by `test_poll_changed_on_foreign_lift_write`, 2026-07-31). The
  probe-failure deferral added earlier returned `'none'` on every tick the probe
  errored, and a daemon too old to accept `since_sha` — the original reason that
  `except` exists — errors on EVERY tick. So the user would never learn their LIFT
  had changed under them. `poll_remote_change` reaches that line only because
  `_lift_changed_on_disk()` said the file changed, which is independent local
  evidence that doesn't depend on the probe at all. Now: defer ONE tick per head
  (the starting/busy-daemon case, ~10 s), then prompt unattributed — 1.13.1 already
  made that prompt admit it couldn't tell what changed. Silently swallowing a real
  change is worse than a prompt that can't name the author. The test's fake
  `project_status` also took bare `lc`, rejecting the `since_sha` the real client
  accepts, which is what made the probe raise in the first place; fixed, and a
  second test now pins the defer-once-then-prompt behaviour.
- FIX (the log said "our own work, not the team’s" — and the prompt showed anyway;
  Kent 2026-07-30). Both halves of that report were true, about different ticks.
  The ours-only suppression added in 1.13.2 sits in `poll_remote_change` BELOW the
  `if self.stale:` early return, so it only ever ran while we were not yet latched;
  once anything set `stale`, every later tick reported 'changed' from that early
  return without asking who wrote the commits. The content self-heal beside it
  can't cover the case either — when OUR OWN save is what moved HEAD, the LIFT blob
  differs by construction, so `head_blob != base_lift_blob` and the latch stood
  forever. The content-blind latcher is `maybe_sync`: `result.has(PULLED)` means the
  daemon pulled *something*, not that it pulled the *team's* something, so our own
  commits arriving back over LAN/WAN latch it identically. The stale branch now
  asks the same strict ours-only question (once per head, marked probed only after
  the call succeeds, so a transient probe failure doesn't sentence the session to
  the prompt) and un-latches when every human commit since our base is ours. A
  `MERGED_WITH_LOCAL` latch deliberately survives it: the team commits our save was
  merged with are inside base..HEAD, so that range is not ours-only.
- NA AUDIT (the NA audit), and the three defects it found. The audit's
  product is that "groups" was doing three jobs with a different NA rule in each,
  which is why two implementations could both look right and disagree:
  **A membership/tracking** (NA always kept, every check), **B verify offer** (NA
  only where the check contains `=`), **C group listing** (NA never listed, any
  check — but still writable by name). C had no gate anywhere, and it is stricter
  than B: on a `V1=V2` check NA is a legitimate thing to VERIFY and never a
  legitimate thing to appear in a list of groups. NA is written by the user clicking
  skip (`sortselected`: `'skip'` → `category='NA'`) and by presort — so "never
  offered" was never "never a destination".
  - `StatusDict.groups_visible(g=None, **kwargs)`: whichever list the caller asked
    for (wsorted/toverify/torecord/tojoin; membership by default), minus NA. Its
    SETTER re-adds NA when membership already has it, so a read-modify-write through
    the display accessor can't silently delete the skip pile from disk — the
    show-vs-track boundary Kent asked for, enforced rather than documented.
  - `nextgroup_visible()` split out from `nextgroup()` (shared `_advance_group`), so
    the two usages are distinguishable at the call site. All three existing callers
    want `_visible`: the glyph page's "next group to name", and `_getgroup`'s two
    auto-pick paths — which had a latent inconsistency, deciding "only one group, skip
    the chooser" from an NA-free list and then advancing through a list that could
    land on NA. Verification never advances through `nextgroup`; it picks from
    `groups(toverify=True)`, where NA's rule-B gate already lives.
  - FIX: NA was reaching the glyph page as a comparison target
    (`tasks.py:1368 updategroups` read raw membership into `self.othergroups`).
  - FIX: recording moved from rule B to rule C. Recording is per check per group —
    `examplespergrouptorecord` senses out of each group — so a group is offered
    because it is a sound class worth hearing. Under an `=` check NA means "the test
    does not apply", which is verifiable but not recordable.
  - Left deliberately: `sorting_engine.py:1669-1680` still deletes NA from disk
    membership when NA has no examples in the slice. That is correct — a group exists
    only while it has members — and is a different thing from the 2026-07-30 cull
    bug, which dropped NA's *verification* while its members remained.
- FIX (glyph transcribe page died with `Settings has no group_comparison`).
  `transcribe_glyph.setgroup_comparison` built its "Groups: … ?" log message from
  `self.program.settings.group_comparison` — unguarded, on the line immediately
  BEFORE the `hasattr` check for that same attribute. Settings only carries it once
  a comparison has been picked, so closing the glyph picker without picking one
  (the `else` branch returns from `wait_window` with nothing set) raised
  AttributeError *while formatting a log message* and took the page with it. Same
  code in `tasks.py:1464` and an unguarded read in `settings_ui.py:327`; all three
  now use `getattr(…, None)`. A log line must never be able to raise.
- FIX (alphabet chart crashed on redraw after a PDF export:
  `unsupported operand type(s) for //: 'int' and 'str'` at
  `frontend/alphabet_chart.py`). `alphabet_chart_pdf.create_chart` returns either
  the column count it actually used, or the string `"using_helvetica"`, or `None` —
  and the call site assigned that return value straight into `self.ncolumns`. So on
  any machine lacking both Charis and Andika, exporting a PDF turned the column
  count into a string and the next chart redraw died on `n//self.ncolumns`; it was
  also persisted to `alphabet_ncolumns`, so the chart kept crashing after restart.
  The return value now goes to a local, only a positive int is adopted, and
  `AlphabetChartData._sane_columns` scrubs what's already stored (both the settings
  and the kwargs branch — the settings branch, which is the one the app takes, had
  no sanity check at all).

- FIX (Advanced ▸ Fill CAWL Images did nothing — `unexpected 'do_wait'`). The menu
  handler called `db.fill_db_images(do_wait=True)`, but `Lift.fill_db_images(self)`
  takes no arguments, so the call raised TypeError before touching a single image.
  Kwarg dropped; the wait dialog was always the caller's (opened one line above,
  closed by `drive_work` on StopIteration). Worth noting this is the command
  suggested on 2026-07-29 as the remedy for letters with no picture — it could not
  have worked.
- CHANGE (alphabet chart picks an example that WORKS instead of picking then
  clearing). `propose_chart_example` returned the head of the ranked candidate list
  with only a `file.exists()` test, and `init_chart_data` then blanked the letter if
  that image failed to load — a 0-byte or truncated file passes `exists()` and dies
  at load, so a letter went blank with usable candidates still in its list.
  `propose_chart_examples` now returns the ranked LIST per glyph, and
  `init_chart_data` takes the first candidate whose image actually loads and scales
  (the load IS the eligibility test; it can only live in the caller, which holds the
  UI). Ranking unchanged — this changes the winner only when a better candidate is
  unusable.
  - A SAVED pick whose image won't load now KEEPS its id instead of being deleted:
    it's the user's choice, and silent deletion was what the 2026-07-29 diagnostic
    caught. The letter shows the chosen WORD without a picture, and the log says
    which image failed. Two follow-ons that fell out of that, both fixed here: the
    blank-letter diagnostic now keys on the missing OBJECT rather than a missing id
    (or it would have skipped exactly this case), and
    `OrderAlphabetUI.get_kwargs`'s "id but no object" branch — previously
    unreachable, since the two were always cleared together — no longer falls off
    the end returning None into a caller that unpacks it with `.items()`.
- FIX (NA presented as a group on the verify page). Making NA membership
  unconditional (1.13.2) fixed its verification surviving a rebuild, but the `=`
  gate was applied only where a group is CHOSEN (`StatusDict.groups` to-verify).
  `verify()` takes its group from `status.group()`, which anything may have set, so
  the invariant is now enforced at the site that PRESENTS one: NA is never shown
  for a check without `=` — it is the skip pile there, tracked and never presented.
  Logged with the check name when it fires, since the path that selected NA is not
  yet identified (the to-verify gate should have prevented it) — that's the first
  thing for the 2026-07-31 NA audit.
- FIX (reboot, then a "team changes available" prompt with no information —
  field 2026-07-30). Two causes, both about not knowing rather than about change:
  - **No base to compare against.** `attach()` takes the session base from
    `project_status` and falls back to `''` when that call fails — which is what a
    just-rebooted machine does while its daemon is still starting. Every later poll
    then read `head != ''` as movement, and the `since_sha` probe can't walk from an
    empty base, so the prompt had nothing to say. "HEAD moved relative to your
    base" is meaningless without a base: the poll now adopts that head as the base
    (our in-memory tree came from the file on disk, which is what the head
    describes) and says so in the log.
  - **A probe that ERRORED is not a daemon saying "can't tell".** When the enriched
    `changes_since` call raises — same starting/busy daemon — the poll no longer
    latches. It leaves the base alone and retries on the next tick ~10 s later, by
    which time the daemon is usually answering. A real peer change is still there
    next tick; only the blind prompt is gone. A daemon that answers `known: False`
    still prompts, and still says "(couldn't tell what changed)".

# Version 1.13.2
- CHANGE (the save-cost line now times `os.replace` too):
  `save cost: N MB | indent Xs + serialize Ys + submit Zs + replace Ws = Ts
  (thread) | outcome O`. The first field sample showed 5-6 s between that line and
  "Done writing to lift", so the measured section plainly wasn't the whole cost;
  the replace is the only azt work left in the write thread, so timing it separates
  disk time from the completion-poll latency on the main thread. `replace —` means
  the daemon consumed the staged file (no replace on that path).
- FIX (a verified `C1=C2` NA had to be re-verified with no word added to it). The
  NA rule was implemented in two places that disagreed about group MEMBERSHIP:
  `settings.categorizebygrouping` (per-slice rebuild) dropped NA from `groups`
  unless the check contained `=`, while `generate_status_by_annotations` (full
  status remake) took groups straight from the annotations, where NA is just
  another value. `StatusDict.cull` then reduces `done` to `done ∩ groups`, so NA's
  stored verification was culled away whenever a per-slice rebuild followed a
  remake — re-verification with nothing added, which is the one case where
  re-verifying is wrong.
  - NA is now tracked unconditionally: in `groups`, on disk, for every check
    (Kent: "it has to be in groups on disk, but excluded from MOST uses").
  - Whether NA is OFFERED moved to where that is decided:
    `StatusDict._na_is_a_result` (the check name contains `=`), consulted by the
    to-verify, to-record and theoretical-list branches of `StatusDict.groups`. An
    unknown/None check answers "not a result set", so the skip pile is never
    offered when we can't tell what we're looking at.
  - Behaviour for `=` checks is unchanged, and non-`=` checks see no NA anywhere
    they didn't before: to-record and the theoretical list got the same gate, so
    making membership unconditional doesn't newly offer the skip pile. Display
    sites already filtered it (`sort()`'s button list, `_getgroup`'s choosers, the
    distinction pairs, the glyph paths).
  - NOT changed, deliberately: adding a word to NA still re-opens the WHOLE group
    for verification. That full re-read is the occasion to remove anything added in
    error (Kent) — presenting only the uncoded words would lose it.
  - An audit of every other NA site is filed for 2026-07-31
    (`azt/the NA audit`): this fix was found by reading four files, and the
    rest were spot-checked, which isn't the same thing.

# Version 1.13.1

Bumped because 1.13.0 stopped discriminating: the version was raised this morning
and then everything below was added under the same label, so a field machine
reporting "1.13.0" could hold any subset of it. The boot line's update timestamp
was doing the work the version should do. Bump per batch from here.

- FIX (a "Team changes available" prompt with NO explanation at all — field
  2026-07-30, seen on 1.13.0). `collab_offer_reload` prepends "What changed: …"
  only `if summary`, so whenever `changes_summary()` returned '' the user got a
  bare demand to reload — the exact thing § 8b obl. 3a exists to prevent, three
  lines under a comment saying so. It now says "(couldn’t tell what changed)"
  instead of nothing (same literal as the unknown-base case, so it shares that
  translation) and logs `Reload prompt with NO attribution: changes_since=…` at
  warning. That names which of the two causes fired: an empty `changes_since`
  means the probe failed or the daemon predates it; `known` with `count 0` and
  `bot_count 0` means the daemon attributed nothing to the range.
- NEW (save-cost measurement — Phase 0 of the desktop save-cost item). One
  greppable line per save, `save cost: N MB | indent Xs + serialize Ys + submit Zs
  = Ts | outcome O`, so the four O(file) passes a one-line edit triggers can be
  told apart on the machine that actually struggles. It logs before the
  success-path early return, so the common case isn't the unmeasured one, and it
  can't break a save (the whole line is wrapped). Not gated on a debug flag: it's
  one line per save and the machine that needs measuring is a field machine.
  - Recorded in the item at the same time: Phase 2's premise was WRONG. It ranked
    dirty-flag skip as "the single biggest win" on the strength of "azt autosaves
    unchanged content routinely" — but `maybewrite` IS the autosave, fired per
    change, so the content genuinely differs every time and there is nothing to
    skip. The real cost is that a one-line edit rewrites a ~16 MB document, which
    makes Phase 3 (surgical per-entry submit) the main event.
- FIX (restart after update reported "too many processes" with no second copy
  running — Windows). `sysrestart` does `Popen` then `sys.exit()`, but a Tk app with
  worker threads doesn't exit promptly, so the successor's duplicate check runs
  while predecessors are still listed. `running_file` allowed for that by skipping
  its ANCESTORS — and that walk follows `ppid`, so ONE dead intermediate truncates
  it and a lingering grandparent counts as a duplicate. Restart-after-update is
  exactly the longer chain (old → restart → venv relaunch when requirements moved),
  which is why a plain restart looked fine. Third round on this gate; the
  2026-07-16 fix removed the blocking `run()` waiters, this is the residue.
  - `sysrestart` now hands the successor an explicit `AZT_PREDECESSOR_PIDS`
    (appending to whatever it inherited, last 8 kept), and `running_file` skips
    that whole set. Independent of the process tree, so no walk to truncate. NOT
    popped, unlike `AZT_BOOTSTRAP_PARENT_PID`: it has to survive into the next
    restart. This can't weaken the real gate — a user-launched copy is never in
    that list.
  - `ensure_venv` appends to the same list. Its `dict(os.environ, …)` already
    carried an inherited value through, but it added only the one-shot bootstrap
    pid, so its own was forgotten after one hop.
  - `--restart` no longer accumulates in argv (every hop was appending another).
  - The gate now prints evidence: each offender as `pid N (Ns old): cmdline`, plus
    our pid, the allowance and the skipped pids. Ages of seconds on pids missing
    from the skip list mean a hand-off gap; minutes on an unrelated pid means the
    gate is right. The old message printed cmdlines only, which are identical in
    both cases.
- FIX (my own regression from `NotifyUser`: a finished page left blank and
  fullscreen with only a Quit button, and the notice never appeared). Two separate
  mistakes in yesterday's conversion, both from replacing a modal with something
  that doesn't touch windows:
  - **The modal was load-bearing.** `ErrorNotice(parent=self, wait=True)` withdrew
    the task window and deiconified it again after OK — that is what put the board
    back. When `_advance_after_slice` has nothing to advance to (`fn` is None),
    nothing else closed the run window, so the user was left on the finished page.
    It now closes it explicitly, which runs `runwindowcleanup` and its
    `deiconify()` (`ui_shell.py:2488`) to restore the board; `fn()` already did
    this via ncheck/nprofile.
  - **The status window was invisible.** The app's pages are FULLSCREEN kiosk
    windows, so a plain toplevel is created BEHIND them — `ErrorNotice` sets
    `-topmost` for exactly that reason, and I had deliberately not. It now pulses:
    `lift()` + `-topmost` for 1.2 s, then releases, on creation and on every
    appended message. Still no grab and no wait, so it can't block; it just stops
    hiding behind the work.
- FIX (BUSY is an answer, not silence: a one-second lock no longer flips the
  session into legacy mode and calls the server unavailable). A project receiving
  LAN pushes takes `project_lock` briefly but often — a post-receive absorb every
  ~40 s, a second or two each — so an ordinary save landing in one of those windows
  got BUSY from a healthy daemon and was routed into the same branch as "server
  unavailable": permanent mode switch, alarming text, for a hold that was already
  over. Now `_submit_with_busy_retry` retries up to 3 times, 0.7 s apart (~2.1 s
  worst case), silent when it succeeds. `_busy_only` keeps BUSY strictly apart from
  SERVER_UNAVAILABLE/SERVER_ERROR, which are not retried — nobody is listening
  there.
  - If BUSY comes back but the staged file is already gone, it does NOT resubmit:
    the daemon consumed the bytes and then hit the lock, and the existing
    "staged is gone means it landed" branch is right.
  - A genuinely long hold falls through to the fallback with honest wording —
    "the server is busy with another job, so this save went straight to disk; your
    work is safe; it will enter project history on the next save that gets
    through" — and no longer sets `degraded`, because nothing is unavailable.
  - Confirmed while here (the item asked): legacy mode does not persist for the
    session. `degraded` is cleared on all three success branches, so the next save
    that gets through leaves it.
  - NOT fixed, and tracked in the item: the retry bounds azt's sleeping, not the
    RPC. `rpc.call` defaults to 300 s and `submit_file` exposes no timeout, so a
    minutes-long hold still blocks the UI for the length of the call. Fixing that
    needs either a timeout argument in the client (azt-collab lane) or the save
    moved off the UI thread (a real refactor — the fallback path ends in the
    caller's `os.replace`).
- FIX (`'SortV' object has no attribute 'pyaudio'` — three times in one evening,
  notably leaving the vowel-letters page for sort/join). `playbutton` passed
  `self.task.pyaudio` to `SoundFilePlayer`, but `pyaudio` is set by the SOUND task
  mixin alone (`tasks/sound.py:28`). SortC/SortV don't need audio in themselves —
  but the TranscribeC/V letters page reached after macrosorting DOES want to play,
  and its frames are built with the SORT task as their task, so the lookup fell
  through `TaskBase.__getattr__` and raised. Audio is a program-level resource
  already: `Sound.confirm_pyaudio` (`backend/core/sound.py:434-439`) reuses
  `program.pyaudio` and builds one only when absent. New
  `_audio_interface()` follows the same three steps — task's own, else the program
  singleton, else build it — so that page plays instead of degrading. Both probes
  use `getattr(…, None)`, which safely swallows the AttributeError the delegation
  chain raises. A plain label remains the outcome only when the machine genuinely
  has no audio (import failed, or `program.nosound`), and that case is logged.
- FIX (same path, one step later: `self.player` when there was no player).
  `makebuttons` set `_playable=True` unconditionally after calling `playbutton()`,
  so a fallback-to-label still claimed to be playable and `again()` then reached
  for `self.player`. `playbutton` now returns True only when a player was really
  made, and `_playable` keys on that. This was already reachable via the
  no-sound-stack fallback.
- FIX (app left running with NO window at all, on a new repo). `getrunwindow()`
  creates the run window WITHDRAWN and withdraws the task window as well, but
  reveals nothing unless it shows a wait — and that is gated on
  `any(i.mature …)`, so a new repo logs "Found new repo; not showing wait" and
  every window stays hidden. The user is then left with only the console, and
  closing it kills Python (field 2026-07-29: "closing that window left them with
  nothing at all, so we had to restart"). `_get_safe_window` — whose whole job is
  to hand back a window to drive work in — now deiconifies it when it isn't
  viewable. Narrow on purpose: the flows that build behind a withdrawn window and
  deiconify when ready (presenttosort, the macrosort verify build, join) are
  untouched.
  - NOT the cause, though both were on screen: `'SortV' object has no attribute
    'runwindow'` is `_get_safe_window` logging its own caught AttributeError
    before falling back, and the `NotifyUser:` line is the status window's log
    echo. The route that got there — Update Forms teleporting into a sort — is the
    one removed earlier the same day.
- FIX (asked to take a "team update" whose only change was written by this same
  computer). `poll_remote_change` already suppressed three ways — LIFT unchanged
  on disk, bot-merge-only ranges, and a content-identity self-heal for an existing
  latch — but a commit authored by OUR OWN contributor is a human commit like any
  other, so our own save, committed by the daemon after our base was set, latched
  as a team change. The § 8b obl. 3a summary then politely named us as the author,
  which is the diagnosis rather than a coincidence. New fourth branch: when every
  author between base and HEAD is our own contributor, adopt HEAD and return
  `'benign'` — our in-memory tree IS that work.
  - Deliberately strict, since a false positive silently swallows real incoming
    work: requires `known`, NOT `capped` (a capped walk can hide a peer past the
    cap), a non-empty author list, and a set contributor name matching every
    author (casefolded, stripped).
  - Known limit, logged when it bites: two machines sharing ONE contributor name
    are indistinguishable here. Device names differ in practice; a shared name is
    project-identity work, not something to guess at here.
- CHANGE (manual Update Forms updates what it can and STOPS, instead of kicking
  the user into sorting). Advanced ▸ Update Forms aborted on the first blocker and
  teleported: a group needing a sort sent the user into that sort
  (`sort_on_group_by_item` "ends on runcheck"), and an unnamed letter opened the
  naming page — so a menu item that asked for one thing took over the session, and
  no form got updated at all. Those blockers are now REPORTED and the update runs
  on everything ready, ending on a refreshed board. Safe word by word, which is
  what makes reporting-instead-of-obeying legitimate:
  `updateformtoannotations.do_not_do_these` skips any annotation value that
  `isdigit()`, so a word still in an unnamed/placeholder group is left alone, and
  `build_form_from_verified` only rebuilds fully-verified words.
  - The two C/V-status checks still stop: an unnamed glyph that is neither
    consonant nor vowel (or both) is broken data the annotation pass would be
    working from.
  - The first-blocker scan stops at the first group rather than listing them all:
    `item_needs_sorting` calls `updatesortingstatus`, so walking every item would
    churn slice state — and move the user's position — just to build a message.
  - The AUTOMATIC path (maybesort's tail) still names letters and sorts as needed:
    there the update is one step of a sequence, not a standalone request.

# Version 1.13.0

Minor, not a patch: new affordances (per-item context menus, `NotifyUser`, the
class escape on the verify page) alongside the fixes.

VERIFIED LIVE 2026-07-29 (Kent): the four sort/verify context menus; the CVVCV
syllable-range fix; the C2V class escape on the profile verify page; the Trust
primitives work ("seems good" — the ~10-of-17 C#=C slices still want a look).
NOT yet field-verified, and first suspects if something looks off: the pixel-based
font sizes + `setscale` mm handling (Windows), `NotifyUser`'s status window, the
Update Forms completion, the chooser-button wrap width, and the alphabet-chart
blank-letter diagnostic.
- FIX (Update Forms bricked after finishing — it was racing its own teardown).
  Reported as "no `on_done` on the final drive_work", which was true but not the
  whole of it. In `maybesort`'s glyph tail the form update is *scheduled*, and the
  advance that follows ran IMMEDIATELY: it announced "Done!", refreshed the board
  and called `fn()` — which `_safe_quit_runwindow()`s — while that same window was
  still driving `updateformsallchecks()`. So the update raced the teardown of the
  window driving it, and whatever survived ended on a finished page with nothing
  following. Both call sites now complete properly:
  - the tail (lines that computed the next check/profile, the "Done!" message, the
    board refresh and `fn()`) became `Sort._advance_after_slice`, and the glyph
    flow passes it as the form update's `on_done` instead of running it in
    parallel — then returns, so it can't advance twice;
  - `manual_form_update` (Advanced ▸ Update Forms) gained a `forms_done` that
    reports completion, closes the work window and leaves the user on a refreshed
    board — where they were when they chose the menu item. It deliberately does
    NOT advance to the next check/profile: there the update is one step of a flow,
    here the user asked for this one thing.
  - the `log.info("Done updating forms")` that ran at SCHEDULE time (claiming
    completion before a single form was touched) now says what it means, and the
    real completion is logged from `forms_done`.
  Worth knowing for the earlier "does it happen automatically?" question: it
  already did — `maybesort`'s tail runs the same chain once every glyph is named
  and verified. The brick was the whole bug, in both paths.
- NEW ("This word doesn’t belong in this C2V profile at all…" on the syllable
  PROFILE verify page). The SORT page has offered the class escape — the four
  one-axis moves (flip word-initial, flip word-final, Shorter, Longer, each
  naming its destination class in prose) — but the verify page that follows it
  could not say the same thing, though that is exactly where a misfiled word gets
  noticed. Right-click a word there now offers it.
  - The window, the moves and the data write moved OUT of
    `SortButtonFrame.syllable_escape_window` into `sort_ui.ask_class_escape` +
    `Sort.escape_profile_class`, so the two pages share one implementation
    instead of drifting (which is how they came to differ in the first place).
    Each page still supplies the two page-specific parts: WHICH word, and what
    advancing means — the sort page destroys its sort item and sets
    `_notprofile_advance`; the verify page drops the row and its
    `currentsortitems` entry, and does NOT set that flag (nothing is mid-sort).
  - The blanket `cvt != 'S'` exclusion on verify-page context menus is gone,
    replaced by a per-check rule: the PROFILE check gets the class escape; the
    PREP checks (#C/C#/syls) get nothing and need nothing — #C/C# are closed
    binaries whose only wrong answer is the flip a left click already performs,
    and `syls` has its own longer/shorter chooser (Kent 2026-07-29).
- NEW (`NotifyUser`: one status window, appended, instead of a Toplevel per
  message). `ErrorNotice` is unchanged and still used wherever a notice SHOULD
  block — boot warnings, decisions, hard failures. Everything merely worth saying
  now goes to `frontend.status_window`, reached through the existing backend seam
  (`utilities.error_handler.notify_user`, wired at startup beside
  `notify_error`, with the same worker-thread marshaling). It accepts and ignores
  ErrorNotice's `wait`/`parent`, so a site converts by changing only the name.
  The window is created once per session, lazily; never touches its parent, never
  sets `-topmost`, never grabs, never waits; is parented to the app ROOT so a
  closing task can't take the session's messages with it; and messages grid at
  DESCENDING rows so the newest is at the top with no re-layout and no fight with
  the scroll position. If the user CLOSES it, the next message draws it again.
  First offenders converted (Kent's list):
  - "Done!" ×2 — syllable prep complete, and the end-of-profile/check "all groups
    verified and distinct" that fires constantly and sat between the user and the
    next piece of work (the very next line advances them to it);
  - "Not Done!" (`notdonewarning`) — a blocking modal raised on a run window
    that is usually ALREADY DESTROYED, which is why it carries
    `cancel_drive_work` and a `_safe()` wrapper around every Tk call. Saying
    "you didn't finish" never needed to seize the UI;
  - Update Forms ×5 — every "why this isn't running / what it's doing instead"
    stop in `manual_form_update`, each of them in a flow the user re-triggers.
- FIX (oversized/early-wrapping text, worst on Windows: fonts were sized in
  POINTS while every layout number is PIXELS). `Theme.setfonts` built each font
  with a positive Tk `size`, which Tk reads as **points** and converts via
  `tk scaling` — the display's pixels-per-point: ~1.33 at 96 dpi on Linux, but
  1.67 / 2.0 on a Windows machine at 125% / 150% display scaling. So identical
  code rendered text up to 50% larger there, while `wraplength`, image pixels,
  `ipadx/ipady` and widths — all raw pixels — got no such multiplier. Text
  outgrew the space computed for it: labels wrapping after a few letters inside
  buttons stretched to their full share of the window. Sizes are now NEGATIVE,
  which Tk reads as pixels on every platform, so `theme.scale` is the one size
  knob (it already grows with resolution). The 4/3 factor preserves today's
  Linux appearance — 18pt at 96 dpi is 24px.
- FIX (one bad screen-millimetre reading could rescale the whole UI). `setscale`
  compared the machine to a 1920×1080 / 508×286mm reference across four ratios —
  two pixel, two millimetre — and kept whichever deviated MOST from 1, so a
  single outlier dominated. Windows is where that bites: it derives screen mm
  from `GetDeviceCaps`, often synthesised from an assumed 96 dpi and sometimes
  physical, so the mm and pixel ratios can disagree wildly on one machine — and
  `scale` multiplies fonts AND images. The mm are now ADVISORY: they're used only
  if the DPI they imply is plausible (60-500), else the scale comes from pixels
  alone, logged as `mm trusted: False`. The result is clamped to 0.5-3.0 (logged
  as an error if it clamps), since nothing wants a quarter-size or triple-size UI.
- NEW (a missing Charis SIL says so at boot). Tk substitutes a missing family
  SILENTLY and the substitute's metrics differ, so text wraps and buttons size
  unlike every other machine — which reads as a layout bug, not a missing font.
  `setfonts` now checks what actually resolved (`Font.actual('family')`) and
  records it; `App.warn_font_problems` raises a blocking notice at boot naming
  the wanted family and the substitute, alongside the existing degraded-sound and
  failed-setup warnings.
- FIX (vowel-final words parked in C#=C, and whole prep slices stuck unverified).
  Reported: after Trust, ~10 of 17 slices of C#=C words stayed unverified, holding
  words that end in plain vowels. One population, two symptoms:
  - `params.seed_sense_primitives` — the seeding rule shared by the load pass and
    the presort — set `#C=C` AND `C#=C` for any word with no readable CV profile
    ("un-analyzable … default both to consonant to bucket the word"). The last
    letter was never consulted, so vowel-final words were bucketed as C-final for
    no reason a user could see — and #C/C# are closed binaries with NO sort page,
    so nothing ever offered them for correction.
  - every Trust path required a profile (`affirm_machine_profiles` skips
    `Invalid`; `needs_primitive_backfill` returned False without one), so those
    words could never get a primitive verification code. And since a prep slice
    counts as confirmed only when EVERY member is
    (`SyllableSliceDict._slice_confirmed`), one such word left its whole slice of
    ~50 unverified — hence 10 of 17.
  Now: new `params.orthographic_edges(sense)` reads #C/C# off the FORM, segmenting
  it with the same per-class polygraph patterns `profileofform` uses
  (`rxdict.segmentsofform`) and taking the outermost SEGMENTAL classes — so an
  out-of-alphabet letter mid-word no longer costs the edges, and a tone-marked or
  lengthened final vowel is still a vowel (the tone/length/nasalization classes and
  unmatched '?' characters are skipped). The seeder uses it instead of the blanket
  C, falling back to C/C only when nothing in the spelling classifies at all (new
  `'edges'` tally, logged separately from `'defaulted'` at both call sites).
  Trust covers the same population: `trust_primitives_from_orthography` verifies
  the two edges for profile-less words (`syls` deliberately left open — that IS
  what a missing profile deprives us of), reached from
  `backfill_primitives_for_trusted`, whose gate no longer excludes them. Since the
  back-fill writes the annotation as well as the code, one Trust press also
  RE-BUCKETS words the old default mis-stamped — the only path that reaches
  existing data, as the seeder never revisits a word that already has `#C`.
  A verified primitive is still never overwritten: a user's sort outranks any
  derivation.
- Consequence for "a profile is *data*, so the machine's 'Invalid' must be
  overridable" (Kent): with edges present, such a word now enters the syls sort,
  gains a full profile class once counted, and its class's "Other {cls} profile" →
  by-hand entry page is the override. Previously it had no class, so no page
  offered it a profile at all.
- NEW (the chart says WHY a letter is blank). Opening the alphabet chart on a
  half-filled chart gave no way to tell whether the letter had no verified words,
  no picture, or a picture that failed — it took a code read to answer. One log
  line per EMPTY glyph now names the gate it failed, via
  `Alphabet.chart_example_gap_reason`: no glyph members / members but no verified
  words / verified words but none pictured on this machine (pointing at Advanced ▸
  Fill CAWL Images) / pictured words available but the ranking bailed. Only the
  empty glyphs are examined, once per open.
  - Separately surfaced by the same line: `init_chart_data` re-loads each chosen
    example's image and, when it can't load or scale, clears `exids`/`exobjs` for
    that glyph — which silently discards a SAVED user choice, not just a proposal.
    A 0-byte file gets through the proposal's `file.exists()` and dies here (cf.
    the zero-byte CAWL image item), so a letter reads blank while its words are
    still selectable. Now logged as "the example for this letter was CLEARED, even
    if you had chosen it".
- FIX ("Which profile is correct?" showed neither profile, and neither option
  could be clicked). The syllable join-direction chooser
  (`choose_join_direction`) built each option as
  `SortGroupButtonFrame(..., label=True, on_select=…)` — but `makebuttons` lets
  `label` win and builds a **Label**, and `on_select` is wired only by
  `selectbutton`. So both options were click-dead while still looking like
  buttons, and the page could only be left by Back. `label=True` is gone from
  that call site, and `makebuttons` now treats an explicit `on_select` as
  outranking `label`/`playable`, so this can't silently recur: passing a click
  handler means "this is an option to click".
- FIX (same page: nothing said which profile each option WAS). Each cell carried
  an example word and a member count, so the user was asked to choose between two
  unlabelled buttons. The group is the profile on this page (both sides are real
  CV profiles), so it is now the heading of its option, above the example word.
- FIX (a by-hand profile was rejected for a syllable count it legitimately has).
  Typing `CVVCV` on the "Set a C3V profile by hand" page was refused with
  "‘CVVCV’ isn’t C-initial, V-final, 3 syllable(s)" — though it is C-initial,
  V-final, and readable as 3 syllables. A syllable is one or MORE vowels, so a
  vowel run can be read as one syllable or several and a profile's count is a
  RANGE: `CVVCV` is 2 **or** 3. That rule already existed as `profile_satisfies`
  ("`syls` lies in the profile's ambiguity range [vowel-sequences ..
  individual-vowels]") and `constrain_profile` uses it; only
  `profile_fits_class` — the entry-page validator — diverged, testing
  `syllable_count(profile)==n`, i.e. the low end alone. It now delegates to
  `profile_satisfies`, which also makes it modifier-aware (`Vː` is one vowel
  segment) where `word_initial`/`word_final` read bare first/last characters.
  Which class a profile SEEDS to by default is unchanged and still single-valued
  (the low end).
- FIX (that page's rejection message asserted things it hadn't checked). It named
  all three dimensions whenever any one failed, and asserted a single syllable
  count. It now names only what actually failed and reports what the entry reads
  as — e.g. "‘CVVCV’ doesn’t fit C4V: it is 2–3 syllables, not 4" — via two new
  helpers, `profile_syllable_range` and `profile_edges`.
- CHANGE (Trust now trusts the primitives too, so "maybe correct later" costs one
  word, not the database). "Trust machine analysis" wrote only the profile DATA
  and its sort annotation; `#C`/`C#`/`syls` were left untouched. Since
  `profile_class_of_sense` returns None until all three annotations exist, a
  trusted word had NO macrogroup — so 'Not CVCV' on two words dropped them out of
  every class and they had to be re-derived from zero, defeating the "maybe
  correct later" the button promises. Now `_set_trusted_profile` also records the
  primitives the trusted profile implies (`trust_primitives_from_profile`):
  `word_initial`/`word_final`/`syllable_count` of the profile, written as both the
  annotations (what puts the word in a class) and the primitive verification codes
  (what makes the class confirmed). 'Not CVCV' then removes only the profile, and
  the word can be re-sorted inside e.g. C-initial/2-syllable/V-final; if the class
  itself is wrong, the verify page's one-axis moves bump it up a level.
  - A VERIFIED primitive is never overwritten — a real sort outranks the machine,
    and affirm already constrains the profile to those dimensions, so the derived
    values agree anyway. A verified primitive missing its annotation (legacy) gets
    the annotation written from the verified value.
  - Pressing Trust also back-fills words that ALREADY had a profile but no
    confirmed primitives (`backfill_primitives_for_trusted`), which neither
    existing pass reaches — `affirm_machine_profiles` skips words that have a
    profile, and `reconcile_profiles_to_primitives` only rewrites profiles that
    violate their primitives. The Trust decision is the right home for it (Kent):
    it is a decision about the machine analysis, and it must not run at open or
    from the syllable task, where it would disturb the presort. Nothing new
    triggers the offer — if it never appears, the pass never runs, which costs
    nothing: primitives only matter when a word is sent back.
  - `unverify_profile` harvests the class from the profile it is about to clear,
    so a word sent back gets its primitives at that moment even if no Trust press
    ever covered it. This is what makes the un-triggered case harmless.
  - ONE write per Trust press, not one per pass. A write is the entire LIFT file
    (a whole-file submit under collab), so it costs the same for 15 changed words
    as for 1500 — and the three passes were each calling
    `maybewrite(definitely=True)` independently, paying that up to three times.
    They now take `write=False` (the same bargain as the existing `rebuild=False`)
    and the Trust branch writes once, before its single `rebuild_slices()`, only
    if some pass changed something. Defaults are unchanged, so any other caller
    still writes for itself.
  - The Trust dialog's word list now shows the primitives Trust WILL record
    (derived from the profile it would assign) instead of the raw annotations,
    which were mostly '?' at that point under a docstring calling them "confirmed
    primitives".
  - NOTE for live verify: because the primitive verification codes are now
    written, a trusted lexicon will read as syllable-PREP-verified for those
    words. That follows from what Trust means, but it is the behavioural change to
    watch.
- NEW (right-click escape hatches on the pages that had none). Three context
  menus, all reaching actions that already existed but were hard to get at:
  - VERIFY page, on each word: "Not {profile}" — the same escape hatch the sort
    page has had as a button since 1.4.2. Left-clicking a word here means "this
    one is different", which un-SORTS it and sends it straight back to be sorted
    into the same wrong profile; the word actually being in the wrong CV profile
    had no expression on this page. Calls `unverify_profile` with the new
    `advance=False` (nothing is mid-sort here, and a leaked
    `_notprofile_advance` would swallow the next sort's first selection), then
    drops the word from the page like the syllable-misfit path does. Gated as the
    sort-page button is: a profile to leave, and not cvt 'S' (syllable sorting
    has its own misfit machinery).
  - DISTINGUISH page ("Review Sort/Letter Groups"), on each of the two groups:
    "Reverify this group" — "same or different?" can't be answered when one of
    the groups is itself wrong. On the letter version of the page the menu
    reverifies the LETTER (`reverify_glyph`).
  - MACROSORT page, on the group being given a letter: same "Reverify this
    group", for when the right move is to fix the group before lettering it.
  - MACROSORT VERIFY page ("these all should use the same letter"), on each sort
    group in the list: same "Reverify this group". Left click there means "this
    one doesn't belong to this letter" and removes it from the letter; the group
    itself needing another verification pass had no expression on the page.
  Previously all of this was Advanced → Reverify current group / Reverify Glyph,
  which act on whatever is *current*. New `reverify_group(group, check, ps,
  profile)` names its target instead — ps/profile matter because macrosort spans
  slices, so unverifying "the current node" could hit an unrelated group of the
  same name. Opt-in per call site (`reverifiable=True`), so the sort page's group
  buttons deliberately don't get it: there a group is the answer, not the
  subject.
- Dismissal (Kent 2026-07-28: "these can't just stick around"): the menu keeps
  the grab `tk_popup` gives it, so ANY click — on it or off it — puts it away.
  (The first cut released that grab immediately, copying `ui.ContextMenu`'s
  "don't do Tk redundant grab", which left the menu posted until an item was
  picked.) Two backstops: a `<Button>` binding per toplevel (once, not per word)
  in case the grab is displaced — XWayland does that here — guarded on the event
  serial so the posting right-click doesn't cancel itself; and a `<Destroy>`
  binding on the subject widget, since the menu hangs off the root (that's what
  lets it post over the page) and would otherwise outlive the word it acts on.
- FIX (taskchooser task buttons: labels wrapped after 3-4 letters inside an
  over-padded button). Two causes in `_populate_chooser_tab`:
  - the wrap width came from `tk_root.winfo_width()`, which is **1 until the root
    is mapped** — and the chooser tabs are populated before that. `int(1 * scale *
    .8 / bpr)` is 0-1px, so Tk broke every label at every word. Now it uses the
    window's real width when it has one and `winfo_screenwidth()` otherwise, as
    the rest of the file already does (l.83, 138, 2782, 3616). The bogus
    `* theme.scale` is gone too: `winfo_*` are already pixels, and scaling a pixel
    width by the FONT scale wraps later than the column is wide.
  No `ipadx` was ever set on these: grid `ipadx` defaults to 0, and the theme-pads
  path in `UI.post_tk_init` is inert because the Theme is never built with pads.
  `sticky='nesw'` (equal-width buttons filling each column) is unchanged — tried
  content-sizing them and it looked worse, so the wrap width was the whole fix.
- FIX (`reverify_glyph` raised on its normal path). `glyph` was bound only inside
  the branch that ASKS for a letter, so Advanced → Reverify Glyph with a verified
  current letter — the ordinary case — hit UnboundLocalError. It now takes an
  optional `glyph`, defaults to the current one, and makes its target current
  (`alphabet.glyph(glyph)`) so a right-click on one letter can't send the user to
  a different one.

# Version 1.12.4
- FIX (1.12.2's NA-glyph repair could itself queue an NA group for macrosort).
  The repair released every member of an obsolete `NA` glyph with
  `remove_item_from_glyph`, which marks the item to-macrosort. But
  `renew_items_tomacrosort` clears `_itemstomacrosort` BEFORE calling
  `refresh_items` (where the repair runs) and its rebuild loop only ADDS, so
  that mark survived the rebuild — meaning a member whose group is NA (e.g.
  `C1=C2=NA` from an `=` check) would have been offered a letter on that one
  pass. `mark_item_glyph` would have refused it, but it should never be shown.
  Such members are now un-glyphed with `rm_glyph_member` and NOT queued; only
  real groups (a pre-1.12.2 macrosort skip) are released back to macrosort.

# Version 1.12.3
- CHANGE ('Skip this item' is a SORT affordance; stashed for macrosort). The
  button was created unconditionally in `getanotherskip`, apparently by
  accident: its neighbours are macrosort-aware (the new-group label becomes
  "Other Letter", "Not {profile}" is gated on `not self.macrosort`) and even the
  skip LABEL has a macrosort branch — the `≠` hint is added only for `=` checks
  in sort — so macrosort was considered for the wording but never for whether
  the button belonged. It is now created only when `not self.macrosort`. In sort
  it is unchanged, `≠` hint included.
  Stashed rather than removed, per Kent: the code stays in place behind a
  one-line `if`, so restoring it is deleting that line. The defensive macrosort
  branch in `sortselected` stays too, in case anything else ever sets
  `vardict['skip']`. Revisit 2026-08-16 —
  `azt/the macrosort skip-affordance item` records the question: in sort, skip
  is a durable judgement about a WORD (→ NA, returning only via `tryNAgain`),
  whereas a macrosort item is a verified sort GROUP that must land in SOME
  letter or the alphabet is incomplete, so there is no equivalent judgement to
  store.

# Version 1.12.2
- FIX (root cause: NA is sort-only, so no NA glyph is ever created). 1.12.1
  filtered NA out of the macrosort distinction display; per Kent that treated a
  symptom — NA belongs to the SORT phase and does not exist in the macrosort
  space at all. Two sources removed:
  - A **skip during macrosort** mapped to `category='NA'` and called
    `mark_item_glyph(item,'NA')`, minting an NA glyph (`sortselected`). A skip
    there now means "not this one now": the item is left to-macrosort so it
    comes back, and no glyph is marked.
  - `mark_item_glyph` asserted the OPPOSITE invariant ("Never mark NA sort
    groups other than in NA glyph!") and only warned, so it proceeded to build
    that glyph anyway. It now refuses both directions — `glyph == 'NA'`, and
    macrosorting an item whose group is NA — and logs why.
- FIX (repairs existing data). `cull_glyph_members` now releases anything parked
  in an `NA` glyph back to macrosort and drops the key. Without this, a real
  group left in that glyph by a pre-1.12.2 skip looked macrosorted forever and
  would never be offered a letter. Members whose *group* is NA were already
  dropped by the `items_existing` pass.
- The 1.12.1 display filters stay as defence in depth, and `glyphstoverify`
  keeps its filter so no stored NA can be offered as a letter to verify.

# Version 1.12.1
- FIX (NA is never offered as a letter in macrosort). A `C2=NA` appeared in the
  macrosort distinction section (Kent, field). `group_pairs_to_distinguish` was
  the one surface that didn't filter it: the macrosort branch passed
  `alphabet.glyphs()` through unfiltered, while its own non-macrosort branch
  and every sibling path (`items_existing`, `items_present`,
  `pending_distinctions`) already dropped NA. An `NA` key can legitimately be
  in `glyph_members` — a 'skip' during macrosort turns `category='skip'` into
  `'NA'` and calls `mark_item_glyph(item,'NA')` — so the data is kept and only
  the presentation is filtered, per Kent: store it in the status file, never
  show it. `glyphstoverify` got the same treatment, so a skipped pile can't be
  offered for letter verification either. For checks without `=`, NA means only
  "the user skipped this word"; those words return solely when the user asks
  (`tryNAgain`), which removes the NA annotation as it goes. Checks WITH `=`
  are untouched — there NA is a real result group and belongs in the verify
  loop (1.8.3 layer 3).

# Version 1.12.0
- NEW (title bar shows the two sync channels separately: `WAN:✓ LAN:✓`).
  The ambient status was keyed on `at_risk` alone, so it printed "shared with
  team ✓" in exactly the state client-contract § 20 hard rule 1 forbids
  treating as synced — delivered to a teammate's phone on the same Wi-Fi, not
  backed up to GitHub. Now each channel reports itself: `✓` when clear, the
  pending commit count when behind (`WAN:3`, `LAN:2`), `WAN:0⋯` for the
  0.53.3 window where all bytes are uploaded to a topic ref but the final
  merge into main is pending (`wan_unshared == 0` without `main_merged` is
  NOT backed up), and `LAN:—` when no paired peer shares this project —
  because `lan_unshared` is also 0 when there is nobody to be behind on, and
  rendering that as a tick is the same false reassurance. "team changes
  available" now appends to the indicator instead of replacing it. Paired-peer
  existence comes from `lan_peer_sync`, cached 60 s (§ 17c: not an RPC per
  tick).
- NEW (the reload prompt says WHY — § 8b obligation 3a, daemon 0.54.92+).
  When HEAD has moved, azt now passes its base as `project_status(langcode,
  since_sha=base)` and reads `changes_since`, so the dialog names the work:
  "Your team made changes to this database: 3 change(s) from Marie, Jean."
  Counts are HUMAN commits only (the daemon mints merge commits under its bot
  identity, so a raw count reports the daemon's own merge activity as team
  work). `capped` renders as "N+"; an unknown base renders as "couldn't tell
  what changed" and never as silence, which would read as "nothing changed".
  The enriching call is made only once HEAD is known to have moved, per the
  contract's "not on every liveness ping".
- FIX (no more prompts for merges nobody made). `changes_since` gives a
  second suppression signal, independent of 1.11.1's `merged_identical`:
  `count == 0` with `bot_count > 0` means HEAD advanced purely by daemon merge
  commits and no human edited anything, so azt adopts the new head and stays
  quiet. This is the direct cure for the empty-merge prompt family of the
  2026-07-25 field arc.
- FIX (`BUSY` no longer pops a dialog on a Sync gesture). § 17 specifies
  "**Silent.** Even on user-gesture" — the lock clears in milliseconds and the
  next tick covers it. azt was routing it into the transient-error branch, i.e.
  producing exactly the back-to-back "another sync is in progress" toasts the
  rule exists to prevent. Logged now, not shown.
- FIX (`AUTH_REFRESH_STALE` is now visible). § 17 wants the translated toast on
  a user gesture; azt only logged it, so the one warning that the GitHub
  session needs re-authentication was invisible until sync began failing with
  `AUTH_REQUIRED`. Surfaced once — the success-shaped tail no longer repeats it.
- FIX (collab dialogs follow azt's language — § 6). azt ships its own catalog
  but never chained the client's underneath it, and since client 0.43.1 there
  is no second-chance retry, so a French session showed English collab strings
  unless the language had also been set in the daemon UI. `interfacelang` now
  calls `chain_collab_translations`: re-language the client, add its catalog as
  a gettext fallback under azt's (once per translation object), install azt's
  translator, and subscribe to `subscribe_language_change` so the chain is
  rebuilt if the daemon's toggle fires.
- FIX (recordings enter history when made — § 8b obligation 4). `commit_artifacts`
  existed with no callers, so a `.wav` only reached git via some later commit's
  whole-tree staging, and a crash left it on disk but out of history. Now called
  right after each recording's `addlink` (Kent's choice of boundary; the daemon
  debounces `commit_project` at 500 ms, and small commits are the wanted
  granularity).
- FIX (one `project_status` per poll tick — § 17c rule 4). `poll_remote_change`
  and the title-bar badge each fired their own, so the tick cost two RPCs and
  the "stale" decision and the badge were computed from different snapshots.
  `collab_poll` now fetches once and passes it to both.
- Tests: 16 new units in `tests/test_collab_session.py` covering the indicator
  states (including `WAN:0⋯` and the `LAN:—` no-peers case), the bot-only
  suppression, `changes_summary` rendering rules (unknown base, capped, no
  data), and the two silence rules.

# Version 1.11.4
- CHANGE (update-forms no longer pops up when a word isn't fully verified). The
  REFUSE branch of `updateformtoannotations` — the form can't be made to read as
  its confirmed profile, so it's left unchanged — showed an ErrorNotice naming the
  old/new form and the confirmed segments. That is the NORMAL state of a partly
  verified word (the segments needed to place the rest aren't confirmed yet), so
  it interrupted every update-forms run with nothing the user could act on. The
  notice is COMMENTED OUT, not deleted, so it can be restored in one edit; its
  `log.error("DIAG-formconform RESULT … REFUSE …")` line is untouched and still
  carries the full detail. Behavior is otherwise identical — the form is still
  left unchanged and the update still returns there. Note: with the notice off,
  this branch no longer sets `updateconflictwarned`, so the separate
  annotation-CONFLICT notices are unaffected and still fire once per session.

# Version 1.11.3
- FIX (verify page showed only its title on `=` checks — CONFIRMED and fixed).
  The 1.11.2 `DIAG-virt` lines named it: on a `C1=C2=C3` NA page of 48 items the
  virtualizer read `yview=(2.0, 2.0)`, giving `top=2.0` → `first=98` of 49 rows →
  a mapped range of `[92,49)`, which is INVERTED, so `lo<=r<hi` was false for
  every row and all 49 were `grid_remove()`d (`mapped=0 unmapped=49`). The list
  itself built fine (48 items, 0.3s) and the window was revealed — there was
  simply nothing left mapped in it. Cause: the run window is REUSED, and the user
  reaches the previous page's OK button by scrolling to its bottom, so the canvas
  arrives holding an offset that is far past this (shorter) page's scrollregion —
  `yview` being a fraction of the CURRENT region, that reads as >1.0. Three
  changes, all in `_virtualize_verify`: reset the view to the top for the new page
  (`yview_moveto(0)` — where a fresh verify list belongs anyway); clamp `top`
  outside 0.0–1.0 to 0.0, so a stale or unmapped canvas can't steer the window;
  and enforce the invariant that the mapped range is never empty, falling back to
  the first screenful. Only pages over the 24-item virtualize threshold were
  affected, and NA under an `=` check is the only group that big — hence "all `=`
  checks, nothing without `=`".
- KNOWN, not fixed (contributing factor, now harmless): the same log shows
  `rowH=80 (measured=1 → fallback 80; reqheights {0: [1], 1: [1]})` — Tk has not
  computed item heights when the virtualizer measures (the window is withdrawn,
  and `update_idletasks` is deliberately avoided there), so every row is pinned to
  the 80px fallback while real image-bearing rows are taller. Unmapped rows
  therefore collapse below their true height and the scrollregion understates the
  content, which is what lets a carried-over offset exceed it in the first place.
  The clamp above makes this non-fatal; a real per-row height would also make the
  scrollbar proportional.

# Version 1.11.2
- DIAG (verify page shows only its title on `=` checks). The 2026-07-27 field
  log disproved the slow-images theory: the crippled `V1=V2` NA page builds all
  46 items in 0.3s (14 images, reflow 0.0s) and `waitdone` takes the reveal
  branch — so the list is complete and the window IS deiconified, then the user
  sees only the title. The only step in between is the experimental virtualizer
  (`sort_ui.py::_virtualize_verify`), which is gated on `ntotal > min(24,ntotal)`
  — exactly matching "all `=` checks, nothing without `=`", since NA is the only
  group big enough to cross 24 and only `=` checks have an NA group. Added
  `DIAG-virt` lines (grep to remove) reporting the four numbers that separate
  the two remaining mechanisms: `rowH` (with the row-0/1 reqheights it came
  from, and whether `rows*rowH` passes the X11 32767px scroll cap) and, per
  mapped-window change, the canvas height, raw `yview`, and the resulting
  `[lo,hi)` row window with mapped/unmapped counts. A stale `yview` is the prime
  suspect: the run window is reused, and the user reaches the previous page's OK
  button by scrolling to its bottom. Instrumentation only — no behavior change.

# Version 1.11.1
- FIX (install — missing `ensurepip` no longer fails silently). A fresh
  Linux install died creating `env/` because Debian/Ubuntu ship `ensurepip`
  in a separate `python3.x-venv` package — and `ensure_venv()` logged one
  line and continued, so the app started, managed no dependencies, and
  looked fine. Three changes: (1) `python3.12-venv` added to
  `installfiles/RunMetoInstall_Linux.sh` (the root cause for new installs);
  (2) when `ensurepip` is missing, `_create_venv()` now retries with
  `--without-pip` and bootstraps pip from get-pip.py — no sudo, no package
  manager, so most machines self-heal on the next start; (3) if that fails
  too, the broken env is cleared and the failure is recorded in
  `BOOTSTRAP_PROBLEMS`, which `main.py`'s new `warn_bootstrap_problems()`
  shows as a blocking notice (with the exact `apt install` command on
  Linux) — same discipline as the degraded-sound warning. `venv` runs now
  capture the child's output too: `check_call` sent the diagnosis to a
  console nobody sees on a double-click launch, so the log only ever held
  "returned non-zero exit status 1".
- FIX (collab — trivial merges no longer nag to reload). A save that came
  back `MERGED_WITH_LOCAL` with `merged_identical=True` (daemon 0.54.73+:
  the merged file is byte-identical to the bytes we submitted) now adopts
  the merge commit as the session base and moves on — no stale latch, no
  "Team changes available" offer. Client-contract § 8b obligation 2; the
  field repro was an offline solo machine nagging "updates from your
  team" over the user's own content. Older daemons omit the param and
  keep the existing latch-and-offer behavior.
- FIX (collab — fallback saves re-anchor the LIFT snapshot). When the
  daemon is unavailable/busy and `Lift.write()` falls back to its direct
  `os.replace`, the collab session's `(mtime, size)` snapshot now gets
  refreshed after the replace (new `collab_record_stat` hook alongside
  `collab_submit`). Previously the snapshot went stale against our own
  bytes, so when the returning daemon committed them, the change-poll
  latched a false "team changes" prompt that the blob-identity self-heal
  could never clear (it requires the on-disk file to match our last
  write). Client-contract § 8b obligation 6.

# Version 1.11.0
- FIX (Help menu — Update items restored). "Update A-Z+T", "Share data to
  USB", and the test/main version toggle were gated on
  `hasattr(source_repo,'git')` — an attribute nothing has set since git
  detection moved into the repo init — so they could never appear. Seven
  phantom `git`/`repo` attribute checks replaced with real signals
  (`source_repo.files` for "repo initialized", `repo.cmd` for "git
  installed", `'git' in data_repo` for data-repo work).
- FIX (update flow — rot repair through `updateazt`). Unreachable for so
  long it had decayed at every step: it read module-global `program` as
  the App (a double-import trap: `from main import updateazt` loads a
  second copy of main.py, so even swapping the global in couldn't fix
  it) — now an App method, callers use `program.updateazt`; its dialog
  parent read the long-retired `taskchooser.mainwindowis` (now
  `program.mainwindow` with root fallback); it built `ui.Wait(msg=...)`
  from the pre-singleton API (now `parent.waiting(...)`); its Try Again
  button held a flag instead of the retry function (local rebinding
  shadowed the nested def); and the no-source path looped the
  "find media" prompt forever (now retries once, and only when
  clonetoUSB actually yielded a source).
- FEATURE (update — off the UI thread). The git work (azt `share()` +
  sister-repo pulls) runs on a worker thread: the wait dialog stays
  live instead of the whole app freezing with inert dialogs, and
  results/notices are shown from the main thread. Error notices raised
  from worker threads are marshaled onto the UI thread via
  `set_error_handler(App.notify_error_threadsafe)`.
- FIX (sister repos — non-interactive git). Rollout pulls/clones run
  with `GIT_TERMINAL_PROMPT=0`, `ssh -oBatchMode=yes`, and stdin from
  /dev/null: a credential/passphrase prompt (e.g. an SSH-origin dev
  clone) now reports "could not update" in under a second instead of
  hanging the subprocess to its 600 s timeout.
- FIX (Settings dialogs before any task). Every dialog in
  `ui_shell.Settings` parented itself to `program.task.ui`, which is
  None in pre-task contexts (e.g. naming the analysis language in the
  new-project flow) — crash. All 16 sites now use `dialogparent()`:
  live task window, else main window, else root.
- FIX (parse — singular shown with plural imagery). The
  "Confirm this combination of affixes?" window passed the second
  form's `ftype` to the citation panel too, so a noun's singular got
  the deliberate two-image plural depiction. Citation side now always
  single-image.
- CHANGE (parse — second-form requests are sequential and principled).
  The old "Select second form" screen showed noun and verb panels side
  by side with "Neither". Now one category is offered at a time: the
  category with the most affix-parse candidates first (tie — including
  no candidates at all — offers Noun first); "Not a Noun/Verb" advances
  to the other category; declining both keeps the old "Neither"
  bookkeeping. The typed path (`asksegmentsnops`) had the same intent
  but its loop broke on decline as well as on success (present since
  the file's creation — predates recent merges), so the imperative
  question was unreachable; declining the plural now continues to the
  imperative request, and it offers Noun first for the same reason.

# Version 1.10.3
- FIX (fresh project — TaskChooser crash on boot log line). `task_base()`
  did `cvt in name` with `params.cvt()` still None — the chooser doesn't
  seed a cvt, and a freshly-copied project has none persisted, so the
  `base.py` "Done initializing" log line TypeError'd during chooser init.
  None is now treated as the normal fresh-project state (returns the task
  class name); a cvt-suffixed task whose params disagree still derives its
  base from the class name.
- FEATURE (update — sister repos ride along). "Update A-Z+T" now also
  `git pull --ff-only`s every sister repo (azt-collab, images_CAWL,
  lift_templates) via `sister_repos.update_all()` and reports each one in
  the update-output window — the only update path on machines that never
  touch a shell (Windows field laptops previously froze azt-collab at its
  first-boot clone). When the azt-collab pull moved, azt asks the running
  collab daemon to restart (it is detached and outlives azt restarts, so
  new server code is inert until bounced) and the Restart Now button also
  arms, since the in-process client copy is stale too. A diverged sister
  clone reports "could not update" rather than growing merge state.
  Companion azt-collab 0.54.9 ships the honest LAN/GitHub-clone failure
  messages, live clone progress on the receive popup, and a Restart
  server button in the picker footer.

# Version 1.10.2
- FEATURE (collaboration — open a team project from GitHub). The LiftChooser
  gains "Get a project from your team (GitHub)": spawns the collab daemon's
  project picker (sign-in, list, clone or create; the same picker the
  recorder uses), and opens the returned project CONNECTED — the picker's
  langcode pre-sets the per-project collab flag that `attach()` gates on, so
  no Advanced → Connect step is needed. The picker is a Kivy app, so azt
  drives it through the existing interpreter-candidate loop
  (`AZT_COLLAB_UI_PYTHON` → own python → suite venvs); requires client
  0.54.6 (`pick_project(python_exe=…)` — older clients fall back to the
  host interpreter, which works only if it has Kivy). Cancel returns to the
  chooser. Note: the daemon settings-UI's own project switching remains
  daemon-side only — azt reads its own last-file, not `last_project()`.
- FEATURE (install — self-bootstrapping venv + requirements sync). Fresh
  Windows procedure is now: run the python.org installer, clone azt, run
  azt. On a start outside a venv, `py_modules.ensure_venv()` finds the
  suite convention SISTER env (`<azt>/../env`) or the CHILD (`<azt>/env`),
  creates the child if neither exists, and relaunches inside (preserving
  pythonw for double-click launchers; the duplicate-process check excuses
  the exiting parent by pid; `--restart` already re-execs the venv python
  so it's unaffected; opt out with `AZT_NO_VENV=1`). Upgrades roll out
  smoothly to old installs: `sync_requirements()` re-runs
  `pip install -r requirements.txt` (offline-first from modulestoinstall/,
  then online) whenever the file's hash differs from the stamp in the
  venv — so version pins/bumps propagate, not just missing packages — and
  `MIN_PYTHON` gates interpreter age: an outdated child env is rebuilt
  automatically from a new-enough base python; an outdated sister/base
  python gets a clear install-newer-python message. A BROKEN env — its
  python won't run at all (Windows zombie venv after its base python was
  moved/uninstalled: "No Python at '…'"; this killed every start on the
  first Windows test) — is rebuilt when it's ours, or bypassed with a
  warning (child created/repaired) when it's the user's own sister env.
  Never blocks startup.
- CHANGE (robustness — degraded sound boots LOUDLY, as a last resort).
  Policy (Kent 2026-07-16): the self-heal installers get their chance every
  start; if pyaudio/numpy/ASR still can't load, azt boots for sorting and
  reports — but only after a BLOCKING startup notice ("Sound is not
  working!") naming each broken component and its error, so nobody records
  silence or skips transcription unknowingly. The sound stack's root
  imports (io_put/sound.py, backend/core/sound.py) are guarded once — so
  every transitive importer (tasks, sound_ui, transcriber, sort_buttons,
  which each used to kill boot outright) degrades together; audio classes
  fail at use with a clear message; `main.py` reads `PYAUDIO_OK` explicitly
  for `nosound`; play buttons fall back to plain labels.
- FIX (robustness — broken ASR stack no longer kills boot). The nosound
  guard in main.py was bypassed by two other importers of the sound stack:
  `ui_shell.py`'s `from io_put import sound` (dead import — removed) and
  the unguarded `from backend import asr` in `backend/core/sound.py`
  (→ transformers → scipy → numpy; a numpy version mismatch took the whole
  app down). ASR import failure now degrades to sound-without-transcription
  with a clear log line; recording/playback unaffected. requirements.txt
  also drops its stale `numpy<=2.0` cap (numpy>=2.1), which — once
  sync_requirements made the file authoritative — had downgraded a working
  env underneath its scipy/transformers and caused exactly this breakage.
- FIX (audio — one wedged play no longer kills playback for the session).
  The 2026-07-14 fix that moved playback off the Tk thread (so a wedged
  ALSA `write()` — e.g. a 192 kHz settings test — can't freeze the UI) had
  no recovery: the busy-guard refused every later play while the wedged
  thread lived, i.e. forever. `play()` now tracks a deadline (clip length
  + grace); a play alive past it is treated as wedged and ABANDONED: its
  stream is kept referenced but detached (NEVER closed from another thread
  — a first attempt at that corrupted the heap: PortAudio forbids closing
  a stream mid-blocked-write; `malloc_consolidate` crash 2026-07-16), a
  generation counter tells the zombie to exit at its next between-chunks
  check without touching shared state, and playback proceeds on a fresh
  stream. Cost: one leaked device handle per wedge until restart. The play
  loop also exits on a dead stream instead of logging an exception per
  chunk, and underflow recovery moved to the write exception where it
  occurs.
- CHANGE (audio — librosa dropped for scipy). The one librosa call
  (`file_sound.downsampled`, export-tarball resampling) now uses
  `scipy.signal.resample_poly` — scipy is already in the tree via
  transformers, while librosa drags numba/llvmlite, whose numpy caps are a
  recurring pip-resolution storm (bit again 2026-07-16). numpy pinned
  `>=2.1,<2.5` (numba's cap, via openai-whisper, still binds).
- CHANGE (install — Kivy becomes a standard azt dependency). Decision (a)
  from the install-rework item: the collab daemon's project picker and
  settings UI are Kivy subprocesses, and a standalone install (esp.
  Windows) has no other python to run them — so `kivy` joins
  requirements.txt and the `py_modules` auto-install, with a
  `find_spec`-only presence check (kivy is NEVER imported in azt's own
  process — its import-time argv parser is the known hazard). Existing
  installs self-heal with a one-time pip pass on next start. Also fixed:
  the interpreter-candidate loop now finds Windows suite venvs
  (`env\Scripts\python.exe`) alongside posix ones.
- FEATURE (install — sister-repo self-heal, one mechanism). New
  `utilities/sister_repos.py` owns a declarative table of the repos azt
  expects cloned beside its own clone — `azt-collab` (daemon+client),
  `images_CAWL` (illustrations, linked at `images/toselect`), and
  `lift_templates` (stock wordlists, linked at `lift_templates/SILCAWL`) —
  and the shared mechanics: startup `ensure_all()` from `py_modules` clones
  whatever is missing and creates the in-repo access links (symlink;
  Windows falls back to a directory junction, which needs no Developer
  Mode); a fresh `git clone azt` install self-completes on first run.
  Principles: never block startup (no git / offline / timeout /
  unrecognizable existing dir all log-and-continue), never touch anything
  the run didn't create, no network when a local copy is already reachable
  (dev symlink, pip, `AZT_COLLAB_DIR`, existing clone — boot never pulls).
  `images/to_select_update.py` and `lift_templates/SILCAWL_update.py` are
  now thin wrappers over it (their standalone CLI use and
  `io_put/cawl.py`'s lazy `ensure_available()` unchanged); their old
  copies' `sys.exit(1)` foot-gun (would have killed the app when the link
  target was a real directory) is gone with the duplication.
- FIX (pyflakes sweep — undefined names). Beyond the crash-driven fixes below
  (`ToneFrameDrafter`, `randint`, `fixnaivedatetime`, `nowruntime`), a full
  pyflakes pass caught the rest: `categories.py` `ftype`→`self.ftype` ×2 and
  undefined `group` in two error messages; `lift.py` `childrenwtext` `i`→`self`
  (gloss-node path) and `prettyprint`→`et.prettyprint`; `xlp.py`
  `except Error`→`Exception`; `encodings.py` missing `_` import;
  `executables.py` missing `stouttostr` import; `file_sound.py` missing
  io/os/tarfile + file-helper imports (librosa now lazy);
  `alphabet_comparison_pdf.py` `logging`→module `log`; `xmletfns.py` broken
  dead `TreeParsed` removed + local `BadParseError` defined (was a NameError
  on any bad-XML parse); chooser `logfinished`→log line; dnd_motion dead code
  removed; `Window` backcmd lambda no longer references never-existent names;
  `asr.py` faster-whisper stub gets `threads=4`; `langtags.unprivate` (never
  functional, no callers) now raises NotImplementedError.
  `utilities/openclipart.py` left as-is (documented orphan, not imported).
- FIX (reports — scope/background mixin init order). The report mixins
  (`Multislice`/`MultisliceS`/`MultisliceT`/`Multicheck`/`Background`) ran
  their bodies BEFORE the task chain initialized: `Background` read `self.do`
  before any report class had set it (crash opening every backgrounded
  report, e.g. Tone Report by frames), the scope mixins touched
  `self.program`/`self.status` before `Task.__init__`, and `Multicheck`
  didn't call `super().__init__` at all — so its variants never built a task
  window. All now run `super().__init__` first, set their report function
  via a shared `set_do()` (which re-applies the background wrap for
  Background variants), and rebuild the final buttons after changing `do`.
- FIX (reports — missing stylesheet killed the report silently).
  `xlp.stylesheet()` assumed `stylesheetdir` even though init explicitly
  supports its absence (no `xlpstylesheets/` ships with azt) — `close()`
  died there BEFORE `write()`, so the report file never landed and the
  failure was invisible (background thread). Reports are now written
  unstyled when no stylesheet directory exists, with one info line.
- FIX (reports — crashed run blocked all future runs). The 0-byte `.tmp`
  in-process sentinel is only cleared by `cleanup()` at the END of a
  successful `close()`, so any crash left it behind and every later run
  bailed at init ("already in process; not doing again") — forever.
  `close()` now clears the sentinel in a `finally:`, and init treats a
  sentinel older than an hour as stale (clears it and proceeds), so a
  crashed run self-heals instead of wedging the report.
- FIX (tone — join/rename pages never appeared). `tonegroupsjoinrename` and
  the rename-group comparison page blocked on `wait_window` over a runwindow
  that was never deiconified (created withdrawn; the reveal-via-wait path is
  gated on a mature legacy repo, which never exists under collab). Explicit
  `deiconify()` after `waitdone()` at both sites.
- FIX (tone — `fixnaivedatetime` NameError in `isanalysisOK`). Imported from
  `utilities.times` alongside `now`.
- FIX (tone frames — names containing 'x' vanished). The sort-task check list
  drops correspondence checks (V1xV2 etc.) by testing `'x' not in name` — safe
  for machine-generated segmental names, but it silently swallowed user-named
  tone frames like 'Exists'/"Doesn'tExist" (and demoted the current check on
  every boot, which mimicked a persistence bug). The filter now skips cvt 'T'.
- FIX (tone frames — persistence). Tone frames survive reboots again. The JSON
  settings migration had dropped the load-side special case: a saved
  `toneframes` dict was parked on the settings object instead of reaching
  `program.toneframes` (the legacy .ini reader had this case; `readsettingsdict`
  didn't). Frames now route through `toneframes.source()` on load, mirroring
  `status`. Also fixed swapped constructor args in `maketoneframes`.
- CHANGE (tone frames — own settings file). Tone frames now live in
  `<project>.tone_frames.json` (new `tone_frames` settings domain) instead of
  inside `<project>.data.json`. One-time relocation moves any `toneframes` key
  found in the data domain into the new file. Legacy `.ToneFrames.dat`
  migration now actually works too — it was permanently masked before because
  the data-domain JSON always had content, which suppressed the legacy reader.
- FIX (tone frames — drafter revival). The Define-a-New-Tone-Frame dialog
  (`ToneFrameDrafter`) had bit-rotted: missing `ToneFrameDrafter` import at the
  lexicon call site (backend-safe local import), missing `self.program`, a
  `t(...)` call on an undefined name, task-style `self.ui.…` calls in a class
  that IS the window (exitFlag/withdraw/deiconify), `program.root.wraplength`
  (no such attr; windows inherit `wraplength`), missing `randint` import, and
  example frames built without `scroll.reflow()` on the empty-name/no-example
  paths (invisible content). All repaired; frame definition verified live
  end-to-end (define → examples → submit → picker → reboot → still there).
- FIX (UI — drive_work robustness). `drive_work` now treats a `None` generator
  as zero work (close wait dialog, run on_done) in both backends — Tone's
  no-op `presortgroups` and the "presort already done" early return both
  produce None, which crashed with "'NoneType' object is not an iterator".
- FIX (UI — stale StatusFrame guard). `maybeboard()` returns early if its Tk
  widget was destroyed (task switch during the blocking "Done!" notice) —
  was: TclError "bad window path name … statusframe".
- Logging: one-line info on tone-frame load and add (real state changes);
  the DIAG-toneframes diagnosis lines from this arc are removed.

# Version 1.10.1
- CLEANUP (logging — DIAG scaffolding stripped). The groups-unverified diagnosis
  instrumentation is gone: all `DIAG-done` lines (analysis.py update-REMOVE,
  cull-DROP, group() non-str tripwire; settings full-reload SET; lift.py
  per-member read dump; sorting_engine.py verify-write dump) and all
  `DIAG-join-verify` node dumps (lift.py NOTDONE; sorting_engine.py
  maybesort/post-cull/join-start; categories.py after-reload). The join
  glyph-unverify line survives (real state change) without the DIAG prefix.
  `verified_groups_by_ps_profile` lost its now-unused `log_ps` parameter.
  Kept: DIAG-formconform, DIAG-conflict, DIAG-reveal (their arcs are open).
- CLEANUP (logging — boot/session noise demoted to debug, info kept for real
  events). A boot log drops from ~330 lines to ~40. Demotions: per-module
  "Logging INFO for …" (logsetup); the safe.directory triple dump + routine
  git config reads (vcs.py `do()` quiet-caller list: isbare, getusernameargs,
  get_all_safe, mark_safe, getfiles; plus abs_path, branch lookup, is-bare,
  useremail); settings moveattrstoobjects chatter — and its "Only finished
  settingsobjects up to …" line no longer logs at ERROR during normal
  progressive startup; chooser whatsdone() input dumps + per-field lines (the
  two done-with summaries stay); ui_tkinter screen-geometry block → one
  summary line; per-ps syllable-profile lines → one dict line; SGBF/glyph
  widget-build chatter; duplicated status.groups dumps (verify, add_int_group,
  categorizesenses); `_checkcodes_by_cvt`/`secondformfield` structure dumps.
  langtags' static language-support block now logs once per run (that module
  pins its logger to DEBUG, so it got once-guards instead of demotion).
  Everything demoted is still available at DEBUG loglevel; nothing that marks
  a data write, state change, error, or warning was removed.

# Version 1.10.0
- FEATURE (collaboration — in-place reload, "A5"). "Load now" on the team-changes
  offer now reloads the database IN PLACE: no process restart. Backend objects
  rebuild in boot order under the live UI; the task view swaps through the
  normal task-switch machinery; the collab session rebases to the daemon's head
  (`adopt_reloaded_db`, unit-pinned); a wait dialog covers the rebuild; and the
  task resumes AT THE USER'S POSITION (guid-keyed anchors for word collection
  and the record page). Any failure before the task swap falls back to the
  full restart. Field-verified through five hardening iterations (main.py
  `reload_database`; teardown lessons documented in the code).
- FEATURE (collaboration — ambient sync status). The visible window titles
  (task + runwindow) carry a live suffix from the 10 s poll: "N change(s) not
  yet shared" / "shared with team ✓" / "team changes available" / "saving
  locally — server unreachable". Keyed on `at_risk` (commits no other device
  has) so it's meaningful for LAN-only projects, where `wan_unshared` counts
  forever. (`CollabSession.ambient_status` + `App.collab_title_status`.)
- FIX (collaboration — NOTHING_TO_COMMIT is benign). Identical-content saves
  (unchanged autosaves; the healthy aftermath of a degraded direct write the
  respawned daemon already committed) no longer warn "history may catch up" on
  every save: adopt head, clear degraded, done. Unit-pinned.
- FIX (record tasks resurrected). `RecordCitation`/`RecordCitationT` lost the
  `Task` base at some refactor, making them unconstructible (kwargs rode the
  cooperative super() chain into `object`); `mikecheck` passed `program` where
  `SoundSettingsWindow` expects the task. Both fixed; record flows run again.
- FIX (LIFT serialization — whitespace hygiene). `Node.__init__`'s append path
  now maintains `.tail` whitespace, so azt-created nodes (citation, fields,
  forms, annotations) no longer serialize glued (`</sense><citation>`) —
  ending the meaningless whitespace diffs that inflated every merge.
- Field validation (2026-07-11, desktop ↔ phone over LAN): drills A1
  (phone→desktop incl. reload offer), A2 (desktop→phone), A3 (no-clobber:
  offline divergence both sides, merged, converged, nothing lost), A4
  (kill-daemon: silent degraded save, auto-respawn ≤10 s via the status poll,
  history self-caught-up), and no-gesture convergence in both directions.

# Version 1.9.0
- FEATURE (sorting — Review Letter Groups). Position-matched default presentation:
  when a pair of letter groups is shown, each glyph frame now defaults to the
  member whose check position best matches the other's — privileging FIRST the
  number of frames shown in the same position, THEN the position nearest the
  front of the word (C1 before C2; `C1=C2` counts as position 1; digitless
  checks last). Uncovered frames pair among themselves or fall to their own
  frontmost. Default only — manual cycling of groups/examples is untouched.
  `frontend/sort_ui.py` `choose_shown_checks` + `show_default_members`;
  tests in `tests/test_choose_shown_checks.py`. (Previously the shown member
  was set-iteration-order accident.)
- I18N (smartquotes sweep). All user-facing `_()` strings now use typographic
  quotes (‘ ’ / “ ” / don’t): 226 msgids across 39 files, with the matching
  msgids rewritten in lockstep in all five `translations/*.po` so no
  translation was orphaned. Machine-parsed quotes untouched.
- FIX (i18n — 13 latent translation misses). `.format()`/f-strings INSIDE `_()`
  made runtime lookup keys differ from extracted msgids (translation never
  matched); interpolation moved outside `_()` in `lift.py` ×4, `sound_ui.py` ×2
  (whose existing curly-quoted .po translations now finally apply),
  `py_modules.py` ×2, `utilities.py` ×2 (also fixes literal `{val} ({type(val)})`
  printing), `chooser.py` ×2, `generator.py` ×1.
- FIX (sorting — form corruption guard). `build_form_from_verified` (the
  authoritative whole-word rebuild) concatenated raw verified values, so a slot
  verified into a still-UNNAMED (digit-placeholder) group entered the form:
  'bʊsh'→'b1sh'. Now defers (logs `DIAG-formconform BUILD-DEFER`) until every
  slot's group is named — the same guard every patch path already had.
  Corrupted forms self-heal on the next whole-word update once named.
  `backend/core/lexicon.py`; tests in `tests/test_build_form_from_verified.py`.
- FIX (sorting — joins drained glyph memberships). `cull_glyph_members` treated
  "not currently done+distinguished" as "doesn't exist", so every join stripped
  the joined-into group's code from its glyph, deleted the emptied glyph from
  alphabet.json, and re-demanded a macrosort after re-verify. Existence
  (`items_existing`: group has members) now keys the cull; a join instead marks
  the containing glyph not-done (membership persists, the glyph re-verifies).
  `backend/core/alphabet.py` `refresh_items`/`cull_glyph_members`,
  `backend/core/sorting_engine.py` `join_pair_done`. NOTE: previously-drained
  memberships are not resurrected — re-macrosort once.
- FIX (sorting — spurious "Hey, you're not done…" notice). A completed inner
  pass (e.g. a join reached via an after()-fired maybesort inside an outer
  page's wait_window) tore down the shared runwindow, making the outer frame
  read as abandoned and warn mid-flow. Suppressed when a maybesort restart is
  already scheduled (`_maybesort_rescheduled`); genuine walk-aways still warn.
  Also removes the modal notice's 2s stall between a join and the next verify.
- FIX (data repair — collab-merge duplicate forms). A merge left a verification
  field with duplicate same-lang `<form>` nodes (observed ×29 on one entry),
  which shadow real data (reads/writes only see the document-first node).
  `Field.consolidate_forms_by_lang` (invoked from `verificationtextvalue`)
  unions the code lists into the surviving form, drops checks whose values
  conflict across duplicates (they re-verify), removes the extras, and logs a
  WARNING. Root cause (the merge itself) tracked in azt-collab.
- FIX (platform — XWayland wedges). Two hangs, one faulthandler-confirmed:
  `ScrollingFrame.reflow`'s bare `update_idletasks` deadlocked over a large
  backlog (booklet `add_pages`, ~40 page frames) — now a draining `update()`
  on Wayland only. The verify-page reveal path also drops its redundant second
  synchronous drain when the wait dialog already covered the build (waitdone
  did update+deiconify), skips pointless virtualization for lists that fit one
  screenful, and gains `DIAG-reveal` breadcrumbs so any future wedge names its
  call in the log.
- TESTS. `tests/test_status_dict.py` fake program gains `db=None` (cull()'s
  membership sweep reads `program.db.ps_profiles`; None = not computed).

# Version 1.8.6
- FIX (sorting — segmental join direction). When joining two groups where neither
  name is a digit placeholder, the SIMPLER (shorter) existing name is now kept and
  the longer one removed into it ('g' + 'gu' → keep 'g'), instead of the previous
  lexicographic accident of `sorted(key=str)` (which kept 'gu'). Digit placeholders
  still always lose to real names. No new names are invented — we only choose
  between the two that exist. `backend/core/sorting_engine.py` `join_pair`.

# Version 1.8.5
- FIX (collaboration — spurious "Team changes available" popup, azt side).
  Companion to azt-collab 0.53.8. All in `backend/core/collab.py` unless noted.
  - **F1 (root cause):** the consumed-but-errored save branch of
    `CollabSession.submit` (daemon stored the file but the commit step failed)
    returned OK without re-recording the LIFT stat, so azt's stat went stale
    against its OWN save and the next HEAD advance read as a peer change. Now
    calls `record_lift_stat()` there. Eliminates the whole observed popup class.
  - **F2 (self-healing latch):** once `stale` latched, `poll_remote_change`
    returned `'changed'` forever with no recovery. Now un-latches when the
    on-disk LIFT still matches our last write AND HEAD's LIFT blob equals our
    base's blob (content identity, via 0.53.8's new `lift_blob_sha`). Also fixes
    the double-dialog quirk (snooze-bypass now requires a non-empty prior offer).
  - **F5 (diagnosability):** the safe-save warning now also logs the daemon's
    preserved `SERVER_ERROR` detail, not just `result.codes()`.
  - **F6 (UX):** one reload-offer window at a time (`_collab_offer_win`
    `winfo_exists()` guard; `error_handler.notify_error` now returns the notice)
    — no more stacked "Team changes available" windows.
- FIX (sort robustness) — `Sort.presenttosort` no longer crashes the mainloop
  with `TclError: bad window path name` when the sort item is destroyed during
  the pre-wait `update()`/`reflow()` re-entrancy; `wait_window` is now guarded
  and falls through to the normal return (same end state as the item being
  destroyed during the wait). *(Pending field confirmation of no re-loop.)*

# Version 1.8.4
- FIX (presort, follow-on to 1.8.3) — positional checks now presort by that
  position alone, over cvprofile MEMBERSHIP, not whole-word regex shape.
  - **C1 (and any single Cn/Vn check) presorts by first/that consonant (or
    vowel), ignoring the rest of the form.** A word the linguist recorded as
    CVC whose surface form doesn't parse as CVC (e.g. `poe`/`doe` → the
    algorithm reads CV, `ʌng` → VCC) is now grouped by its C1 anyway — "if it
    starts with p, it goes with the other p words"; wrong guesses are corrected
    by the user at verify. Presort uses the positional matcher
    (`rxdict.rx[check]`) over `slices.senses(ps, profile)`; the whole-form
    `makeprofileforcheck`/`fromCV` match is bypassed for these checks.
    **cvprofile + check values are DATA and authoritative; `profileofform`
    is analysis and must never override the stored profile.**
  - **NA is no longer a catch-all.** Only equality (`=`) checks auto-populate
    NA (the not-equal set the user verifies out). For every other check, words
    the presort can't place are left UNSORTED (presented to sort) — NA means
    the user deliberately skipped a word (taboo, unknown, …) and is terminal.
  - `=` checks unchanged from 1.8.3 (whole-form match, membership universe).

# Version 1.8.3
- FIX (presort regression, completes 1.8.2) — for **equality checks** (`=` in
  the code) words are again presorted into **NA** and offered for verification,
  with no stray "presented to sort" step. 1.8.2 gated the NA one-shot verify but
  the pool was still empty; three deeper layers were the real cause:
  - **Segment inventory poisoned by syllable-slice ids.** The syllable-prep
    pseudo-cvt `'S'` collides with the sonorant class `'S'` (the CONTEXT.md
    "S-overload" trap), so `all_groups_verified_anywhere()` fed `setupCVrxs`
    the syllable node's `group␟slice` `done` ids, which got appended onto the
    sonorant inventory and folded into C-class expansion — `fromCV('CVC')`
    matched **zero** real words, so nothing reached NA. Fixed at the injection
    boundary (`profiles.py`): tokens containing `SyllableSliceDict.SEP` are
    filtered out before extending the segment inventory (SEP is collision-free,
    so only synthetic ids drop, never a real grapheme).
  - **NA excluded from the sort-group list for all checks.**
    `categorizebygrouping` (`settings/__init__.py`) unconditionally dropped
    `'NA'` from the rebuilt group list, so even a populated NA never reached
    `groups(toverify)`. Now the exclusion is gated on check shape: `=` checks
    keep NA in the list (it rides the verify loop); others still hide it.
  - **Presort universe too narrow for `=` checks.** The NA pool was seeded from
    the form regex, stranding profile words whose surface form isn't a clean
    C·V·C (e.g. nose→n-o-s-e) as "to sort". For `=` checks the universe is now
    profile membership (`slices.senses(ps,profile)`): every non-equal word lands
    in NA, nothing is left to sort, and the user verifies matches out of NA.

# Version 1.8.2
- FIX (presort regression) — for **equality checks** (`=` in the code: C1=C2,
  C1=C2=C3, V1=V2, CV1=CV2, …) words presorted into **NA** (the not-equal
  remainder) are again offered in the verify loop, so the user can verify them
  out (pull back any that actually ARE equal) and re-verify on demand. Root
  cause: 1.3.77 added a one-shot terminal verify of NA in the presort
  (`lexicon.py` `presortgroups`) that marked NA `done` for *every* check, so
  `groups(toverify)=groups−done` never re-offered it — right for skip-piles,
  wrong for `=` checks where NA is the check's real result set. The one-shot now
  fires only for non-`=` checks (skip pile stays terminal); `=`-check NA rides
  the normal `groups−done` loop as it did pre-1.3.77. Keyed on check shape,
  never a literal code; `x`-correspondence checks are excluded from sort tasks
  upstream. NA stays off the picker/board (separate filters) and out of the
  write-unsafe `groups(wsorted)` path.

# Version 1.8.1
- FIX — "Collaboration settings" no longer dies silently with `spawn_exited`:
  the daemon settings UI is a Kivy app, and azt's venv may not carry Kivy.
  `open_settings` now tries candidate interpreters in order —
  `AZT_COLLAB_UI_PYTHON`, azt's own python, then the suite's recorder/viewer
  venvs beside the azt-collab clone (client 0.53.4 `python_exe` param) — logs
  each failure with the child's stderr, and on total failure shows the real
  detail plus the Kivy hint instead of a bare error code.

# Version 1.8.0
- NEW — **collaboration Phase 4: sync UX parity.** "Synchronize with your team
  now" runs the full recorder-style routing table (`CollabSession.sync` →
  `route_sync_result`): never-silenced codes (DATA_LOSS_RISK,
  COMMIT_REPEATEDLY_FAILED) surface first; configuration-class refusals
  (AUTH_REQUIRED, CONTRIBUTOR_UNSET, NO_REMOTE, NOT_A_REPO,
  WORK_OFFLINE_ENABLED) open the daemon settings UI; GitHub-side blocks
  (APP_NOT_INSTALLED / APP_SUSPENDED / REPO_NOT_AUTHORIZED / REPO_NO_ACCESS)
  open the fixing URL in the browser; transient failures just say so;
  JOB_INTERRUPTED gets one silent retry; PULLED flags the session stale so the
  Phase-3 poll raises the reload offer (no dialog stacking). In-flight guard
  per §17c. New Advanced-menu entries: **Collaboration status** (backup truth
  per §17b 0.53.3: "up to date" requires `wan_unshared == 0 AND main_merged`;
  also uncommitted count, work-offline, pending team changes, degraded state,
  contributor) and **Collaboration settings** (daemon settings UI as a
  separate process; available before connecting too, e.g. to fix the
  contributor name). Deferred from the Phase-4 list: new-project-at-birth
  registration under $AZT_HOME (tracked in the agenda item).

# Version 1.7.2
- FIX — a daemon outage can no longer silence a pending reload offer: when the
  session is already stale, `poll_remote_change` reports 'changed' from local
  knowledge; the status probe only feeds the newest-head snooze bypass (caught
  by `test_poll_stale_tolerates_probe_failure`). Phase 3 verified live
  2026-07-07: offer on peer commit, decline → new peer commit re-offers
  promptly, "Load now" restarts onto the merged file.

# Version 1.7.1
- Collaboration reload offer: declining ("later") snoozes 5 min as before, but a
  **genuinely new** team change (a peer head we haven't offered for yet) now
  bypasses the snooze and re-offers promptly — so "I said later" quiets only
  that specific change, while fresh work always gets through. The poll keeps
  tracking the newest head while stale without ever advancing the base. Dialog
  wording fixed to make clear only "Load now" restarts (OK keeps working).
  Pinned by `tests/test_collab_session.py::test_reload_offer_new_head_bypasses_snooze`.

# Version 1.7.0
- NEW — **collaboration Phase 3: peer-change detection + reload offer.** A
  10-second background poll (`App.collab_poll`, tk after-loop) compares the
  daemon's `head_sha` against the session base; a HEAD advance with the LIFT
  file untouched on disk (artifact-only commit) silently adopts the new base,
  while a real content change (peer merge landed via LAN/WAN, or a save that
  came back MERGED_WITH_LOCAL) raises a rate-limited (5 min) offer: "Load team
  changes" restarts the app onto the merged file. Correctness never depends on
  the poll — saves are base-aware — it only bounds how long stale peer data
  stays displayed.
- FIX — **base bookkeeping after a merged save** (design-review catch): a
  `MERGED_WITH_LOCAL` save no longer advances the session base to the merge
  commit. The in-memory tree still derives from the old base, so advancing
  would let the *next* save fast-path replace the merged file and content-
  clobber the peer changes. Keeping the old base makes every subsequent save
  re-merge (peer changes ride "ours" and survive) until the reload resets the
  session. Pinned by `tests/test_collab_session.py`.
- Anchor-preserving in-place reload (no restart) remains future work; the
  restart-based reload is the honest v1 (azt's own database-switch flow is
  restart-based too).

# Version 1.6.0
- NEW — **collaboration-server integration, phase 1–2 (opt-in, per-project)**:
  a project connected via `backend/core/collab.py::connect_current_project`
  saves through the azt-collab daemon's base-aware `submit_file` RPC instead
  of plain `os.replace` + its own git commit. Peer merges that land between
  saves are three-way merged server-side (never clobbered); push/pull are
  daemon-owned (scheduler drain + shutdown sync replacing `share()`); legacy
  VCS (`repocheck`/`repo_commit`/`share`) is disengaged for connected
  projects only. Non-connected projects run the legacy path bit-for-bit —
  every seam is a two-branch switch on the per-project `collab` setting.
  Daemon-unavailable degrades to direct disk writes with a logged warning
  (saving never blocks on the daemon). Requires azt-collab ≥ 0.53.0, found via
  a discovery shim (plain import / dev symlink → `AZT_COLLAB_DIR` → an
  `azt-collab` clone beside the azt folder) — the symlink is a dev convenience,
  not load-bearing, since Windows checkouts can't rely on git symlinks. Advanced-menu entries: "Connect to
  Collaboration server" (legacy projects) / "Synchronize with your team now" +
  "Disconnect" (connected projects); on success these tell the user and then
  restart the app themselves once the notice is closed (the seams re-branch
  only at startup). Not yet wired: mid-session reload on peer
  changes (Phase 3 — merged peer content appears on next open; plan in
  the run-with-server item).
- FIX — **draft selector no longer collapses to zero buttons.** When the
  'top models only' window was unanimous (top-5 all emitting the same form),
  dedup left one value and the selector showed nothing — reading as "ASR didn't
  work", and hiding that the one available transcription might differ from the
  visible/citation form (e.g. stored `mbumi` vs on-screen `bumi`). Two changes
  in `tasks/tasks.py`:
  - **Adaptive top-X**: the top-models filter now widens 5→10→15… until at
    least two distinct forms survive, and falls back to *every* stored draft
    once widening stops adding repos — or when the whole draft set is unanimous
    anyway (`_filter_top_asr`; headless tests in
    `tests/test_asr_draft_selection.py`).
  - **Always ≥1 button**: a single (unanimous) form still gets its button, so
    the user can SEE what ASR produced and revert to it; auto-fill of an empty
    field retained. Zero drafts no longer render the "click on the best
    option(s)" instructions over an empty frame.
  - **The user's kwarg selection governs display, not just inference**: the
    draft buttons now funnel everything-stored → the user's selection
    (enabled models AND selected `sister_languages`, a macrolanguage counting
    for its members) → the 'top models' boolean, each step selecting only
    WITHIN the previous — 'top models' can never reach past the user's
    selection. Drafts from switched-off models and deselected
    language-directed runs (`(swh!)` keys; detected-language `(en?)` keys
    pass on the model) are hidden, not deleted: they reappear on re-enable.
    Repo matching is by name prefix, since stored keys carry language
    decorations (`facebook/mms-1b-all (swh!)`). With 101 models in play this
    is also the only practical way to exercise the one-button case.
  - **The selection filter works before any model loads**: the kwarg→repo
    mapping and the macrolanguage/alpha-3 helpers moved to module level in
    `backend/asr.py` (`REPO_MODELNAMES`, `sister_members`, `mms_lang`), so
    displaying stored drafts respects the selection even in a session where
    ASR never ran (previously the filter failed open until the first
    `load_ASR()` — e.g. opening the settings window — letting all stored
    languages through).
  - **Output-lane flags no longer masquerade as model selections**:
    `return_ipa` (forced on, no checkbox) and `show_tone` alias the
    neurlang/katyayego repos in `repo_modelnames`; they no longer let a
    deselected model's transcription drafts through the display filter.
  - **FIX — opening ASR settings no longer resets sister languages to "all"**:
    the freshly populated sister-language listbox now restores the SAVED
    subselection (saved == full set, or nothing saved, selects the explicit
    "All of the below" option). Previously the boot-time `save_sister()` found
    nothing selected and its nothing-means-all branch silently replaced the
    saved subselection with the full list.

# Version 1.5.0
- NEW — **three-stage ASR** (record → bulk transcribe → select), so transcription
  cost moves out of the per-word interaction into one unattended batch (ADR 0002,
  the ASR bulk-transcription design):
  - **Storage** (`lift.Form.persist_drafts`/`load_drafts`/`wipe_drafts`): ASR
    drafts are annotations on the `<analang>-x-audio` form — `{repo}`,
    `ipa-{repo}`, `tone-{repo}`, `md5`; md5 mismatch (re-record) wipes+redrafts;
    idempotent (re-runs fill gaps). Headless unit test in `tests/test_asr_drafts.py`.
  - **Live path** now writes through `persist_drafts`, so drafts persist even in
    today's fused record→transcribe flow.
  - **Selector (stage 3)** sources from stored drafts, dedups by value (retaining
    `value→[repos]`), orders buttons **most-frequent (consensus) first**, and
    tallies **every** contributing repo on click. A display-time trigger shows the
    stored drafts for an already-recorded word without re-running ASR.
  - **Bulk task (stage 2)** on the **Advanced menu**: a worker-thread,
    model-major/language-major sweep (each model once over all files; MMS switches
    each language's adapter once) with a two-level throttled progress window
    (Wayland-safe), **checkpointing** every ~100 files via the background writer
    (crash/power-cut keeps finished work; resume fills gaps), **gap-fill** (skips
    `(file,model)` already done — adding a model only runs the new one), and
    Cancel/Done → task chooser. Progress denominators reflect what will actually
    run (models × supported languages, minus the top-models filter), not lexicon
    totals.
- NEW — **"top models only"** toggle (context menu, next to Transcription
  settings): limits both bulk and the selector to the most-used model/language
  combos by usage tally (top 5, ties at #5 included, capped 20); off = all.
- **Macrolanguage handling**: a macro sister language (e.g. `swa`) expands to ALL
  its members (`swh`, `swc`) so both are transcribed; the macro's own missing MMS
  adapter is silenced (members cover it); any unsupported language (macro, member,
  or typo) is logged at info and its unit skipped quietly — no per-run nag.
- FIX (core ASR): `is_cached` used a bare `cache_dir` (→ `self.cache_dir`);
  `load_ctc_adaptor` no longer swallows a missing-adapter `OSError` silently;
  **sister-language preflight** validates codes against available MMS adapters;
  sister codes are mapped to ISO 639-3 (`en`→`eng`) so MMS actually loads them.
- FIX (load path): analysis language is now detected from the RECORDINGS
  (`<lang>-x-audio`) when the text forms are only LWC glosses — a recordings-only
  import resolves to the object language, not `en`/`fr`; the database opens with no
  segmental data yet (`checks()` handles an empty check list); `changedatabase`
  no longer crashes when the LIFT chooser closes during setup; a selected
  sister-language **subset now persists** to `audio.json` (the listbox bound raw,
  bypassing the choice-mapping that threw on its empty `choices`).
- FIX (audio/UI): `.m4a`/`.aac` recordings **play** on desktop (decode to a temp
  WAV via ffmpeg at a rate the output card supports); `file_ok` accepts compressed
  audio (WAV size-floor no longer applied to non-WAV); word navigation no longer
  crashes on a 0-byte/corrupt/missing image (`Image` always defines `base_img`,
  `scale()` guards it, `scale_image` falls back to NoImage).
- NEW (tool) — `io_put/lift.clean_lift_file`/`clean_lift_tree`: de-pollute a LIFT
  file — remove EXACT-duplicate sibling nodes (bad-merge artifacts), strip empty
  forms and empty senses (keeping the definition parent), drop a lexical-unit form
  whose lang echoes a gloss/definition lang, and REPORT near-duplicate nodes for
  hand reconciliation. Report-only unless an output path is given.

# Version 1.4.3
- Terminology: the syllable Beg+count+End slice is a **profile class** (DERIVED
  from the three confirmed primitives — not a sorted group-of-groups), renamed
  throughout the syllable code from the overloaded "macrogroup"
  (`compose_profile_class`/`parse_profile_class`/`profile_class_of_sense`/
  `profile_class_prose`/`profile_class_*_name`/`_S_profile_class`/
  `Syllables.profile_class()`/`update_S_profile_class`). Segmental macrogroups
  (= glyphs) keep their name. The profile-class key is now delimiter-free (`C2V`,
  positional parse). See ADR 0003.
- FIX (companion to the slice regression): `SliceDict.profiles()` for cvt 'S' also
  read `_profilesbysense` (confirmed-only), so a profile class of only-unprofiled
  words wasn't enumerated. Now reads the whole ps wordlist, like `senses()`.
- NEW: "Other {profile class} profile" in the syllable profile sort. Instead of
  minting a meaningless integer group (`add_int_group`, which for syllables had no
  resolution step and, if verified, wrote the integer as the word's cvprofile), it
  opens a two-page picker: page 1 lists NEW legal profiles for the class
  (generated simplest-first from the all-length-1 baseline, excluding already-used
  profiles, capped ~12); page 2 ("Other… set by hand") is a free-text field with a
  work-with-a-linguist warning and a Back button. Both validate against the class
  primitives (word-initial/final + syllable count) and sort the word into that
  real, primitive-consistent profile. See ADR 0003 / the CV-group creation-and-merging item.
- Syllable-profile verification consolidated to the `…-x-cvprofile` form as the
  single source of truth. The profile-verify no longer *also* writes redundant
  `lc=<profile>` codes into the `<macrogroup> lc verification` field (that field is
  for segmental checks); verifying/unverifying just sets/clears `…-x-cvprofile`.
- New `rebuild_syllable_profile_done`: the profile board's `done` (the `+` marks) is
  derived from LIFT on SortSyllables open (after `scrub_sorts_to_primitives` +
  `load_ps_profiles`), because `generate_status_by_annotations` skips 'S'. It uses
  the SAME membership+verification model as segmental sorting (ADR 0003): a profile
  group is the set of words with that `lc` annotation (the sort value), and the group
  is `done` iff every member is VERIFIED (its `…-x-cvprofile` matches its annotation).
  Also marks verified profile pairs `distinguished` (distinct cvprofile strings never
  merge).
- FIX (regression from this version's earlier syllable work, ADR 0003): the profile
  board and `done` had been keyed on the `cvprofilevalue` bucket while `maybesort`
  reads `groups` from the `lc` annotation — different keys. A word sorted-but-not-yet-
  verified (annotation=G, `cvprofile` empty) sat in the `'—'` bucket while G stayed in
  `done`, so `maybesort`'s `groups − done` dropped it → "all done" → the sort skipped
  the unverified word. Both `rebuild_syllable_profile_done` and the board's two
  indicators are now on the membership key. The board now follows the shared contract:
  WHITE BORDER = the class has UNSORTED words (presented to sort), `+` = that profile
  is VERIFIED (absence = to-verify) — the same meanings as the segmental board.
- FIX (companion regression, ADR 0003): the syllable slice (`SliceDict.senses` for
  cvt 'S') read `_sensesbyps`, built from `_profilesbysense` — which holds only words
  with a CONFIRMED cvprofile (`getprofileofsense` adds a word only when confirmed). So
  UNPROFILED words — the very ones syllable sorting exists to profile — were excluded
  from the board and from `maybesort`, making a wordlist with unprofiled words look
  entirely "sorted and verified" while `Sort!` just cycled the done macrogroups. 'S'
  now slices the WHOLE ps wordlist (`db.sensesbyps`), bucketed by macrogroup
  (primitives), so unprofiled words appear as unsorted and are presented to sort. (The
  code now matches the intent already documented at `getprofileofsense`.)
- Macrosort eligibility raised: a sort group is macrosortable only when VERIFIED and
  DISTINGUISHED from every verified sibling — via new shared
  `StatusDict.pending_distinctions`, which `to_distinguish` now also uses (fixing its
  latent current-slice keying bug). Stops macrosort from operating on not-yet-joined
  groups.
- Syllable profile board UI: the syllable-count column is now a narrow `Syls` header
  + number (no h-scroll to spare); profiles with <3 examples collapse to a
  `< 3 exs +(N)` / `< 3 exs (N)` summary, toggled by Show/Hide details (which now
  actually re-renders this board).
- The "Set up syllable profiles?" (Trust) window now lists its SCOPE: each affirmable
  word with its `#C/C#/syls` primitives and the profile Trust would assign (machine
  analysis CONSTRAINED to those primitives), or just a count when ≥10 — so the trust
  decision isn't made blind.
- DIAG (temporary): `DIAG-conflict` in `add_glyph_member` to catch a same-slice group
  co-located in one glyph (awaiting reproduction; remove once fixed).

# Version 1.4.2
- FIX ('Not {profile}' escape hatch — decouple from the syllable sort): clicking
  'Not {profile}' during a segmental sort used to (a) risk opening the syllable
  sort ON TOP of the still-running segmental sort, and (b) leave the check in a
  "not done" limbo. Now it DEFERS: it clears the word's confirmed profile + group,
  drops it from the live slice (`slices._profilesbysense[ps][profile]`) and the
  to-sort list (`status._sensestosort`) ad hoc — no per-click `load_ps_profiles`
  rebuild — and advances to the next word (new `_notprofile_advance` flag so
  `sortselected` doesn't read the empty selection as Exit). The missing-profiles
  offer (`offer_profile_setup`) is now the single gate: it fires at task open, on
  finishing a profile, and on 'Sort!', once per batch of newly-unsorted words
  (re-armed by the defer, not once-per-task), and NO LONGER launches the syllable
  task itself — the caller tears down the current task first, THEN opens it, so the
  two boards never coexist. 'Cancel' at the offer now continues sorting the profiled
  words instead of aborting the check.

# Version 1.4.1
- FIX (sort page scrolling): the sort ScrollingFrame snapped back to the top on
  every wheel/scrollbar movement once its content grew past one screen (regressed
  with the v1.4.0 syllable sort redesign). `_do_configure_interior` sized the
  canvas viewport — and, for the hugging sort page, the frame itself — to the
  content's FULL reqheight with no cap, so `yview()` was permanently (0,1):
  nothing lay outside the viewport, so scrolling had nowhere to go and the OS
  window clipped the over-tall canvas. Fixed by capping the viewport height at
  `self.maxheight` while leaving the scrollregion at the full content height, so
  over-tall content scrolls instead of snapping; short content still hugs (the
  v1.3.113 Other/Not-profile/Skip clip fix preserved). Only the sort page set
  `_hug_content`, so no other scroll frame was affected.

# Version 1.4.0
- MILESTONE: **Syllable sort redesign complete.** Verified end-to-end on a real
  lexicon (2026-06-30): a full sort → macrosort → glyph-naming cycle, with sort
  groups staying verified through the cycle (the original groups-invalidated bug
  is resolved in practice). Not bug-free — remaining issues are tracked separately
  (glyph-rename conflict when a default group collides with an existing glyph
  member; the conflict dialog's Retry leaving no UI) — but the redesign itself is
  done. See azt/the syllable-sort redesign item.
- FIX (Alphabet word-selection window — chart AND booklet): showed words by
  ORTHOGRAPHY (every word whose spelling contained the glyph), including words not
  actually verified into the group. Now resolves a glyph's VERIFIED members only:
  per `glyph_members` item it confines to that member's slice (ps/profile) and
  keeps senses carrying the `<check>=<group>` verification code (not the sort
  annotation), collated across the glyph's slices (`Alphabet.senses_for_glyph`).
  No orthographic fallback — if nothing resolves, the user is told precisely why
  (no sort data / no members / members unverified / verified-but-no-picture). The
  window also reaches `program` via the root toplevel, so it works from the
  booklet's `PageFrameUI` (which doesn't carry `program`) as well as the chart.
- FIX (Alphabet word-selection window): built blank then painted content slowly on
  XWayland — now builds under a "Loading…" cover and reveals the finished window
  (waitdone update()+deiconify). Added a window title; excluded syllable-prep
  bookkeeping from the "printed examples" notice (see below).
- FIX (Alphabet Chart: PDF no longer opened in the OS viewer): the post-generate
  open used `from utilities import open_file`, but `open_file` lives in
  `utilities/utilities.py` and isn't re-exported by `utilities/__init__.py`, so the
  import raised `ImportError` — swallowed by the surrounding `try/except` as a bare
  `log.warning`. The PDF wrote fine; the open call never ran. Fixed the import to
  `from utilities.utilities import open_file` in `frontend/alphabet_chart.py` and
  `backend/core/alphabet.py`. (Confirmed: PDF reopens in the OS tool.)
- FIX (Alphabet Chart "Printed chart examples" notice): the window had no title and
  dumped the syllable-prep sort bookkeeping. It now has a title (paginated as
  "(n/m)" when it spans multiple windows) and excludes the six syllable-prep keys
  `#C`, `C#`, `syls`, `#C-slice`, `C#-slice`, `syls-slice` from the per-glyph
  annotation display via a new `exclude` predicate on `Sense.annotations_to_update`
  (display-only; stored data untouched). Reuses `params.is_syllable_primitive_check`
  + suffix-strip, matching the board's `_is_syl_prep` filter.
- FIX (ScrollingFrame canvas didn't grow/shrink to re-gridded content — clipped
  rows): added a synchronous `ScrollingFrame.reflow()` (`update_idletasks()` →
  `_do_configure_interior()`) and routed every dynamic content-add site through it,
  so the canvas + scrollregion track the new content instead of relying on the
  debounced `<Configure>` reflow the canvas can starve. The `update_idletasks()` is
  required: grid()/grid_forget() defer the requested-size recompute, so reading it
  without flushing reflowed to the stale size (observed: alphabet-chart +/- columns
  and show-all/pictured-only didn't resize). Sites fixed: alphabet chart
  (reflow_chart/show_chart/select_example), alphabet comparison (image grid,
  +2-pages booklet), tone-frame drafter (status/exemplified), JoinUFgroups rows,
  sound record-button pages + example recordings, sound transcription labels + card
  settings, glyph leaderboard, and the error-log window. Webview `ScrollingFrame`
  stub got a no-op `reflow()` for backend safety. See scrollframe-reflow-viewport-trap.

# Version 1.3.115
- FIX (Alphabet Chart / Comparison: redundant task page that quit AZT on close):
  `AlphabetChart` and `AlphabetComparisonPages` inherited `Task`, whose `__init__`
  builds a generic `TaskWindow` and makes it the app main window
  (`TaskDressing.__init__`→`i_am_mainwindow`). But each task's real UI is its OWN
  window (`OrderAlphabetUI` / `PageSetupUI`), so a pointless second "main page"
  appeared and closing it propagated `on_quit(to_root=True)` → quit AZT. (The old
  `self.mainwindow = False` was dead: `on_quit` checks `ismainwindow`.) Dropped
  `Task` from both — the config window IS the task now (matching the original
  design). Each registers itself as `program.task` with `self.ui = self`, hides
  the chooser while open, and binds the window-close to `taskchooser.gettask` so
  closing returns to the chooser exactly like the Tasks/Reports button instead of
  quitting. They use nothing else from `Task` (the chart UI/back end never call
  `self.ui.*`; the chooser only reads `tasktitle`/`taskicon`).
- FIX (Alphabet Comparison crashed on open: `NameError: name '_' is not defined`):
  `frontend/alphabet_comparison.py` used the `_()` translator without importing
  it. Added `from utilities.i18n import _` (the suite-wide convention).

# Version 1.3.114
- FIX (correspondence checks were wrongly offered for sorting): `V1xV2`/`C1xC2`
  (and the other `x` correspondence checks) are a REPORTING construct — the
  cross-tab chart, which the report builds by crossing the single-axis V1/V2
  groups (`generator.docheckreport`). They are not something to ask the user to
  sort/verify by; offering them produced a nonsensical `NA` pile (e.g. 69
  two-vowel words parked as "NOT Correspondence of First Two Vowels", when
  correspondence applies to anything with two vowels). The filter that drops them
  already existed in `StatusDict.checks()` but its trigger had been commented out
  (the old `isinstance(self.task(),Sort)`) and replaced by a `no_correspondence_checks`
  kwarg that nothing passed. Re-armed it with the flag-based equivalent: when the
  live task is a sort task (`getattr(self.task(),'is_sort_task',False)`), drop `x`
  checks. Gated on the SORT task, NOT on "is a report", because reports run with
  `status.task()` unset (None) in a subprocess and must keep the `x` checks for the
  chart. Check NAMES (analysis_inputs) are unchanged — the report still needs them.
- FIX (status frame showed "working on First Vowel None"): `cvgrouplabel()`
  returned a bare `None` for x-checks / no check, and `updatecvgroup()` does
  `StringVar.set(that)` — `set(None)` renders the literal "None". When the sort
  stepped through an `x`-check the group label was set to "None" and went stale
  when it advanced to a single-axis check (V1), so a None group (= all groups)
  read as "None". Return '' instead; a real None group still reads "(All groups)".

# Version 1.3.113
- FIX (sort page clips lower rows when a group button is added mid-sort): the
  scroll content self-heals through the content frame's `<Configure>` binding →
  `ScrollingFrame._do_configure_interior`, which resized the canvas + scrollregion
  but never the scroll frame's OWN height. Only `SortButtonFrame.reflow()` set
  that, and it ran once per item in `presenttosort`. So when a new group button
  appeared during sorting (user picks "Other", a new group is created +
  `addgroupbutton`) — or when a group's example image loaded *after* that one-shot
  reflow — the content grew, the canvas/scrollregion grew, but the frame (frozen
  by `grid_propagate(0)`) stayed short and pushed Other/Not-profile/Skip off the
  viewport. Moved the content-hug into `_do_configure_interior`, gated by a new
  per-instance `_hug_content` flag that `SortButtonFrame` sets for the sort
  (item-at-a-time) page only — so every reflow path (including the `<Configure>`
  one) keeps the viewport hugging its buttons, while the macrosort verify list
  (`remove_on_click`) keeps its fixed scrolling viewport.

# Version 1.3.112
- FIX (sort page scroll frame sized right): v1.3.111 gave the scroll frame grid
  weight, which made it FILL the window (a 2-3 button page had a big empty scroll
  area). Reverted that; instead `SortButtonFrame.reflow()` sets the scroll frame's
  OWN height to the content's `reqheight` (it has `grid_propagate(0)`), so the
  viewport HUGS the buttons — not frozen-too-small (clip) and not window-filling.
  If content ever exceeds the window, the grid cell caps it and the scrollregion
  handles scrolling.

# Version 1.3.111
- FIX (sort page clip — the actual cause): the v1.3.110 `DIAG-reflow` showed the
  reflow now sizes content + scrollregion correctly (→472), but the **canvas
  viewport stayed 347** — the scroll frame (`buttonframe`) is gridded into
  `groupsFrame` row 1 with no row weight and has `grid_propagate(0)`, so its cell
  stayed frozen at an early/partial height and the viewport couldn't grow into the
  empty window space below (buttons past 347 clipped, matching "scroll window grows
  but canvas doesn't"). `build_sort_layout` now sets `groupsFrame` row-1 + column-0
  weight so the scroll frame fills the available space and the buttons show. Removed
  the `DIAG-reflow` instrumentation; kept `SortButtonFrame.reflow()` +
  `presenttosort`'s synchronous call (they correctly size content/scrollregion).

# Version 1.3.110
- DIAG (sort page clip persists, no behavior change): the 1.3.108/109 reflows still
  leave later rows clipped — and the canvas/scrollregion (not the content frame) is
  the clamp (scroll frame grows, canvas doesn't). `SortButtonFrame.reflow()` now logs
  `DIAG-reflow` before/after `_do_configure_interior`: target object, suspend state,
  content `h`/`reqh`, canvas height, and scrollregion — to show whether the reflow
  runs with a stale `reqheight` or fails to expand the canvas/scrollregion.

# Version 1.3.109
- FIX (sort page: skip/"Other"/"Not-profile" rows still clipped & unscrollable):
  the v1.3.108 reflow was DEFERRED (re-armed `_configure_interior`) and could be
  consumed mid-build with a partial height (during a slow example-image load),
  before the later rows were counted — so the content still clamped short. Added
  `SortButtonFrame.reflow()` (synchronous `_do_configure_interior`) and call it from
  `presenttosort` right after the run window's `update()`, when the full geometry is
  settled, so the content sizes to its true `reqheight`. (Confirmed it's not just
  below-the-fold: content was clipped above an empty strip with a full-height
  scrollbar = clamped, not scrollable.)

# Version 1.3.108
- FIX (sort page: 2nd+ group button + skip/OK clipped & unscrollable): the scroll
  content is a canvas-embedded frame whose reflow is driven by its `<Configure>`.
  When a reflow runs MID-BUILD (the event loop pumped during a slow example load for
  a later group — here the ~2 s compound `V1=V2` regex/image), it pins the content
  window to the partial height; subsequent buttons grow the REQUESTED height but not
  the pinned actual height, so `<Configure>` never re-fires and the content stays
  clamped to the first button (later buttons + skip clipped, and unscrollable since
  the scroll region was computed at the partial size too). `SortButtonFrame` now
  re-arms one reflow after all buttons + skip are built (flushed by the run window's
  `update()`), mirroring the verify page's `resume_configure`. Diagnosed via the
  v1.3.107 `DIAG-sortbtn` dump (`content h=126, reqh=472`), now removed. Why it
  didn't bite before: fast builds reflow only after everything's in, and the verify
  page already batches with suspend/resume — only a slow mid-build pump triggers it.

# Version 1.3.107
- DIAG (sort page partial render, no behavior change): the v1.3.106 drained `update()`
  did NOT fix the missing 2nd group button + skip/OK, so it's layout, not paint-flush.
  Added a temporary `DIAG-sortbtn` dump in `presenttosort` logging each group
  button's mapped state + geometry, the skip frame's, and the scroll content height —
  to tell apart not-built / zero-size / unmapped / off-screen / scrollregion-clip.

# Version 1.3.106
- FIX (sort page partial render: 2nd group button + skip/OK don't draw, sort
  un-completable): `presenttosort` revealed the run window with `update_idletasks()`,
  which on XWayland leaves the just-mapped window's paint/`<Configure>` backlog
  un-flushed — so later group buttons and the skip/OK row didn't paint and the
  scroll region could stay stale and clip them. Switched to a drained `update()`
  (wrapped, like the verify page's `build_verify_layout` commit), which processes the
  backlog so the whole page paints. Not new wedge-chasing — it applies the existing
  verify-page render fix to the sort page, which had been missed.

# Version 1.3.105
- FIX (`KeyError: '#C'` crash on form update after sorting): `updateformtoannotations`
  (lexicon.py) iterated EVERY annotation and fed each to `rxdict.update`, including
  the syllable-prep primitives (`#C`, `C#`, `syls`) and the profile check (`lc`),
  which have no position regex in `rxdict.rx` → `self.rx['#C']` KeyError, killing
  `updateformsallchecks` mid-generator (seen via the macrosort form-update pass).
  Form updates apply only to SEGMENTAL checks; `do_not_do_these` now skips any check
  whose `=`-parts aren't all present in `rxdict.rx`.

# Version 1.3.104
- FIX ("go back and join" offered no pair to join): after the user intentionally
  un-distinguished a glyph to join it, `maybesort` immediately called
  `predistinguish`, which re-distinguishes "trivially distinct" single-member glyph
  pairs (deciding off the SORT-GROUP-level `status.isdistinguished`, which the
  glyph-level un-distinguish doesn't clear) — so the very pair the user asked to join
  was dropped from the join page. Now a one-shot `_skip_predistinguish_once` flag,
  set by both go-back paths (`name_new_glyphs` go-back and `redo_joinglyphs`), makes
  `maybesort` skip `predistinguish` for that single pass. Normal runs still
  predistinguish as before. (Two paths: predistinguish on normal run; don't when we
  just intentionally un-distinguished.)

# Version 1.3.103
- FIX (groups-unverified root cause): the segmental sort slice (`_profilesbysense`,
  via `getprofileofsense`) was built from the MACHINE analysis constrained to
  primitives, while the status slice (`sensesbyps_profile`/`verified_groups`) used the
  confirmed `cvprofile` data form — two indices that disagreed, so a word could be
  sorted in CVC but invisible to verification. Now `getprofileofsense` files each
  sense under its **confirmed `cvprofile` …-x-cvprofile form** (the trusted profile),
  matching the status slice. A word with no confirmed profile is left OUT of segmental
  slicing (it still gets syllable-prep'd to acquire one).
- NEW (on every load): `ProfileAnalyzer.scrub_sorts_to_primitives()` enforces the
  sort/verification distinction: (1) never auto-adds a missing `lc` profile-sort
  annotation; (2) constrains an ILLEGAL `lc` annotation to the confirmed primitives
  and rewrites it (the sort must be legal); (3) if the now-legal sort no longer
  matches the confirmed `cvprofile` form, CLEARS that cvprofile verification (the word
  drops out of segmental sorting → the profile-setup trigger fires for manual/trust
  re-set). The `'<profile> lc verification'` segmental fields (context-tagged by
  profile) are untouched. Self-healing and a no-op once data is consistent.
- FIX ("Go back and join" on the New Letter page did nothing → "not done" warning):
  the inline `name_new_glyphs` built `GlyphTranscribeHelper` with no `on_go_back`, so
  the button just closed the window. Now wires it: the flagged glyph is
  un-distinguished and `name_new_glyphs` returns True so `warnorcontinue` restarts
  `maybesort` onto the join-glyphs step (which precedes naming) — same effect as
  `redo_joinglyphs`, without a nested `maybesort`.

# Version 1.3.102
- FIX (New Letter page stuck on "Give a name!"): regression in `EntryField.__init__`
  (ui_tkinter.py). `reserve_kwargs` pops the caller's `textvariable` into
  `self.textvariable`, but the next line re-defaulted from `kwargs` (now empty) and
  always injected a THROWAWAY `StringVar`; `TextBase.__init__` then adopted the
  throwaway, so the visible Entry bound to it instead of the caller's var. Typing
  updated the throwaway, the caller's write-trace never fired, and `GlyphTranscribe`'s
  `updateform` never re-ran — leaving OK greyed with "Give a name!" even with text in
  the field. Now re-injects `self.textvariable` (the caller's var), defaulting to a
  fresh one only when none was passed. (This is the same class of bug the in-code
  comment at EntryField says was fixed before; it had regressed.)

# Version 1.3.101
- DIAG (groups-unverified, no behavior change): widened the `DIAG-done write` line
  (sorting_engine.updatestatuslift) to fire for EVERY verify write, not just
  digit-named groups, and to log the group NAME + its python TYPE, the profile, and
  the add/remove values. Reason: in the 2026-06-27 reload-only log, `grep DIAG-done
  write` and `grep update REMOVE` were both empty — so nothing was explicitly
  un-verified (poss. 4b out), and no integer-group code was written there. The empty
  write grep also hints the verified group may not be digit-named at write time
  (glyph/int name flip), which the old isdigit() gate hid. Now any verify is
  captured with its exact name/type/targets.

# Version 1.3.100
- DIAG (groups-unverified, no behavior change): exhaustive `DIAG-done` tracing of the
  full verify→done lifecycle for INTEGER (still-unnamed) groups in the active ps, to
  decide between the four possibilities for why a verified group ('2'/'3') reads as
  unverified. One `grep DIAG-done` now covers all four:
  - **write** (`updatestatuslift`, sorting_engine.py): `DIAG-done write check=g ->
    coding N/M inslice senses: [...] (full group [...])` — exactly which senses got
    the code written (poss. 1 root: was it ever written, or did
    getsensesincheckgroup/inslice miss members?).
  - **read** (`verified_groups_by_ps_profile`, io_put/lift.py): `DIAG-done read
    ps/profile check=g verified=? test='check=g' members=[(id, codes, present?), …]`
    — every member's LIFT verification codes + the exact membership test. Tells
    "no code in LIFT" (poss. 1) from "code present but == misses it" (poss. 2).
  - **build** (`generate_status_by_annotations`, settings/__init__.py): `DIAG-done
    full-reload SET … done=… verified=… groups=… NOT-done=… verified-but-not-in-
    groups=…` — whether a read-verified group is dropped by `verified ∩ groups`
    (poss. 3).
  - **remove** (`cull` DROP, `update` REMOVE, analysis.py) — already in place (poss.
    4); plus a `status.group` NON-STR tripwire.
  Groups are tiny (≈3 and ≈8 words) so member lists are dumped in full. Strip all
  `DIAG-done`/`DIAG-join-verify` once the cause is fixed.

# Version 1.3.99
- FIX (groups-unverified, str/int group hazard): `getsensesingroup` — the member
  lookup the VERIFY uses to write `<check>=<group>` codes — compared the LIFT
  annotation (always a str) to the raw `group` with no str cast, in all three
  variants (Segments lexicon.py:413, Tone :1813, Syllables :1851). The sibling
  example/display path (`analysis.py:217`) and the glyph path (`alphabet.py:412`)
  already cast `str(group)` with explicit "in case an int() group gets through"
  comments — so integer groups are known to leak. If a default integer group (e.g.
  '3') reached the verify as an int, `"3"==3` is False → the verify coded ZERO
  members → the macrosort transition's full reload
  (`renew_items_tomacrosort`→`refresh_items`→`reloadstatusdata`) then recomputed the
  group as NOT verified, re-asking the user to verify it. Now all three lookups cast
  `str(group)`, matching the guarded siblings.
- DIAG (temporary): tripwire at the `status.group` setter logs `DIAG-done group()
  set to NON-STR` if a non-str/non-None group is ever assigned, to confirm on the
  next repro whether ints actually leak into the group channel (and from where).

# Version 1.3.98
- DIAG (groups-unverified, no behavior change): added three tagged `DIAG-done` log
  lines at the ONLY three places the per-check `done` list can shrink, to pinpoint
  where verified integer groups (e.g. V1 '2'/'3') lose their done status during an
  unrelated macrosort glyph-verify cycle:
  - `StatusDict.update` — explicit un-verify (`verified=False` removal).
  - `StatusDict.cull` — groups intersected out of done (done entry with no group).
  - `generate_status_by_annotations` — the FULL reload recomputing done from LIFT
    per (ps,profile,check).
  NOTE: `verified_groups_by_ps_profile` is correctly **per-(ps,profile) slice** —
  it requires every member of a group to be coded *within that slice only*, with no
  cross-slice dependency (groups in different slices relate only via a shared
  glyph). `updatestatuslift`'s `slices.inslice` write is at the same granularity, so
  the drop is NOT a cross-profile coding gap. Within one slice, a group leaves
  `done` only if (a) a member was sorted in / re-annotated so its annotation puts it
  in the group but it carries no `<check>=<group>` code, (b) an explicit
  `update(verified=False)`, or (c) the cull (but the repro had '2','3' still in
  `groups`, ruling cull out). The DIAG lines name which on the next repro before any
  fix lands. See groups-invalidated-after-join note.

# Version 1.3.97
- FIX (run-window-never-deiconifies, 3rd recurrence of this class): a kiosk run
  window created withdrawn by `getrunwindow()` is only revealed if something later
  (a) calls `runwindow.wait(..., thenshow=True)` — which only `getrunwindow(msg=...)`
  does — or (b) calls `runwindow.deiconify()` explicitly. Reveal-via-`waitdone()`
  silently no-ops when the underlying wait is inactive or was opened on a withdrawn
  parent (`showafterwait` is False). Fixed three sites:
  - **macrosort (letter-group) verify** (`sort_ui.build_verify_layout`): relied on
    `runwindow.waitdone()`, but `SortButtonFrame` builds behind its own
    `with task.waiting()` opened on the withdrawn TaskWindow, so that wait is gone
    (and never targeted the run window) by the time we reach the reveal. Now
    deiconifies explicitly, matching the sort path (`presenttosort`).
  - **`name_new_glyphs` / glyph rename** (`transcribe_glyph.makewindow`):
    `getrunwindow(title=…)` with no msg, no wait opened during the build, and the
    upstream reload-wait already closed — so `waitdone()` was a no-op and the page
    stayed hidden while `wait_window()` blocked on it. Now deiconifies explicitly.
  - **ad-hoc/search report** (`generator.getresults`): `getrunwindow()` (no msg)
    then `runwindow.wait()` without `thenshow` → `showafterwait` False → the results
    window never showed. Now passes `thenshow=True` so `waitdone()` reveals it.

# Version 1.3.96
- "Trust" (affirm) now also runs `reconcile_profiles_to_primitives` — so taking
  the trust action both fills holes (affirm) and repairs existing trusted
  profiles (constrains primitive-violating ones and realigns drifted `lc`
  annotations). Idempotent on clean data.
- KNOWN ISSUE (deferred): groups are still being invalidated/unverified beyond
  what the join fix addressed. To be investigated after a clean re-sort; see the
  groups-invalidated note. Prime suspect: the per-slice reload
  (`reloadstatusdatabycvtpsprofile`) deriving group names differently than the
  full reload (`generate_status_by_annotations`) — earlier DIAG showed group
  names flipping glyph (ɩ/ɑj) ↔ integer (2/3) between post-cull and maybesort,
  dropping verified groups. `DIAG-join-verify` instrumentation left in place.

# Version 1.3.95
- Affirm/reconcile now keep the profile-sort annotation aligned with the trusted
  profile. Writing the plain …-x-cvprofile alone left the `lc` annotation showing
  the old machine value (e.g. plain `CCVC` but `lc`=`CCVCV`) — which misreads as
  "last sorted into CCVCV" and would trip the normal group/done unverify. New
  `_set_trusted_profile` writes BOTH the plain DATA and the `name=ftype` ('lc')
  annotation together, used by affirm and reconcile. `reconcile` also now repairs
  annotation drift even when the plain profile is already correct (so it fixes
  knife's stale `lc`=`CCVCV` left by the old raw affirm, which only touched the
  plain form).

# Version 1.3.94
- Principled human-vs-machine form selection via a `machine` kwarg, replacing the
  1.3.91 point-fix. `machine` now threads `fieldvalue → textvaluebylang →
  getlang`, and `getlang` resolves tone/cvprofile form-langs from
  `(analang, machine)` via `tonelangname`/`profilelang` — moved AHEAD of the
  single-form short-circuit, so the lang is determined by intent, never by
  whichever form happens to exist. This structurally kills the cvprofile
  plain-vs-`_MT` bug (a missing plain form no longer makes a plain read return the
  machine value) and sets tone up the same way for human-vs-machine transcription.
  `cvprofilevalue(…, machine=False)` is now the single reader; `cvprofilemachine
  value` and the tone readers (`uftonevalue`, `Example.tonevalue`) are thin
  pass-throughs of `machine`. Supersedes the 1.3.91 explicit lang-pin and the
  1.3.93 single-form docstrings for cvprofile/tone.

# Version 1.3.93
- Docstrings: marked `cvprofileuservalue` as UNUSED, and annotated every no-lang
  `fieldvalue` caller that's currently safe only because its field is single-form
  (`locationvalue`, `Example.tonevalue`, `uftonevalue`, `verificationtextvalue`)
  with a note to pin the lang if that field ever gains a second form-lang — so
  the cvprofile-style "wrong form returned" trap is noticed before it bites.

# Version 1.3.92
- Fixed `uftonevalue` never persisting a set: it called `fieldvalue('tone',value)`,
  passing `value` positionally into the `lang` parameter — so a write was treated
  as a lang lookup and the value was never stored. Now passes `value=value` (tone
  is single-form, so no lang needed).

# Version 1.3.91
- Fixed `cvprofilevalue` leaking the machine value. It called `fieldvalue` with
  NO lang; `fieldvalue→getlang` then falls back to the field's single remaining
  form. Since `cvprofile_lc` now carries TWO forms (plain `…-x-cvprofile` +
  machine `…-x-cvprofile_MT`), a word with only the `_MT` form (no confirmed
  profile) had `cvprofilevalue()` return the MACHINE value — so unprofiled words
  looked profiled: the "set up profiles?" trigger never fired for them, affirm's
  `!= m` guard skipped them, and segmental/tone sorts read raw machine as
  confirmed. `cvprofilevalue` now pins the plain lang (`profilelang(analang)`),
  mirroring `cvprofilemachinevalue`. (This is why deleting the plain form by hand
  didn't re-arm the trigger — the lone `_MT` form was answered instead.)

# Version 1.3.90
- Affirm now FILLS HOLES ONLY: it skips any sense that already has a plain
  profile, so it can never clobber hand-verified good data (previously it
  rewrote any sense whose profile differed from the constrained machine value).
- Added `ProfileAnalyzer.reconcile_profiles_to_primitives()` — the deliberate
  repair path that DOES touch existing profiles, but only to constrain ones that
  *violate* their verified #C/C#/syls (a no-op on already-consistent profiles, so
  good data is untouched). Use it once to clean up the bad profiles the old
  raw-copy affirm wrote (e.g. `CCVCV` on a C#=C/syls=1 word → `CCVC`). Not yet
  wired to a menu/trigger — invocation TBD with the user.

# Version 1.3.89
- "Use the machine analysis as profiles" (affirm) now RESPECTS verified syllable
  sorting. It copied the raw `…-x-cvprofile_MT` into the plain form, overriding a
  partly-done syllable sort — e.g. machine `CCVCV` (2 syls, V-final) on a word
  already verified `C#=C, syls=1`, leaving a plain profile that conflicts with the
  primitives AND with how the presort/SliceDict already groups the word (`CCVC`).
  Affirm now writes `constrain_presort_profile(...)` — the machine profile
  reconciled to the word's confirmed `#C/C#/syls` (no verified primitives → no-op
  → raw machine, as before). NOTE: this corrects FUTURE affirms; words already
  affirmed to a conflicting profile aren't auto-repaired (affirm won't re-trigger
  once they have a profile) — a one-time reconcile sweep can be added if wanted.

# Version 1.3.88
- `DIAG-join-verify NOTDONE` logging is now scoped to the CURRENT ps (passed as
  `log_ps` from `generate_status_by_annotations`). Other parts of speech are
  uncoded simply because no work has happened there, so they flooded the log with
  irrelevant empty-code lines (which also misled the earlier diagnosis). The
  `done`-from-LIFT computation still covers all ps; only the log is scoped.

# Version 1.3.87
- Fixed the greedy unverify behind "joining one group unverifies another".
  `updatestatuslift` computed `senses` via `getsensesincheckgroup()` with NO
  args, so it always targeted the CURRENT `status.group()` — ignoring the
  `check`/`group` it was actually told to (un)verify. So join's
  `updatestatus(group=lpr[1], verified=False)` stripped the `check=*` verification
  code off whatever group happened to be current (an unrelated, already-verified
  group) instead of the joined one. Now passes `check`/`group` through, so it
  (un)verifies exactly the intended group. (Normal verify is unchanged: there the
  intended group already IS the current one.) This bug had been stripping the
  verification code off an unrelated group on every join — the source of "join
  unverifies y."

# Version 1.3.86
- Fixed macrosort crash `AttributeError: 'ScrollingFrame' object has no attribute
  'updatecounts'`. In `sortselected`, the macrosort `recurring_conflicts` branch
  calls `sort_on_group_by_item`, which redirects via a nested `runcheck`/
  `maybesort` that rebuilds the display — then returned None, so the outer
  `sort()` loop kept going and called `updatecounts()` on the stale buttonframe
  the rebuild left behind. It now returns truthy so the outer loop bails (its
  `if r: return`), matching the other restart paths.
- Broadened the `DIAG-join-verify` diagnostic from PARTIAL-only to NOTDONE (any
  group with members not fully coded), logging the uncoded members and the codes
  they carry — to distinguish a real data gap from a code-on-wrong-member
  scramble. (Empty `grep PARTIAL` showed the dropping groups are FULLY uncoded.)

# Version 1.3.85
- TEMPORARY diagnostic: `verified_groups_by_ps_profile` now logs `DIAG-join-verify
  … PARTIAL` for any group whose members are split (some carry the
  `<check>=<group>` code, some don't) — naming the uncoded sense ids and the codes
  they DO carry. Pinpoints whether a group dropping out of `done` is correct (a
  word sorted in after verify, or codes on the wrong members) or a recompute bug.
  To be removed with the rest of the `DIAG-join-verify` instrumentation.

# Version 1.3.84
- Fix: a join no longer leaves *unrelated* groups needing re-verification. Root
  cause: `done` (group verified as a whole) was a cached value in the status
  file, and the full reload a join triggers mishandled it. `done` is now COMPUTED
  from LIFT on reload (option A): a group is verified iff it has members and every
  member carries its `<check>=<group>` verification code — exactly what a
  group-verify writes and a plain sort omits. New `db.verified_groups_by_ps_profile`;
  `generate_status_by_annotations` sets each segmental (V/C) node's `done` from it.
  Self-healing, so verified state can't go stale. Scope: segmental only —
  syllable-prep ('S') `done` is per-slice and left to the prep driver; tone still
  uses the cached `done` (its membership isn't in the 'lc' annotations this reads).
- Note: `done` is still cached in the status file and loaded at boot (consistent,
  since it's written alongside the LIFT codes); fully dropping it from the file
  (the "file holds only `distinguished`" endpoint) is a follow-up.

# Version 1.3.83
- TEMPORARY diagnostic logging (`DIAG-join-verify`) to trace how a group's
  verified (`done`) state moves through a join: logged at join start, after the
  reload (pre-cull, in updatebygroupsense), post-cull (join_pair_done), and where
  maybesort computes groups-to-verify. For diagnosing groups becoming unverified
  after an unrelated join. To be removed once the `done`-from-LIFT fix lands.

# Version 1.3.82
- Join page never appeared (and the app wedged in wait_window): `getrunwindow`
  creates the kiosk run window WITHDRAWN, and `join` only called `waitdone()` —
  a no-op when no wait dialog was active (its getrunwindow had no msg) — with the
  actual `deiconify()` commented out. So `wait_window` blocked on a window the
  user could never see or dismiss. `join` now reveals the run window each pair
  (waitdone → deiconify → update_idletasks), mirroring sort's `presenttosort`.

# Version 1.3.81
- The "set up profiles?" trigger now counts only words that affirming/sorting
  could actually profile: no confirmed profile yet AND a real (non-Invalid,
  non-empty) machine analysis to affirm. Words with no/Invalid machine analysis
  can never be affirmed, so they no longer keep the prompt alive forever — once
  "Trust" is taken (and now persisted, 1.3.80), the prompt is fully silenced.
  Trade-off: those few unprofilable words will silently not be sorted.

# Version 1.3.80
- "Use the machine analysis as profiles" (affirm) now PERSISTS: it set each
  sense's plain …-x-cvprofile in memory but never wrote the LIFT, so a restart
  re-read the file without the profiles and the "set up profiles?" trigger fired
  again. `affirm_machine_profiles` now calls `maybewrite(definitely=True)` after
  copying the machine forms. (Words with no/Invalid machine analysis still can't
  be affirmed — nothing to copy — so any such words remain unprofiled.)

# Version 1.3.79
- Real fix for the segment-board blank rows: the board was showing the syllable-
  PREP checks (#C/C#/syls, stored with a '-slice' suffix by older builds) as
  columns. A profile that has been syllable-sorted carries those nodes WITH
  groups but has no segmental data, so it drew a row of empty (irrelevant)
  columns. `makeprogresstable` now drops syllable-prep checks from a
  segmental/tone board's columns, and `hasboarddata` only counts data in checks
  the board actually shows (`self.checks`) — so a profile that's only been
  syllable-sorted no longer appears. (Supersedes the 1.3.75/76 heuristic, which
  counted those leftover groups as data.)

# Version 1.3.78
- "Set up syllable profiles?" window now builds withdrawn and is deiconified once
  composed (update_idletasks → deiconify → lift), instead of mapping empty and
  reflowing — fixes the slow/mis-placed appearance.

# Version 1.3.77
- NA ("not applicable") is no longer offered as a selectable group: the group
  picker (`_getgroup`) filtered every other surface but listed NA as a button.
  NA stays in the grouping/verification machinery but is never presented AS a
  group — not in the picker buttons, the sort-into buttons (already filtered),
  or the status board (1.3.75/1.3.76). NA collects words from two sources: the
  presort remainder of an `=` check (e.g. a V1≠V2 word under a V1=V2 check) and
  user-skipped items (taboo/unknown/etc., any check). It is verified exactly
  ONCE, explicitly, in the presort (`lexicon.py:177–179`) — where the pile is
  offered for removal → resort and then marked needn't-redo — and is NOT returned
  by the normal verify loop (`groups(toverify=True)`).

# Version 1.3.76
- Segment progress board: dropped the "always show the current profile" carve-out
  from 1.3.75 — no row is shown for a profile with no real data, period; it
  appears once it has a real (non-NA) group. (`NA` is the presort's
  unmatched/unsorted remainder bucket — and also where user "skip" files a word —
  so an NA-only profile has nothing sorted.) Made the current-profile cell
  highlight defensive (`_cells.get`) so an unlisted current profile no longer
  KeyErrors.

# Version 1.3.75
- Fixed `NameError: name 'Options' is not defined` crashing the Segment
  Interpretation page (`setSdistinctions`). `Options` (the grid-position helper)
  was stranded in `main.py` after the method was refactored into `ui_shell.py`,
  which can't import from `main` (circular). Moved it to `utilities/utilities.py`
  (alongside `Object`), where `ui_shell` already gets it via `import *`.
- Segment progress board no longer shows empty rows: a profile is listed only if
  it has real sorted/verified data (a non-NA group, or a verified group) in some
  check — profiles holding only NA / to-sort placeholders (which render as blank
  cells) are skipped. The current profile is always shown so the user can see
  where they are. (Complements 1.3.73's cull, which drops member-less profile
  nodes; this hides member-ful but as-yet-unworked ones from the board.)

# Version 1.3.74
- Syllable-profile offer is now resolved BEFORE the segmental/tone sort board
  appears, instead of popping over it. On a normal open, SortS/SortV/SortC/SortT
  stay withdrawn until the "Set up syllable profiles?" prompt is answered; the
  board is only deiconified once the user affirms / cancels / has profiles
  already. If the user chooses "Sort syllable profiles first," that task opens
  and this still-hidden board is torn down (new `TaskBase._dismiss_unshown`)
  rather than left behind the new task. Resume re-entries (redo_glyph /
  sort_immediately) are unaffected — they show immediately as before.

# Version 1.3.73
- Turned `PROFILE_CONSTRAINT['force_resort']` OFF (testing flag; also inert since
  the plain-form flip).
- `StatusDict.cull` now also drops a profile status node when NO sense currently
  carries that profile (membership of any kind — not "sorted"/"verified"), so the
  residue force_resort/the constraint wrote for machine-computed profiles is swept
  out of data.json as normal maintenance (cull runs from maybeboard). Scoped to
  segmental cvts (profile = CV profile, tracked in `db.ps_profiles`); 'S'
  macrogroups/sentinels and not-yet-computed ps are left alone.

# Version 1.3.72
- Design docs for the record → bulk-ASR → select rework: ADR 0002 (storage
  schema — ASR drafts as repo-keyed annotations on the -x-audio form, md5
  staleness) and the ASR bulk-transcription design (three-stage
  architecture, two-pathway loop, CPU timing ~11 h/1700 files × 20 langs,
  phased plan). No code changes.

# Version 1.3.71
- Segment status board no longer shows empty/no-data rows: it now lists only
  profiles present in `db.ps_profiles` (confirmed/affirmed, empty-excluded),
  rather than every machine-computed profile from `slices.profiles()` — which is
  where force_resort/machine residue was coming through.
- The affirm/sort warning now fires when the segmental/tone sort page OPENS (via
  `after()` in SortS/SortT `__init__`), not only on 'Sort!' — `offer_profile_setup`
  returns the choice (and refreshes the board on affirm); the runcheck call is now
  just a guarded fallback.

# Version 1.3.70 (superseded within this session — see 1.3.71)
- Fixed the segment status board listing no-data profiles after the plain-form
  flip: `slicebyps_profile`/`get_ps_profiles` now exclude empty/Invalid profiles,
  so only profiles that actually have confirmed/affirmed data are sliced and
  listed (words with no profile yet aren't bucketed under an empty profile).
- Fixed the affirm/sort trigger not firing: it now fires when ANY word in the ps
  lacks a profile (not only when there are none at all), asked once per task open
  — so opening a segmental/tone sort with unfinished profiles offers affirm /
  go-to-SortSyllables / cancel.

# Version 1.3.69
- Moved the "Not {profile}" escape hatch from under the word into the CHOICE list
  on the one-word sort page — after "Other {check}", before "Skip this item"
  (`getanotherskip`). Unverifies the presented word's CV profile and advances;
  `unverify_profile` now also rebuilds the ps-profile slices so the word drops out.
  Segmental/tone profile sorts only (the syllable Task-2 keeps its macrogroup escape).

# Version 1.3.68
- "Not {profile}" escape hatch on the one-word sort page: a button that unverifies
  the presented word's CV profile (clears the plain …-x-cvprofile and the profile
  sort-group annotation) and advances, so a misplaced word drops out of its
  presorted profile and is re-derived on the next presort. (`_reject_profile` /
  `unverify_profile`; button added in `build_present_sense`.)
- Trigger when a segmental/tone sort opens with no syllable-profile data for the
  ps: offers "Use the machine analysis as profiles" (→ affirm_machine_profiles),
  "Sort syllable profiles first" (→ open SortSyllables), or Cancel — with a note
  that words lacking a syllable profile won't be sorted for anything else either.
  (`Sort._maybe_offer_profile_setup` + `sort_ui.offer_profile_setup`.)

# Version 1.3.67
- Flipped the plain …-x-cvprofile form to confirmed/affirmed-ONLY: `getprofileofsense`
  no longer auto-seeds it from the machine guess. It's the profile DATA the
  segmental/tone sorts read, and is now written only by a syllable-profile verify
  or by `affirm_machine_profiles`. (force_resort no longer affects it — now inert.)
- Wired the syllable-profile verify to the plain form: `updatestatuslift`, when the
  check is the ftype (the profile sort, not a #C/C#/syls primitive), sets each
  verified word's plain …-x-cvprofile to its CV profile group, and clears it on
  unverify — so confirmed profiles populate the data segmental reads, and an
  unverify ('Not {profile}', coming next) removes it.

# Version 1.3.66
- `…-x-cvprofile_MT` now holds the STRAIGHT machine CV analysis, irrespective of
  constraints (per the agreed model): `getprofileofsense` stores the raw profile
  in `_MT` and keeps the constrained value only for the presort/data form.
- New `ProfileAnalyzer.affirm_machine_profiles()`: copies each sense's `_MT`
  (machine analysis) into the plain `…-x-cvprofile` form (the profile DATA the
  segmental/tone sorts read) and rebuilds the ps-profile slices — so languages
  where syllable-profile sorting isn't worth it can accept the machine analysis
  wholesale and move straight to segmental/tone sorts. (Trigger to offer this on
  opening a segmental/tone sort without syllable profiles is the next step.)

# Version 1.3.65
- Syllable-prep seeding now runs at LIFT LOAD, not only on 'Sort!'. The per-sense
  seeding rule was extracted to `params.seed_sense_primitives` (single source,
  used by both the prep-task presort and the new load pass, so they can't drift),
  and `ProfileAnalyzer.run` calls it for every sense after profiles are computed —
  then rebuilds the syllable-prep slice node. So `syllable_prep_complete` reflects
  reality at load: a word that became analyzable but was stranded without a syls
  count (e.g. 'always') gets it on load, keeps prep open, and the 3D board only
  appears when prep is genuinely complete — no Sort! press required. Gated to
  databases where prep has started (any word has a #C primitive); pristine DBs are
  untouched. `presortgroups` refactored onto the shared seeder (dropped the
  one-time 1.3.21 vowel-initial DIAG; kept the seeded/defaulted/backfilled tally).

# Version 1.3.64
- Fixed words stuck with syls=None (no syllable count) even after their profile
  became analyzable. `presortgroups` seeds #C/C#/syls together only on first
  encounter with a valid profile; a word first seen with an empty/Invalid profile
  was defaulted #C=C/C#=C WITHOUT syls, and the idempotent "#C already set" guard
  then skipped it forever — so the "handled when analyzable" promise never fired,
  and the word, being in no syls group, never blocked syllable_prep_complete (the
  3D board showed while it was never sorted for syllables). The already-bucketed
  branch now seeds syls (and the profile annotation) when it's missing and the
  profile is analyzable (confirmed profile, falling back to the machine value);
  logs how many words it rescued.

# Version 1.3.63
- Reworked the syllable-profile presort constraint: SYLLABLES FIRST, then edges
  (the old version trimmed edges first and could delete a syllable's vowel —
  e.g. CCCVCCCV → CCCVCCC, dropping it from 2 syllables to 1).
  1. Syllable count: a profile's count is ambiguous between its vowel-SEQUENCE
     count (VV=1) and its INDIVIDUAL-vowel count (VV=2); if `syls` is in that
     range the vowels are left alone, else vowel runs are removed (over-count) or
     added (under-count), preferring an edge run whose removal/addition also fixes
     that edge's C/V constraint (one move, two fixes).
  2. Edges: add/remove CONSONANTS only — never delete a syllable's vowel just to
     fix an edge.
  3. Fallback: if still inconsistent, emit 'CV' per syllable (+final C if C#=C,
     −initial C if #C=V) — guaranteed consistent; logged as a fallback.
  `constrain_profile` now returns {profile, changed, fallback, valid} and never
  (by construction) emits a profile that violates the constraints; a validity
  check logs an error if one somehow does (once per input profile).
- Logging: conversions and invalid-result errors once per INPUT profile; syls=None
  (confirmed #C/C# but no verified count — a data anomaly) logged once per sense id.

# Version 1.3.62
- 3D syllable board cells now follow the segment-group board's conventions
  instead of invented ones: profiles shown as "profile (count)" (not "profile
  ×n"), each marked with a trailing "+" when that profile group is verified
  (same as `g+='+'` in makeprogresstable). Dropped the cell-level "✓" prefix and
  the arbitrary 6-line cap; the macrogroup keeps its "work remains" border.

# Version 1.3.61
- TESTING: `PROFILE_CONSTRAINT['force_resort']` flipped ON so the profile
  constraint re-applies to already-(pre)sorted words. This overwrites confirmed
  sort data — flip back to False before saving over good data.

# Version 1.3.60
- Syllable presort now reconciles a machine CV profile with the word's CONFIRMED
  primitives, so an analysis that contradicts what the user verified (e.g. 'CVCV'
  for a confirmed C_1_C word) is constrained to fit ('CVCV' → 'CVC'). New
  `params.constrain_profile` (segment-aware, so length/tone modifiers ride their
  base segment): trims leading segments to the confirmed #C type, trailing to the
  confirmed C# type; syllable-count enforcement is a documented OFF-by-default
  hook (interior vowel-run reduction is ambiguous; edge-trim handles the common
  over-count). Highly configurable via `params.PROFILE_CONSTRAINT`. Applied in
  `ProfileAnalyzer.getprofileofsense` (no-op until primitives are verified);
  logs each DISTINCT conversion once ('CVCV → CVC' once, however many words).
- 3D syllable progress board cells now show the actual profiles with counts
  (most common first, capped with the full breakdown + total in the tooltip),
  instead of just the macrogroup total. '—' marks not-yet-presorted words.
- TESTING flag `PROFILE_CONSTRAINT['force_resort']` (default off): re-applies the
  constraint to already-(pre)sorted words so its effect is visible on existing
  data. It overwrites confirmed sort data — logs a warning when on; don't save.

# Version 1.3.59
- Fixed a crash on the syllable Task-1 → Task-2 board transition:
  `_measure_siblings` (window-sizing) iterated the window's children and called
  `grid_info()` on each, but the "All the syllable groups are checked!"
  ErrorNotice is a Toplevel child (no `grid_info`). It's now skipped via the
  existing sibling-skip condition (`isinstance(sib, Toplevel)`), like other
  non-gridded siblings.

# Version 1.3.58
- Syllable-count chooser word highlight, take 4 (the one that should show): the
  background recolour was a no-op because several themes set activebackground ==
  background. Switched to the button's focus-highlight BORDER (highlightthickness
  + highlightbackground, the prep board's proven mechanism) in the theme accent
  ('highlight') colour, restored on Cancel.

# Version 1.3.57
- Syllable-count chooser word highlight, take 3: recolour the verify BUTTON's
  background to its active colour (matching the status-table `activate_cell`),
  not the wrapper frame's border (which didn't render). Added an
  `update_idletasks()` flush so the recolour is painted before the modal chooser
  takes the event loop — the likely reason the earlier button attempt showed
  nothing. Restored on Cancel; Shorter/Longer destroy the button.

# Version 1.3.56
- Syllable-count chooser placement now estimates the Shorter/Longer offset from
  the buttons' REQUESTED widths while still withdrawn (no off-screen park — that
  was visible at the screen edge on some WMs, and no mapping before positioning).
  Buttons pack left in adjacent columns, so their centre-midpoint is (3*sw+lw)/4
  (or lw/2 when only 'Longer' exists). The window is mapped once, already in
  place. Ignores the few-px frame border (an estimate). Falls back to the pointer
  position if measuring fails.

# Version 1.3.55
- Syllable-count chooser now APPEARS in its final spot instead of being drawn at
  the WM default position and visibly jumping. It's created withdrawn, parked
  off-screen (mapped but invisible) just long enough to measure the Shorter/Longer
  button geometry, then mapped at the computed position. Falls back to the pointer
  position (and is always deiconified) if measuring fails, so it can't get stuck
  hidden.

# Version 1.3.54
- Status pane now distinguishes the syllable prep primitives. `cvcheckname` keyed
  the check name on ftype, but #C/C#/syls share one ftype ('lc'), so all three
  read identically. New `params.syllable_check_name` names the actual primitive
  ("word-initial sounds" / "word-final sounds" / "syllable counts"), used by
  `cvcheckname` when on a syllable primitive (Task-2 profile sort still uses the
  ftype name). The group line (`cvgrouplabel`) now shows the human group name for
  syllable prep ("= consonant initial", "= 2 syllables") instead of the bare code.

# Version 1.3.53
- Syllable-count chooser reference, take 2: the active-colour highlight (1.3.49)
  recoloured the button's BACKGROUND, which is invisible behind the word's
  illustration (compound image). Now it borders the word's wrapper FRAME
  (highlightthickness/highlightbackground) — visible around the picture — and
  restores it on Cancel. (ui.Button is a real tkinter.Button, so it honours
  background/activebackground; the colour was just occluded by the image.)
- The chooser is now positioned so the pointer lands BETWEEN the Shorter and
  Longer buttons (their centre-midpoint, on the button row), not at the window's
  top-left — so reaching 'Longer' is no longer a longer mouse travel than
  'Shorter'. With only 'Longer' (n==1), the pointer aims at it.

# Version 1.3.52
- Removed the temporary blank-row DIAG (added 1.3.50). Confirmed: a non-breaking
  space in the gloss was the cause (verified by correcting the data); the 1.3.51
  display normalisation keeps it from blanking the label regardless.

# Version 1.3.51
- Fix for the illustration-only verify row: a non-breaking space (\xa0) in a
  word's display text (e.g. the untranslated "?\xa0?" French gloss) blanks the
  entire label on this Tk/font, leaving only the picture. The DIAG confirmed the
  formatted text was correct ('bake — …'), so the failure is in rendering, not
  data. `build_verify_button` now normalises \xa0 → plain space for display
  (data untouched).

# Version 1.3.50
- TEMPORARY diagnostic (removable): `verifybutton` logs `text`/`glosslangs`/
  `frame`/`cvt`/`ftype`/`en`-in-`lc`/`glosses` for any sense whose id contains
  "bake", to capture why one CAWL entry renders as illustration-only in the
  syllable verify (the static entry data traces to non-empty text, so this
  catches the runtime state). Remove once diagnosed.

# Version 1.3.49
- Syllable-count chooser now refers visibly to the word that opened it: the
  clicked verify button stays in its active colour while "How many syllables?"
  is open, and is restored on Cancel (Shorter/Longer move the word out, so the
  button is destroyed — only Cancel needs the restore). The chooser is also
  placed at the pointer (where the word was clicked), like a context menu —
  best-effort, since Wayland/XWayland may ignore a client-set window position.

# Version 1.3.48
- Fixed: flagging a word in the syllable-count (syls) verify did nothing. The
  Shorter/Longer chooser was built with `ui.Toplevel(parent, title=…)`, but
  ui.Toplevel passes kwargs straight to tkinter, so `title=` became the invalid
  widget option `-title` and raised (swallowed by the Tk error catcher, so the
  click silently failed). Switched to `ui.Window` like every other dialog (it
  accepts `title`, themes, builds `.frame`, and surfaces over the kiosk run
  window); content now grids into `w.frame`, with `w.lift()`.

# Version 1.3.47
- Syllable PREP navigation: finish the current check (forward + wrap within it,
  picking up any slice a misfit re-opened) before advancing — fixing 1.3.46,
  where finishing V# could jump to syls while a C# slice was still pending (the
  wrap spanned all checks instead of stopping at the check boundary). When the
  current check IS fully verified, the next slice is the earliest pending in
  fixed check order (#C, C#, syls), so an unverified slice in an EARLIER check
  (e.g. one skipped via a board click) is returned to rather than skipped.

# Version 1.3.46
- Syllable PREP verify navigation now walks each pass FORWARD instead of always
  jumping to the first unverified slice. `next_unverified_slice` keeps a cursor
  and returns the next pending slice after it, wrapping only at the end of the
  order (all #C=C, then #C=V, then C#…, syls…). So moving a misfit into an
  earlier slice (re-opening it) no longer cuts the user back to it mid-pass
  (V4 → C27 → V5 → C27…); re-opened slices are picked up on the wrap, after the
  rest of the pass. The "what's still unverified?" test is now at the end of a
  pass, not after every group. Board-click selection still overrides (and the
  pass continues from the clicked slice).

# Version 1.3.45
- Syllable PREP rebuild now reproduces the interactive slice layout. `assign_slices`
  mirrors `move_misfit`'s placement: words whose spelling agrees with the group
  sort in naturally; by-ear-only members (spelling implies another group, or
  unanalysable) go to the end, clustering in the last slice(s) as a re-verify
  cohort. So a from-scratch rebuild (now the norm, since the index is session-local)
  reconstructs the layout from durable data — membership annotation + the
  spelling-derived value — instead of a flat alphabetisation.
- The three primitives (`word_initial`/`word_final`/`syllable_count`) + `VOWEL_SYMS`
  moved from the `Syllables` task mixin to `params` (their canonical home), so they
  can be reached off the live task — needed because `assign_slices` runs on the
  board-render rebuild, where `program.task` may not be a syllable task.
  `Syllables._word_*`/`_syllable_count` now delegate to params; `_orthographic_value`
  uses params directly (reads the plain `cvprofile` form, matching presort).

# Version 1.3.44
- Syllable PREP board: clicking a slice cell now SELECTS it as the next slice to
  verify (and moves the highlight) instead of immediately launching the verify —
  matching every other sort task (click to select, then 'Sort!' to act). The
  selection is stored on `program.syllable_preferred_slice` so it survives the
  SyllableSliceDict rebuild that `runcheck` does between the click and the button
  press; `next_unverified_slice` honours it once. `verify_prep_slice` →
  `select_prep_slice`; new `StatusFrame.update_active_prep_cell` moves the
  highlight (prep cells are keyed by (check,group,idx), not profile). The board
  highlights the active slice (selection if still pending, else next pending).
  (Click-to-launch may return as an opt-in workflow later.)

# Version 1.3.43
- Syllable PREP slice/page index is now SESSION-LOCAL — no longer written to the
  LIFT as `<check>-slice` annotations. It's packing state, not a lexical fact, so
  it's recomputed deterministically each session from the durable LIFT data
  (group membership in the `<check>` annotation + confirmation in the primitive
  verification field). Boundaries stay stable within a session; across a restart
  they recompute (same inputs → same boundaries). `build()` writes no LIFT data
  now, and only persists the `data.json` node cache when it actually changed.
  `_prep_board_data` builds so the board repopulates from membership after a
  restart. Legacy `<check>-slice` annotations are ignored (not stripped).
  Rationale + the accepted minor regression: docs/adr/0001-syllable-slice-index-ephemeral.md
  (drafted by the AI agent; provisional, pending terminology review).
- Default words-per-page (`MAX_SLICE`) lowered from 150 to 50.
- Fixed: the `syllable_max_slice` setting was never persisted/loaded — it was in
  DOMAIN_MAPPING['ui'] but missing from settings['defaults']['attributes'], so
  `makesettingsdict` never collected it. It fell back to the default in the label
  while the slices on file used the user's real cap (disagreement + a needless
  re-slice on open). Now registered like `buttoncolumns`, so it round-trips.

# Version 1.3.42
- The "words per page" chooser now closes immediately on selection, before the
  syllable-prep board re-slices and redraws, instead of lingering on screen
  through the (slightly slow) re-slice and dying afterward. `setmaxslice`
  destroys the chooser first, then defers the `build()` + `maybeboard()` to a
  short `after()` so the window teardown renders first (and no synchronous Tk
  flush is forced). Bad input still leaves the chooser open to retry.

# Version 1.3.41
- Changing "words per page" (syllable_max_slice) now re-slices and redraws the
  syllable PREP board immediately, instead of only updating the label and
  deferring the reshape to the next prep run. `setmaxslice` now calls
  `_prep_board_data(ps).build()` (re-slices the checks whose stored slice_cap
  changed; 'done' is re-derived from the durable per-sense codes so verified
  words stay verified) followed by `maybeboard()`. Guarded to the syllable
  task (cvt=='S'). The slice data itself is durable (per-word <check>-slice
  annotations + the status node in data.json); program.syllable_slices is only
  the live reader over it.

# Version 1.3.40
- Syllable PREP (Task 1) status board now refreshes when you close the run window
  mid-prep. `SyllablePrep._finish_prep_slice` previously bailed out of its
  close branch without redrawing, so slices verified before closing kept their
  pre-task appearance until the task was reopened (the data was always persisted
  correctly — only the redraw was missing). It now calls `self.status.maybeboard()`
  on that branch, matching the per-completion `maybeboard()` the other sort
  checks already fire. Per-slice status is reported per slice (synthetic
  `group␟idx` ids in the `done` cache), and survives re-slicing because doneness
  is re-derived from durable per-sense primitive verification, not the slice ids.

# Version 1.3.39
- Wait window is now a SINGLETON owned by the Tk root, reused across waits instead
  of created+destroyed each time. `Wait` is built once (mastered by tk_root,
  withdrawn) and shown via `activate()`/`deactivate()` (deiconify/withdraw) rather
  than `Wait(...)`/`close()`→`destroy()`. `Waitable.wait()` records the window to
  background (`reveal_parent`/`do_reveal` on the singleton), swaps in the new
  message, and deiconifies the one window; `waitdone()` reveals the tracked parent
  then withdraws the singleton. New `Waitable._waitwindow()` resolves the per-root
  singleton via `self._root()` (so the startup fakeroot gets its own). `iswaiting()`
  now means "the one wait window is currently shown (active)", not "a ww object
  exists". Removes the per-wait realize/teardown cost and the extra window-state
  transition that was stacked right after the parent withdraw — so on the 2nd+ wait
  the dialog is just a deiconify (~0s) of an already-built window.
  - Progressbar is now ungridded on `activate()` and re-gridded on demand by
    `Window.progress()`, so a wait that reports no progress shows no (stale) bar in
    the reused window.
  - `make_cancellable()` is idempotent (build once, show/hide) since the window
    persists; added `hide_cancel()`.
  - Mirrored in the webview backend (`ui_webview.py` `Wait`/`Root`) and documented
    in the `WaitInterface`/`WaitableInterface` contract (`ui_interface.py`).
  - NOTE (scope): the parent window is still withdrawn (`self.withdraw()`) per the
    agreed design, so the parent-withdraw transition (XWayland deadlock ingredient
    "B") is unchanged; this change removes the per-wait window churn, not that
    transition. Putting the verify build back on the `drive_work` pump (so the
    dialog actually animates during a long build) remains a separate follow-on.

# Version 1.3.38
- The ~20s "blank" is `waitdone()`'s `update()` (the verify render); the fullscreen
  deiconify is ~0s (1.3.37 timing). Virtualization is confirmed working — it caps
  the render at the visible rows (~21), so 150-item slices cost ~the same as 30
  (the floor is ~21×~1s/item, the XWayland per-item render cost). Virtualization
  stays (it's what makes big slices viable). For that floor, reordered `waitdone()`
  to render+reveal the run window WHILE the "Loading…" dialog still covers the
  screen, then close the dialog — so the user sees "Loading…" during the render
  instead of a blank screen (the long-requested "cover it" fix). The deeper per-item
  render cost (~1s/item on this XWayland box) is left as-is — diminishing returns.

# Version 1.3.37
- Diagnostic: the `verify reveal (waitdone)` numbers show ~17–33s regardless of
  slice size (30→~22s, 75→~32s, 142→17s) — so it's a FIXED per-slice cost, not the
  per-item render. Virtualization (1.3.32) was therefore aimed wrong: it caps the
  visible-render and the scroll is nicer, but the clock barely moved. Split
  `waitdone()`'s timing (`waitdone: update Xs, deiconify Ys`) to confirm whether the
  fixed cost is the app-wide `update()` or the fullscreen kiosk `deiconify()` (the
  per-slice window remap). If it's the deiconify, the fix is to stop remapping the
  fullscreen window each slice (reuse it mapped) — and virtualization likely reverts.

# Version 1.3.36
- Fix the empty "Select Words Per Page" dialog: it used `scrolling=True`
  (`ScrollingListBox`), which rendered no options; switched to `scrolling=False`
  (`ListBox`), matching the working "button columns" dialog. The 8 options
  (15/30/50/75/100/150/200/300) fit without scrolling.

# Version 1.3.35
- Fix startup crash from 1.3.34 (`'Settings' object has no attribute 'get'`):
  `program.settings` is the legacy `Settings` object, which exposes settings as
  plain attributes (the `buttoncolumns` pattern), NOT the `.get()/.set()` domain
  API I'd assumed. Switched all three sites to the attribute (`syllable_max_slice`):
  `settings.setmaxslice`, the status `maxslicelabel`, and `SyllableSliceDict.max_slice`.
  (The old `max_slice` read `settings.get()` inside a try/except, so it silently
  fell back to the default and the setting had never actually applied — now it does.)
  Persistence still rides `DOMAIN_MAPPING['ui']` like `buttoncolumns`.

# Version 1.3.34
- Words-per-page (syllable slice size) is now a user setting, field-tunable per
  machine without code changes — since the right value depends on hardware and
  we've only tested one box. It lives in the status frame just under "button
  columns" (shown during syllable sorting, cvt='S'): click to pick from
  15/30/50/75/100/150/200/300. Stored as `syllable_max_slice` in the `ui` domain
  (auto-saved); `SyllableSliceDict.max_slice` already reads it, falling back to the
  `MAX_SLICE` default. Wiring: `Converter.DOMAIN_MAPPING['ui']` += the key;
  `settings.setmaxslice`; status `maxsliceline`/`maxslicelabel`/`updatemaxslice`;
  `ui_settings.getmaxslice` dialog.

# Version 1.3.33
- `MAX_SLICE` 30→150: virtualized verify (1.3.32) renders only the visible rows, so
  per-page render should be independent of slice size — testing big pages (fewer of
  them). This run also confirms whether virtualization actually cut the render: the
  `verify reveal (waitdone)` time at 150 should be small (a few seconds) if so, or
  ~tens of seconds if the off-screen unmap isn't landing before the render (a fixable
  timing bug). Scroll-height ceiling: ~150×80px is well under the X11 32767px cap.

# Version 1.3.32
- EXPERIMENTAL: virtualized verify list. The render wall is that Tk paints every
  *mapped* gridded child, so all N items render even though ~a dozen are visible
  (~0.5s/item → the "blank minute"). `_virtualize_verify` now unmaps rows outside
  the viewport before `waitdone()` renders, pinning each row's height (`minsize`)
  so the scrollbar still spans the whole list, and re-maps rows as you scroll (via
  a lightweight 150ms poll on `canvas.yview`). Goal: render ~0.5s×visible instead
  of ×N, independent of slice size. Contained to the verify build path; comment out
  the call (or revert this version) to disable. Untested first cut — expect to
  iterate (row-height estimate, initial-viewport math, scroll-lag are the risky
  bits). Does NOT touch the ~8s fixed per-slice cost (likely the kiosk deiconify).

# Version 1.3.31
- Correction: the batch build's "verify build 0.9s" was a misleadingly-scoped timer
  — the real per-slice cost is RENDERING the items, which moved into `waitdone()`'s
  `update()` (`verify reveal (waitdone)`), measured at ~22.6s for 30 items (~0.7s/
  item, roughly linear). So the batch rework didn't speed things up vs streaming; it
  only relocated (and hid) the cost. The genuine, solid win remains the FREEZE fix
  (no deadlock at any slice size). Small slices do NOT fix the render.
- Removed the 1.3.18/.19 full-wordlist image preload (a cache-exoneration DIAG that
  hoarded ~1700 images → ~4 GB RSS); reverted to the per-slice lookahead. Tests
  whether that 4 GB was slowing the per-item render (memory/X pressure). The LIFT
  write is already backgrounded, so it's not the main-thread blocker (GIL contention
  during its serialization is a possible secondary factor, not yet pursued).

# Version 1.3.30
- Located the "blank minute": it's `waitdone()`'s `self.update()` (ui_tkinter.py
  1170), which renders the whole build backlog (N buttons+images, ~1 XWayland
  round-trip each) AFTER closing the "Loading…" dialog and BEFORE deiconifying the
  run window — so it's invisible. The actual final paint is only ~2s. Added a timer
  (`verify reveal (waitdone) Xs`) so that gap is no longer silent.
- `MAX_SLICE` 75→30: the render is super-linear (~5s at 30 vs ~a minute at 75), so
  small slices keep each page snappy. (Big-and-fast needs virtualized scroll = #4.)
- Also surfaced: the LIFT write has grown to ~16s/slice over a session (whole-file
  rewrite + accumulating durability verification codes), entangled with the build's
  "residual" — a separate cost to address next, independent of slice size.

# Version 1.3.29
- Diagnostic: time the single `update()` commit (logs `verify commit (paint) Xs`).
  The build is fast (~0.9s) but the window appears ~a minute later — the gap is the
  PAINT (compositing N buttons+images on XWayland), one opaque blocking commit in
  batch mode. This measures it per slice size to drive the next decision (smaller
  slices for short paint gaps vs keeping a "Loading…" dialog up through the paint).

# Version 1.3.28
- Verify build rearchitected (#3): batch-build the whole slice with NO per-item
  flush, then a single drained `update()` commit. The logs showed the per-item
  synchronous progressbar flush (not the work — that's ~0.4s total for 75) was the
  ~0.6s/item cost AND the large-slice deadlock; total time scaled with item count,
  so page size couldn't fix it. Now: place all buttons under one `suspend_configure`
  → one `resume_configure` reflow (in `_grid_ok`) → one `runwindow.update()` (which
  DRAINS the event queue while flushing, avoiding the XWayland write-deadlock a bare
  `update_idletasks` hits on a big backlog). Expectation: ~44s→a few seconds, no
  per-item round-trips (so no per-item freeze risk), and big pages potentially both
  fast and safe. Replaces the `_first`/`_rest` streaming. `MAX_SLICE` stays 75 for
  the first test, then 150. Fallback if this regresses: restore streaming + one
  midpoint reflow.

# Version 1.3.27
- Reverted the 1.3.26 progressbar-flush guard: that flush is LOAD-BEARING — it's
  what commits the Wayland surface so the window paints during the build. Guarding
  it removed the large-slice deadlock but left the window unpainted (confirmed: no
  visible UI at all at 150/page, build never completes, event loop idle = not a
  deadlock). So the deadlock and the painting are the same call; it can't just be
  removed. The Wait.__init__ guard (1.3.24) stays (it helped the blank-dialog time
  and isn't the per-tick paint commit).
- `MAX_SLICE` 150→75 to find the largest slice that both paints (flush on) and
  avoids the deadlock. 75 was historically marginal, but the kept Wait guard
  removed one synchronous flush per slice, which may give it enough margin. If 75
  still wedges (faulthandler at progressbar→update_idletasks), 30 is the known-good
  size and large pages await the #3 fix: a non-deadlocking per-tick surface commit
  (e.g. `update()`, which drains the event queue rather than only flushing).

# Version 1.3.26
- Freeze fix, part 2: at 150/page the deadlock RELOCATED (faulthandler) from the
  now-guarded Wait flush to `Progressbar.current`→`update_idletasks` (reached via
  `waitprogress`/`drive_work`) — same synchronous-flush family, next call down. So
  it's the flushes, NOT window creation (the Wait window built fine; the hang was
  mid-drive). Scoped-guarded that flush on Wayland too: the bar value still sets and
  the `after(1)` event loop paints it, no forced round-trip. `MAX_SLICE` stays 150
  to test whether this clears the large-page freeze (→ big pages safe, retiring the
  many-pages cost) or relocates again (→ next flush, or the #3 single-window work).

# Version 1.3.25
- Diagnostic: `MAX_SLICE` 30→150 to test the second suspected freeze mechanism now
  that the Wayland flush-deadlock is guarded (1.3.24). 1.3.24 also visibly cut the
  blank-dialog time from ~6–7s to <1s (the forced flush was delaying the paint it
  was meant to force). If 150/page builds clean, the guarded flush was the whole
  story and big pages are safe (retiring the many-pages UX cost); if it wedges,
  there's a real compositor pixmap/texture limit on the tall 1-column verify list
  and we add the columns / scroll-height fix.

# Version 1.3.24
- Freeze fix (item 2): scoped-guard the synchronous `update_idletasks()` in
  `Wait.__init__` on Wayland. That flush (a blocking server round-trip right after
  `deiconify()`) is the faulthandler-confirmed XWayland deadlock point; it only
  force-paints the dialog before the slow work, which `drive_work`'s `after(1)`
  event loop does ~1ms later anyway — so it's redundant and we skip it on Wayland
  ONLY. Deliberately NOT the module-wide `WAYLAND_UPDATE_GUARD` (that would also
  kill the legitimate geometry-measurement flushes); just the one deadlocking call.
  Keeps the wait dialog (it still paints via the loop). MAX_SLICE stays 30 for the
  first confirming run; raising it is the next test (whether big pages are now safe).

# Version 1.3.23
- Syllable PREP verification is now LIFT-durable, fixing an inconsistency the prep
  rework introduced: the segmental/profile checks persist confirmation per-sense in
  the LIFT (and status is drawn from it), but prep stored verified-slice state only
  in data.json — so prep confirmation was lost if data.json died.
  - New profile- AND ps-INDEPENDENT field `'<ftype> primitive verification'`
    (`Sense.primitiveverification`, routed via a `PRIMITIVE_VPROFILE` sentinel in
    `verificationkey`) holding per-sense codes `#C=C` / `C#=V` / `syls=2`. Profile-
    independent because the primitives DETERMINE the profile (can't be keyed by it;
    the old `whole-word lc verification` pseudo-profile was that same smell).
  - `SyllableSliceDict.mark_slice` writes/removes these per-sense codes; the status
    `done` list is now DERIVED from them in `build()` (a slice is done iff every
    member is confirmed) — so prep status is reconstructed from the LIFT like
    everything else.
  - `mark_for_reverify` no longer strips members' confirmations (a moved-in misfit
    just lacks a code, so the slice is auto-pending) — preserves real user data.
  - presort is deliberately UNCHANGED (still idempotent): we do NOT auto-re-derive
    machine defaults, which would clobber corrected-but-unconfirmed values on
    restart. The bad-data source (ps-less profiles, threading race) is fixed in
    1.3.22, so stale pre-fix values (e.g. 'away'='C') are left for manual cleanup.
  - Note: existing prep `done` (data.json) and the legacy `whole-word lc
    verification` fields are not migrated; prep re-verifies once, then persists
    durably in the new field.

# Version 1.3.22
- CV profiles are now computed for EVERY sense, including ps-less ones (principled
  de-ps of profile computation). The profile is a ps-independent form fact
  (`profileofform` ignores ps for the value; it only refused to run when ps was
  falsy), but `run()` iterated `for ps in db.pss`, and `getpss()` drops falsy ps —
  so a word with no part of speech (e.g. 'away') never got a profile, and
  wordlist-wide presort then defaulted it to consonant-initial. Now a ps-less pass
  computes their profile under a truthy `PSLESS` sentinel, VALUE only (no per-ps
  aggregation, so no phantom ps leaks into segmental/report views). Words that
  have a ps still populate every per-ps structure exactly as before.
- Fixed the profile-computation threading bug: `_getprofiles` spawned a
  fire-and-forget thread per sense and joined only the last, so ~all profile
  writes raced on the shared XML tree + aggregation dicts (could land wrong/
  incomplete, vary run-to-run). Now synchronous — deterministic and race-free
  (the work is cheap regex; the GIL gave the threads no real CPU win anyway).

# Version 1.3.21
- Diagnostics only: investigating why, after de-ps (1.3.20), vowel-initial words
  (e.g. 'a'-initial adjectives) land in the consonant-initial (#C='C') bucket.
  presort now logs, for each word it defaults to consonant, the form + the RAW
  `cvprofile_<ftype>` value it read (empty vs 'Invalid' vs a real profile), plus
  the count skipped as already-bucketed. This distinguishes the candidate causes:
  empty profile (→ likely the fire-and-forget threading in
  `ProfileAnalyzer._getprofiles`, which spawns un-joined background threads that
  mutate the XML tree concurrently and joins only the last) vs 'Invalid' (a real
  form issue) vs already-bucketed-wrong. No fix yet; awaiting the log.

# Version 1.3.20
- Syllable PREP is now WORDLIST-WIDE, not per-part-of-speech. The three primitive
  checks (#C / C# / syls) are ps-INDEPENDENT form facts, so they're established
  once over the whole wordlist; ps re-enters only downstream as the (profile × ps)
  intersection for segmental slices. Changes:
  - `SyllableSliceDict._psenses()` → `db.senses` (all ps), so groups/slices/board
    span the whole wordlist (this also resolves the cache-test plateau at ≈920 =
    Nouns-only — prep itself now walks every illustrated word).
  - Prep verify state moved under a new `params.SYLLABLE_PREP_PS='*'` sentinel ps
    (shared across ps) instead of the live ps; `_node()` and
    `syllable_prep_complete()` (now ps-agnostic) follow.
  - `Syllables.presortgroups()` seeds EVERY word, not just the current ps.
  - Note: existing per-ps prep verify state is orphaned (re-verify from scratch) —
    already the case anyway since the 75→30 cap change forces a re-slice.

# Version 1.3.19
- Diagnostics only: the v1.3.18 full preload plateaued at cache≈920 because
  `all_uris()` walks the ps-bound slice dict (Nouns only ≈ 924 forms). Repointed
  the cache-ceiling test at `program.db.senses` (the whole wordlist, all parts of
  speech) so the cache races to its true ceiling (~all illustrated words). Same
  intent as 1.3.18: confirm a full cache does not break 30/page builds.

# Version 1.3.18
- Diagnostics only (agenda item 1 — cache-exoneration test): at syllable-prep
  start, preload EVERY illustration (new `SyllableSliceDict.all_uris()`) so the
  image cache races to its full size (~all illustrated words) while the user works
  30 items/page. The v1.3.17 run already ran clean to cache≈566 / RSS 2 GB with a
  FLAT ~7.5s `update_idletasks` (cumulative pressure falsified; per-page button
  count confirmed as the freeze driver). This pushes the cache to its ceiling to
  confirm absolutely that a large cache does not break small-slice builds — i.e.
  that we may keep the cache and cache aggressively. No fix; awaiting the run.

# Version 1.3.17
- Diagnostics only: `MAX_SLICE` knocked 75→30 to falsify the cumulative-pressure
  hypothesis. The v1.3.16 run showed the freezing `update_idletasks` flush scaling
  with accumulated session state (1.9s @ cache 0 → 8.5s @ cache 170 → hang @ cache
  286), *not* with the current slice's button count (a 153-item slice built fine at
  cache 170; the 75-item slice that built fine early hung later at cache 286). If
  that read is right, 30/page should still wedge — just after more page rebuilds,
  as the per-flush cost creeps up. No fix yet; awaiting the run.

# Version 1.3.16
- Diagnostics only: per-step timing inside the Wait-window build. A SIGUSR1
  faulthandler dump pinned the freeze at `update_idletasks()` (the synchronous
  flush right after `deiconify()`) in `Wait.__init__` — the classic XWayland
  state-transition + flush deadlock; the `WAYLAND_UPDATE_GUARD` that used to skip
  it is currently OFF. This release logs each sub-step — kiosk withdraw (in
  `wait()`), realize, widget build, deiconify, update_idletasks — each BEFORE the
  next risky call, so a frozen run leaves a trail naming the wedged step, plus a
  per-attempt `cache≈N` (live PhotoImage count, an X-pixmap proxy) to test whether
  the freeze correlates with accumulated X resources. True server-side counts:
  align these lines with an external xrestop trace by timestamp.

# Version 1.3.15
- MAX_SLICE 30 → 75, to re-run the 1.3.14 diagnostic at a larger slice. 1.3.14
  pinned ~18 of the ~23s per 30-item slice on the Wait dialog (progress-bar
  updates ~11s + Wait-window creation ~7s), with content ~0.3s. At 75/slice the
  per-item Wait costs (progressbar, paint) should scale ~2.5×; the goal is to
  confirm the Wait machinery — not content — dominates at larger N too, before
  removing it. Re-slices 30→75 on the next prep run via the slice_cap marker.
  Diagnostics from 1.3.14 retained.

# Version 1.3.14
- Diagnostics only (no behavior change): finer split of the per-slice build. 1.3.13
  showed ~all 22s as "residual" — NOT image/widget/reflow (each ~0.1s) and NOT
  affected by the preloader (a fully-prefetched slice built in the same 22s, so
  decode/pixmap are conclusively irrelevant). This release splits the residual:
  (a) a timer around `verifybutton_fn` per item (backend status/annotation work vs
  the widget build already timed), and (b) `drive_work` instrumented per tick into
  generator-work / progress-bar-update / event-loop-gap. The gap is `after()` +
  the Tk event-loop pass that paints the just-added imaged button — one synchronous
  XWayland round-trip per item, the prime suspect for the ~0.7s/item. The log line
  now reads: per-item work [image/widgets/backend] | drive: genwork/progressbar/
  eventloop-paint over N ticks | reflow | residual. To be read, then removed.

# Version 1.3.13
- Diagnostics only (no behavior change): the per-slice verify build (~22s flat,
  whether or not the 1.3.12 preloader prefetched — which falsifies the I/O/decode
  hypothesis) now logs WHERE its seconds go. A second log line under
  `verify build:` partitions the time into image work (split by path:
  built/preloader-compiled/full-scaled), widget creation, layout reflow, and
  residual. The `compiled` path is preloader-fed, so its time is pure Tk
  `PhotoImage` pixmap upload — if that dominates, the wall is X round-trips and the
  real fix is fewer/cheaper pixmaps, not off-thread decode. To be read, then likely
  removed once the bottleneck is identified.

# Version 1.3.12
- Background image preloader for syllable prep (attacks the proven cause: the
  per-slice build is I/O/decode-bound — ~0.6–0.7s/image, CPU idle — serialized on
  the Tk thread, which is what wedged at MAX_SLICE=150). While the user reads the
  current slice aloud, a daemon worker decodes+resizes the next slices' images
  OFF the Tk thread; the main-thread build then only does the cheap PhotoImage
  compile. Confirmed by the 30-across-slices test: slices 2/3 do NOT hang, so the
  per-slice wait dialog is exonerated and the cost is purely size/load.
  - `Image.__init__(compile_now=False)` restored: skips the lone Tk call so
    open/decode can run off-thread; `prepare()` does the PIL resize; `compile()`
    stays on the main thread.
  - `SortPresenter.preload_images(iuris)`: one daemon worker + queue; dedupes by
    (uri, size); never clobbers a fully-built image; a bad image can't kill it.
  - `set_sense_illustration`: when an image was prepared off-thread, it just
    `compile()`s (cheap) instead of re-running the resize.
  - `SyllableSliceDict.upcoming_slices`/`preload_uris` feed the next N pending
    slices' image URIs in walk order; `verify_slice` queues them once a slice is up.
  - Lookahead depth configurable: `syllable_preload_lookahead` (default 2).
  - MAX_SLICE stays 30 for now; the preloader is the lever to raise it later.

# Version 1.3.11
- Reverted to the known-good test point: MAX_SLICE back to 30 and the per-page
  background-load WAIT dialog left in place. The 150-slice test failed two ways:
  a 71s build (I/O-bound) AND a hard hang on slice 2 in *Wait-window creation*
  (mapping the Wait dialog over the already-mapped kiosk window). Open question
  to disambiguate by testing 30 across multiple slices: is the slice-2 hang
  size-dependent (→ I/O/build-size) or the per-slice wait dialog (size-independent)?
- Kept `Image.prepare()` (PIL resize split from the Tk PhotoImage compile) as
  groundwork for the I/O hypothesis / a future background preloader. Inert until
  called. (Its companion, `Image.__init__(compile_now=False)`, was NOT kept.)

# Version 1.3.10
- MAX_SLICE default back to 150 (was 30) to test whether the suspend_configure
  reflow fix (1.3.9) makes full-size prep slices build acceptably. The cap-change
  re-slice in SyllableSliceDict.build will re-slice existing 30-word data to 150
  on the next prep run (slice_cap marker per check). Still tunable via
  'syllable_max_slice'.

# Version 1.3.9
- LIKELY THE REAL FIX for slow verify builds. The data (30 items, 21.5s, no CPU,
  flat RSS) pointed at per-item blocking, not compute. Cause: the verify build
  never wrapped item placement in `ScrollingFrame.suspend_configure()` /
  `resume_configure()` (those exist for exactly this but were called nowhere), so
  every streamed item triggered a full O(n) scrollregion reflow — a synchronous X
  round-trip — making the build O(n²) round-trips ("0.7s/item, no CPU"). Now
  `build_verify_layout` suspends the reflow during the batch and resumes once
  after the first screenful and once at the end. Expect the per-page time in the
  "verify build:" log to drop sharply (and likely makes larger slices viable
  again — retest before raising `syllable_max_slice`).

# Version 1.3.8
- Build log now also reports live cached-image count ("N cached imgs") — a
  client-side proxy for X pixmap pressure, since xrestop shows "no pid" for
  XWayland clients (they don't advertise _NET_WM_PID). Pair with Xwayland's own
  VmRSS (server-side pixmap memory) to separate build-time from resource limits.

# Version 1.3.7
- Wayland update guard is now a one-line toggle: `WAYLAND_UPDATE_GUARD` at the top
  of frontend/ui_tkinter.py (default False = call update through normally; set True
  to restore the Wayland skip). (Correction: pulling the guard *correlated* with
  the transition working — not claimed as proven cause.)
- Instrumented the verify build to measure what's actually limited: logs
  "verify build: N items in Ts, RSS A→B MB (C cols)" via psutil. Combine with
  `xrestop` (X pixmaps) to tell build-time (CPU/IO) from resource pressure.

# Version 1.3.6
- Result (Kent): with the Wayland guard pulled, the post-page window transition
  works fine — i.e. SKIPPING update_idletasks was the cause of the wedge (stale
  geometry the next transition choked on), not the cure. Guard stays disabled.
- Cache scaled illustrations (`SortPresenter.set_sense_illustration`): `scale()`
  re-ran PIL.resize() AND allocated a fresh Tk PhotoImage (X pixmap) on every
  call. The same word's 65px image is shown across all 3 prep checks, every
  re-verify, the profile sort, and transcription — now it's built ONCE per
  (image, zoom) and the same PhotoImage is reused; loaded images are also stored
  in theme.image_cache by URI. Big speed win on rebuilds/repeat displays; the
  trade-off is more steady-state cached pixmaps (bounded by #unique word images
  ~800) — add an LRU cap if `xrestop`/RSS shows pressure.
- NOTE: the ~32,767px Tk canvas height cap (16-bit coords) still bounds a SINGLE
  column (~360 image-rows); big pages need multiple columns (`buttoncolumns`) or
  a smaller `syllable_max_slice`. Caching does not change that ceiling.

# Version 1.3.5
- Diagnosis (Kent): 500+ buttons kills the page build itself; ~150 builds fine
  but the following window transition kills it. So, for testing:
  - Disabled the Wayland skip on `UI.update`/`update_idletasks` — they call
    through unconditionally now, so pages refresh when asked (re-enable by putting
    `if not USING_WAYLAND:` back in front of each super() call).
  - Restored the per-page background-load WAIT in `build_verify_layout`: build the
    first screenful behind a "loading" wait, reveal, then stream the rest in
    behind it (`runwindow.wait` + `wait_and_drive_work`), as the working segmental
    verify does. Prep verify passes a "Loading the words that are {desc}…" message.
  - The reused prep run window stays (one window for the whole prep session,
    content rebuilt per slice), so there's no per-slice fullscreen transition —
    the "150 kills the following transition" half. MAX_SLICE default stays 30
    (tunable via 'syllable_max_slice'); raise toward ~150 to test bigger pages.

# Version 1.3.4
- Keep CAWL images in syllable-prep verify (NOT dropping them — per Kent). The
  prep freeze tracked with building a whole big slice's images at once (~0.4s
  each), so instead SHRINK the slice: MAX_SLICE default 150 → 30, so each prep
  verify builds like a normal image-bearing segmental verify group (which works).
  Still tunable via the 'syllable_max_slice' setting (raise if the box is happy,
  lower if a slice is slow to appear).
- `SyllableSliceDict.build` now re-slices a check ONCE when the cap changes
  (stores `slice_cap` per check node) — existing per-word slice indices are
  otherwise sticky, so lowering the default wouldn't re-slice already-sliced data.
  A normal misfit (slice one-over-cap) does NOT trigger re-slicing.

# Version 1.3.3
- Fix (the real one): syllable prep recreated the kiosk-fullscreen run window
  PER SLICE (`getrunwindow` destroys+remaps a new fullscreen window each call);
  on XWayland a fresh fullscreen MAP wedges the compositor (pure-`mainloop` hang,
  no Python wait involved). Segmental never hits this because its page loop builds
  the window ONCE and only rebuilds content. Prep now does the same: ONE reused
  run window for the whole prep session (`_prep_runwindow` clears + rebuilds its
  frame per slice; `getrunwindow` fires at most once / reuses the presort window),
  so there's a single fullscreen map for all slices. `_finish_prep_slice` no
  longer `on_quit`s between slices; the window closes only when prep completes or
  the user quits.

# Version 1.3.2
- Fix: syllable prep froze at `wait_window` (sorting_engine.py:131) — the
  per-slice destroy→create→deiconify→`wait_window` churn blocks the X server
  while the new run window's map is still in flight, which XWayland deadlocks
  (the central guard only covers `update_idletasks`, not `wait_window`/`tkwait`).
  Reworked the prep loop to be EVENT-DRIVEN: `verify_slice` builds the slice and
  returns; the OK button (the canary's `<Destroy>`) marks the slice verified and
  schedules the next via `after()`. No blocking server-wait anywhere in prep.
  The end-of-prep notice is now `wait=False` for the same reason.
- NOTE: the shared `verify()` (segmental/tone) still uses `wait_window`; it is
  single-page so it's the lower-risk case, but for full Wayland-safety it would
  need the same event-driven treatment (out of this redesign's scope — run Xorg,
  or ask and I'll convert it).

# Version 1.3.1
- Fix: syllable-prep verify froze on XWayland again. `build_verify_layout` now
  builds the (single-page) verify list IN PLACE — reveal the run window and
  stream items in, with NO Wait dialog. Mapping a Wait transient over the kiosk
  window (+ its `update_idletasks`) was the deadlock; "designed out" means no
  dialog, not just one page.
- Fix: the syllable-prep progress board no longer renders a header-only skeleton
  before there are slices to show (`makeSyllableprepboard` bails to `makenoboard`
  unless real slice cells exist — as elsewhere).
- Restored the central XWayland guard (`UI.update`/`update_idletasks` skip on
  Wayland; `utilities/display.py`). It's invisible on Windows/X11 (where users
  run) and keeps every other popup/Wait dialog (ErrorNotice, join, status reload,
  the end-of-prep notice) from deadlocking on the dev's Wayland box. The
  verify-in-place change above stands regardless.

# Version 1.3.0
- The syllable-sort redesign STEPS 2 & 3 — syllable sorting split into two tasks:
  - **Task 1 (PREP).** New `SyllableSliceDict` (`backend/core/analysis.py`,
    `MAX_SLICE=150`, override via `settings 'syllable_max_slice'`): each of the
    three primitive checks (#C word-initial, C# word-final, syls count) has its
    groups cut into STABLE per-group slices of ≤MAX_SLICE words. A word's slice
    index is persisted per-word ('<check>-slice' annotation); removing a word
    shrinks its slice (no re-verify), only ADDING one (a moved misfit) re-verifies
    the target slice. Per-(group,slice) verify state is stored as synthetic group
    ids in the existing sentinel-profile status node.
  - **Dedicated driver** `SyllablePrep.maybeverifysyllables`/`verify_slice`
    (`backend/core/sorting_engine.py`), NOT maybesort: picks the next unverified
    slice, runs a single-page read-aloud verify (so the XWayland freeze is
    designed out), and on a flag-out applies the misfit rule — recompute the
    word's orthographic key for the target group, natural-sort it in if it
    matches else append to that group's last slice, and mark the target for
    re-verify. Count miscounts use a ±1 Shorter/Longer chooser
    (`SortPresenter.ask_syllable_count`).
  - **Task-1 board** `makeSyllableprepboard` (`frontend/ui_shell.py`): columns =
    groups (#C #V | C# V# | 1 2 3 …) under check headers, ragged rows = slices,
    live word counts, verified ✓ / bordered; click a cell to verify that slice.
  - **Task 2 (SORT) gated on Task 1.** `params.syllable_prep_complete(ps)` is the
    single predicate gating the board choice (prep board vs the kept 2-D
    macrogroup board) and `SortSyllables.runcheck` (prep vs the macrogroup profile
    sort). The shared engine's 'S' check set is now just the profile (ftype)
    check; the primitives are the prep driver's. `SortSyllables` gains
    `SyllablePrep` first in its MRO.

# Version 1.2.90
- The syllable-sort redesign STEP 1 (revert to the clean, segmental-matching
  baseline): removed verify-list PAGINATION (`frontend/sort_ui.py`
  `build_verify_layout` is now a single straight build — first screenful behind a
  wait, then the rest streams in; no pages, no `_render_page`/`_grid_nav`/
  `_verify_goto`, no per-page Wait) and collapsed the `verify()` page loop in
  `backend/core/sorting_engine.py` to a single `wait_window(verifycanary)`.
- Removed the global XWayland workarounds: the `UI.update`/`update_idletasks`
  Wayland no-op overrides and the `on_quit` `-fullscreen` release
  (`frontend/ui_tkinter.py`), the `notdonewarning` log-vs-popup split (back to the
  unconditional "Not Done!" popup, `backend/core/lexicon.py`), and the
  `USING_WAYLAND` flag. `utilities/display.py` is now a tombstone (safe to
  `git rm`). Kept the `faulthandler` SIGUSR1 dumper (`main.py`).
- Rationale: the freeze is designed out by keeping every verify list
  single-page/slice-bounded, not patched per-call-site. Segmental + tone are
  untouched (every removed line was inside a pagination or `USING_WAYLAND` block).
  Syllable's own dedicated prep/sort path lands in STEP 2/3.

# Version 1.2.76
- Release `-fullscreen` before a window is torn down (in `on_quit`), so the
  compositor (Wayland/mutter especially) restores keyboard focus to the window
  underneath promptly instead of leaving a gap where you can't type right after
  exiting a kiosk window. No-op for non-full-screen windows; cleanup()/maybewrite
  runs between the release and the destroy, giving the compositor a beat to act.

# Version 1.2.89
- The syllable-sort redesign: made "revert pagination + the global Wayland hacks
  back to the clean, segmental-matching baseline" the explicit STEP 1, so the
  rebuild starts from known-good code rather than the saga pile.

# Version 1.2.88
- Wrote the syllable-sort redesign: the agreed two-task design (prep =
  3 checks × per-group stable slices ≤150, groups×slices board, dedicated
  `maybeverifysyllables`, misfit→last-slice; sort = macrogroup, gated, 2-D
  board) plus the plan to remove pagination, the cvt='S' branches, and the
  global Wayland hacks. Spec only — no behavior change.

# Version 1.2.87
- Make syllable verify behave like the WORKING segmental verify: SINGLE PAGE,
  no pagination. A sub-agent study of segmental vs syllable confirmed segmental
  verify works because its groups are slice-bounded (one CV-profile in one ps)
  and always fit one page, while syllable's primitive checks (#C/C#/syls) span
  the whole wordlist (~824 words) and are the ONLY verify that paginated — and
  the page TRANSITION is the XWayland freeze. Forcing npages=1 removes the
  transition entirely (the build/wait path is exactly the one segmental uses and
  that has always worked). A large group is tall (column setting manages that,
  as in every other sort) — no freeze. Next: undo the unnecessary global Wayland
  hacks (the update() guard etc.), per Kent.

# Version 1.2.86
- Verify pagination restructured into a page LOOP in verify(), so each page is
  built OUTSIDE its wait_window. Confirmed by logs: page 1 builds (after-ticks
  fire inside wait_window), but page 2 — whose build chain is started from a
  callback nested INSIDE wait_window — stalls at item 1 on XWayland (after-tick
  never wakes the loop). Fix: a nav button now ENDS its page's wait (destroys the
  page's canary) and records the target in `_verify_goto`; verify() then renders
  the next page via `_verify_render_page(page)` OUTSIDE the wait and waits again.
  Every page now builds the way page 1 did (which always worked). Single column,
  OK at the end of the list, per-page Wait on X11/Windows — all unchanged.

# Version 1.2.85
- Verify page transition (still froze after 1.2.84 — dump parked in wait_window,
  page-2 build not progressing): the Back/OK nav buttons live in the content that
  `_render` clears, so clicking one destroyed that very button mid-callback —
  which can wedge Tk event handling and explains why page 1 (no click) builds but
  page 2 (click → self-destroy) stalls. `_goto` now DEFERS `_render` to a fresh
  event-loop tick (`runwindow.after(1, _render)`) so the click returns first.
  Added per-page item-progress logging (item 1, then every 50) to tell a stall
  from a slow (~0.44s/item) build.

# Version 1.2.84
- Verify page transition: on WAYLAND ONLY, build each page IN PLACE (no
  `wait()`/withdraw, no per-page Wait dialog). Confirmed by faulthandler that the
  1.2.82 guard wasn't enough — page 2 still wedged in `wait_window` because the
  per-page Wait WITHDRAWS the mapped kiosk-full-screen run window, and that
  transition deadlocks under XWayland (page 1 builds because it starts
  withdrawn; page 2 withdraws a visible full-screen window). On Wayland the run
  window now stays mapped and drive_work fills items in place (update_idletasks
  skipped by the guard). X11/Windows keep the per-page Wait unchanged — users
  are unaffected, and the in-place build the user rejected globally is confined
  to the dev's Wayland session.

# Version 1.2.83
- Cleanup of the saga-era hacks now that the central Wayland guard (1.2.82)
  exists. Moved the flag to utilities/display.py (USING_WAYLAND) so backend can
  read it. Reverted the wait()/waitdone() `-fullscreen` toggle (it flickered on
  Windows and the guard supersedes it). Gated the on_quit `-fullscreen` release
  to Wayland only. Restored the "Not Done!" popup on X11/Windows (where it works,
  for the actual users) while logging it on Wayland (where the dialog can't show
  over kiosk full-screen). Restored ErrorNotice `-topmost` + the pre-wait_window
  repaint (now guarded → skipped on Wayland), and trimmed the verbose
  debug step-logging added during diagnosis. faulthandler SIGUSR1 dumper kept.

# Version 1.2.82
- Central XWayland guard (Kent's design): detect Wayland once (`USING_WAYLAND`,
  from `XDG_SESSION_TYPE`/`WAYLAND_DISPLAY`) and override `update()` /
  `update_idletasks()` on the `UI` base mixin to skip the synchronous X
  round-trip ON WAYLAND ONLY — the event loop repaints anyway. `UI` is in every
  widget/window's MRO before the tkinter base, so this one override neutralises
  every call site at once; X11/Windows behaviour is unchanged. Restored the
  per-site `update_idletasks()` calls I'd deleted during the saga (Progressbar.
  current, Wait creation) — they now run on X11 and are skipped centrally on
  Wayland. This should fix the verify page-transition freeze at the source (the
  wedge was the ScrollingFrame reconfigure's `update_idletasks` firing as items
  were added during the build).

# Version 1.2.81
- The Wayland freeze audit: recorded the decision to KEEP kiosk full-screen (it's
  for the Windows users' presentation; those users have no XWayland so they don't
  hit the freeze — it's a Linux/Wayland dev-environment issue). Recommendation:
  the dev develops/tests in an Xorg session (zero code, behaves like Windows);
  do NOT rewrite verify to build-in-place (rejected, unneeded); treat removing
  the synchronous-X calls as optional robustness, not an emergency.

# Version 1.2.80
- Added the Wayland freeze audit: a full audit of the XWayland freeze (root
  cause = a synchronous X round-trip — update/update_idletasks/wait_window/grab —
  during a window-state transition deadlocks with mutter) and a principled,
  phased solution, replacing the per-site whack-a-mole. No code changed.

# Version 1.2.79
- Fixed the verify page-transition freeze at its actual source: `Progressbar.
  current()` called `self.update_idletasks()` after setting the value, and
  faulthandler caught the page 1→2 hang wedged in exactly that call (waitprogress
  → progress → current → update_idletasks). That synchronous X round-trip from a
  progress tick deadlocks under XWayland/mutter while the run window is
  backgrounded. Removed it — setting `['value']` updates the bar and the event
  loop repaints it. (The 1.2.76/1.2.78 `-fullscreen` releases were right but not
  sufficient; the progress tick was the real wedge.)

# Version 1.2.78
- `wait()` now releases `-fullscreen` before withdrawing the window to show the
  Wait dialog, and `waitdone()` restores it on reveal — the same fix as on_quit
  (1.2.76), applied to the backgrounding path. This is what should fix the verify
  page 1→2 transition freeze (the per-page Wait withdraws the kiosk-full-screen
  run window; withdrawing a full-screen window under XWayland/mutter is the
  freeze). Single-column pagination kept; no in-place build, no multi-column.

# Version 1.2.77
- REVERTED the 1.2.75 in-place page build (it broke the page 1→2 transition —
  empty content stuck on "loading page 2/5"). Restored the prior per-page build
  (first screenful behind the Wait, then stream). Multi-column auto-widening
  also rejected — columns stay the user's setting. The page-transition freeze
  under XWayland is still open, to be solved without in-place or multi-column.

# Version 1.2.75 (reverted in 1.2.77)
- Tried building each page in place to dodge the per-page withdraw; it broke the
  transition. Reverted.

# Version 1.2.74
- "Not Done!" freeze, unblock: stop popping the ErrorNotice Toplevel from
  `notdonewarning` — just log "NOT DONE: …". The dialog's `__init__` now runs to
  completion (logs through `wait_window returned`, wait=False), so creation is
  fine; the freeze is that the dialog can't get focus/input once the loop idles
  under XWayland+mutter+kiosk-full-screen — parent shown → full-screen blocks
  input; parent withdrawn → transient-parent gone so mutter won't focus it. A
  no-win for a standalone dialog in this context, and it was blocking exit. So
  log instead (FYI; maybesort returns right after anyway). TODO: surface the
  message in a window that already works (task chooser) rather than a dialog.

# Version 1.2.73
- "Not Done!" freeze, likely real cause (to verify): the app runs under
  GNOME/Wayland via XWayland, and BOTH the task window and run window are kiosk
  FULL-SCREEN (takekioskscreen). On XWayland/mutter a normal dialog shown over a
  full-screen window can't get input → app looks frozen (mainloop runs, nothing
  responds/paints — matches the dumps and the "not responsive" report). The
  verify Wait dialog works ONLY because wait() withdraws its full-screen parent
  before showing it. So ErrorNotice now does the same: withdraw the full-screen
  parent while the popup is up (re-adding the withdraw I wrongly removed in
  1.2.72), restore it via on_quit on dismiss. Kept non-modal. UNVERIFIED.

# Version 1.2.72
- "Not Done!" freeze: 4th dump showed it now wedged in `wait_window` (after
  update_idletasks was removed). Conclusion from all dumps: ANY blocking Tk call
  (update_idletasks, wait_window) deadlocks when this popup is shown MODALLY from
  the verify-teardown callback while its parent is withdrawn — and the Wait
  dialog that also froze is modal+withdrawn-parent too, whereas the verify Wait
  that WORKS is non-modal. So: (a) "Not Done!" is now non-modal (wait=False) —
  it's an FYI and maybesort returns right after it anyway; (b) ErrorNotice no
  longer withdraws its parent, so the popup shows over a mapped window with no
  withdrawn-master state to deadlock. faulthandler stays armed.

# Version 1.2.71
- "Not Done!" / Wait freeze: removed the deadlocking call itself. A 2nd
  faulthandler dump showed it STILL wedged in `update_idletasks` after -topmost
  was removed (so -topmost was NOT the cause — wrong again). The deadlocking
  call is `self.update_idletasks()` itself: a synchronous X round-trip that
  never returns on this WM when the popup's parent has just been withdrawn.
  Removed it from both ErrorNotice and the Wait window. ErrorNotice relies on
  the following `wait_window` (a real event loop) to map+paint; the Wait window
  relies on the running main loop. faulthandler stays armed — if it ever wedges
  in `wait_window`/`tkwait` instead, the next dump will say so.

# Version 1.2.70
- Removed `-topmost` from ErrorNotice + the Wait window. NOTE: did NOT fix the
  freeze (a later dump still showed `update_idletasks` wedged) — -topmost was
  not the cause. Kept the removal anyway (harmless; popups are active windows).

# Version 1.2.69
- Freeze diagnostic: faulthandler SIGUSR1 dump now writes to /tmp/azt_stacks.txt
  (a file) instead of stderr, so the stack is easy to retrieve after a hang.

# Version 1.2.68
- "Not Done!" freeze: stop guessing, get ground truth. Reverted 1.2.67's
  parent-withdraw removal — its premise ("non-withdrawn-parent popups don't
  hang") was false: the Wait window (non-withdrawn parent) also hangs. The two
  hanging cases share only being `-topmost` popups that deiconify + do a
  synchronous X round-trip, intermittently (a WM race). Added a faulthandler
  stack-dumper on SIGUSR1 (pid logged at startup) so the next hang dumps the
  exact blocked call — even from inside a C-level Tk/X call — instead of more
  theorizing. (Kept 1.2.67's duplicate-`wait_window` removal.)

# Version 1.2.67 (reverted into 1.2.68)
- Attempted parent-withdraw removal for the freeze; premise was wrong, reverted.

# Version 1.2.66
- Removed `self.lift()` + `self.focus_force()` from ErrorNotice (added in 1.2.57).
  NOTE: this did NOT fix the "Not Done!" freeze — it still hangs at the same
  `deiconified` log line. Worth removing anyway (they were my additions and add
  nothing over `-topmost`), but the freeze is a window-state problem, addressed
  in 1.2.67.

# Version 1.2.65
- Verify OK button keeps its affirmation text (oktext, e.g. "These are all
  consonant initial") with the page indicator appended, instead of being
  replaced by "OK — page x/y". Now "<oktext> — page x/y ▶" (and "…, finish" on
  the last page). That's the statement the user is confirming.

# Version 1.2.64
- Verify wait dialog: keep the prep message ("…verify all the words that are
  consonant initial") AND add the page indicator, instead of replacing the
  message with just "Loading page x/y". Now: "<prep>\n(loading page x/y)".

# Version 1.2.63
- Verify pagination: the OK button is back INSIDE the scroll content, at the end
  of the word list (where it belongs, as in every other sort) — along with the
  Back button — instead of in a separate bar outside the scroll frame. The
  completion sentinel stays separate so it survives per-page rebuilds.
- Replaced the title's "(N remaining)" (which counted verify groups — e.g.
  consonant- + vowel-initial = "2 remaining", useless to the reader) with
  "page x/y".
- "Not Done!" black box: split the post-deiconify steps into separately-logged
  calls (deiconified / lifted / focus_forced / updated). The 12:38 log stopped
  at `deiconify`, so the hang is in deiconify/lift/focus_force — the next run
  will name the exact call.

# Version 1.2.62
- Fixed crash loading SortSyllables directly: `SliceDict.count()` read raw
  `self._profile`, which (a) isn't set before slices are built and (b) never
  gets set for cvt='S' (which tracks its slice in `_S_macrogroup`). The except
  only caught KeyError; now catches AttributeError too → count 0 ("empty,
  because we're still building it"). Flagged in-code that a dedicated syllable
  SliceDict would remove this whole class of cvt='S' special-casing.

# Version 1.2.61
- Verify list is now PAGINATED (confirmed cause: content was 39,079px tall,
  past the ~32,767px X11 frame cap, so lower items couldn't render). Pages of
  VERIFY_PAGE_ITEMS (200) with a Back / "OK — page x/y" nav bar; the final
  page's OK finishes. Pagination fixes only the height — NOT the load — so each
  page keeps the "first screenful first" reveal: VERIFY_FIRST_REVEAL items build
  behind a "Loading page x/y" progress wait, the page reveals, then the rest of
  the page streams in behind it. (Total page count computed up front.)
- "Not Done!" black/frozen popup: still reproduces with the crash gone, so it is
  a SEPARATE pre-existing bug (NOT the TclError I wrongly blamed — that was a
  diagnostic I added in 1.2.57). The log stops inside `ErrorNotice.__init__`, so
  added step-by-step logging there (create / withdraw-parent / label / deiconify
  / update / wait_window) to pinpoint exactly which call blocks the event loop. the `notdonewarning`
  diagnostic called `rw.winfo_viewable()` on the run window, which is normally
  already DESTROYED by the time "Not Done!" fires (the user closed it). That
  raised `TclError: bad window path name`, which propagated out of the after()
  callback and out of `mainloop` — killing the event loop and freezing input.
  All Tk calls in `notdonewarning` are now guarded; confirmed via traceback
  (it pointed straight at lexicon.py:63). Also learned the run window is gone
  when the popup is born — relevant to the black-render investigation.

# Version 1.2.59
- Diagnosing the "buttons disappear on finish" regression. The double-place
  guard did NOT fire, so it isn't a double-build. Most likely cause: the content
  frame exceeds the ~32767px X11 window height limit (824 image-buttons at
  ~90px ≈ 74,000px), so items past the cap can't render. Added a warning that
  logs the content height when it crosses 32000px to confirm. Real fix is a
  design choice (multi-column / pagination / text-only for huge groups).

# Version 1.2.58
- Verify list is now ordered, not a random pile of words: alphabetical by the
  word form. For word-final tests (the 'C#' syllable primitive) it's sorted from
  the END of the word instead, so words with like endings group together.
  (`CheckParameters.is_word_final_check`; sort applied in `verify()`.)

# Version 1.2.57
- Verify-list load now uses the established `wait_and_drive_work` pattern (as in
  "Updating forms…"/"Updating annotations…") instead of a bespoke wait setup:
  - Progress bar now actually moves. It was scaled over the whole list (0→2%
    over the first 24 of 824, then the dialog vanished — looked frozen); it's
    now scaled over the FIRST PAGE, 0→100%.
  - The first page builds behind the wait via `wait_and_drive_work`; on
    completion drive_work fires `waitdone` (reveals the window) and an `on_done`
    callback streams the rest in behind it. The run window starts withdrawn, so
    `wait(prep, thenshow=True)` is set first so `waitdone` actually reveals it.
- End-of-build button overlap ("buttons on top of buttons at the top"):
  instrumented + hardened, root cause not yet confirmed. The reveal no longer
  fires `waitdone()`/`self.update()` from inside the running build generator
  (which forced a relayout mid-build); reveal is driven by drive_work's
  completion. Added a double-place guard that refuses to grid the same item
  index twice and logs if it ever happens — that log will tell us whether the
  overlap is a double-build (guard prevents it) or a canvas redraw artifact (to
  chase next).
- "Not Done!" popup: gave it a keyboard escape hatch (Return/Escape dismiss) and
  forced focus + a full repaint, so it can no longer hard-block when its content
  fails to paint (came up black, OK button invisible, killable only). Added a
  diagnostic logging the run-window wait/viewable state when it appears, to
  pin down the black-render root cause (prior drive_work-cancel fix missed it).

# Version 1.2.56
- Verify-list load, corrected approach. The 1.2.55 reflow theory was WRONG:
  suspending it changed nothing (211s vs 219s = noise), AND it suppressed the
  scroll-frame sizing so the first page never rendered until the very end ("no
  UI until streamed remaining"). The real per-item cost is `set_sense_illustration`
  loading + scaling a unique CAWL image from disk (~0.25s each → ~3.5 min for
  800 words) — irreducible without dropping/deferring images, which we don't
  want. So instead of fighting the total time, the load is now non-blocking:
  - The whole list builds via `drive_work` behind a `ui.Window.wait()` dialog
    that shows a prep message ("On the next page you will verify all the words
    that are <consonant initial / 2 syllables / …>") and a progress bar.
  - The window is revealed the moment the FIRST PAGE is built (a short,
    acknowledged wait), then the remaining items stream in behind the visible,
    usable page while the user reads aloud (which takes far longer than the
    load). `suspend_configure` is no longer used in the verify build.

# Version 1.2.54
- Fixed the "Not Done!" popup getting stuck (black/unresponsive, freezing input
  for ~1 min) when quitting during a big verify-list build. Root cause: the
  build's `drive_work` `after()` chain kept draining the event loop (hundreds of
  per-item illustration loads, back-to-back) even after the user quit, so the
  modal that came up next couldn't paint or take its OK click until the build
  finished. `drive_work` now tracks its pending `after` id and bails early if
  the window is exiting; `on_quit` and `notdonewarning` cancel any in-flight
  chain so quitting frees the loop immediately.

# Version 1.2.53
- Verify list load: build a full first page synchronously (FIRST_VERIFY_ROWS ×
  columns, min FIRST_VERIFY_MIN items) so the window opens with a complete,
  readable first screen, then stream the REST via drive_work in document order
  while the user reads (not scroll-visibility — no images popping in mid-read).
- Diagnostics: log how long `sensesinslicegroup` takes (pre-build item list) and
  how long the first page vs the streamed remainder take to build, so we can see
  exactly where the load time goes rather than guessing.

# Version 1.2.52
- Verify list: columns now follow the user's column setting (as in every other
  sort window), not the number of items in the group. Was
  `bc = buttoncolumns if len(items) >= min_to_multicolumn else 1`; now just the
  setting. `min_to_multicolumn` no longer gates the verify list.

# Version 1.2.51
- Verify list: fixed the items drawing on top of one another in a diagonal
  cascade (and bloating the scroll region). `build_verify_button` gridded the
  per-item button at `column=<the content-grid column>` *inside its own frame*
  instead of `column=0`, so in any multi-column verify each item's button was
  pushed right by its column index — making frames ever-wider, overlapping, and
  few-per-row (hence very tall). Now `column=0`. Pre-existing; bit any
  multi-column verify (multi-column is the user's setting, not group size).

# Version 1.2.50
- SortSyllables verify: fixed the scroll region being ~5× too tall (tiny
  scrollbar with only a few items). The OK "canary" was gridded at a huge
  sentinel row (10**6) to keep it after the progressively-built items, which
  inflated the ScrollingFrame's scrollregion. It's now created up front (so
  verify can still wait on it) but gridded right after the last item — at
  `content.nrows()` for macrosort, or at the end of the `drive_work` populate for
  the normal case.

# Version 1.2.49
- SortSyllables verify:
  - Clear text for the binary/count checks: title, OK button, and instructions
    now name the specific group — "These are all consonant initial" / "Click on
    any that are NOT consonant initial" / title "consonant initial" (via
    `params.syllable_group_name`) — instead of the nonsensical "…whole word
    syllable profile".
  - The verify item list is now built PROGRESSIVELY via `drive_work` instead of
    a synchronous loop, so a big group (e.g. all consonant-initial words —
    hundreds of illustration-laden widgets) paints/shows progress rather than
    freezing the UI for minutes. Item rows are indexed by placed-count.

# Version 1.2.48
- SortSyllables progress board:
  - Only shows once the three primitive checks (#C/C#/syls) are HUMAN-verified —
    macrogroup slices aren't defined by presort alone. Until then it's the
    big-icon board.
  - Zero-syllable counts are nonsense: `_syllable_count` now clamps to ≥1, and
    the presort normalises any existing `syls=0` annotation to `1`.
  - Hierarchical headers indicate the 3-D slice: row 0 = initial
    (consonant/vowel, spanning its finals), row 1 = final (consonant/vowel),
    rows = syllable count.

# Version 1.2.47
- SortSyllables: no sort page for the binary word-initial/word-final checks
  (they're closed classes — like we don't sort-page binaries elsewhere). The
  presort now buckets EVERY word, defaulting un-analyzable forms (capitalised,
  multi-word, out-of-alphabet — e.g. "Big Dipper") to consonant for both
  word-initial and word-final, and logs how many were defaulted so the consonant
  groups can be reviewed for outliers. `presortgroups` is now idempotent (fills
  only missing attributes, preserving confirmed ones, no early-return guard), so
  words a prior presort skipped get bucketed on the next run. The booleans go
  straight to verify (confirm by ear); syls stays an OPEN class (keeps its sort
  page / "Other" — `is_syllable_boolean_check` vs `is_syllable_primitive_check`),
  pending Kent's review of the integer field.

# Version 1.2.46
- SortSyllables board: when there are no macrogroups yet (the #C/C#/syls
  primitives haven't been sorted, so no `#C`/`C#`/`syls` annotations exist), the
  2-D board falls back to the big-icon `makenoboard()` instead of showing an
  empty grid under "Progress for {ps}" — matching the other no-data boards.

# Version 1.2.45
- SortSyllables cyclical redesign — flow, board, and escape hatch (ALL chunks
  now landed; first end-to-end run, untested by me — flow navigation across
  macrogroups and the escape-window layout are the likely iteration points).
  - maybesort: join is gated to the profile check only (the closed #C/C#/syls
    primitives never join); `getanotherskip` suppresses the "Other"/new-group
    button for those closed checks.
  - 2-D progress board: `makeSyllableprogresstable` rewritten to rows = syllable
    count × columns = Beg_End, cells = Beg+count+End macrogroup slices (word
    count, ✓/bordered/active); clicking sets the current slice. `update_active_cell`/
    `sync_active_cell` key on the macrogroup for 'S'.
  - Escape hatch: on the profile sort, a "doesn't belong in this group" button
    opens a window of one-axis moves (flip word-initial/word-final, Shorter,
    Longer) to a named destination cell, re-bucketing the word immediately.
    Configurable macrogroup→prose renderer added on `params`.

# Version 1.2.44
- SortSyllables cyclical redesign — slicing (still mid-migration; not runnable
  until the flow/board/escape land). The 'S' slice is the Beg+count+End
  macrogroup: `params` now owns the macrogroup helpers (`compose_macrogroup`,
  `parse_macrogroup`, `macrogroup_of_sense`, `is_syllable_primitive_check`,
  `SYLLABLE_SLICE_SENTINEL`), and `SliceDict.profile/senses/renewsenses/profiles`
  resolve the sentinel (whole wordlist, for the #C/C#/syls primitives) vs a
  macrogroup (the per-word-form profile check). `Syllables.macrogroup` delegates
  to params. Reverted the stale cvprofile-based 'S' branches in
  `getexamples`/`prefetch_examples` to the annotation path.

# Version 1.2.43
- SortSyllables cyclical redesign — engine data-model (first chunk of an
  all-or-nothing swap; **'S' is mid-migration and not runnable until the
  remaining chunks land** — see the build-status checklist in
  the sort-syllables design). Choice B + slice = Beg+count+End:
  - 'S' checks are now `[#C (word-initial C/V), C# (word-final C/V), syls
    (syllable count), <current ftype = the whole-word profile>]` in
    `renewchecks`/`updatechecksbycvt`. First three run on the whole wordlist and
    compose into a macrogroup slice; the profile check runs within it.
  - `Syllables` mixin rewritten to the annotation channel (like segments): the
    three primitives are seeded by orthography from the computed profile (user
    judges by ear), `macrogroup()` composes Beg_syls_End on the fly, the
    four-attribute presort writes them, and the surface form is never rewritten.
  - Architecture LOCKED in the design doc (slice defs, four checks, annotation
    storage, presort, board, escape hatch) with a remaining-work checklist.
- Still TODO (next): macrogroup slicing (+ revert the stale cvprofile 'S'
  branches), the maybesort flow, the 2-D Beg_End×count board, and the
  escape-hatch window + prose renderer.

# Version 1.2.42
- Docs: the sort-syllables design now specs the agreed **cyclical /
  orthogonal** syllable sort that supersedes the single whole-profile check.
  Four checks — word-initial (C/V), word-final (C/V), #syllables, and
  profile-within-macrogroup — where the first three are closed/determined
  classes (presort+verify, no "other"/no join) that compose (on the fly) into a
  macrogroup, and the fourth is the normal open create+join sort scoped to that
  small bucket. Includes the escape-hatch window (one-axis, immediate re-sort to
  a named destination cell), a configurable (Beg,Count,End)→prose renderer,
  per-attribute power-fault-tolerant persistence, and restoring a 2-D
  Beg_End×count progress board (retiring the 1-D one). No code yet.

# Version 1.2.41
- SortSyllables progress board: replace the hard-coded ⅓-screen budget (1.2.40)
  with `availablexy()` — the same space-measuring mechanism text wrapping uses.
  The board now fits as many uniform columns as the actually-available width
  (screen − siblings, e.g. the prose-status column) allows without overflowing,
  recomputed on `<Visibility>`/`<Configure>`. Adapts to status-frame layout
  changes and translations instead of a fixed fraction.

# Version 1.2.40
- SortSyllables progress board: the `<Configure>`-reflow from 1.2.39 collapsed
  to a single column — the leaderboard ScrollingFrame is `sticky=''`/content-
  sized, so the canvas reports one cell's width, not a viewport. Now wrap to a
  width BUDGET (≈⅓ screen) instead: columns = budget ÷ uniform-cell-width,
  growing as many rows as needed and scrolling vertically. Deterministic, no
  measurement race.

# Version 1.2.39
- SortSyllables progress board now fits the scroll window's width instead of a
  squarish grid: the ScrollingFrame scrolls vertically only, so cells use a
  uniform width (widest label) and the column count is computed from the canvas
  width and recomputed on `<Configure>` (reflow), wrapping to as many rows as
  needed. Still biggest-pile-first, same cell dressing.

# Version 1.2.38
- SortSyllables verify window: stop showing the raw check codes (lc/lx/pl/imp),
  which mean nothing to users, and drop the "sound" grammar that fits C/V/T but
  not whole-word profiles. For cvt='S' the verify title is now "for {prose}"
  (was "for 'lc' ({prose})"), the OK button is "These all have the same {prose}"
  (was "… ({lc})"), the instruction is "…click on any with a different {prose}."
  (no "sound"), and the item name is the cvt name ("Syllable Profile", was
  "lc Group"). C/V/T text is unchanged (their codes/grammar are correct).
- SortSyllables progress board: match the 2D leaderboard cell decorations —
  `padx/pady=0`, `ipadx/ipady=0`, and `highlightthickness=3` (was 4px pad and a
  thinner 2px border).

# Version 1.2.37
- SortSyllables: two distinct group orderings, as intended. The sort-INTO order
  (sort buttons / verify, via `StatusDict.order_groups`) stays shortest→longest;
  the progress board now orders profile piles **biggest→smallest** (by current
  count) so users can attack the largest first — matching how profiles are
  prioritised elsewhere.

# Version 1.2.36
- SortSyllables progress board: the 2D profile×check leaderboard crashed for
  cvt='S' (`KeyError: ('whole-word','lc')` — `activate_cell` looked up a cell
  that the sentinel profile / single check never created). Syllable sorting is
  one pile sorted into profile groups in a single dimension, so it now gets its
  own `StatusFrame.makeSyllableprogresstable`: a squarish grid (≈√n columns) of
  profile cells, each showing the profile and its current count, dressed like
  other sort cells — verified (✓) vs not (bordered) vs active (highlighted).
  Clicking a cell makes that profile the current group (verify can start there).
  `update_active_cell`/`sync_active_cell` now key on the profile group (not
  profile×check) when cvt='S'.

# Version 1.2.35
- SortSyllables tuning (from second run + Kent's direction):
  - One word type at a time: 'S' checks are now gated on `params.ftype()` (like
    other tasks) instead of cycling lc/lx/pl/imp. `updatechecksbycvt`/`renewchecks`
    compute the single current-ftype check for 'S' (kills the wasted empty-check
    passes).
  - Migration: old code wrote the machine profile into the plain
    `…-x-cvprofile` form (the form that's now user data). `ProfileAnalyzer`
    now migrates once, before analysis — if no `…-x-cvprofile_MT` (analysis)
    form exists anywhere for the ftype, the existing plain values are treated as
    old analysis: each is moved to its `_MT` form and the plain form is cleared
    (so stale values like the `CVC=VC=CVC` junk aren't mistaken for confirmed
    data). Idempotent (skips if any `_MT` form already exists).
  - Canonical group order for 'S': syllable profiles are presented
    shortest→longest then alphabetically (`StatusDict.order_groups`), since
    profiles are related to one another (unlike segment/tone groups, which stay
    plain-alphabetical). Replaces the rejected top-N idea — all groups are shown
    (any value may be wrong and is fixed by sorting), just ordered sensibly.
- Docs: CONTEXT.md flags the `S` overload (syllable cvt vs the C/V segment
  macrocategory placeholder vs the sonorant `sdict` class) — safe today, revisit
  if they ever share scope.

# Version 1.2.34
- SortSyllables fixes from first run:
  - The verify/sort window for cvt='S' showed nothing: the page icon / sort
    button resolved `image='S'`, but there was no `'S'` theme photo
    (`Found self.image='S'` error), breaking the window build. Renamed the
    dormant `'CV'` photo key ('ZA alone clear6.png', the syllable image — its
    only reader was the not-offered SortCV task) to `'S'`, so the syllable cvt
    now has its proper icon. Dropped the `'Word'` stopgap and the SortSyllables
    `dobuttonkwargs`/`pageicon` special-cases (the inherited paths now resolve
    `'S'` correctly).
  - Status-frame label "Looking at {profile}…" showed the 'S' sentinel profile
    ("whole-word"); for cvt='S' it now reads "Sorting whole words by syllable
    profile" instead.

# Version 1.2.33
- SortSyllables Phase 1: whole-word syllable-profile sorting, tone-modeled
  (relabel profile groups, never rewrite the surface form). Builds on 1.2.32.
  See the sort-syllables design. NOT yet end-to-end-verified — expect a
  test-iterate pass (esp. the sort/verify/join UI for cvt='S').
  - New `Syllables(Senses)` mixin (lexicon.py): group = the syllable-profile
    string, stored in the sense's cvprofile field; `getitemgroup`/`setitemgroup`
    read/write `cvprofilevalue`; `updateformtoannotations`/`name_new_glyphs` are
    no-ops; `presortgroups` seeds groups from each sense's (machine-seeded)
    profile.
  - `SortSyllables` re-pointed to `(Sort, Syllables, Segments, Task)` — Syllables
    overrides win, Segments supplies shared helpers; dropped the broken
    `presortgroups`/`runcheck` overrides (uses the inherited `Sort.runcheck`).
  - Linchpin: `getprofileofsense` now writes the machine analysis to the
    `…-x-cvprofile_MT` form and keeps the plain (confirmed) form in sync only
    while it still equals the machine guess — preserving any user-confirmed
    value. Slicing keeps reading the plain form (now seed-or-confirmed).
  - `cvt='S'` plumbing: `maybesort` skips the glyph/macrosort phase for 'S';
    `updatesortingstatus` reads groups via `Syllables.getitemgroup`;
    `SliceDict.profile/senses/renewsenses` treat 'S' as a whole-ps slice with a
    sentinel profile; `ExampleDict.getexamples`/`prefetch_examples` fetch 'S'
    example words by cvprofile; `makecvtok` no longer resets 'S' to 'V'.
  - Bug fixes surfaced en route: `renewchecks` 'S' now uses the 'S' check codes
    (lc/lx/pl/imp) instead of all-cvt codes; added the missing `'S'` entry to
    `_cvts` (was a latent `KeyError`).
- Deferred (per Kent): Phase 2 (canonical segmenter / digraph inference /
  faithful reconstruction — the guuest cure) and `TranscribeSyllables` (renaming
  a group e.g. CVCC→CVC via the transcribe page). Design in the doc.

# Version 1.2.32
- Groundwork for syllable-profiles-as-data / `SortSyllables` (see
  the sort-syllables design). Additive, zero behavior change so far:
  - `profilelang(analang, machine=True)` now appends the machine-transcription
    code (`_MT`), mirroring `tonelangname`/`phoneticlangname`; it previously
    ignored its `machine` flag. All existing callers pass the default.
  - Added `Sense.cvprofilemachinevalue(ftype, value)` to read/write the
    machine-analyzed profile in the `…-x-cvprofile_MT` form of the
    `cvprofile_<ftype>` field, alongside (never clobbering) the plain form that
    will hold the user-confirmed profile. No callers yet.
- Design doc: the sort-syllables design records the locked decisions, the
  storage model, the data-integrity LINCHPIN to review (machine→`_MT` write +
  confirmed-first slicing, same boot-overwrite class as the 1.2.14–1.2.20 saga),
  the tone-modeled sort flow, two pre-existing 'S' bugs found, and the Phase-2
  segmentation/digraph-inference design that needs sign-off before coding.

# Version 1.2.31
- Fix (scroll-frame mouse wheel going dead, intermittently, not motion-related):
  replaced the per-`ScrollingFrame` wheel claim/release scheme with a single
  app-wide dispatcher. The old design used a global `bind_all` wheel that each
  frame "claimed" via `<Enter>`/`<Leave>`/`<Map>`/`<Visibility>` plus a deferred,
  pointer-gated `_claim_wheel_if_pointer_inside`. Because scroll frames are built
  inside `with task.waiting(...)`, which *withdraws* the run window and shows a
  separate Wait window, the one-shot claim raced the withdraw/deiconify reveal:
  if `winfo_containing()` didn't resolve to the frame at that single instant
  (pointer elsewhere, or Wait window still overlapping, or position not settled),
  the frame never bound and — since the window reappears under a stationary
  pointer, firing no `<Enter>` — stayed dead until the user moved out and back in.
  Now `Root._on_global_mousewheel` is bound once (`bind_all`) on the real app
  root; on each wheel event it finds the widget under the pointer and scrolls the
  nearest enclosing `ScrollingFrame`. The target is decided at *scroll* time, so
  there is no reveal-timing dependence, no claim/release, and nested/multiple
  scroll frames work too (innermost under the pointer wins). Removed
  `initialize_wheel_bindings`, `_bound_to_mousewheel`, `_unbound_to_mousewheel`,
  `_on_mousewheel*`, `_pointer_inside`, `_bind_wheel_if_pointer_inside`, and
  `_claim_wheel_if_pointer_inside` from `ScrollingFrame`.

# Version 1.2.30
- Docs: corrected `docs/sorting_workflow.svg`. The "Done!" notice does not
  appear between Sort and Verify; `maybesort` flows straight from sorting into
  verification with no dialog. The single "Done!" notice ("...verified and
  distinct!", sorting_engine.py:500-506) fires only once nothing is left to
  sort/verify/join (after naming), and either announces "Moving on to the next
  check/profile!" — restarting the cycle on a new slice — or finishes back to
  the Task Chooser. Diagram now shows Sort→Verify direct and the end-of-cycle
  notice with both branches.

# Version 1.2.29
- Docs: added `docs/sorting_workflow.svg`, a screen-by-screen state diagram of
  the vowel sorting process. Shows every Run-Window screen and dialog the user
  can see — Task Chooser, Sort, "Done!" notice, Verify, Join, then the same
  machine on letters (Macrosort, Verify, Join) and Name/Transcribe — with the
  ↻ next-item self-loops, the rework back-edges (a differing word/group returns
  to sorting; "Go back and join"), the standalone TranscribeV entry, and the
  transient/modal overlays (wait, error notice, VCS commit, compare-letter
  picker).

# Version 1.2.28
- Docs: added `docs/workflow.svg`, a phased pipeline diagram of the user
  workflow from initial data collection through analysis and reporting to the
  two final products (alphabet chart PDF and alphabet comparison booklet PDF),
  with the LIFT lexicon shown as the central read/write store.

# Version 1.2.27
- Fix: adding a word back into a group did not pull that group out of 'done',
  so the user was told "all done" instead of being asked to re-verify the group
  that had changed. Repro: verify a word *out* of a group (the group stays
  verified for its remaining members), then sort that word back *into* the same
  group. `marksortgroup` calls `self.marksorted(sense, group,
  kwargs.get('updateverification'))` to unverify on a sort, but
  `kwargs.get('updateverification')` is `None` when the key is absent (the
  normal sorting case). That `None` reached `StatusDict.update()`, which
  compares `verified == False` exactly — and `None == False` is `False` in
  Python, so neither the add-to-done nor the remove-from-done branch ran. The
  group silently stayed in 'done'. The argument is now coerced with `bool(...)`
  so an ordinary sort always unverifies (the documented intent of that line),
  while `updateverification=True` callers are unaffected. Applies to tone and
  segmental sorts alike.

# Version 1.2.26
- Fix (root cause of the wraplength/off-screen-button bug from 1.2.24): an
  explicit `wraplength` was still being overwritten by the inherited root
  default (1344) even after the `restore_kwargs` guards, so text wrapped far too
  wide and pushed OK/Exit off-screen (e.g. the glyph example got 1344 instead of
  the passed 548). Widgets like `Button` reserve their kwargs *before*
  `super().__init__()` runs — `Button.__init__` calls `self.reserve_kwargs()`
  (popping `wraplength=548` into `self.wraplength`) and only then calls
  `super().__init__()`, which reaches `Childof.inherit()` and unconditionally did
  `setattr(self,'wraplength', parent.wraplength)`, clobbering the reserved 548
  with the parent's 1344. `inherit()` now treats the parent's values as defaults:
  it skips any attribute already set on the widget (`theme`, `wraplength`,
  `renderer`, `exitFlag`), so an explicitly-reserved value wins while the
  inherited default still applies when the widget passed none.

# Version 1.2.25
- Fix: exiting the "Name New Letter" page without naming all glyphs advanced
  the sort to the next activity instead of returning to the task. `maybesort`
  called `name_new_glyphs` and, when it returned unfinished (user exited / went
  back), fell through to the form-update + navigation block — which assumes all
  glyphs are named — and finalized anyway. It now returns to the task in that
  case. (Finishing all names still proceeds normally.)

# Version 1.2.24
- Fix: an explicit `wraplength` passed to a widget was silently overwritten by
  the inherited root default, so text wrapped far too wide and pushed buttons
  (OK, Exit) off-screen on several pages. `Childof.inherit()` copies the
  parent's `wraplength` onto the widget; `Text.restore_kwargs` then did
  `kwargs[k]=getattr(self,k)` unconditionally, clobbering the caller's
  `wraplength=…` with that inherited value before `__init__` read it (e.g. the
  glyph example got 1344 instead of 548). `restore_kwargs` now only re-injects a
  value that was actually reserved out of kwargs — it no longer overwrites a
  kwarg that's still explicitly present — so explicit `wraplength` wins while the
  inherited default still applies when none was given.

# Version 1.2.23
- Cleanup: removed the dead pre-helper segmental glyph-naming path from the
  Transcribe task, so `polygraphwarn` now lives in exactly one place
  (`GlyphTranscribeHelper`) instead of being duplicated. Segmental letter
  naming (TranscribeS/V/C and Sort.name_new_glyphs) already ran through the
  helper; the base `Transcribe` still carried the old implementation
  (`polygraphwarn`, `submitform`'s `cvt != 'T'` branch, and `TranscribeS.done`),
  reachable only via the unwired `TranscribeS.done`. Deleted those. Tone is
  unaffected: `Transcribe.submitform` keeps its tone branch verbatim, and
  `TranscribeT`'s own window/handlers are untouched.

# Version 1.2.22
- Fix: clicking OK on the "Name New Letter" page did nothing (logged
  "GlyphTranscribe done" then silently failed). `GlyphTranscribeHelper.submitform`
  called `polygraphwarn`, which delegated to `self.task.polygraphwarn` — but the
  helper is shared between the Transcribe task (which defines it) and
  `Sort.name_new_glyphs`, whose task (`SortV`/`SortC`) does not, so it raised
  `AttributeError` (swallowed by the Tk button callback). Made the helper's
  `polygraphwarn` self-contained, using its own `group`/`program`/`analang`/`cvt`,
  so it works regardless of which task drives it.

# Version 1.2.21
- Fix: text entry fields didn't track the `textvariable` passed to them, so any
  logic driven by that variable's trace never fired — most visibly the "Name
  New Letter" page, which stayed stuck on "Give a name for this group!" with OK
  disabled even after typing a name. `EntryField.__init__` ended with
  `super().post_tk_init()` instead of `self.post_tk_init()`, skipping
  `EntryField`'s own `post_tk_init` that re-binds the Entry to the caller's
  variable (needed because `reserve_kwargs` pops `textvariable` out of kwargs,
  leaving the Entry on a throwaway `StringVar`). Now calls `self.post_tk_init()`
  like every other widget, so the Entry tracks the caller's variable and its
  `<write>` traces fire on input.

# Version 1.2.20
- Fix (root cause of the persistence bugs): `ConfigManager` now loads its JSON
  on construction. Previously `get`/`set`/`save` all acted on an in-memory
  `self.data` that stayed empty until some caller happened to call `load()`, so
  a fresh/unloaded manager returned defaults on read and clobbered on-disk
  sibling keys on write. That root caused the migration and legacy-reader
  clobbers, and two more latent instances: `store_analang`
  (frontend/ui_shell.py — `save_all()` wrote empty domains over the template
  DB) and `file_parser` (`mgr.project.get('analang')` always returned None).
  Loading in `__init__` makes a fresh manager correct by default (reads see
  real data, writes merge). Verified migration still runs before the manager is
  built, so it sees migrated data.

# Version 1.2.19
- Fix: macrosort glyph-member buttons rendered blank (glyph name + check name,
  but no word/image), even though the example data was present. `make_sgbf`
  passes `gridwait=True` for the member frame, but `gridwait` was in neither
  `frameargs` nor `unbuttonargs`, so it leaked through `buttonkwargs()` into the
  member's child buttons. Each button then ran grid → grid_remove → (gridwait)
  return-without-restore, leaving the buttons permanently `grid_remove`d (frame
  reqwidth collapsed to 1px). Added `gridwait` to `unbuttonargs` so it's a
  frame-only kwarg and never reaches child buttons. (Only macrosort hit this;
  regular sort buttons aren't built with `gridwait`.)

# Version 1.2.18
- Fix (data loss): the legacy-reader clobber fixed for status in 1.2.15 also
  affected every other domain whose data is spread across attributes rather
  than a single same-named key — notably `alphabet` (`glyph_members`,
  `glyphdict`, `glyphs_distinguished`), plus `defaults`, `profiledata`,
  `soundsettings`. The 1.2.15 guard only skipped the legacy reader when the
  setting name was itself a JSON key (status/toneframes), so those other
  domains were still overwritten by their frozen legacy `.ini`/`.dat` on every
  load (e.g. glyph membership reset to the pre-migration alphabet). The guard
  now skips the legacy reader whenever the JSON domain supplied any content.

# Version 1.2.17
- Fix: mouse wheel again not scrolling a frame built under a stationary pointer
  — a regression from the 1.2.13 fix. The sort-button frame builds behind the
  "Sorting words..." wait dialog, so its `<Map>` fired while it was obscured/
  unsized and the pointer-inside check failed (and no `<Enter>` follows a still
  pointer). The wheel check now also runs on `<Visibility>` (frame revealed when
  the wait dialog closes) and is deferred to `after_idle` so geometry is settled
  before testing containment.

# Version 1.2.16
- Fix (data loss): the legacy→JSON settings migration ran on every boot and
  overwrote the JSON domain files with the frozen legacy `.dat`/`.ini`
  snapshot. Because the legacy files are never updated or removed, each boot
  reset every domain — most visibly the sort status — to its pre-migration
  state, wiping work saved since (e.g. CVC sort progress, while the older CV
  data in the legacy file survived). `MigrationManager.migrate()` now skips any
  domain whose JSON file already exists, making migration strictly one-time;
  once the app owns a domain's JSON it is authoritative.

# Version 1.2.15
- Fix (data loss): freshly-saved sorting status was wiped on the next boot. With
  status now persisting to the JSON `.data.json` domain (1.2.14), the legacy
  `.ini`/`.dat` reader in `loadsettingsfile` — intended only for migration —
  still ran after the JSON load and, for `status`/`toneframes`, rebuilt the
  object unconditionally from the frozen pre-migration legacy file, overwriting
  the JSON-loaded data. The next write then persisted that clobbered status, so
  CVC (and other) sort progress vanished every restart. The legacy reader is now
  skipped once the JSON domain has supplied the setting (migration still works
  when JSON has no data yet).

# Version 1.2.14
- Fix (data loss): sorting status was never written to disk, so all sort/verify
  progress — including the `presorted` flag — was lost on every reboot (which
  is why presorting re-ran on startup). `storesettingsfile` set `d` to the raw
  `program.status` object (keyed by cvt: V/C/T) for `status`/`toneframes`, then
  filtered `d`'s keys against the data domain's *attribute* names; nothing
  matched, so `domain_data` was empty and the save was silently skipped. The
  object is now wrapped under its attribute name (`{setting: obj}`) so it is
  actually persisted to the `.data.json` domain file and reloaded on boot.

# Version 1.2.13
- Fix: scrolling frames now respond to the mouse wheel when the pointer is
  already inside one at build time. The wheel binding is global (`bind_all`),
  and `ScrollingFrame` used to grab it unconditionally on construction, so
  whichever frame was built last captured the wheel regardless of pointer
  location — and a frame built under a stationary pointer (which fires no
  `<Enter>`) stayed unscrollable until the user left and re-entered it. The
  frame now claims the wheel on `<Map>` only when the pointer is actually
  inside it (matched by widget-path prefix, so child widgets count too).

# Version 1.2.12
- Perf: `maybesort` no longer re-derives the entire lexicon's sorting status on
  every pass. Only the current `(cvt, ps, profile)` slice can have changed
  since the last pass, and navigation reads sibling slices' flags from their
  last build, so it now rebuilds just the current slice via
  `reloadstatusdatabycvtpsprofile` (the current check rebuilt last, since
  `updatesortingstatus` overwrites the shared `_sensestosort`). This drops the
  per-pass whole-lexicon `annotation_values_by_ps_profile` walk, the redundant
  `load_ps_profiles` (already done once at LIFT load), and the global
  `clear_all_groups`.
- Perf: skip the status rebuild entirely when nothing was written since the
  last rebuild and the slice is unchanged. A `program.status_dirty` flag is set
  on every LIFT write (`maybewrite`) and cleared after the rebuild.

# Version 1.2.11
- Fix: "No groups to sort into!" with all groups empty after removing items
  from a group. `maybesort` kicked off the status reload via the asynchronous
  `drive_work` (which defers continuation through `after()`), then immediately
  read the status to sort. Because `reloadstatusdata` clears every group up
  front and only repopulates across its yields — and the cull cleanup runs
  only on completion — the sort read a freshly-blanked groups dict with stale
  `done`. Now `maybesort` drains the reload synchronously (and runs cleanup)
  before reading status, matching every other `reloadstatusdata` caller. The
  reload's heavy work is front-loaded, so async chunking gave no benefit here.

# Version 1.0.1
- Extracted syllable profile analysis from Settings into ProfileAnalyzer (backend/core/profiles.py)
- Deleted dead profiles.py at repo root
- Settings now delegates profile analysis to program.profiles; file persistence stays in Settings

# Version 1.0.0
- Alphabet chart up and printing
- ps-profile sort groups now sorting in to glyph/letter groups
- French translation 80% done
- Machine translations for some of Chinese, Spanish, and Arabic

# Version 0.9.11
- Finished parsing, though not always used. There is now a task to add and parse words in one step, and another to parse words added earlier.
- use of pictures (some from open clipart, first 110 from stability)

# Version 0.9.8
- initial Git integration should now be smooth, with initial clone and init, both for data and a flash drive
- demo database creation now in Choose LIFT database dialog. Can be specific to any gloss language in the stock CAWL.

# Version 0.9.7
- Substantial reworking of reports, which all now run in the background, and with improved initial placement of tables.
- Git integration works, both for updating A-Z+T and for language data. If your data is in a git repository, A-Z+T can make automatic commits for you, as well as pull and push from/to a respository on flash drive for sharing.

# Version 0.9.4
## Zulgo workshop tweaks
- lots of issues surrounding weird interface on their computer. For instance, the square consonant pushes everything off their screen, becausae of large space in buttons...
- A number of additions to make the update process smoother (now you can restart or retry, as appropriate, from the notification window)
- Multiple attempts to fix auto-reboot on Windows —sorry, nothing working yet.

# Version 0.9.3
  - Consonant and vowel sorting and renaming done, **except for renames that change Syllable profiles**
    - If you change syllable profiles (e.g., change o>ou, or iy>i), your results will not be predictable. I recommend if you do this, immediately restart A-Z+T, and redo a syllable profile analysis. I am working to account for this, but am not done yet.

# Version 0.9.2
- Windows batch file now
  - downloads and installs from USER/Downloads
  - gives user indication of download size in advance
  - makes unique names for repo and program link
- Fixed bug where functions called for objects created after wordlist collection, when wordlist collection wasn't done yet.
- If analang is guessed by filename, go back and tell lift object about it (at least for pss dict)
- Guide for OWLs used to FLEx

# Version 0.9.1
- SILCAWL now converts template ps to local values
- Set up ps sublcass to use '{}-infl-class'.format(self.kwargs['ps'] trait
- Set up morphtype trait URL
- Use button column variable to give up to three columns for sorting
- fixed bug leaving old sound file links
- removed MS Windows filename illegal characters from sound file names
- fixed scaling problem for smaller screens (had made big buttons)

# Version 0.9
- Rendering works now with Charis 6.0 font name, and more efficiently
- fixed screen scaling
- added new icons to better distinguish tasks
- fixed soundcard bug, removed buggy parameter option
- scroll sound card options, remove from default tasks
- remove wordy messages, move to tooltips
- improve logic for empty or missing data nodes
- added hg ignore functionality, with some defaults

# Version 0.8.9
- Complete rework of UI, now task oriented, with tasks divided by data collection and analysis functions.
- mercurial (if installed) now adds
  - ProfileData.dat
  - ToneFrames.dat
  - VerificationStatus.dat
- put UF fields in form/text nodes
- (non)-default report now more intuitive. If sort since last report, report runs again.
- User also has button to rerun analysis manually.
- Check for sound card now shows on every sound task beginning.

# Version 0.8.7
- changed .py config files to .ini and .dat, with clearer and simpler syntax. This should automatically migrate, but please let me know if it doesn't.
- should put those files into hg repository
- sendpraat should now be working, if installed
- massive changes under the hood:
  - ui.py extracted
  - new objects for examples, parameters
  - Hg should now track all .dat files (not .ini, per user)

# Version 0.8.6
- added referify data for current subgroup
- give warning if user is going to undo analysis regroupings
- mark a sensid to sort again without losing the sound file attached to it.
- major overhaul to LIFT urls, including class to generate them and catalog to store them
- major overhaul to framed data, including class to generate and catalog to store
- Added comparison group button for rename framed group window (to help with transcriptions)
- added actual groups by datapoint for non-default tone reports
- Reworked and multiple improvements to naming groups:
  - playable buttons
  - praat link to sound file
  - comparison button(s)
  - navigation buttons to continue through groups
- added interpretation of glottal stop into sdistinctions.
- added settings for interpretation of trigraphs and digraphs
- multiple fixes to segment interpretation settings
- set up mail of bug report, and links to webpage documentation

# Version 0.8.5
- reworked buttons and UI on transcription window
- comparison option for transcription window
- refresh group buttons now iterate through list (only random on first try)
- context menu to hide group names, in case they are distracting
- status table key and refresh/save settings option in upper left corner
- added rendering field where entries may contain combining characters that don't otherwise show up (in entry fields).
- Added SILCAWL (for later use)
- Prepped addition of XLP transforms
- Improved logic for next frame in transcription window, more sensible, less breaky
- added landscape option for sections, used when summary table is more than 6 columns wide
- split tables over seven columns wide into multiple tables
- call praat in recording buttonframe and in playable groupbutton (with tooltips)
- end cleanly on exit
- new FramedData and related classes
- fix problem with empty tone group node not presented for sorting

# Version 0.8.4
- added number of groups to XLP table
- non-default reports now end with 'mod' in filename
- added table of frame values for join UF groups window
- name groups doesn't crash on no groups selected; guesses
- redo group rename UI, add unsort button
- Various UI and documentation improvements
- Added button to rename groups which pulls a sense from that group (if the analyst decides it doesn't belong, to mark for resorting)

# Version 0.8.3
- fixed wav file link problem; now filename only in LIFT, relative link in reports.
- constrained search for language forms to analang (for multilingual dictionaries)
- don't crash on weird senseids
- fixed error on sound card not found to just not play (instead of crashing)
- fixed error of crash on PIL not installed.
- fixed error on trying data again
- updated documentation
- Made a simple output with characters that make invalid words (and the number of words impacted), so people can see them before noticing that words are just not there.
- Added context menu to make smaller font theme, for where that is helpful.
- set record button frame to notify user (and not make live buttons) where there is not audiolang set.
- only auto-add link if audiolang is specified.
- fixed window exit issues
- fixed numerous crashes on window exit
- removed final "\_" in sound filenames, left in legacy forms
- improved detection of screen resolution
- ratio of actual/expected resolution used to scale fonts an images, so it should look the (more or less) same whatever the resolution is.
- store font image renderings for later use, and use them
- XLP: don't print empty listWords, and don't print examples without at least one listWord
- autorefresh on playable buttons, if there is no sound file to play (up to the number of words to pick from, then give up)

# Version 0.8.2
- moved PyAudio functions to module, improved function
- Added glottal stop distinctions similar to Nasal distinctions
- Added redo status file (will not redo verification status, but will recover groups.)
    - Iterates across profilesbysense entries for ps and profile
    - looks into LIFT file for groups present
- added main_buggy.py and more logging in exception tracker
- cleaned up blipping on wait window
- checked on wait window in verifyT
- added ps and type buttons to all status boards
- fixed pl/imp not appearing on recording screen
- added field name (pl/imp) to filenames
- Every setting now has at least one button
- Context menu working correctly
- fixed but where CV type wouldn't set with ad hoc group as profile (it now resets/guesses the profile)
- New file name schema is working correctly field name (and type if name='field')
- new updatestatuslift, to add verification info to lift file, including removing on unverification, etc. Status is now stored in the LIFT file, for each sense.
- reduced writes to LIFT file, where AZT iterated across multiple changes
- fixed some syntax errors
- fixed MS Windows Unicode issue
- added user accessible switch between labels and buttons on the main screen (via context menu)
- cleaned up exiting fuctions
- fixed recording filename problems
- updated writing to lift file
- updated references to updatestatus with appropriate updatestatuslift calls
   - check name changes on groups and frame names
- removed "different" button from sort page, until at least one button is there
- added window to rename surface groups with a single button (with refresh) for the group, to play sound. This is a modification of the rename while verifying window (but with sound button, and next group button)
- fixed nbsp printing out as code point

# Version 0.8
- set up ad hoc groups to be more permanent:
    - saved to file
    - reloaded after reanalysis
- fixed scrolling window not wide enough in frame dialog
- numerous minor fixes
- set up on different input and output sound cards
- tone frames window now scrolls
- temporary fix for reconfigure scrolling window frame problem
- made function to add link if sound file is there (does nothing if link already there).
    - set up alternation, to accept either sound file nomenclature: w/wo location
- moved check analyses up to point of changing frame or profile (as appropriate), to keep from continuing to run it at other times.
- Set title in add/mod ad hoc group window to indicate if adding or modding
- split and regularized profilecountsValid and profilecountsValidwAdHoc.
- for Join window, don't ask if only one (avoid nonsensical "these are all different").
- Join window now removes second group from groups variable.
- included profile count in status table.
- make refresh example button only appear if there are at least two examples to pick from
- make status table into buttons for cells, which set profile and frame. (from CH)
- fixed sort logic to exit on exit (moved on), including recursive joinT funtions
- toneframetodo is now sensitive to the need to sort, as well as verification.
    - so "next frame" will give you the next frame with unsorted data, even if the known groups are all marked as verified.
- gettonegroups now removes groups from the list of verified groups, if they aren't actually in the lift file.
- observation that joinT page was (at least sometimes) removing an item (at least) from a group (at least), then giving the join page again, resulting in one less group in at least one case (sorting five elements over four groups). The tone report shows a group of [''] for that element, which is no longer in the join list of buttons.
    - This issue was caused by underspecificity in lift.rmexfields()
- Status table scrolls now
- made ps title a button to change ps
- made sort button in largest title case, with more padding
- highlight active cell (or row, if no frame)
- put refresh button on left (to not move)
- On 'finished sorting' window: include profile in title, rework next buttons
- Tooltips added in multiple locations

# Version 0.7
- truncate definitions after three words or before parentheses
- group names in status table now listed if any is non-integer; otherwise counts
- skip verification if zero or one item in group.
- kicked quit up to tone recording
- quit after ten scroll frame configurations
- For recording windows, added a "skip to next undone"
- basic report includes co-ocurrance tables
- fixed addframe button not showing up with longer defninitions (moved to left)
- removed underlining in table headers (to italics)
- Removed invalid from prioritized lists (of words to record, profiles to select)
- removed function which was creating duplicate references to the same recording
- Sortǃ Now selects frame and continues, rather than making user hit sort again.
- CV gui report now making its own runwindow (not trying to reuse old one)
- change frame menu should be like change profile
- prioritized group and frame ordering on tone output, according to new function for comparing sets of dictionaries.
    - similar groups in each axis should now be more or less together.
- Added explanation with explicit statement of structured ordering of groups to XLP output.
- moved self.tonegroups to self.status[self.type][self.ps][self.profile][self.name]['groups']
- No longer writing ui_lang.py on each run
- Breaking lines importing to XLP (for column headers)
- indicating progress verified/present and sorted status in main window (with !)
- dictionaries written to settings files are now pretty printed, for easier (human) reading.
- conversion to new status schema is now automatic, once any work is done on a ps-profile slice.
- Added logic for manual adjustment of tone groups
  - Separatee out logic to draft tone groups; you can now run tone report with or without analysis (without in advanced menu)
  - Allow creation of reports without auto drafting (in advanced menu)
  - document new tone groups functions

# Version 0.6.2
- Added new digraphs and trigraphs for idiosyncratic Chufie' orthography
- made crash logs zipped and ready to send
- reports now exclude final N if appropriate to settings.
- store and reuse examples for tone groups, assuming they remain relevant.
    - unless removed by refresh button
    - relevance is determined by presence in group to check, so all will be reset on ps-profile and/or frame change.
- frame names now included in recording filenames

### UI
- New buttons to allow user to ask for a different comparison word for tone group
    - These seem to be working
    - with icon
- added thin themed vertical scrollbars
- clarified instructions when there is no tone frame yet.
- Added distinction for recording of dictionary words:
    - Record button gives slice of data as indicated on the main screen (selected ps-profile)
    - Menu (Do/Recording/Record Dictionary words...) gives a page for each slice, starting with largest
- made troughs on scrollbar follow theme (at least on Linux)
- Improved join page visibility (button to label, not button recreated)
- Added wait window to page creation and page final processing functions
- Fixed/improved JoinT appearance and function
- Added window with error message if tone group rename function attempts to use a name already in use.
- windows now (mostly?) on the screen for MS Windows
- Fixed problem where skipping first word in sort created a group button
- reverse selection of examples for recording; they now appear most recent first.
- put recording buttons on the left, so they would never be pushed off the screen
- pulled words submenu, made ps and profile selection in main "change" menu
- New Add/Modify Ad Hoc sorting pages
    - multiple tweaks to form
- New (Advanced) window to set user option for number of tone examples to record (1,5,100, or 1000)
- Add Frame window now removed check session (on bottom) on any keypress, in any field on the page (this should keep users from changing the information in the fields, then submitting before those changes are checked.)
- buttons for next CV profile on done screens:
    - Recording: next CV profile  
    - Sorting: next Frame or new frame, next CV profile or ps   
- show count of batch numbers on recording screen (x/y), where y is the total number per group you asked for.
- now resolve automatically conflicts between profile and type of check.
    - ad hoc sort group definition/modification/selection sets check type to Tone.
    - Selecting anything other than Tone in the menu changes to a CV profile.

### Under the Hood
- fixed problem with empty examples and tonevalues
- improved calculation of column width inside scrolling frame (not great, but better)
- cleaned up exit on a couple functions
- set file write to a .part file, until finished, before overwriting lift
- fixed some internals that were causing crashes on particular data.
- fixed sound card settings window overwriting settings
- converted ww=Wait(parent) to window method (with self.ww=Wait(self))
- implemented double canary system, to allow for joinT to progress without destroying and remaking page
+ Added treatment of long vowels, similar to consonant distinctions/interpretation
    + lift.s['VV'] includes xx for x in lift.s['V'] (though there is no VV regex made, as it would be superfluous)
    + lift.s['Vː'] includes x:, and xː (if both ':' and 'ː' are in the database) for x in lift.s['V'].
    -? Long vowels (lift.s['Vː'] or VV>V) require the same V formulation on both Vs:
        - VdVd and dVdV are OK, but not dVVd and VddV.
    + lift.s['V'] includes lift.s['d'], if present
    + lift.s['VV'] is interpretable as V, VV, or Vː
    + These lists test what is actually there before making the regexs...
    + diacritics now in vowel variables
- add tone frame shouldn't add the frame anywhere until final check completed
- Add morpheme now allows skipping any gloss language, and doesn't create gloss or definition nodes, as appropriate.
- Function to remove extra example fields (added by Chorus?), running now on each load

# Version 0.6.1
- cleanup of exceptions on code running after windows closed.
- fixed logic in sort/verify/join and recording windows
- set logic to record just one (selected) slice of lexicon for lc/lx recordings
    - There is no setting for this yet, just quick to change the code
    - skip button only when doing multiple pages.
- Reworking of regex for V and C combinations
    - All bfj characters are now taken up by regexs


# Version 0.6
- fixed numerous report problems (should be mostly working now)
- Implemented XLingPaper export (at least beginning)
    - Organized data written to valid XLP XML file, which compiles to PDF in XXE.
    - data is written from entry lc/lx or sense examples, as appropriate
    - If a sound file exists, it is linked in XLP to the data form.
    - There are three report options:
        - Basic, for top ps-profile combos (Menu)
        - Just data as currently filtered (click on C/V "Sort" button)
        - Tone report, with examples (Menu)

## UI
- removed subcheck from main screen, at least until we are using it again

## Bug fixes
- Analysis lang is correctly treated on change (triggering reanalysis)

## Under the hood
- cleaned up report with close() method

# Version 0.5
- made help:about scroll
- fixed multiple sense glosses pulled into CV reports (now senses are sorted individually)
- added linebreaks to tone frame definition window, to keep it on the page

# prioritization
- We now guess analysis language (when unspecified) based on the one with the most appearances.
- User can now distinguish C,N,N#,G, and S as desired, NC and CG can be that, C or CC.

## UI
- Added page to instruct A-Z+T how to distinguish certain segment classes
- removed redo profile analysis from easy temptation
- Second gloss now showing for lc/lx recording page
- C/V check now just outputs filter by ps-profile; buttons no longer cause a crash.

### Under the Hood
- added variables for version number and program name, added to help:about
- Fixed bug where recording settings aren't being reused
- clean up code to organize functions in groups
- removed profile from recording names (so analysis changes don't require file name changes)
- set lc recordings to go on entries, not senses.
- variables to (potentially) distinguish nasals, glides, and other sonorants from other consonants
- Set menus to have 'Redo' set, for advanced things (incl. profile analysis - get this off the beaten path!)
- removed invalid check from profilecheck
- set up log to run by default, working in modules: seems to be working in MS Windows
- added check and warning for fr or en encoded lc/lx data (<10 examples)
- Fine grained logging works now (log.log(1,x))
- Added exceptions to logs, both from python and tkinter
- Analysis language guessing seems to work on various lift files.
- distinguished between segment type distinctions x[N,C,G,S] and segment combination x[CG,NC,NCG,NCS] distinctions, which are non boolean (as xy, as CC, or as C).
  - set up init init, check, and UI to work with new variables
- set getresults to use profile data, so it doesn't pick up <ch> = CC.

# Version 0.4
## new features:
### Functions
- New page ("Record dictionary words") to record and store links in one of the following (the last two have a number of possible names in field[@type={possible name}]; the tool currently guesses from a number of options, based on what is in the lift database):
    - lexical-unit/form[@lang=voicelang]/text
    - citation/form[@lang=voicelang]/text
    - {pluralname}/form[@lang=voicelang]/text
    - {imperativename}/form[@lang=voicelang]/text

### UI
- New `wait` window for longer tasks (reports, recording)
- Record button now works for different contexts, by `self.type`:
    - T: tone report (as was done before)
    - C,V: citation forms (new page? plural, other forms? all <form @lang/>)
- "Record dictionary words" page also accessible through record menu
- added check for parameters before making recording windows
- added button for next group in citation recording pages, distinct from exit.

### Bugs
- fixed problem with dot (.) in directory name

# Version 0.3.1
## new features:
### prioritization
- now assumes *every* setting for initial startup
    - check type should be `Vowel` until selected otherwise
    - assumes most populous ps-profile filter, until another is chosen.
        - new function to determine most populous syllable profile, with its ps
        - runs (and refreshes) with other syllable profiles on certain startups
        - selects most restrictive check available for profile (i.e. CVCV vowel checks start with V1=V2, not V1 or V2)
        - selects most populous V or C to check first
          - for CV checks, asks user which C and V (can't really guess that)
- C, V and profile selection dialogs now sorted by (included) counts, for the user to select based on frequency
    - counts are for valid data by ps, in the whole database

### reports

- CV report now takes most populous syllable profiles, and runs all checks
    - most restrictive (e.g., V1=V2) first
    - includes data only once per Sn (not in V1 or V2 if in V1=V2, nor in C1 or C2 if in C1=C2)
    - repeats data selected for by another Sn (C1 and V1 both is OK, for CV profile)

### Useability
- only question required on first open (for now) is C,V,CV, or T; everything else has an initial assumed value (though still changeable through the menus).
- `Record` button on main window, with unencombered icon
- `checkcheck` picks the most numerous profile, along with it's ps.
- label method to wrap on availablexy
- main window displays number of words in current ps-profile filter
- new (Advanced) menu option to redo syllable profile analysis
- Sort now ask user to affirm "This word is OK in this frame" on first word.
- added second gloss fields to tone frame addition window
- added second gloss (now by iso code) to getframeddata
- Trimmed down settings that are reset by another to a few essentials
    - checkcheck (flash) only when a setting is actually changed.
    - subcheck, if current values are appropriate to selected values.
- Join dialog is now more intuitive: one window with a single reset frame on select, instructions ask user to select two groups (as opposed to one, then the other). The first selection sets the first variable (as before), but leaves text in place, now as a label --other buttons remain.

## bug fixes:
### Useability

- make all file open options with `encoding='utf-8'`
- Fixed issue where `exit` sorted into last group; now just exits sorting.
- remove `lift_url.py` from repo
    - if non file found in `lift_url.py`, rejects and asks for a file.
    - if non-LIFT file is given, AZT quits on an exception, with console and UI message, and deletes `lift_url.py`.
- fixed C/V report
- fixed missing frames on tone checks --asks user to define a frame if none there.
- reworked buggy distinction of integer and named groups
- removed Noform Nogloss entries from recording screen
- resolved problem of leaving triage resulting in incorrect sorting
- now guesses:
    - UI language (via gloss, which is in turn guessed from database)
    - Analysis language
    - Gloss languages
- fixed problems with recording settings and file names

### UI
- Added icons to distinguish sort and verify pages, as well as join pages
- resolved `joinT` second window problem with the scrolling frame
- fixed scrolling frame problems
- removed (inappropriate) tone group designation from items on tone up report
- syllable profile and vowel windows now scroll

### Under the hood
- framed script now addresses both senses and examples
- fixed problems that arise from empty form (cut processing of those records)
- group name references now use int() instead of len()
- remove requirement for location key in tone frames
- gloss and form usage removed from self.`toneframes` references in `getframeddata` --now iso codes
- changed `lift.py` functions (`addexamplefields`,`addpronunciationfields`,
  `exampleisnotsameasnew`,`exampleissameasnew`) to work on iso codes
- Changed references to `getframeddata` with ['gloss'] or ['form'] to iso (['formatted'] and ['tonegroup'] OK)
- reworked `addexamplefields` and dependent functions to work with iso gloss/forms
- `self.toneframes` references with form and gloss converted to iso
- fixed references to self.name which iterate. They are now stored and reset (just `name` and `subcheck` in and wordsbypsprofilechecksubcheck, but also `type`, `ps`, and `profile` fixed in basicreport)
- added checks to checkcheck to zero out obsoleted settings (not valid for new setting)
- Fixed iteration reset problems for self.subcheck, other variables

# Version 0.3 (November 2020)
## language and search parameters
- logic to make appropriate assumptions
- UI menus for changing parameters
- current parameters indicated in UI (main window)

##Search basics
- data filtering by part of speech (grammatical category) and syllable profile
- basic search (no checks yet) for vowels
- basic search (no checks yet) for consonants
- basic search (no checks yet) for consonant-vowel combinations

## Tone frame checks:
- Tone frame definitions (in advanced menu, should be done by a linguist)
- Sort page to sort filtered data into groups (for a given tone frame)
- Verify page to remove items that don't belong in a given group
- Join page to combine groups with the same surface tone in that frame
    - this can be called from the Advanced menu at any time
- Iterative logic to Sort, Verify, and Join until all of the following are true (at the same time):
    - no words are unsorted (except for those intentionally skipped)
    - the user affirms that each group is just one thing
    - the user affirms that each group is distinct from other groups
- user can change to another frame, profile or part of speech at any time

## Recording
- Once some is done, recording is possible (via Advanced menu)
- dialog to set and test sound card and recording parameters
- Words selected by analyzed tone group, one per group, then a second, etc. up to 15 (currently)
- each context/frame where a word has been sorted is presented for recording
- recording is done by click-speak-release on a single `record` button.
- once recorded, the user is presented with buttons to play and/or redo the recording.

## Progress
- the type of search (Consonant, Vowel, Consonant-Vowel, or Tone) is indicated by an icon on the `Sort` button on the lower left of the main window.
- the right side of the main window shows a table of progress, once some sorting has been done
    - for one check type at a time (the current check type)
    - for one grammatical category at a time (the current grammatical category)
    - The table is organized by syllable profile v subgrouping
    - cell contents count the number of groups, if unnamed
    - cell contents list groups, if named
