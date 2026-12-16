# coding=UTF-8
import sys
import collections
import re
import datetime
import time
from utilities.utilities import *
from utilities import file, logsetup, htmlfns
from io_put import lift
# import time
# import webbrowser
# import os
# import platform
# import subprocess
# import threading
# import json
import itertools
# import inspect
# import multiprocessing

log=logsetup.getlog(__name__)

from utilities.error_handler import notify_error as ErrorNotice
from utilities.error_handler import notify_user as NotifyUser

from utilities.i18n import _
from backend.core.lexicon import Tone
from backend.core.categories import Categories
from backend.core.analysis import SyllableSliceDict
from backend.core import samesort
from backend.core import locations


class SyllablePrep(object):
    """Task 1 (syllable PREP) driver — see the syllable-sort redesign. Mixed
    into SortSyllables BEFORE Sort so runcheck routes the three primitive checks
    (#C/C#/syls) through a DEDICATED per-slice verify loop (maybeverifysyllables),
    NOT maybesort — prep never sorts/joins/macrosorts, only verifies one ≤MAX_SLICE
    slice at a time. Each slice is a single-page list, so the XWayland
    page-transition freeze is designed out. Once every slice is verified
    (params.syllable_prep_complete) runcheck hands off to Task 2 (the profile-class
    profile sort) via the inherited Sort.runcheck/maybesort."""

    def syllable_slices(self,rebuild=False):
        """The prep-slice object (built/assigned + status synced).

        NOT "the current ps's" — this took `slices.ps()` and rebuilt whenever
        it changed, which made one wordlist-wide job into one job per
        category. `SYLLABLE_PREP_PS` is where this state already belonged:
        `syllable_prep_complete` reads the node there and ignores the ps it
        is handed, "kept only for caller compatibility". Now the builder
        agrees with the reader (2026-09-30; the syllable-sort-is-not-per-ps
        item)."""
        ps=self.program.params.SYLLABLE_PREP_PS
        ftype=self.program.params.ftype()
        sl=getattr(self.program,'syllable_slices',None)
        if sl is None or rebuild or sl.ps!=ps or sl.ftype!=ftype:
            sl=SyllableSliceDict(self.program,ps,ftype)
        sl.build()
        return sl

    def runcheck(self):
        ps=self.program.slices.ps()
        if self.program.params.syllable_prep_complete(ps):
            # Task 1 done → Task 2 (profile-class profile sort) on the shared engine.
            # Point the engine at the profile (word) check, not a stale primitive.
            #   UNCONDITIONAL, and that is the direction: ftype → check.
            # Plan 6 briefly guarded this so a user's check choice would
            # survive, because the check line was then the form chooser;
            # reverted 2026-09-30, since the form is chosen on the slice
            # line instead. For cvt 'S' the check IS the current form — the
            # check list is `[ftype()]` — so aligning them here is not
            # overwriting a choice, it is honouring the one made upstairs.
            self.program.params.check(self.program.params.ftype())
            return super().runcheck()
        # Task 1: seed the per-word primitives by orthography (Syllables.
        # presortgroups), assign stable ≤MAX_SLICE slices, then drive per-slice
        # verify. No maybesort.
        self.program.settings.storesettingsfile()
        gen=self.presortgroups()
        def after_presort():
            # The per-slice lookahead preload (verify_slice) keeps each slice's
            # images cached; the 1.3.18/.19 full-wordlist preload was a DIAG (cache-
            # exoneration test) that hoarded all ~1700 images → ~4 GB RSS. Removed:
            # cache is exonerated for the FREEZE, and we're now testing whether that
            # 4 GB was slowing the per-item RENDER (memory/X pressure).
            self.syllable_slices(rebuild=True) #assign slices + sync status groups
            self.maybeverifysyllables(firstrun=True)
        self._get_safe_window().drive_work(gen,on_done=after_presort)

    def maybeverifysyllables(self,firstrun=False):
        """Event-driven prep loop. Builds the next unverified slice's content into
        ONE reused run window and returns; the OK button (canary <Destroy>) marks
        the slice verified and advances. Two deliberate choices, both to dodge the
        XWayland deadlock the segmental page loop already dodges:
          1. REUSE one run window across all slices (rebuild only its content) —
             never destroy+recreate the kiosk-fullscreen window per slice. The
             per-slice teardown/recreate (a fullscreen map still in flight) right
             before a blocking call is what wedged; segmental builds the window
             once and only its page loop rebuilds content.
          2. No wait_window — advance from the button callback. Belt-and-suspenders
             so even the once-built window is never blocked-on mid-transition."""
        if self.ui.exitFlag.istrue():
            return
        sl=self.syllable_slices()
        nxt=sl.next_unverified_slice()
        if nxt is None:
            # Every prep slice verified → Task 1 complete. Close the reused window,
            # refresh the board (now the Task-2 profile-class board), tell the user.
            rw=getattr(self.ui,'runwindow',None)
            if rw is not None and rw.winfo_exists() and not rw.exitFlag.istrue():
                rw.on_quit()
            self.status.maybeboard()
            NotifyUser(text=_("All the syllable groups are checked! You can now "
                        "sort the words by syllable profile."),
                        title=_("Done!"))
            # DIAG (Kent 2026-08-27): this branch is the last thing that runs
            # before the app goes idle — on_quit the run window, refresh the
            # board, notify, return. Nothing after it builds a page, so if the
            # board came back empty the user is left staring at a full-screen
            # window with nothing on it and no code coming to fill it, which is
            # what two faulthandler dumps showed (main thread parked in
            # mainloop, preload worker idle on an empty queue). isrunwindow()
            # already logs exists/mapped/viewable/iswaiting/state for both
            # windows — call it here so the next occurrence names the window
            # instead of needing another round of guessing.
            try:
                log.info("DIAG-prepdone: window state after Task 1 completion")
                self.ui.isrunwindow()
                board=getattr(self.status,'leaderboard',None) # NOT 'board' —
                # that attribute does not exist, so this reported board=None
                # every time and told us nothing for two rounds.
                log.info("DIAG-prepdone: leaderboard=%s children=%s",
                         board,
                         len(board.winfo_children()) if board is not None
                            and hasattr(board,'winfo_children') else 'n/a')
            except Exception as e:
                log.info("DIAG-prepdone failed: %s", e)
            return
        check,group,idx=nxt
        self.program.params.check(check)
        self.check=check
        self.ps=sl.ps
        self.profile=sl.sentinel
        self.verify_slice(sl,check,group,idx)

    def select_prep_slice(self,check,group,idx):
        """User clicked a prep-board cell: SELECT that slice as the next one to
        verify (override app navigation) and move the board highlight — but do NOT
        launch. The user then clicks 'Sort!' (runcheck), which starts there. Stored
        on program so it survives runcheck's SyllableSliceDict rebuild. (Other sort
        tasks select-then-Sort; this matches them. A future change may switch to
        click-to-launch.)"""
        self.program.syllable_preferred_slice=(check,group,idx)
        self.status.update_active_prep_cell()

    def _prep_runwindow(self):
        """The reused prep run window: keep the existing one (just clear its frame
        for the next slice), creating one only if there isn't a live one. Reusing
        it means no fullscreen destroy/recreate transition between slices."""
        # NO WAIT HERE. build_verify_layout owns the wait on this path — it
        # drives the first-page build through wait_and_drive_work and does the
        # reveal itself (see the comment at verify()'s getrunwindow call). A
        # second wait opened here fought that one: withdraw/reveal/withdraw,
        # which Kent saw as the window "flashing back and forth, painting
        # nothing-but-quit, then withdrawing, then painting again"
        # (2026-08-27). Adding one was my error, against a contract already
        # written down. If the reuse branch's blank interval needs covering,
        # the fix belongs inside build_verify_layout, where the one wait lives.
        rw=getattr(self.ui,'runwindow',None)
        if rw is not None and rw.winfo_exists() and not rw.exitFlag.istrue():
            for w in list(rw.frame.winfo_children()):
                w.destroy()
            return rw
        self.ui.getrunwindow()
        return self.ui.runwindow

    def verify_slice(self,sl,check,group,idx):
        """Read-aloud verify of ONE slice (single page, content built into the
        reused window — no Wait dialog, no wait_window). Flag-outs move via the
        misfit rule (verifybutton.notok reads self._prep_verify); OK destroys the
        canary, which marks the slice verified and advances."""
        # one row per sameSort set (a verdict on it goes to the whole set)
        items=samesort.representatives(self.program,
                                       sl.members_in_slice(check,group,idx))
        items.sort(key=lambda s:sl.slice_key(check,s))
        nslices=len(sl.slices_of(check,group))
        if len(items)<=1:
            sl.mark_slice(check,group,idx,verified=True) #nothing to read aloud
            self.after(10,self.maybeverifysyllables) #auto-advance
            return
        desc=self.program.params.syllable_group_name(check,group)
        if nslices>1:
            desc=_("{desc} (part {x} of {y})").format(desc=desc,x=idx+1,y=nslices)
        title=[_("Verify {language}").format(
                language=self.program.settings.languagenames[self.analang]),desc]
        oktext=_("These are all {desc}").format(desc=desc)
        instructions=_("Read this list aloud. Click on any that are NOT "
                    "{desc}.").format(desc=desc)
        prep=_("Loading the words that are {desc}…").format(desc=desc)
        self.currentsortitems=items
        self.program.status.group(group)
        self.group=group
        self._prep_verify=(sl,check,group,idx)
        self._verify_ended_by=None # set when the page ends without OK
        rw=self._prep_runwindow()
        if rw is None or rw.exitFlag.istrue():
            self._prep_verify=None
            return
        self.buttonframe,self.verifycanary=self.sort_ui.build_verify_layout(
            rw,title,self.pageicon(False),instructions,
            None,'',group,items,self,False,oktext,
            self.min_to_multicolumn,self.buttoncolumns,self.verifybutton,
            join_fn=self.join,prep=prep)
        if self.verifycanary is None or rw.exitFlag.istrue():
            self._prep_verify=None
            return
        # OK (canary.destroy) or a window-close both fire <Destroy> ON TK;
        # defer so we don't act mid-teardown, then advance unless the user
        # quit. WEBVIEW FIRES NO <Destroy> (no DOM event for it), so OK did
        # nothing there (Kent 2026-11-13: "'These are all Vowel final' button
        # does nothing?"): the canary's destroy() runs it too. Once only, as
        # tk does both.
        fired=[]
        def finish(e=None,c=check,g=group,i=idx):
            if fired:
                return
            fired.append(1)
            self.after(10,lambda:self._finish_prep_slice(sl,c,g,i))
        self.verifycanary.bind('<Destroy>',finish)
        _destroy=self.verifycanary.destroy
        def destroy_and_finish():
            finish()
            _destroy()
        self.verifycanary.destroy=destroy_and_finish
        # This slice is now up and the user is reading it aloud — a window during
        # which the next slices' images can be decoded+resized off the Tk thread,
        # so their build is just the cheap PhotoImage compile. (The I/O-bound
        # per-slice build cost is the real wedge at larger slices; this hides it.)
        try:
            self.sort_ui.preload_images(
                sl.preload_uris(check,group,idx,sl.preload_lookahead))
        except Exception as e:
            log.info("syllable preload skipped: %s", e)

    def _finish_prep_slice(self,sl,check,group,idx):
        self._prep_verify=None
        rw=getattr(self.ui,'runwindow',None)
        if rw is None or not rw.winfo_exists() or rw.exitFlag.istrue():
            # User closed the window → pause prep (no advance). Refresh the board
            # so the slices verified before closing show their ✓ when the task
            # window comes back, matching the per-completion maybeboard() the
            # other sort checks fire (e.g. sorting_engine.py nextcheck path).
            self.status.maybeboard()
            return #user closed the window → pause prep (no advance)
        ended=getattr(self,'_verify_ended_by',None)
        if ended:
            # The last row was moved off the page; nothing was confirmed.
            log.info("prep slice %s %s/%s ended without OK (%s); not marking "
                     "it verified", check, group, idx, ended)
        else:
            sl.mark_slice(check,group,idx,verified=True)
        self.maybewrite()
        # Reuse the SAME window for the next slice (no on_quit/recreate churn).
        self.after(10,self.maybeverifysyllables)


