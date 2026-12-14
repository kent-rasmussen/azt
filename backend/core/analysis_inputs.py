# coding=UTF-8
from utilities.i18n import _, N_
from utilities import logsetup
log=logsetup.getlog(__name__)

import sys
import collections
import re
# import datetime
# import tkinter as tk
from utilities.utilities import *
from utilities import file, htmlfns
from io_put import lift
# import time
# import webbrowser
# import os
# import platform
# import subprocess
# import threading
# import json
# import itertools
# import inspect
# import multiprocessing

from utilities.error_handler import notify_error as ErrorNotice

from backend.core.lexicon import Tone

# Syllable-prep PRIMITIVE keys (annotation names, check names, verification
# codes). (Kent 2026-12-04: primitives renamed #C→#_, C#→_#): the key says
# WHERE (word-initial / word-final), the value ('C'/'V') says WHAT — which frees
# '#C', 'C#', '#V', 'V#' to name pooled sorting LOCATIONS (locations.py).
# Mirrors lift.Sense.PRIMITIVE_INITIAL / PRIMITIVE_FINAL.
PRIM_INITIAL='#_'
PRIM_FINAL='_#'
PRIM_SYLS='syls'
PRIMITIVES=(PRIM_INITIAL,PRIM_FINAL,PRIM_SYLS)
# The pre-2026-12-04 names, read only by the one-time migrations.
LEGACY_PRIMITIVE_KEYS={'#C':PRIM_INITIAL,'C#':PRIM_FINAL}
def rename_primitive_code(code):
    """'#C=X' → '#_=X', 'C#=X' → '_#=X'; any other code unchanged."""
    k,sep,v=str(code).partition('=')
    if sep and k in LEGACY_PRIMITIVE_KEYS:
        return LEGACY_PRIMITIVE_KEYS[k]+sep+v
    return code

class Glosslangs(list):
    """The gloss languages, IN THE USER'S ORDER (first is shown first).
    At most two; no duplicates; no None."""
    def sanitycheck(self):
        # ORDER-PRESERVING: this was list(set(self)), which put the two
        # languages in hash order after every change, so the user could
        # not choose which came first (Kent, 2026-10-19).
        self[:]=[l for l in dict.fromkeys(self) if l is not None]
        del self[2:] #in place; `self=self[:2]` only rebound a local name
        if len(self) < 1:
            ErrorNotice(_("Hey, you have no gloss languages set!"))
    def lang1(self,lang=False):
        if self and lang is False: #i.e., not specified
            return self[0]
        if len(self) > 1 and self[1] == lang:
            # Choosing the second language as first SWAPS them; it used to
            # overwrite the first, leaving the second language "only".
            self[0],self[1]=self[1],self[0]
        elif self:
            self[0]=lang #before others
        else:
            self.append(lang)
        self.sanitycheck()
    def lang2(self,lang=None):
        if len(self) >1:
            if not lang:
                return self[1]
            elif self[0] == lang:
                self[0],self[1]=self[1],self[0] #the first, chosen second: swap
            else:
                self[1]=lang
        elif len(self) == 1:
            if lang and self[0] == lang:
                log.debug("Second glosslang is already the first; not adding.")
            elif lang:
                self.append(lang)
        else:
            log.debug("Tried to set second glosslang, without first set.")
        self.sanitycheck()
    def langs(self,langs=None):
        if langs is None:
            return self
        else:
            n=min(len(langs),2)
            for i in [0,1]:
                if i < len(langs):
                    self[i]=langs[i]
                elif i < len(self):
                    self.pop(i)
    def rm(self,lang):
        """This could be either position, and if lang1 will promote lang2"""
        self.remove(lang)
    def __init__(self, langlist=None):
        super(Glosslangs, self).__init__()
        if langlist:
            self.extend(langlist)

class ToneFrames(dict):
    def addframe(self,ps,name,defn):
        """Add frame `name` to `ps`. Returns True if added, False if refused.

        A DUPLICATE IS A NAME ALREADY IN THIS PS. This checked `name in self`,
        but self is keyed by ps — so a second "Isolation" for Noun silently
        REPLACED the first, while a Noun frame named "Verb" was refused
        (pre-workshop tone tests, 2026-10-13)."""
        if not isinstance(defn,dict):
            log.error(_("The supplied frame definition isn’t a dictionary: {defn}"
                        "").format(defn=defn))
            return False
        if name in self.get(ps,{}):
            log.error(_("The supplied frame name is already there: {name} ({defn})"
                        "").format(name=name,defn=defn))
            return False
        if not ps in self:
            self[ps]={}
        self[ps][name]=defn
        log.info("Added tone frame %s/%s (now %s)",
                 ps, name, list(self[ps]))
        return True
    def store(self):
        log.info(_("Saving toneframes dict to file"))
        self.program.settings.storesettingsfile('toneframes')
    #def write
    def source(self,dict=None):
        if dict:
            updated=False
            for ps in dict:
                self[ps]=dict[ps]
                for name in self[ps]:
                    try:
                        if 'field' not in self[ps][name]:
                            updated=True
                            self[ps][name]['field']='lc'
                    except TypeError as e:
                        log.info(_("problem with frame at ps:{ps}, name:{name} ({error})"
                                "").format(ps=ps,name=name,error=e))
            if updated:
                log.info(_("updated toneframes for field; you should save it!"))
        return self
    def __init__(self, program, dict=None):
        self.program=program
        self.program.toneframes=self
        super(ToneFrames, self).__init__()
        self.source(dict)

