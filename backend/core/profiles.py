# coding=UTF-8
"""Syllable profile analysis: builds CV profiles for every sense in the database.

Extracted from settings/__init__.py — this is computational analysis,
not settings read/write.
"""
from utilities import logsetup, rx
from utilities.utilities import setnesteddictval
from utilities.i18n import _
from backend.core.analysis import SliceDict, SyllableSliceDict
from backend.core import casing
from backend.core import locations
# (Kent 2026-12-04: primitives renamed #C→#_, C#→_#)
from backend.core.analysis_inputs import (PRIM_INITIAL, PRIM_FINAL,
                                          LEGACY_PRIMITIVE_KEYS,
                                          rename_primitive_code)

log = logsetup.getlog(__name__)

# Truthy sentinel "part of speech" for senses that have none. The CV profile is a
# ps-INDEPENDENT form fact, so ps-less words still get one — `profileofform`
# ignores ps for the value and only refuses to run when ps is falsy. They're
# computed but NOT added to the per-ps aggregation (sextracted/profilesbysense),
# since they belong to no ps and must not leak a phantom ps into segmental/reports.
PSLESS = '(no ps)'


class ProfileAnalyzer:
    def __init__(self, program):
        self.program = program
        self.program.profiles = self
        self._profile_conversions_logged = set() # input profiles already logged once
        self._invalid_logged = set()              # input profiles whose result was bad
        self._syls_none_logged = set()            # sense ids flagged for syls=None
        self.setvalidcharacters()

    def setvalidcharacters(self):
        """These are sent to rxdict, but the top two are also used here"""
        self.profilesegments = ['N','G','S','D','C','V','ʔ']
        self.profilelegit = ['̃','N','G','S','D','C','Ṽ','V','ʔ','ː',"̀",'=','<','.']
        self.invalidchars = [' ','...',')','(<field type="tone"><form lang="gnd"><text>']

    # ------------------------------------------------------------------
    # Polygraph handling
    # ------------------------------------------------------------------

    def checkforpolygraphsindata(self):
        for lang in self.program.db.s:
            for sclass in [sc for sc in self.program.db.s[lang]
                                if ('dg' in sc or 'tg' in sc or 'qg' in sc)]:
                if self.program.db.s[lang][sclass]:
                    return True

    def polygraphLWCdefaults(self):
        lwcdefaults = {
            'en': {
                'D': {'gh':True, 'bb':True, 'dd':True, 'gg':True, 'gu':True,
                       'mb':False, 'nd':False, 'dw':False, 'gw':False, 'zl':False},
                'C': {'ckw':False, 'thw':False, 'tch':True, 'cc':True, 'pp':True,
                       'pt':False, 'tt':True, 'ck':True, 'qu':True, 'mp':False,
                       'nt':False, 'nk':False, 'tw':False, 'kw':False, 'ch':True,
                       'ph':True, 'sh':True, 'hh':True, 'ff':True, 'sc':False,
                       'ss':True, 'th':True, 'sw':False, 'hw':True, 'ts':False,
                       'sl':False},
                'G': {'yw':False},
                'N': {'mm':True, 'ny':False, 'gn':True, 'nn':True, 'nw':False},
                'S': {'rh':True, 'wh':True, 'll':True, 'rr':True, 'lw':False,
                       'rw':False},
                'V': {'ou':True, 'ei':True, 'ai':True, 'yi':True, 'ea':True,
                       'ay':True, 'ee':True, 'ey':True, 'ie':True, 'oa':True,
                       'oo':True, 'ow':True, 'ue':True, 'oe':True, 'au':True,
                       'oi':True, 'eau':True},
            },
            'fr': {
                'D': {'gh':False, 'bb':False, 'dd':False, 'gg':False, 'gu':True,
                       'mb':False, 'nd':False, 'dw':False, 'gw':False, 'zl':False},
                'C': {'ckw':False, 'thw':False, 'tch':True, 'cc':True, 'pp':True,
                       'pt':False, 'tt':False, 'ck':False, 'qu':True, 'mp':False,
                       'nt':False, 'nk':False, 'tw':False, 'kw':False, 'ch':True,
                       'ph':True, 'sh':False, 'hh':False, 'ff':False, 'sc':False,
                       'ss':True, 'th':True, 'sw':False, 'hw':False, 'ts':False,
                       'sl':False},
                'G': {'yw':False},
                'N': {'mm':False, 'ny':False, 'gn':True, 'nn':False, 'nw':False},
                'S': {'rh':True, 'wh':True, 'll':True, 'rr':True, 'lw':False,
                       'rw':False},
                'V': {'ou':True, 'ei':True, 'ai':True, 'yi':False, 'ea':True,
                       'ay':False, 'ee':False, 'ey':False, 'ie':True, 'oa':True,
                       'oo':True, 'ow':False, 'ue':True, 'oe':True, 'au':True,
                       'oi':True, 'eau':True},
            },
        }
        analang = self.program.params.analang()
        langnames = self.program.settings.languagenames
        if analang in lwcdefaults:
            log.info(_("It looks like you’re working on your LWC; using {lang} digraph defaults")
                    .format(lang=langnames[analang]))
            return lwcdefaults[analang]
        try:
            interlang = self.program.interfacelang()
            log.info(_("Using your interface language ({lang}) digraph defaults")
                    .format(lang=langnames[interlang]))
            return lwcdefaults[interlang]
        except KeyError:
            log.info(_("It looks like neither your LWC ({analang}) nor your interface language ({interlang}) "
                    "has a set of digraph defaults, so not providing any")
                    .format(analang=langnames[analang],
                            interlang=langnames[self.program.interfacelang()]))
            return {}

    def polygraphcheck(self):
        log.info(_("Checking for Digraphs and Trigraphs!"))
        firstrun = False
        if not hasattr(self, 'polygraphs'):
            firstrun = True
            self.polygraphs = {}
        for lang in self.program.db.analangs:
            if lang not in self.program.db.s:
                log.error(_("Language {lang} found without segment settings."
                            ).format(lang=lang))
                continue
            if lang not in self.polygraphs:
                self.polygraphs[lang] = self.polygraphLWCdefaults()
            for sclass in [sc for sc in self.program.db.s[lang]
                                    if ('dg' in sc or 'tg' in sc or 'qg' in sc)]:
                pclass = sclass.replace('dg','').replace('tg','').replace('qg','')
                if pclass not in self.polygraphs[lang]:
                    self.polygraphs[lang][pclass] = {}
                for pg in self.program.db.s[lang][sclass]:
                    if not firstrun and pg not in self.polygraphs[lang][pclass]:
                        log.info(_("{polygraph} ({pclass}/{sclass}) has no Di/Trigraph setting; "
                        "prompting user for info.").format(polygraph=pg,pclass=pclass,sclass=sclass))
                        if self.program.settings.askaboutpolygraphs(onboot=True):
                            log.info(_("Asked about polgraphs, but user "
                                        "exited, so exiting {name}"
                                        ).format(name=self.program.name))
                            self.program.mainwindow.on_quit()
                        return
        log.info("Di/Trigraph settings seem complete; moving on.")

    # ------------------------------------------------------------------
    # Interpretation / distinguish defaults
    # ------------------------------------------------------------------

    def checkinterpretations(self):
        """This sets sane defaults, if not there"""
        if (not hasattr(self, 'distinguish')) or (self.distinguish is None):
            self.distinguish = {}
        if (not hasattr(self, 'interpret')) or (self.interpret is None):
            self.interpret = {}
        for var in self.profilelegit + [i+'wd' for i in self.profilesegments]:
            if var in ['C','V']:
                continue
            if ((var not in self.distinguish) or
                (type(self.distinguish[var]) is not bool)):
                self.distinguish[var] = False
            """These defaults are not settable, yet:"""
            if var in ["̀",'ː']:  # typically word-forming
                self.distinguish[var] = False
            if var in ['<','=','.']:  # typically not word-forming
                self.distinguish[var] = True
        for var in ['NC','CG','CS','VV','VN']:
            if ((var not in self.interpret) or
                (type(self.interpret[var]) is not str) or
                not(1 <= len(self.interpret[var]) <= 2)):
                if 'V' in var:
                    self.interpret[var] = var
                else:
                    self.interpret[var] = 'CC'
        if self.interpret['VV'] == 'Vː' and self.distinguish['ː'] == False:
            self.interpret['VV'] = 'VV'
        log.log(2, "self.distinguish: {}".format(self.distinguish))

    # ------------------------------------------------------------------
    # Segment lists and regex setup
    # ------------------------------------------------------------------

    def slists(self):
        """Sets up the lists of segments, by types, from the lift database."""
        log.info(_("Found db.analangs: {langs}").format(langs=self.program.db.analangs))
        log.info(_("Found params analang: {lang}").format(lang=self.program.params.analang()))
        self.s = {l: {} for l in set(self.program.db.analangs +
                                [self.program.db.analang])}
        for lang in set(self.s) & set(self.program.db.s):
            for sclass in [x for x in self.program.db.s[lang]
                                        if 'dg' not in x
                                        and 'tg' not in x
                                        and 'qg' not in x]:
                try:
                    assert sclass in self.polygraphs[lang]
                    pgthere = [k for k, v in self.polygraphs[lang][sclass].items() if v]
                    log.debug(_("Polygraphs for {lang} in {sclass}: {pgs}").format(
                        lang=lang, sclass=sclass, pgs=pgthere))
                    self.s[lang][sclass] = pgthere
                except (AssertionError, AttributeError):
                    self.s[lang][sclass] = list()
                self.s[lang][sclass] += self.program.db.s[lang][sclass]
            log.info(_("Segment lists for {lang} language: {segments}").format(
                lang=lang, segments=self.s[lang]))
        for lang in set(self.s) - set(self.program.db.s):
            self.s[lang] = self.program.db.hypotheticals
            log.info(_("Segment lists for {lang} language: {segments}").format(
                lang=lang, segments=self.s[lang]))

    def setupCVrxs(self):
        self.slists()  # makes s; depends on polygraphs
        analang = self.program.db.analang
        glyphs_present = self.program.status.all_groups_verified_anywhere()
        # GLYPH cvts ONLY. This loop exists for one purpose: make sure every
        # ANALYZED glyph group reaches the C&V regexes even when lift.py's
        # possible∩present scan missed it. 'C' and 'V' are the only cvts whose
        # groups are glyphs. The syllable pseudo-cvt 'S' has cvprofiles for group
        # names, and tone 'T' has melodies — neither is a segment, and NO
        # cvprofile group may enter the segment inventory, ever, for any reason
        # (Kent 2026-08-28).
        #   The earlier guard here filtered group ids containing
        # SyllableSliceDict.SEP, which caught only the SLICED ids ('CVC␟2') and
        # let the bare group names through — 'C', 'V', '1', 'CVC', 'CVCV',
        # 'CCVCVCC=CCVC'. Those landed in class 'S' (the 'S'-overload trap: the
        # syllable cvt and the sonorant class share a letter), and an
        # undistinguished 'S' folds into C — so the C class ended up matching the
        # literal 'V' that the V pass had just written, turning CVCVCV into
        # CCCCCC on every load. Filtering by cvt is the fix; the separator never
        # was the distinction that mattered.
        for cvt in [c for c in glyphs_present if c in ('C', 'V')]:
            if cvt == 'V':
                there = self.s[analang][cvt]
            else:
                there = [i
                        for k in ({'C'} | {ki for ki in self.distinguish
                            if not self.distinguish[ki]}) & set(self.s[analang])
                        for j in self.s[analang][k]
                        if k in self.s[analang]
                        for i in j
                    ]
            # Belt-and-braces only: with the cvt filter above, a group␟slice id
            # can no longer reach this line (those live in the 'S' node). Kept
            # because a synthetic id is never a grapheme under any future
            # keying, and it costs one set comprehension.
            fresh = {g for g in glyphs_present[cvt]
                        if SyllableSliceDict.SEP not in g}
            self.s[analang][cvt].extend(fresh - set(there))
        # Capitals are their glyphs (backend/core/casing.py; Kent 2026-11-07):
        # an inventory 'F' beside 'f' is folded away, and every glyph's
        # capitals match as it in the regexes below.
        overrides = self._glyph_capitals()
        # a copy: for a language with no data this dict IS db.hypotheticals
        self.s[analang] = dict(self.s[analang])
        for sclass, glyphs in self.s[analang].items():
            folded = casing.fold(glyphs, overrides)
            if len(folded) != len(glyphs):
                log.info("Capitals folded into their glyphs in %s: %s", sclass,
                         sorted(set(glyphs) - set(folded)))
                self.s[analang][sclass] = folded
        self.rxdict = rx.RegexDict(distinguish=self.distinguish,
                                interpret=self.interpret,
                                sdict=self.s[self.program.db.analang],
                                profilelegit=self.profilelegit,
                                invalidchars=self.invalidchars,
                                profilesegments=self.profilesegments,
                                capitals=lambda g: casing.matching_capitals(
                                                                g, overrides))

    def _glyph_capitals(self):
        """The project's per-glyph capital overrides, or {} (settings
        glyph_capitals)."""
        try:
            return self.program.settings.alpha_glyph_capitals() or {}
        except Exception as e:
            log.info("no glyph_capitals setting (%s); deriving capitals", e)
            return {}

    def addtoCVrxs(self, s, cvt=None):
        """Add a new grapheme while running, so we don't have to restart
        between C/V changes. In place: the rxdict object everyone holds
        (Segments.rxdict) is the one updated. Called when a letter is named
        (GlyphTranscribeHelper.submitform; Kent 2026-12-01: 'æʷ' was named and
        the same session's form update couldn't read it, so 'ʷ' was dropped)."""
        if not hasattr(self, 'analang'):
            self.analang = self.program.db.analang
        cvt = cvt or self.program.params.cvt()
        analang = self.program.db.analang
        # Already in ANY class (e.g. 'm' under a distinguished 'N'): leave it there.
        # Adding it to C as well would make two classes match it, and which one
        # profileofform writes would then depend on order — an N could read as C.
        if cvt in ['C', 'V'] and s and not any(s in v for v in self.s[analang].values()
                                               if isinstance(v, (list, tuple, set))):
            self.s[analang][cvt] += [s]  # in place: rxdict.sdict is this dict
            self.rxdict.makeglyphregex(cvt)
            self.rxdict._capitals_rx = None  # rebuilt with the new glyph's capitals
            log.info("Added %r to the %s inventory and rebuilt its patterns", s, cvt)

    # ------------------------------------------------------------------
    # Profile extraction
    # ------------------------------------------------------------------

    def addtoprofilesbysense(self, sense, ps, profile):
        setnesteddictval(self.profilesbysense, [sense], ps, profile, addval=True)
        try:
            self.profilesbysense[ps][profile] += [sense]
        except KeyError:
            try:
                self.profilesbysense[ps][profile] = [sense]
            except KeyError:
                self.profilesbysense[ps] = {profile: [sense]}

    def addtoformstosearch(self, sense, form, ps, oldform=None):
        setnesteddictval(self.formstosearch, [sense], ps, form, addval=True)
        if oldform:
            try:
                self.formstosearch[ps][oldform].remove(sense)
                log.info(_("Removed {form} ({val})").format(
                    form=form, val=self.formstosearch[ps][form]))
            except ValueError:
                log.error(_("Apparently {sense} isn’t under {form}?").format(
                    sense=sense, form=form))
            if not self.formstosearch[ps][oldform]:
                del self.formstosearch[ps][oldform]
                log.info(_("Deleted key of empty list"))

    def _confirmed_primitives(self, sense, ftype):
        """(beg, end, syls) from this sense's VERIFIED syllable primitives (the
        'lc primitive verification' codes). Each stays None until that primitive
        is verified, so the profile constraint only acts on confirmed dimensions."""
        beg = end = syls = None
        for code in sense.primitiveverification(ftype):
            k, _sep, v = str(code).partition('=')
            if k == PRIM_INITIAL:
                beg = v
            elif k == PRIM_FINAL:
                end = v
            elif k == 'syls':
                syls = v
        return beg, end, syls

    def constrain_presort_profile(self, sense, profile, ftype):
        """Constrain a machine profile to the word's CONFIRMED primitives before it
        becomes a presort group (e.g. 'CVCV' → 'CVC' for a confirmed C_1_C word).
        No-op until primitives are verified. Logging: conversions and invalid
        results once per INPUT profile; syls=None once per sense id."""
        # 'NA' IS NOT A PROFILE — and this is where 'NAV' came from (Kent found
        # it 2026-09-02, in this function's own log line: "Syllable presort:
        # NA → NAV to fit confirmed primitives (#C=C C#=V syls=1)").
        #   The chain: a user skips a word, which parks it in the 'NA' group;
        # 'NA' then arrives here as the SELECTED sort value — not the machine
        # analysis, whatever this function's `profile` parameter and docstring
        # suggest: scrub_sorts_to_primitives passes the lc ANNOTATION, and the
        # _MT form still reads 'CV' throughout; the conformer
        # dutifully makes it fit the confirmed primitives by appending the V
        # that C#=V demands; and the result PASSES validation, because
        # _segment_type reads anything that isn't V/Ṽ as a consonant — so 'NAV'
        # is C-initial, V-final, one vowel run, exactly the confirmed class.
        # A sentinel went in, a well-formed-looking profile came out, and 9 of
        # OBT's words were sorted into a group named after a typo-shaped string
        # that no analysis ever produced (their machine profile is 'CV').
        #   THE LESSON, worth more than the fix: conforming an input that isn't
        # of the expected KIND doesn't fail, it launders. The output satisfies
        # every constraint we thought to check and is still nonsense. So refuse
        # by VOCABULARY at the door — the same profilelegit test the machine path
        # applies (getprofileofsense clamps a non-legit result to 'Invalid') and
        # the by-hand entry page now applies to typed input.
        #   Returned UNCHANGED, not as 'Invalid': 'NA' is a meaningful parking
        # value ("NA parks unsortable words", alphabet.py:333). A skipped word
        # must stay skipped, not become invalid.
        bad = self.program.params.illegal_profile_symbols(profile)
        if bad:
            seen = getattr(self, '_nonprofile_logged', None)
            if seen is None:
                seen = self._nonprofile_logged = set()
            if profile not in seen:
                seen.add(profile)
                log.warning("Syllable presort: %r is not a profile (%s not C "
                        "or V), so NOT fitting it to the primitives — that is "
                        "how 'NA' became 'NAV'. Left as-is; e.g. sense %s.",
                        profile, ', '.join(repr(c) for c in bad),
                        getattr(sense, 'id', '?'))
            return profile
        beg, end, syls = self._confirmed_primitives(sense, ftype)
        if beg is None and end is None and syls is None:
            return profile  # nothing confirmed → leave the machine analysis alone
        sid = getattr(sense, 'id', '?')
        if syls is None:  # confirmed #C/C# but no verified count — a data anomaly
            if sid not in self._syls_none_logged:
                self._syls_none_logged.add(sid)
                log.warning("Syllable presort: syls=None (no verified count) for "
                        "sense %s — confirmed #_=%s _#=%s.", sid, beg, end)
        r = self.program.params.constrain_profile(profile, beg, end, syls)
        new = r['profile']
        if not r['valid'] and profile not in self._invalid_logged:
            self._invalid_logged.add(profile)
            log.error("Syllable presort: result %s does NOT meet the constraints "
                    "(#_=%s _#=%s syls=%s) — e.g. sense %s. Please report.",
                    new, beg, end, syls, sid)
        if r['changed'] and profile not in self._profile_conversions_logged:
            self._profile_conversions_logged.add(profile)
            note = ' [fallback: CV-per-syllable]' if r['fallback'] else ''
            log.info("Syllable presort: %s → %s%s to fit confirmed primitives "
                    "(#_=%s _#=%s syls=%s) — logged once per input profile.",
                    profile, new, note, beg, end, syls)
        return new

    def getprofileofsense(self, sense, ps):
        form = sense.textvaluebyftypelang(self.profilesbysense['ftype'],
                                        self.profilesbysense['analang'])
        if not form:
            return form, None
        profile = self.rxdict.profileofform(form, ps=ps)
        if ps != PSLESS: # ps-less: compute the profile VALUE only, no per-ps aggregation
            self.extractsegmentsfromform(form, ps=ps)
        ftype=self.profilesbysense['ftype']
        if not set(self.profilelegit).issuperset(profile):
            profile = 'Invalid'
        # …-x-cvprofile_MT keeps the STRAIGHT machine analysis (or 'Invalid'),
        # irrespective of any constraint — it's the raw reference and the source
        # the 'affirm' shortcut copies into the data form.
        machine = profile
        sense.cvprofilemachinevalue(ftype, machine)  # raw machine analysis (always)
        # SLICE BY THE CONFIRMED PROFILE — the plain …-x-cvprofile DATA form
        # (cvprofilevalue, machine=False) — NOT the machine analysis nor a
        # constrained derivation of it. This makes _profilesbysense agree with the
        # status slice (sensesbyps_profile reads the same field), so a word is
        # segmentally sorted ONLY under its trusted profile, and the old two-index
        # divergence (sorted in CVC by constrained-machine, invisible to status by
        # data form) is gone. A word with no confirmed form is left OUT of segmental
        # slicing — it still gets syllable-prep'd to acquire one (senses() cvt='S'
        # uses the whole wordlist, not _profilesbysense). Keeping the current sort
        # (lc annotation) legal per primitives and clearing a mismatched cvprofile
        # verification are handled on load by scrub_sorts_to_primitives, not here.
        confirmed = sense.cvprofilevalue(ftype)
        if ps != PSLESS:
            setnesteddictval(self.formstosearch, [sense], ps, form, addval=True)
            if confirmed and confirmed != 'Invalid':
                setnesteddictval(self.profilesbysense, [sense], ps, confirmed,
                                 addval=True)
        return form, confirmed

    def _primitive_codes(self, sense, ftype):
        """{'#_':…,'_#':…,'syls':…} from this sense's primitive VERIFICATION
        codes — only the dimensions actually verified appear."""
        out = {}
        for code in sense.primitiveverification(ftype):
            k, _sep, v = str(code).partition('=')
            if k in (PRIM_INITIAL, PRIM_FINAL, 'syls'):
                out[k] = v
        return out

    def trust_primitives_from_profile(self, sense, ftype, profile):
        """A trusted profile IMPLIES its three primitives — CVC is C-initial,
        C-final, one syllable — so record them as trusted too: the #C/C#/syls
        ANNOTATIONS (what puts the word in a profile class) and the primitive
        VERIFICATION codes (what makes the class confirmed).

        Why (Kent 2026-07-28): trusting only the profile made 'trust, maybe
        change a few later' a dead end. 'Not CVCV' clears the profile, and a word
        with no primitive annotations has NO profile class at all
        (profile_class_of_sense returns None until all three are set) — so
        sending two words back meant re-deriving them from zero instead of
        re-sorting them inside C-initial/2-syllable/V-final. The primitives are
        derivable from the profile at any time; the only thing missing was
        writing them down.

        Never overrides a VERIFIED primitive: a real sort outranks the machine,
        and affirm already constrained the profile to those dimensions anyway, so
        the derived values agree. Returns the checks written."""
        params = self.program.params
        return self._trust_primitives(sense, ftype, {
                    PRIM_INITIAL: params.word_initial(profile),
                    PRIM_FINAL: params.word_final(profile),
                    'syls': str(params.syllable_count(profile))})

    def trust_primitives_from_orthography(self, sense, ftype):
        """The EDGES for a word whose CV profile can't be analyzed. #C/C# are facts
        about the first and last segment, so an unreadable profile is no reason to
        leave them unverified — and leaving them unverified blocked whole prep
        SLICES, since a slice counts as confirmed only when every member is (one
        un-analyzable word poisoned ~50). Kent 2026-07-29: "do primitive
        verification the same way we do presorting, which should also include
        invalid/whatever."

        `syls` is deliberately NOT written: a syllable count is a judgement about
        the whole word, which is exactly what a missing profile deprives us of. The
        word therefore still comes up in the syls sort — and once it has a count it
        has a full profile class, which is what makes the by-hand profile entry
        reachable, i.e. how the user overrides the machine's 'Invalid'."""
        beg, end = self.program.params.orthographic_edges(sense, ftype)
        if beg is None or end is None:
            return [] # nothing in the form classifies; leave it for the user
        return self._trust_primitives(sense, ftype,
                                      {PRIM_INITIAL: beg, PRIM_FINAL: end})

    def _trust_primitives(self, sense, ftype, implied):
        """Write trusted primitives: the ANNOTATION (what buckets the word) plus the
        VERIFICATION code (what makes the bucket confirmed), for each check in
        `implied`. Never overrides a VERIFIED dimension — a user's sort outranks any
        derivation. Returns the checks touched (including annotation-only repairs),
        so a bulk caller can count senses changed."""
        analang = self.program.db.analang
        if not self.program.params.has_written_form(sense, ftype, analang):
            return [] # audio-only: no form node to annotate (2026-10-13)
        verified = self._primitive_codes(sense, ftype)
        codes = list(sense.primitiveverification(ftype))
        added = []      # dimensions that gained a verification code
        touched = []    # …plus annotation-only repairs, for the caller's count
        for check, value in implied.items():
            if check in verified:
                # Verified already. Its ANNOTATION can still be missing (legacy
                # data), and without it the word has no profile class — so write
                # the verified value, not the derived one.
                if not sense.annotationvaluebyftypelang(ftype, analang, check):
                    sense.annotationvaluebyftypelang(ftype, analang, check,
                                                     verified[check])
                    touched.append(check)
                continue
            sense.annotationvaluebyftypelang(ftype, analang, check, value)
            codes.append('{}={}'.format(check, value))
            added.append(check)
            touched.append(check)
        if added: # only rewrite the codes field when a code actually changed
            sense.primitiveverification(ftype, value=codes)
        return touched

    def needs_primitive_backfill(self, sense, ftype):
        """Does this sense have a trusted/verified profile but not the confirmed
        primitives that put it in a macrogroup? True when any of #C/C#/syls lacks
        a verification code or its annotation. Deliberately NOT used to decide
        whether to SHOW the Trust offer: primitives only matter when a word is
        sent back, so a word that is never untrusted never needs them written
        (Kent 2026-07-28), and the offer keeps its own trigger."""
        if not self.program.params.has_written_form(sense, ftype):
            return False # audio-only: nothing to back-fill onto (2026-10-13)
        cur = sense.cvprofilevalue(ftype)
        # NO PROFILE IS NOT AN EXCUSE (Kent 2026-07-29). Such a word still has
        # readable EDGES (orthographic_edges), and it was the excluded population:
        # defaulted into C#=C by the seeder and then reachable by no trust path, so
        # every prep slice holding one stayed unverified. Only `syls` genuinely
        # needs the profile, so it isn't expected of these words.
        analang = self.program.db.analang
        checks = ((PRIM_INITIAL, PRIM_FINAL, 'syls') if (cur and cur != 'Invalid')
                    else (PRIM_INITIAL, PRIM_FINAL))
        verified = self._primitive_codes(sense, ftype)
        for check in checks:
            if check not in verified:
                return True
            if not sense.annotationvaluebyftypelang(ftype, analang, check):
                return True
        return False

    def backfill_primitives_for_trusted(self, ftype=None, rebuild=True,
                                        write=True):
        """At the 'I choose to Trust' decision (Kent 2026-07-28): any word that
        already has a profile but NO confirmed primitives gets them, derived from
        that profile. Covers lexicons trusted before trust started writing
        primitives — `affirm_machine_profiles` skips words that already have a
        profile, and `reconcile_profiles_to_primitives` only rewrites profiles
        that violate their primitives, so neither back-fills.

        Deliberately NOT run at open, and never from the syllable task: it must
        not touch the presort. Trust is a user decision about the machine
        analysis, and this is part of what that decision now means. Verified
        primitives are never overwritten (trust_primitives_from_profile).
        Returns the number of senses changed."""
        ftype = ftype or self.program.params.ftype()
        n = edges = 0
        for s in self.program.db.senses:
            if not self.needs_primitive_backfill(s, ftype):
                continue
            cur = s.cvprofilevalue(ftype)
            if cur and cur != 'Invalid':
                touched = self.trust_primitives_from_profile(s, ftype, cur)
            else:
                # No readable profile: verify the EDGES from the orthography, which
                # is all that population was ever missing (syls stays open).
                touched = self.trust_primitives_from_orthography(s, ftype)
                if touched:
                    edges += 1
            if touched:
                n += 1
        log.info("Back-filled syllable primitives for %d sense(s) — %d from the "
                "trusted profile, %d edge-only from the orthography (no readable "
                "profile).", n, n - edges, edges)
        if n and write: # see affirm_machine_profiles on write=False
            self.program.maybewrite(definitely=True)
        if n and rebuild:
            self.rebuild_slices(ftype)
        return n

    def _set_trusted_profile(self, sense, ftype, profile):
        """Write a trusted profile CONSISTENTLY: the plain …-x-cvprofile DATA and
        the profile-sort annotation (name=ftype, e.g. 'lc') that records which
        profile the word is sorted into. Keeping them aligned means the annotation
        never claims a different 'last sorted' group than the trusted profile,
        and the normal group/done check won't see a mismatch and unverify it.
        The profile's implied primitives go down with it (see
        trust_primitives_from_profile), so the word sits in a real profile class
        and can be sent back to sorting one word at a time."""
        sense.cvprofilevalue(ftype, profile)
        sense.annotationvaluebyftypelang(ftype, self.program.db.analang,
                                         ftype, profile)
        self.trust_primitives_from_profile(sense, ftype, profile)

    def affirmable(self, sense, ftype=None):
        """Can Trust give this word a profile? ONE RULE for Trust and for the
        "Set up syllable profiles?" gate, so the gate never offers what Trust
        cannot do: no confirmed profile yet, a real machine analysis, AND a
        written form to profile. A word with only an audio form can carry a
        machine profile left from older data (the _MT migration moves the old
        value over), but Trust has nothing to annotate on it ("has no wmg form;
        can't apply"), so it stayed unprofiled and re-triggered the gate at
        every start (Kent, 2026-10-13: "if they aren't eligible for machine
        profiling, they shouldn't trigger that gate")."""
        ftype = ftype or self.program.params.ftype()
        return self.trusted_profile_for(sense, ftype) is not None

    def trusted_profile_for(self, sense, ftype=None):
        """The profile Trust WOULD write for this word, or None if it would
        skip it. Trust writes the machine analysis CONSTRAINED to the word's
        confirmed primitives, and skips a word when that comes out empty or
        'Invalid' — so the offer, which only checked the raw machine value,
        kept counting words Trust had already declined (Kent, 2026-10-13: the
        same 13 words after Trust). Exactly Trust's test, so the two can't
        disagree."""
        ftype = ftype or self.program.params.ftype()
        if sense.cvprofilevalue(ftype):
            return None
        m = sense.cvprofilemachinevalue(ftype)
        if m in (None, '', 'Invalid'):
            return None
        if not self.program.params.has_written_form(sense, ftype,
                                                    self.program.db.analang):
            return None
        affirmed = self.constrain_presort_profile(sense, m, ftype)
        if not affirmed or affirmed == 'Invalid':
            return None
        return affirmed

    def rebuild_slices(self, ftype=None):
        """FULL post-trust rebuild: refresh the db-level ps/profile
        dicts, then re-run the analyzer — run() re-aggregates
        _profilesbysense from the (newly) confirmed cvprofile forms and
        ends by constructing a fresh SliceDict, which registers itself
        as program.slices with real ps/profile priorities.
        db.load_ps_profiles alone leaves the session's SliceDict stale,
        so a trust looked like a no-op until restart (2026-07-24).

        `ftype` says WHICH FORM's profiles to rebuild from; it defaults to
        the live one, like every other method here."""
        self.program.db.load_ps_profiles(ftype or self.program.params.ftype())
        self.run()
    def note_trust(self, ftype=None):
        """Record that Trust ran now, for this lexicon and form (the whole
        lexicon: Trust isn't per ps). Words created after it are trusted
        without asking (auto_trust_new)."""
        from io_put import lift
        ftype = ftype or self.program.params.ftype()
        settings = self.program.settings
        settings.trust_dates({**settings.trust_dates(), ftype: lift.getnow()})
        settings.storesettingsfile(setting='profiledata')

    def created_since_trust(self, ftype=None):
        """The senses whose entry was created after the last Trust (note_trust)
        — all of them when Trust has never run on a lexicon with no confirmed
        profile yet (its first open). None when Trust has no record but some
        word has a confirmed profile: work from before the record was kept,
        where a missing profile may be one the user sent back ('Not CVC'), so
        it's asked about, not trusted."""
        ftype = ftype or self.program.params.ftype()
        senses = self.program.db.senses
        last = self.program.settings.trust_dates().get(ftype)
        if last is None:
            if any(s.cvprofilevalue(ftype) for s in senses):
                return None
            return list(senses)

        def created(s):
            entry = getattr(s, 'entry', None)
            return (entry.get('dateCreated') if entry is not None else None) or ''
        return [s for s in senses if created(s) > last]

    def auto_trust_new(self, ftype=None):
        """Kent 2026-11-11: trust, without asking, every word created since the
        last Trust (or every word, on a lexicon's first open). Then the "Set up
        syllable profiles?" offer only asks about words Trust already passed
        over: sent back, or newly profilable. Records the trust, so a word sent
        back after this is never re-trusted behind the user's back. Returns the
        number of words trusted."""
        ftype = ftype or self.program.params.ftype()
        new = self.created_since_trust(ftype)
        if new is None:
            return 0
        n = self.affirm_machine_profiles(ftype, rebuild=False, write=False,
                                         senses=new)
        log.info("Auto-trust: %d of %d word(s) created since the last Trust "
                 "given their machine profile", n, len(new))
        if n:  # (affirm writes each word's primitives with its profile)
            self.program.maybewrite(definitely=True)
            self.rebuild_slices(ftype)
        self.note_trust(ftype)
        return n

    def affirm_machine_profiles(self, ftype=None, rebuild=True, write=True,
                                senses=None):
        """Accept the straight machine CV analysis as the (confirmed) profile DATA:
        copy each sense's …-x-cvprofile_MT into the plain …-x-cvprofile form, which
        the segmental/tone sorts read. For languages where syllable-profile sorting
        isn't worth it — they then proceed on the machine analysis as if confirmed,
        skipping SortSyllables. Rebuilds the ps-profile slices so the sorts pick the
        profiles up. Returns the number of senses affirmed.

        write=False for a caller running several passes in one action: a write is
        the WHOLE LIFT file (a whole-file submit under collab), so it costs the
        same whether 15 words changed or 1500 — the caller writes once at the end
        instead of once per pass (Kent 2026-07-28). Same bargain as rebuild.
        senses: only these (auto_trust_new); default, the whole lexicon."""
        ftype = ftype or self.program.params.ftype()
        n = 0
        for s in (self.program.db.senses if senses is None else senses):
            # Fill HOLES only — never rewrite an existing profile (it may be
            # hand-verified good data; affirm must not clobber it). To repair
            # already-written bad profiles, use reconcile_profiles_to_primitives.
            # Respect any verified syllable sorting: affirm the machine profile
            # CONSTRAINED to the word's confirmed primitives (#C/C#/syls), not the
            # raw _MT (e.g. machine 'CCVCV', 2 syls/V-final, on a word verified
            # C#=C, syls=1 → 'CCVC'). No verified primitives → no-op → raw machine.
            affirmed = self.trusted_profile_for(s, ftype)
            if affirmed:
                self._set_trusted_profile(s, ftype, affirmed)
                n += 1
        log.info("Affirmed the machine CV analysis as profile data for %d "
                "sense(s).", n)
        if n and write:
            # Persist the plain forms to LIFT — otherwise a restart re-reads the
            # file without them and the "set up profiles?" trigger fires again.
            self.program.maybewrite(definitely=True)
        if rebuild and n:
            self.rebuild_slices(ftype)
        return n

    def reconcile_profiles_to_primitives(self, ftype=None, rebuild=True,
                                         write=True):
        """Repair path (NOT normal flow): constrain each EXISTING plain profile to
        the word's confirmed #C/C#/syls. Unlike affirm (which only fills holes),
        this DOES touch existing profiles — but only to FIX ones that violate the
        verified primitives (e.g. a raw-machine 'CCVCV' affirmed onto a C#=C/syls=1
        word → 'CCVC'). A profile already consistent with its primitives is
        unchanged (constrain is a no-op), so good/verified data is never rewritten.
        Use this once to clean up profiles written by the old raw-copy affirm.
        Returns the count changed."""
        ftype = ftype or self.program.params.ftype()
        n = 0
        for s in self.program.db.senses:
            cur = s.cvprofilevalue(ftype)
            if not cur or cur == 'Invalid':
                continue
            fixed = self.constrain_presort_profile(s, cur, ftype)
            if not fixed or fixed == 'Invalid':
                continue
            anno = s.annotationvaluebyftypelang(ftype, self.program.db.analang,
                                                ftype)
            # Repair if the plain profile violated its primitives (fixed != cur)
            # OR the sort-group annotation drifted from the trusted profile (the
            # stale 'lc' the old raw affirm left, e.g. CCVCV while plain is CCVC).
            if fixed != cur or anno != fixed:
                self._set_trusted_profile(s, ftype, fixed)
                n += 1
        log.info("Reconciled %d profile(s) to their confirmed primitives.", n)
        if n and write: # see affirm_machine_profiles on write=False
            self.program.maybewrite(definitely=True)
        if rebuild and n:
            self.rebuild_slices(ftype)
        return n

    def scrub_sorts_to_primitives(self, ftype=None):
        """Run on EVERY load. Keep the distinction between a word's CURRENT SORT
        POSITION (the `lc` annotation), which must always be legal per the word's
        confirmed primitives, and the user's TRUST decision (the confirmed
        `cvprofile` …-x-cvprofile form), which is what actually includes the word in
        segmental sorting (read by _profilesbysense / sensesbyps_profile). Per sense,
        in order:
          (1) MISSING profile sort (no `lc` annotation) → leave it; only a manual
              sort or the trust trigger adds one.
          (2) ILLEGAL profile sort (`lc` annotation violates confirmed primitives,
              e.g. 'CVCV' with #C=C/C#=C/syls=1) → constrain and rewrite the
              ANNOTATION (the sort), nothing else.
          (3) the (now-legal) `lc` annotation no longer matches the confirmed
              `cvprofile` form → CLEAR that cvprofile verification (do NOT migrate
              it). The word loses its trusted profile → drops out of segmental
              slicing → the profile-setup trigger fires so the user re-sets it
              manually or by trust.
        The `'<profile> lc verification'` SEGMENTAL fields are context-tagged by the
        profile they were confirmed under and are NOT touched. Self-healing: once the
        data is consistent, constrain is a no-op and nothing is written. Profile
        constraint requires confirmed primitives, so it no-ops on un-prepped words."""
        ftype = ftype or self.program.params.ftype()
        analang = self.program.db.analang
        fixed_sort = cleared_verif = 0
        for s in self.program.db.senses:
            anno = s.annotationvaluebyftypelang(ftype, analang, ftype)
            # ('NA','Invalid') — the pair, as everywhere else that reads a sort
            # annotation (sorting_engine.py:1337). This site had only 'Invalid',
            # so a word PARKED by a skip was fed to the conformer, which fitted
            # 'NA' to the confirmed primitives by appending the V that C#=V
            # wants and wrote 'NAV' back as the word's legal sort AND its
            # confirmed profile (Kent reproduced it end to end on 'to',
            # 2026-09-02). NA is not a profile to repair, it is a decision to
            # leave alone: the user said "not this one now".
            if not anno or anno in ('NA','Invalid'):
                continue  # (1) missing sort, or parked — never auto-add
            # (1b) REPAIR a sort annotation that is not a profile at all — the
            # 'NAV' words already in the field (Kent 2026-09-02: ship the repair
            # with this build). The guards added upstream stop new ones, but a
            # word already carrying 'NAV' would otherwise keep it for ever: the
            # conformer now returns such an input UNCHANGED, so (2) below sees
            # legal == anno and does nothing.
            #   Clearing both the annotation and the confirmed profile is the
            # SAME remedy this pass already applies at (3): the word loses its
            # trusted profile, drops out of segmental slicing, and the
            # profile-setup trigger asks the user to set it — which is the
            # honest state, since nothing ever legitimately sorted these words.
            # The '<profile> lc verification' fields are left alone, as at (3):
            # they are tagged by the profile they were confirmed under.
            bad = self.program.params.illegal_profile_symbols(anno)
            if bad:
                log.warning("Profile scrub: %r is not a profile (%s not C or "
                        "V) — clearing the sort and the confirmed profile so "
                        "the word can be sorted properly; sense %s.",
                        anno, ', '.join(repr(c) for c in bad),
                        getattr(s, 'id', '?'))
                # '', NOT False. Annotation.myvalue clears only on '' —
                #     if value:          self.set(...)
                #     elif value == '':  del self.attrib[self.valuename]
                # — and `False == ''` is False in Python, so passing False
                # falls through BOTH branches and silently does nothing while
                # the log above claims a repair. (cvprofilevalue(…, False) is a
                # different path and does clear; the two idioms differ.)
                s.annotationvaluebyftypelang(ftype, analang, ftype, '')
                if s.cvprofilevalue(ftype):
                    s.cvprofilevalue(ftype, False)
                    cleared_verif += 1
                fixed_sort += 1
                continue
            # (1c) OUT OF ITS CLASS: the sort group doesn't fit the class the
            # word's primitives now name (a primitive changed after it was
            # sorted). UNSORT it, so it is sorted again in its class — not
            # constrained into some profile (Kent 2026-11-13: "we need to
            # unsort these, so they can be sorted correctly"; an ad hoc
            # presort waits until the machine analysis is sane). These sat in
            # their new class's group list and joins paired them across
            # classes (V-final against C-final). (2) below reads the primitive
            # VERIFICATION CODES; class membership reads the annotations, and
            # the two can disagree (a stale code).
            if self.unsort_if_out_of_class(s, ftype, anno):
                fixed_sort += 1
                cleared_verif += 1
                continue
            legal = self.constrain_presort_profile(s, anno, ftype)  # (2)
            if legal and legal != 'Invalid' and legal != anno:
                s.annotationvaluebyftypelang(ftype, analang, ftype, legal)
                anno = legal
                fixed_sort += 1
            confirmed = s.cvprofilevalue(ftype)  # (3) profile VERIFICATION
            if confirmed and confirmed != anno:
                s.cvprofilevalue(ftype, False)  # clear; word drops out → trigger
                cleared_verif += 1
        if fixed_sort or cleared_verif:
            log.info("Profile scrub: corrected %d illegal sort annotation(s); "
                     "cleared %d cvprofile verification(s) that no longer matched "
                     "the (legal) sort.", fixed_sort, cleared_verif)
            self.program.maybewrite(definitely=True)
        return fixed_sort, cleared_verif

    def carry_location_verifications(self, ftype=None):
        """Run on every load, after the scrub. A word whose confirmed profile changed keeps each
        segmental check whose LOCATION is the same in the new profile (locations.carry): the code is
        added under the new profile's verification field (renamed to the check that sits there: C2 of
        CVC → C3 of CVCVC, both C#), and its group annotation follows; a group annotation left on a
        check that now sorts another location is cleared, to be sorted again. Kent, 2026-11-25.
        THE OLD PROFILE'S CODES ARE THEN DROPPED (Kent 2026-12-01, reversing "they stay — true
        for that profile"): a word that left a profile and later came back would otherwise return
        verified under group names that may have been renamed or joined meanwhile. Only what
        carries (same location) survives a profile change."""
        ftype = ftype or self.program.params.ftype()
        analang = self.program.db.analang
        tail = ' {} verification'.format(ftype)
        primitive = '{} primitive verification'.format(ftype)
        added = moved = cleared = dropped = 0
        for s in self.program.db.senses:
            fields = {}
            for key in list(getattr(s, 'fields', {})):
                if key.endswith(tail) and key != primitive:
                    profile = key[:-len(tail)]
                    if profile and profile != ftype:
                        fields[profile] = s.verificationtextvalue(profile, ftype) or []
            current = s.cvprofilevalue(ftype)
            if not current or not [p for p in fields if p != current]:
                continue
            # The CURRENT profile's list even when it has no field of its own: its edge codes
            # live in the edge field (Kent 2026-12-03), and the write below sends back this list
            # plus what carries — read without them, that write would drop the edges.
            fields[current] = s.verificationtextvalue(current, ftype) or []
            names = set(locations.checks_of(current))
            for codes in fields.values():
                names.update(c for c, _g in filter(None, map(locations.parse_code, codes)))
            annotations = {c: s.annotationvaluebyftypelang(ftype, analang, c) for c in names}
            add, set_ann, clear = locations.carry(current, fields, annotations)
            # CV profiles only: an ad hoc slice's '<name> <ftype> verification' is not a
            # profile the word left, and ad hoc is out of scope for now.
            stale = [p for p in fields if p != current and fields[p]
                     and set(self.profilelegit).issuperset(p)]
            if not (add or set_ann or clear or stale):
                continue
            if add:
                # add carries a location code only where the old one had it (verified pooled)
                s.verificationtextvalue(current, ftype, value=locations.sync_location_codes(
                                                current, fields.get(current, []) + add))
                added += len(add)
            for check, group in set_ann.items():
                if annotations.get(check) != group:
                    s.annotationvaluebyftypelang(ftype, analang, check, group)
                    moved += 1
            for check in clear:
                s.annotationvaluebyftypelang(ftype, analang, check, '')
                cleared += 1
            for p in stale: # after the carry read them
                s.clear_profile_verification(p, ftype) # its own field: edges stand alone
                dropped += 1
            log.info("Profile now %s for sense %s: kept %s; moved %s; cleared %s; dropped "
                     "old-profile verification %s", current, getattr(s, 'id', '?'), add,
                     set_ann, clear, stale)
        if added or moved or cleared or dropped:
            log.info("Location carry-over: %d verification code(s) kept across a profile change, "
                     "%d group annotation(s) moved, %d cleared to be sorted again, %d old "
                     "profile verification field(s) emptied.", added, moved, cleared, dropped)
            self.program.maybewrite(definitely=True)
        return added, moved, cleared

    def move_pool_verifications(self, ftype=None):
        """Run on every load, after the carry. Located checks' verification lives in each word's
        ONE pool field as location codes (Kent 2026-12-03/04; locations.py). Codes still in a
        profile field from before ('C1=p' and 'C2=t' in CVC's, or a pooled 'C#=t' beside them)
        move there — a rewrite through Sense.verificationtextvalue does exactly that — and pool
        codes for a location the word no longer has are dropped (C_1_C → C_1_V: its C# code
        goes, #C stays). Returns (words moved, codes dropped)."""
        ftype = ftype or self.program.params.ftype()
        moved = dropped = named = ungrouped = unapart = 0
        for s in self.program.db.senses:
            try:
                # '=' pool codes lose their ' apart' (Kent 2026-12-16: 'C1=C2=p'; the
                # profile says which pool). poolverification reads both; this rewrites.
                if any(str(c).rpartition('=')[0].endswith(locations.LEGACY_APART)
                       for c in s._rawverificationtextvalue(s.POOL_VPROFILE, ftype)):
                    s.poolverification(ftype, value=s.poolverification(ftype, valid_only=False))
                    unapart += 1
                current = s.cvprofilevalue(ftype)
                stored = (s.verificationtextvalue(current, ftype, raw=True)
                          if current and current != 'Invalid' else [])
                if stored and locations.split_codes(current, stored)[0] != stored:
                    # located codes still in the profile field: a rewrite moves them
                    s.verificationtextvalue(current, ftype,
                                            value=s.verificationtextvalue(current, ftype))
                    moved += 1
                dropped += len(s.prune_pool_verification(ftype))   # after: moved codes too
                n_named, n_gone = self.name_edge_groups_by_place(s, ftype, current)
                named += n_named
                ungrouped += n_gone
            except Exception as e:
                log.info("pool verification move skipped for %s: %s", getattr(s, 'id', '?'), e)
        if unapart:
            log.info("Pool verification: %d word(s) had '… apart' codes renamed ('V1=V2 apart=a' "
                     "→ 'V1=V2=a').", unapart)
        if moved or dropped or named or ungrouped or unapart:
            log.info("Pool verification: %d word(s) had located codes moved from their profile "
                     "field to the pool field; %d pool code(s) dropped (a location the word no "
                     "longer has). Edge groups: %d renamed from check to place ('C2' of CVC → "
                     "'C#'); %d dropped (a place the word no longer has).",
                     moved, dropped, named, ungrouped)
            self.program.maybewrite(definitely=True)
        return moved, dropped

    def name_edge_groups_by_place(self, s, ftype, current=None):
        """One word: edge groups still under a CHECK name move to their PLACE (Kent 2026-12-04):
        with a profile, by its edge checks ('C2' of CVC → 'C#'); with none, the C1/V1 its class
        settles ('C-1-V': V1 → 'V#'). Then edge groups at a place the word no longer has are
        cleared (a CV that became CVC loses 'V#': it is heard again if it comes back). Returns
        (renamed, cleared)."""
        analang = self.program.db.analang
        raw = lambda name, value=None: s.annotationvaluebyftypelang(ftype, analang, name,
                                                                    value, raw=True)
        initial, syls, final = s.primitives(ftype)
        if current and current != 'Invalid':
            to_place = locations.edge_checks(current)
        else:
            current = None
            cls = locations.class_name(initial, syls, final)
            places = locations.class_locations(cls) if cls else ()
            to_place = {}
            for loc in places:
                if loc in ('#C', 'C1#V'):
                    to_place['C1'] = loc
                elif loc in ('#V', 'V1#C'):
                    to_place['V1'] = loc
            if cls and cls[0] == 'C' and cls.endswith('-1-V'):
                to_place['V1'] = 'V#'                  # CV, CCV: the only vowel ends the word
        gone = lambda name: s.annotationremovebyftypelang(ftype, analang, name)
        renamed = cleared = 0
        for check, loc in to_place.items():
            value = raw(check)
            if value and not raw(loc):
                raw(loc, value)
                gone(check)
                renamed += 1
        has = locations.locations_of_word(current, initial, final, syls)
        if has is not None:
            for loc in locations.EDGES:
                if loc not in has and raw(loc) and not (
                        loc in ('#C', 'C#') and raw(s.PRIMITIVE_INITIAL if loc == '#C'
                                                    else s.PRIMITIVE_FINAL) is None
                        and raw(loc) in ('C', 'V')):   # an old primitive, not a group
                    gone(loc)
                    cleared += 1
        return renamed, cleared

    def unsort_if_out_of_class(self, sense, ftype=None, anno=None):
        """Clear `sense`'s profile sort group and confirmed profile when the
        group doesn't fit the profile class its primitives name. True if it
        did. A word with no class (a primitive unset) or no sort is left
        alone. Writes nothing to disk; the caller does."""
        params = self.program.params
        ftype = ftype or params.ftype()
        analang = self.program.db.analang
        if anno is None:
            anno = sense.annotationvaluebyftypelang(ftype, analang, ftype)
        if not anno or anno in ('NA', 'Invalid'):
            return False
        pc = params.profile_class_of_sense(sense, ftype=ftype)
        beg, syls, end = params.parse_profile_class(pc)
        if not beg or params.profile_fits_class(anno, beg, syls, end):
            return False
        # The codes too: the scrub's constraint reads THEM, the class reads
        # the annotations, so a disagreement here is why it let this pass.
        try:
            codes = sense.primitiveverification(ftype)
        except Exception:
            codes = '?'
        log.info("Unsorting %s: profile %r doesn't fit its class %s "
                 "(primitive verification codes: %s)",
                 getattr(sense, 'id', '?'), anno, pc, codes)
        sense.annotationvaluebyftypelang(ftype, analang, ftype, '') # '' clears
        if sense.cvprofilevalue(ftype):
            sense.cvprofilevalue(ftype, False)
        return True

    def migrate_primitive_keys(self, ftype=None):
        """One-time, idempotent (Kent 2026-12-04: primitives renamed #C→#_,
        C#→_#). Per sense, on `ftype`'s analang form: an old '#C'/'C#'
        annotation holding a PRIMITIVE value ('C'/'V') moves to '#_'/'_#' when
        that is absent, and the old annotation is removed; any other value there
        is a LOCATION group ('#C' now names the word-initial consonants' pool)
        and is left alone, as are legacy '#C-slice'/'C#-slice' annotations. In
        '<ftype> primitive verification', codes '#C=X'/'C#=X' become '#_=X'/'_#=X'.
        Returns (annotations moved, senses whose codes were rewritten)."""
        ftype = ftype or self.program.params.ftype()
        analang = self.program.db.analang
        moved = recoded = 0
        for s in self.program.db.senses:
            try:
                av = s.annotationvaluebyftypelang
                for old, new in LEGACY_PRIMITIVE_KEYS.items():
                    v = av(ftype, analang, old, raw=True)
                    have = av(ftype, analang, new, raw=True)
                    if v in ('C', 'V') and not have:
                        av(ftype, analang, new, v, raw=True)
                        s.annotationremovebyftypelang(ftype, analang, old)
                        moved += 1
                    elif v in ('C', 'V') and v == have:
                        # the same primitive under both names: the old copy goes, or
                        # it would read as a GROUP named 'C'/'V' at that place
                        s.annotationremovebyftypelang(ftype, analang, old)
                        moved += 1
                codes = list(s.primitiveverification(ftype) or [])
                if codes:
                    renamed = list(dict.fromkeys(
                                    rename_primitive_code(c) for c in codes))
                    if renamed != codes:
                        s.primitiveverification(ftype, value=renamed)
                        recoded += 1
            except Exception as e:
                log.info("Primitive key migration skipped for sense %s: %s",
                         getattr(s, 'id', '?'), e)
        if moved or recoded:
            log.info("Primitive key migration (#C→#_, C#→_#): moved %d "
                     "annotation(s); rewrote primitive verification codes on "
                     "%d sense(s).", moved, recoded)
            self.program.maybewrite(definitely=True)
        return moved, recoded

    def migrate_cvprofiles_to_machine_form(self):
        """One-time migration. Old code wrote the machine analysis into the
        plain …-x-cvprofile form; now that form holds the user-confirmed sorting
        result (the data) and the analysis lives in the …-x-cvprofile_MT form.
        If NO _MT form exists anywhere for this ftype, the existing plain values
        are old analysis (regenerated every open), not user data — preserve each
        in its _MT form and clear the plain form so it isn't mistaken for a
        confirmed value. Idempotent: if any _MT form already exists, assume the
        migration was done. Runs before analysis reseeds the plain form."""
        ftype = self.profilesbysense['ftype']
        senses = self.program.db.senses
        if any(s.cvprofilemachinevalue(ftype) for s in senses):
            return  # analysis (_MT) form already present → already migrated
        moved = 0
        for s in senses:
            v = s.cvprofilevalue(ftype)
            if v:
                s.cvprofilemachinevalue(ftype, v)  # preserve old analysis in _MT
                s.cvprofilevalue(ftype, False)      # clear the data form
                moved += 1
        if moved:
            log.info("Migrated {n} '{ftype}' cvprofile value(s) from the data "
                    "form to the analysis (_MT) form".format(n=moved, ftype=ftype))

    def getprofilesbyps(self, ps):
        senses = self.program.db.sensesbyps[ps]
        self.sextracted[ps] = {}
        n = self._getprofiles(senses, ps)
        log.debug(_("Processed {n} forms to {ps} syllable profiles").format(n=n, ps=ps))
        return n

    def _getprofiles(self, senses, ps):
        # SYNCHRONOUS (1.3.22): the old code spawned a fire-and-forget thread per
        # sense and joined only the LAST one, so nearly all profile computations
        # raced — concurrently mutating the shared XML tree and the aggregation
        # dicts (sextracted/profilesbysense/formstosearch), which could land wrong
        # or incomplete and even differ run-to-run. Profile computation is cheap
        # regex work (and under the GIL the threads bought no real CPU win), so run
        # it in order: deterministic and race-free.
        todo = len(senses)
        withforms = 0 # senses with a form to profile: the honest count —
        for n, sense in enumerate(senses, 1): # template entries awaiting
            form, profile = self.getprofileofsense(sense, ps) # collection
            if form:                                     # have no form and
                withforms += 1                           # profile nothing
            if n % 100 == 0:
                log.debug(_("{count}: {form} > {profile}").format(
                    count=str(n)+'/'+str(todo), form=form, profile=profile))
        return withforms

    def extractsegmentsfromform(self, form, ps):
        form = self.rxdict.uncapitalized(form)  # a capital counts as its glyph
        for s in set(self.profilelegit) & set(self.rxdict.rx):
            for i in [j for j in self.rxdict.rx[s][0].findall(form) if j]:
                i = ''.join(i).lower()
                setnesteddictval(self.sextracted, 1, ps, s, i, addval=True)

    def getscounts(self):
        """This depends on self.sextracted, from run(), so should only
        run when that changes."""
        scount = {}
        for ps in self.sextracted:
            scount[ps] = {}
            for s in self.rxdict.rx:
                try:
                    scount[ps][s] = sorted(
                        [(x, self.sextracted[ps][s][x])
                         for x in self.sextracted[ps][s]],
                        key=lambda x: x[1], reverse=True)
                except KeyError:
                    pass
        self.program.slices.scount(scount)

    # ------------------------------------------------------------------
    # Main entry point
    # ------------------------------------------------------------------

    def run(self):
        """Build CV profiles for every sense in the database."""
        # Pick up persisted profile config from settings (loaded from file)
        s = self.program.settings
        for attr in ('distinguish', 'interpret', 'polygraphs', 'sextracted',
                     'scount', 'adhocgroups'):
            val = getattr(s, attr, None)
            if val is not None:
                setattr(self, attr, val)
        self.profileswdatabyentry = {}
        self._profile_conversions_logged = set() # per run: one line per input profile
        self._invalid_logged = set()
        self._syls_none_logged = set()
        self.profilesbysense = {}
        self.profilesbysense['Invalid'] = []
        self.profilesbysense['analang'] = self.program.db.analang
        self.profilesbysense['ftype'] = self.program.params.ftype()
        self.profiledguids = []
        self.formstosearch = {}
        self.sextracted = {}
        self.program.settings.notifyuserofextrasegments()
        self.polygraphcheck()
        self.checkinterpretations()
        self.setupCVrxs()
        # (Kent 2026-12-04: primitives renamed #C→#_, C#→_#) — BEFORE anything
        # below reads a primitive annotation or verification code.
        try:
            self.migrate_primitive_keys()
        except Exception as e:
            log.warning("Primitive key migration (#C→#_, C#→_#) stopped on an "
                        "error: %s", e)
        self.migrate_cvprofiles_to_machine_form()
        # Keep each word's profile SORT (lc annotation) legal per its confirmed
        # primitives, and clear any cvprofile verification that no longer matches —
        # BEFORE the slices below are built (they read the confirmed cvprofile form).
        self.scrub_sorts_to_primitives()
        try:
            self.carry_location_verifications()
        except Exception as e:
            log.warning("Location carry-over stopped on an error (words before it were "
                        "updated; unsaved): %s", e)
        try:
            self.move_pool_verifications()
        except Exception as e:
            log.warning("Pool verification move stopped on an error: %s", e)
        if self.program.params.PROFILE_CONSTRAINT.get('force_resort'):
            log.warning("PROFILE_CONSTRAINT['force_resort'] is ON (TESTING): "
                    "re-deriving EVERY word's syllable profile from the "
                    "constrained machine analysis, OVERWRITING confirmed sort "
                    "data. Turn it off and don't save over good data.")
        counts={ps:self.getprofilesbyps(ps) for ps in self.program.db.pss}
        log.info("Machine-profiled senses WITH FORMS by ps (senses without "
                "a form — e.g. uncollected template entries — profile "
                "nothing and aren't counted): {}".format(counts))
        # ps-INDEPENDENT coverage: a sense with no part of speech still has a form,
        # hence a CV profile, hence syllable-prep primitives. The loop above skips
        # it (db.pss drops falsy ps values), so compute its profile here too —
        # value only, under the PSLESS sentinel, with no per-ps aggregation.
        psless=[s for s in self.program.db.senses if not s.psvalue()]
        if psless:
            n=self._getprofiles(psless, PSLESS)
            log.info("Computed CV profiles for {n} part-of-speech-less word(s) "
                    "(prep is wordlist-wide; they have no ps for per-ps sorts)"
                    .format(n=n))
        if hasattr(self, 'adhocgroups'):
            for ps in self.adhocgroups:
                for a in self.adhocgroups[ps]:
                    log.debug("Adding {} to {} ps-profile: {}".format(
                        a, ps, self.adhocgroups[ps][a]))
                    # SKIP IDS THAT ARE GONE. An ad hoc group naming a sense
                    # since deleted or merged raised KeyError here on EVERY
                    # boot (pre-workshop audit, 2026-10-12).
                    ids=self.adhocgroups[ps][a]
                    these = [self.program.db.sensedict[i] for i in ids
                             if i in self.program.db.sensedict]
                    if len(these) != len(ids):
                        log.info("ad hoc group %r (%s): %d of %d senses no "
                                 "longer exist; skipped", a, ps,
                                 len(ids)-len(these), len(ids))
                    setnesteddictval(self.profilesbysense, these, ps, a)
        else:
            self.adhocgroups = {}
        SliceDict(self.adhocgroups, self.profilesbysense, self.program)
        # Trying the cross-profile sorting locations on real data (Kent, 2026-11-25)
        locations.log_report(self.profilesbysense, adhoc=self.adhocgroups)
        # If syllable prep has been STARTED (any word carries a #_ primitive),
        # re-seed the primitives from the now-current profiles and rebuild the prep
        # slice node AT LOAD — so syllable_prep_complete is honest without waiting
        # for a 'Sort!' press (a word that only just became analyzable, e.g.
        # 'always', gets its syls now, not on the next prep run). Pristine DBs are
        # left untouched. Same idempotent rule (params.seed_sense_primitives) as
        # the prep-task presort, so the two can't drift.
        ftype = self.program.params.ftype()
        analang = self.program.db.analang
        if any(s.annotationvaluebyftypelang(ftype, analang, PRIM_INITIAL)
                for s in self.program.db.senses):
            tally = {'seeded': 0, 'edges': 0, 'defaulted': 0, 'syls': 0,
                     'backfilled': 0}
            for s in self.program.db.senses:
                tag = self.program.params.seed_sense_primitives(s, ftype, analang)
                if tag in tally:
                    tally[tag] += 1
            if any(tally.values()):
                log.info("Load: seeded syllable primitives (seeded=%d "
                        "edges-from-form=%d defaulted=%d syls-backfilled=%d "
                        "other-backfilled=%d).",
                        tally['seeded'], tally['edges'], tally['defaulted'],
                        tally['syls'], tally['backfilled'])
            try:
                SyllableSliceDict(self.program,
                                self.program.slices.ps(), ftype).build()
            except Exception as e:
                log.info("Load: couldn't rebuild syllable prep slices: %s", e)
        if self.program.slices.profile():
            self.getscounts()
        self.program.settings.storesettingsfile(setting='profiledata')