class Sort(Categories):
    """This class takes methods common to all sort checks, and gives sort
    checks a common identity."""
    show_buttoncolumnsline=True #does this belong here?

    def reload_for_word_check(self):
        """The form changed; rebuild what was derived from the old one.

        EVERY SORT CARES WHICH FORM IT IS SORTING, not just the syllable
        one — the vowels of a citation form are not the vowels of a plural.
        I first offered Kent a choice between giving segmental sorts a
        reload and showing them no form at all; he: *"that's a false
        choice, but let's give SortV a reload."* It was: the third option
        was simply to write this.

        THE PROFILE SLICES ARE ftype-DERIVED, which is what makes this more
        than a repaint: `profilesbysense` records the ftype it was built
        for (`profiles.py`), and `profile_class_of_sense` reads the
        primitives off the chosen form's node. So the slices must be rebuilt
        before the board is redrawn from them.

        The check and the group are already settled by the caller —
        `refreshattributechanges` runs `makecheckok`, which chains into
        `makegroupok` — so this is only the data and the picture.

        `SortSyllables` overrides this with a larger version: its slices are
        keyed `(ps, ftype)` and it has prep state to resync as well.

        Never raises: a refresh that fails must not take the page with it."""
        try:
            self.program.db.load_ps_profiles(self.program.params.ftype())
            self.status.maybeboard()
        except Exception as e:
            log.info("sort refresh after the word check changed failed: %s",e)

    def _get_safe_window(self):
        """Return runwindow if it exists and is viewable, else tk_root."""
        try:
            assert self.ui.runwindow.winfo_exists(),"runwindow attr may be there, but no widget"
            return self.ui.runwindow
        except (AttributeError,AssertionError) as e:
            log.info(str(e))
            w=self.ui.getrunwindow()
            # getrunwindow() creates the run window WITHDRAWN and withdraws the
            # task window too, but reveals nothing unless it shows a wait — and
            # that is gated on a mature repo ("Found new repo; not showing wait").
            # On a new repo that leaves the app running with NO window at all, and
            # the user's only remaining target is the console, which kills Python
            # (field 2026-07-29: "closing that window left them with nothing at
            # all, so we had to restart"). We are about to drive work in this
            # window, so it has to be visible.
            #
            # BUT NOT BY DEICONIFYING IT. A window straight out of
            # getrunwindow() has an EMPTY frame, and the Exit button lives in
            # outsideframe — so revealing it here produced a fullscreen page
            # whose only control was Quit, which is the sibling bug
            # (the fullscreen-with-only-quit (NBQ) item). Caught by the new QuitOnlyGuard on
            # its first live run, 2026-09-01, logging exactly this window: the
            # 2026-07-29 cure for "no window at all" was the cause of "nothing
            # but Quit". Both symptoms come off the same dependency, and a WAIT
            # is the answer to both — it is visible, it says what is happening,
            # and it is the one thing both visibility guards accept as evidence.
            #
            # Safe to leave open: both callers of this method drive_work() on the
            # window immediately, and drive_work closes the wait on StopIteration
            # AND on a None generator. A wait nobody closes is the tryNAgain
            # hole, so that guarantee is the precondition for doing this here.
            try:
                if w is not None and not w.winfo_viewable():
                    # thenshow=FALSE: this is a PREPARATION wait, and it does
                    # not build the page. Both callers drive_work() and then
                    # hand off — runcheck to maybesort, which raises its OWN
                    # wait ("Setting up the sort page…") and builds there. So
                    # asking to reveal on completion asked to reveal a page this
                    # wait was never going to fill: before the waitdone guard
                    # that was a genuine empty flash between the two waits, and
                    # after it, it is the guard declining every single time.
                    #   Named by the guard's own stack (Kent 2026-09-03):
                    #     EMPTY PAGE (waitdone) | the wait said 'Getting ready
                    #     to sort…' | called from: … ← sorting_engine.py:651:
                    #     runcheck
                    # which is the caller-specific remedy the notice was built
                    # to make findable. The page still gets revealed — by the
                    # wait that actually builds it.
                    w.wait(msg=_("Getting ready to sort…"),thenshow=False)
            except Exception as ex:
                log.info("run window cover in _get_safe_window: %s", ex)
            return w

    def _safe_quit_runwindow(self):
        """Quit runwindow if it exists, silently ignore if not."""
        try:
            self.ui.runwindow.on_quit()
        except AttributeError:
            log.info("Looks like we wanted to kill a non-existent runwindow.")
    @property
    def sort_ui(self):
        """Lazy-init presenter; available after task init wires program.sort_ui."""
        return self.program.sort_ui
    def location_ftype(self,frame=None):
        """The form a location reads and writes. A tone frame is built on one
        form for good, so its own `field` wins (Kent, 2026-10-12: "offer all
        locations for a ps, then read and write correctly by
        location.ftype"); every other location uses the form being worked
        on. `sense.formatted` refuses a frame whose form differs from the
        ftype it is handed, so passing the global form with a plural frame
        returned nothing at all."""
        if frame:
            # The frame's OWN field, as stored — never mapped to a code, so a
            # frame on one plural field can't pick up another (Kent,
            # 2026-10-13). Sense.nodebyftype finds exactly that field.
            return frame.get('field') or 'lc'
        return self.program.params.ftype()
    def get_frame(self):
        if self.cvt != 'T': # not for segmental checks
            return 
        frames=self.program.toneframes.get(self.ps)
        if frames and self.check in frames:
            return frames.get(self.check)
        else:
            text=_("Looking for tone check ‘{check}’, but not "
                    "in {ps} frames: {frames}").format(check=self.check, ps=self.ps, frames=frames)
            ErrorNotice(text,wait=True)
    def updatestatuslift(self,verified=False,**kwargs):
        """This should be called only by update status, when there is an actual
        change in status to write to file."""
        check=kwargs.get('check',self.program.params.check())
        group=kwargs.get('group',self.program.status.group())
        profile=kwargs.get('profile',self.program.slices.profile())
        ftype=kwargs.get('ftype',self.program.params.ftype())
        # profile=self.program.slices.profile()
        # Target the group ACTUALLY being (un)verified — not the current one.
        # getsensesincheckgroup() defaulted to status.group(), so unverifying a
        # specific group (e.g. join's updatestatus(group=lpr[1], verified=False))
        # stripped the verification code off whatever group happened to be
        # current — greedily unverifying an unrelated, already-done group.
        pooled=self.pool_senses_in_group(group,check,profile) #stage 3b
        if pooled is not None:
            # each word verified under its OWN check and profile (word_slot)
            for sense in pooled:
                c,p=self.word_slot(sense,check,profile)
                self.modverification(sense,p,c,
                        self.verificationcode(check=c,group=group) if verified==True else None)
            if kwargs.get('write'):
                self.maybewrite()
            return
        senses=self.getsensesincheckgroup(check=check,group=group)
        value=self.verificationcode(check=check,group=group)
        # The above gives a check=group string, which should be escaped later
        if verified == True:
            add=value
            rms=[]
        else:
            add=None
            rms=[value]
        log.info("Modding {} verification add {}, remove {}".format(profile,
                                                                    add,rms))
        """The above doesn't test for profile, so we restrict that next"""
        _inslice=list(self.program.slices.inslice(senses)) #only for this ps-profile
        # Syllable PROFILE check (check==ftype): verification lives ONLY in the
        # plain …-x-cvprofile form (the single source of truth) — NOT as an
        # lc=<profile> code in the <profile-class> lc verification field. So set/clear
        # …-x-cvprofile and DON'T write a code. Every other check (segmental
        # V1/C1…, primitives) keeps its check=group code.
        if self.cvt=='σ' and check==ftype:
            for sense in self.program.slices.inslice(senses):
                sense.cvprofilevalue(ftype, group if verified else False)
        else:
            for sense in _inslice:
                self.modverification(sense,profile,check,add)
        if kwargs.get('write'):
            self.maybewrite() #for when not iterated over, or on last repeat
    def updatestatus(self,verified=False,**kwargs):
        #This function updates the status variable, not the lift file.
        group=kwargs.get('group',self.program.status.group())
        write=kwargs.get('write')
        wstatus=kwargs.get('writestatus')
        r=self.program.status.update(group=group,verified=verified,writestatus=wstatus)
        if r: #only do this if there is a change in status
            self.updatestatuslift(group=group,verified=verified,write=write)
            return r
    def addmodadhocsort(self):
        p = self.sort_ui
        def submitform():
            if profilevar.get() == '':
                log.debug("Give a name for this adhoc sort group!")
                return
            self.ui.runwindow.on_quit()
            ids=[]
            for var in [x for x in vars if len(x.get()) >1]:
                # log.info("var {}: {}".format(vars.index(var),var.get()))
                ids.append(var.get())
            # log.info("ids: {}".format(ids))
            newprofile=profilevar.get()
            self.program.settings.set('profile',newprofile,refresh=False)
            #Add to dictionaries before updating them below
            log.debug("profile: {}".format(newprofile))
            """Fix this!"""
            self.program.slices.adhoc(ids,profile=newprofile)#[ps][profile]=ids
            self.program.settings.storesettingsfile(setting='adhocgroups')#since we changed this.
            """Is this OK?!?"""
            self.program.slices.updateslices() #This pulls from profilesbysense
            # self.makecountssorted() #we need these to show up in the counts.
            #so we don't have to do this again after each profile analysis
        self.ui.getrunwindow()
        profile=self.program.slices.profile()
        ps=self.program.slices.ps()
        if profile in [x[0] for x in self.program.slices.profiles()]: #profilecountsValid]:
            new=True
            title=_("New Ad Hoc Sort Group for {ps} Group").format(ps=ps)
        else:
            new=False
            title=_("Modify Existing Ad Hoc Sort Group for {group} Group").format(group=ps)
        self.ui.runwindow.title(title)
        p.label(self.ui.runwindow.frame,text=title,font='title',
                ).grid(row=0,column=0,sticky='ew')
        allpssenses=self.program.slices.sensesbyps(ps)
        if len(allpssenses)>70:
            self.ui.runwindow.waitdone()
            text=_("This is a large group ({count})! Are you in the right "
                    "lexical category?").format(count=len(allpssenses))
            log.error(text)
            w=p.label(self.ui.runwindow.frame,text=text)
            w.grid(row=1,column=0,sticky='ew')
            b=p.button(self.ui.runwindow.frame, text=_("OK"), command=w.destroy, anchor='c')
            b.grid(row=2,column=0,sticky='ew')
            # getrunwindow() (no msg) created this window WITHDRAWN and withdrew
            # the task window, so the waitdone() above had no active wait to
            # reveal through — it is a no-op here. Reveal explicitly, as the join
            # and glyph-rename pages do, or this wait_window blocks on a window
            # the user can neither see nor dismiss.
            if not self.ui.runwindow.exitFlag.istrue():
                self.ui.runwindow.deiconify()
                self.ui.runwindow.update_idletasks()
            self.ui.runwindow.wait_window(w)
            w.destroy()
        if self.ui.runwindow.exitFlag.istrue():
            return
        # thenshow=True: without it showafterwait is winfo_viewable()|thenshow ==
        # False on a window just created withdrawn, so the waitdone() in the
        # finally below reveals NOTHING and wait_window(scroll) blocks invisibly.
        # Same defect the changelog records as fixed in generator.getresults.
        self.ui.runwindow.wait(msg=_("Building the ad hoc sort group page"),
                                thenshow=True)
        try:
            p.label(self.ui.runwindow.frame,text=title,font='title',
                    ).grid(row=0,column=0,sticky='ew')
            text=_("This page will allow you to set up your own sets of dictionary "
                    "senses to sort, within the ‘{0}’ lexical category. \nYou "
                    "should only do this if the ‘{0}’ lexical category is so "
                    "small that sorting them by syllable profile gives you "
                    "unusably small slices of your database."
                    "\nIf you want to compare words that are currently in "
                    "different grammatical categories, put them first into the "
                    "same lexical category in another tool (e.g., FLEx or "
                    "WeSay), then put them in an Ad Hoc group here."
                    # "\nIf you're looking at a group you created earlier, and "
                    "\nIf you want to create a new group, exit here, select a "
                    "non-Ad Hoc syllable profile, and try this window again."
                    "").format(ps=ps)
            inst=p.label(self.ui.runwindow.frame,text=text,
                    row=1,column=0,sticky='ew'
                    )
            inst.wrap()
            qframe=p.frame(self.ui.runwindow.frame)
            qframe.grid(row=2,column=0,sticky='ew')
            text=_("What do you want to call this group for sorting {ps} words?"
                    "").format(ps=ps)
            instq=p.label(qframe,text=text,
                    row=0,column=0,sticky='ew',pady=20)
            if new:
                default=None
            else:
                default=profile
            profilevar=p.string_var(value=default)
            namefield = p.entry_field(qframe,text=profilevar)
            namefield.grid(row=0,column=1)
            text=_("Select the {ps} words below that you want in this group, then "
                    "click ==>").format(ps=ps)
            p.label(qframe,text=text).grid(row=1,column=0,sticky='ew',pady=20)
            sub_btn=p.button(qframe,text = _("OK"),
                      command = submitform,anchor ='c')
            sub_btn.grid(row=1,column=1,sticky='w')
            vars=list()
            row=0
            scroll=p.scrolling_frame(self.ui.runwindow.frame)
            for idn,sense in enumerate(allpssenses):
                log.debug("id: {}; index: {}; row: {}".format(sense.id,idn,row))
                # idn=allpssenses.index(sense)
                vars.append(p.string_var())
                adhocslices=self.program.slices.adhoc()
                if (ps in adhocslices and profile in adhocslices[ps] and
                                            sense in adhocslices[ps][profile]):
                    vars[idn].set(sense)
                else:
                    vars[idn].set(0)
                forms=sense.formatted()
                log.debug("forms: {}".format(forms))
                p.check_button(scroll.content, text = forms,
                                    variable = vars[idn],
                                    onvalue = id, offvalue = 0,
                                    ).grid(row=row,column=0,sticky='ew')
                row+=1
            scroll.grid(row=3,column=0,sticky='ew')
        finally:
            self.ui.runwindow.waitdone()
        self.ui.runwindow.wait_window(scroll)
    def ncheck(self):
        r=self.program.status.nextcheck(tosort=True)
        if r:
            self.program.settings.setcheck(r)
        else:
            self.program.settings.setcheck(toverify=True)
        #if neither, this should call nprofile
        self._end_page_keep_window() # runcheck reuses it
        self.runcheck()
    @staticmethod
    def location_rank(loc,check):
        """Work order for pooled locations (Kent 2026-12-01): the word's START edge
        (#C, #V) first, then its END edge (C#, V#), then the insides — counting from
        the front (C1#V before C2#V…). Checks with no location ('=' checks) last."""
        if not loc or '=' in str(check or ''): #'=' checks last, pooled or not
            return (3,check or '')
        digits=''.join(ch for ch in str(check) if ch.isdigit()) or '0'
        if str(loc).startswith('#'):
            return (0,0,loc)
        if str(loc).endswith('#'):
            return (1,0,loc)
        return (2,int(digits),loc)
    def next_pool_target(self):
        """(profile, check) for the next unfinished location when sorting pooled, in
        location_rank order; the page profile is the member with the most words.
        None when not pooled or nothing is left (caller falls back to ncheck/nprofile,
        which walk profile by profile and land on members of finished pools)."""
        here=self.pooled_location()
        if not here:
            return None
        # THE LOCATION JUST FINISHED IS NOT "NEXT". A pool can be done as a whole
        # while one member's own node still reads to-do (status.checks below asks
        # per profile), so #C picked #C again — maybesort found nothing, updated,
        # and picked it again, every ~10 s (Kent 2026-12-02, "nbq cycling").
        # Remembered for the session: a location the pooled flow finished is done.
        done=self.__dict__.setdefault('_pools_finished',set())
        done.add(here)
        status=self.program.status
        slices=self.program.slices
        ps=slices.ps()
        # DIAG (Kent 2026-12-02: "one profile there still looks unfinished: this would
        # seem to be the problem"). The pooled flow just found nothing left here; name
        # every member that still reads to-do on its OWN record, and why.
        try:
            for mps,mp,mc in self.pool_members():
                k=dict(cvt=self.cvt,ps=mps,profile=mp,check=mc)
                n=status.node(_member=True,**k)
                tosort=status.checktosort(**k)
                tojoin=status.checktojoin(**k)
                unver=[g for g in (n.get('groups') or [])
                       if g not in (n.get('done') or []) and g!='NA']
                if tosort or tojoin or unver:
                    nun=len([s for s in slices.senses(ps=mps,profile=mp)
                             if self.getitemgroup(s,mc) in ('',None,'None')])
                    log.error("DIAG-pool-unfinished %s: member %s %s reads to-do: "
                              "tosort=%s (%d word(s) with no group), tojoin=%s, "
                              "unverified=%s",here,mp,mc,bool(tosort),nun,
                              bool(tojoin),unver)
        except Exception as e:
            log.info("pool-unfinished diag skipped: %s",e)
        best={} # loc -> (rank, -words, profile, check)
        for p in slices.profiles(ps):
            try:
                todo=status.checks(todo=True,profile=p)
            except Exception as e:
                log.info("next pool: checks for %s skipped: %s",p,e)
                continue
            for c in todo:
                loc=locations.check_location(p,c)
                if loc and loc in done:
                    continue
                words=int(slices.get((p,ps),0) or 0)
                key=loc or (p,c) # location-less checks stay per profile
                cand=(self.location_rank(loc,c),-words,p,c)
                if key not in best or cand<best[key]:
                    best[key]=cand
        if not best:
            return None
        _rank,_w,p,c=min(best.values())
        log.info("Next pooled location: %s (page %s %s); %d unfinished location(s)",
                 locations.check_location(p,c) or c,p,c,len(best))
        return p,c
    def npool(self,target):
        p,c=target
        self.program.settings.setprofile(p)
        self.program.settings.setcheck(c)
        self._end_page_keep_window() # runcheck reuses it
        self.runcheck()
    def nprofile(self):
        r=self.program.status.nextprofile(tosort=True)
        if r:
            self.program.settings.setprofile(r)
        else:
            self.program.settings.setprofile(toverify=True)
        self._end_page_keep_window() # runcheck reuses it
        self.runcheck()
    def nps(self):
        self.program.slices.nextps()
        r=self.program.status.nextprofile(tosort=True)
        if not r:
            self.program.status.nextprofile(toverify=True)
        self._end_page_keep_window() # runcheck reuses it
        self.runcheck()
    def _affirm_scope_text(self,affirmable,ftype):
        """Human summary of WHAT 'Trust' would affirm, so the choice isn't blind:
        each unprofiled+affirmable word with the machine profile that would become
        its trusted profile and the primitives (#C/C#/syls) recorded with it.
        GROUPED: words that would get the same profile and primitives share a
        line, so ten words that all behave alike are one thing to scan and
        agree to (Kent 2026-11-12). Lists the lines when fewer than 10 (it was
        10 WORDS); otherwise just the count, to keep the dialog legible."""
        analang=self.program.db.analang
        n=len(affirmable)
        params=self.program.params
        groups={} # (trusted, b, e, y) -> [forms], in first-seen order
        for s in affirmable:
            form=s.textvaluebyftypelang(ftype,analang) or '—'
            machine=s.cvprofilemachinevalue(ftype)
            # Show what Trust would ACTUALLY assign: the machine profile CONSTRAINED
            # to the word's primitives (what affirm_machine_profiles does), not the
            # raw machine read.
            trusted=self.program.profiles.constrain_presort_profile(s,machine,ftype) \
                    or machine or '?'
            # …and the primitives DERIVED from that profile, because Trust now
            # records them (trust_primitives_from_profile). This used to print the
            # raw #C/C#/syls annotations — mostly '?' at this point — under a
            # docstring calling them "confirmed primitives", which both
            # understated what Trust writes and implied the primitives were
            # already settled.
            if trusted and trusted not in ('?','Invalid'):
                b,e,y=(params.word_initial(trusted),params.word_final(trusted),
                        str(params.syllable_count(trusted)))
            else:
                b=e=y='?'
            groups.setdefault((trusted,b,e,y),[]).append(form)
        # Every group, whether or not the dialog lists them: past 10 it shows
        # only the count, and the log is then the only place to see them.
        log.info("Trust scope: %d word(s) in %d group(s)%s: %s",n,len(groups),
                 ' (10+: the dialog shows only the count)'
                    if len(groups)>=10 else '',
                 ' | '.join("{m} #_={b} _#={e} syls={y} ×{k}: {f}".format(
                        m=m,b=b,e=e,y=y,k=len(forms),f=', '.join(forms))
                        for (m,b,e,y),forms in groups.items()))
        if len(groups)>=10:
            return _("{n} words here would be affirmed to their machine profile."
                    ).format(n=n)
        # (Kent 2026-12-04: primitives renamed #C→#_, C#→_#)
        return '\n'.join("{f}  → {m}  (#_={b} _#={e} syls={y})".format(
                            f=', '.join(forms), m=m, b=b, e=e, y=y)
                         for (m,b,e,y),forms in groups.items())
    def offer_profile_setup(self,at_open=False):
        """A segmental/tone sort works on syllable-profile DATA. If a word in this
        ps lacks a confirmed profile but HAS an affirmable machine analysis, warn —
        offer to affirm the machine analysis or go sort syllable profiles first
        (those words won't be sorted for anything until profiled). Fires when the
        sort page OPENS, on the 'Sort!' press, and when advancing to a new
        profile/check — but only ONCE per batch of newly-unsorted words: the gate
        (_offered_profile_setup) is re-armed by unverify_profile ('Not {profile}'),
        so a freshly unsorted word triggers it again without nagging otherwise.
        Does NOT launch the syllable task itself — the caller tears down this task
        first, THEN launches, so the two sort boards never coexist.
        Returns the user's choice ('affirm'/'sort'/'cancel') or None if not
        offered."""
        if self.program.params.cvt()=='σ': # the syllable sort has its own flow
            return None
        # Words created since the last Trust (all, on a first open) are trusted
        # without asking (Kent 2026-11-11), so what's left to offer is what
        # Trust already passed over: words sent back, or newly profilable.
        try:
            if (self.program.profiles.auto_trust_new()
                    and at_open and getattr(self,'status',None)):
                self.status.maybeboard()
        except Exception as e:
            log.error("auto-trust of new words failed: %s",e,exc_info=True)
        # Once-per-batch gate: set when we offer (below), cleared by
        # unverify_profile when a word is sent back via 'Not {profile}'.
        if getattr(self,'_offered_profile_setup',False):
            return None
        ftype=self.program.params.ftype()
        ps=self.program.slices.ps()
        if ps:
            senses=self.program.db.sensesbyps.get(ps,[])
        else:
            # Boot with NO confirmed profiles anywhere: the ps-profile
            # dict (confirmed values only) has no ps keys yet — the
            # FIRST affirm/sort creates them (affirm persists to LIFT
            # and rebuilds the dict). Offer wordlist-wide, which is the
            # scope affirm operates on anyway.
            senses=self.program.db.senses
        # Only count words that affirming/sorting could actually profile: no
        # confirmed profile yet, but a real machine analysis to affirm. Words with
        # no/Invalid machine analysis can never be affirmed, so they must not keep
        # the prompt alive forever (once affirmed, 'Trust' fully silences it).
        # One rule with Trust (`ProfileAnalyzer.affirmable`): a word with no
        # written form (audio only) is not eligible, so it can't keep the gate
        # firing (Kent, 2026-10-13).
        affirmable=self.program.profiles.affirmable
        _affirm=[s for s in senses if affirmable(s,ftype)]
        if not _affirm:
            return None # nothing left that affirming/sorting would profile
        # SAY WHICH. The page shows only a count past ten, so a stubborn
        # remainder could not be identified from the log (2026-10-13).
        log.info("profile-setup offer: %d word(s) Trust can profile: %s",
                 len(_affirm),
                 '; '.join('{} {!r} machine={} → {}'.format(
                        s.id, s.textvaluebyftypelang(ftype,
                                                     self.program.db.analang),
                        s.cvprofilemachinevalue(ftype),
                        self.program.profiles.trusted_profile_for(s,ftype))
                        for s in _affirm[:30]))
        self._offered_profile_setup=True
        if ps:
            note=_("Some of these words have no syllable profile yet, so "
                # "Segmental and tone sorts work on syllable-profile data — "
                # "a word that hasn't been sorted (or affirmed) for its "
                # "syllable profile "
                "they won’t be sorted here either.")
        else:
            # Zero confirmed profiles: unlike the some-words case, there
            # is no minimal data to continue on — say so instead of
            # implying sorting can proceed meanwhile.
            note=_("No word has a confirmed syllable profile yet, so "
                    "there is nothing to sort here until you either "
                    "affirm the machine analysis or sort syllable "
                    "profiles.")
        scope=self._affirm_scope_text(_affirm,ftype)
        choice=self.sort_ui.offer_profile_setup(self.ui,note,scope)
        if choice=='affirm':
            # All three passes defer BOTH the write and the (expensive, full)
            # slice rebuild, so each happens ONCE for the whole Trust action and
            # only if some pass changed something. A write is the entire LIFT file
            # — a whole-file submit under collab — so it costs the same for 15
            # changed words as for 1500; three passes writing independently paid
            # that three times over (Kent 2026-07-28).
            n=self.program.profiles.affirm_machine_profiles(rebuild=False,
                                                            write=False)
            # …and repair existing trusted profiles: constrain any that violate
            # their verified primitives and realign drifted sort-group annotations
            # (the stale 'lc' the old raw affirm left). Idempotent on clean data.
            m=self.program.profiles.reconcile_profiles_to_primitives(
                                                rebuild=False,write=False)
            # …and give ALREADY-trusted words the primitives their profile implies,
            # which the two passes above never reach (one skips words that have a
            # profile, the other only rewrites profiles that violate their
            # primitives). This is the Trust decision applied to the whole
            # lexicon, not just the words being affirmed right now.
            b=self.program.profiles.backfill_primitives_for_trusted(
                                                rebuild=False,write=False)
            if n or m or b:
                # Write BEFORE the rebuild, as each pass used to: the rebuild
                # re-derives in-memory slices, and a crash between the two must
                # not lose the LIFT changes.
                self.program.maybewrite(definitely=True)
                self.program.profiles.rebuild_slices()
            # words created after this are trusted without asking
            self.program.profiles.note_trust()
            if at_open and getattr(self,'status',None):
                self.status.maybeboard() # refresh the now-populated profile board
        # 'sort' no longer launches here; the caller tears down this task first,
        # then opens SortSyllables (teardown-before-launch).
        return choice
    def runcheck(self):
        self.program.settings.storesettingsfile()
        # t=(_('Run Check'))
        log.info("Running check...")
        # THE SECOND-FORM GATE THAT STOOD HERE IS GONE (2026-09-29, plan 3 of
        # the second-form flags audit). It read:
        #
        #     if (getattr(self,'uses_second_forms',False) and
        #             not self.ui.assure_second_forms(then=self.runcheck)):
        #         return
        #
        # It was WIRED TO THE TASKS THAT DO NOT NEED IT AND ABSENT FROM THE
        # ONES THAT DO — the audit's central finding. `runcheck` is reached
        # by SortSyllables, SortCV, SortV, SortC and SortT, none of
        # which declares `uses_second_forms`, so the gate could never fire
        # here. Parse and the second-form collection tasks, which DO declare
        # it, never pass through `runcheck` at all.
        #
        # The comment it replaces called itself "inert today, deliberately"
        # and kept the call as a hook for some later task that might need
        # asking at the point of use. That task arrived and it is Parse,
        # which asks in its own word loader instead — three escalating asks,
        # only the last of which withholds anything (plan 4, v1.15.38). So
        # the hook has been answered somewhere better, and keeping an
        # unreachable copy here only preserves the miswiring the audit
        # existed to find.
        #
        # `StatusFrame.assure_second_forms` and `composites`' `after_commit`
        # STAY: they are what plan 4 is built on. What is deleted is this
        # call site, not the mechanism.
        cvt=self.program.params.cvt()
        # The missing-profiles offer also fires here (on 'Sort!' and on advancing
        # to a new profile/check via ncheck/nprofile). On 'sort' we tear down THIS
        # live segmental task BEFORE opening the syllable sort, so the two boards
        # never coexist (the old concurrent-window bug). 'cancel' just aborts.
        if cvt!='σ':
            choice=self.offer_profile_setup()
            if choice=='sort':
                self._safe_quit_runwindow()
                self.program.taskchooser.maketask('SortSyllables')
                return
            # 'affirm' / 'cancel' / None → keep sorting the words that DO have a
            # profile. 'cancel' means "not now" (set the rest aside), NOT abort the
            # whole check — so fall through and continue instead of returning.
        self.check=self.program.params.check()
        self.profile=self.program.slices.profile()
        if not self.profile:
            self.program.ui_settings.getprofile() #the chooser dialog
            self.profile=self.program.slices.profile()
        """further specify check check in maybesort, where you can send the user
        on to the next setting"""
        if (self.check not in self.program.status.checks() #tosort=True
                # and check not in self.program.status.checks(toverify=True)
                # and check not in self.program.status.checks(tojoin=True)
                ):
            exit=self.getcheck()
            if exit and not self.ui.exitFlag.istrue():
                return #if the user didn't supply a check
        # POOLED (stage 3d): a profile joining its pool for the first time has
        # its colliding integer groups renamed apart and its shared named groups
        # unverified, once (Categories.reconcile_pool). Nothing when not pooled.
        self.reconcile_pool()
        gen=self.presortgroups()
        def after_presort():
            self.updatesortingstatus() # Not just tone anymore
            self.maybesort(firstrun=True)
        self._get_safe_window().drive_work(gen, on_done=after_presort)
    def marksorted(self,sense,group,verified=False):
        """These functions are only appropriate when sorting or unsorting senses.
        when moving stuff around between groups (in renaming groups), these don't 
        apply.
        """
        self.program.status.marksensesorted(sense)
        self.program.status.last('sort',update=True) #this will always be a change
        self.program.status.tojoin(True)
        self.updatestatus(group=group,
                            verified=verified,
                            writestatus=True) # write just this once
    def resetsortbutton(self):
        # This attribute/fn is used to track whether something has been done
        # since the user last asked for a sort. We don't want the user in an
        # endless line of work (especially if the task at hand is to do a number
        # of tasks in one profile), but on the other hand, if the selected
        # profile is already done when the sort button is pressed, assume the
        # user wants the next profile.
        self.did={'sort':False,
                    'verify': False,
                    'join': False,
                    'macropresort': False,
                    'macrosorttoglyphs': False,
                    'verifyglyphs': False,
                    'joinglyphs': False,
                }
    def redo_join(self):
        w=self.getgroup(purpose='join')
        self.ui.wait_window(w)
        self.group=self.program.status.group()
        self.program.status.undistinguish_any_with(g=self.group) #should be correct at this point
        self.maybesort(firstrun=True)
    def redo_joinglyphs(self,glyph=False):
        if not glyph:
            self.ui.wait_window(self.getglyph(purpose='join'))
        self.group=self.program.alphabet.glyph(glyph)
        self.program.alphabet.undistinguish_any_with(g=self.group) #should be correct at this point
        self._skip_predistinguish_once=True #don't let predistinguish re-hide it
        self.maybesort(firstrun=True)
    def maybesort(self,firstrun=False):
        """This should look for one group to verify at a time, with sorting
        in between, then join and repeat"""
        def tosortupdate():
            log.info("maybesort tosortbool:{tosortbool}; tosort:{tosort}; sorted (first 5):{sorted}"
                    "".format(
                                tosortbool=self.tosort(),
                                tosort=self.itemstosort(),
                                sorted=self.itemssorted()[:5]
                                ))
        def exitstatuses():
            try:
                log.info("Self exit status: {status}".format(status=self.ui.exitFlag.istrue()))
                log.info("Parent exit status: {status}".format(status=self.parent.exitFlag.istrue()))
                log.info("Parent return status: {status}".format(status=self.returned))
                log.info("Runwindow exit status: {status}".format(status=self.ui.runwindow.exitFlag.istrue()))
                log.info("Taskchooser exit status: {status}".format(status=self.program.taskchooser.exitFlag.istrue()))
            except Exception as e:
                log.info("Exception: {}".format(e))
        def warnorcontinue(return_value): #mostly for testing
            if return_value=='superseded':
                # A menu action replaced this page and runs its own flow: this
                # (older) maybesort neither restarts nor warns "not done".
                log.info("maybesort: page superseded; leaving the window to the "
                         "new flow")
                return None
            if self.ui.exitFlag.istrue():
                log.info("the task is exited; done with maybesort")
                pass #just return, below, if the task is exited
            elif return_value:
                log.info("runwindow finished; restarting maybesort")
                self._maybesort_rescheduled=True
                self.after(10,self.maybesort) #if neither exited, continue
            elif getattr(self,'_maybesort_rescheduled',False):
                # Nested unwind (2026-07-10): a completed inner pass (e.g. a join
                # reached via an after()-fired maybesort inside THIS frame's
                # wait_window) tears down the shared runwindow, so this frame's
                # page returns "unfinished" — but nothing was abandoned: the
                # inner pass already scheduled the continuation. Warning here
                # nagged "you're not done" mid-flow between a join and its
                # verify. A genuine walk-away schedules nothing and still warns.
                log.info("the runwindow didn't finish, but a maybesort restart "
                         "is already scheduled; not warning")
            else:
                log.info("the runwindow didn't finish; Not done with maybesort")
                # Redraw the board HERE, where it becomes visible again — not per click
                # (the run window covers it then, and a redraw is distracting). Only if
                # this run changed something. Without it, pooled sorting left new rows
                # (other profiles' words) off the table until the task was reopened
                # (Kent 2026-12-01, #V → VC row missing).
                # ONLY WHEN A ROW IS MISSING (Kent 2026-12-01: a whole-table rebuild
                # takes 30+ s): pooled work can give a profile its first data, and
                # the table has no row for it; anything else the table already shows.
                if True in self.did.values() and self._board_lacks_pool_rows():
                    try:
                        self.status.maybeboard()
                    except Exception as e:
                        log.info("board redraw on walk-away skipped: %s", e)
                self.notdonewarning() #warn if runwindow exited, but not task
            return return_value #pass along
        if firstrun:
            self.resetsortbutton()
        log.info("Starting maybesort with did={did}".format(did=[k for k,v in self.did.items() if v]))
        self._maybesort_rescheduled=False # see warnorcontinue: covers only the
        # window between an inner pass scheduling the restart and it running
        if self.ui.exitFlag.istrue(): #if the task has been shut down, stop
            return
        w=self._get_safe_window()
        # Refresh sorting status SYNCHRONOUSLY before the decision logic below
        # reads it. This used to drive the *global* reloadstatusdata() through
        # the async drive_work(), which (a) deferred its continuation via
        # after() so sort()/verify() ran before the reload finished — reading
        # a freshly-cleared, not-yet-repopulated groups dict ("No groups to
        # sort into!") — and (b) re-derived the entire lexicon every pass.
        # Neither is needed: only the CURRENT slice can have changed since the
        # last pass (a sort/verify/join mutates only the current check's
        # annotations), and maybesort's navigation reads sibling checks'/
        # profiles' tosort flags, which stay valid from their last build. So
        # rebuild just the current (cvt, ps, profile) — its checks — which
        # also avoids re-running load_ps_profiles() (already done once at LIFT
        # load) and the global clear_all_groups(). Skip even that when nothing
        # was written and we're still on the same slice. updatesortingstatus
        # overwrites the shared _sensestosort, so rebuild the current check
        # LAST so its to-sort list is the one left standing.
        slice_now=(self.program.params.cvt(), self.program.slices.ps(),
                    self.program.slices.profile(), self.program.params.check())
        if (firstrun or getattr(self.program,'status_dirty',True)
                or getattr(self,'_last_built_slice',None)!=slice_now):
            if any(i.mature for i in self.program.data_repo.values()):
                log.info("Found mature repo; showing wait")
                w.wait(_("Reloading status data"))
            else:
                log.info("Found new repo; not showing wait")
            t0=time.perf_counter()
            self.program.settings.reloadstatusdatabycvtpsprofile() # current slice only
            t1=time.perf_counter()
            self.program.settings.reloadstatusdata_cleanup() # cull: cheap; keeps done<=groups, stores
            if w.iswaiting():
                w.waitdone()
            t2=time.perf_counter()
            self.updatesortingstatus(store=False) # current check LAST: fix shared _sensestosort
            log.info("maybesort status rebuild: slice %.2fs, cleanup %.2fs, current check %.2fs",
                     t1-t0,t2-t1,time.perf_counter()-t2)
            self.program.status_dirty=False
            self._last_built_slice=slice_now
        elif not self.itemstosort():
            self.updatesortingstatus() # Not just tone anymore
        cvt=self.program.params.cvt()
        self.check=self.get_check()
        self.ps=self.get_ps()
        self.profile=self.get_profile()
        # A per-task ftype copy was refreshed here, re-reading the global on
        # every pass to keep the task's copy from going stale. There is no
        # copy any more (2026-09-29) — every reader asks `params.ftype()` —
        # so there is nothing to refresh. `check`, `ps` and `profile` above
        # are still real attributes and still need theirs.
        log.info("Maybe Sort")
        if self.checktosort(): # w/o parameters, tests current check
            if warnorcontinue(self.sort()):
                self.did['sort']=True
            return
        log.info("Maybe Verify")
        groupstoverify=self.groups(toverify=True)
        # DIAG (Kent 2026-12-01: verified groups keep coming back): remember what
        # this check had verified on the last pass; a group that was verified then
        # and needs verifying now, without having been joined into, gets its
        # code-less words named (Categories._log_lost_verification).
        try:
            _key=(self.cvt,self.program.slices.ps(),self.program.slices.profile(),
                  self.program.params.check())
            _now=set(self.program.status.node()['done'])
            _was=getattr(self,'_done_seen',{}).get(_key)
            if _was:
                self._log_lost_verification(_was,_key[3],_key[2],
                                            *getattr(self,'_last_join',('','')))
            self.__dict__.setdefault('_done_seen',{})[_key]=_now
            self._last_join=('','')
        except Exception as e:
            log.info("lost-verification pass check skipped: %s",e)
        if groupstoverify:
            log.info("Going to verify the first of these groups now: {groups}".format(
                                    groups=self.groups(toverify=True)))
            if self.program.status.group() not in groupstoverify:
                self.program.status.group(groupstoverify[0]) #just pick the first now
            if warnorcontinue(self.verify()):
                self.did['verify']=True
            return
        log.info("Maybe Join")
        self.did['join']=False #runs multiple times, so clear here
        # The 'S' primitive checks (#C/C#/syls) are closed/determined classes —
        # no joining. Only the profile check (within a profile class) joins.
        syl_primitive=(self.cvt=='σ'
                        and self.program.params.is_syllable_primitive_check())
        if self.to_distinguish() and not syl_primitive:
            warnorcontinue(self.join()) #1 here is now done; did.join intenally
            return
        """Up to this point, we sort into and out of (via verify) groups tracked
        by lift form annotations, and track groups marked as verified in lift
        profile-ftype verification fields (with 'check=group' values in a list).
        So far, we have just established which words belong in which groups!
            No forms are updated yet
            New groups (with default integer names) still have them
            annotation fields just track which words are in which group.
            verification fields track group verification (and membership)
            NONE of these group names mean ANYTHING yet —some derive from
                their original transcription, but that is coincidental.
        The next section will sort these group names in and out of alphabet
        fields, as the user tells us which groups should be represented by the
        same letter. After which all these fields will be updated.
        """
        if self.cvt not in ('T','σ'):
            log.info("Maybe Macrosort (with {did})".format(did=[k for k,v in self.did.items() if v]))
            if items := self.program.alphabet.renew_items_tomacrosort(self.cvt):
                if not any({v for k,v in self.did.items() if 'glyphs' in k}):
                    """only presort if arriving here before any other glyph
                    operation this run:
                    run with presort after an aborted sort run (redundant, but OK)
                    run with no presort until after verify
                    run with no presort until after join>verify
                    this variable is updated/cleared on each bigbutton press, and
                    on each automatic continue to a new profile or check.
                    """
                    for item in list(items):
                        self.program.alphabet.presort_item(item) #only if no conflict
                # log.info("{items}".format(items=self.program.alphabet.itemstosort()))
                log.info("Running Macrosort")
                if warnorcontinue(self.sort(macrosort=True)):
                    self.did['macrosorttoglyphs']=True
                return
            log.info("Maybe Verifyglyphs")
            glyphstoverify=self._autoverify_single_unit_glyphs(
                                    self.program.alphabet.glyphstoverify())
            if glyphstoverify:
                log.info("Going to verify these glyphs now: {glyphs}".format(glyphs=glyphstoverify))
                if self.program.alphabet.glyph() not in glyphstoverify:
                    self.program.alphabet.glyph(list(glyphstoverify)[0])
                log.info("Running Verifyglyphs")
                if warnorcontinue(self.verify(macrosort=True)):
                    self.did['verifyglyphs']=True
                log.info("Finished Verifyglyphs with {did}".format(did=self.did))
                return
            log.info("Maybe Joinglyphs")
            self.did['joinglyphs']=False #runs multiple times, so clear here
            # predistinguish hides "trivially distinct" single-member glyph pairs
            # from the join page (alphabet.predistinguish). Skip it for ONE pass
            # right after the user INTENTIONALLY un-distinguished a glyph to join it
            # (name_new_glyphs "go back and join" / redo_joinglyphs) — otherwise it
            # immediately re-distinguishes the very pair they asked to join, off the
            # sort-group-level state the glyph-level un-distinguish didn't clear.
            if getattr(self,'_skip_predistinguish_once',False):
                self._skip_predistinguish_once=False #one pass only
                log.info("Skipping predistinguish: user just chose go-back-and-join")
            else:
                self.program.alphabet.predistinguish(self.to_distinguish(macrosort=True))
            if self.to_distinguish(macrosort=True):
                log.info("Running Joinglyphs")
                warnorcontinue(self.join(macrosort=True))
                return
            # After all macrogroups are sorted out correctly, make all named:
            """These last three sections sort the previously verified sort groups
            in and out of alphabet dictionaries, so we now know:
                which words belong in which ps-profile-ftype-check group
                which ps-profile-ftype-check groups belong in which glyphs
            With this in hand, we now need to
                make sure that all glyphs have real names
                update lift form annotations to the appropriate glyph value
                update profile-ftype verifications to the appropriate glyph value
            THEN
                We can safely update forms to match their annotations.
            """
            """The first time user has been asked what glyph to use for a group;
            it will allow limited switching of group names, e.g., if 1 should be
            <b>, which already exists: b>2,1>b,2>? Do other changes later."""
            if self.default_glyphs():
                if warnorcontinue(self.name_new_glyphs()): #iterative: all int(); forced continue or quit.
                    return
                # name_new_glyphs returned without naming them all — the user
                # exited / went back from the naming page. Return to the task
                # instead of falling through to the form-update + navigation
                # below, which assumes every glyph is named ("all int() groups
                # ... are gone") and would advance the sort to the next activity.
                return
            """all int() groups and macrogroups are gone at this point!"""
            # Aligns all annotations and verifications, then updates forms
            w=self._get_safe_window()
            def forms_done():
                """The form update FINISHING (Kent 2026-07-29: "update forms
                bricked, I think after finishing … when it's done, it needs to
                return to where it was").

                Nothing waited for it before. The advance below ran the moment
                this work was SCHEDULED — announcing "Done!" and calling fn(),
                which quits the run window — while that same window was still
                driving updateformsallchecks(). So the update was racing its own
                teardown, and whatever survived ended on a finished page with no
                way forward. Now the advance happens HERE, after the forms land."""
                log.info("Done updating forms")
                NotifyUser(_("Forms are up to date with the letters you’ve "
                            "named."),title=_("Done!"))
                self._advance_after_slice()
            def after_annotations():
                if any(i.mature for i in self.program.data_repo.values()):
                    w.wait_and_drive_work(
                    _("Updating forms..."),
                    self.updateformsallchecks(),
                    on_done=forms_done)
                else:
                    w.drive_work(self.updateformsallchecks(),
                                on_done=forms_done)
            w.wait_and_drive_work(
                _("Updating annotations..."),
                self.update_annotations_to_glyphs(),
                on_done=after_annotations)
            return # forms_done advances; do NOT also advance in parallel
        self._advance_after_slice()
    def _board_lacks_pool_rows(self):
        """True if a pool member with sorted groups has no row on the status table."""
        members=self.pool_members() if self.pooled_location() else []
        if not members:
            return False
        rows=getattr(self.status,'profiles',None) # the table's rows (makeprogresstable)
        if rows is None or callable(rows):
            return False # no table built yet: nothing to be missing from
        rows=set(rows)
        st=self.program.status
        for ps,p,c in members:
            if p in rows:
                continue
            try:
                n=st.node(cvt=self.cvt,ps=ps,profile=p,check=c,_member=True)
            except Exception:
                continue
            if [g for g in (n.get('groups') or []) if g!='NA']:
                log.info("status table lacks row %s (pooled data); redrawing",p)
                return True
        return False
    def _autoverify_single_unit_glyphs(self,glyphs):
        """Letters holding ONE group (one unit, pooled) have nothing to compare, so
        verify() auto-verifies them ('only has 1 example') — but one per maybesort
        lap, each lap a full restart + macrosort refresh (~7s of blank page; 22
        letters ≈ 2.5 min, Kent 2026-12-01 "NBQ loop?"). Do them all here, at once,
        under the same rule (not while reverifying). Returns what's left to verify."""
        if not glyphs or getattr(self,'reverifying',False):
            return glyphs
        a=self.program.alphabet
        members=a.glyph_members()
        done=[]
        for g in sorted(glyphs):
            units={tuple(a.unit_items(i)) for i in members.get(g,())}
            if len(units)==1:
                a.mark_glyph_done(g,cvt=self.cvt)
                done.append(g)
        if not done:
            return glyphs
        a.save_settings()
        self.maybewrite()
        log.info(_("Letters with only one group, marked verified together: {glyphs}"
                   ).format(glyphs=', '.join(done)))
        return a.glyphstoverify()
    def _advance_after_slice(self):
        """Everything for this profile/check is sorted, verified and joined: say so
        and move to the next work. Factored out of maybesort's tail so the glyph
        flow can run it as the form update's on_done instead of alongside the
        update (see forms_done)."""
        """The following is to iterate to the next work to do. So we want
        everything for a check to be complete to be done by now.
        A user may want to change the name of a group; if so, they should stop
        the sort process, and go name the macrogroup.
        """
        # At this point, there should be nothing to sort, verify or join, so we
        # move on to the next group.
        ctosort=self.program.status.checks(tosort=True)
        ctoverify=self.program.status.checks(toverify=True)
        ptosort=self.program.status.profiles(tosort=True)
        ptoverify=self.program.status.profiles(toverify=True)
        # log.info("ctosort: {},ctoverify: {},ptosort: {},ptoverify: {}"
        #         "".format(ctosort,ctoverify,ptosort,ptoverify))
        try:
            pool_target=self.next_pool_target()
        except Exception as e:
            log.error("next pooled location failed (%s); walking profiles instead",e)
            pool_target=None
        if pool_target:
            next=_("location")
            fn=lambda: self.npool(pool_target)
        elif ctosort or ctoverify:
            next=_("check")
            fn=self.ncheck
        elif (ptosort or ptoverify) and True not in self.did.values():
            # If there is a profile to do, but you havent done anything since
            # the last 'sort!' button press, then move on to the next profile.
            next=_("profile")
            fn=self.nprofile
        else:
            fn=None
        if self.pooled_location():
            # pooled: one location across many profiles, so no profile to name
            done=_("All ‘{check}’ groups are verified and distinct!").format(
                                        check=self.check_label()[1])
        else:
            done=_("All ‘{profile}’ groups in the ‘{check}’ "
                "{typename} are verified and distinct!").format(profile=self.profile,
                check=self.check, typename=self.checktypename)
                #only on first two ifs:
        if fn:
            done+='\n'+_("Moving on to the next {next_thing}!").format(next_thing=next)
        # NotifyUser, not a modal: this fires at the end of EVERY profile/check,
        # and the very next line advances the user to the next one — so a window
        # they must dismiss sat between them and the work each time.
        NotifyUser(text=done,title=_("Done!"))
        self.status.maybeboard()
        if fn:
            fn() #only on first two ifs, calls runcheck w/resetsortbutton
        else:
            # NOTHING LEFT TO ADVANCE TO — so nothing else closes the finished run
            # window, and the user was left staring at a blank fullscreen page with
            # only a Quit button (Kent 2026-07-30). The modal this replaced was
            # accidentally load-bearing: ErrorNotice(parent=self, wait=True)
            # withdrew the task window and deiconified it again after OK, which is
            # what put the board back. NotifyUser doesn't touch windows, so say so
            # explicitly: quitting the run window runs runwindowcleanup, whose
            # deiconify() (ui_shell.py:2488) restores the task window. fn() already
            # does this via ncheck/nprofile.
            log.info("Nothing further to sort or verify here; closing the run "
                     "window to return to the board.")
            self._safe_quit_runwindow()
    def update_to_cvt(self):
        log.info(_("Group is on a different CVT; updating to that to sort."))
        self._safe_quit_runwindow()
        from tasks.tasks import task_for_tier #local: backend can't import tasks at module level
        self.program.taskchooser.maketask(task_for_tier('Sort',self.program.params.cvt()),
                                        sort_immediately=self.group)
    def sort_on_group_by_item(self,item):
        kwargs=self.program.alphabet.parse_verificationcode(item)
        log.info(_("Found a group that needs sorting ({item}); switch to sort on it."
                ).format(item=item))
        self.program.params.check(kwargs.get('check'))
        self.program.slices.ps(kwargs.get('ps'))
        self.program.slices.profile(kwargs.get('profile'))
        self.program.params.ftype(kwargs.get('ftype'))
        cvt=self.program.params.cvt(kwargs.get('cvt'))
        if cvt != self.cvt:
            self.update_to_cvt() #this calls runcheck later
        else:
            self.runcheck()
    def item_needs_sorting(self,item):
        #Check if the item needs to sort into a glyph
        if self.program.alphabet.item_is_tomacrosort(item): #refresh and check by cvt!
            log.info(f"{item} needs to macrosort")
            return True
        #Check if the glyph of the item is fully distinct
        glyph=self.program.alphabet.glyph_of_item(item)
        if glyph in [i for j in self.to_distinguish(macrosort=True) for i in j]:
            log.info(f"{item} needs to distinguish")
            return True
        #check if the item is in a ps-profile group with unsorted senses
        kwargs=self.program.alphabet.parse_verificationcode(item)
        self.updatesortingstatus(**kwargs) #this might not be the most efficient
        if self.itemstosort():
            log.info(f"{kwargs['group']} needs to sort (with {kwargs=})")
            return True
        #check if the sort group is fully distinct in its ps-profile group 
        group=kwargs['group']
        if group in [i for j in self.to_distinguish(**kwargs) for i in j]:
            log.info(f"{kwargs['group']} needs to distinguish (with {kwargs=})")
            return True
    def manual_form_update(self):
        """Advanced ▸ Update Forms — a MANUAL nudge: update every form we can and
        STOP. Never take the user somewhere else (Kent 2026-07-29: "I just ran
        update forms manually, and it kicked me into sorting … it would be nice
        (on manual nudge) to just update the forms we can, and stop").

        It used to abort on the first blocker and TELEPORT: an item needing a sort
        sent the user into that sort (`sort_on_group_by_item` "ends on runcheck")
        and an unnamed letter opened the naming page. That is right for the
        AUTOMATIC flow — maybesort's tail still does exactly that, because there
        the update is one step of a sequence — and wrong for a menu item that asked
        for one thing.

        Doing the partial update is safe word by word, which is why the blockers
        can be reported instead of obeyed: `updateformtoannotations.do_not_do_these`
        skips any annotation value that `isdigit()`, so a word still sitting in an
        unnamed/placeholder group is left alone, and `build_form_from_verified`
        only rebuilds words whose segments are all verified."""
        default_glyphs=[k for k in self.program.alphabet.glyph_members() if k.isdigit()]
        cvts=[self.program.alphabet.cvt_of_glyph(i) for i in default_glyphs]
        #These shouldn't die on empty groups:
        # The two C/V-status checks DO still stop: an unnamed glyph that is neither
        # consonant nor vowel (or both) is broken data, and the annotation pass
        # would be working from it.
        if max([len(i) for i in cvts]+[1]) > 1:
            NotifyUser(_("You have at least one unnamed glyph with ambiguous status as "
                        "Consonant or Vowel: {cvts}").format(cvts=cvts),
                        title=_("Not updating forms yet"))
            return
        if min([len(i) for i in cvts]+[1]) < 1:
            NotifyUser(_("You have at least one unnamed glyph with NO status as "
                        "Consonant or Vowel: {cvts}").format(cvts=cvts),
                        title=_("Not updating forms yet"))
            return
        # Blockers from here on are REPORTED, not obeyed. Stop at the FIRST group
        # needing a sort rather than enumerating them all: item_needs_sorting calls
        # updatesortingstatus, so walking every item would churn slice state (and
        # move the user's position) for a message.
        blocked=None
        for glyph in default_glyphs:
            for item in self.program.alphabet.glyph_members()[glyph]:
                if self.item_needs_sorting(item):
                    blocked=item
                    break
            if blocked:
                break
        if blocked:
            NotifyUser(_("At least one group still needs sorting ({i}), so its "
                        "words are left as they are. Everything ready is being "
                        "updated now.").format(i=blocked),
                        title=_("Updating what’s ready"))
        if default_glyphs:
            NotifyUser(_("{n} letter(s) still need names ({glyphs}), so their "
                        "words are left as they are. Everything ready is being "
                        "updated now; name those letters to finish the job."
                        ).format(n=len(default_glyphs),
                                glyphs=', '.join(sorted(default_glyphs))),
                        title=_("Updating what’s ready"))
        w=self._get_safe_window()
        def after_annotations():
            error=self.update_annotations_errors
            if error:
                # Not a fault: a group's sort-name and its target glyph share one
                # per-slice namespace. A group macrosorted into glyph 'a' but still
                # holding its original sort-name can't be renamed to 'a' while another
                # group in that slice is still named 'a' — that group may live in a
                # DIFFERENT glyph and isn't renamed yet. It clears once that group
                # takes its own glyph name, so defer (don't abort) and keep going: the
                # glyphs that DID resolve still get their forms updated, and a later
                # pass finishes the rest.
                txt=_("Some groups can’t take their glyph name yet — another group in "
                      "the same slice is still using that name. We’ll try again later:")
                txt+=f'\n{'\n'.join(error)}'
                NotifyUser(txt,title=_("Some letters renamed later"))
            else:
                log.info(_("Glyph annotations updated OK"))
            log.info("Going to update forms now")
            if any(i.mature for i in self.program.data_repo.values()):
                w.wait_and_drive_work(
                    _("Updating forms..."),
                    self.updateformsallchecks(),
                    on_done=forms_done)
            else:
                w.drive_work(self.updateformsallchecks(),
                            on_done=forms_done)
        def forms_done():
            """Manual (Advanced ▸ Update Forms) completion. Nothing followed the
            update, so the app sat on a finished page with no way onward — the
            "bricked after finishing" report (Kent 2026-07-29). Report it, close
            the work window, and leave the user on a refreshed board: where they
            were when they picked the menu item. The AUTOMATIC path (maybesort's
            glyph tail) advances to the next check/profile instead — there the
            update is one step of a flow; here the user asked for this one thing."""
            log.info("Done updating forms")
            NotifyUser(_("Forms are up to date with the letters you’ve named."),
                        title=_("Done!"))
            self._safe_quit_runwindow()
            try:
                self.status.maybeboard()
            except Exception as e:
                log.info("board refresh after form update skipped: %s", e)
        w.wait_and_drive_work(
            _("Updating annotations..."),
            self.update_annotations_to_glyphs(),
            on_done=after_annotations)
        # NOT "Done updating forms" here: this line ran when the chain was
        # SCHEDULED, so the log claimed completion before any form was touched —
        # forms_done says it when it's true.
        log.info("Form update scheduled (annotations → forms); "
                "forms_done reports completion")
    def present_sense(self,sense):
        log.info("presenting to sort {sense_id}".format(sense_id=sense.id))
        frame=self.get_frame()
        text=samesort.marked(self.program,sense,
                             sense.formatted(self.analang, self.glosslangs,
                                             self.location_ftype(frame), frame))
        return self.sort_ui.build_present_sense(
            self.ui.runwindow.frame, self.buttonframe, text, sense)
    def pooled_edge(self,profile=None):
        """(primitive, value) for the word EDGE the pooled location implies, else None.
        Every location names its edge (Kent 2026-12-01): one ending in '#' (C#, V#) is
        the final edge (primitive '_#'); every other location counts from the word's
        start, so it is the initial edge (primitive '#_'): C1#V and V2#V are #V, V1#C
        is #C. value is 'C' or 'V', from `profile` (default: the page's).
        (Kent 2026-12-04: primitives renamed #C→#_, C#→_#; the location test below
        still reads LOCATION names.)"""
        loc=self.pooled_location()
        if not loc or locations.is_equality_location(loc):
            return None # an '=' pool implies no edge: 'Not …' names the profile
        profile=profile or self.program.slices.profile()
        params=self.program.params
        if str(loc).endswith('#'):
            return lift.Sense.PRIMITIVE_FINAL,params.word_final(profile)
        return lift.Sense.PRIMITIVE_INITIAL,params.word_initial(profile)
    def check_label(self,check=None):
        """(name, code) for the page's check as the user should read it. Sorting
        pooled, that is the LOCATION, not the page profile's check name: a C# pool
        paged on VC read "by First/only Consonant … Other C1" while sorting final
        consonants (Kent 2026-12-01)."""
        check=check or self.program.params.check()
        return self.location_label_for(self.pooled_location(check),check)
    def location_label_for(self,loc,check):
        """check_label's naming, for any (location, check): an edge location by its
        name, anything else by the check's own name and code."""
        params=self.program.params
        # NO '#' IN THE UI (Kent 2026-12-01: linguists' notation, not users'). This
        # names the LOCATION — a noun phrase, the segment with its place as adjective
        # ('final consonant') — not the WORD ('consonant final', the syllable pages'
        # description of a word, which the right-click item uses). Separate msgids so
        # translators can make them differ. Other locations keep the check's own name.
        # TRANSLATORS: the place in a word being sorted (segment noun + adjective),
        # e.g. "Other final consonant"; NOT "consonant final" (a kind of word).
        names={'#C':_("initial consonant"),'C#':_("final consonant"),
               '#V':_("initial vowel"),'V#':_("final vowel")}
        if loc in names:
            return names[loc],names[loc]
        return params.cvcheckname(check),check
    def offers_not_profile(self):
        """Is 'Not …' (leave this profile) offered here? Not on a pool with no edge
        to name — the '=' pools (V1=V2 apart): a word that doesn't belong there
        has no 'Not …' that says something useful (Kent 2026-12-03: no 'not a
        word with two vowels' item waiting for it). Everywhere else, yes."""
        return not (self.pooled_location() and not self.pooled_edge())
    def not_profile_label(self):
        """Text for the 'leave this profile' item. Sorting pooled it names the EDGE
        ('Not #V' on a C1#V page; 'Not V#' on a V# page), since a pool spans many
        profiles; one profile at a time it names the profile ('Not CVC').
        Kent 2026-12-01: edge only, no second 'Not {profile}' item; and no '#' in
        the UI — 'Not vowel initial', as the syllable pages name it."""
        edge=self.pooled_edge()
        if edge:
            # Name what the word IS, not what it isn't (Kent 2026-12-01): on a
            # vowel-initial pool the item reads 'consonant initial' — the value the
            # move gives it, as the syllable pages name their groups.
            check,value=edge
            params=self.program.params
            other=params.other_label(check,value)
            return (params.profile_class_initial_name(other)
                    if check==lift.Sense.PRIMITIVE_INITIAL
                    else params.profile_class_final_name(other))
        return _("Not {profile}").format(profile=self.program.slices.profile())
    def _flip_edge(self,sense,ftype,old):
        """Pooled 'Not #V' etc.: the word is NOT what its old profile implied at that
        edge, so move its edge primitive to the other value with the syllable prep's
        own move (SyllableSliceDict._move_misfit — the verify page's left click on
        #_/_#), then the new value is marked VERIFIED: 'Not …' is the user saying
        which it is (Kent 2026-12-04). Single-sense _move_misfit: unverify_profile already loops the sameSort
        set. Skipped if the word already holds the other value."""
        edge=self.pooled_edge(old)
        if not edge:
            return
        check,implied=edge
        want=self.program.params.other_label(check,implied)
        params=self.program.params
        sl=getattr(self.program,'syllable_slices',None)
        if (sl is None or sl.ps!=params.SYLLABLE_PREP_PS or sl.ftype!=ftype):
            sl=SyllableSliceDict(self.program,params.SYLLABLE_PREP_PS,ftype)
            self._edge_sl_ready=False
        if not getattr(self,'_edge_sl_ready',False):
            sl.build() # slice indices for the move's placement
            # Within a group batch (unverify_profiles), once; a lone word
            # (unverify_profile outside a batch) clears it, so it builds fresh.
            self._edge_sl_ready=True
        if sl._group_of(sense,check)==want:
            return
        moved=sl._move_misfit(sense,check)
        # "NOT consonant final" IS the user's judgement that the word is vowel final
        # (Kent 2026-12-04): the new value counts as VERIFIED, so the word doesn't
        # come back to be heard again on the prep page. (Was: the code dropped.)
        sl._set_confirmed(sense,check,want,True)
        log.info("Not-edge: %s %s=%s → %s (from profile %s), verified as %s",
                 sense.id, check, implied, moved, old, want)
    def unverify_profile(self,sense,advance=True):
        """For `sense` and every sense in its sameSort set (samesort.py)."""
        if not getattr(self,'_edge_batch',False):
            self._edge_sl_ready=False # a lone word: build the prep slicing fresh
        for s in samesort.members(self.program,sense):
            self._unverify_profile(s,advance)
    def unverify_profiles(self,senses):
        """unverify_profile for a whole group (the verify page's group edge escape),
        building the syllable-prep slicing ONCE, not once per word (_flip_edge)."""
        self._edge_sl_ready=False
        self._edge_batch=True
        try:
            for s in senses:
                self.unverify_profile(s,advance=False)
        finally:
            self._edge_batch=False
            self._edge_sl_ready=False
    def _unverify_profile(self,sense,advance=True):
        """'Not {profile}' — DEFER, don't disrupt. Clear the word's CONFIRMED
        profile DATA (plain …-x-cvprofile) and its profile sort-group annotation
        so it leaves this profile and gets re-profiled later. Then:
          - drop it from the CURRENT in-memory slice so maybesort won't re-present
            it, WITHOUT the O(lexicon) load_ps_profiles() rebuild (that single
            rebuild is deferred to the missing-profiles offer / SortSyllables);
          - re-arm the offer (clear _offered_profile_setup) so the gate fires once
            for this freshly unsorted word.
        Crucially this launches NOTHING: the current sort-verify-join continues;
        the syllable task only opens later, if the user picks 'sort' at the offer.

        advance=False for callers that are NOT mid-sort (the verify page's
        context menu): _notprofile_advance is consumed by sortselected, so a
        flag set from the verify page would sit there and swallow the next
        sort's first real selection."""
        ftype=self.program.params.ftype()
        # KEEP THE WORD IN ITS PROFILE CLASS on the way out (Kent 2026-07-28). The
        # profile being removed implies #C/C#/syls, so write those down (only the
        # dimensions not already verified) BEFORE clearing it. Then 'Not CVCV'
        # removes just the profile and the word can be re-sorted INSIDE
        # C-initial/2-syllable/V-final, instead of falling out of every class
        # (profile_class_of_sense is None until all three annotations exist) and
        # having to be re-derived from zero. If the class itself is wrong, the
        # verify page's one-axis moves bump it up a level.
        #   This is also the only back-fill for a lexicon trusted BEFORE trust
        # started writing primitives: reconcile_profiles_to_primitives runs solely
        # from the Trust branch, and that offer stops appearing once every word
        # has a profile — so a word gets its class harvested here, one at a time,
        # exactly when it is sent back.
        old=sense.cvprofilevalue(ftype)
        if old and old!='Invalid':
            try:
                self.program.profiles.trust_primitives_from_profile(sense,ftype,old)
            except Exception as e:
                log.info("unverify_profile primitive harvest skipped: %s", e)
            # AFTER the harvest, so the edge annotation exists to be flipped.
            try:
                self._flip_edge(sense,ftype,old)
            except Exception as e:
                log.info("unverify_profile edge flip skipped: %s", e)
        sense.cvprofilevalue(ftype, False)                       # clear confirmed data
        # …and its segmental verification under that profile: nothing carries (it has no
        # profile to carry to), and if it comes back to `old` later, its groups may have
        # been renamed or joined meanwhile — it must be heard again (Kent 2026-12-01).
        if old and old!='Invalid':
            try:
                # Its PROFILE field only: pool codes stand on where the word's segments
                # are (Kent 2026-12-03/04) — with no profile now, only the edges its
                # (flipped) primitives give stay; the rest go.
                sense.clear_profile_verification(old,ftype)
                sense.prune_pool_verification(ftype)
            except Exception as e:
                log.info("unverify_profile verification clear skipped: %s", e)
        sense.annotationvaluebyftypelang(ftype, self.analang, ftype, '') # clear group
        # Drop the word from the two in-memory places it lives, so it is not
        # re-presented — WITHOUT the O(lexicon) load_ps_profiles rebuild (deferred):
        #   1) the profile slice that updatesortingstatus REBUILDS the to-sort list
        #      from (slices._profilesbysense[ps][profile], read via slices.senses).
        #      Miss this and the next page's rebuild simply re-adds the word — NOT
        #      db.sensesbyps_profile, which the sort loop never reads.
        #   2) the LIVE to-sort list the current sort() loop reads each iteration
        #      (status._sensestosort via itemstosort).
        try:
            # The word's OWN slice (ps, confirmed profile), not the page's: sorting pooled,
            # the page's slice is just one member of the pool (Kent 2026-12-01: 'ewe',
            # "not CVC", kept coming back — it was never in CVC, so the drop missed).
            ps=sense.psvalue() or self.program.slices.ps()
            profile=old or self.program.slices.profile()
            # Drop from BOTH profile structures so they stay consistent: the sort
            # loop reads slices._profilesbysense, while verified_groups_by_ps_profile
            # (the 'done' derivation) reads db.sensesbyps_profile. Leaving the word in
            # the latter keeps it counted as a member — and, being uncoded, it can
            # unverify groups it no longer belongs to.
            for container in (getattr(self.program.slices,'_profilesbysense',{}),
                              getattr(self.program.db,'sensesbyps_profile',{})):
                slice_senses=container.get(ps,{}).get(profile)
                if slice_senses and sense in slice_senses:
                    slice_senses.remove(sense)
        except Exception as e:
            log.info("unverify_profile slice-drop skipped: %s", e)
        try:
            tosort=self.program.status.sensestosort()
            if tosort and sense in tosort:
                tosort.remove(sense)
        except Exception as e:
            log.info("unverify_profile tosort-drop skipped: %s", e)
        self._offered_profile_setup=False  # re-arm the offer for this new word
        if advance:
            self._notprofile_advance=True  # tell sortselected to advance, not Exit
        self.program.status_dirty=True     # current slice rebuilds (minus this word)
        self.maybewrite()
    def rename_profile_group(self,old,new):
        """Rename a syllable PROFILE group: every word marked `old` becomes `new`.

        For a group that is internally consistent but MISNAMED — the members
        already agree with each other, so nothing is re-profiled, only renamed
        (Kent 2026-08-24: a whole group genuinely CCVCCVC, all marked CCVCVVC).
        Join cannot do this when `new` doesn't exist yet, which is the common
        case: the legal-profile space is far larger than the attested one, so a
        misnamed group usually has nothing to merge into.

        `rename_group` does the work — moves the senses, updates forms, and
        carries the verified list across via `rename_group_verification` — so a
        STRICT rename keeps its verification, which is right here because the
        data was correct and only the name was wrong. Anything that changes what
        a word IS must not come through here."""
        if not new or new==old:
            return
        log.info("Renaming profile group %s > %s", old, new)
        # A WAIT, because this is slow and the page behind it stays live:
        # rename_group refreshes every annotation from LIFT, ~19s on 1700
        # words (log 2026-11-12 12:13:07→12:13:26), with nothing on screen
        # to say so, and the verify page's buttons still clickable (Kent).
        with self.ui.waiting(_("Renaming {old} to {new}…").format(
                                                        old=old,new=new)):
            self.rename_group(old,new)
        # Come back to the SAME group under its real name, rather than moving on
        # to another one (Kent 2026-08-24: "minimally confusing, if not wrong").
        # The user renamed THIS group and has not yet verified it; reverify_group
        # makes it current, drops it from verified, and sets self.reverifying, so
        # the verify loop returns to it instead of advancing.
        try:
            self.reverify_group(new)
        except Exception as e:
            log.info("post-rename reverify skipped: %s", e)
        self.program.status_dirty=True
        self.maybewrite()
    def escape_profile_class(self,sense,check,value):
        """For `sense` and every sense in its sameSort set (samesort.py)."""
        for s in samesort.members(self.program,sense):
            self._escape_profile_class(s,check,value)
    def _escape_profile_class(self,sense,check,value):
        """"This word doesn’t belong in this {class} at all" — write ONE primitive
        (#C, C# or syls), which re-buckets the word into a different, fully-named
        profile class. The DATA half of the class escape; the UI half (the four
        one-axis moves) is sort_ui.ask_class_escape.

        Shared by the sort page and — since Kent 2026-07-29 — the syllable PROFILE
        verify page, which had no way to say this at all. Persist immediately
        (power-fault tolerant) and drop the word from the LIVE to-sort list so the
        current page can't re-present it; what "advance" means on the page is the
        caller's business, not ours.

        DEVIATION, deliberate and narrow: this writes the new primitive as
        VERIFIED. Everywhere else verification is an independent step confirming
        congruence — see the comment at the write below for why primitives are the
        exception and why it must not be copied."""
        ftype=self.program.params.ftype()
        sense.annotationvaluebyftypelang(ftype,self.analang,check,value)
        # The sense's OWN primitive verification code still asserts the value we
        # just replaced — 'C#=C' while the annotation now reads V (Kent
        # 2026-08-21). Stored check values are authoritative, so every reader is
        # right to trust that stale code, and the word keeps coming back in later
        # tests. Replace the code for THIS check (the check being everything
        # before the first '='), leaving the other primitives' confirmations
        # alone.
        #
        # !!! THE FLIP COUNTS AS THE VERIFICATION — AND THIS IS THE ONE PLACE
        # THAT IS TRUE. DO NOT COPY THIS PATTERN. Everywhere else in AZT,
        # verification is an INDEPENDENT step that confirms congruence between
        # what was recorded and what a human sees: marksortgroup actively
        # rmverification()s unless told otherwise, precisely so that placing a
        # word never counts as confirming it. Writing 'verified' at the moment of
        # the edit is exactly the conflation the rest of the codebase is built to
        # avoid, and copying it haphazardly would quietly turn machine guesses
        # into confirmed data.
        #
        # It is admissible HERE, for PRIMITIVES ONLY (#C / C# / syls), because
        # (Kent 2026-08-25):
        #   - the user is not placing a word, they are stating the primitive's
        #     VALUE — which is the single statement the prep verify page exists
        #     to collect, so this is a second entrance to the same act;
        #   - the option set is tiny: #C and C# are binary, so "not C" fully
        #     determines V, and syls comes from an explicit chooser. There is no
        #     room for the user to mean something other than what is recorded;
        #   - sorting isn't finished in any case, so a wrong call here surfaces
        #     again downstream rather than being final;
        #   - it presumes the user has verified this word before, which on the
        #     profile pages they have.
        # Leaving it UNVERIFIED instead was the 2026-08-21 behaviour, and it left
        # a hole: profile_class_of_sense reads the ANNOTATIONS, so the word moves
        # to its new class at once, while syllable_prep_complete (the gate for
        # the Task-1 board, Task-2 board and runcheck) is only re-evaluated at a
        # task boundary — so the word could be profile-sorted in a class whose
        # defining primitive nobody had confirmed.
        try:
            codes=[c for c in sense.primitiveverification(ftype)
                        if c.split('=')[0]!=check]
            codes.append('{}={}'.format(check,value)) #same shape as _set_confirmed
            sense.primitiveverification(ftype,value=codes)
        except Exception as e:
            log.info("class escape primitive-verify skipped: %s", e)
        # Same problem one level up. Verification keyed by a profile or class the
        # word has just LEFT is harmless — nothing reads 'CVCV lc verification'
        # for a word that is no longer CVCV (Kent 2026-08-21) — but the
        # SYLLABLE_SLICE_SENTINEL profile is a constant, not a profile the word
        # can leave, so its 'lc=<profile>' code stays live and now asserts a
        # profile these primitives contradict. All three primitives constrain the
        # profile, so any of them changing invalidates it.
        try:
            self.rmverification(sense,
                        self.program.params.SYLLABLE_SLICE_SENTINEL,ftype)
        except Exception as e:
            log.info("class escape profile-unverify skipped: %s", e)
        # …and the SORT itself. The word's profile group was sorted under the
        # old primitive, so it can't belong to the class this one names; left
        # sorted, it became a group of the new class, and joins paired V-final
        # with C-final profiles (Kent 2026-11-13). Unsort it, so it is sorted
        # again in its new class.
        try:
            self.program.profiles.unsort_if_out_of_class(sense,ftype)
        except Exception as e:
            log.info("class escape unsort skipped: %s", e)
        try:
            tosort=self.program.status.sensestosort()
            if tosort and sense in tosort:
                tosort.remove(sense)
        except Exception as e:
            log.info("class escape tosort-drop skipped: %s", e)
        self.program.status_dirty=True # the current slice rebuilds without it
        self.maybewrite()
    def rebuild_syllable_profile_done(self):
        """Recompute the syllable PROFILE node's 'groups' + 'done' with the SAME
        membership+verification model segmental sorting uses (see ADR 0003 and
        io_put/lift.verified_groups_by_ps_profile):
          - a profile GROUP is the set of words carrying that lc ANNOTATION (the
            sort membership) — NOT a cvprofilevalue bucket;
          - the group is 'done' (gets '+') iff every member is VERIFIED, i.e. its
            …-x-cvprofile form matches its lc annotation (the syllable verify
            mark, the counterpart of the segmental '<check>=<group>' code).
        A word with NO lc annotation is UNSORTED: it is not a group here (the
        board flags its class with a white border and maybesort presents it to
        sort — the 'tosort' path), so it must NOT become a phantom '—' group.
        Keying groups (membership) and done (verification) on the ONE annotation
        key is what keeps maybesort's groups-done from silently dropping
        sorted-but-unverified words. Keyed on the 'S'/profile-class/ftype node the
        board + maybesort read."""
        ftype=self.program.params.ftype()
        analang=self.program.db.analang
        # NO ps DIMENSION (2026-09-30). This bucketed `by[ps][pc]` and wrote a
        # node per ps, so the identical profile work was tracked once per
        # category and a word sorted under Noun stayed unsorted under Verb —
        # though a cvprofile is a fact about the FORM and cannot differ
        # between two words that look the same. One bucket per profile class
        # now, under `SYLLABLE_PREP_PS`, which is where prep already keeps its
        # state for the same reason. See the syllable-sort-is-not-per-ps item.
        #   A SENSE WITH NO ps STILL COUNTS, where it used to be skipped by
        # the `if not (ps and pc)` guard below — 33 of them in the demo file
        # per the boot log ("Computed CV profiles for 33 part-of-speech-less
        # word(s)"), silently absent from every board.
        by={}  # {profile_class: {annotation group: every-member-verified bool}}
        for s in self.program.db.senses:
            pc=self.program.params.profile_class_of_sense(s, ftype=ftype)
            if not pc:
                continue
            ann=s.annotationvaluebyftypelang(ftype, analang, ftype)
            if not ann or ann in ('NA','Invalid'):
                continue  # unsorted → no group membership (sort phase handles it)
            # Verified iff the confirmed …-x-cvprofile matches the sort annotation;
            # a group is done only if EVERY member is verified that way.
            verified=(s.cvprofilevalue(ftype)==ann)
            grps=by.setdefault(pc,{})
            grps[ann]=grps.get(ann,True) and verified
        prep_ps=self.program.params.SYLLABLE_PREP_PS
        for pc,grps in by.items():
            node=self.program.status.node(cvt='σ',ps=prep_ps,profile=pc,
                                          check=ftype)
            done=sorted(g for g,ok in grps.items() if ok)
            node['groups']=sorted(grps)
            node['done']=done
            # Trust the DISTINCTIONS too (status.json only, not LIFT): verified
            # profiles are distinct cvprofile strings that never meaningfully
            # merge, so mark every verified pair distinguished. Otherwise
            # maybesort's join step — which distinguishes pairs of VERIFIED
            # groups (group_pairs_to_distinguish) — re-fires and 'Sort!' jumps
            # to a spurious join instead of moving on to the unprofiled words.
            node['distinguished']=set(itertools.combinations(done,2))
        self.program.status.store()
    def present_group(self,item):
        log.info("presenting group {item}".format(item=item))
        kwargs=self.program.alphabet.parse_verificationcode(item)
        result = self.sort_ui.build_present_group(
            self.ui.runwindow.frame, self.buttonframe, self, item, kwargs)
        if result:
            return result
        else:
            log.info("No example for {item}; not sorting.".format(item=item))
            self.program.alphabet.mark_item_no_example(item) #don't keep sorting (survives renew)
    def current_tosort(self,macrosort=False):
        """These are all ordered lists (either by order of listbuilding, or by
        sorted(). Items not on the original list get tacked onto the end, still
        in order. This allows the user to see a consistently rising progress
        number, even if the to do number rises as well.)"""
        if macrosort:
            tosort=self.program.alphabet.itemstosort()
        else:
            tosort=self.program.status.sensestosort()
        first={id(i) for i in self.first_sort} # a set: `not in list` was n² on a pooled page
        tosort=self.first_sort+[i for i in tosort if id(i) not in first]
        if macrosort:
            return tosort
        # one per sameSort set: sorting it sorts the whole set (marksortgroup)
        return samesort.representatives(self.program,tosort)
    def presenttosort(self,item,macrosort=False):
        # log.info("presenting to sort {item}".format(item=item))
        #Keep the same total throughout a given sort:
        tosort=self.current_tosort(macrosort=macrosort)
        progress=(str(tosort.index(item)+1)+'/'+str(len(tosort)))
        """After the first entry, sort by groups."""
        if self.ui.runwindow.exitFlag.istrue():
            return #1,1
        self.sort_ui.label(self.groupsFrame, text=progress, font='report', anchor='e',
                    column=1, row=0, sticky='e')
        if macrosort:
            self.sortitem=self.present_group(item)
        else:
            self.sortitem=self.present_sense(item)
        self.ui.runwindow.waitdone()
        if not self.sortitem:
            log.info("{item} empty; returning".format(item=self.sortitem))
            return
        try:
            self.buttonframe.set_canary(self.sortitem)
            self.ui.runwindow.deiconify() # not until here
        except Exception as e:
            log.error("topresent Exception: {e}".format(e=e))
        # Drained update(), NOT update_idletasks(): on XWayland a bare
        # update_idletasks leaves the just-mapped window's paint/<Configure> backlog
        # un-flushed, so later group buttons (the 2nd group) + skip/OK don't render
        # and the scroll region can stay stale and clip them — the same partial
        # paint the verify page hit, fixed there with update() (build_verify_layout).
        try:
            self.ui.runwindow.update()
        except Exception as e:
            log.info("presenttosort commit update() failed: %s", e)
        # Synchronous scroll reflow now that update() settled the FULL geometry. The
        # deferred re-arm in SortButtonFrame can fire mid-build with a partial height
        # (during a slow example-image load) and get consumed before the later rows
        # (2nd group, Other/Not-profile/Skip) are counted, leaving them clipped and
        # unscrollable. Recompute here, when reqheight is final.
        if hasattr(self,'buttonframe') and hasattr(self.buttonframe,'reflow'):
            self.buttonframe.reflow()
        # A CLICK BETWEEN WORDS MUST NOT COUNT FOR THE NEXT ONE. The second
        # click of a double-click landed on CVVCC after it had sorted the
        # previous word, its selection stayed set, and the next word's CVC
        # click read as TWO groups: "More than one group selected", which
        # ends the page with "Not done!" (log 2026-11-12 12:15:55→12:16:03,
        # Kent). The selection was only cleared AFTER being read.
        try:
            self.buttonframe.reset_selected()
        except Exception as e:
            log.info("could not clear a stale group selection: %s", e)
        try:
            self.ui.runwindow.wait_window(window=self.sortitem)
        except Exception as e:
            # The update()/reflow above re-enter the tk event loop; a
            # scheduled callback (a 'Not profile' / profile-picker
            # auto-advance, an autoplay clock, a reload) can destroy the
            # sort item BEFORE we reach wait_window, so it raises
            # TclError "bad window path name" and crashes the mainloop.
            # That's the SAME end state as the window being destroyed
            # DURING the wait (the normal button path), so don't crash —
            # fall through to the shared return below; sortselected then
            # consumes any auto-advance flag or reads the selection just
            # as it would have, and an unhandled vanish simply re-presents
            # the still-unsorted word on the next loop pass.
            log.info("sort item gone before wait_window (%s); continuing", e)
        if not self.ui.runwindow.exitFlag.istrue():
            return item
    def pageicon(self,macrosort=False):
        if not macrosort:
            r = self.check
            if 1 < self.profile.count(self.cvt) == r.count(self.cvt):
                r = self.cvt+'=' #use this any time all S is in check.
            if r in self.ui.frame.theme.photo: # Remove once all supported
                return r
        return self.cvt #fail safe for the time being
    def sortselected(self, item, macrosort=False):
        # 'Not {profile}' (unverify_profile) deferred this word and destroyed the
        # item WITHOUT selecting a group. Don't read that empty selection as Exit
        # (which would bail the whole check with a "not done" warning) — just
        # advance: the word is already dropped from the slice, so the sort() loop
        # presents the next one.
        if getattr(self,'_notprofile_advance',False):
            self._notprofile_advance=False
            self.buttonframe.reset_selected()
            return
        # 'Resort this word/group' on a group button (sort_buttons.unsort_item)
        # put that item on sort_next and closed the one on show, unsorted, so the
        # resorted one is presented NOW (Kent, 2026-11-24: "keep attention on the
        # one word"). The one it replaced is still to sort, and comes back.
        if getattr(self,'_resort_advance',False):
            self._resort_advance=False
            self.buttonframe.reset_selected()
            return
        # 'Reverify this group' on a group button of a LIVE sort page
        # (reverify_group → _restart_from_sort_page) closed the item unsorted:
        # end this page and let THIS loop's maybesort pick up the group to
        # verify, rather than a second, nested loop competing for the window.
        if getattr(self,'_restart_advance',False):
            self._restart_advance=False
            self.buttonframe.reset_selected()
            return 'restart'
        # Syllable 'Other {profile class} profile' picker resolved to a real,
        # primitive-consistent profile P (ADR 0003 / the CV-group creation-and-merging item).
        # Mark the current word into P via the normal NEW-group path — NOT
        # add_int_group (which mints a meaningless integer). The picker advanced by
        # destroying the sort item, so this runs with no button selection.
        pending=getattr(self.buttonframe,'_pending_new_profile',None)
        if pending is not None and not macrosort:
            self.buttonframe._pending_new_profile=None
            self.buttonframe.reset_selected()
            self.marksortgroup(item, pending, nocheck=True)
            if pending not in list(self.buttonframe.groupvars)+['NA']:
                self.buttonframe.addgroupbutton(pending)
            self.maybewrite()
            return
        selected=self.buttonframe.get_selected()
        log.info("selected groups: {groups}".format(groups=selected))
        if len(selected)>1:
            log.error(_("More than one group selected: {groups}").format(groups=selected))
            return 2
        self.buttonframe.reset_selected()
        if not selected:
            log.debug('No group selected: {selected}'.format(selected=selected))
            return 1 # this should only happen on Exit
        category=selected[0]
        if category in ["NONEOFTHEABOVE",'ok']:
            """If there are no groups yet, or if the user asks for
            another group, make a new group."""
            name=getattr(self,'_new_group_name',None)
            self._new_group_name=None
            if name and not macrosort:
                # 'Other …' → an existing letter (Kent 2026-12-03)
                category=self.add_named_group(name)
            else:
                category=self.add_int_group(macrosort=macrosort)
            """Add button later, after marking sort group"""
        else:
            if category == 'skip':
                if macrosort:
                    # NA is a SORT concept only — it does not exist in the
                    # macrosort space (Kent 2026-07-27). Mapping a macrosort
                    # skip to NA minted an 'NA' GLYPH, which then turned up
                    # as a letter to distinguish and to verify. A skip here
                    # means "not this one now": leave the item to-macrosort so
                    # it comes back, and mark no glyph at all.
                    log.info("Macrosort skip on %s: left to macrosort "
                             "(no NA glyph — NA is sort-only)", item)
                    return
                category='NA'
        if macrosort:
            recurring_conflicts=self.program.alphabet.mark_item_glyph(item, category)
            if recurring_conflicts:
                log.info("Recurring conflicts marking {item} into {category}: "
                        "{recurring_conflicts}"
                        "".format(item=item, category=category,
                                    recurring_conflicts=recurring_conflicts))
                kwargs=self.program.alphabet.parse_verificationcode(item)
                item_group=kwargs.pop('group')
            for i in recurring_conflicts:
                i_group=self.program.alphabet.parse_verificationcode(i)['group']
                self.program.status.undistinguish((i_group,item_group),**kwargs)
                self.program.status.undistinguish((item_group,i_group),**kwargs)
            if recurring_conflicts:
                # sort_on_group_by_item redirects via a nested runcheck/maybesort
                # that rebuilds the whole display — so this IS a restart. Return
                # truthy so the outer sort() loop bails (its `if r: return`) instead
                # of calling updatecounts() on the now-stale buttonframe the nested
                # rebuild left behind.
                self.sort_on_group_by_item(item)
                # self.maybesort(firstrun=True)
                return 1
        else:
            self.marksortgroup(item, category, nocheck=True) # that marking worked
        if category not in list(self.buttonframe.groupvars)+['NA']:
            self.buttonframe.addgroupbutton(category)
        self.maybewrite()
    def sort(self,macrosort=False):
        """This window/frame/function shows one item at a time,
        for the user to select its category based on buttons defined below.
            sort groups: senses (with pic?) sorted into sort groups
                one ps and profile at a time (of course)
            macrosort: ps-profile-check-ftype sort groups sorted into glyph groups (in a SGBF)
                across ps and profile
        In the event that the item isn't like any available category, a new one is
        formed, and added to the list of comparatives (which is autogenerated,
        to update whenever a category is added or taken out). Whenever a category is
        selected, the item being iterated through is marked as the same category,
        and that category is marked as unverified.
        As a sort function, items are unlabelled for content, reflecting either
        initial transcription (for segments) or an integer
            --we just need a unique name, in any case.
        Items can be sorted into established glyph characters, which have meaningful names.
        we cannot have two groups from the same sort go into the
        same alphabet letter; this would essentially join them.
        This could lead a user into an endless cycle, if they try to put
        both groups in the same macrogroup.
        Because of this, we should include a sane option to return
        to self.join(), and maybe a note? If the same pair of sorts happens a
        couple times in a row?
        This function should exit 1 on completion, otherwise None
        """
        log.info('Running sort: (macrosort={macrosort})'.format(macrosort=macrosort))
        """Titles"""
        if self.cvt == 'T':
            context=_("tone melody")
            descripttext=_("in ‘{check}’ frame").format(check=self.check)
        else:
            context,_code=self.check_label(self.check)
            descripttext=_("by {check}").format(check=_code)
        instructions=_("...belongs in which group?")
        if macrosort:
            current_list_fn=self.program.alphabet.itemstosort
            self.first_sort=list(current_list_fn()) #current list
            groups=self.program.alphabet.glyphs()
            img_mod='glyphs'
        else:
            current_list_fn=self.itemstosort
            self.first_sort=list(current_list_fn()) #current list
            #wsorted explicit: groups_visible passes flags straight through, and a
            #flagless call means the theoretical list, not membership.
            groups=self.groups_visible(wsorted=True) #NA never listed (rule C)
            img_mod=''
            instructions+=' '+_("(by {context})").format(context=context)
        log.info("Going to sort these items: {items}".format(items=self.first_sort))
        if not macrosort:
            self.log_pool("sort",self.first_sort)
        log.info("Into these groups: {groups}".format(groups=groups))
        if not self.first_sort or self.ui.exitFlag.istrue():
            return 1
        log.info(f"Getting Runwindow")
        self.ui.getrunwindow() #after we know this will do something
        # Cover the build. getrunwindow() returns with BOTH windows hidden here
        # (no msg passed, and the msg path is gated on a mature repo anyway), so
        # nothing at all is viewable while build_sort_layout and the first
        # present_group/present_sense run — long enough on an image-heavy page
        # for guardvisible to fire at 15s and reveal the HALF-BUILT page: a
        # fullscreen block of theme colour whose only widget is the Exit button
        # in outsideframe. The guard added for the no-window bug thus produces
        # the nothing-but-quit one, because "frame has children" is not the same
        # question as "frame has anything the user can see" (a ScrollingFrame's
        # rows are invisible until reflow). A wait dialog fixes both halves: it
        # covers the build for the user, and it counts as viewable, so the guard
        # stays quiet. presenttosort's existing waitdone() closes it the moment
        # the first item is ready — that call is already in the right place.
        self.ui.runwindow.wait(msg=_("Setting up the sort page…"), thenshow=True)
        try:
            self.groupsFrame, self.buttonframe = self.sort_ui.build_sort_layout(
                self.ui.runwindow, img_mod, self.pageicon(macrosort=macrosort),
                instructions, self, groups, macrosort)
            # log.info("Sort SBF done macrosort={macrosort}".format(macrosort=macrosort))
            """Stuff that changes by lexical entry
            The second frame, for the other two buttons, which also scroll"""
            self.sort_next=[]   # items unsorted from a group on this page
            self._sort_live=True # see _restart_from_sort_page
            while current_list_fn():
                if self.ui.runwindow.exitFlag.istrue():
                    return
                pending=current_list_fn()
                # AN ITEM UNSORTED HERE COMES NEXT (Kent, 2026-11-24), after the
                # one being answered: "Unsort this word/sort group" on a group
                # button puts it on sort_next (sort_buttons.unsort_item).
                nxt=next((i for i in self.sort_next if i in pending),None)
                self.sort_next=[i for i in self.sort_next
                                if i in pending and i is not nxt]
                item=self.presenttosort(nxt if nxt is not None else pending[0],
                                        macrosort=macrosort)
                # log.info("presenttosort done")
                if not self.ui.runwindow.exitFlag.istrue() and item is not None:
                    r=self.sortselected(item, macrosort=macrosort)
                    if r=='restart': # page ended for a reverify: finish as
                        break        # a done page does; maybesort goes on
                    if r: #on restarting to maybesort
                        return
                    self.buttonframe.updatecounts()
        finally:
            self._sort_live=False
            # presenttosort normally closes the wait, but it can return before
            # reaching its waitdone() (exitFlag, or an empty sortitem), and the
            # returns above leave by other doors. A dialog left up over the
            # sorted page would look exactly like the hang we are chasing.
            try:
                self.ui.runwindow.waitdone()
            except Exception as e:
                log.info("could not close the sort-build wait: %s", e)
        if macrosort: #generalize
            self.program.alphabet.save_settings()
            self.program.settings.storesettingsfile('alphabet')
        self._end_page_keep_window() # maybesort opens the next page
        return 1
    def _end_page_keep_window(self):
        """A page is done and maybesort opens the next one: KEEP the run window
        for it. Each page used to quit its window, which webview only hides
        (never frees), so getrunwindow found it gone and built another — one
        new native window per page, ~10 open files each, until a long session
        died with "Too many open files" (Kent 2026-12-03, 2026-12-14). The next
        getrunwindow reuses this one (hides it, empties it, covers it with the
        wait); if no page follows, the flow's own quit closes it as before."""
        rw=self.ui.runwindow
        try:
            rw.cancel_drive_work()
        except Exception:
            pass
        log.info("page done; run window %s kept for the next page",
                 getattr(rw,'_wid','?'))
    def re_presort(self):
        self.program.status.presorted(False)
        self.runcheck()
    def reverify_glyph(self,glyph=None):
        """Unverify a letter so the next pass brings it back up to verify.

        glyph names WHICH letter — the letter distinguish page's context menu
        passes the one the user right-clicked (Kent 2026-07-28). Without it the
        current letter is used, and the user is asked only when that isn't a
        verified one. (The no-argument path also used to raise
        UnboundLocalError: glyph was bound only inside the ask branch, so
        reverifying the CURRENT letter — the normal case — never worked.)"""
        done=self.program.alphabet.glyphdict()[self.cvt]
        if glyph is None:
            glyph=self.program.alphabet.glyph()
        if glyph not in done:
            w=self.getglyph(toverify=True,purpose='verify') #assumes system cvt
            w.wait_window(w)
            glyph=self.program.alphabet.glyph()
            if glyph not in done: #i.e., still
                log.info(_("I asked for a glyph, but didn’t get one ")+''
                        f"({glyph} not in {done}).")
                return
        log.info("Reverifying letter ‘%s’, at user request.",glyph)
        self.program.alphabet.mark_glyph_not_done(glyph)
        # Make it the CURRENT letter too: maybesort verifies the current glyph
        # when it's still to-verify, else the first of the list — so without
        # this a right-click on one letter could send the user to another.
        self.program.alphabet.glyph(glyph)
        self.program.alphabet.save_settings()
        # done.remove(group)
        # self.program.status.verified(done)
        self.reverifying=True
        self.runcheck()
    def reverify_group(self,group,check=None,ps=None,profile=None):
        """Unverify a NAMED group and re-run the check, so it comes back up to
        verify. The context-menu counterpart of reverify() (which works on
        whatever group is current, asking when that isn't a verified one).

        check/ps/profile locate the group when it isn't in the current slice:
        the macrosort page spans ps and profile, so the group in front of the
        user often lives elsewhere, and unverifying it in the current node
        would hit an unrelated group of the same name. Omitted parts mean
        'current' — which is all the distinguish page needs, since its pair is
        drawn from this slice's verified groups."""
        if ps and ps!=self.program.slices.ps():
            self.program.slices.ps(ps) #also makes profile ok, renews senses
        if profile and profile!=self.program.slices.profile():
            self.program.slices.profile(profile)
        if check and check!=self.program.params.check():
            self.program.params.check(check)
        self.program.status.group(group)
        check=self.program.params.check()
        # SHOW THE MOVE. Reverifying from a letter page sets ps/profile/check to
        # the group's, but the main window's prose and board kept the old ones,
        # so Sort! seemed to ignore the cell they showed (Kent 2026-11-30: board
        # on CVC V1, Sort! went to CVCCVC V2).
        status=getattr(getattr(self.program,'mainwindow',None),'status',None)
        for fn in ('update_all_labels','sync_active_cell'):
            try:
                getattr(status,fn)()
            except Exception as e:
                log.info("status frame not refreshed after reverify (%s: %r)",fn,e)
        log.info("Reverifying group at user request (menu): "
                "{check}-{group} (ps={ps}, profile={profile})".format(
                    check=check,group=group,ps=self.program.slices.ps(),
                    profile=self.program.slices.profile()))
        if group in self.program.status.verified():
            # Through update(), not by editing the done list in place, so the
            # group's distinctions go with its verification (analysis.py,
            # StatusDict.update). Status only, as before: the LIFT codes are
            # left for the re-verification itself to rewrite.
            self.program.status.update(group=group,verified=False)
        else:
            log.info("Group ‘{group}’ wasn’t marked verified; re-running the "
                    "check anyway.".format(group=group))
        self.reverifying=True
        if self._restart_from_sort_page():
            return
        self._supersede_pages()
        self.runcheck()
    def _supersede_pages(self):
        """A menu action is about to put a NEW page in the run window. A page loop
        already waiting there (join, verify) must not carry on when its wait is
        released by that teardown: the join page went on to its next pair and built
        it into a destroyed frame, so its buttons landed down the side of the new
        verify page (Kent 2026-12-01, Reverify group mid-join). Bump the page token;
        a loop that wakes to a changed token returns 'superseded' and touches nothing."""
        self._page_gen=getattr(self,'_page_gen',0)+1
    def _superseded(self,gen):
        if getattr(self,'_page_gen',0)!=gen:
            log.info("page superseded by a menu action; this loop bows out")
            return True
        return False
    def _restart_from_sort_page(self):
        """From a sort page whose loop is running (e.g. macrosort), hand the
        work back to THAT loop, as 'Resort' does: close the item on show,
        unsorted, and sortselected ends the page so maybesort re-runs on the
        new state. Starting runcheck here instead nested a second loop on a
        new thread, and both parked on verify pages over one window — only
        one answerable (hang, 2026-11-24). False when no sort page is live
        (Advanced menu, distinguish page): the caller runs the check itself."""
        if not getattr(self,'_sort_live',False):
            return False
        shown=getattr(self,'sortitem',None)
        try:
            if shown is None or not shown.winfo_exists():
                return False
            self._restart_advance=True
            shown.destroy()
            log.info("Ending the live sort page so its loop goes on to verify")
            return True
        except Exception as e:
            self._restart_advance=False
            log.info("could not end the live sort page (%s); running the "
                     "check instead", e)
            return False
    def reverify(self,ask=False):
        """Unverify a group and re-run the check. ask: choose the group in a
        dialog (Advanced → Reverify group (select)); else the current one,
        asking only when it isn't a verified one. ("Reverify current group"
        is reverify_group, which never asks.)"""
        group=self.program.status.group()
        check=self.program.params.check()
        log.info("Reverifying a group, at user request: {check}-{group} (ask={ask})"
                    "".format(check=check,group=group,ask=ask))
        if self.program.params.cvt()=='σ':
            # The check here is the form ('lc'), nothing to choose, and the
            # profile class is the current one (chosen on the status table;
            # Kent 2026-11-13). It asked for the check, an ftype.
            pass
        elif check not in self.program.status.checks(wsorted=True):
            self.getcheck() #guess=True
        done=self.program.status.verified()
        if ask or group not in done:
            log.info("Group ({group}) not in groups ({done}); asking."
                    "".format(group=group,done=done))
            w=self.getgroup(wsorted=True,purpose='verify')
            w.wait_window(w)
            group=self.program.status.group()
            if group not in done: #i.e., still
                log.info("I asked for a framed tone group, but didn't get one.")
                return
        # Through update(): the group's distinctions go with its verification.
        self.program.status.update(group=group,verified=False)
        self.reverifying=True
        self._supersede_pages()
        self.runcheck()
    def verifyselected(self, macrosort=False):
        selected=self.buttonframe.get_selected()
        log.info("verifyselected removing {selected}".format(selected=selected))
        if macrosort:
            for item in selected:
                self.program.alphabet.remove_item_from_glyph(item, self.group)
        else:
            # Only macrosort calls this. Raising a STRING is itself a
            # TypeError, and the line after it read undefined names.
            # Unsorting the selected words here is unbuilt.
            raise NotImplementedError("verifyselected without macrosort "
                                      "should unsort; not built yet")
        self.maybewrite()
    def verify(self,menu=False,macrosort=False):
        def updatestatus(verified=False):
            if macrosort:
                log.info("Updating '{group}' status as verified={verified}".format(group=group, verified=verified))
                if verified:
                    self.program.alphabet.mark_glyph_done(group,cvt=self.cvt)
                else:
                    self.program.alphabet.mark_glyph_not_done(group)
                log.info("self.program.alphabet.glyphstoverify()={glyphs}".format(glyphs=self.program.alphabet.glyphstoverify()))
                self.program.alphabet.save_settings()
            else:
                log.info("Updating status with {check}, {group}, {verified}".format(check=check,group=group,verified=verified))
                self.program.status.last('verify',update=True)
                self.updatestatus(verified=verified,writestatus=True)
            self.maybewrite()
        log.info(f"Running verify! {macrosort=} {getattr(self,'reverifying',False)=} "
                f"{type(getattr(self,'reverifying',False))=}")
        """verify group of items sorted into a glyph."""
        """Show items each in a row, users mark those that are different,
        and we remove that group designation from the item (so it
        will show up on the next sorting).
        macrosort: verifying each sort group belongs in glyph
        sort groups: verifying each sense belongs in sort group 
        After all entries have been verified as "the same",
        click a button at the bottom of the screen for "verify", or "these are
        all the same", or some such. register with addresults (or elsewhere?).
        """
        #This function should exit 0 on a window close, 1 on all ok.
        title=[_("Verify {language}").format(language=self.program.settings.languagenames[self.analang])]
        if macrosort:
            item_name=_("Letter")
            img_mod='glyphs'
            groups=list(self.program.alphabet.glyphstoverify()) #needed for progress
            self.group=group=self.program.alphabet.glyph()
            # ONE ROW PER POOL GROUP. Pooled, a letter holds a group once per pool
            # member (profile), each showing the same pool's words, so 'ɪr' listed
            # 'curse' eight times (Kent 2026-11-30). A row's "different" takes its
            # whole unit out (remove_item_from_glyph).
            seen,items=set(),[]
            # Only groups that can be judged now (eligible_members): one sent back
            # to be reverified waits off this page until it is verified again.
            for i in sorted(self.program.alphabet.eligible_members(group)):
                unit=tuple(self.program.alphabet.unit_items(i))
                if unit not in seen:
                    seen.add(unit)
                    items.append(i)
            self.currentsortitems=items
            if group.isdigit():
                title.append(_("letter group"))
            else:
                title.append(_("letter ‘{group}’").format(group=group))
            # Where each was sorted, as the user reads it: pooled, the item's
            # LOCATION name ('final consonant'), not its check code (C1, C6…).
            checks=set()
            for i in items:
                p=self.program.alphabet.parse_verificationcode(i)
                loc=(locations.check_location(p['profile'],p['check'])
                        if self.program.alphabet.pool_key(i) else None)
                checks.add(self.location_label_for(loc,p['check'])[1])
            oktext=_("These all should use the same letter")
            if not group.isdigit():
                oktext+=_(" (currently ‘{group}’)").format(group=group)
            instructions=_("Read this list aloud. Note where each "
                "was sorted ({checks})."
                "\nClick on any with a different "
                "{cvtname} sound in that place.").format(
                    checks=', '.join(sorted(checks)),
                    cvtname=self.program.params.cvtname())
        else:
            check=self.program.params.check()
            checks=[]
            img_mod=''
            checkname=self.program.params.cvcheckname()
            # Users don't know the raw check codes (lc/lx/pl/imp); for syllable
            # sorting (cvt 'S') show only the prose name, and these labels don't
            # take the "sound" grammar that the C/V/T segment labels do.
            is_syl=(self.program.params.cvt()=='σ')
            # What the user READS for the check: pooled, the location's name (Kent
            # 2026-12-01), else the check code; `check` itself stays the code.
            shown=check
            if not is_syl and self.program.params.cvt()!='T':
                try:
                    checkname,shown=self.check_label(check)
                except Exception as e:
                    log.info("verify check label fell back: %s",e)
            if is_syl:
                item_name=self.program.params.cvtname() #e.g. "Syllable Profile"
            else:
                item_name=_("{check} Group").format(check=shown)
            groups=self.groups(toverify=True) #needed for progress
            self.group=group=self.program.status.group()
            if (group=='NA'
                    and not self.program.status._na_is_a_result(check=check)):
                # NA IS NEVER PRESENTED except on an EQUALITY check (Kent
                # 2026-07-30: "it's also presenting as a group. That needs to stop
                # now"). NA is tracked on disk for every check and offered for
                # verification only where the presort's not-equal remainder IS the
                # check's result set. The to-verify list applies that gate when it
                # CHOOSES a group — but this is the site that PRESENTS one, and the
                # group here comes from status.group(), which anything may have set.
                # So enforce the invariant here rather than trusting the caller.
                log.info("Not verifying NA on ‘%s’: without ‘=’ in the check, NA "
                         "is the skip pile — tracked, never presented. Returning "
                         "so the flow picks a real group.",check)
                return 1
            _t0=time.perf_counter()
            # one row per sameSort set; a row's verdict goes to the whole set
            # pooled: the group's words across the pool, each by its own check
            pooled=self.pool_senses_in_group(group,check)
            self.currentsortitems=items=samesort.representatives(self.program,
                    (pooled if pooled is not None else
                        self.program.examples.sensesinslicegroup(group,check)) or [])
            log.info("verify: sensesinslicegroup(%s,%s) → %d items in %.2fs",
                     check, group, len(items or []), time.perf_counter()-_t0)
            self.log_pool("verify '{}'".format(group),items,check)
            # Present the list in a sensible order, not a random pile of words.
            # Alphabetical by the word form; for word-final tests, alphabetical
            # from the END of the word (reverse the key) so like endings group.
            if items:
                _ftype=self.location_ftype(self.get_frame())
                def _formkey(s):
                    try:
                        return (s.formattedform(self.analang,_ftype)
                                or '').casefold()
                    except Exception:
                        return ''
                if self.program.params.is_word_final_check(check):
                    items.sort(key=lambda s: _formkey(s)[::-1])
                else:
                    items.sort(key=_formkey)
            if group == 'NA':
                oktext=_('These all DO NOT have {checkname}').format(checkname=checkname)
                #These words seem to NOT have '{checkname}'.
                instructions=_("Read this list aloud, and click on any that "
                            "DOES have ‘{checkname}’.").format(checkname=checkname)
                title.append(_("for ‘{check}’ (NOT {checkname})").format(check=shown.replace('=','≠'),
                                                            checkname=checkname))
            elif is_syl:
                # Name the specific group being verified, e.g. "consonant
                # initial" / "vowel final" / "2 syllables" — not the raw check.
                desc=self.program.params.syllable_group_name(check,group)
                oktext=_("These are all {desc}").format(desc=desc)
                instructions=_("Read this list aloud. Click on any that are "
                            "NOT {desc}.").format(desc=desc)
                title.append(_("{desc}").format(desc=desc))
            elif shown==checkname: # pooled location: its name IS what's shown
                oktext=_('These all have the same {checkname}'
                            ).format(checkname=checkname)
                instructions=_("Read this list aloud. Click on any with a "
                            "different {checkname} sound.").format(checkname=checkname)
                title.append(_("for ‘{check}’").format(check=shown))
            else:
                oktext=_('These all have the same {checkname} ({check})'
                            ).format(checkname=checkname,check=shown)
                instructions=_("Read this list aloud. Click on any with a "
                            "different {checkname} sound.").format(checkname=checkname)
                title.append(_("for ‘{check}’ ({checkname})").format(check=shown, checkname=checkname))
            if group in self.program.status.verified():
                log.info(_("‘{group}’ already verified, continuing.").format(group=group))
                return 1
            if self.program.params.cvt() == 'T' and not hasattr(self.program, 'examples'):
                log.error(_("Not verifying tone examples which don’t exist."))
                return 
        # The title for this page changes by group, below.
        self.program.status.build()
        last=False
        # Does a group of one still owe a judgement? Only under an '=' check, and
        # `check` exists only on the non-macrosort branch above — a macrosort page
        # verifies sort GROUPS against a letter, which is a different question and
        # keeps the old shortcut. Computed here so the elif below stays readable.
        singleton_still_asks=(not macrosort
                    and self.program.status._na_is_a_result(check=check))
        if not items: #then remove the group
            groups=self.groups(wsorted=True) #from which to remove, put back
            # log.info("Groups: {}".format(self.groups(toverify=True)))
            verified=False
            log.info("Group '{group}' has no examples; continuing.".format(group=group))
            # log.info("Groups: {}".format(self.groups(toverify=True)))
            updatestatus(False)
            log.info("Group-groups: {group}-{groups}".format(group=group,groups=groups))
            if group in groups:
                groups.remove(group)
            # log.info("Group-groups: {group}-{groups}".format(group=group,groups=groups))
            log.debug(f"verify status.groups: {self.program.status.groups(wsorted=True)}")
            self.program.status.groups(groups,wsorted=True)
            log.debug(f"verify status.groups: {self.program.status.groups(wsorted=True)}")
            log.info("All groups: {groups}".format(groups=self.groups(wsorted=True)))
            log.info("Groups to verify: {groups}"
                        "".format(groups=self.groups(toverify=True)))
            return
        elif (len(items) == 1 and not getattr(self,'reverifying',False)
                and not singleton_still_asks):
            # SINGLETONS AUTO-VERIFY, EXCEPT UNDER AN '=' CHECK (Kent 2026-08-25,
            # after finding 'nephew' alone in V1=V2=e, marked verified, never
            # looked at).
            #   AZT categorises before it describes, so the question a one-word
            # page must ask is NOT "is this value e" — the group's VALUE is set
            # later, which is why a new group can be born with an integer name
            # and 'V1=V2=1' is perfectly fine. The unasked question is whether
            # V1=V2 HOLDS FOR THIS WORD AT ALL, and the right answer may be to
            # skip it: the test doesn't apply. Under an '=' check the presort
            # partitions into the equal groups plus a not-equal remainder (NA),
            # so a group of one is precisely where that judgement is still owed —
            # the same reason _na_is_a_result gates NA into the verify loop.
            #   Every other check keeps the shortcut: presorting one word into a
            # group of its own may still be wrong, but that is the price of the
            # convenience, and there is no comparison to make. Tone already works
            # this way — the user says "this word goes in this frame" rather than
            # having the first word auto-seed a group, in case of a grammatical
            # or other clash.
            log.info(_("Group ‘{group}’ only has {count} example; marking verified and "
                    "continuing.").format(group=group,count=len(items)))
            updatestatus(True)
            return 1
        self.reverifying=False
        # Prep message for the wait dialog shown while the (possibly large)
        # verify list builds. It tells the user what they're about to verify
        # and gives the first-page build a visible, acknowledged wait; the
        # window is revealed (waitdone) as soon as the first page is built, then
        # the rest streams in behind it. See build_verify_layout.
        if macrosort:
            prep=_("Preparing the {item_name} ‘{group}’ to verify…").format(
                                            item_name=item_name, group=group)
        elif is_syl:
            prep=_("On the next page, you will verify all the words that are "
                   "{desc}.").format(desc=desc)
        elif group=='NA':
            prep=_("On the next page, you will verify the words that do NOT "
                   "have {checkname}.").format(checkname=checkname)
        else:
            # "{X} words" describes WORDS, so a pooled edge takes the word
            # description ('consonant final words'), not the location's name
            # ('final consonant words', Kent 2026-12-01).
            loc=self.pooled_location(check) if not macrosort else None
            params=self.program.params
            if loc in ('#C','#V'):
                words=params.profile_class_initial_name(loc[1])
            elif loc in ('C#','V#'):
                words=params.profile_class_final_name(loc[0])
            else:
                words=checkname
            prep=_("On the next page, you will verify the {checkname} "
                   "words.").format(checkname=words)
        # build_verify_layout owns the wait dialog now (it drives the first-page
        # build through wait_and_drive_work, which shows the progress bar, then
        # reveals the window); so create the run window WITHOUT a wait here.
        self.ui.getrunwindow()
        """Move this to bool vars, like for sort"""
        if hasattr(self,'groupselected'): #so it doesn't get in way later.
            delattr(self,'groupselected')
        self._verify_ended_by=None # set when the page ends without OK
        if group in groups:
            if len(groups)-1:
                prog_text=_("({count} remaining)").format(count=len(groups))
            else:
                prog_text=_("(last group)")
        else:
            prog_text=None
        self.buttonframe, self.verifycanary = self.sort_ui.build_verify_layout(
            self.ui.runwindow, title, self.pageicon(macrosort), instructions,
            prog_text, img_mod, group, items, self, macrosort, oktext,
            self.min_to_multicolumn, self.buttoncolumns, self.verifybutton,
            join_fn=self.join, prep=prep)
        if self.verifycanary is None:
            return
        if self.ui.runwindow.exitFlag.istrue():
            return
        # Single page: the verify list is slice-bounded (≤MAX_SLICE for syllable
        # prep, one CV-profile in one ps for segmental), so it always fits one
        # page and there is no page transition to wedge XWayland. Wait on the
        # off-screen completion canary; the OK button at the end of the list
        # destroys it. exitFlag = the user quit instead of confirming.
        _gen=getattr(self,'_page_gen',0)
        self.ui.runwindow.wait_window(self.verifycanary)
        if self._superseded(_gen): # a menu action replaced this page
            return 'superseded'
        if self.ui.runwindow.exitFlag.istrue(): #user exited, not hit OK
            return
        log.debug("User selected '{selection}', moving on.".format(selection=oktext))
        ended=getattr(self,'_verify_ended_by',None)
        if ended:
            # No row left, or the group renamed or moved: nothing here for OK
            # to have confirmed. The next pass finds the group empty, or under
            # its new name.
            log.info("verify page for %s ended without OK (%s); not marking "
                     "it verified", group, ended)
        elif macrosort:
            self.verifyselected(macrosort=True)
            if len(self.buttonframe.groupbuttonlist) > 1:
                updatestatus(True)
            else:
                updatestatus(False) #on *finishing* with one/none
        else:
                updatestatus(True)
        # maybesort restarts on this return and opens the next page, in this
        # same window (_end_page_keep_window).
        self._end_page_keep_window()
        return 1
    # Flagging the SECOND-TO-LAST member of a group used to remove the last one
    # with it: at two-or-fewer remaining, one "not this" cleared them all, on the
    # reasoning that a group this broken is best started over. Easier joining
    # makes that much less valuable, and it took the choice away from the user —
    # so it is gated OFF (Kent 2026-08-24), not deleted, in case it earns its way
    # back. Flip to True to restore the old behaviour. Lives on Sort, so it
    # covers SortCV/SortV/SortT alike — verifybutton is shared by all of them.
    REMOVE_REMAINDER_AT_PENULTIMATE=False
    def samesort_join(self,dragged,target):
        """Verify page: `dragged` was dropped on `target`, "same word". Their
        sets become one (samesort.py), and `target`'s row stands for it.
        Returns the senses whose rows the page drops.

        Nothing to copy across: both rows are on this page, so both sets are
        already in this group for this check. Other checks keep each member's
        own data, as leaving a set does (the replicate rule in
        agenda/azt/verify_page_join_same_word.md); the next write fans out."""
        samesort.join(self.program,dragged,target)
        self.maybewrite()
        gone=[s for s in samesort.covered_by(self.program,[target],
                                             self.currentsortitems)
                if s is not target]
        self.currentsortitems[:]=[s for s in self.currentsortitems
                                    if not any(s is g for g in gone)]
        return gone
    def samesort_split(self,sense):
        """Verify page, the members list behind ×N: `sense` is not the same
        word. It keeps its sort data, so it is still in this group: returns
        the senses that now need rows of their own (samesort.split)."""
        new=samesort.split(self.program,sense,self.currentsortitems)
        self.maybewrite()
        self.currentsortitems.extend(new)
        return new
    def samesort_page(self,display):
        """What a verify row needs for its sameSort set: its members, how to
        show one, and the join/split above. `display(sense)` is the row text."""
        return {'members':lambda s:samesort.members(self.program,s),
                'text':display,
                'join':self.samesort_join,
                'split':self.samesort_split}
    def verifybutton(self,parent,sense,row,column=0,label=False,**kwargs):
        """This should maybe take examples as input, rather than senses"""
        # This must run one subcheck at a time. If the subcheck changes,
        # it will fail.
        # should move to specify location and fieldvalue in button lambda
        def drop_row(why):
            """Take this word's row off the page. The page ends only when NO
            row is left: every path here used to end it at one word left, so
            fixing one word closed a page that still had a word to verify, and
            verify() then recorded the group verified (Kent 2026-11-12). The
            OK button is what confirms; `_verify_ended_by` tells verify() it
            wasn't pressed."""
            if sense in self.currentsortitems:
                self.currentsortitems.remove(sense)
            log.info("verify row dropped (%s): %s; %d left", why, sense.id,
                     len(self.currentsortitems))
            if not self.currentsortitems:
                self._verify_ended_by=why
                self.verifycanary.destroy()
            else:
                # its slot becomes a space a card can be moved into (Kent 2026-12-03)
                try:
                    self.program.sort_ui.vacate_verify_cell(bf or b)
                except Exception as e:
                    log.info("verify row space not left: %s",e)
            (bf or b).destroy()
        def notok():
            # Syllable PREP (Task 1): a flagged word doesn't belong in this group;
            # MOVE it to its correct group (the misfit rule) instead of just
            # un-sorting it. Booleans flip to the other value; count asks ±1.
            pv=getattr(self,'_prep_verify',None)
            if pv:
                sl,check,group,idx=pv
                if check=='syls':
                    # Outline the clicked word so the chooser visibly refers to
                    # it. Recolouring the button background did nothing: in
                    # several themes activebackground == background (a no-op), and
                    # the illustration covers the face anyway. Use the button's
                    # focus-highlight BORDER instead — the same mechanism the prep
                    # board uses for unverified cells, which DOES render — in the
                    # theme accent ('highlight') colour. Restore on Cancel;
                    # Shorter/Longer destroy the button, so only Cancel restores.
                    orig_ht=b['highlightthickness']
                    orig_hb=b['highlightbackground']
                    b.configure(highlightthickness=3, highlightbackground=
                                getattr(b.theme,'highlight',None) or b.theme.white)
                    b.update_idletasks() # paint before the modal chooser opens
                    new=self.sort_ui.ask_syllable_count(self.ui.runwindow,
                                                        int(group))
                    if new is None:
                        if b.winfo_exists():
                            b.configure(highlightthickness=orig_ht,
                                        highlightbackground=orig_hb) #restore
                        return #leave the word where it is
                    sl.move_misfit(sense,check,target=str(new))
                else:
                    sl.move_misfit(sense,check)
                self.maybewrite()
                drop_row('moved to its other prep group')
                return
            if self.REMOVE_REMAINDER_AT_PENULTIMATE and len(
                        self.currentsortitems) <= 2:
                for i in list(self.currentsortitems): #copy: the call mutates it
                    self.removeitemfromgroup(i,sorting=True,write=False)
                self.currentsortitems.clear()
            else:
                self.removeitemfromgroup(sense,sorting=True,write=False)
            # Removing the penultimate member just leaves a group of one, which
            # the user may keep or clear as they like.
            self.maybewrite()
            drop_row('not in this group')
        def class_escape():
            """Right-click on the syllable PROFILE verify page → the same four
            one-axis moves the sort page offers (flip word-initial / flip
            word-final / Shorter / Longer). Kent 2026-07-29: the sort page could
            say "this doesn't belong in C2V at all" and the verify page that
            follows it could not, though that is where you see the misfit.
            Advancing here means dropping the row, exactly as notprofile does —
            NOT _notprofile_advance, since nothing is mid-sort on this page."""
            return lambda: drop_row('moved out of its profile class')
        def notprofile():
            """Right-click → 'Not {profile}': this word doesn't belong to this CV
            profile at all. The sort page has had this escape hatch as a button
            since 1.4.2; the verify page had none, so a mis-profiled word could
            only be un-SORTED here (left click), which sends it straight back to
            be sorted into the same wrong profile (Kent 2026-07-28).

            Same call as the sort-page button, minus the advance flag (nothing is
            mid-sort here), then take the word off THIS page exactly as the
            syllable-misfit path above does."""
            log.info("Not-profile (verify page) for %s", sense.id)
            self.unverify_profile(sense,advance=False)
            drop_row('not this profile')
        if 'font' not in kwargs:
            kwargs['font']='read'
        if 'anchor' not in kwargs:
            kwargs['anchor']='w'
        #This should be pulling from the example, as it is there already
        check=self.program.params.check()
        frame=self.get_frame()
        def display(s):
            return s.formatted(self.analang, self.glosslangs,
                               self.location_ftype(frame), frame)
        # No ×N in the text: the row carries it as a control of its own, which
        # opens the set's members (sort_ui.build_verify_button).
        text=display(sense)
        if self.program.settings.lowverticalspace:
            ipady=0
        else:
            ipady=15*self.theme.scale
        # No macrosort test is needed — that page builds its rows from
        # SortButtonFrame (groups), never from here (words).
        profile=self.program.slices.profile()
        menu_items=[]
        if self.cvt=='σ':
            # SYLLABLE pages. The PROFILE page gets the class escape the sort page
            # has always had — "this word isn't in this class at all" — because the
            # verify page is where a misfiled word is actually noticed, and it had
            # no way to say so (Kent 2026-07-29). The PREP checks get nothing, and
            # need nothing: #C/C# are closed binaries whose only wrong answer is
            # the flip a left click already performs, and syls has its own
            # longer/shorter chooser (see notok's _prep_verify branch above).
            if not self.program.params.is_syllable_primitive_check(check):
                # The moves themselves, not an entry that opens a window to show
                # them (Kent 2026-08-21). class_escape() now just returns its
                # `gone` callback for the items to run after the write.
                menu_items.extend(self.sort_ui.class_escape_items(
                            self,sense,on_applied=class_escape()))
        elif profile and self.offers_not_profile():
            # Segmental/tone: leave the CV profile entirely (the sort page's
            # 'Not {profile}' button, sort_buttons.getanotherskip).
            menu_items.append((self.not_profile_label(), notprofile))
        b, bf = self.sort_ui.build_verify_button(
            parent, text, sense, label, notok, row, column, ipady,
            menu_items=menu_items, sameset=self.samesort_page(display),
            **kwargs)
    def reset_selected(self):
        for k in self.groupvars:
            self.groupvars[k].set(False)
    def get_selected(self):
        return [k for k in self.groupvars
                if self.groupvars[k] is not None #necessary?
                if self.groupvars[k].get() #only those marked True
                ]
    def group_pairs_to_distinguish(self, macrosort=False):
        if macrosort:
            # NA is NOT a letter and must never be offered as one side of a
            # distinction pair (Kent 2026-07-27: a 'C2=NA' turned up in the
            # macrosort distinction section). A 'skip' during macrosort marks
            # the item NA (sortselected: category 'skip' → 'NA') and calls
            # mark_item_glyph(item,'NA'), so an 'NA' key can legitimately
            # exist in glyph_members — we STORE that, we just never SHOW it.
            # For checks without '=', NA means only "the user skipped this",
            # and those words come back solely when the user asks for them
            # (tryNAgain), which removes the NA as it goes. Every sibling
            # surface already filters it: items_existing / items_present
            # (alphabet.refresh_items) and pending_distinctions.
            groups=[g for g in self.program.alphabet.glyphs() if g != 'NA']
        else:
            groups=[i for i in self.program.status.verified() if i != 'NA']
        return set(itertools.combinations(groups, 2))
    def to_distinguish(self, macrosort=False, **kwargs):
        if macrosort:
            d=self.program.alphabet.distinguished_by_cvt()
            #whatever ordering was stored, remove either if there
            return self.group_pairs_to_distinguish(macrosort=True)-d-{(y,x) for x,y in d}
        # non-macrosort: shared with macrosort eligibility (analysis.py). Keys off
        # THIS slice's verified groups (kwargs), fixing the old current-slice bug.
        return self.program.status.pending_distinctions(**kwargs)
    def _group_in_glyph(self,group):
        """Is this slice's `group` a member of a letter? Pooled, any member of its
        pool group counts (the letter may hold the item of another profile)."""
        try:
            a=self.program.alphabet
            code=a.verificationcode(group=group)
            if a.glyph_of_item(code):
                return True
            key=a.pool_key(code)
            if key is None:
                return False
            return any(a.pool_key(i)==key
                       and a.parse_verificationcode(i)['group']==str(group)
                       for ms in a.glyph_members().values() for i in ms)
        except Exception as e:
            log.info("letter membership of %r unknown (%s); join direction as before",
                     group,e)
            return False
    def join_groups(self,pair,macrosort=False,keep=None,on_done=None):
        """Join two groups: move one into the other, per the direction rules.

        `keep` names the group that SURVIVES, for a caller that knows the user's
        intent — dropping A onto B means B (Kent 2026-08-24). Segmental joins
        have never had a good way to decide direction, so the rule below is a
        tiebreak rather than a judgement; an explicit drop beats it. The join
        PAGE passes nothing, because a pair on that page carries no direction,
        and so keeps the old behaviour exactly.

        Lifted out of `join()`'s closures 2026-08-24 (Kent) so a caller that is
        NOT the join page — the sort page's drag-and-drop — can join a pair. The
        join page still routes through here, so its behaviour is unchanged; every
        value the closures used to capture is derived here instead (`img_mod`
        from macrosort, `check` from params, the button class from sort_ui)."""
        img_mod='glyphs' if macrosort else ''
        check=self.program.params.check()
        if not macrosort: # DIAG: the joined pair isn't "lost" (maybesort Maybe Verify)
            self._last_join=tuple(pair)[:2]
        def finish():
            # The join PAGE is done once a pair is joined, so quitting its run
            # window was the whole ending. A caller that stays open — the sort
            # page, after a drag-join — passes on_done instead and repairs
            # itself in place (Kent 2026-08-24: drop A on B → delete A, refresh
            # B; no full rebuild, no closing the page).
            if on_done:
                on_done()
            else:
                self.ui.runwindow.on_quit()
        def _do_join(lpr):
            # lpr=[remove, keep]: move the first group into the second.
            self._join_kept=lpr[1] # a caller's repair may have asked for the other
            log.info("Joining {lpr} (macrosort={macrosort}).".format(lpr=lpr, macrosort=macrosort))
            msg=_("Now we’re going to move group ‘{group1}’ into "
                "‘{group2}’, removing ‘{group1}’ and marking ‘{group2}’ unverified.").format(group1=lpr[0], group2=lpr[1])
            self.ui.runwindow.wait(msg=msg)
            """All the senses we're looking at, by ps/profile"""
            if not macrosort:
                # async path: drive_work owns the wait dialog and closes it
                # via waitdone() on StopIteration — do NOT waitdone() here.
                def join_pair_done():
                    self.program.settings.reloadstatusdata_cleanup()
                    self.updatestatus(group=lpr[1],
                                    verified=False,
                                    writestatus=True)
                    # The joined-into group keeps its glyph MEMBERSHIP (Kent
                    # 2026-07-10: a join unverifies the group in its check and
                    # in its glyph — it never un-macrosorts it). So mark that
                    # glyph not-done here; the existence-keyed cull leaves the
                    # membership in place.
                    try:
                        _item=self.program.alphabet.verificationcode(group=lpr[1])
                        _glyph=self.program.alphabet.glyph_of_item(_item)
                        if _glyph:
                            self.program.alphabet.mark_glyph_not_done(_glyph)
                            self.program.alphabet.save_settings()
                            log.info("Glyph %r unverified "
                                     "(member %s changed by join)",_glyph,_item)
                    except Exception as e:
                        log.info("join glyph-unverify skipped: %s",e)
                    self.did[f'join{img_mod}']=True
                    finish()
                self.ui.runwindow.drive_work(
                    self.updatebygroupsense(*lpr),
                    on_done=join_pair_done)
                return
            # synchronous path: guarantee the dialog closes even if join_glyphs raises
            try:
                log.info(f"Running join_pair! {macrosort=}")
                self.program.alphabet.join_glyphs(*lpr)
                log.info(f"join_pair done {macrosort=}")
                self.did[f'join{img_mod}']=True
            finally:
                self.ui.runwindow.waitdone()
            finish()
        # Syllable PROFILE join: both sides are REAL CV profiles (no isdigit
        # placeholder to break the tie — the picker+scrub keep integers out), so
        # the DIRECTION is a linguistic call: CVCV→CVCCV and CVCCV→CVCV are NOT
        # the same result, and one corrupts correct data. Ask which is correct
        # rather than picking by lexicographic accident. See ADR 0003.
        if self.cvt=='σ' and not self.program.params.is_syllable_primitive_check():
            counts={g:len(self.getsensesincheckgroup(check=check,group=g))
                    for g in pair}
            def _on_choose(winner):
                loser=next(g for g in pair if g!=winner)
                _do_join([loser,winner])   # [remove, keep]
            self.sort_ui.choose_join_direction(
                self.ui.runwindow, self.sort_ui.group_button_class(macrosort),
                self, list(pair), counts,
                _on_choose)  # on_back=None → just close, back to the join page
            return
        # Segmental/other: choose remove-vs-keep between the two EXISTING names
        # (lpr=[remove, keep] — first is removed into second).
        # THE ALPHABET WINS (Kent 2026-12-03): when exactly one of the two is
        # already a member of a letter, it keeps its name — over a drop's
        # direction and the tiebreak below — so the join keeps the alphabet.
        if not macrosort:
            glyphed=[g for g in pair if self._group_in_glyph(g)]
            if len(glyphed)==1:
                if keep and keep!=glyphed[0]:
                    log.info("Join: keeping %r (a letter member) rather than %r, "
                             "the group dropped on",glyphed[0],keep)
                keep=glyphed[0]
        if keep and keep in pair:
            # The caller knows which one the user meant to keep — a drop onto B
            # says B. Beats the tiebreak below, which exists only because there
            # was no way to know.
            _do_join([next(g for g in pair if g!=keep), keep])
            return
        # Rank:
        #   1. digit placeholder first → unnamed placeholder removed into a real name;
        #   2. between two real names, the LONGER is removed into the SHORTER (simpler)
        #      one ('g' + 'gu' → keep 'g'), not the lexicographic accident of key=str;
        #   3. equal length → lexicographic tiebreak (stable, arbitrary as before).
        _do_join(sorted(pair, key=lambda g: (0 if str(g).isdigit() else 1,
                                             -len(str(g)), str(g))))
    def join(self,macrosort=False,sortgroup=None):
        def move_on_cleanly():
            # self.ui.runwindow.withdraw()
            # self.last_pair=pair_frame.winfo_children()
            # self.last_pair=self.current_pair
            for w in self.current_pair:
                buttons[w].grid_remove() #don't destroy buttons with canary
            # for w in pair_frame.winfo_children():
            #     w.grid_remove() #don't destroy buttons with canary
            self.canary.destroy()
        def join_pair():
            # Body lifted to Sort.join_groups 2026-08-24, so callers other than
            # this page (sort-page drag-and-drop) can join a pair. Behaviour
            # here is unchanged — this page still supplies the pair.
            self.join_groups(self.current_pair, macrosort=macrosort)
        def distinguish_pair():
            if macrosort:
                self.program.alphabet.distinguish(self.current_pair)
                self.program.alphabet.save_settings()
            else:
                self.program.status.distinguish(self.current_pair)
                self.program.status.store()
            move_on_cleanly()
        def get_pairs():
            return sorted(self.to_distinguish(macrosort=macrosort))
        log.info("Running join! macrosort={macrosort}".format(macrosort=macrosort))
        """This window allows the user to join groups that sound the same. """
        """This should move to a presentation of permutations (choose two), so
        the user gets a series of "are x and y the same (or different?)?"
        questions that can be easily answered, that we can force to be addressed
        thoroughly (rather than let the user decide that he has looked at each).
        """
        #This function should exit 1 on a window close, 0/None on all ok.
        cvt=self.program.params.cvt()
        check=self.program.params.check()
        ps=self.program.slices.ps()
        profile=self.program.slices.profile()
        pairs=get_pairs()
        if sortgroup: #sometimes we just limit this to one group
            pairs=[g for g in pairs if sortgroup in g]
        npairs=len(pairs) #leave this alone, for progress
        if not pairs:
            log.debug("No groups to distinguish!")
            return
        self.ui.getrunwindow()
        oktext=_('These are each different from the other(s)')
        if macrosort:
            img_mod='glyphs'
            title_mod="Letter"
            title_mod_2=''
        else:
            img_mod=''
            title_mod="Sort"
            title_mod_2=f" ('{self.check_label(check)[1]}')" # pooled: the location's name
        buttonclass = self.sort_ui.group_button_class(macrosort)
        title=_("Review {title} Groups{mod}").format(title=title_mod,mod=title_mod_2)
        self.progress, response_button_frame, pair_frame = \
            self.sort_ui.build_join_layout(
                self.ui.runwindow, title, self.pageicon(), img_mod)
        self.sort_ui.build_join_buttons(
            response_button_frame, img_mod, join_pair, distinguish_pair)
        buttons={}
        # self.last_pair=[]
        _gen=getattr(self,'_page_gen',0)
        while pairs:
            self.progress.current(1 -len(pairs)/npairs)
            self.current_pair=pairs[0]
            log.info("Working on {pair} {count} remaining "
                    "of {total}".format(pair=self.current_pair, count=len(pairs), total=npairs))
            self.canary = self.sort_ui.build_join_pair(
                pair_frame, buttonclass, self, self.current_pair, buttons)
            # Reveal the kiosk run window — getrunwindow() created it withdrawn,
            # and join (unlike sort's presenttosort) never deiconified it, so
            # wait_window blocked on a window the user could never see/dismiss.
            # Mirror presenttosort: waitdone (in case a wait covered the build),
            # then deiconify + render.
            self.ui.runwindow.waitdone()
            self.ui.runwindow.deiconify()
            self.ui.runwindow.update_idletasks()
            pair_frame.wait_window(self.canary)
            if self._superseded(_gen): # a menu action replaced this page
                return 'superseded'
            if self.did[f'join{img_mod}']:
                return 1
            if self.ui.runwindow.exitFlag.istrue():
                log.info("Runwindow exited.")
                return
            pairs=get_pairs()
        self._end_page_keep_window() # maybesort opens the next page
        return 1
    def tryNAgain(self):
        check=self.program.params.check()
        if check in self.program.status.checks():
            senses=self.getsensesincheckgroup(group='NA')
        else:
            #Give an error window here
            log.error("Not Trying again; set a check first!")
            self.ui.getrunwindow(msg=_("Resetting unSorted items"))
            buttontxt=_("Sort!")
            text=_("Not Trying Again; set a tone frame first!")
            self.sort_ui.label(self.ui.runwindow.frame, text=text).grid(row=0,column=0)
            # This branch builds an error page and RETURNS to the event loop, so
            # nothing downstream reveals anything. On a mature repo getrunwindow
            # opened a thenshow wait that nobody ever closes — and a viewable
            # wait window suppresses guardvisible by design, so the user is left
            # with "Resetting unSorted items" forever, over a message they never
            # see. On a new repo no wait opened, so nothing is visible at all.
            self.ui.runwindow.waitdone()
            if not self.ui.runwindow.exitFlag.istrue():
                self.ui.runwindow.deiconify()
                self.ui.runwindow.update_idletasks()
            return
        for item in senses:
            self.removeitemfromgroup(item)
        self.runcheck()
    def __init__(self, **kwargs):
        super().__init__(**kwargs) #is this needed?