class CheckParameters(object):
    """This stores and returns current cvt/type and check only; there is not check
    here that the setting is valid (done in status), nor that the consequences
    of the change are done (done in check)."""
    """None of this is language/project dependent, nor with mutable options"""
    def verify(self):
        t=self.cvt()
        if t not in self._cvts:
            self.cvt(self.cvts()[0])
        """The following are not (yet?) renewed here"""
        check=self.check()
        if check not in self.checks():
            self.check(self.checks()[0])
        group=self.group()
        if check not in self.groups():
            self.group(self.groups()[0])
    SYLLABLE_CVT='σ'        # the syllable tier's code. Kent, 2026-10-02: "syllable
                            # --> :sigma: everywhere a code is used. S alone is
                            # **always** sonorant. segmental --> 'CV'." σ is the
                            # standard single-letter symbol for a syllable.
    LEGACY_SYLLABLE_CVT='S' # the code until 2026-10-02; still arrives from
                            # settings files and status keys written before then.
    def cvt(self,cvt=None):
        """This needs to change checks"""
        if cvt is not None:
            if cvt==self.LEGACY_SYLLABLE_CVT:
                log.info("cvt 'S' is the pre-σ code for the syllable tier; "
                         "reading it as 'σ' (S alone is the sonorant class now)")
                cvt=self.SYLLABLE_CVT
            self._cvt=cvt
        elif not hasattr(self,'_cvt'):
            self._cvt=None
        return self._cvt
    def cvts(self):
        """This depends on nothing, so can go anywhere, and shouldn't need to
        rerun. This is a convenience wrapper only."""
        return list(self._cvts)
    def cvtdict(self):
        """The check types' names, TRANSLATED NOW: {cvt: {'sg','pl'}}.

        The names were plain English in `_cvts` and nothing translated
        them, so "Vowels" stayed "Vowels" on every interface (Kent,
        2026-10-19). They are marked `N_()` there and translated here, at
        each call, so they follow the interface language as it changes.
        A copy: callers can't alter the source names."""
        return {cvt: {k: _(v) for k, v in names.items()}
                for cvt, names in self._cvts.items()}
    def cvtname(self,cvt=None,n='sg'):
        if not cvt:
            cvt=self.cvt() #this shouldn't necessarily set current cvt.
        return _(self._cvts[cvt][n]) #translated at use; see cvtdict
    # --- syllable PROFILE-CLASS helpers (the cvt='S' slice = Beg+count+End,
    #     DERIVED by composing the three confirmed primitives — NOT a sorted
    #     group-of-groups; contrast the segmental macrogroup/glyph) ---
    SYLLABLE_SLICE_SENTINEL='whole-word' #profile dim while doing the 3 primitives
    SYLLABLE_PREP_PS='*' #ps dim sentinel: PREP is wordlist-wide. The three
                #primitives (#C/C#/syls) are ps-INDEPENDENT form facts, so their
                #slices and verify state live under one shared ps key, not per-ps.
                #ps re-enters only downstream as the (profile × ps) segmental slice.
    def compose_profile_class(self,beg,syls,end):
        # e.g. 'C2V'. beg/end are single 'C'/'V'; syls is the (possibly multi-
        # digit) count — so no delimiter is needed and parse is positional.
        return '{}{}{}'.format(beg,syls,end)
    def parse_profile_class(self,key):
        # Inverse of compose: first char = beg, last char = end, middle = syls.
        key=str(key)
        if len(key)>=3 and key[0] in 'CV' and key[-1] in 'CV' and key[1:-1].isdigit():
            return (key[0],key[1:-1],key[-1])
        return (None,None,None)  # sentinel / not a profile class
    def profile_class_of_sense(self,sense,ftype=None):
        """Compose a sense's Beg+count+End profile class from its three primitive
        annotations (#_ / syls / _#). None until all three are set."""
        ftype=ftype or self.ftype()
        analang=self.program.db.analang
        beg=sense.annotationvaluebyftypelang(ftype,analang,PRIM_INITIAL)
        syls=sense.annotationvaluebyftypelang(ftype,analang,'syls')
        end=sense.annotationvaluebyftypelang(ftype,analang,PRIM_FINAL)
        if not (beg and syls and end):
            return None
        return self.compose_profile_class(beg,syls,end)
    def illegal_profile_symbols(self,profile):
        """The characters in `profile` that are not profile symbols at all.

        profile_fits_class answers SHAPE (which edges, how many syllables) and
        cannot answer VOCABULARY: _segment_type reads anything that isn't
        V/Ṽ as a consonant, so every stray letter is a legal-looking C and a
        hand-typed 'NAV' satisfies C-initial/V-final/1-syllable perfectly.
        Field repro 2026-09-02 (OBT's nml): a group 'NAV' with 9 words in it,
        annotation lc=NAV on each, machine profile 'CV', nothing verified — and
        no 'NA' anywhere in the file, so it was typed on the by-hand page, not
        derived. The uppercase in submit() means a typed 'nav' arrives as 'NAV'.

        Same test the machine path already applies (profiles.getprofileofsense
        clamps a non-profilelegit result to 'Invalid'), so the two agree on what
        a profile may contain. Returns [] when it can't find the vocabulary,
        rather than guessing — refusing on an unknown inventory would block
        legitimate entry."""
        legit=getattr(getattr(self.program,'profiles',None),'profilelegit',None)
        if not legit:
            return []
        return sorted({c for c in str(profile or '') if c not in set(legit)})
    def profile_fits_class(self,profile,beg,syls,end):
        """Is `profile` (a CV string) COMPATIBLE with a class's primitives?

        Delegates to profile_satisfies, the one range-aware predicate: a syllable
        is one OR MORE vowels, so a vowel run can be read as one syllable or
        several and 'CVVCV' is legitimately 2 or 3 syllables — compatible with
        both C2V and C3V. This used to demand syllable_count(profile)==n, i.e.
        the LOW end of that range only, and so rejected 'CVVCV' as not
        "3 syllable(s)" on the by-hand entry page (Kent 2026-07-28). Compatible
        is also the right question here: which class a profile SEEDS to by
        default is a separate, single-valued thing (the low end — see
        syllable_count and its callers).

        profile_satisfies is additionally modifier-aware ('Vː' is one vowel
        segment), where word_initial/word_final look at bare first/last chars."""
        if not profile:
            return False
        return self.profile_satisfies(profile,beg=beg,end=end,syls=syls)
    def profile_syllable_range(self,profile):
        """(low, high) syllable readings of a profile: vowel-SEQUENCES ..
        individual vowels. The ambiguity a class membership test has to allow;
        equal when the profile has no multi-vowel run."""
        segs=self._profile_segments(profile)
        return len(self._vowel_runs(segs)),self._individual_vowels(segs)
    def profile_edges(self,profile):
        """(first,last) segment TYPES ('C'/'V'), the modifier-aware counterpart of
        word_initial/word_final. (None,None) for an empty profile."""
        segs=self._profile_segments(profile)
        if not segs:
            return None,None
        return self._segment_type(segs[0]),self._segment_type(segs[-1])
    def _distribute_extra(self,total,k,cap):
        """Yield length-k tuples (each 0..cap) summing to `total` — the 'extra'
        length added to each slot beyond its baseline 1. Used to enumerate profile
        candidates by increasing total length (simplest first)."""
        if k==0:
            if total==0:
                yield ()
            return
        for first in range(0,min(cap,total)+1):
            if total-first<=cap*(k-1):
                for rest in self._distribute_extra(total-first,k-1,cap):
                    yield (first,)+rest
    def legal_profiles_for_class(self,beg,syls,end,exclude=(),limit=12,percap=2):
        """Propose NEW legal CV profiles for a (beg,syls,end) profile class,
        SIMPLEST-FIRST (all-length-1 baseline, then minimal doublings), skipping
        any in `exclude` (already-sorted profiles), stopping at `limit`. Anything
        rarer is set by hand on the free-entry page. `percap` = max extra length
        per slot (so each C-cluster / V-run is 1..1+percap long; default 1–3). The
        class skeleton = one C-cluster before the 1st V iff beg=C, one between each
        adjacent V-run pair (syls-1 interludes), one after the last V iff end=C.
        See ADR 0003 / the CV-group creation-and-merging item."""
        try:
            N=int(syls)
        except (TypeError,ValueError):
            return []
        if N<1 or beg not in ('C','V') or end not in ('C','V'):
            return []
        slots=[]
        if beg=='C':
            slots.append('C')
        for i in range(N):
            slots.append('V')
            if i<N-1:
                slots.append('C')  # interlude between this V-run and the next
        if end=='C':
            slots.append('C')
        k=len(slots)
        exclude=set(exclude)
        out=[]; seen=set(); extra=0
        while extra<=percap*k and len(out)<limit:
            for dist in self._distribute_extra(extra,k,percap):
                prof=''.join(slots[i]*(1+dist[i]) for i in range(k))
                if prof in seen:
                    continue
                seen.add(prof)
                if prof in exclude:
                    continue
                out.append(prof)
                if len(out)>=limit:
                    break
            extra+=1
        return out
    def unused_profiles_for_class(self,beg,syls,end,limit=12):
        """legal_profiles_for_class MINUS the profiles already sorted into this
        class (its status node 'groups') — i.e. the pickable NEW options. Kept
        separate from legal_profiles_for_class so that stays a pure example
        generator (callers that 'just want an example' don't pay the exclusion)."""
        cls=self.compose_profile_class(beg,syls,end)
        try:
            # `SYLLABLE_PREP_PS`, not the live ps: syllable state carries no ps
            # (2026-09-30, the syllable-sort-is-not-per-ps item), so reading it
            # under one would find an empty node and offer profiles already in
            # use under another category.
            node=self.program.status.node(cvt='σ',ps=self.SYLLABLE_PREP_PS,
                                          profile=cls,check=self.ftype())
            inuse=set(node.get('groups',[]))
        except Exception:
            inuse=set()
        return self.legal_profiles_for_class(beg,syls,end,exclude=inuse,limit=limit)
    # --- the three primitives, derived by orthography from a profile string.
    # Canonical home (they used to live on the Syllables task mixin) so they can
    # be reached OFF the live task — e.g. assign_slices' orthographic placement on
    # the board-render rebuild, where program.task may not be a syllable task.
    # Pure functions of the profile string.
    VOWEL_SYMS=('V','Ṽ') #vowel symbols in a computed profile string
    def orthographic_edges(self,sense,ftype=None,analang=None):
        """(#C, C#) read off the FORM — for words whose CV profile can't be
        analyzed. The two edge primitives are facts about the first and last
        SEGMENT, so they don't need a whole-word profile: segment the form with the
        same per-class polygraph patterns profileofform uses
        (rxdict.segmentsofform) and read the outermost SEGMENTAL classes.

        Skipped when reading the edges: characters no class matches (returned as
        '?'), and the non-segmental classes — tone, length, nasalization, '.', '=',
        '<'. So one out-of-alphabet letter mid-word (the usual reason a profile
        comes back 'Invalid') no longer costs the edges, and a tone-marked final
        vowel is still a vowel.

        (None,None) when the form is missing or nothing in it classifies at all —
        the caller decides what to do with genuinely unreadable input."""
        ftype=ftype or self.ftype()
        analang=analang or self.program.db.analang
        form=sense.textvaluebyftypelang(ftype,analang)
        if not form:
            return None,None
        profiles=getattr(self.program,'profiles',None)
        rxdict=getattr(profiles,'rxdict',None)
        if rxdict is None or not hasattr(rxdict,'segmentsofform'):
            return None,None
        segmental=(set(getattr(profiles,'profilesegments',
                                ['N','G','S','D','C','V','ʔ']))
                    |set(self.VOWEL_SYMS))
        try:
            classes=[c for _sub,c in rxdict.segmentsofform(form)
                        if c in segmental]
        except Exception as e:
            log.info("orthographic_edges(%s): %s",getattr(sense,'id','?'),e)
            return None,None
        if not classes:
            return None,None
        edge=lambda c:'V' if c in self.VOWEL_SYMS else 'C'
        return edge(classes[0]),edge(classes[-1])
    def word_initial(self,profile):
        return 'V' if profile and profile[0] in self.VOWEL_SYMS else 'C'
    def word_final(self,profile):
        return 'V' if profile and profile[-1] in self.VOWEL_SYMS else 'C'
    def syllable_count(self,profile):
        # number of maximal vowel-runs (vowel-sequences separated by consonants)
        n=0; inrun=False
        for ch in (profile or ''):
            v=ch in self.VOWEL_SYMS
            if v and not inrun:
                n+=1
            inrun=v
        return max(n,1)  # every word is at least one syllable (0 is nonsense)
    def has_written_form(self,sense,ftype,analang=None):
        """Does this word have a written form to analyse and annotate? An
        audio-only word has none: the #C/C#/syls and profile annotations live ON
        the written form's node, so every attempt to seed or trust them logged
        "has no wmg form; can't apply …", at every start (Kent, 2026-10-13:
        apply the eligibility rule of the profile offer to those lines too).
        ONE TEST for the seeder, the trust writers and the profile offer."""
        analang=analang or self.program.db.analang
        try:
            form=sense.textvaluebyftypelang(ftype,analang)
        except Exception:
            form=None
        return bool(form and str(form).strip())
    def seed_sense_primitives(self,sense,ftype,analang):
        """Seed a sense's #C/C#/syls primitive annotations (and the profile
        annotation) from its CV profile, IDEMPOTENTLY — the single seeding rule
        shared by the load-time pass and the prep-task presort, so they can't
        drift. Prefers the confirmed profile, falling back to the machine analysis
        (so a word whose plain profile hasn't synced yet, e.g. 'always', is still
        analyzable). Returns a tag for the caller's counters:
          'seeded'    — first bucketing from a valid profile (all three set)
          'edges'     — no readable profile, but the form's first/last SEGMENT gave
                        #C/C# (orthographic_edges); syls intentionally left unset
          'defaulted' — nothing in the form classified either → #C=C/C#=C, the
                        last-resort bucket, syls left unset
          'syls'      — backfilled a missing syls on an already-bucketed, now-
                        analyzable word (the bug that stranded words like 'always')
          'backfilled'— filled some other missing primitive on a bucketed word
          None        — already complete / nothing to do.

        EACH PRIMITIVE IS INDEPENDENT. This used to branch on `not #C`, treating
        "#C absent" as "not yet bucketed" and seeding all three together — so any
        word holding SOME of the three could never acquire the rest. syls got a
        special-case backfill when that stranded 'always'; C# never did, which
        stranded 'mʌchete' (#C=C, syls=3, no C#) — unsortable, and invisible to
        next_unverified_slice() because a word in no group is in no slice, so prep
        reported complete with it outstanding (Kent 2026-08-28). Adding a second
        special case would just move the seam, so the gate is gone: work out what
        is MISSING, then fill exactly that, whatever the combination.

        A WORD WITH NO WRITTEN FORM IS SKIPPED (None): there is nothing to read
        primitives off, and nowhere to write them (`has_written_form`)."""
        if not self.has_written_form(sense,ftype,analang):
            return None
        av=sense.annotationvaluebyftypelang
        stored=av(ftype,analang,'syls')
        if stored is not None and not self.valid_value('syls',stored):
            # A stored 0 (or worse) is not a cardinal; the type repairs it to
            # its nearest value, 1 — what "normalise a nonsensical 0" did here
            # by hand until 2026-10-02.
            fixed=self.coerce_value('syls',stored)
            if fixed is not None:
                av(ftype,analang,'syls',fixed)
        profile=sense.cvprofilevalue(ftype) or sense.cvprofilemachinevalue(ftype)
        valid=bool(profile) and profile!='Invalid'
        missing=[k for k in PRIMITIVES if not av(ftype,analang,k)]
        if not missing:
            return None
        first_bucketing=len(missing)==3 # nothing known yet: the old 'seeded' case
        if valid:
            derive={PRIM_INITIAL: lambda:self.word_initial(profile),
                    PRIM_FINAL:   lambda:self.word_final(profile),
                    'syls': lambda:str(self.syllable_count(profile))}
            for k in missing:
                av(ftype,analang,k,derive[k]())
            if not av(ftype,analang,ftype):
                av(ftype,analang,ftype,profile)
            if first_bucketing:
                return 'seeded'
            return 'syls' if 'syls' in missing else 'backfilled'
        # Un-analyzable (capitalised, multi-word, out-of-alphabet …). The edges
        # are still facts about the first/last SEGMENT, so READ THEM OFF THE
        # FORM rather than calling both consonant: the old blanket default
        # parked vowel-final words in C#=C for no reason visible to the user,
        # and #C/C# are closed binaries with no sort page, so nothing ever
        # offered them for correction (Kent 2026-07-29). Only the edges that
        # are actually missing get written, so a confirmed edge is never
        # overwritten by a guess.
        #   syls: ONE, NOT UNSET. This used to leave syls empty with the note
        # "the syls sort will ask for it" — there is no syls sort (prep is
        # verify-only), so a word with no count was in no group, in no
        # slice, and prep completed around it (syllable_prep_complete logs
        # these as "prep unsorted in syls" and does not block). The cardinal
        # type's minimum is the honest default: every word is at least one
        # syllable, and Longer on the verify page raises it. Kent,
        # 2026-10-02: "just give them 1 syl, and users can increase as
        # needed."
        edges=[k for k in missing if k in (PRIM_INITIAL,PRIM_FINAL)]
        beg,end=self.orthographic_edges(sense,ftype,analang) if edges else (None,None)
        for k,e in ((PRIM_INITIAL,beg),(PRIM_FINAL,end)):
            if k in edges:
                av(ftype,analang,k,e or 'C')
        if 'syls' in missing:
            av(ftype,analang,'syls','1')
        guessed=[e for k,e in ((PRIM_INITIAL,beg),(PRIM_FINAL,end))
                 if k in edges and e is None]
        if guessed or 'syls' in missing:
            return 'defaulted'
        return 'edges' if first_bucketing else 'backfilled'
    # --- reconciling a machine CV profile with the user's CONFIRMED primitives.
    # A machine analysis can contradict what the user verified — e.g. 'CVCV' for a
    # word confirmed C_1_C. constrain_profile reconciles it SYLLABLES-FIRST, then
    # edges, so we never "fix" an edge by deleting a syllable's vowel:
    #   1. Syllable count. A profile's count is ambiguous between its vowel-
    #      SEQUENCE count (VV=1, a diphthong) and its INDIVIDUAL-vowel count (VV=2,
    #      hiatus). If the confirmed `syls` lies in [sequences .. individuals] the
    #      profile is already consistent — leave the vowels alone. Otherwise adjust
    #      vowel runs — REMOVING a run (when over) or ADDING one (when under) —
    #      preferring an edge run whose removal OR addition also satisfies that
    #      edge's C/V constraint (one move, two fixes).
    #   2. Edges. Add/remove CONSONANTS only so the first segment matches #C and the
    #      last matches C#. We never delete a syllable's vowel just to fix an edge —
    #      vowels change ONLY in step 1, and only to reconcile the count.
    #   3. Fallback. If still inconsistent, emit the canonical 'CV' per syllable
    #      (+ final C if C#=C, − initial C if #C=V) — guaranteed consistent, flagged
    #      so the caller logs it.
    # Returns a dict {profile, changed, fallback, valid}; the caller logs (deduped).
    # See the sort-syllables design.
    SEGMENT_BASES=set('NGSDCVʔ')|{'Ṽ'} # base segment chars; everything else (length
                                        # ː, tone, '.', '=', '<', combining marks)
                                        # is a MODIFIER that rides the prior segment
    PROFILE_CONSTRAINT={
        'enabled':True,    # master switch for the whole reconciliation
        'force_resort':False, # TESTING ONLY. Normally the constrained profile is
                          # written to the presort/data form only while it's still
                          # UNCONFIRMED; this also overwrites an already-(pre)sorted
                          # profile, so you can SEE the constraint act on existing
                          # data. It CLOBBERS confirmed sort results — never leave
                          # it on for real work, and don't save over good data.
    }
    def _profile_segments(self,profile):
        """Split a profile into segments: a base char (consonant/vowel class) plus
        any following MODIFIER chars — so 'Vː' is ONE segment, not two."""
        segs=[]
        for ch in (profile or ''):
            if ch in self.SEGMENT_BASES or not segs:
                segs.append(ch)
            else:
                segs[-1]+=ch # modifier attaches to the preceding segment
        return segs
    def _segment_type(self,seg):
        """'V' if a segment carries a vowel-class char, else 'C'."""
        return 'V' if any(c in self.VOWEL_SYMS for c in seg) else 'C'
    def _vowel_runs(self,segs):
        """(start, stop) index ranges of each maximal vowel-segment run."""
        runs=[]; i=0; n=len(segs)
        while i<n:
            if self._segment_type(segs[i])=='V':
                j=i
                while j<n and self._segment_type(segs[j])=='V':
                    j+=1
                runs.append((i,j)); i=j
            else:
                i+=1
        return runs
    def profile_vowel_runs(self,profile):
        """Vowel-SEQUENCE count of a profile (VV = one). The LOW end of a profile's
        ambiguous syllable count; the high end is its individual-vowel count."""
        return len(self._vowel_runs(self._profile_segments(profile)))
    def _individual_vowels(self,segs):
        return sum(1 for s in segs if self._segment_type(s)=='V')
    def check_segments(self,check,profile):
        """(segments, hits) for showing WHICH part of `profile` a check is about:
        the profile split into segments, and the indices the check names.

        So 'V1' on 'CVCC' → (['C','V','C','C'], {1}) and 'C1=C2' on 'CVCV' →
        ({0,2}), which a caller renders as C**V**CC / **C**V**C**V instead of
        stacking 'CVCC' over 'V1' and making the user combine them (Kent
        2026-08-24).

        Indices are into SEGMENTS, not characters — 'Vː' is one segment, so
        string indexing would highlight the wrong thing.

        Understands the positional vocabulary: a token '<C|V><n>' anywhere in a
        check joined by '=' or 'x' (C1, V1, C1=C2, C1=C2=C3, C2xC3). Returns
        hits=None — NOT an empty set — for anything it can't map, so a caller can
        tell 'nothing to highlight' from 'this check isn't positional' and fall
        back rather than silently showing an unmarked profile."""
        segs=self._profile_segments(profile)
        if not segs or not check:
            return segs,None
        hits=set()
        found=False
        for token in re.split(r'[=x]',str(check)):
            m=re.fullmatch(r'([CV])(\d+)',token.strip())
            if not m:
                continue
            want,n=m.group(1),int(m.group(2))
            if n<1:
                continue
            found=True
            seen=0
            for i,s in enumerate(segs):
                if self._segment_type(s)==want:
                    seen+=1
                    if seen==n:
                        hits.add(i)
                        break
        return segs,(hits if found else None)
    def profile_satisfies(self,profile,beg=None,end=None,syls=None):
        """True iff `profile` is consistent with the confirmed primitives: first
        segment is beg's type, last is end's type, and `syls` lies in the profile's
        ambiguity range [vowel-sequences .. individual-vowels]."""
        segs=self._profile_segments(profile)
        if not segs:
            return False
        if beg and self._segment_type(segs[0])!=beg:
            return False
        if end and self._segment_type(segs[-1])!=end:
            return False
        if syls is not None:
            try:
                target=int(syls)
            except (TypeError,ValueError):
                target=None
            if target is not None and not (len(self._vowel_runs(segs))
                                            <=target<=self._individual_vowels(segs)):
                return False
        return True
    def _default_profile(self,beg=None,end=None,syls=None):
        """The guaranteed-consistent fallback: 'CV' per syllable, + final C if
        C#=C, − initial C if #C=V."""
        try:
            s=max(int(syls),1)
        except (TypeError,ValueError):
            s=1
        p='CV'*s
        if end=='C':
            p+='C'
        if beg=='V':
            p=p[1:]
        return p
    def _reduce_vowel_runs(self,segs,target,beg,end):
        """Drop vowel runs until there are `target` of them, preferring an edge run
        whose removal ALSO satisfies that edge's C constraint (two fixes), else the
        trailing run."""
        runs=self._vowel_runs(segs)
        while len(runs)>max(target,0):
            if beg=='C' and runs[0][0]==0:            # leading vowel run; #C wants C
                a,b=runs[0]
            elif end=='C' and runs[-1][1]==len(segs): # trailing vowel run; C# wants C
                a,b=runs[-1]
            else:                                     # otherwise trim from the end
                a,b=runs[-1]
            segs=segs[:a]+segs[b:]
            runs=self._vowel_runs(segs)
        return segs
    def _add_vowel_runs(self,segs,target,beg,end):
        """Add isolated vowels until there are `target` runs, but ONLY at an edge
        that wants a vowel and lacks one (two fixes: +1 syllable AND the V edge).
        Interior insertion is unknowable, so any shortfall is left for the fallback."""
        if beg=='V' and (not segs or self._segment_type(segs[0])=='C') \
                and len(self._vowel_runs(segs))<target:
            segs=['V']+segs
        if end=='V' and (not segs or self._segment_type(segs[-1])=='C') \
                and len(self._vowel_runs(segs))<target:
            segs=segs+['V']
        return segs
    def constrain_profile(self,profile,beg=None,end=None,syls=None,cfg=None):
        """Reconcile a machine profile with the confirmed primitives — syllables
        first, then edges (see the block comment above). Returns a dict
        {profile, changed, fallback, valid}; primitives given as None are not
        constrained."""
        cfg=cfg or self.PROFILE_CONSTRAINT
        if not cfg.get('enabled') or not profile or profile=='Invalid':
            return {'profile':profile,'changed':False,'fallback':False,'valid':True}
        orig=profile
        try:
            target=int(syls)
        except (TypeError,ValueError):
            target=None
        segs=self._profile_segments(profile)
        # 1. SYLLABLES — only when `syls` is outside the profile's ambiguity range.
        if target is not None:
            seqs=len(self._vowel_runs(segs)); indiv=self._individual_vowels(segs)
            if target<seqs:               # too many vowel sequences → remove
                segs=self._reduce_vowel_runs(segs,target,beg,end)
            elif target>indiv:            # too few vowels → add (edge-aware only)
                segs=self._add_vowel_runs(segs,target,beg,end)
        # 2. EDGES — consonants only; never touch the (now-correct) vowels.
        if beg=='C' and segs and self._segment_type(segs[0])=='V':
            segs=['C']+segs
        elif beg=='V':
            while segs and self._segment_type(segs[0])=='C':
                segs.pop(0)
        if end=='C' and segs and self._segment_type(segs[-1])=='V':
            segs=segs+['C']
        elif end=='V':
            while segs and self._segment_type(segs[-1])=='C':
                segs.pop()
        new=''.join(segs)
        # 3. FALLBACK if reconciliation didn't land a consistent profile.
        fallback=False
        if not self.profile_satisfies(new,beg,end,target):
            new=self._default_profile(beg,end,target); fallback=True
        valid=self.profile_satisfies(new,beg,end,target)
        return {'profile':new,'changed':new!=orig,'fallback':fallback,'valid':valid}
    def is_syllable_primitive_check(self,check=None):
        # the three sorts that establish the profile class (run on the whole
        # wordlist); none of them join.
        return (check or self.check()) in PRIMITIVES
    # Annotation names that are NOT checks, however they got into the file.
    #
    # azt's checks are INTERNALLY defined (Analysis.renewchecks: _checknames per
    # cvt for segmental, ftype for 'S', program.toneframes for 'T'); nothing
    # about them comes from the lexicon. But the STATUS set is file-derived —
    # status[cvt][ps][profile] is populated from annotation NAMES
    # (lift.annotation_values_by_ps_profile), and that name space is shared with
    # the collab daemon, which stamps
    # <annotation name="azt-lift-conflict" value="ours|theirs"/> on the parent of
    # a merge conflict (azt_collabd/lift_merge.py:45). So the marker arrived as a
    # check with groups 'ours'/'theirs' — and since no sense carries an
    # 'azt-lift-conflict=ours' verification code, as a slice that can NEVER
    # verify: permanent outstanding work in the status field, offering itself for
    # verification (Kent 2026-09-02, seeing it there).
    #
    # NOT added to is_syllable_primitive_check: that tuple is a semantic claim
    # about the three prep sorts — is_syllable_boolean_check and
    # syllable_prep_complete read the same concept — so listing a merge marker
    # there would gate Task-1 completion on verifying it.
    #
    # The PREFIX carries the general case: 'azt-' is reserved for annotations
    # written by the TOOLING rather than by the linguist, which is already the
    # daemon's own practice ('azt-lift-conflict', 'azt-lift-conflict-fields'), so
    # a marker added there later is ignored without a change here. A user check
    # can't collide: check codes are generated ('V1', 'C1=C2'), ftypes come from
    # the lexicon's field types ('lc', 'lx', 'Plural'), and tone frames are named
    # in settings. The explicit name stays for greppability.
    FOREIGN_ANNOTATIONS=('azt-lift-conflict',)
    FOREIGN_ANNOTATION_PREFIX='azt-'
    def is_foreign_annotation(self,name=None):
        """True for an annotation name that must never be treated as a check."""
        name=str(name if name is not None else self.check() or '')
        return (name in self.FOREIGN_ANNOTATIONS
                or name.startswith(self.FOREIGN_ANNOTATION_PREFIX))
    # DATA TYPES OF THE SYLLABLE PRIMITIVES (Kent, 2026-10-02: "keep C/V as
    # the two labels"). "Boolean" is the ARITY of a location — two answers and
    # only two — not a Python bool: the stored value stays the label 'C' or
    # 'V', which the profile class is composed from (C + 2 + V) and the verify
    # page names, and which no reader is tempted to test with `if value:`.
    # `syls` is CARDINAL, any true result of len(), so 0 is not a value — the
    # type says so, rather than a rule written elsewhere (Kent: "one benefit
    # of declaring data types better … is that this would flow from the data
    # type, rather than needing to be stipulated elsewhere in the code").
    # Every other location is OPEN: any number of groups, new ones may be
    # founded, two may be joined. This dict is the declaration the engine is
    # meant to read one day instead of testing cvt (the unified sort model);
    # today its readers are the predicates below, move_misfit's flip, and
    # seed_sense_primitives' repair of a stored 0.
    PRIMITIVE_DATA_TYPES={PRIM_INITIAL:('boolean',('C','V')),
                          PRIM_FINAL:  ('boolean',('C','V')),
                          'syls':('cardinal',None)}
    def data_type(self,check=None):
        """'boolean' | 'cardinal' | 'open' for a location code."""
        return self.PRIMITIVE_DATA_TYPES.get(check or self.check(),('open',None))[0]
    def labels(self,check=None):
        """A boolean location's two labels; None for any other type."""
        return self.PRIMITIVE_DATA_TYPES.get(check or self.check(),('open',None))[1]
    def other_label(self,check,value):
        """The other of a boolean location's two labels — the only
        alternative to the value a word holds there. None for a location
        that is not boolean."""
        labels=self.labels(check)
        if not labels:
            return None
        a,b=labels
        return b if value==a else a
    def valid_value(self,check,value):
        """Does `value` belong to the location's data type? boolean: one of
        its labels; cardinal: an integer of at least 1; open: anything
        non-empty."""
        t=self.data_type(check)
        if t=='boolean':
            return value in self.labels(check)
        if t=='cardinal':
            try:
                return int(value)>=1
            except (TypeError,ValueError):
                return False
        return bool(value)
    def coerce_value(self,check,value):
        """The nearest valid value, or None when there is none. A cardinal
        below 1 becomes '1' (every word is at least one syllable); a
        non-label on a boolean has no nearest value."""
        if self.valid_value(check,value):
            return value
        if self.data_type(check)=='cardinal':
            try:
                return str(max(int(value),1))
            except (TypeError,ValueError):
                return None
        return None
    def is_syllable_boolean_check(self,check=None):
        # Reads the declaration above. The two boolean primitives. An earlier
        # comment here said syls "keeps a sort page" with an "Other" button;
        # it does not and never did: no primitive gets a sort page (prep is
        # verify-only pages, maybeverifysyllables → verify_slice), and a
        # miscount is corrected on the verify page through
        # ask_syllable_count's Shorter/Longer. So syls is cardinal in the
        # declaration AND in behaviour (Kent, 2026-10-02).
        return self.data_type(check)=='boolean'
    def is_word_final_check(self,check=None):
        # a check about the END of the word — its verify list reads more
        # naturally sorted from the end of the word (the '_#' primitive).
        return (check or self.check())==PRIM_FINAL
    def syllable_prep_complete(self,ps=None):
        """Task 1 (syllable PREP) is done when EVERY slice of all three primitive
        checks (#C/C#/syls) is verified. PREP is wordlist-wide, so the verify state
        lives under the SYLLABLE_PREP_PS sentinel (not the passed ps, which is
        ignored — kept only for caller compatibility). The per-(group,slice) state
        is synthetic group ids in the sentinel-profile status node (see
        SyllableSliceDict). This one predicate gates the Task-1 board, the Task-2
        board, and SortSyllables.runcheck — single source of truth."""
        status=self.program.status
        for chk in PRIMITIVES:
            try:
                n=status.node(cvt='σ',ps=self.SYLLABLE_PREP_PS,
                              profile=self.SYLLABLE_SLICE_SENTINEL,check=chk)
            except Exception:
                return False
            g=set(n.get('groups',[])); d=set(n.get('done',[]))
            if not g or not (g<=d):
                return False
        # …AND nothing still unsorted in the check (Kent 2026-08-28). The loop
        # above only asks whether the groups that EXIST are verified. A word with
        # no annotation for a check is in no group, so it is in no slice either,
        # and it is invisible to both that test and next_unverified_slice(). Prep
        # therefore read complete while words were still unclassified — the app
        # moved to stage 2, the vowels were never distinguished, and the machine
        # profile stayed all-C. C# is where this shows up first: #C and syls
        # yield a value for any form, so C# is the check most likely to leave
        # words ungrouped.
        #   Uses the LIVE slice dict if there is one (analysis.py sets
        # program.syllable_slices on construction) — building one here would be
        # expensive and re-entrant. With no slice dict we fall through to the old
        # answer rather than block the gate on a missing cache: fail-open keeps
        # this from becoming a way to make the app unusable.
        sl=getattr(self.program,'syllable_slices',None)
        if sl is not None and hasattr(sl,'unsorted'):
            for chk in PRIMITIVES:
                try:
                    stuck=sl.unsorted(chk)
                    n_unsorted=len(stuck)
                    if stuck: # name them: 2 of 1700 is a data question, not a
                              # statistic, and the forms say why presort skipped
                        log.warning("prep unsorted in %s: %s", chk,
                            [ (s.formattedform(sl.analang,sl.ftype) or '?')
                              for s in stuck[:10] ])
                except Exception as e:
                    log.info("prep-complete unsorted probe failed for %s: %s",
                             chk, e)
                    continue
                if n_unsorted:
                    # WARN, DO NOT BLOCK — yet. Blocking here livelocked the app
                    # (Kent 2026-08-28): maybeverifysyllables asks
                    # next_unverified_slice(), which has the SAME blind spot, so
                    # it still reported Task 1 done, closed the run window and
                    # notified — while this gate said "not complete", so the task
                    # restarted prep, and round it went, a blank page each pass.
                    # Presort doesn't rescue them either ('seeded=0
                    # defaulted→#C=C=0'), so there is currently NO path that can
                    # give these words a C#. A gate must not block on a condition
                    # nothing can clear. Restore `return False` only once unsorted
                    # words are actually presented for sorting — that is the real
                    # fix, and this line is the evidence for it.
                    log.warning("syllable prep INCOMPLETE (not blocking): %d "
                                "word(s) unsorted in %s — no path assigns them, "
                                "so stage 2 proceeds. See the prep-gate item.",
                                n_unsorted, chk)
        return True
    # --- profile class → prose (the configurable renderer; tune to user feedback) ---
    def profile_class_begend_name(self,beg,end):
        w={'C':_("consonant"),'V':_("vowel")}
        return _("{beg}-initial, {end}-final").format(
                            beg=w.get(beg,beg),end=w.get(end,end))
    def profile_class_initial_name(self,beg):
        return {'C':_("consonant initial"),'V':_("vowel initial")}.get(beg,beg)
    def profile_class_final_name(self,end):
        return {'C':_("consonant final"),'V':_("vowel final")}.get(end,end)
    def syllable_group_name(self,check,group):
        """Human name for a specific 'S' group within a check — for verify
        title/instructions/button (e.g. 'consonant initial', '2 syllables')."""
        if check==PRIM_INITIAL:
            return self.profile_class_initial_name(group)
        if check==PRIM_FINAL:
            return self.profile_class_final_name(group)
        if check=='syls':
            return self.profile_class_count_name(group)
        return str(group)  # profile check: the profile string itself
    def syllable_check_name(self,check=None):
        """Human name for a prep primitive CHECK itself (not a group within it),
        for the status line — so #C/C#/syls don't all read alike (they share one
        ftype, which is what cvcheckname keyed on)."""
        return {PRIM_INITIAL:_("word-initial sounds"),
                PRIM_FINAL:_("word-final sounds"),
                'syls':_("syllable counts")}.get(check or self.check())
    def profile_class_count_name(self,syls):
        # Two whole msgids, not a fragment + an 's' — assembling a sentence from
        # pieces is what the 2026-07-10 sweep found breaks catalogs.
        try:
            one=int(syls)==1
        except (TypeError,ValueError):
            one=False
        if one:
            return _("1 syllable")
        return _("{n} syllables").format(n=syls)
    def profile_class_prose(self,beg,syls,end):
        return _("{begend} ({count})").format(
                            begend=self.profile_class_begend_name(beg,end),
                            count=self.profile_class_count_name(syls))
    def check(self,check=None,unset=False):
        """This needs to change/clear subchecks"""
        if unset or check:
            log.info(_("Setting check {check}").format(check=check))
            self._check=check
        elif not hasattr(self,'_check'):
            log.info(_("Making check attribute ({check})").format(check=check))
            self._check=None
        # log.info(_("Returning check {check}").format(check=self._check))
        return self._check
    def second_form_checks(self):
        """The `pl`/`imp` whole-word checks — ONLY where the field exists.

        A CHECK NAME MUST FOLLOW THE FIELD NAME, and a check for a field
        nobody has named is not a check. These two were listed
        unconditionally and their names formatted with the field, so an
        unset one produced the literal string **"Whole None Word Syllable
        Profile"** — offered as a choice, and describing nothing.

        THE CODE STAYS `pl`/`imp` WHATEVER THE FIELD IS CALLED. Only the
        NAME follows the field, so renaming 'Plural' to 'Pluriel' relabels
        the check and leaves every stored verification code untouched. That
        distinction is the whole reason this is safe to do.

        Never raises: check building runs early and a settings object that
        is not ready yet must cost the two conditional checks, not all of
        them."""
        return [(code, _("Whole {field} Word Syllable Profile"
                         "").format(field=field))
                for code, ps, field in self.second_forms_available()]

    def second_forms_available(self):
        """`(code, ps, fieldname)` for each second form whose field is named.

        THE AVAILABILITY TEST, factored out, because two different lines ask
        it and they must never disagree: the syllable sort's check list
        (`second_form_checks`) and the word-check line on whole-word tasks
        (`word_checks`). One offers a check the other does not and the user
        gets a choice that does nothing.

        Never raises — see `second_form_checks`."""
        rows=[]
        try:
            s=self.program.settings
            for code, ps in (('pl', s.nominalps), ('imp', s.verbalps)):
                if not s.secondformfieldset(ps):
                    continue
                rows.append((code, ps, self.secondfield(ps)))
        except Exception as e:
            log.info("no second forms available this time (%r)", e)
        return rows

    def word_checks(self):
        """The WORD checks: which FORM of the word a task works on.

        A WORD CHECK IS NOT A CVT CHECK, and the app had a line only for the
        second (Kent, 2026-09-29: "these are **word** checks, not cvt
        checks"). A cvt check picks segments WITHIN a form — `V1`, `C2`,
        `V1xV2`, the tone frame. A word check picks the form: the citation
        form, the root, or a second form. They are independent: you sort the
        first vowel OF the citation form.

        Returned as `(code, name)`, the codes being the ftype codes, so
        picking a word check is picking an ftype. `lc` and `lx` are always
        available; `pl` and `imp` only where their field is named, because a
        check for a field nobody has named is not a check.

        NAMED FOR A FORM, not for a syllable profile. `second_form_checks`
        names the same codes "Whole {field} Word Syllable Profile" because
        there they ARE profile checks on the syllable sort. On a collection
        page that sentence describes nothing the page does.

        `pl` AND `imp` DEPEND ON A TABLE THAT WAS NEVER POPULATED, and were
        withheld here for a few hours on 2026-09-29 because of it. A sense's
        `ftypes` was `{'lx': entry.lx, 'lc': entry.lc}` plus `'ph'` and
        nothing else, so `textvaluebyftypelang('pl', …)` always returned
        None — which is what `getlisttodo` reads to decide a word is done
        and what `getword` puts in the entry box. A plural page showed every
        word as uncollected forever. Writing worked, so the damage was a
        page that silently re-collected.
          `Sense.set_ftype` and `Settings.register_second_forms` fix that,
        so the offer stands on `second_forms_available` again: the field
        being named is once more the only condition.

        ADJECTIVAL, so each line can supply its own noun (2026-09-30). Two
        lines show these now and they need different grammar — "Collecting
        Citation forms" on a collection page, "Looking at Citation C1C
        words" on a sort page — so the name is the modifier and the noun
        belongs to the sentence. It used to be "citation forms", which
        reads only in the first."""
        rows=[('lc', _("Citation")),
              ('lx', _("Root"))]
        rows+= [(code, _("‘{field}’ ({ps})").format(field=field, ps=ps))
                for code, ps, field in self.second_forms_available()]
        return rows

    def is_word_check(self, check=None):
        """Is this a WORD check (which form) rather than a cvt check?

        The cvt-`S` check list holds word checks and nothing else — the
        three prep primitives (`#C`/`C#`/`syls`) belong to the Task-1 driver
        and have never been in it — so this is how the `S` paths tell a
        user's form choice from a primitive still in play during prep."""
        code=check if check is not None else self.check()
        return code in [c for c, name in self.word_checks()]

    def resolve_word_check(self, code=None):
        """An AVAILABLE word check, whatever was asked for.

        THIS GUARDS THE FTYPE, NOT THE CHECK LIST. A check that is not real
        is never built — plan 5's rule, and `word_checks` above honours it:
        `pl` and `imp` appear only while their field is named. But the ftype
        is a different thing from a check, and it is written by callers that
        never consult the list — `sort_on_group_by_item` takes it from a
        stored verification code. So the ftype in hand can name a form the
        user has no field for, and Kent, 2026-09-29: **"we cannot collect
        without a field name."**

        An unresolvable code therefore becomes `lc`, which always exists, and
        the fallback is logged. Naming and setting both come through here, so
        a page can never say it is working on a form it cannot reach.

        Belt and braces, deliberately: the setter resolves, the field setters
        refuse to unset a field, and the four classes that hard-coded an
        ftype are gone (plan 2, 2026-09-29). Kept because the LABEL reads
        `ftype()` directly, and a wrong word there is silent."""
        if code is None:
            code=self.ftype()
        available=[c for c, name in self.word_checks()]
        if code in available:
            return code
        log.info("word check %r is not available (%s): there is no field for "
                 "it, so falling back to citation forms", code, available)
        return 'lc'

    def word_check_name(self, code=None):
        """The name of one word check; the current ftype's, by default.

        Resolves first, so an unavailable code is named for what the page
        will actually do rather than echoed back as a bare code."""
        code=self.resolve_word_check(code)
        for c, name in self.word_checks():
            if c == code:
                return name
        # Only reachable if `lc` itself went missing, which `word_checks`
        # does not allow. Say something rather than raise inside a label.
        log.error("no word check named %r", code)
        return code

    def frame_form(self,ps,frame):
        """The form a tone frame is built on: its definition's `field`. A
        frame is bound to that one form for good (Kent, 2026-10-12), so it is
        read, sorted, sliced and verified under it. A definition with no
        `field` is a citation-form frame, as `formattedform` already assumes.
        None for a frame this ps does not have."""
        try:
            d=self.program.toneframes[ps][frame]
        except (AttributeError,KeyError,TypeError):
            return None
        return self.form_code((d or {}).get('field'))
    def form_code(self,field):
        """A frame's `field`, as stored; no field is a citation frame.

        DELIBERATELY NOT MAPPED to 'pl'/'imp'. A first version turned the
        field name ('Plural') into the code of whatever field is the plural
        NOW; a language can have two plural fields, and a frame built on one
        must never pick up the other (Kent, 2026-10-13). Lookups resolve the
        exact field by name (`Sense.nodebyftype`)."""
        return field or 'lc'
    def build_checknames(self):
        self._checknames={
            'σ':{ 1:[
                (PRIM_INITIAL,_("Consonant Intial")),
                (PRIM_FINAL,_("Consonant Final")),
                ('syls',_("Syllable Count")),
                ('lc', _("Whole Citation Word Syllable Profile")),
                ('lx', _("Whole Root Syllable Profile")),
                ]+self.second_form_checks()},
            'T':{
                1:[('T', _("Tone Melody"))]},
            'V':{
                1:[('V1', _("First Vowel"))],
                2:[
                    ('V1=V2', _("First Two Same Vowels")),
                    ('V1xV2', _("Correspondence of First Two Vowels")),
                    ('V2', _("Second Vowel"))
                    ],
                3:[
                    ('V1=V2=V3', _("First Three Same Vowels")),
                    ('V3', _("Third Vowel")),
                    ('V2=V3', _("Second and Third Same Vowels")),
                    ('V2xV3', _("Correspondence of Second and Third Vowels"))
                    ],
                4:[
                    ('V1=V2=V3=V4', _("First Four Same Vowels")),
                    ('V3=V4', _("Third and Fourth Same Vowels")),
                    ('V3xV4', _("Correspondence of Third and Fourth Vowels")),
                    ('V4', _("Fourth Vowel"))
                    ],
                5:[
                    ('V1=V2=V3=V4=V5', _("First Five Same Vowels")),
                    ('V5', _("Fifth Vowel"))
                    ],
                6:[
                    ('V1=V2=V3=V4=V5=V6', _("First Six Same Vowels")),
                    ('V6', _("Sixth Vowel"))
                    ]
                },
            'C':{
                1:[('C1', _("First/only Consonant"))],
                2:[
                    ('C2', _("Second Consonant")),
                    ('C1=C2',_("First Two Same Consonants")),
                    ('C1xC2', _("Correspondence of First Two Consonants"))
                    ],
                3:[
                    ('C2=C3',_("Second and Third Same Consonants")),
                    ('C2xC3', _("Correspondence of Second and Third Consonants")),
                    ('C3', _("Third Consonant")),
                    ('C1=C2=C3',_("First Three Same Consonants"))
                    ],
                4:[
                    ('C4', _("Fourth Consonant")),
                    ('C1=C2=C3=C4',_("First Four Same Consonants"))
                    ],
                5:[
                    ('C5', _("Fifth Consonant")),
                    ('C1=C2=C3=C4=C5',_("First Five Same Consonants"))
                    ],
                6:[
                    ('C6', _("Sixth Consonant")),
                    ('C1=C2=C3=C4=C5=C6',_("First Six Same Consonants"))
                    ]
                },
            'CV':{
                1:[
                    # ('#CV1', _("Word-initial CV")),
                    ('CxV1', _("Correspondence of first CV")),
                    # ('CV1', _("First/only CV)")
                    ],
                2:[
                    # ('CV2', _("Second CV")),
                    ('CxV2', _("Correspondence of second CV")),
                    ('CV1=CV2',_("Same First/only Two CVs")),
                    # ('CV2#', _("Word-final CV"))
                    ],
                3:[
                    ('CxV3', _("Correspondence of third CV")),
                    ('CV1=CV2=CV3',_("Same First/only Three CVs")),
                    ('CV3', _("Third CV"))
                    ],
                4:[
                    ('CV1=CV2=CV3=CV4',_("Same First/only Four CVs")),
                    ('CV4', _("Fourth CV"))
                    ],
                5:[
                    ('CV1=CV2=CV3=CV4=CV5',_("Same First/only Five CVs")),
                    ('CV5', _("Fifth CV"))
                    ],
                6:[
                    ('CV1=CV2=CV3=CV4=CV5=CV6',_("Same First/only Six CVs")),
                    ('CV6', _("Sixth CV"))
                    ]
                },
            'VC':{
                1:[
                    ('VxC1', _("Correspondence of first VC")),
                    ],
                2:[
                    ('VxC2', _("Correspondence of second VC")),
                    # ('VC1=VC2',_("Same First/only Two VCs")),
                    ],
                3:[
                    ('VxC3', _("Correspondence of third VC")),
                    # ('VC1=VC2=VC3',_("Same First/only Three VCs")),
                    # ('VC3', _("Third VC"))
                    ],
                4:[
                    ('CV1=CV2=CV3=CV4',_("Same First/only Four CVs")),
                    ('CV4', _("Fourth CV"))
                    ],
                5:[
                    ('CV1=CV2=CV3=CV4=CV5',_("Same First/only Five CVs")),
                    ('CV5', _("Fifth CV"))
                    ],
                6:[
                    ('CV1=CV2=CV3=CV4=CV5=CV6',_("Same First/only Six CVs")),
                    ('CV6', _("Sixth CV"))
                    ]
                },
        }
    def assure_checknames(self):
        if not hasattr(self,'_checknames'):
            self.build_checknames()

    def rebuild_checknames(self):
        """Rebuild the check names and everything derived from them.

        BUILT ONCE AT STARTUP WAS THE BUG. `assure_checknames` builds on
        first use and never again, so naming a second-form field after that
        — which is most of the time, since the field is asked for when the
        work needs it — left the checks describing the world as it was at
        boot. The `pl`/`imp` checks did not appear, and a RENAMED field left
        its check advertising the old name.
        Three things go stale together, so they are refreshed together:
        `_checknames` itself, `_checkcodes_by_cvt` (which decides what counts
        as a valid check for a cvt) and `_cvchecknames` (the code→name
        lookup the labels read). Plan 5 of
        the second-form flags audit."""
        self.build_checknames()
        try:
            self.checkcodes_by_cvt()
            self.cvchecknamesdict()
        except Exception as e:
            log.info("check names rebuilt, derived tables not (%r)", e)
    def checkcodes_by_cvt(self):
        self.assure_checknames()
        self._checkcodes_by_cvt={cvt:{code_tuple[0]
                    for nsyl,code_list in syl_dict.items()
                    for code_tuple in code_list
                    }
                for cvt,syl_dict in self._checknames.items()
                }
        log.debug(_("self._checkcodes_by_cvt={codes}").format(codes=self._checkcodes_by_cvt))
    def cvt_of_check(self,check):
        for cvt,codes in self._checkcodes_by_cvt.items():
            # log.info(f"{cvt=},{codes=}")
            if check in codes:
                return cvt
        # Cn / Vn beyond the generated list (it stops at 6: renewchecks). Pooled
        # sorting writes them — a C# pool's member CCVCCCVCC sorts its C7 — and the
        # status rebuild refused them ("Not a check … 'C7'"), so those members got
        # groups but never their LIFT 'done', and every pool group with a word in
        # one read unverified after each rebuild (Kent 2026-12-01: d, n, t back
        # after every join).
        if (isinstance(check,str) and len(check)>1 and check[0] in 'CV'
                and check[1:].isdigit()):
            return check[0]
        # An EDGE LOCATION, the check of a word with no profile yet in a pool (its
        # class's member: '#C' …; Kent 2026-12-04). Its segment says the tier.
        edge={'#C':'C','C#':'C','C1#V':'C','#V':'V','V#':'V','V1#C':'V'}
        if check in edge:
            return edge[check]
    def cvcheckname(self,code=None):
        if self.cvt() == 'T':
            code='T'
        elif self.cvt() == 'σ':
            # The three prep primitives (#C/C#/syls) share one ftype ('lc'), so
            # keying the name by ftype made them all read identically. Name them
            # by the actual primitive instead; fall back to ftype for Task-2
            # (profile) sorting.
            #   NAME THE CODE ASKED ABOUT, and only fall back to the current
            # form when none was given. `code=self.ftype()` used to run
            # unconditionally, which was invisible while the 'S' check list
            # held exactly one entry and wrong the moment plan 6 made it a
            # chooser: `ui_shell.py:3222` builds the options as
            # `[(c, cvcheckname(c)) for c in checks]`, so every option came
            # back named for the CURRENT form. Two options, one name — Kent,
            # 2026-09-29: "I see whole citation twice?"
            #   The primitive test and its namer take the code for the same
            # reason; both fall back to `check()` when it is None.
            if self.is_syllable_primitive_check(code):
                return self.syllable_check_name(code)
            if code is None:
                code=self.ftype()
        if not code:
            code=self.check()
        try:
            return _(self._cvchecknames[code])
        except KeyError:
            return None
    def cvchecknamesdict(self):
        """I reconstruct this here so I can look up names intuitively, having
        built the named checks by type and number of syllables."""
        self.assure_checknames()
        self._cvchecknames={}
        for t in self._checknames:
            for s in self._checknames[t]:
                for tup in self._checknames[t][s]:
                    self._cvchecknames[tup[0]]=tup[1]
        return self._cvchecknames
    def analang(self,analang=None):
        if analang:
            log.info(_("Setting analysis language as {analang} ({self})").format(analang=analang, self=self))
            self._analang=analang
        # log.info(_("Returning analysis language as {analang} ({self})").format(analang=self._analang, self=self))
        return self._analang
    def audiolang(self,audiolang=None):
        if audiolang:
            self._audiolang=audiolang
        if hasattr(self,'_audiolang'):
            return self._audiolang
    def ftype(self,ftype=None):
        if ftype:
            self._ftype=ftype
        elif not hasattr(self,'_ftype'):
            self._ftype='lc'
        return self._ftype
    def secondfield(self,ps):
        fields=self.program.settings.secondformfield
        if fields and ps in fields:
            return fields[ps]
    def nominalps_secondfield(self):
        return self.secondfield(self.program.settings.nominalps)
    def verbalps_secondfield(self):
        return self.secondfield(self.program.settings.verbalps)
    def __init__(self, program):
        self.program=program
        self.program.params=self
        """replaces setnamesall"""
        """replaces self.checknamesall"""
        super(CheckParameters, self).__init__()
        self._analang=self.program.db.analang
        self._audiolang=self.program.db.audiolang
        # N_(): marked for extraction; `cvtdict()` translates at each call.
        self._cvts={
                'V':{'sg':N_('Vowel'),'pl':N_('Vowels')},
                'C':{'sg':N_('Consonant'),'pl':N_('Consonants')},
                'CV':{'sg':N_('Consonant-Vowel combination'),
                        'pl':N_('Consonant-Vowel combinations')},
                'VC':{'sg':N_('Vowel-Consonant combination'),
                        'pl':N_('Vowel-Consonant combinations')},
                'T':{'sg':N_('Tone'),'pl':N_('Tones')},
                'σ':{'sg':N_('Syllable Profile'),'pl':N_('Syllable Profiles')},
                }
        self.cvchecknamesdict()
        self.checkcodes_by_cvt()

