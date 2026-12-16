# coding=UTF-8
import sys
import collections
import re
import datetime
# import tkinter as tk
from backend.core.analysis import Analysis
from backend import parser
from utilities.utilities import *
from utilities import file, logsetup, htmlfns
from io_put import lift
# from tasks.tasks import TranscribeC, TranscribeV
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

log=logsetup.getlog(__name__)

from utilities.error_handler import notify_error as ErrorNotice
from utilities.error_handler import notify_user as NotifyUser

from utilities.i18n import _, N_
from utilities import rx
from io_put.cawl import loadCAWL
import threading


class Senses(object):
    """This was started because some tasks primarily handle senses 
    (with their various forms), whereas others handle examples.
    This refactoring was interrupted, though, so should likely
    be reconsidered. (see Tone class below)"""
    def _window_is_there(self):
        """Is the window this work builds into still there? Never raises.

        THE BACKEND-FRONTEND BOUNDARY TEST. Kent's rule, 2026-09-14: "if
        there is backend logic that relies on the frontend, it should test
        that it is there before continuing. I used to have lots of code that
        would diesel on long after tkinter had shut down, until I started
        asking about that."

        Asks about the WINDOW, and that choice is the whole content of this
        method. Three candidates were tried; the other two are wrong:

          * **`ui.frame`** is absent during construction as well as after
            teardown — the same observation, and only one of the two is a
            reason to stop.
          * **`exitFlag`** would work — it IS per-window, though it takes
            three classes to see that: `Childof.__init__` copies the
            parent's via `inherit()` (`:916`), then `Exitable.__init__`
            replaces it with a fresh one (`:1529`). Not used here because it
            only reports a quit that went through `on_quit`, where
            `winfo_exists` also covers a window destroyed any other way.
            See the exit-flag-names-its-scope item.
          * **the window** is created by `Task.__init__` before any of the
            slow work, and `on_quit` ends in `self.destroy()`
            (`ui_tkinter.py:1527`). So `winfo_exists()` is false exactly
            when the work has nowhere to go, and never merely early.
            Webview answers it from `_exists`.

        AND THE WINDOW IS NO LONGER ENOUGH (2026-09-16). That third bullet
        is a tkinter fact: webview HIDES windows rather than destroying them
        (`_close_native_window` — freeing a pywebview window at the wrong
        moment crashes Qt, and this app reuses windows anyway), so a closed
        task's window is alive and answers "carry on". Worse, page events
        each arrive on their own thread there, so a click no longer
        interrupts the loop that is asking — two task flows run side by
        side. Kent, watching the parser still working after starting an
        unrelated task: "that wait shouldn't appear at all."
          So this now asks the TASK as well, via `TaskBase.still_wanted()`,
        and the task's answer is authoritative because a closed task KNOWS
        it is closed instead of having it deduced. The window test is kept
        rather than replaced: it still catches a window destroyed by
        something that never routed through `on_quit`.
          See the concurrent-webview-flows item.

        Absent or unaskable counts as THERE, on both tests. A page that
        never appears is a worse failure than one that raises, so this may
        only stop work on positive evidence.
        """
        # ON THE TYPE, NOT THE INSTANCE. `getattr(self, 'still_wanted',
        # None)` resolves through `__getattr__` — the task/window bridge —
        # and a default only swallows AttributeError, so a bridge raising
        # anything else propagates straight out of this "never raises"
        # method. Both of this item's own tests say so and both caught it:
        # `test_a_hostile_bridge_counts_as_there` (the bridge raises
        # RuntimeError while a window is dying) and
        # `test_getwords_bails_before_touching_anything` (nothing may be
        # resolved through the bridge on the way out). A type lookup finds
        # the method `TaskBase` defines without consulting the instance at
        # all, and answers None for a mixin used without a task.
        wanted = getattr(type(self), 'still_wanted', None)
        if callable(wanted):
            try:
                if not wanted(self):
                    return False
            except Exception:
                pass        # unaskable counts as there; fall through
        try:
            ui = getattr(self, 'ui', None)
        except Exception:
            return True
        exists = getattr(ui, 'winfo_exists', None)
        if not callable(exists):
            return True
        try:
            return bool(exists())
        except Exception:
            return False    # Tk refusing to answer IS the dead-window answer
    def groups(self,**kwargs): #toverify=True
        return self.program.status.groups(**kwargs)
    def groups_visible(self,g=None,**kwargs):
        """Groups the user may see listed — NA never appears. See
        StatusDict.groups_visible; don't write back what you read from it."""
        return self.program.status.groups_visible(g,**kwargs)
    def group(self,value=None,**kwargs):#get/set
        return self.program.status.group(value,**kwargs)
    def notdonewarning(self):
        buttontxt=_("Sort!")
        if self.program.params.cvt()=='σ':
            # No ps: syllable sorting carries none (Kent 2026-11-13).
            text=_("Hey, you’re not done with {profile} words by {check}!"
                "\nCome back when you have time; restart where you left "
                "off by pressing ‘{button}’").format(profile=self.profile,
                                    check=self.check,button=buttontxt)
        elif getattr(self,'pooled_location',lambda:None)():
            # pooled: a location across profiles; the page profile isn't the work
            text=_("Hey, you’re not done sorting by {check}!"
                "\nCome back when you have time; restart where you left "
                "off by pressing ‘{button}’").format(check=self.check_label()[1],
                                                button=buttontxt)
        else:
            text=_("Hey, you’re not done with {ps} {profile} words by {check}!"
                "\nCome back when you have time; restart where you left "
                "off by pressing ‘{button}’").format(ps=self.ps,profile=self.profile,check=self.check,
                                                button=buttontxt)
        # self.ui.withdraw()
        # Make sure no verify/sort build is still streaming via drive_work — a
        # long tail would starve this modal's event loop, leaving it black and
        # unresponsive (input frozen) until the build drained.
        rw=getattr(self.ui,'runwindow',None)
        # The run window is frequently ALREADY DESTROYED here — "not done" means
        # the user closed it — so every Tk call on it must be guarded, or it
        # raises "bad window path name", which propagates out of the after()
        # callback and out of mainloop, freezing the app.
        def _safe(fn,default='?'):
            try:
                return fn()
            except Exception:
                return default
        rw_exists=bool(rw) and _safe(lambda: bool(rw.winfo_exists()), False)
        if rw_exists:
            _safe(rw.cancel_drive_work)
        log.info("notdonewarning: rw_exists=%s iswaiting=%s viewable=%s",
                 rw_exists,
                 _safe(lambda: rw.iswaiting()) if rw else None,
                 _safe(lambda: rw.winfo_viewable()) if rw else None)
        if not self.program.Demo: #Should anyone see this?
            # NotifyUser (Kent 2026-07-29). This was a BLOCKING modal on a window
            # that is frequently already destroyed — which is why the guards
            # above exist at all: cancel_drive_work so a streaming build
            # wouldn't starve its event loop and leave it black, and _safe()
            # around every Tk call on the dead run window. A message that only
            # says "you didn't finish" never needed to seize the UI to say it.
            NotifyUser(text=text,title=_("Not Done!"))
        # self.ui.deiconify()
    def checktosort(self):
        return self.program.status.checktosort() #bool tosort on cur check
    def itemstosort(self):
        return self.program.status.sensestosort()
    def itemssorted(self):
        return self.program.status.sensessorted()
    def tosort(self):
        return self.program.status.tosort() #returns bool
    def updatesortingstatus(self,**kwargs):
        return self.program.settings.updatesortingstatus(**kwargs)
    def verificationcode(self,**kwargs):
        check=kwargs.get('check',self.program.params.check())
        group=kwargs.get('group',self.program.status.group())
        # log.info("about to return {}={}".format(check,group))
        return check+'='+group
    @property
    def lex_ui(self):
        return self.program.lex_ui
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
class Segments(Senses):
    """docstring for Segments."""
    # `show_second_fields=True` STOOD HERE and is gone (2026-09-29, plan 1 of
    # the second-form flags audit). On `Segments` it meant EVERY
    # segmental task drew the second-form field line — SortV, SortC, SortCV,
    # TranscribeCV/V/C, RecordCitation and the whole Report family — none of
    # which ever reads the setting. The audit's matrix found the line was
    # drawn on eleven task families and needed by two.
    #   It is now `whole_word_checks`, on `WordCollection` and `Syllables`.
    # Parse gets the line from `uses_second_forms` instead, which is the
    # honest reason in its case: it does not merely offer the field, it
    # fails without one.
    def second_forms_ready(self,then=None):
        """Are the second-form fields set? If not, open the first one.

        ON `Segments` BECAUSE BOTH SIDES NEED IT: `Parse` and `WordCollection`
        each extend this, and `ParseWords(Parse,Task)` has no word page at all
        — its point of use is the "Parse!" button, not a Next button — so a
        home on either subclass would miss one of them.

        THREE ASKS, NONE OF THEM A WALL (Kent, 2026-09-28). The written design
        was a gate: no first word until both fields were set. He replaced it
        with escalation, which is better, because it dissolves the abandonment
        problem the gate design spent most of its length on — what to do when
        the user walks away and the page is left with an empty work area and
        nothing explaining it. Kent: *"If a user wants to see the whole page
        first, or not fill out that field yet, fine."*

          1. **page load** — open the field. Click away and you still get a
             word; the page is never held hostage.
          2. **clicking into the word field** — open it again, cancellable.
             You can still type the word.
          3. **Next** — open it again, and this time do not move on.

        Kent: *"they can see the whole page, but the last button doesn't allow
        the user to move on."* So what is withheld is the ADVANCE, not the
        page and not the typing. The parse rides on Next (`nextword` →
        `storethisword` → parse), so gating Next gates the parse — which is
        the thing that actually needs the fields.

        Gating at Next also avoids what killed the point-of-need gate:
        `parse_foreground` withdraws the window on its first line and then
        runs modal prompts, and a field can only be opened on a mapped pane.
        Next is before all of that.

        Returns True when the caller may proceed. A task without
        `uses_second_forms` always may, so the flag is the gate and no
        `isinstance` is needed."""
        if not getattr(self,'uses_second_forms',False):
            return True
        return self.ui.assure_second_forms(then=then)
    def second_forms_set(self):
        """The same question WITHOUT opening anything.

        `second_forms_ready` has a side effect — it opens the editor — which
        makes it useless for asking "should I say something?" Ask 2 needs the
        answer and must NOT open: see `_ask_second_forms`."""
        if not getattr(self,'uses_second_forms',False):
            return True
        return not self.program.settings.missing_second_form_pss()
    def buildregex(self,**kwargs):
        """include profile (of those available for ps and check),
        and subcheck (e.g., a: CaC\2)."""
        """Provides self.regex"""
        profile=kwargs.get('profile',self.program.slices.profile())
        if profile is None:
            log.info(_("You haven’t picked a syllable profile yet."))
            return
        self.regex=self.rxdict.makeprofileforcheck(
                        profile=profile,
                        check=kwargs.get('check',self.program.params.check()),
                        group=kwargs.get('group',self.program.status.group()),
                        groupcomparison=getattr(self,'groupcomparison',False)
                                                    )
    def buildregexnocheck(self,**kwargs):
        """This is the same as above, but should get all senses of a profile, regardless of check and value"""
        profile=kwargs.get('profile',self.program.slices.profile())
        self.regex=self.rxdict.fromCV(profile,
                            word=True, compile=True, caseinsensitive=True)
    def ifregexadd(self,regex,form,id):
        # This fn is just to make this threadable
        if regex.search(form):
            self.output+=id
    def formspsprofile(self,**kwargs):
        """I think I want to move away from this"""
        log.info(_("Asked for forms to search for a data slice (only do once!)"))
        ps=kwargs.get('ps',self.program.slices.ps())
        d=self.program.profiles.formstosearch[ps] #{form:sense}
        # log.info("Looking at {} entries".format(len(d)))
        return {k:d[k] for k in d
                        if set(d[k]) & set(self.program.slices.senses(**kwargs))}
    def sensesbyforminregex(self,regex,**kwargs):
        """This function takes in a compiled regex,
        and outputs a list of senses."""
        ps=kwargs.get('ps',self.program.slices.ps())
        # log.info("Kwargs keys: {} (formstosearch n={})".format(kwargs.keys(),
        #                                 len(kwargs['formstosearch'])))
        # log.info("Reduced to {} entries".format(len(dicttosearch)))
        # log.info("Looking for senses by regex {}".format(regex))
        self.output=[s for s in self.program.slices.senses(**kwargs)
                                                    # self.program.db.senses
                        if s.ftypes[self.program.params.ftype()].textvaluebylang(self.analang)
                        if regex.search(
                        s.ftypes[self.program.params.ftype()].textvaluebylang(self.analang)
                                        )
                    ]
        # log.info("Found senses: {}".format(self.output))
        return self.output
    def presortgroups(self,**kwargs):
        if self.program.status.presorted(**kwargs):
            log.info(_("Presorting for this check/slice already done! ({args})"
                        "").format(args=kwargs))
            return
        log.info(_("Presorting"))
        cvt=kwargs.get('cvt',self.program.params.cvt())
        ps=kwargs.get('ps',self.program.slices.ps())
        profile=kwargs.get('profile',self.program.slices.profile())
        groups=self.program.status.groups(wsorted=True,**kwargs)
        groups=self.program.status.groups(cvt=cvt)
        # Pooled, the location's name, not the page profile's check (Kent 2026-12-01:
        # the wait before a final-consonant page said 'C1').
        _label=getattr(self,'check_label',None)
        try:
            _code=_label(self.program.params.check())[1] if _label else None
        except Exception:
            _code=None
        msg=_("Presorting ({check}={groups})").format(
                check=_code or self.program.params.check(),groups=groups)
        log.info(msg)
        w=self.ui.getrunwindow(msg=msg)
        self.program.status.renewsensestosort([],[]) #will repopulate
        check=self.program.params.check()
        # Presort is a best-effort GUESS, and we constrain on cvprofile
        # MEMBERSHIP (data), never re-derive shape by regex (analysis —
        # cvprofile is authoritative). For a single positional check (C1, C2,
        # V1, …: no '='/'x') we guess each member's group from THAT position
        # alone via the positional matcher (rxdict.rx[check] — start-anchored,
        # captures the first consonant and ignores the rest of the form): a
        # 'p'-initial word joins the other 'p' words even if the rest of the
        # form doesn't parse as the profile (e.g. an apparently-CV word the
        # user has recorded as CVC). Wrong guesses are corrected by the user at
        # verify. '=' checks keep the whole-form match (equality needs both
        # positions) but also draw their universe from membership so the
        # not-equal remainder reaches NA. Any other check falls back to the
        # form-seed.
        posrx=None
        posgroups={} #position value (C1 guess) -> senses; only for positional checks
        # POOLED (stage 3b): the universe is every member slice, each word's
        # guess taken at ITS OWN check's position (C3 of CVCVC on a C# page).
        members=(self.pool_members(check,profile)
                    if hasattr(self,'pool_members') else [])
        if members:
            posrx=True #positional path below, with posgroups filled here
            unsortedids=set()
            for m_ps,m_profile,m_check in members:
                # never re-presort a member already presorted: its words may
                # since have been sorted by hand
                if self.program.status.node(cvt=cvt,ps=m_ps,profile=m_profile,
                                    check=m_check,_member=True).get('presorted'):
                    continue
                rx=self.rxdict.rx.get(m_check)
                if rx is None:
                    # a class member's check is its place ('#C': words with no
                    # profile yet): the first C or V is still C1/V1; a final one
                    # has no positional pattern, so its words just go unsorted
                    rx=self.rxdict.rx.get({'#C':'C1','C1#V':'C1','#V':'V1',
                                           'V1#C':'V1'}.get(m_check,''))
                # ...nor a WORD with a group already: a re-run (its member's
                # 'presorted' lost) put hand-sorted malaria and tarantula back in
                # 'a', unverifying 'a' pool-wide (Kent 2026-11-30)
                senses={s for s in self.program.slices.senses(ps=m_ps,profile=m_profile)
                        if self.getitemgroup(s,m_check) in ('','None',None)}
                unsortedids|=senses
                if rx is None:
                    continue
                for sense in senses:
                    form=sense.ftypes[self.program.params.ftype()].textvaluebylang(self.analang)
                    m=rx.search(form) if form else None
                    if m and m.groups():
                        posgroups.setdefault(m.groups()[-1],set()).add(sense)
        else:
            if '=' not in (check or '') and 'x' not in (check or ''):
                posrx=self.rxdict.rx.get(check)
            if posrx is not None or '=' in (check or ''):
                unsortedids=set(self.program.slices.senses(ps=ps,profile=profile))
            else:
                self.buildregexnocheck()
                unsortedids=set(self.sensesbyforminregex(self.regex,ps=ps))
        if posrx is not None and not members:
            for sense in unsortedids:
                form=sense.ftypes[self.program.params.ftype()].textvaluebylang(self.analang)
                m=posrx.search(form) if form else None
                if m and m.groups():
                    posgroups.setdefault(m.groups()[-1],set()).add(sense)
        filteredgroups=[i for i in groups if not i.isdigit()]
        ngroups=len(filteredgroups)
        for gi, group in enumerate(filteredgroups):
            if posrx is not None:
                s=set(posgroups.get(group,()))
            else:
                self.buildregex(group=group,cvt=cvt,profile=profile)
                s=set(self.sensesbyforminregex(self.regex,ps=ps))
            if s:
                yield from self.presort(list(s),group,
                    startat=gi*80//max(ngroups,1),
                    endat=(gi+1)*80//max(ngroups,1))
                unsortedids-=s
            yield gi * 80 // max(ngroups,1)
        log.info(_("unsortedids ({count}): {ids}").format(
                                        count=len(unsortedids),
                                        ids=unsortedids
                                        ))
        if '=' in (check or '') and unsortedids:
            # ONLY equality checks auto-populate NA. For an '=' check the
            # not-equal remainder (e.g. C1≠C2) IS the check's result set, so it
            # goes to NA and the user verifies it out by hand — it rides the
            # normal verify loop (layer-3: NA is kept in the group list for '='
            # checks) and is deliberately NOT marked done here.
            #
            # For every OTHER check, words the presort couldn't place are left
            # UNSORTED (to-sort) and simply get presented to sort — NA is NOT a
            # catch-all. NA means the USER skipped the word (taboo, unknown, …)
            # and is terminal; only a user gesture during sorting puts a word
            # there, and it stays out of the verify loop because
            # categorizebygrouping excludes NA from the group list for non-'='
            # checks.
            yield from self.presort(unsortedids,group='NA',startat=80,endat=95)
            self.program.status.group('NA')
        self.program.status.presorted(True)
        self.program.status.store() #after all the above
        self.maybewrite()
        yield 100
    def presort(self,senses,group,startat=0,endat=100):
        """Generator: marks senses into group, yields progress from startat to endat."""
        n=len(senses)
        for i, sense in enumerate(senses):
            self.marksortgroup(sense, group)
            yield startat + (endat-startat) * i // max(n,1)
        self.updatestatus(group=group) # marks the group unverified.
    def check_with_conflicting_value(self,annodict,check):
        """This tests for data where two checks should have the same value
        (e.g., V1 or V2 and V1=V2), but don't.
        Any piece overlapping is a problem, e.g., C1=C2 must agree with C2=C3.
        """
        not_conflicting=[None, 'NA'] #these values don't conflict; move on
        if annodict[check] in not_conflicting:
            return
        checkbits=check.split('=')
        for key in [i for i in annodict.keys() if i != check]:
            if annodict[key] in not_conflicting:
                continue
            keybits=key.split('=')
            """At least one must have 2+ elements, and they must share 1+
            element, but not their value."""
            if (len(keybits+checkbits) > 2 and set(keybits)&set(checkbits) and
                                    annodict[check] != annodict[key]):
                return True
    def build_form_from_verified(self,sense,ftype=None):
        """Build a word's surface form FROM SCRATCH from its confirmed cvprofile +
        the VERIFIED segment values — the authoritative rebuild (contrast the
        conform/patch path, which only mends an existing, maybe-corrupt form).

        ONLY valid once EVERY profile slot is verified: gated by
        `sense.cvverificationdone(ftype)` (the same all-verified predicate data
        export uses). Walks the confirmed profile; for each class occurrence (C1,
        V1, C2, …) takes the verified value from `getcvverificationkeys`' actualkeys
        and concatenates. Returns the built form, or None if not fully verified /
        any slot value missing (e.g. a boundary '='-profile the gate rejects) /
        any slot verified into a still-unnamed (digit-placeholder or NA) group.
        Because it's assembled from verified segments, it can't corrupt — and it
        doesn't depend on profileofform reading the result correctly."""
        ftype=ftype or self.program.params.ftype()
        if not sense.cvverificationdone(ftype):
            return None
        profile=sense.cvprofilevalue(ftype)
        counts,actualkeys=sense.getcvverificationkeys(ftype)
        if not (profile and actualkeys):
            return None
        seen={}; out=[]
        for cls in profile:
            seen[cls]=seen.get(cls,0)+1
            val=actualkeys.get('{}{}'.format(cls,seen[cls]))
            if val is None: # gate should preclude this; be safe
                return None
            if val=='NA' or val.isdigit():
                # Verified into a group whose NAME is still a digit placeholder
                # (e.g. V1='1'): the verification stands, but an unnamed group
                # must never be written into the form ('bʊsh'→'b1sh'). Defer the
                # build until the group is named — same guard as the patch paths
                # (do_not_do_these) and the conform INSERT.
                log.info("DIAG-formconform BUILD-DEFER %s: %s%s verified into "
                         "unnamed group %r; not building until named",
                         sense.id, cls, seen[cls], val)
                return None
            out.append(val)
        return ''.join(out)
    def updateformtoannotations(self,sense,check=None,write=False):
        """This should take a sense and check, in normal usage.
        set the word form (`params.ftype`) prior to this
        If we want to update forms to *all* annotations, don't give check.
        Iterate across a few or many senses.
        Iterate also across ftypes, to catch them all...
        that would likely need more smarts for affix and root distinction."""
        # (maybe_add_polygraph, removed 2026-12-01: it read a setting into a local
        # and saved nothing. A named letter now reaches the patterns when it is
        # named — ProfileAnalyzer.addtoCVrxs, from GlyphTranscribeHelper.submitform.)
        def do_not_do_these(value,check=None):
            # Only SEGMENTAL checks update the form: those are the ones with a
            # position regex in rxdict.rx (V1, C1, …). The syllable-prep primitives
            # (#C, C#, syls) and the profile check (lc) have no regex — feeding them
            # to rxdict.update raises KeyError (e.g. rx['#C']). Skip any check whose
            # '='-parts aren't all segmental.
            if check is not None and not all(c in self.rxdict.rx
                                             for c in check.split('=')):
                return True
            return value in ['NA',None] or (check and check.isdigit()) or value.isdigit()
        form_ori=formvalue=sense.textvaluebyftypelang(self.program.params.ftype(),self.analang)
        if not formvalue:
            log.info(_("updateformtoannotations didn’t return a form value for "
                    "{id}, {check}, {ftype}, {ana}").format(id=sense.id, check=check, ftype=self.program.params.ftype(), ana=self.analang))
            return
        # log.info("fnode: {}; text: {}".format(fnode,t.text))
        annodict=sense.annotationvaluedictbyftypelang(self.program.params.ftype(),self.analang)
        conflict_text=_("Not updating ‘{form}’ (conflict in {anno}.").format(form=formvalue, anno=annodict)
        error_nb=_("Check the log for any further conflicts")
        error=False
        # AUTHORITATIVE path: if EVERY segment is verified, build the form FROM
        # SCRATCH from the confirmed profile + verified segment values — don't patch
        # the existing (maybe-corrupted) form. Gated by cvverificationdone. Only on a
        # whole-word update (no single check); partially-verified words fall through
        # to the conform/patch stopgap below.
        if not check:
            built=self.build_form_from_verified(sense)
            if built is not None:
                if built!=form_ori:
                    key=max([int(i) for i in annodict.keys() if i.isdigit()]+[-1])+1
                    sense.annotationvaluebyftypelang(self.program.params.ftype(),self.analang,
                                                     str(key),form_ori)
                sense.textvaluebyftypelang(self.program.params.ftype(),self.analang,built)
                self._fc_count('built')
                log.info("DIAG-formconform RESULT %s BUILD %r→%r profile=%s "
                         "(from verified segments)", sense.id, form_ori, built,
                         sense.cvprofilevalue(self.program.params.ftype()))
                if write:
                    self.maybewrite()
                return
        # DIAG-formconform (grep this): the confirmed cvprofile is the TARGET the
        # updated form must still read as. Log the starting picture per word so the
        # whole from>to + profile-conforming story is visible.
        confirmed=sense.cvprofilevalue(self.program.params.ftype())
        ps=sense.psvalue()
        # PRIMITIVES CONSTRAIN the profile (item Model): if the word's verified
        # #C/C#/syls make the confirmed cvprofile inconsistent — e.g. 'tribe' has
        # syls=1 but its cvprofile still reads 2-syl 'CCVCV' — conform to the
        # primitive-CONSTRAINED profile ('CCVC'), not the raw one. constrain_profile
        # never yields a syls-violating shape, so this is the authoritative target.
        target=confirmed
        av=sense.annotationvaluebyftypelang
        # (Kent 2026-12-04: primitives renamed #C→#_, C#→_#)
        beg=av(self.program.params.ftype(),self.analang,lift.Sense.PRIMITIVE_INITIAL)
        end=av(self.program.params.ftype(),self.analang,lift.Sense.PRIMITIVE_FINAL)
        syls=av(self.program.params.ftype(),self.analang,'syls')
        if confirmed and confirmed!='Invalid' and beg and end and syls:
            r=self.program.params.constrain_profile(confirmed,beg,end,syls)
            if r.get('profile') and r['profile']!=confirmed:
                log.info("DIAG-formconform CONSTRAIN %s: cvprofile %s + (#_=%s _#=%s "
                         "syls=%s) → target %s", sense.id, confirmed, beg, end, syls,
                         r['profile'])
                target=r['profile']
        # Segmental verified values (V1=…, C1=…) for the one-line RESULT scan (below):
        # only checks whose '='-parts are all segmental (in rxdict.rx), skipping
        # primitives/lc/slices/old-form annos.
        segstr=', '.join('{}={}'.format(c,v) for c,v in annodict.items()
            if v and all(p in self.rxdict.rx for p in c.split('=')))
        if check: #just update to this annotation
            value=annodict[check]
            if value is None or value.isdigit(): #don't update to unnamed groups
                # log.info(f"Not updating {sense.id} form {formvalue} to "
                #         f"{check}={value}")
                return
            elif self.check_with_conflicting_value(annodict,check):
                # NotifyUser, not ErrorNotice (Kent 2026-07-31): the form is
                # left alone and the work continues, so this must not block —
                # it's worth saying, not worth stopping for.
                if not self.updateconflictwarned:
                    NotifyUser('\n'.join([conflict_text,error_nb]))
                    self.updateconflictwarned=True
                else:
                    log.error(conflict_text)
                return
            elif not do_not_do_these(value,check):
                #value not in [None, 'NA']: #should I act on ''?
                prev=formvalue
                formvalue=self.rxdict.update(formvalue,check,value)
                #This should update formstosearch (prev→new; `f` was undefined):
                if formvalue != prev:
                    self.program.profiles.addtoformstosearch(sense,prev,formvalue)
        else: #update to all annotations
            for check,value in annodict.items():
                if do_not_do_these(value,check):
                    continue #don't make changes for NA checks
                elif self.check_with_conflicting_value(annodict,check):
                    # NotifyUser, not ErrorNotice — see the single-check branch
                    # above. The form is left unchanged and the pass carries on.
                    if not self.updateconflictwarned:
                        NotifyUser('\n'.join([conflict_text,error_nb]))
                        self.updateconflictwarned=True
                    else:
                        log.error(conflict_text)
                    error=True
                else:
                    prev=formvalue
                    formvalue=self.rxdict.update(formvalue,check,value)
                    if '--log-formconform' in sys.argv: # per word: behind a switch
                        log.info("DIAG-formconform CHECK %s %s=%s: %r>%r",
                                 sense.id, check, value, prev, formvalue)
        if not error:
            # Conform the candidate form to the word's TARGET profile (the confirmed
            # cvprofile, CONSTRAINED to the verified primitives above): the form must
            # re-parse (profileofform) to it. Applying verified segment values
            # positionally (rxdict.update) can leave the form the wrong SHAPE ('heart'
            # CVCC → 'hot' CVC) or with unpronounced/stray segments (silent 'e' →
            # CVCV; a doubled or mis-read consonant). So:
            #   • already reads as target → commit;
            #   • else CONFORM via _conform_form_to_profile — DROP segments the
            #     profile doesn't want (trailing OR internal: silent 'e', a stray/
            #     doubled C) and INSERT a missing slot from its verified value — then
            #     re-verify. Dropping IS the goal (the profile is authoritative about
            #     which segments exist);
            #   • if it still can't reach the profile → refuse + flag, unchanged.
            # All paths logged DIAG-formconform (grep). Check conformance whenever
            # there's a valid target — NOT only when the update changed the form: a
            # form already non-conforming (e.g. a prior update corrupted 'year' to
            # 'ieer', which doesn't read as CVC) must still be caught/conformed, not
            # slip through as UNCHANGED just because this update was a no-op.
            if target and target!='Invalid':
                got=self.rxdict.profileofform(formvalue,ps)
                if got==target:
                    if '--log-formconform' in sys.argv:
                        log.info("DIAG-formconform OK %s: %r>%r reads %s",
                                 sense.id, form_ori, formvalue, target)
                else:
                    self.rxdict.profileofform(formvalue,ps,diag=True) # breakdown on failure only
                    conf=self._conform_form_to_profile(formvalue,target,annodict,ps)
                    if conf:
                        newform,drops,ins=conf
                        log.info("DIAG-formconform CONFORM %s: %r>%r>%r (dropped=%s "
                                 "inserted=%s) → %s", sense.id, form_ori, formvalue,
                                 newform, drops, ins, target)
                        formvalue=newform
                    else:
                        self._fc_count('refused')
                        log.error("DIAG-formconform RESULT %s REFUSE %r✗%r reads %s "
                                 "target=%s segs=[%s] (left unchanged)", sense.id,
                                 form_ori, formvalue, got, target, segstr)
                        # POPUP OFF (Kent 2026-07-27): a form that can't be made
                        # to read as its profile is the NORMAL state while a word
                        # is only partly verified — the segments needed to place
                        # the rest aren't confirmed yet — so this interrupted
                        # every update-forms run with nothing the user could act
                        # on. The log.error above carries the whole story (old and
                        # candidate form, what it reads as, target profile,
                        # confirmed segments). Uncomment to bring the notice back.
                        # if not self.updateconflictwarned:
                        #     ErrorNotice('\n'.join([_("Not updating ‘{old}’ → ‘{new}’: "
                        #         "it can’t be made to read as its profile {prof} "
                        #         "(reads as {got}).").format(old=form_ori,new=formvalue,
                        #         prof=target,got=got),
                        #         _("Confirmed segments: {segs}").format(
                        #             segs=segstr or _("(none)")),
                        #         _("Left unchanged — review by hand."),error_nb]))
                        #     self.updateconflictwarned=True
                        return
            sense.textvaluebyftypelang(self.program.params.ftype(),self.analang,formvalue)
            if form_ori != formvalue:
                key=max([int(i) for i in annodict.keys() if i.isdigit()]+[-1])+1
                sense.annotationvaluebyftypelang(self.program.params.ftype(),self.analang,
                                                    str(key),form_ori)
                self._fc_count('changed')
                log.info("DIAG-formconform RESULT %s COMMIT %r→%r target=%s segs=[%s] "
                         "(old form saved as anno %s)", sense.id, form_ori, formvalue,
                         target, segstr, key)
            else:
                self._fc_count('unchanged')
                if '--log-formconform' in sys.argv:
                    log.info("DIAG-formconform RESULT %s UNCHANGED %r target=%s segs=[%s]",
                             sense.id, form_ori, target, segstr)
        else:
            self._fc_count('refused (conflict)')
            log.info("DIAG-formconform RESULT %s REFUSE(conflict) %r target=%s segs=[%s]",
                     sense.id, form_ori, target, segstr)
        if write:
            self.maybewrite()
    def _conform_form_to_profile(self, form, target, annodict, ps):
        """DRAFT (internal drops/inserts): rebuild `form` so profileofform==target.
        Segment the form (rxdict.segmentsofform), then walk it against the target
        profile: keep a segment whose class the target wants here; DROP one the
        target doesn't (trailing OR INTERNAL — a silent 'e', a stray/doubled C);
        when the target needs a slot the form lacks, INSERT that slot's VERIFIED
        value (Cn/Vn from annodict) — a justified insert only; an unverified missing
        slot → give up. Greedy (prefers drops), so the rebuilt form is RE-CHECKED
        with profileofform; if it doesn't read as target, return None (caller
        refuses — never a corrupt commit). Returns (newform, dropped, inserted) or
        None. Logs DIAG-formconform. See rebuild_updateformstoannotations item."""
        segs=self.rxdict.segmentsofform(form)
        # NEVER DROP WHAT WE CAN'T CLASSIFY. Dropping is for segments of a KNOWN class
        # the profile has no slot for (a silent 'e', a doubled C). A character no
        # class matches may be part of a verified value the update just wrote — 'ʷ'
        # of a newly named 'æʷ' (Kent 2026-12-01: 'cæʷrea' committed as 'cærea').
        # Refuse; the caller leaves the form unchanged and logs it.
        unknown=[t for t,c in segs if c=='?']
        if unknown:
            log.error("DIAG-formconform UNKNOWN %r: %s match no C/V letter; not "
                      "dropping them (refusing). Is a named letter missing from the "
                      "digraph settings?", form, unknown)
            return None
        seg_profile=''.join(c for _,c in segs)
        if seg_profile!=self.rxdict.profileofform(form,ps):
            # greedy tokenizer diverged from the oracle; the final re-check still
            # protects correctness, but note it so odd cases are explainable.
            log.info("DIAG-formconform SEG-DIVERGE %r: segments=%s profileofform=%s",
                     form, seg_profile, self.rxdict.profileofform(form,ps))
        def slot(cls,idx):            # nth (0-based) occurrence of cls → 'C1','V2',…
            return '{}{}'.format(cls,idx+1)
        tcount={}; ti=si=0; out=[]; dropped=[]; inserted=[]
        while ti<len(target) or si<len(segs):
            tcls=target[ti] if ti<len(target) else None
            scls=segs[si][1] if si<len(segs) else None
            if tcls is not None and scls==tcls:               # class matches → keep
                out.append(segs[si][0]); si+=1
                tcount[tcls]=tcount.get(tcls,0)+1; ti+=1
            elif scls is not None:                            # form has an extra → DROP
                dropped.append(segs[si][0]); si+=1
            else:                                             # form lacks a slot → INSERT
                name=slot(tcls,tcount.get(tcls,0))
                val=annodict.get(name)
                if not val or val=='NA' or (isinstance(val,str) and val.isdigit()):
                    log.info("DIAG-formconform INSERT-UNJUSTIFIED %r: target %s slot "
                             "%s has no verified value; giving up", form, target, name)
                    return None
                out.append(val); inserted.append((name,val))
                tcount[tcls]=tcount.get(tcls,0)+1; ti+=1
        newform=''.join(out)
        got=self.rxdict.profileofform(newform,ps)
        if got!=target:
            log.info("DIAG-formconform ALIGN-FAIL %r→%r reads %s not target %s "
                     "(dropped=%s inserted=%s)", form, newform, got, target,
                     dropped, inserted)
            return None
        return newform, dropped, inserted
    def setitemgroup(self,item,check,group,**kwargs):
        # log.info(_("Setting segment sort group"))
        item.annotationvaluebyftypelang(self.program.params.ftype(),self.analang,check,group)
    def _fc_count(self,outcome):
        """Tally one word's form-update outcome for the pass summary."""
        t=getattr(self,'_fc_tally',None)
        if t is not None:
            t[outcome]=t.get(outcome,0)+1
    def _fc_summary(self,n):
        """ONE line per update-forms pass (audit 2026-12-03: 11,500 per-word lines
        a pass; those are behind --log-formconform now, and every word changed or
        refused still gets its own line)."""
        t=getattr(self,'_fc_tally',None) or {}
        self._fc_tally=None
        log.info("update forms: %d words — %s", n,
                 ', '.join('{} {}'.format(v,k) for k,v in sorted(t.items()))
                 or 'nothing to do')
    def updateformsallchecks(self):
        """Generator: updates forms from annotations for every sense."""
        log.info(_("updateformsallchecks"))
        senses=self.program.db.senses
        n=len(senses)
        self._fc_tally={}
        for i, sense in enumerate(senses):
            self.updateformtoannotations(sense)
            yield i * 100 // n if n else 100
        self._fc_summary(n)
        self.maybewrite()
    def updateformsbycheck(self):
        """Generator: updates forms from annotations for current check."""
        senses=list(self.getsensesincheck())
        n=len(senses)
        self._fc_tally={}
        for i, sense in enumerate(senses):
            self.updateformtoannotations(sense,self.check)
            yield i * 100 // n if n else 100
        self._fc_summary(n)
        self.maybewrite()
    def update_annotations_to_glyphs(self):
        """Generator: updates annotations for all glyphs, yields 0-100 progress.
        Errors collected in self.update_annotations_errors."""
        glyphs=list(self.program.alphabet.glyph_members())
        nglyphs=len(glyphs)
        errors=[]
        for gi, k in enumerate(glyphs):
            gen=self.update_annotations_by_glyph(k)
            for p in gen:
                yield gi * 100 // max(nglyphs,1)
            if self.update_annotations_error:
                errors.append(self.update_annotations_error)
        self.update_annotations_errors=errors
    def update_annotations_by_glyph(self,glyph):
        """Generator: aligns groups to macrogroups, yields 0-100 progress.
        Returns error string (via self.update_annotations_error) if conflict detected.
        """
        def newform(x): #move this to alphabet
            return '_'.join(x.split('_')[:4]+[glyph])
        gm=self.program.alphabet.glyph_members()
        for item in gm[glyph]:
            if item.split('_')[-1] in ['NA']:
                continue
            if (item.split('_')[-1] != glyph and
                newform(item) in [i for j in gm.values() for i in j]):
                txt=_("Conflict: cannot rename ‘{item}’ to ‘{glyph}’; "
                    "‘{new}’ already exists.").format(item=item, glyph=glyph, new=newform(item))
                log.error(txt)
                self.update_annotations_error=txt
                return
        self.update_annotations_error=None
        log.info(_("update_annotations_by_glyph safely: ‘{members}’ to ‘{glyph}’").format(members=gm[glyph], glyph=glyph))
        items=list(gm[glyph])
        nitems=len(items)
        for ii, item in enumerate(items):
            kwargs=self.program.alphabet.parse_verificationcode(item)
            senses=self.program.slices.inslice(
                            self.getsensesincheckgroup(**kwargs),
                            **kwargs)
            for sense in senses:
                self.marksortgroup(sense, glyph,
                                   **{k:v for k,v in kwargs.items()
                                      if k != 'group'},
                                   not_sorting=True,
                                   updateverification=True,
                                   updateforms=False)
            self.program.status.renamegroup(kwargs.pop('group'),glyph,**kwargs)
            self.program.alphabet.rename_glyph_member(item,newform(item))
            yield ii * 100 // max(nitems,1)
        log.info(_("update_annotations_by_glyph done with ‘{members}’ to ‘{glyph}’").format(members=gm[glyph], glyph=glyph))
    def default_glyphs(self):
        return [i for i in 
                self.program.alphabet.glyphdict()[self.program.params.cvt()]
                if i.isdigit()]
    def name_new_glyphs(self):
        """Everything referenced here needs to refer to macrogroups ONLY.
        Users should never be changing the name of an individual sort group.
        This method is for default named groups (int), to see that they have
        some name, and is automatically enforced.
        Changes requested by the user are handled in TranscribeC/V
        """
        from tasks.transcribe_glyph import (GlyphTranscribeHelper,
                                             VOWEL_GLYPHS, CONSONANT_GLYPHS)
        glyphs=self.default_glyphs()
        self.program.alphabet.glyphdict()[self.program.params.cvt()]
        cvt=self.program.params.cvt()
        if cvt == 'C':
            glyphspossible=CONSONANT_GLYPHS
        elif cvt == 'V':
            glyphspossible=VOWEL_GLYPHS
        else:
            log.error(_("Not sure what to do with this glyph "
                "({cvt}; {glyphs})").format(cvt=cvt, glyphs=glyphs))
            return False
        w=GlyphTranscribeHelper(self, glyphspossible=glyphspossible)
        # "Go back and join with one of ← these groups": wire the helper's go_back
        # to flag the current glyph. Without this, on_go_back was None, so the
        # button just closed the window → "not done" warning (the regression).
        # We un-distinguish the flagged glyph and return True so warnorcontinue
        # restarts maybesort onto the join-glyphs step (which runs BEFORE
        # name_new_glyphs) — same effect as redo_joinglyphs, but via the normal
        # after()-restart rather than a nested maybesort.
        self._glyph_go_back=None
        w.on_go_back=lambda:setattr(self,'_glyph_go_back',w.group)
        self.ui.withdraw()
        problems=[]
        while digits := self.default_glyphs():
            glyph=digits[0]
            log.info(_("working on {glyph} of {digits}").format(glyph=glyph, digits=digits))
            w.makewindow(glyph)
            if self._glyph_go_back is not None:
                g=self._glyph_go_back
                self._glyph_go_back=None
                w.destroy()
                self.ui.deiconify()
                self.group=self.program.alphabet.glyph(g)
                self.program.alphabet.undistinguish_any_with(g=self.group)
                self._skip_predistinguish_once=True #don't re-hide the pair to join
                return True  # → maybesort restarts → join-glyphs step picks it up
            if w.window_failed:
                #This removes verification, thus to do status:
                self.program.alphabet.mark_glyph_not_done(glyph)
                problems.append(glyph)
            elif not w.ok_done: #user exits without 'OK'
                break
        w.destroy()
        self.ui.deiconify()
        if digits or problems:
            log.error(_("User exited with work still to do: {digits} {problems}").format(digits=digits, problems=problems))
        return not bool(digits)
    def rename_macrogroup(self,x,y,updatestatus=False):
        for item in list(self.program.alphabet.glyph_members()[x]):
            kwargs=self.program.alphabet.parse_verificationcode(item)
            log.info(_("Updating verification from ‘{old}’ to ‘{new}’ for {args}").format(old=x, new=y, args=kwargs))
            self.rename_group_verification(x,y,**kwargs)
        #Do the above first, before glyph_members changes
        self.program.alphabet.rename_glyph(x,y)
        for i in self.update_annotations_by_glyph(y):
            pass  # consume generator synchronously
        if updatestatus:
            for i in self.program.settings.reloadstatusdata():
                pass
            self.program.settings.reloadstatusdata_cleanup()
    def getsensesincheck(self):
        # Through the Sense, which reads an edge check's group under its location
        # (Kent 2026-12-04: 'C2' on CVC is stored as 'C#').
        ftype=self.program.params.ftype()
        lang=self.program.params.analang()
        return [
                i for i in self.program.db.senses
                if self.check in (i.annotationkeysbyftypelang(ftype,lang) or ())
                ]
    def getsensesingroup(self,check,group):
        ftype=self.program.params.ftype()
        lang=self.program.params.analang()
        return [
                i for i in self.program.db.senses
                # str(group): group names are strings in LIFT (and via the example
                # path, analysis.py:217), but a default integer group can reach here
                # as an int — then "3"==3 is False, the verify codes ZERO members,
                # and the next full-reload recompute reads the group as NOTDONE
                # (the groups-keep-unverifying bug). Match the str-guarded siblings.
                # the Sense maps an edge check to its location ('C2' on CVC → 'C#')
                if i.annotationvaluebyftypelang(ftype,lang,check) == str(group)
                ]
    def getitemgroup(self,item,check):
        # ftype=self.program.params.ftype() #not helpful for Tone.getitemgroup
        return item.annotationvaluebyftypelang(self.program.params.ftype(),self.analang,check)
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.updateconflictwarned=False
        self.dodone=True
        self.dodoneonly=False #don't give me other words
        # A COPY OF THE GLOBAL was taken here at construction, and went
        # stale the moment anything else set it. Gone 2026-09-29: the word
        # form has one owner, `program.params.ftype()`, and every read below
        # asks it directly. Kent: "drop it and read params.ftype()
        # everywhere."
        self.rxdict=self.program.profiles.rxdict
class Consonants():
    cvt='C'
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
class Vowels():
    cvt='V'
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
class WordCollection(Segments):
    """This task collects words, from the SIL CAWL, or one by one."""
    taskicon = 'iconWord'
    # WHICH FORM to collect is a rational choice here, so the second-form
    # field line belongs on the page: the field is what makes a pl/imp
    # choice exist. Moved off `Segments` 2026-09-29, plan 1 of
    # the second-form flags audit.
    whole_word_checks=True
    # ITS OWN CHOOSER, because this page has no check line to carry the
    # choice: `do_not_show_slices` below means `makeui` never reaches
    # `cvtline`. Contrast the syllable sort, whose check line IS the form
    # chooser (plan 6).
    offers_word_check_line=True
    # "Collecting citation forms" — the verb on the word-check line
    # (`StatusFrame.wordcheckline`). Translated at use, not here.
    word_check_sentence=N_("Collecting {form} forms")
    do_not_show_slices=True
    no_leaderboard=True
    def run_addCAWLentries(self):
        text=_("Adding CAWL entries to fill out, in established database.")
        self.ui.wait_and_drive_work(text, self.addCAWLentries())
    def dobuttonkwargs(self):
        if self.program.taskchooser.cawlmissing:
            fn=self.run_addCAWLentries
            text=_("Add remaining CAWL entries")
            tttext=_("This will add entries from the Comparative African "
                    "Wordlist (CAWL) which aren’t already in your database "
                    "(you are missing {} CAWL tags). If the appropriate "
                    "glosses are found in your database, CAWL tags will be "
                    "merged with those entries."
                    "\nDepending on the number of entries, this may take "
                    "awhile.").format(count=len(self.program.taskchooser.cawlmissing))
        else:
            text=_("Add a Word")
            fn=self.addmorpheme
            tttext=_("This adds any word, but is best used after filling out a "
                    "wordlist, if the word you want to add isn’t there "
                    "already.")
        return {'text':text,
                'fn':fn,
                # column=0,
                'font':'title',
                'compound':'bottom', #image bottom, left, right, or top of text
                'image':self.program.taskchooser.theme.photo['Word'],
                'sticky':'ew',
                'tttext':tttext
                }
    def getlisttodo(self,**kwargs):
        """Whichever field is being asked for (self.nodetag), this fn returns
        which are left to do."""
        if hasattr(self,'byslice') and self.byslice:
            log.info(_("Limiting segment work to this slice"))
            all=[i.entry for i in self.program.slices.senses()]
        else:
            all=self.program.db.entries
        if self.program.settings.start_at_entry:
            log.info("Starting at entry {}".format(self.program.settings.start_at_entry))
            if not self.program.settings.end_at_entry:
                log.info("end_at_entry not found; finishing to the end")
                self.program.settings.end_at_entry=len(all)
            else:
                log.info("Ending at entry {}".format(self.program.settings.end_at_entry))
            all=all[self.program.settings.start_at_entry:self.program.settings.end_at_entry]
            log.info("Working on {} entries".format(len(all)))
        else:
            log.info("start_at_entry not found")
        # DIAG-todo (2026-07-13, Kent: parse/no-parse variants presented
        # DIFFERENT words, and Add-and-Parse said "all done" falsely): one
        # line per build naming the basis this task's list keys on.
        log.info("DIAG-todo %s: ftype=%r dodone=%s dodoneonly=%s all=%d",
                 type(self).__name__, self.program.params.ftype(),
                 getattr(self,'dodone',None), getattr(self,'dodoneonly',None),
                 len(all))
        # ABSENT MEANS FALSE, and absence is DELIBERATE. The Add-and-Parse
        # collection variants do not set these at all — see the comment in
        # `Parse.__init__` (:2074-2080): they must present the same full
        # wordlist as the plain collection tasks, and setting dodoneonly there
        # once made a fresh project's list empty and falsely congratulate the
        # user. So the flags' absence is part of the design.
        #   The DIAG line just above already reads them with
        # `getattr(self,'dodone',None)`; these two tests used bare attribute
        # access, so the same function both tolerated and required them. It
        # survived only because something else happened to set defaults first:
        # reached before that (from `setsensetodo` → `getword` → here, Kent
        # 2026-09-10) it raised `'WordCollectnParsewRecordings' object has no
        # attribute 'dodone'` after a full trip through the task↔window
        # bridge.
        dodone=getattr(self,'dodone',False)
        dodoneonly=getattr(self,'dodoneonly',False)
        if dodone and not dodoneonly: #i.e., all data
            return all
        done=[i for i in all
                    if i.sense.textvaluebyftypelang(self.program.params.ftype(),self.analang)]
        if dodone: #i.e., dodoneonly
            log.info("DIAG-todo %s: done-only=%d",type(self).__name__,len(done))
            return done
        # At this point, done isn't wanted
        todo=[x for x in all if x not in done] #set-set may be better
        log.info(_("To do: ({count}) First 5: {items}").format(count=len(todo),items=todo[:5]))
        return todo
    def getinstructions(self):
        return _("Type the word in your language that goes with these meanings."
                "\nGive a single word (not a phrase) wherever possible."
                "\nJust type consonants and vowels; don’t worry about tone "
                "for now.")
    def getwords(self):
        """Build the word-collection page.

        BAILS IF THE WINDOW IS GONE. Clicking Tasks mid-load retires this
        window while the catalog is still building into it, and tkinter then
        refuses the parent — `bad window path name
        ".!taskwindow.!taskwindow.!frame.!frame"`. Webview survives the same
        race silently (virtual widgets), which is the worse outcome.

        Stopping the build is not the whole job: the click that stopped it
        still has to be honoured. That is `hide_chooser`'s half — see
        the work-outliving-its-window item.
        """
        if not self._window_is_there():
            log.info("word collection: the window closed while this page was "
                     "still building; stopping rather than building into a "
                     "window that is no longer there")
            return
        p = self.lex_ui
        import time as _time
        _t_frames=_time.perf_counter()
        # THE FRAMES ARE BUILT ONCE; THE WORDS LOAD AS OFTEN AS ASKED. This
        # method used to do both, which is why it could not be called twice:
        # it grids a NEW `wordsframe` into the same cell on every call, while
        # `dowordframe` returns early when a `wordframe` already exists — so
        # a second call left the old word inside the first frame and stacked
        # an empty second one over it. Changing the word check has to reload
        # the list without that (plan 2 of
        # the second-form flags audit), so the reloadable half is
        # `loadwords` below.
        #   Guarded like `dowordframe`, and for the same reason.
        if not hasattr(self,'wordsframe'):
            self.wordsframe=p.frame(self.ui.frame,row=1,column=1,sticky='ew')
            self.instructions=p.label(self.wordsframe,
                                        text=self.getinstructions(),
                                        row=0, column=0)
        self.dirfn=self.nextword
        _t1=_time.perf_counter()
        self.loadwords()
        log.info("word page: page frames %.2fs, load %.2fs",
                 _t1-_t_frames, _time.perf_counter()-_t1)
        # ASK 1 OF 3 (see `second_forms_ready`): open the field on page load,
        # AFTER the first word is on screen. Order is the point — Kent,
        # 2026-09-28: *"we open this on page load, and if someone clicks off,
        # they can see a word."* Asking first and blocking on the answer is
        # the design this replaced.
        #   ON THE BUILD ONLY, not on every load: a reload comes from the
        # user changing the word check, and re-opening the field editor
        # under their hands as they do it is not an ask, it is a fight.
        self.second_forms_ready()

    def reload_for_word_check(self):
        """The word check changed; show this form's words instead.

        THE CAPABILITY THE LINE ASKS FOR. `StatusFrame.wordcheckline`
        declines to draw on a task that cannot act on a change, and this is
        what "can act" means. Two pages implement it and they do quite
        different things — a collection page reloads a word list,
        `SortSyllables` rebuilds slices and its board — so the name is the
        contract and neither is the other's special case."""
        return self.loadwords()

    def loadwords(self):
        """Rebuild the todo list and show its first word, into frames that
        already exist.

        THE RE-RUNNABLE HALF of `getwords`. Called on every page build, and
        again whenever the WORD CHECK changes — a different ftype is a
        different set of words (`getlisttodo` filters on the word form), but
        the same widgets. Kent, 2026-09-17, on switching form mid-page:
        "this workflow shouldn't break us."

        The caller that changes the check is
        `SettingsManager.refreshattributechanges`, via the `ftype` branch —
        the same place the gloss-language change calls `getword()`.
        """
        import time as _time
        _t_todo=_time.perf_counter()
        self.entries=self.getlisttodo()
        _t_word=_time.perf_counter()
        self.nentries=len(self.entries)
        self.index=0
        # A5 in-place reload: resume at the word the user was on. Guid-keyed
        # (not index) because the todo list may have shifted with the merged
        # data. Set in getword(); handed over by reload_database.
        anchor=getattr(self.program,'_reload_anchor',None)
        if anchor and anchor.get('guid'):
            guids=[getattr(e,'guid',None) for e in self.entries]
            if anchor['guid'] in guids:
                self.index=guids.index(anchor['guid'])
                log.info("word collection: resuming at %s (reload anchor)",
                         anchor['guid'])
            self.program._reload_anchor=None
        # TIMED because the affix catalog was exonerated by measurement and
        # the wait is still there (Kent, 2026-09-28: catalog 0.41s, 0 yields,
        # "it takes forever"). `getlisttodo` walks every entry deciding what is
        # done, and `getword` builds the word frame and loads an illustration.
        # Both are on the path to the first word; neither has ever been timed.
        r=self.getword()
        log.info("word load: getlisttodo %.2fs (%s entries), getword %.2fs",
                 _t_word-_t_todo, self.nentries,
                 _time.perf_counter()-_t_word)
        return r
    def promptstrings(self,lang):
        if lang == self.analang:
            text=_("What is the form of the new "
                    "morpheme in {name} \n(consonants and vowels only)?"
                    "").format(name=self.program.settings.languagenames[lang])
            ok=_('Use this form')
            skip=None
        else:
            text=_("What does ‘{form}’ mean in {lang}?").format(
                            form=self.ui.runwindow.form[self.analang],
                            lang=self.program.settings.languagenames[lang])
            ok=_("Use this {lang} gloss for ‘{form}’").format(
                            lang=self.program.settings.languagenames[lang],
                            form=self.ui.runwindow.form[self.analang])
            self.ui.runwindow.glosslangs.append(lang)
            skip = _("Skip {lang} gloss").format(lang=self.program.settings.languagenames[lang])
        return {'lang':lang, 'prompt':text, 'ok':ok, 'skip':skip}
    def submitform(self,lang):
        self.ui.runwindow.form[lang]=self.ui.runwindow.form[lang].get()
        self.ui.runwindow.frame2.destroy()
    def promptwindow(self,lang):
        p = self.lex_ui
        def skipform(event=None):
            del self.ui.runwindow.form[lang]
            self.ui.runwindow.frame2.destroy() #Just move on.
        strings=self.promptstrings(lang)
        self.ui.runwindow.frame2=p.frame(self.ui.runwindow.frame,
                                        row=1,column=0,
                                        sticky='ew',
                                        padx=25,pady=25)
        getform=p.label(self.ui.runwindow.frame2,text=strings['prompt'],
                        font='read',row=0,column=0,
                        padx=self.ui.runwindow.padx,
                        pady=self.ui.runwindow.pady)
        #field rendering is better in another frame:
        eff=p.frame(self.ui.runwindow.frame2,row=1,column=0)
        #variable and field for entry:
        self.ui.runwindow.form[lang]=p.string_var()
        formfield = p.entry_field(eff, render=True,
                                    text=self.ui.runwindow.form[lang],
                                    font='readbig',
                                    row=1,column=0,
                                    sticky='')
        formfield.focus_set()
        formfield.bind('<Return>',lambda event,l=lang:self.submitform(l))
        formfield.rendered.grid(row=2,column=0,sticky='new')
        # submitform(self,lang) REQUIRES the language; tkinter calls a button
        # command with no arguments, so this raised TypeError on every click and
        # the only working way forward was the <Return> binding (which does pass
        # it). Same closure-over-the-loop-variable shape as that binding.
        sub_btn=p.button(self.ui.runwindow.frame2,text = strings['ok'],
                            command = lambda l=lang: self.submitform(l),
                            anchor ='c',row=2,column=0,sticky='')
        if strings['skip']:
            sub_btnNo=p.button(self.ui.runwindow.frame2,
                                text = strings['skip'],
                                command = skipform,
                                row=1,column=1,sticky='')
        # addmorpheme's getrunwindow() passes no msg, so the window was created
        # WITHDRAWN with no wait covering the build: this waitdone() is a no-op
        # and lift() cannot map an unmapped window. Deiconify explicitly (as the
        # join and glyph-rename pages do) or wait_window blocks on a window the
        # user can neither see nor dismiss — once per gloss language.
        self.ui.runwindow.lift()
        self.ui.runwindow.waitdone()
        if not self.ui.runwindow.exitFlag.istrue():
            self.ui.runwindow.deiconify()
            self.ui.runwindow.update_idletasks()
        sub_btn.wait_window(self.ui.runwindow.frame2) #then move to next step
    def addmorpheme(self):
        p = self.lex_ui
        self.ui.getrunwindow()
        self.ui.runwindow.form={}
        self.ui.runwindow.glosslangs=list()
        form={}
        self.ui.runwindow.padx=50
        self.ui.runwindow.pady=10
        self.ui.runwindow.title(_("Add Morpheme to Dictionary"))
        title=_("Add {lang} morpheme to the dictionary").format(
                            lang=self.program.settings.languagenames[self.analang])
        p.label(self.ui.runwindow.frame,text=title,font='title',
                justify=p.LEFT,
                anchor='c',sticky='ew',
                row=0,column=0,
                padx=self.ui.runwindow.padx,
                pady=self.ui.runwindow.pady)
        # Run the above script (makewindow) for each language, analang first.
        # The user has a chance to enter a gloss for any gloss language
        # already in the datbase, and to skip any as needed/desired.
        for lang in [self.analang]+self.program.db.glosslangs:
            if lang in self.ui.runwindow.form:
                continue #Someday: how to do monolingual form/gloss here
            if not self.ui.runwindow.exitFlag.istrue():
                x=self.promptwindow(lang)
                if x:
                    return
        """get the new sense back from this function, which generates it"""
        if not self.ui.runwindow.exitFlag.istrue(): #don't do this if exited
            self.ui.runwindow.withdraw() #or wait?
            sense=self.program.db.addentry(ps='',analang=self.analang,
                            glosslangs=self.ui.runwindow.glosslangs,
                            form=self.ui.runwindow.form)
            # Update profile information in the running instance, and in the file.
            self.ui.runwindow.on_quit()
            """The following are useless without ps information, so they will
            have to come later."""
    def addCAWLentries(self):
        """Generator: adds CAWL entries, yields 0-100 progress."""
        # move this to templates!!
        text=_("Adding CAWL entries to fill out, in established database.")
        log.info(text)
        self.cawldb=loadCAWL()
        added=[]
        modded=[]
        missing=self.program.taskchooser.cawlmissing
        ntotal=len(missing)
        for ni, n in enumerate(missing):
            log.info(_("Working on SILCAWL line #{line:04}.").format(line=n))
            e=self.cawldb.get('entry', path=['cawlfield'],
                                    cawlvalue='{:04}'.format(n),
                                    ).get('node')[0] #certain to be there
            try:
                eps=self.cawldb.get('sense/ps',node=e,
                                    # showurl=True
                                    ).get('node')[0]
                #This is reading values from template, which are 'Noun' & 'Verb'
                epsv=eps.get('value')
            except IndexError:
                log.info(_("line {line} w/o lexical category; leaving.").format(line=n))
                eps=epsv=None
            if epsv == 'Noun': #don't translate!
                log.info(_("Found a noun, using {ps}").format(ps=self.program.settings.nominalps))
                eps.set('value',self.program.settings.nominalps)
            elif epsv == 'Verb': #don't translate!
                log.info(_("Found a verb, using {ps}").format(ps=self.program.settings.verbalps))
                eps.set('value',self.program.settings.verbalps)
            else:
                log.error(_("Not sure what to do with ps {ps} ({node})").format(ps=epsv,node=eps))
            entry=None #in case no selected glosslangs in CAWL
            for lang in self.glosslangs:
                g=e.findall("sense/gloss[@lang='{}']/text".format(lang))
                if not g:
                    continue #don't worry about glosslangs not in CAWL
                else:
                    g=g[0].text
                """any entry with a matching gloss"""
                entry=self.program.db.get('entry',gloss=g,glosslang=lang,
                                        ).get('node') #maybe []
                if entry:
                    log.info(_("Found gloss of SILCAWL line #{line:04} ({gloss}); "
                            "adding info to that entry.").format(line=n,gloss=g))
                    self.program.db.fillentryAwB(entry[0],e)
                    modded.append(n)
                    break
            if not entry: #i.e., no match for any self.glosslangs gloss
                tnodes=e.findall('lexical-unit/form/text')
                for tn in tnodes:
                    tn.text=''
                log.info(_("Gloss of SILCAWL line #{line:04} ({gloss}) not found; "
                        "copying over that entry.").format(line=n,gloss=g))
                self.program.db.nodes.append(e)
                added.append(n)
            yield ni * 100 // max(ntotal,1)
        if added or modded:
            self.program.db.write()
            title=_("Entries Added!")
            text=_("Added {count} entries from the SILCAWL").format(count=len(added))
            if len(added)<100:
                text+=': ({})'.format(added)
            text+=_("\nModded {count} entries with new information from the "
                    "SILCAWL").format(count=len(modded))
            if len(modded)<100:
                text+=': ({})'.format(modded)
            self.program.taskchooser.getcawlmissing()
            self.dobuttonkwargs()
        else:
            title=_("Error trying to add SILCAWL entries")
            text=_("We seem to have not added or modded any entries, which "
                    "shouldn’t happen! (missing: {missing})"
                    "").format(missing=self.program.taskchooser.cawlmissing)
        log.info(text)
        ErrorNotice(text,title=title)
    def _ask_second_forms(self,event=None):
        """Ask 2 of 3: open the field the FIRST time the user clicks into the
        word entry, and never again.

        ONCE, BECAUSE OPENING TAKES THE FOCUS. `ClickToEdit.edit()` ends with
        `focus_set()` on its editor, so opening from a click ON THE WORD FIELD
        pulls focus off the field just clicked. Unarmed, that repeats on every
        click and the word entry can never be typed in at all — Kent,
        2026-09-28: *"typing in the entry space is not possible, whether one
        clicked off, hit OK, or left it alone."* Kent's fix: *"let's just arm
        the entry field once, maybe?"*
          Once is enough precisely because clicking away now CANCELS (see
        `composites.close_open_field`): the second click into the word field
        closes the editor and leaves it closed, so the user types.

        Per PAGE, and per word would be identical — Kent, 2026-09-28: *"you
        can't get to a second word without passing this, so this is fine."*
        Quite so: ask 3 gates Next on the fields being set, so word two is
        unreachable while they are unset, and by the time it is reached this
        would decline anyway. The flag's scope is therefore unobservable, and
        the choice is not worth defending on either side.

        Returns None so neither backend treats the click as handled."""
        if getattr(self,'_second_forms_asked_on_entry',False):
            return
        self._second_forms_asked_on_entry=True
        self.second_forms_ready()
    def say_second_forms_needed(self):
        """Put the reason beside the button that just refused to move."""
        notice=getattr(self,'secondformnotice',None)
        if notice is None:
            return
        pss=self.program.settings.missing_second_form_pss()
        notice['text']=_("Parsing needs the second form field for {pss}. "
                         "Set it above, and this word will go through."
                         ).format(pss=', '.join(pss)) if pss else ''
        try:
            notice.wrap()
        except Exception:
            pass
    def nextword(self,nostore=False):
        self.dirfn=self.nextword
        # log.info("running nextword (nostore = {})".format(nostore))
        # ASK 3 OF 3, and the only one that withholds anything. Gated on
        # STORING, not on navigating: `<Down>`/`<Next>` pass nostore=True and
        # are pure browsing, which needs no field and should stay free.
        #   `then=self.nextword` so that committing the value completes the
        # action the user just asked for, rather than making them press Next
        # twice.
        if not nostore and not self.second_forms_ready(then=self.nextword):
            self.say_second_forms_needed()
            return
        if getattr(self,'secondformnotice',None) is not None:
            self.secondformnotice['text']=''
        if not nostore:
            # log.info("storing nextword (nostore = {})".format(nostore))
            self.storethisword()
        else:
            log.info(_("Not storing {id}, by request").format(id=self.sense.id))
        if self.index < len(self.entries)-1:
            self.index+=1
        else:
            self.index=1
        self.getword()
    def backword(self,nostore=True):
        self.dirfn=self.backword
        if not nostore:
            self.storethisword()
        else:
            log.info(_("Not storing {id}, by request").format(id=self.sense.id))
        if self.index == 0:
            self.index=len(self.entries)-1
        else:
            self.index-=1
        self.getword()
    def check_input_warnings(self,*args):
        """Red, live feedback under the entry field: inform — never
        block — about input that later stages treat specially: internal
        spaces (stored, but phrases are never parsed) and diacritics
        (stripped to base letters on store)."""
        from utilities.encodings import strip_diacritics
        v=self.var.get()
        warnings=[]
        if any(c.isspace() for c in v.strip()):
            warnings.append(_("This contains a space; that’s OK, "
                                "but phrases will not be analyzed."))
        if v != strip_diacritics(v):
            warnings.append(_("This contains a diacritic; we will "
                                "strip all but consonants and vowels."))
        if getattr(self,'inputwarning',None) is not None:
            self.inputwarning['text']='\n'.join(warnings)
    def storethisword(self):
        from utilities.encodings import strip_diacritics
        value=strip_diacritics(self.var.get())
        if value != self.var.get():
            log.info("Stripping typed diacritics for storage: {} > {}"
                        "".format(self.var.get(),value))
            self.var.set(value) #show what will be stored
        log.info(_("WordCollection trying to store {value} ({type})").format(value=value,type=self.program.params.ftype()))
        try:
            if self.program.params.ftype() in ['lc','lx']:
                self.sense.textvaluebyftypelang(self.program.params.ftype(),
                                            self.analang,
                                            value)
            elif self.program.params.ftype() in ('pl','imp'):
                # WRITE BY NAME, THEN REGISTER THE NODE. The write has
                # always gone through the field NAME, because that is what
                # LIFT knows; what never happened is pointing the sense's
                # `pl`/`imp` at the field afterwards. So the form went in
                # and no ftype-keyed read could ever find it again —
                # `getlisttodo` went on calling the word uncollected and
                # `getword` went on showing an empty box.
                #   OCCASION 3 (`Sense.set_ftype`), and the only per-entry
                # one: `fieldvalue` CREATES the field node when given a
                # value and there was none, so this entry gains a field the
                # boot-time pass could not have seen.
                #   AND THE IMPERATIVE BRANCH WAS PASSING ITS VALUE AS A
                # LANGUAGE. It read `entry.fieldvalue(name, value)`, but the
                # signature is `fieldvalue(type, lang=None, value=None)` —
                # so the form went in as `lang` and `value` stayed None,
                # which is a read, not a write. The plural branch was right
                # because `plvalue` supplies the lang itself. Unified here,
                # with the lang named explicitly.
                #   `self.analang` rather than `plvalue`'s `db.analang`:
                # the same value, and the lc/lx branch above already uses
                # the task's.
                code=self.program.params.ftype()
                ps=(self.program.settings.nominalps if code == 'pl'
                    else self.program.settings.verbalps)
                name=self.program.settings.secondformfield[ps]
                self.entry.fieldvalue(name,self.analang,value)
                self.sense.set_ftype(code,name)
            # self.entry.lc.textvaluebylang(self.analang,self.var.get())
            self.maybewrite() #only if above is successful
            # lift.prettyprint(self.entry)
        # except KeyError:
        except AttributeError as e:
            log.info(f"Not storing word (WordCollection): {e}")
        except AssertionError as e:
            log.info(f"Not storing empty value (WordCollection): {e} {self.var=} "
                    f"{type(self.var)=}")
        except Exception as e:
            log.info(f"Exception storing word (WordCollection): {e}")
    def markimage(self,url,w=None):
        """return to file, LIFT"""
        log.info("Selected image {}".format(url))
        if w:
            w.on_quit()
        filename=self.sense.imagename() #new file name
        self.sense.illustrationvalue(filename)
        self.sense.save_illustration_to_file(url)
        self.maybewrite()
        self.wordframe.pic.reloadimage()
        self.updatereturnbind()
    def selectlocalimage(self,w=None,event=None):#w is window to close on OK
        log.info(_("Select a local image"))
        title = _("Select Example Image File"),
        filetypes=[
                ("PNG Image File",'.[Pp][Nn][Gg]'),
                ("GIF Image File",'.[Gg][Ii][Ff]'),
                ("BMP Image File",'.[Bb][Mm][Pp]'),
                ]
        f=file.askopenfilename(title=title,filetypes=filetypes)
        if f and file.exists(f):
            self.markimage(f,w)
    def showimagestoselect(self,files):
        p = self.lex_ui
        self.imagecolumns=3
        self.imagepixels=0
        pixelopts=range(200,1000,100)
        colopts=range(1,9)
        def makegrid(cols=0,pixels=0):
            if cols:
                self.imagecolumns=iteratelistitem(colopts,
                                                    self.imagecolumns,cols)
            if pixels:
                if not self.imagepixels: #allows native resolution until tweaked
                    self.imagepixels=pixelopts[int(len(pixelopts)/2)]
                self.imagepixels=iteratelistitem(pixelopts,
                                                    self.imagepixels,pixels)
            if hasattr(self.selectionwindow,'sf'):
                self.selectionwindow.sf.destroy()
            self.selectionwindow.sf=p.scrolling_frame(
                        self.selectionwindow.frame,row=2,column=0)
            for n,f in enumerate(files):
                # log.info("Using row {}, col {}".format(n//cols,n%cols))
                    i=p.image_frame(self.selectionwindow.sf.content,url=f,
                                pixels=self.imagepixels,
                                row=n//self.imagecolumns,
                                column=n%self.imagecolumns,
                                sticky='nsew')
                    if i.image:
                        i.bindchildren('<ButtonRelease-1>',
                                        lambda event,x=f,w=self.selectionwindow:
                                                self.markimage(x,w))
            """activate and inactivate buttons as appropriate"""
            for t in bdict:
                if t == pixelopts:
                    val=self.imagepixels
                else:
                    val=self.imagecolumns
                for v in bdict[t]:
                    if not val or t.index(val)+v in range(0,len(t)):
                        bdict[t][v]["state"] = "normal"
                    else:
                        bdict[t][v]["state"] = "disabled"
            self.selectionwindow.update_idletasks()
        log.info(_("Select from these images: \n{files}").format(files='\n'.join(
                                                    [str(i) for i in files])))
        self.selectionwindow=p.window(self)
        title=_("Select a good image for {glosses}").format(glosses=self.glossesthere)
        self.selectionwindow.title(title)
        t=p.label(self.selectionwindow.frame,text=title, font='title',
                    row=0,column=0)
        if self.sense.image:
            self.sense.image.scale(t.theme.scale, pixels=65, scaleto='height')
            t['image']=self.sense.image.scaled
            t['compound']='right'
        imageparameters=p.frame(self.selectionwindow.frame,
                                row=1, column=0, sticky='e')
        fontsize='small'
        parameterseparation=10
        p.button(imageparameters,text=_("Browse"), font='small',
            command=lambda x=self.selectionwindow:self.selectlocalimage(w=x),
            ipady=0,row=0,column=imageparameters.ncolumns())
        p.label(imageparameters,text="", font=fontsize,
                    width=parameterseparation,
                    row=0,column=imageparameters.ncolumns())
        bdict={pixelopts:{},colopts:{}}
        bdict[pixelopts][-1]=p.button(imageparameters,text='-', font=fontsize,
                            command=lambda x=-1:makegrid(pixels=x),ipady=0,
                            width=1,row=0,column=imageparameters.ncolumns())
        p.label(imageparameters,text=_("Image Size"), font=fontsize, padx=2,
                    row=0,column=imageparameters.ncolumns())
        bdict[pixelopts][1]=p.button(imageparameters,text='+', font=fontsize,
                            command=lambda x=1:makegrid(pixels=x),ipady=0,
                            width=1,row=0,column=imageparameters.ncolumns())
        p.label(imageparameters,text="", font=fontsize,
                    width=parameterseparation,
                    row=0,column=imageparameters.ncolumns())
        bdict[colopts][-1]=p.button(imageparameters,text='-', font=fontsize,
                            command=lambda x=-1:makegrid(cols=x),ipady=0,
                            width=1,row=0,column=imageparameters.ncolumns())
        p.label(imageparameters,text=_("Columns"), font=fontsize, padx=2,
                    row=0,column=imageparameters.ncolumns())
        bdict[colopts][1]=p.button(imageparameters,text="+", font=fontsize,
                            command=lambda x=1:makegrid(cols=x),ipady=0,
                            width=1,row=0,column=imageparameters.ncolumns())
        makegrid()
    def getimagefiles(self):
        dir=file.pathname_from_base_dir(self.sense.imgselectiondir)
        if file.exists(dir):
            return dir,[i for i in file.getfilesofdirectory(dir)
                                if "terms.txt" not in str(i)]
        else:
            log.info(_("{dir} doesn’t seem to exist.").format(dir=dir))
    def selectimageormoveon(self,event=None):
        if self.selectimage():
            self.nextword(nostore=False)
    def selectimage(self,event=None):
        dir,files=self.getimagefiles()
        n=len(files)
        if n >50:
            ErrorNotice(_("There are too many images to show! ({count})").format(count=n))
            files=files[:10]
        if not files:
            log.info(_("{dir} seems there, but empty.").format(dir=dir))
            self.getopenclipart()
            dir,files=self.getimagefiles()
        if files:
            self.showimagestoselect(files)
        else:
            log.info(_("There don’t seem to be any images to show."))
            return 1
    def downloadallCAWLimages(self):
        for self.sense in self.program.db.senses:
            if not file.exists(self.sense.imgselectiondir):
                self.getopenclipart(nogui=True)
    def getopenclipart(self,event=None,nogui=False):
        log.info(_("Not getting from openclipart.org"))
        return #this isn't really what we want right now
        from utilities import urls #never imported here; urllib3 stays lazy
        if not self.sense.collectionglosses:
            log.info(_("No English glosses to search OpenClipart.org! ({glosses})").format(glosses=self.sense.glosses))
            if self.sense.imgselectiondir:
                # logic to pull English terms from folder names
                self.sense.collectionglosses=[i for i in
                                        str(self.sense.imgselectiondir).split('/')[-1].split('_')
                                        if not i.isdigit()] #isinteger: undefined
        self.ui.wait(msg=_("Dowloading images from OpenClipart.org\n{glosses}"
                        "").format(glosses=" ".join(self.sense.collectionglosses)),
                    cancellable=True)
        # try/finally guarantees the download dialog closes even if an
        # unexpected error (not just the handled MaxRetryError) is raised.
        try:
            log.info(_("Glosses: {glosses}").format(glosses=self.sense.collectionglosses))
            scraper=htmlfns.ImageScraper()
            for gloss in self.sense.collectionglosses:
                kwargs={'per_page':50,
                        'query':gloss #just one word at a time is less restrictive
                        }
                terms=urls.urlencode(kwargs)
                url='https://openclipart.org/search/?'+terms
                # https://publicdomainvectors.org/en/search/head
                # These two are more full-colored images, rather than line drawings:
                # https://pixabay.com/images/search/head/
                # https://pxhere.com/en/photos?q=head&search=had
                try:
                    html=htmlfns.getdecoded(url)
                except urls.MaxRetryError as e:
                    msg=_("Problem downloading webpage; check your "
                                "internet connection!\n\n{error}").format(error=e)
                    log.error(msg)
                    ErrorNotice(msg)
                    return
                scraper.feed(html)
                logo=[i for i in scraper.images
                                        if 'openclipart-logo-2019.svg' in i['src']]
                # log.info("scraper.images: ({})".format(scraper.images))
                # log.info("logo: ({})".format(logo))
                if logo and logo[0] in scraper.images:
                    # log.info("found logo! ({})".format(logo[0]))
                    scraper.images.remove(logo[0])
            self.images=[]
            for i in scraper.images:
                if i not in self.images:
                    self.images.append(i)
            log.info(_("Found {count} images: {images}").format(count=len(self.images),images=self.images))
            if self.images:
                file.makedir(self.sense.imgselectiondir)
            problems=0
            for i in self.images:
                if self.waitcancelled:
                    break
                url=htmlfns.imgurl(i['src'])
                num=i['src'].split('/')[-1]
                i['filename']='_'.join([num,rx.urlok(i.get('alt','noalt'))])
                # log.info("{} ({})".format(url,i['filename']))
                log.info("{}".format(i['filename']))
                try:
                    pic=htmlfns.getbinary(url, timeout=10)
                    # log.info("response data type: {}".format(type(response.data)))
                    i['fqdn']=file.getdiredurl(self.sense.imgselectiondir,
                                            i['filename'])
                    with open(i['fqdn'],'wb') as d:
                        d.write(pic)
                except urls.MaxRetryError as e:
                    log.error(_("Problem downloading image: {error}").format(error=e))
                    problems+=1
                self.waitprogress(self.images.index(i)*100/len(self.images))
            if (self.program.me and not nogui) or len(self.images) < 5:
                text=_("Found {count} images!").format(count=len(self.images))
                if problems:
                    text+=_("\nProblems downloading {count} images").format(count=problems)
                ErrorNotice(text,
                            button=(_("Select local image"),self.selectlocalimage))
        finally:
            self.ui.waitdone()
    def killwordframe(self):
        f=getattr(self,'wordframe',None)
        if hasattr(f,'winfo_exists') and f.winfo_exists():
            # log.info("Destroying word frame")
            f.destroy()
            # log.info("Destroy done")
        # else:
        #     log.info("Not destroying word frame {}".format(isinstance(f,ui.Frame)))
        #     log.info("word frame: {}".format(f))
        #     if f:
        #         log.info("word frame exists: {}".format(f.winfo_exists()))
    def dowordframe(self):
        p = self.lex_ui
        f=getattr(self,'wordframe',None)
        if hasattr(f,'winfo_exists') and f.winfo_exists():
            # log.info("Skipping word frame; already exists!")
            return
        log.info(_("doing word frame"))
        self.wordframe=p.frame(self.wordsframe,row=1,column=0,sticky='ew')
        self.prog=p.label(self.wordframe, text='', row=1, column=3,
                            font='small')
        self.glossesline=p.label(self.wordframe, text='',
                                    font='read',
                                    row=1, column=0, columnspan=3, sticky='ew')
        back=p.button(self.wordframe,text=_("Back"),cmd=self.backword,
                        row=4, column=0, sticky='w',anchor='w')
        self.instructions2=p.label(self.wordframe,text='',font='small',
                        row=4, column=1, sticky='ew',anchor='c')
        next=p.button(self.wordframe,text=_("Next"),cmd=self.nextword,
                        row=4, column=2, sticky='e',anchor='e')
        self.var=p.string_var()
        self.lxenter=p.entry_field(self.wordframe,textvariable=self.var,
                                font='readbig',
                                row=5,column=0,columnspan=3,
                                sticky='ew')
        if isinstance(self.task,Parse):
            self.parsebutton=p.label(self.wordframe,
                                        text=self.cparsetext,
                                        row=6, column=1,
                                        sticky='w',
                                        anchor='w')
        self.inputwarning=p.label(self.wordframe,text='',font='small',
                        fg='red',
                        row=7,column=0,columnspan=3,sticky='ew')
        self.var.trace_add('write',self.check_input_warnings)
        # WHY "Next" IS NOT MOVING. Its own label, not `inputwarning` (which
        # `check_input_warnings` rewrites on every keystroke, and whose
        # docstring says it informs and never blocks) and not `instructions2`
        # (which the transcription tasks own). This one says the opposite: it
        # appears only when something IS blocked.
        self.secondformnotice=p.label(self.wordframe,text='',font='small',
                        row=8,column=0,columnspan=3,sticky='ew')
        # ASK 2 OF 3 (see `second_forms_ready`): clicking into the word field
        # is the moment before the value is needed, so re-open the settings
        # field then — cancellable, and the user can still type.
        # `<Button-1>` ONLY, NEVER `<FocusIn>` (2026-09-28). `getword()` ends
        # with `self.lxenter.focus_set()`, so a FocusIn binding fires on every
        # word load — programmatically, with no user anywhere near it. Two
        # symptoms, one cause, both reported by Kent within a minute:
        #   * the field appeared to open by itself after the first word, which
        #     looked like ask 1 and was ask 2 wearing its coat;
        #   * "clicking off the edit" never returned it to a label, because it
        #     DID close, focus went back to the word entry, and it reopened.
        # A user click is the signal ask 2 wants; focus arriving on its own is
        # not a signal at all.
        self.lxenter.bind('<Button-1>',self._ask_second_forms)
        next.bind_all('<Up>',lambda event: self.backword(nostore=True))
        next.bind_all('<Prior>',lambda event: self.backword(nostore=True))
        next.bind_all('<Down>',lambda event: self.nextword(nostore=True))
        next.bind_all('<Next>',lambda event: self.nextword(nostore=True))
    def updatereturnbind(self):
        """Move to UI?"""
        """ I no longer want users to select words here. They should be 
        immutable at this point, like glosses.
        """
        log.info(_("Updating binding ({state})").format(state=self.state()))
        if self.state() == 'withdrawn':
            self.unbind_all('<Return>')
        else: #only bind to non-withdrawn window
            self.lxenter.bind_all('<Return>',
                                lambda event: self.nextword(nostore=False))
    def set_up_transcription(self):
        pass
    def getword(self):
        """Show one word on the word page.

        BUILD THE PAGE FIRST IF IT IS NOT THERE. `getwords()` is what creates
        `entries`, `wordsframe`, `instructions` and `dirfn`, and it ends by
        calling this — so this method has always assumed those exist. But it
        is also called from OUTSIDE that sequence: `ui_shell.setsensetodo`
        invokes `task.getword()` when the user picks a sense from the status
        line, which can happen before (or without) any page build. Then
        `self.instructions['text']=…` below raised
        `'WordCollectnParsewRecordings' object has no attribute
        'instructions'` — after travelling the whole task↔window bridge
        looking for it (Kent, 2026-09-10).
          Delegating is safe and terminates: `getwords()` assigns
        `instructions` (:810) before it calls back here (:814), so the second
        pass finds it. It also rebuilds `entries`, which is what a caller
        arriving from a sense choice wants anyway.
          This is the third instance of the same shape in two days — an outer
        method's preconditions being assumed by an inner one that other code
        calls directly (see also `sensetodo` and the withdraw-without-reveal
        in `setsensetodo`). Worth reading with
        the bridge-shadowed-attributes item.
        """
        if not hasattr(self,'instructions'):
            log.info("getword: the word page isn't built yet (no "
                     "instructions label), so building it first")
            return self.getwords()
        p = self.lex_ui
        # Was an unconditional `taskchooser.withdraw()# not sure why
        # necessary`. It is not necessary when the user has just gone BACK to
        # the chooser, and hiding it then is how they ended up with no window
        # at all (2026-09-14) — hide_chooser declines in that case.
        if not self.hide_chooser():
            return
        # log.info("sensetodo: {}".format(getattr(self,'sensetodo',None)))
        # log.info("wordframe: {}".format(getattr(self,'wordframe',None)))
        # log.info("index: {}".format(self.index))
        if getattr(self,'sensetodo',None) is not None:
            # log.info("Sense to do: {}".format(self.sensetodo))
            # log.info("self.sensetodo.entry: {}".format(self.sensetodo.formatted(self.analang,self.glosslangs)))
            self.entry=self.sensetodo.entry
            self.sensetodo=None
            try:
                self.index=self.entries.index(self.entry)
            except Exception as e:
                log.info(_("self.entry doesn’t seem to be in entries; OK for now"))
            self.instructions['text']=self.getinstructions() #in case changed
            self.dowordframe()
        elif not self.entries:
            if getattr(self,'dodoneonly',False):
                # done-only tasks (e.g., Parse Already Collected Words): an
                # empty list means nothing has been collected yet — the
                # opposite of "all done".
                text=_("There are no already-collected words to work on "
                "here yet. \nCollect some words first (e.g., through an "
                "“Add Words” task), then come back to this task.")
            else:
                text=_("It looks like you’re done filling out the empty "
                "entries in your database! Congratulations! \nYou can still add words "
                "through the button on the left ({text})."
                "").format(text=self.dobuttonkwargs()['text'])
            self.killwordframe()
            self.instructions['text']=text
            self.instructions.wrap()
            return
        else:
            self.dowordframe()
            self.entry=self.entries[self.index]
        log.info(_("sensetodo: {todo}").format(todo=getattr(self,'sensetodo',None)))
        log.info(_("wordframe: {frame}").format(frame=getattr(self,'wordframe',None)))
        self.prog['text']='({}/{})'.format(self.index+1,self.nentries)
        # log.info("entries: {}".format(self.entries))
        log.info(_("index: {index}").format(index=self.index))
        self.sense=self.entry.sense
        # A5 in-place reload: remember where the user IS, so a reload
        # relaunch resumes here (consumed in getwords; see reload_database).
        self._record_anchor={'guid': getattr(self.entry,'guid',None)}
        glosses={}
        for g in set(self.glosslangs) & set(self.sense.glosses):
            glosses[g]=', '.join(self.sense.formattedgloss(g,quoted=True))
        self.glossesthere=' — '.join([glosses[i] for i in glosses if i])
        # log.info("glosses there: {}".format(self.glossesthere))
        if not self.glossesthere:
            log.info(_("entry {id} doesn’t have glosses; not showing.").format(id=self.entry.get('id')))
            self.dirfn(nostore=True)
        self.glossesline['text']=self.glossesthere
        self.glossesline.wrap()
        url=self.sense.illustrationURI_or_default()
        if hasattr(getattr(self.wordframe,'pic',None),'changeurl'):
            self.wordframe.pic.changeurl(url)
        else:
            self.wordframe.pic=p.image_frame(self.wordframe, url,
                                            pixels=300,
                                            show_none=True,
                                            row=2, column=0,
                                            columnspan=3, sticky='')
        self.updatereturnbind()
        """I don't want this on every ImageFrame, just here"""
        self.wordframe.pic.bindchildren('<ButtonRelease-1>', self.selectimage)
        default=self.sense.textvaluebyftypelang(self.program.params.ftype(),self.analang)
        if not default:
            default=''
        self.var.set(default)
        self.set_up_transcription() #for tasks with it
        if isinstance(self.task,Parse):
            log.info(self.currentformsforuser(entry=self.entry))
            self.updateparseUI()
            if self.cparsetext.get():
                self.parsebutton.bind('<ButtonRelease-1>',
                                        lambda event,
                                        entry=self.entry:self.parse_foreground(
                                        entry=entry))
            else:
                self.parsebutton.unbind('<ButtonRelease-1>')
        self.lxenter.focus_set()
        self.ui.frame.grid_columnconfigure(1,weight=1)
        self.ui.deiconify()
        self.lift()
        self.wordframe.update_idletasks()
    def setcontext(self):
        super().setcontext()
        self.context.menuitem(_("Show Report"),self.show_report)
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.dodone=False
class Parse(Segments):
    """docstring for Parse."""
    invariablesegmentalroots=True #Not used; otherwise, ask, or else just check each
    do_not_show_slices=True
    show_parser_ui=True
    uses_second_forms=True
    # NO WORD-CHECK LINE: PARSE PINS THE CITATION FORM. It pairs the
    # collected `lc` against both second forms per ps, so which form to work
    # on is not the user's to choose here — Kent, 2026-09-17: "this is
    # correct, and likely will remain so."
    #   DECLARED BECAUSE THE COMBOS INHERIT IT. `WordsParse`,
    # `WordCollectnParse` and `WordCollectnParsewRecordings` all take
    # `WordCollection` as well, which sets this True, and `Parse` precedes
    # it in every one of their MROs. Without this line all three drew a
    # chooser offering a form the task would ignore — and on
    # `WordsParse`, "Parse Already Collected Words", it read "Collecting
    # citation forms" (Kent saw it, 2026-09-29).
    #   The second-form FIELD line is unaffected: `makeui` draws that for
    # `whole_word_checks` OR `uses_second_forms`, and Parse needs it.
    whole_word_checks=False
    no_leaderboard=True
    def getgloss(self,ftype=None):
        return ', '.join([', '.join(self.parser.sense.formattedgloss(l,
                                                            ftype=ftype,
                                                            quoted=True))
                        for l in self.glosslangs])
    def userconfirmation(self,*args):
        p = self.lex_ui
        log.info("asking for user confirmation")
        # Return True or False only
        def do(x):
            log.info("doing {}".format(x))
            if hasattr(x, 'get') and hasattr(x, 'set'):
                log.info("Found StringVar: {}".format(x.get()))
                self.fixroot(x.get())
                #keep userresponse.value 'False'
                self.userresponse.rootchange=True
            else:
                #The only True value here should be for "good parse, continue".
                self.userresponse.value=x
            self.l.destroy()
            # log.info("self.l destroyed")
        def enterroot():
            # log.info("Building extra root fields")
            p.label(self.responseframe,
                        text=_("root:"),
                        row=0,column=3,padx=(10,0),sticky='ew')
            roottext = p.string_var(self.responseframe, value=lx)
            self.roottextfield=p.entry_field(self.responseframe,
                                                text=roottext,
                                                row=0,column=4,sticky='ew')
            p.button(self.responseframe,
                        text=_("OK"),
                        command=lambda x=roottext: do(x),
                        row=0,column=5,padx=(10,0),sticky='ew')
            self.roottextfield.bind('<Return>', lambda event,
                                                            x=roottext: do(x))
            # log.info("Extra root fields built")
            # log.info("Waiting (again)")
        def undosf():
            log.info("Running undosf")
            log.info(self.currentformnotice())
            if self.sense.psvalue() == self.nominalps: #unset value
                self.entry.plvalue(self.program.settings.pluralname, value=False)
            elif self.sense.psvalue() == self.verbalps:
                self.entry.fieldvalue(self.program.settings.imperativename,
                                            self.analang, value=False) #unset value
            self.program.db.write()
            log.info(self.currentformnotice())
            do(False)
        level, lx, lc, sf, ps, afxs = args
        if self.ui.exitFlag.istrue():
            return
        w=p.window(self,exit=False)
        w.title(_("Confirm this combination of affixes?"))
        self.userresponse.value=False
        self.userresponse.rootchange=False
        # gloss=self.getgloss()
        # text=_("Parse looks good ({level}):").format(level=self.parser.levels()[level])
        # text+=("\n{} {}"
        #         "\n{} {}"
        #         "\n{} {}: {} ({})"
        #         ).format(#self.parser.levels()[level],
        #                 lc,afxs[0],sf,afxs[1],
        #                 ps,_("root"),lx,gloss,
        #                 )
        glosslc=self.getgloss()
        if ps == self.nominalps:
            ftype='pl'
        elif ps == self.verbalps:
            ftype='imp'
        glosssf=self.getgloss(ftype=ftype)
        self.presentationframe=p.frame(w.frame,row=1,column=0,sticky='ew')
        self.lcframe=p.frame(self.presentationframe,
                                row=0,column=0,
                                padx=10,
                                sticky='ew')
        lcmorphs=list(afxs[0])
        lcmorphs.insert(1,lx)
        self.l=p.label(self.lcframe,
                text='-'.join([i for i in lcmorphs if i]),font='title',
                row=0,column=0)
        url=self.sense.illustrationURI_or_default()
        # citation (singular) side: single image; plural/imperative imagery
        # belongs only on the second-form side
        p.image_frame(self.lcframe, url, show_none=True,
                    row=1, column=0, sticky='')
        p.label(self.lcframe,
                text=glosslc,font='readbig',
                row=2,column=0)
        self.sfframe=p.frame(self.presentationframe,
                                row=0,column=1,
                                padx=10,
                                sticky='ew')
        sfmorphs=list(afxs[1])
        sfmorphs.insert(1,lx)
        p.label(self.sfframe,
                text='-'.join([i for i in sfmorphs if i]),font='title',
                row=0,column=1)
        url=self.sense.illustrationURI_or_default()
        p.image_frame(self.sfframe, url, ftype=ftype, show_none=True,
                    row=1, column=1, sticky='')
        p.label(self.sfframe,
                text=glosssf,font='readbig',
                row=2,column=1)
        self.responseframe=p.frame(w.frame,row=2,column=0,sticky='ew')
        p.button(self.responseframe,
                    text=_("Yes!"),
                    command=lambda x=True: do(x),
                    ipadx=10,
                    row=0,column=0,sticky='nsew')
        p.button(self.responseframe,
                    text=_("No!"),
                    command=lambda x=False: do(x),
                    ipadx=10,
                    row=0,column=1,sticky='nsew')
        self.correctframe=p.frame(self.responseframe,
                                    row=0,column=2,
                                    sticky='ew',padx=(10,0))
        p.button(self.correctframe,
                    text=_("wrong root!"),
                    command=enterroot,
                    row=0,column=0,sticky='ew')
        p.button(self.correctframe,
                    text=_("wrong {field}!").format(field=self.secondformfield[self.sense.psvalue()]),
                    command=undosf,
                    row=1,column=0,sticky='ew')
        self.noticeframe=p.frame(w.frame,row=3,column=0)
        t=_("This parse looks good ({level})\n").format(level=self.parser.levels()[level])
        p.label(self.noticeframe,text=t+self.currentformnotice(),
                    font='small',justify='l',
                    row=0,column=0)
        if self.ui.iswaiting():
            # log.info("Window almost built; unpausing")
            self.ui.waitpause()
        # log.info("exit flag for w({}):{}; self({}):{}"
        #         "".format(w,w.exitFlag,self,self.exitFlag))
        # log.info("Window built; waiting")
        w.wait_window(self.l) #canary on label, not window
        if w.exitFlag.istrue():
            # log.info("Exited parse! (self.userresponse.value:{})"
            #         "".format(self.userresponse.value))
            self.ui.waitdone()
            self.exited=True
        else:
            # log.info("Didn't exit parse! (self.userresponse.value:{})"
            #         "".format(self.userresponse.value))
            # w.on_quit()
            w.destroy()
            if self.ui.iswaiting():
                self.ui.waitunpause()
            if self.userresponse.rootchange:
                self.trythreeforms() #kick this back up a level
            else:
                # log.info("User responded {}".format(self.userresponse.value))
                return self.userresponse.value
    def selectsffromlist(self,l):
        p = self.lex_ui
        def formattuple(l):
            pfx,sfx=l[-1]
            root=l[2]
            return '-'.join([i for i in [pfx,root,sfx] if i])
        # log.info("Selecting from option list: {}".format(l))
        if self.ui.exitFlag.istrue():
            return
        if self.ui.iswaiting():
            self.ui.waitpause()
        cands={ps:[(i,formattuple(i)) for i in l if i[1] == ps
                        if len(i[-1]) == 2] #each must have (only) pfx and sfx
                for ps in [self.nominalps, self.verbalps]}
        other={self.nominalps:'ON', self.verbalps:'OV'}
        ftypes={self.nominalps:'pl', self.verbalps:'imp'}
        # One ps at a time: the ps with the most analytical possibilities
        # is offered first; ties (including no possibilities either way)
        # offer the noun first (stable sort keeps the list order).
        order=sorted([self.nominalps, self.verbalps],
                        key=lambda ps:-len(cands[ps]))
        for ps in order:
            if self.ui.exitFlag.istrue():
                break
            sfname=self.secondformfield[ps]
            w=p.window(self)
            w.title(_("Select second form"))
            t=p.label(w.frame,
                        text=_("What is the {sfname} of \n‘{lc}’ ({gloss})?"
                            "").format(
                            sfname=sfname,
                            lc=self.parser.entry.lcvalue(),
                            gloss=self.getgloss()
                                    ),
                        font='title',
                        row=0,column=0,columnspan=2)
            t.wrap()
            url=self.sense.illustrationURI_or_default()
            p.image_frame(w.frame, url, ftype=ftypes[ps], show_none=True,
                        row=1, column=0, sticky='')
            opts=cands[ps]+[(other[ps],
                        _("Other {field}").format(field=sfname))]
            p.scrolling_button_frame(w.frame, optionlist=opts, window=t,
                                        command=self.parser.dooneformparse,
                                        row=2, column=0)
            p.button(w.frame, text=_("Not a {ps}").format(ps=ps),
                            cmd=t.destroy, #decline: move on to the next ps
                            row=1, column=1, sticky='ns')
            p.label(w.frame,text=self.currentformnotice(),
                        font='small',justify='l',
                        row=3,column=0,columnspan=2)
            w.wait_window(t)
            if w.exitFlag.istrue():
                self.exited=True
            w.destroy()
            if self.exited or self.done() or self.parser.sense.psvalue():
                break #selected a parse, or an 'Other' (typed form follows)
        else: #declined every ps: count askparsed; evaluated and moving on
            self.parsecatalog.addneither(self.parser.sense.id)
            #don't leave 'neither' with ps indication
            self.parser.sense.rmpsnode()
            # self.parser.rmpssubclassnode() #leave this for posterity?
        if self.ui.iswaiting():
            self.ui.waitunpause()
    def asksegmentsnops(self):
        #no analytical possibilities to go on here: offer the noun first
        for ps in [self.nominalps, self.verbalps]:
            r=self.asksegments(ps=ps)
            if r is None or self.exited: #form given (or exited): done;
                break                    #r=1 (not this ps): ask the next ps
    def asksegmentsotherps(self):
        pss=[i for i in [self.nominalps, self.verbalps]
                    if i != self.parser.sense.psvalue()]
        for ps in pss:
            self.asksegments(ps=ps)
    def updateparseUI(self):
        self.cparsetext.set(self.currentformsforuser(entry=self.entry))
    def currentformsforuser(self,entry=None):
        if entry is not None:
            self.parser.entry=entry
            self.parser.sense=entry.sense
        lx,lc,pl,imp = self.parser.texts()
        if lx:
            return _("{root}: {forms} ({ps}), {sfname}: {forms2}"
                ).format(root=_("Root"),
                        forms=lx,
                        forms2=''.join([i for i in [pl,imp] if i]),
                        ps=self.parser.sense.psvalue(),
                        sfname=self.secondformfield[self.nominalps] if pl
                        else self.secondformfield[self.verbalps]
                        )
        if lc and (pl or imp):
            return _("Citation: {citation}, {sfname}: {forms}"
                ).format(citation=lc,
                        forms=''.join([i for i in [pl,imp] if i]),
                        # root=_("root"),
                        # ps=self.parser.sense.psvalue(),
                        sfname=self.secondformfield[self.nominalps] if pl
                        else self.secondformfield[self.verbalps]
                        )
        if lc:
            return _("Citation: {citation}").format(citation=lc)
        else:
            return ""
    def currentformnotice(self):
        lx, lc, pl, imp = self.parser.texts()
        return _("currently: ")+("{lx} ({ps} {root}), {lc}, {pl} ({pl_name}), {imp} ({imp_name})"
                ).format(lx=lx, lc=lc, pl=pl, imp=imp,
                        root=_("root"),
                        ps=self.parser.sense.psvalue(),
                        pl_name=self.secondformfield[self.nominalps],
                        imp_name=self.secondformfield[self.verbalps]
                        )
    def asksegments(self,ps=None):
        p = self.lex_ui
        def do(event=None):
            self.parser.sense.psvalue(ps)
            if ps == self.nominalps:
                # tag='pl'
                fn=self.parser.entry.plvalue
            elif ps == self.verbalps:
                # tag='imp'
                fn=self.parser.entry.impvalue
            fn(self.secondformfield[ps],segments.get())
            b.destroy()
        def next(event=None):
            segments.set("")
            b.destroy()
        if self.ui.exitFlag.istrue():
            return
        if not ps:
            return self.asksegmentsnops() #was bare: NameError (2026-10-14)
        log.info("asking for second form segments for '{}' ps: {} ({}; {})"
                "".format(self.parser.entry.lcvalue(),
                            ps,self.parser.sense.id,
                            self.parsecatalog.parsen()))
        sfname=self.secondformfield[ps]
        if self.ui.iswaiting():
            self.ui.waitpause()
        w=p.window(self)
        w.title(_("Type second form"))
        l=p.label(w.frame,
                text=_("What {sfname} form goes with ‘{lc}’ ({gloss})?"
                    "").format(sfname=sfname,
                            lc=self.parser.entry.lcvalue(),
                            gloss=self.getgloss()),
                font='title',
                row=0,column=0,columnspan=2)
        l.wrap()
        if ps == self.nominalps:
            ftype='pl'
        elif ps == self.verbalps:
            ftype='imp'
        url=self.parser.sense.illustrationURI_or_default()
        p.image_frame(w.frame, url, ftype=ftype, show_none=True,
                        row=0, column=2)
        segments=p.string_var()
        segments.set(self.parser.entry.lcvalue())
        e=p.entry_field(w.frame,text=segments,
                        row=2,column=0)
        b=p.button(w.frame,text=_("OK"),cmd=do,
                        row=3,column=0, sticky='e')
        p.button(w.frame,text=_("Not a {ps}").format(ps=ps),cmd=next,
                        row=3,column=1, sticky='e')
        p.label(w.frame,text=self.currentformnotice(),
                    font='small',justify='l',
                    row=4,column=0,columnspan=2)
        e.focus_set()
        e.bind('<Return>',do)
        w.wait_window(b)
        if w.exitFlag.istrue():
            self.exited=True
        if self.ui.iswaiting():
            self.ui.waitunpause()
        segments_ok=bool(segments.get())
        w.destroy()
        if not segments_ok:
            return 1
        elif not self.exited:
            self.trytwoforms()
    def done(self):
        lx, lc, pl, imp = self.parser.texts()
        ps=self.parser.sense.psvalue()
        log.info("Currently working with lx: {}, lc: {}, pl: {}, imp: {}, ps: "
                "{}".format(lx,lc,pl,imp,ps))
        log.info("Done: {}".format(bool(lx)&bool(lc)&(
                                    bool(pl)|bool(imp))&
                                    bool(ps)))
        return bool(lx)&bool(lc)&(bool(pl)|bool(imp))&bool(ps)
    def tryoneform(self):
        log.info("Asking for second form selected (parse w/one form)")
        r=self.parser.oneform()
        # log.info("r: {}".format(r))
        # log.info("psvalue: {}".format(self.parser.sense.psvalue()))
        if r:
            self.selectsffromlist(r)
            log.info("Done selecting from {}".format(r))
        #User responding "neither noun nor verb" gives no psvalue, so stop here.
        if not self.exited and not self.done() and self.parser.sense.psvalue():
            self.tryaskform()
    def trytwoforms(self):
        log.info("Trying for parse with two forms")
        r=self.parser.twoforms()
        # return level, lx, lc, sf, self.ps, afxs #from self.parser.twoforms
        if not r:
            log.info("Auto parsed {} with two forms".format(self.sense.id))
            return
        elif isinstance(r,tuple) and self.userconfirmation(*r):
            self.parser.doparsetolx(r[1],*r[4:]) #pass root, too
        elif not isinstance(r,tuple) and r > 1:
            log.info("I need to figure out what to do with suppletive forms!")
            return
        if (not self.exited and
            not self.done() and
            # rootchange kicks back, so just finish here on rootchange:
            not self.userresponse.rootchange):
            self.tryoneform()
    def trythreeforms(self):
        log.info("Trying for parse with three forms")
        r=self.parser.threeforms()
        #This gives r= tuple to check, or 1 if skipped. no UI = no self.exit set
        # log.info("reponse: {} ({})".format(r,type(r)))
        if not r:
            log.info("Auto parsed {} with three forms (returned {})"
                    "".format(self.sense.id,r))
            return
        elif isinstance(r,tuple) and self.userconfirmation(*r):
                # return level, lx, lc, sf, self.ps, afxs #from self.parser.threeforms
            log.info("Confirmed parsing of '{}' root from '{}' and '{}' as {}"
                        "".format(*r[1:5]))
            log.info("adding {} affix set {}".format(*r[4:]))
            self.parser.addaffixset(*r[4:])#self.ps,afxs)
            # Serialise before it reaches the LIFT layer — see parser.doparsetolx,
            # the other writer of this trait.
            self.parser.sense.pssubclassvalue(affixset_to_str(r[-1]))
            return
        else:
            log.info(f"No parse (trythreeforms).")
        log.info(f"{self.exited=}")
        log.info(f"{self.done()=}")
        log.info(f"{self.userresponse.rootchange=}")
        if (not self.exited and
            not self.done() and
            # rootchange kicks back, so just finish here on rootchange:
            not self.userresponse.rootchange):
            self.trytwoforms()
        log.info("Finished trying three forms")
    def fixroot(self,root):
        log.info("Fixing Root {} > {}".format(
                            self.parser.entry.lxvalue(),
                            root))
        self.parser.entry.lxvalue(root) #setting
        self.updateparseUI()
    def parse_foreground(self,**kwargs):
        self.ui.withdraw()
        self.updatereturnbind()
        self.userresponse.rootchange=False #reset for each root
        # finally: the reveal was straight-line code, so ANY exception out of
        # parse()/updateparseUI() left the task window withdrawn and the user with
        # no window — the traceback goes to the log, the user gets a blank screen.
        # A withdraw whose deiconify is not in a finally is a producer of this
        # item's symptom no matter which window it is.
        try:
            self.parse(**kwargs)
            self.updateparseUI()
        finally:
            if self.ui.iswaiting():
                self.ui.waitdone()
            if self.winfo_exists():
                self.ui.deiconify()
                self.updatereturnbind()
    def parse(self,**kwargs):
        # These functions return nothing when the parse goes through, 1 when
        # not done. If the user exits, self.exited is set
        self.exited=False
        r=True #i.e., do the next fn
        if not kwargs:
            kwargs={
                'sense':self.sense
                }
        self.parser.parseentry(**kwargs) #sets entry, sense, and sense.id for parser
        texts=self.parser.texts()
        log.info("lx: {}, lc: {}, pl: {}, imp: {}".format(*texts))
        lc=texts[1]
        if lc and any(c.isspace() for c in lc):
            # Multiword citation forms don't parse into prefixes and
            # suffixes, and we aren't going to use them anyway — skip
            # the whole ladder and move on to the next word.
            log.info("Citation form ‘{}’ contains a space; not parsing."
                        "".format(lc))
            return
        if min(self.parser.auto, self.parser.ask) <= 4:# and not badps:
            r=self.trythreeforms() #other functions will be triggered from here.
        else:
            log.info("Not parsing; auto: {}, ask: {}".format(self.parser.auto,
                                                            self.parser.ask))
        # badps is OK here, but don't do twoforms if threeforms worked
            # log.info("trytwoforms returned {}".format(r))
            # log.info("tryoneform returned {}".format(r))
            # log.info("Asking for second form typed")
    def tryaskform(self):
        try:
            r=self.asksegments(ps=self.parser.sense.psvalue())
            if r == 1:
                r=self.asksegmentsotherps()
                assert r != 1
        except Exception as e:
            log.info("Exeption: {}".format(e))
            self.asksegmentsnops()
        if not self.exited:
            self.submitparse()
    def submitparse(self):
        try:
            self.parsecatalog.addparsed(self.sense.id)
        except Exception as e: #upgrade to this
            log.error("Exception submitting parse (do I need access to entry "
                        "for entry.sense.id?): {}".format(e))
            raise e
        self.maybewrite()
    def initsensetodo(self):
        try:
            r=self.sensetodo
            self.sensetodo=None
        except AttributeError:
            if hasattr(self,'sensetodo'):
                log.info("self.sensetodo: {}".format(self.sensetodo.id))
            r=self.sensetodo=None
        if r:
            return [r] #only return this once.
        else:
            return [] #list, either way
    def sensestoparse(self,senses=None,all=False,n=-1): #n/limit=-1#1000
        s=self.initsensetodo()# This returns and resets
        if s:
            return s
        if not senses:
            senses=self.program.db.senses[:n]
        if all:
            return senses #if provided, assume all
        else:
            try:
                return set(senses)-set(self.parsecatalog.parsed)
            except AttributeError:
                return set(senses)
    def getparses(self,**kwargs):
        """Generator: parses senses, yields 0-100 progress."""
        log.info("parses already tried: {}".format(self.parsecatalog.parsen()))
        senses=self.sensestoparse(**kwargs)
        todo=len(senses)
        for n,self.sense in enumerate(senses):
            self.parse() #this can add to lists
            if self.exited:
                break
            yield n * 100 // max(todo,1)
        self.parsecatalog.report()
    def nextparserasklevel(self):
        auto=self.parser.auto
        ask=self.parser.ask
        if ask:
            ask-=1 #start a new level with user confirmations
        log.info("Moving to parser levels auto: {} ask: {}".format(auto,ask))
        self.parser.setlevels(auto=auto,ask=ask)
    def nextparserautolevel(self):
        auto=self.parser.auto
        ask=self.parser.ask
        if auto:
            auto-=1 #catch up automation (stop asking at this level)
        log.info("Moving to parser levels auto: {} ask: {}".format(auto,ask))
        self.parser.setlevels(auto=auto,ask=ask)
    def initparsecatalog(self):
        # like if there is a bad affix making bad autoparses...
        self.pss=self.program.db.pss
        self.program.parsecatalog=parser.Catalog(self)
        collector=parser.AffixCollector(self.program.parsecatalog,
                                        self.program.db)
        if self.loadfromlift:
            import time as _time
            _t0=_time.perf_counter()
            _yields=_reports=0
            _last=None
            with self.ui.waiting(_("Loading Affixes")):
                # for i in collector.do():
                for i in collector.getfromlift():
                    _yields+=1
                    # log.info("Progress: {}".format(i))
                    # THE DIESELING LOOP, and where the check belongs. Kent,
                    # 2026-09-14: "the answer here may be more of a check the
                    # catalog to not return to a window that just isn't
                    # there." This loop is slow enough that the user can
                    # click Tasks part way through, and `waiting()` +
                    # `waitprogress` drain the event loop, so the click is
                    # serviced HERE — gettask() quits this task and the loop
                    # carries on reporting progress to a window that has been
                    # destroyed. waitprogress tolerates that silently (it
                    # returns on a missing wait window), so nothing stopped:
                    # the catalog ran to completion and only then tried to
                    # build a page, which is where the crash surfaced.
                    if not self._window_is_there():
                        log.info("affix catalog: the window closed part way "
                                 "through loading (at %s%%); stopping rather "
                                 "than finishing into a window that is no "
                                 "longer there",i)
                        return
                    # ONLY WHEN THE NUMBER CHANGES. `getfromlift` yields once
                    # per inflection-class trait — one per sense per ps — and
                    # the value is an integer percentage, so most calls set
                    # the bar to what it already says. Same shape as the
                    # `print()` per yield removed from that loop on
                    # 2026-09-16, one layer up. Kent reports not seeing the
                    # "Loading Affixes" wait in practice, in which case these
                    # were cheap no-ops and this changes nothing — which is
                    # why the counters below exist rather than a conclusion.
                    if i != _last:
                        _last=i
                        _reports+=1
                        self.waitprogress(i)
                self.program.parsecatalog.report()
            # MEASURE, DO NOT THEORISE (the sound-card-probe item
            # plan 1). This is the wait Kent describes as "can take awhile",
            # and nothing has ever timed it. Three numbers, because they
            # separate three different problems: total time says whether it is
            # worth attacking at all; the yield count says whether the cost
            # scales with the lexicon; and reports-vs-yields says how much of
            # it was progress reporting rather than work.
            log.info("affix catalog loaded in %.2fs (%s yields, %s progress "
                     "reports, %s parts of speech)",
                     _time.perf_counter()-_t0,_yields,_reports,
                     len(getattr(self,'pss',()) or ()))
    def showwhenready(self):
        """Deiconify the parser UI once the status window exists.

        Split in two on 2026-09-14. One `try` around both the readiness test
        and the show meant a FAILED deiconify was read as "not ready yet" and
        retried: 100 tries at 100ms of "self.status not found", none of it
        about self.status. It also kept retrying after the user had closed
        the task — the work-outliving-its-window class — so it checks that
        too, and says which of the three things happened.
        """
        if not self._window_is_there():
            log.info("parser UI: the window closed before self.status "
                     "appeared; not showing it")
            return
        try:
            ready = bool(self.status.winfo_exists())
            why = None
        except Exception as e:
            ready = False
            why = e
        if ready:
            log.info("self.status found; showing parser UI")
            try:
                self.ui.deiconify()
            except Exception as e:
                log.error("self.status is there but the parser UI would not "
                          "show: %r",e)
            return
        self.ready_waits=getattr(self,'ready_waits',0)+1
        if self.ready_waits >= self.try_times:
            log.error("self.status not found after {} tries @ {}ms; giving up"
                    "".format(self.try_times,self.try_each_ms))
            return
        # Only the first wait is worth a line at info; the rest would be the
        # same line up to 99 more times.
        log.log(20 if self.ready_waits == 1 else 3,
                "self.status not found (%r); waiting %sms before showing "
                "parser UI",why,self.try_each_ms)
        try:
            self.after(self.try_each_ms,self.showwhenready)
        except Exception as e:
            log.error("cannot schedule the next parser-UI check; giving up "
                      "after %s tries: %r",self.ready_waits,e)
    def storethisword(self):
        from utilities.encodings import strip_diacritics
        v=strip_diacritics(self.var.get())
        if v != self.var.get():
            log.info("Stripping typed diacritics for storage: {} > {}"
                        "".format(self.var.get(),v))
            self.var.set(v) #show what will be stored
        log.info(_("Parse trying to store {value} ({type})").format(value=v,type=self.program.params.ftype()))
        try:
            assert v
            self.entry.fields[self.program.params.ftype()].textvaluebylang(self.analang,v)
            if not self.done():
                self.parse_foreground(entry=self.entry)
            self.maybewrite() #only if above is successful
            self.updateparseUI()
            log.info(f"Storing word: {self.sense.id} ({self.analang}:{v})")
        except AssertionError as e:
            log.info(f"Not storing empty value (Parse): {e} {self.var=} "
                    f"{type(self.var)=}")
        except AttributeError as e:
            log.info(f"Not storing word (Parse): {e}")
        except Exception as e:
            log.info(f"Exception storing word (Parse): {e}")
    # `waitforOKsecondfields` DELETED 2026-09-29, and deleting it is what
    # closes the bare-`after`-NameError item. It called a bare
    # `after(...)`, which this module does not define or import — verified:
    # the only wildcard import is `utilities.utilities`, which has no
    # `after` — so it would have raised NameError on its first iteration.
    # Nothing but itself ever called it, so that never happened.
    #   It was also a busy-wait spelling of what plan 4 now does properly:
    # `Segments.second_forms_ready` asks, and the field's own commit hook
    # resumes the work. See the second-form flags audit plan 7.
    def __init__(self, **kwargs): #frame, filename=None
        # TIMED IN PHASES, because the page waits on ALL of this and not only
        # on the part that looks slow
        # (the sound-card-probe item).
        # Kent, 2026-09-28, when told the engine build was not the suspect:
        # *"but the page doesn't finish loading and show the first word until
        # it is finished being built."* Quite right — what matters is what the
        # user waits for, not which line I find interesting. So measure the
        # whole span and let the numbers apportion it.
        import time as _time
        _t=_time.perf_counter
        _t0=_t()
        self.byslice=False
        self.initsensetodo()
        super().__init__(**kwargs)
        _t_super=_t()
        self.secondformfield=self.program.settings.secondformfield
        self.nominalps=self.program.settings.nominalps
        self.verbalps=self.program.settings.verbalps
        self.loadfromlift=True
        if not hasattr(self.program,'parsecatalog'):
            self.initparsecatalog()
        self.parsecatalog=self.program.parsecatalog
        _t_catalog=_t()
        # else:
        if not hasattr(self.program,'parser'):
            self.program.parser=parser.Engine(self.parsecatalog,self)
        _t_engine=_t()
        # Read as "of the wait before the first word, how much was each".
        # `super()` builds the task and its window; `catalog` is the affix
        # sweep of the LIFT file; `engine` should be ~0 (setlevels plus four
        # attribute reads) and is timed anyway, because that is the claim
        # being checked rather than assumed.
        log.info("Parse.__init__ phases: super %.2fs, catalog %.2fs, "
                 "engine %.4fs, total %.2fs",
                 _t_super-_t0, _t_catalog-_t_super,
                 _t_engine-_t_catalog, _t_engine-_t0)
        #     self.parser=self.program.parser
        # else:
        #     self.parser=
        self.parser=self.program.parser
            #These should come from settings
        self.parser.autolevel(5) #no auto
        self.parser.asklevel(0)
        # PARSE WORKS ON CITATION FORMS, and says so through
        # `works_on_ftype='lc'` on the task class rather than writing the
        # global from a mixin's `__init__` (2026-09-29). It inherits the
        # TaskBase default, so there is nothing to declare.
        #   The old line carried "Is this always correct?" and a commented
        # `'lx'` alternative — "I think once we parse, we want this". Kent
        # settled the first, 2026-09-17: "this is correct, and likely will
        # remain so." The `lx` thought is not lost; it belongs to whatever
        # runs AFTER a parse, not to the parse.
        # self.nodetag='citation'
        # dodone/dodoneonly are deliberately NOT set here: the Add-and-Parse
        # collection variants must present the SAME full wordlist as the plain
        # collection tasks (Segments defaults: all entries, in db order).
        # Setting dodoneonly=True here made a fresh project's Add-and-Parse
        # list EMPTY (0 collected words) and falsely congratulate "all done".
        # Tasks that really want only-already-collected words (WordsParse,
        # ParseSlice) set dodoneonly=True in their own __init__.
        self.checkeach=False #don't confirm each word (default)
        self.userresponse=Object(rootchange=False,value=False)
        p = self.lex_ui
        self.cparsetext=p.string_var() #store UI parse info here
        self.try_each_ms=100
        self.try_times=100
        self.showwhenready()
class Tone(Senses):
    """This keeps stuff used for Tone checks."""
    """This may want to depend on a new class Examples, since it's
    examples that have tone values, not senses."""
    """Is this a valid and consistent distinction, or should those 
    methods just show here? if there is a 1:1 relationship
    Segments:Senses
    Tone:examples
    then they should be collapsed.
    """
    def makeanalysis(self,**kwargs):
        """was, now iterable, for multiple reports at a time:"""
        if not hasattr(self,'analysis'):
            self.analysis=Analysis(self.program, **kwargs)
        else:
            self.analysis.setslice(**kwargs)
    def checkforsensestosort(self,cvt=None,ps=None,profile=None,check=None):
        """This method just asks if any sense in the given slice is unsorted.
        It stops when it finds the first one."""
        """use if sorting sense lists aren't needed"""
        """This is redundant with updatesortingstatus()"""
        if cvt is None:
            cvt=self.program.slices.cvt()
        if ps is None:
            ps=self.program.slices.ps()
        if profile is None:
            profile=self.program.slices.profile()
        if check is None:
            check=self.program.slices.check()
        senses=self.program.slices.senses(ps=ps,profile=profile)
        vts=False
        for sense in senses:
            # UNSORTED = no tone value at this frame. Was
            # `tonevaluebyframe(self,frame)`: an undefined name, and the test
            # was inverted against the docstring (2026-10-14).
            if not sense.tonevaluebyframe(check):
                vts=True
                break #This is just a True/False for the group, not lists
        self.program.status.dictcheck(cvt=cvt,ps=ps,profile=profile,check=check)
        self.program.status.tosort(vts,cvt=cvt,ps=ps,profile=profile,check=check)
    def settonevariablesiterable(self,cvt='T',ps=None,profile=None,check=None):
        """This is currently called in iteration, but doesn't refresh groups,
        so it probably isn't useful anymore."""
        self.checkforsensestosort(cvt=cvt,ps=ps,profile=profile,check=check)
    def settonevariables(self):
        """This is currently called before sorting. This is a waste, if you're
        not going to sort afterwards –unless you need the groups."""
        self.updatesortingstatus() #this gets groups, too
    def addframe(self,**kwargs):
        from tasks.tasks import ToneFrameDrafter #local: backend can't import tasks at module level
        if 'window' in kwargs:
            kwargs['window'].destroy() #in any case; if fails, try again.
        # The task window is hidden for the drafter's sake, and ONLY
        # ToneFrameDrafter.submit puts it back (tasks.py, self.task.deiconify()).
        # So abandoning the drafter — closing it, or exiting before it opens —
        # left the app with no window at all, reachable straight from the
        # ‘Add Tone frame’ menu item. Restore it on every exit path; if the
        # caller is about to open a run window (aframe → runcheck) that withdraws
        # it again, which is a flash, not a hang.
        self.ui.withdraw()
        try:
            t=ToneFrameDrafter(self)
            if not t.exitFlag.istrue():
                self.ui.wait_window(t)
        finally:
            if not self.ui.exitFlag.istrue():
                self.ui.deiconify()
    def aframe(self):
        self.ui.runwindow.on_quit()
        self.addframe()
        self.addwindow.wait_window(self.addwindow)
        self.runcheck()
    def presortgroups(self):
        #simpler than calling and uncalling..…
        pass
    def updateformtoannotations(self,*args,**kwargs):
        #simpler than calling and uncalling..…
        pass
    def setitemgroup(self,item,check,group,**kwargs):
        """ftype should be set at the beginning of work and not changed often,
        so shouldn't need to be specified here
        """
        # """here kwargs should include framed, if you want this to update the
        # form information in the example"""
        ps=item.psvalue()
        # log.info("Setting tone sort group")
        # if not ftype:
        #     log.error("No field type!")
        #     return
        try:
            """Fine if check isn't there; will be caught with exception"""
            # providing both ftype and frame isn't necessary, but allows check
            # that they align:
            assert check in item.examples
            # THE FRAME'S FORM, NOT THE GLOBAL ONE (Kent, 2026-10-12: "make
            # everything write the location.ftype"). A tone location is built
            # on one form for good; newexample already formats from it, and
            # this rewrite of an existing example used params.ftype(), so a
            # plural frame sorted under the citation-form setting overwrote
            # its plural examples with citation forms.
            frame=self.program.toneframes[ps][check]
            # A CODE, NOT THE FIELD NAME, and NO KeyError PAST THIS POINT: a
            # KeyError below falls into the new-example branch, which refuses
            # an example that exists, so the group was never written. The
            # drafter stores 'Plural' where `ftypes` is keyed 'pl', and a
            # sense with no such form has no key at all (audit, 2026-10-12).
            # The frame's own field, exactly (see Sense.nodebyftype): not a
            # mapped code, which could name a different plural field.
            ftype=frame.get('field') or 'lc'
            f=item.formattedform(self.analang,ftype,frame)
            # log.info("Setting form to {}".format(f))
            if f: #a sense without that form keeps the text it has
                item.examples[check].textvaluebylang(
                                    lang=self.analang,
                                    value=f)
            log.info("Setting tone sort group to '{}'".format(group))
            item.examples[check].tonevalue(group)
            # The third set is the languages this sense HAS GLOSSES in. It was
            # the word-form node (no language keys), so the intersection was
            # always empty and a re-sort never refreshed a translation
            # (2026-10-13).
            for g in (set(self.glosslangs)& #selected
                        set(self.program.toneframes[ps][check])& #defined
                        set(item.glosses or {})): # glossed in the lexicon
                # frame BY KEYWORD: positionally it landed in the ftype slot
                # (hidden while this loop never ran).
                for f in item.formattedgloss(g,
                                    frame=self.program.toneframes[ps][check])[:1]:
                    # log.info("Setting {} translation to {}".format(g,f))
                    item.examples[check].translationvalue(g,f)
            item.examples[check].lastAZTsort()
        except (KeyError,AssertionError) as e:
            # log.info(f"Adding a new example to store '{check}' values ({e})")
            item.newexample(check,
                            self.program.toneframes[ps][check],
                            self.analang,
                            self.glosslangs,
                            group)
        # log.info("Done setting tone sort group")
    def getsensesinUFgroup(self,group):
        return [
                i for i in self.program.db.senses
                if i.ufgroup() == group #join/rename, else draft (D3)
                ]
    def getsensesingroup(self,check,group):
        return [
                i for i in self.program.db.senses
                if i.tonevaluebyframe(check) == str(group) #str: see Segments variant
                ]
    def getitemgroup(self,item,check):
        """This works without ftype, as each frame only has one"""
        return item.tonevaluebyframe(check)
    def getUFgroupofsense(self,sense):
        return sense.ufgroup() #join/rename, else draft (D3)
    def name_new_glyphs(self):
        pass
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        # if program is not None:
        #     self.program=program
class Syllables(Senses):
    """Cyclical syllable sort (see the sort-syllables design). FOUR checks:
    three primitive sorts on the WHOLE wordlist — '#_' (word-initial C/V),
    '_#' (word-final C/V), 'syls' (syllable count) — whose outcomes compose into
    a Beg+count+End **profile class** (the 'S' slice, DERIVED from the three
    primitives — not a sorted group-of-groups); then the whole-word profile sort
    for the current word-form (the ftype: lc/lx/pl/imp) WITHIN each profile class.
    All four live on the annotation channel (like segments); the
    surface form is never rewritten. Used before Segments in the MRO so these
    overrides win while Segments supplies shared helpers.

    Primitives are seeded by orthography from the computed profile (the user then
    judges by ear). The profile annotation is named by the ftype; the three
    primitives by their check code."""
    # `<unset>` IS LEGAL HERE AND THE LINE IS STILL WANTED — the one place
    # the audit found the display question genuinely separate from the
    # needs-it question. The lc check runs with no second-form field at all;
    # a pl or imp check only EXISTS once one is named, so this line is how
    # the user makes that check available (Kent, 2026-09-17: "SortS is
    # actually a good use case for 'show': <unset> in UI is legal … so
    # people can continue without having set those values, but should be
    # able to see and set them"). Reaches `SortSyllables` through this
    # class. Plan 1 of the second-form flags audit.
    whole_word_checks=True
    def updateformtoannotations(self,*args,**kwargs):
        pass  # never rewrite the surface form
    def name_new_glyphs(self):
        pass  # no glyph phase
    # --- annotation channel (mirrors Segments; kept here so the 'S' routing in
    #     updatesortingstatus/getexamples stays pointed at Syllables) ---
    def getitemgroup(self,item,check):
        return item.annotationvaluebyftypelang(self.program.params.ftype(),self.analang,check)
    def setitemgroup(self,item,check,group,**kwargs):
        item.annotationvaluebyftypelang(self.program.params.ftype(),self.analang,check,group)
    def getsensesingroup(self,check,group):
        return [i for i in self.program.db.senses
                if i.annotationvaluebyftypelang(self.program.params.ftype(),self.analang,check)
                    ==str(group)] #str: see Segments variant
    # --- the three primitives: canonical impl is on params (also reached off-task
    #     by the board-render rebuild); these delegate so existing self._word_*/
    #     _syllable_count callers (presortgroups, etc.) stay unchanged ---
    def _word_initial(self,profile):
        return self.program.params.word_initial(profile)
    def _word_final(self,profile):
        return self.program.params.word_final(profile)
    def _syllable_count(self,profile):
        return self.program.params.syllable_count(profile)
    def profile_class(self,sense,**kwargs):
        """The 'S' slice = Beg+count+End profile class, composed on the fly from
        the three primitive annotations. Delegates to params (the single source of
        the profile-class format). Returns e.g. 'C2V', or None if not all set."""
        return self.program.params.profile_class_of_sense(sense,ftype=self.program.params.ftype())
    def presortgroups(self,**kwargs):
        """Seed each word's four attributes by orthography so the obvious
        bucketing is pre-done; the user then verifies each (by ear) and fixes
        strays via the escape hatch. Idempotent: only FILLS attributes that are
        missing (a word with no word-initial annotation yet is unbucketed), so
        confirmed/corrected values are preserved and re-running just fills gaps —
        no early-return guard, which lets a word a prior presort skipped (e.g.
        an un-analyzable form) get bucketed on the next run. Generator 0–100."""
        ftype=self.program.params.ftype()
        analang=self.analang
        # PREP is wordlist-wide: the three primitives (#C/C#/syls) are
        # ps-INDEPENDENT form facts, so seed EVERY word, not just the current ps.
        # ps re-enters only downstream as the (profile × ps) segmental slice.
        senses=self.program.db.senses
        n=max(len(senses),1)
        # Per-sense seeding is the shared params.seed_sense_primitives rule (also
        # run at LIFT load), so the two paths can't drift. Tally what it did.
        tally={'seeded':0,'edges':0,'defaulted':0,'syls':0,'backfilled':0}
        for i,sense in enumerate(senses):
            tag=self.program.params.seed_sense_primitives(sense,ftype,analang)
            if tag in tally:
                tally[tag]+=1
            yield i*100//n
        log.info("Presort (wordlist-wide): total=%d seeded=%d edges-from-form=%d "
                "defaulted→#_=C=%d syls-backfilled=%d other-backfilled=%d", n,
                tally['seeded'], tally['edges'], tally['defaulted'],
                tally['syls'], tally['backfilled'])
        if tally['backfilled']:
            log.info("Presort: filled a missing primitive on %d already-bucketed "
                    "word(s) — most likely _# on a word that had #_ and syls "
                    "(the 'mʌchete' shape). They re-enter their check.",
                    tally['backfilled'])
        if tally['syls']:
            log.info("Presort: backfilled syls for %d already-bucketed word(s) "
                    "that had #_/_# but no syllable count — they re-enter the "
                    "syls check.", tally['syls'])
        if tally['edges']:
            log.info(_("{n} word(s) had no readable syllable profile; their "
                    "word-initial/word-final values were read from the "
                    "spelling instead, and they still need a syllable count."
                    ).format(n=tally['edges']))
        if tally['defaulted']:
            log.info(_("{n} word(s) couldn’t be auto-analyzed at all (nothing in "
                    "the spelling matched a known segment); defaulted "
                    "word-initial AND word-final to consonant. Review the "
                    "consonant groups for outliers.").format(n=tally['defaulted']))
        self.program.status.presorted(True)
        self.program.status.store()
        self.maybewrite()
        yield 100
    def __init__(self, **kwargs):
        super().__init__(**kwargs)

