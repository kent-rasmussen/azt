# coding=UTF-8
"""Sort button frame widgets, extracted from ui_shell.py to break
circular dependencies between sorting_engine and ui_shell."""
from utilities.i18n import _
from utilities import logsetup
log=logsetup.getlog(__name__)
from frontend import ui
from utilities import file, executables
from backend.core import locations
try:
    from io_put import sound
except Exception as e:
    # optional (pyaudio & friends): sorting must work on a nosound machine —
    # this import killed boot on any install where pyaudio failed (2026-07-16).
    sound=None
    log.info(f"sound stack unavailable ({e}); play buttons will fall back "
             "to plain labels")


# A frame that lays out buttons takes BOTH its own grid options and the ones
# meant for its children, told apart by a leading `b`: `bpadx` is the button's
# padx, `padx` is the frame's. This strips the prefix so the child gets plain
# grid options.
#
# HERE, NOT IN A BACKEND. It used to be `ui.GridinGridded.promotegridbkwargs(
# True, **kwargs)` — reaching into ui_tkinter for a helper and passing `True`
# as `self`, because it is really a static function. That made a pure dict
# transform into a backend dependency, and the webview backend has no such
# class, so this line raised there. The backend-parity audit found it
# (2026-09-11) and my first fix was to add the class to webview too — which
# propagates the dependency instead of removing it, the same mistake as
# copying the image list. Kent: "I think that's a tkinter-internal function...
# What would we do with it in webview?" Nothing: the naming convention is the
# APP's, so it belongs with the app code that uses it.
#
# ui_tkinter keeps its own copy for its own widgets. That is not duplication
# to worry about — the convention is `'b' + name` and has not changed.
_GRID_KWARGS = {'sticky', 'row', 'rowspan', 'column', 'columnspan', 'colspan',
                'r', 'c', 'col', 'padx', 'pady', 'ipadx', 'ipady',
                'gridwait', 'draggable', 'droppable', 'dragthreshold'}
_CHILD_BUTTON_GRID_KWARGS = {'b' + k for k in _GRID_KWARGS}


def promote_button_gridkwargs(**kwargs):
    """`bpadx` -> `padx`, leaving every other key alone."""
    return {(k[1:] if k in _CHILD_BUTTON_GRID_KWARGS else k): v
            for k, v in kwargs.items()}


class SortButtonFrame(ui.ScrollingFrame):
    """This is the frame of sort group buttons."""

    #: EVERY LIVE FRAME, so a settings change can reach the page the user is
    #: looking at. Nothing else holds one: `sort_ui` builds them into LOCAL
    #: variables (`:466`, `:699`) and returns one from `make_button_frame`,
    #: so `buttoncolumns` had no way of finding the layout it governs — which
    #: is half of why that setting read as dead for two months.
    #: Entries are dropped lazily in `relayout_all`: a frame dies with its
    #: window and gets no say in it, so the list is pruned when it is walked
    #: rather than by anything hooking destruction.
    _live = []

    def regrid_group_buttons(self):
        """Re-grid every group button from its position in the list.

        `index == row` (or row/column, in a multi-column layout) is the
        invariant the whole frame rests on: `addgroupbutton` grids the next
        group at `len(groupbuttonlist)`, so anything that changes positions
        without re-gridding leaves the next addition landing on an occupied
        row — two joins once put "Other V1" two rows back, on top of the
        penultimate group (Kent 2026-08-25).

        Extracted from `removegroupbutton` 2026-09-30, unchanged, because a
        COLUMN-COUNT change needs exactly the same sweep: same list, same
        formula, same skip-if-already-there. One implementation, two callers.

        `max(…,1)` because a zero would be a ZeroDivisionError inside a
        layout refresh, and the setting arrives from a chooser."""
        cols = max(getattr(self, 'buttoncolumns', 1) or 1, 1)
        for i, b in enumerate(self.groupbuttonlist):
            r, c = i//cols, i % cols
            try:
                if (getattr(b, 'row', None), getattr(b, 'column', None)) == (r, c):
                    continue
                b.row, b.column = r, c
                b.grid(row=r, column=c)
            except Exception as e:
                log.info("group button re-grid failed for %s: %s",
                         getattr(b, 'group', b), e)

    @classmethod
    def relayout_all(cls, columns):
        """Apply a new column count to every live frame that takes it.

        MACROSORT FRAMES ARE PINNED AT 1 and must stay that way: two of the
        three branches in `__init__` set `buttoncolumns=1` deliberately (the
        gather and verify pages), and only the ordinary sort branch reads the
        user's setting. So this refreshes the frames that took their value
        from the setting and leaves the others alone — `_columns_from_setting`
        records which, at build time, rather than this having to re-derive
        the branch.

        Returns how many frames were re-laid, so the caller can log whether
        the change reached anything. Before `Sort!` there is no frame and the
        answer is 0, which is correct and not a failure: the next frame built
        reads the setting itself."""
        try:
            columns = max(int(columns), 1)
        except (TypeError, ValueError):
            log.info("not relaying out group buttons: %r is not a column "
                     "count", columns)
            return 0
        done = 0
        for f in list(cls._live):
            try:
                alive = f.winfo_exists()
            except Exception:
                alive = False
            if not alive:
                cls._live.remove(f)
                continue
            if not getattr(f, '_columns_from_setting', False):
                continue        # macrosort/verify: pinned at 1 on purpose
            if f.buttoncolumns == columns:
                continue
            f.buttoncolumns = columns
            f.regrid_group_buttons()
            done += 1
        return done
    def _profile_class_name(self):
        """The current syllable PROFILE CLASS for display in button labels, e.g.
        'C2V' (the stored key is already delimiter-free — see
        compose_profile_class)."""
        return str(self.program.slices.profile())
    def getanotherskip(self,parent,vardict):
        """This function presents a group of buttons for the user to choose
        from, after one for each tone group in that location/ps/profile in the
        database. It provides one for the user to indicate that the word doesn't
        belong in any of those (new group), and one to for the user to
        indicate that the word/frame combo doesn't work (skip).
        This happens only on init; it doesn't need to respond to changing
        groups."""
        def waiting():
            """A word is presented: else a click (a double-click's second)
            would carry over to the next word (_GroupButtonFrame._word_waiting)."""
            try:
                return bool(self.sortitem.winfo_exists())
            except Exception:
                return False
        def firstok():
            if not waiting():
                return
            vardict['ok'].set(True)
            remove(okb) #use this button exactly once
            differentbutton()
            sortnext()
        def different():
            if not waiting():
                return
            vardict['NONEOFTHEABOVE'].set(True)
            sortnext()
        def skip():
            if not waiting():
                return
            vardict['skip'].set(True)
            sortnext()
        def remove(x):
            x.destroy()
        def sortnext():
            self.sortitem.destroy()
        def named(letter):
            """'Other …' → a letter already decided: the new group starts with
            that name instead of the next number (sortselected reads it)."""
            if not waiting():
                return
            self.task._new_group_name=letter
            vardict['NONEOFTHEABOVE'].set(True)
            sortnext()
        def differentbutton():
            vardict['NONEOFTHEABOVE']=ui.BooleanVar()
            press={}
            def remember(event=None):
                press['xy']=(getattr(event,'x_root',None),getattr(event,'y_root',None))
            def other():
                # A SMALL MENU, RIGHT HERE (Kent 2026-12-03): the letters already
                # decided for this cvt that aren't a group on this page, then
                # 'Something else' (the next number, as before). None → as before.
                if not waiting():
                    return
                letters=self.letters_for_new_group()
                if not letters:
                    return different()
                xy=press.get('xy')
                if not xy or None in xy:
                    xy=None
                self.program.sort_ui.post_menu(difb,
                        [(l,lambda l=l:named(l)) for l in letters]
                        +[(_("Something else"),different)], xy)
            difb=ui.Button(bf1, text=newgroup,
                        cmd=other,
                        anchor='w',
                        relief='flat',
                        font='instructions',
                        column=0, row=0, sticky='ew')
            difb.bind('<Button-1>', remember, add='+')
        # Pooled, name the LOCATION (Sort.check_label), not the page profile's check.
        label=getattr(self.task,'check_label',None)
        try:
            name,code=(label(self.check) if label and self.cvt!='T'
                       else (self.program.params.cvcheckname(self.check),self.check))
        except Exception as e:
            log.info("check label fell back: %s",e)
            name,code=self.program.params.cvcheckname(self.check),self.check
        if self.cvt=='T':
            firstOK=_("This word fits in this frame")
        else:
            firstOK=_("This word has {name}").format(name=name)
        # A whole string for the letters page: "Other {check}" + _("Letter")
        # built a phrase from two translations. On a tone sort {check} is the
        # frame's name, as intended.
        if self.macrosort:
            newgroup=_("Other letter")
        else:
            newgroup=_("Other {check}").format(check=code)
        skiptext=_("Skip this item")
        if '=' in self.check and not self.macrosort:
            skiptext+=f" ({self.check.replace('=','≠')})"
        """This should just add a button, not reload the frame"""
        # No "Other" for a location that is not OPEN: a boolean's only
        # alternative is the other label, and a cardinal is corrected by ±1,
        # never founded (the data-type declaration, 2026-10-02). In practice
        # this branch is unreachable: the three primitives never get a sort
        # page — prep runs verify-only pages through maybeverifysyllables, and
        # a miscount goes through ask_syllable_count's Shorter/Longer — so it
        # reads the declaration rather than restating it. The comment here
        # used to say syls "is open: it keeps the normal buttons"; it was never
        # on this page at all (Kent, 2026-10-02: "show me how").
        closed=(self.cvt=='σ'
                and self.program.params.data_type(self.check)!='open')
        # The 'S' PROFILE check: a new group is a new CV-profile WITHIN the class,
        # which must be a REAL, primitive-consistent value — so its new-group
        # affordance is the two-page picker (pick_syllable_profile), never the
        # integer stub add_int_group the other checks use. See ADR 0003.
        syl_profile=(self.cvt=='σ'
                and not self.program.params.is_syllable_primitive_check(self.check))
        bf1=ui.Frame(parent, border=True, row=parent.nrows(), sticky='w')
        if closed:
            pass #fixed groups only; no "Other"/new-group button
        elif syl_profile:
            ui.Button(bf1, text=_("Other {cls} profile").format(
                            cls=self._profile_class_name()),
                        cmd=self.pick_syllable_profile,
                        anchor='w', relief='flat', font='instructions',
                        column=0, row=0, sticky='ew')
        elif not self.groups:
            # log.info("Making None sorted yet button")
            vardict['ok']=ui.BooleanVar()
            okb=ui.Button(bf1, text=firstOK,
                            cmd=firstok,
                            anchor='w',
                            relief='flat',
                            font='instructions',
                            column=0, row=0, sticky='ew')
        else:
            # log.info("Making different button")
            differentbutton()
        # 'Not {profile}' — the presented word doesn't belong in its presorted CV
        # profile; unverify it (clears the profile DATA + sort-group annotation,
        # rebuilds slices) and advance so it's re-derived next presort. In the
        # choice list, after 'Other …' and before 'Skip'. Segmental/tone profile
        # sorts only (the syllable Task-2 has its own profile-class escape below).
        def notprofile():
            todo=self.task.itemstosort()
            if todo:
                self.task.unverify_profile(todo[0])
            sortnext() #advance with NO group chosen → maybesort restarts w/o it
        if (self.program.slices.profile() and self.cvt!='σ'
                and not self.macrosort and self.task.offers_not_profile()):
            bfnp=ui.Frame(parent, border=True, row=parent.nrows(), sticky='w')
            ui.Button(bfnp, text=self.task.not_profile_label(),
                        cmd=notprofile, anchor='w', relief='flat',
                        font='instructions', column=0, row=0, sticky='ew')
        # SORT ONLY — stashed, not removed, for macrosort (Kent 2026-07-27).
        # In sort, 'skip' records a durable judgement about a WORD (taboo /
        # unknown / unpronounceable → NA, which returns only when the user
        # asks via tryNAgain), and for '=' checks the label carries the ≠
        # hint above. A macrosort item is a verified sort GROUP being given a
        # letter: there is no equivalent judgement to record, since the group
        # exists, has member words, and must land in SOME letter or the
        # alphabet is incomplete. Kept rather than deleted in case there is a
        # use we haven't thought of — drop the `if` below (one line) to
        # restore it. Revisit 2026-08-16:
        # the macrosort skip-affordance item
        if not self.macrosort:
            vardict['skip']=ui.BooleanVar()
            # log.info("Making skip button")
            bf2=ui.Frame(parent, border=True, row=parent.nrows(), sticky='w')
            skipb=ui.Button(bf2, text=skiptext,
                            cmd=skip,
                            anchor='w',
                            relief='flat',
                            font='instructions',
                            column=0, row=0, sticky='ew')
        # 'S' profile sort: the escape hatch — "this word isn't in this profile
        # class" — was a button here until Kent 2026-08-21. It is now a right-click
        # on the WORD (sort_ui.build_present_sense → class_escape_items), which is
        # both fewer clicks and the same gesture the verify page uses. The gate it
        # had (cvt 'S', non-primitive check) moved with it.
    def pick_syllable_profile(self):
        """'Other {profile class} profile' — page 1. Offer a short, sane list of
        NEW legal profiles for this class (generated simplest-first, excluding the
        profiles already sorted here), plus 'Other…' → a by-hand entry page.
        Picking one sorts the current word into that real, primitive-consistent
        profile (via sortselected's _pending_new_profile path). See ADR 0003 /
        the CV-group creation-and-merging item."""
        params=self.program.params
        beg,syls,end=params.parse_profile_class(self.program.slices.profile())
        if beg is None:
            log.info("pick_syllable_profile: no profile class set; ignoring.")
            return
        options=params.unused_profiles_for_class(beg,syls,end,limit=12)
        cls=self._profile_class_name()
        w=ui.Window(self,title=_("Which {cls} profile?").format(cls=cls),exit=False)
        ui.Label(w.frame,text=_("Which profile fits this word?"),
                    font='instructions',row=0,column=0,sticky='ew')
        # OPTIONS SCROLL, ESCAPES DON'T — same fix and same reason as
        # sort_ui.ask_group_rename, which this page is the one-word twin of.
        # Twelve options plus two nav rows at font 'normal' ran off the bottom
        # of a short or scaled screen, and the rows lost were the LAST two:
        # 'Other…' and 'Cancel'. This window is exit=False, so losing Cancel
        # leaves no button at all (Kent 2026-08-31, Windows).
        w.frame.grid_rowconfigure(1,weight=1)
        w.frame.grid_columnconfigure(0,weight=1)
        scroll=ui.ScrollingFrame(w.frame,row=1,column=0,sticky='nsew')
        r=0
        for prof in options:
            ui.Button(scroll.content,text=prof,
                        cmd=lambda p=prof:self._resolve_new_profile(w,p),
                        anchor='w',font='normal',row=r,column=0,sticky='ew')
            r+=1
        if not options:
            ui.Label(scroll.content,
                        text=_("(every simple profile here is already used)"),
                        font='instructions',row=r,column=0,sticky='ew')
        # Nav OUTSIDE the scroll, so it is always reachable.
        ui.Button(w.frame,text=_("Other… (set a profile by hand)"),
                    cmd=lambda:self._syllable_profile_freeentry(w,beg,syls,end),
                    anchor='w',relief='flat',font='normal',
                    row=2,column=0,sticky='ew')
        ui.Button(w.frame,text=_("Cancel — go back"),cmd=w.destroy,
                    anchor='w',relief='flat',font='normal',
                    row=3,column=0,sticky='ew')
        # Reflow (grid_propagate(0) → invisible otherwise), but scheduled and
        # only once mapped: reflow drains synchronously and XWayland deadlocks
        # draining into an unmapped window (ui_tkinter.py:1411-1415).
        def _settle(n=10):
            try:
                if not scroll.winfo_exists():
                    return
                if not w.winfo_viewable():
                    if n>0:
                        w.after(50,lambda:_settle(n-1))
                    return
                scroll.reflow()
            except Exception as e:
                log.info("profile-picker list reflow failed: %s", e)
        try:
            w.after_idle(_settle)
        except Exception as e:
            log.info("could not schedule profile-picker reflow: %s", e)
    def _resolve_new_profile(self,w,profile):
        """A profile was chosen/entered: record it so sortselected marks the
        current word into it (the normal new-group path), close the picker, and
        advance by destroying the sort item (ends the sort wait)."""
        self._pending_new_profile=profile
        try:
            w.destroy()
        except Exception:
            pass
        if getattr(self,'sortitem',None):
            self.sortitem.destroy()
    def _syllable_profile_freeentry(self,page1,beg,syls,end):
        """'Other {profile class} profile' — page 2. Type a profile by hand, with a
        warning to work with a linguist and a Back button. The entry is validated
        against the class primitives (word-initial/final + syllable count) before
        it is accepted."""
        page1.destroy()
        params=self.program.params
        p=self.program.sort_ui
        cls=self._profile_class_name()
        # The profiles already IN PLAY for this class (same set the side column
        # lists) — used to EXCLUDE them from the "e.g." examples too, so the hint
        # never suggests one the user is told not to re-enter.
        inplay=sorted(g for g in (self.groups or []) if g not in ('NA',))
        # Example PROFILES (not the class key) in this class — the two simplest that
        # are NOT already in play. legal_profiles_for_class has no upper bound, so
        # even after excluding the in-play ones it still yields more. The class key
        # (C2V) is NOT a typeable profile, so it must never appear here.
        eg=' or '.join(params.legal_profiles_for_class(
                    beg,syls,end,exclude=set(inplay),limit=2))
        w=ui.Window(self,title=_("Set a {cls} profile by hand").format(cls=cls),
                    exit=False)
        warn=ui.Label(w.frame,text='\n'.join([
            _("⚠ Setting a profile by hand is a linguist’s "
            "call — work with your language team."),
            _("A wrong profile mis-describes the "
            "word’s syllable structure."),
            _("This one must be {beg}-initial, {end}-final, and "
            "{n} syllable(s)").format(beg=beg,end=end,n=syls),
            _("(use C and V, e.g. {eg}).").format(eg=eg)]),
            font='instructions',row=0,column=0,columnspan=2,sticky='ew')
        warn.wrap()
        var=p.string_var(value='')
        p.entry_field(w.frame,text=var).grid(row=1,column=0,sticky='ew')
        msg=ui.Label(w.frame,text='',font='instructions',row=2,column=0,
                    columnspan=2,sticky='ew')
        def submit():
            prof=(var.get() or '').strip().upper()
            # VOCABULARY FIRST. profile_fits_class only asks about shape, and
            # _segment_type reads anything that isn't V as a consonant — so
            # 'NAV' passes as C-initial, V-final, 1 syllable, and a typo becomes
            # a real sort group with real words in it (OBT's nml, 2026-09-02).
            bad=params.illegal_profile_symbols(prof)
            if bad:
                msg.configure(text=_("‘{p}’ isn’t made of profile symbols: "
                            "{bad} {isare} not C or V. Please use only C and V "
                            "(for example {eg})."
                            ).format(p=prof,bad=', '.join(
                                    '‘{}’'.format(c) for c in bad),
                                    isare=_("is") if len(bad)==1 else _("are"),
                                    eg=eg))
                return
            if not params.profile_fits_class(prof,beg,syls,end):
                # Say which dimension actually failed and what the entry reads as.
                # The old message asserted all three at once ("isn't C-initial,
                # V-final, 3 syllable(s)") even when only one was wrong — and
                # asserted a single syllable count, when a vowel run can be one
                # syllable or several, so a count is a RANGE (Kent 2026-07-28).
                got_beg,got_end=params.profile_edges(prof)
                lo,hi=params.profile_syllable_range(prof)
                try:
                    want=int(syls)
                except (TypeError,ValueError):
                    want=None
                why=[]
                if not prof:
                    why.append(_("nothing entered"))
                else:
                    if got_beg!=beg:
                        why.append(_("it starts with {got}, not {want}").format(
                                    got=got_beg,want=beg))
                    if got_end!=end:
                        why.append(_("it ends with {got}, not {want}").format(
                                    got=got_end,want=end))
                    if want is not None and not (lo<=want<=hi):
                        if lo==hi:
                            why.append(_("it is {lo} syllable(s), not {want}"
                                        ).format(lo=lo,want=want))
                        else:
                            why.append(_("it is {lo}–{hi} syllables, not {want}"
                                        ).format(lo=lo,hi=hi,want=want))
                msg.configure(text=_("‘{p}’ doesn’t fit {cls}: {why}. Try again."
                            ).format(p=prof or '—',cls=cls,
                                    why='; '.join(why) or _("it doesn’t fit")))
                return
            # New or already-existing profile both flow through the pending path
            # (sortselected's addgroupbutton is guarded against double-adding).
            self._resolve_new_profile(w,prof)
        ui.Button(w.frame,text=_("Use this profile"),cmd=submit,anchor='c',
                    font='instructions',row=3,column=0,sticky='ew')
        ui.Button(w.frame,text=_("← Back"),
                    cmd=lambda:(w.destroy(),self.pick_syllable_profile()),
                    anchor='c',font='instructions',row=3,column=1,sticky='ew')
        # Second column: the profiles already IN PLAY for this class (computed
        # above), so the user can see what NOT to re-enter (this page is for a NEW
        # profile) — the same set excluded from the examples.
        # SCROLLING, not a plain Frame: a class with many groups in play made this
        # column taller than the rows it spans, which stretched rows 0-3 and
        # pushed the buttons to the bottom of the page — and ran the list off it
        # entirely (Kent 2026-08-24). ScrollingFrame sets grid_propagate(0), so it
        # takes the size the GRID gives it and scrolls its content instead of
        # dictating the window's height; the buttons then sit under the field
        # where they belong. Children go in .content (as build_verify_layout does).
        side=ui.ScrollingFrame(w.frame,row=0,column=2,rowspan=4,sticky='nsw',
                    padx=12)
        ui.Label(side.content,text=_("Already in play here —\n"
                    "don’t re-enter these:"),
                    font='instructions',row=0,column=0,sticky='w')
        for i,g in enumerate(inplay or [_("(none yet)")]):
            ui.Label(side.content,text=g,font='normal',row=i+1,column=0,
                        sticky='w')
    def updatecounts(self):
        # log.info("Updating counts for each button")
        for b in self.groupbuttonlist:
            b.updatecount()
    def removegroupbutton(self,group):
        """Drop ONE group's button — the group no longer exists (it was joined
        into another). Delisted as well as destroyed: groupbuttonlist feeds
        updatecounts and groupvars feeds get_selected, so a destroyed-but-listed
        button would raise on the next refresh."""
        for b in [i for i in self.groupbuttonlist if i.group==group]:
            self.groupbuttonlist.remove(b)
            try:
                b.destroy()
            except Exception as e:
                log.info("removegroupbutton destroy failed for %s: %s",group,e)
        self.groupvars.pop(group,None)
        # CLOSE THE GAP. Destroying a button leaves its grid row empty, so the
        # rows stop matching list positions — and addgroupbutton grids the next
        # group at len(groupbuttonlist), which would then land on an occupied
        # row. Re-grid what's left, in order, so index == row again (and the
        # hole doesn't show). The sweep itself is `regrid_group_buttons`, which
        # a column-count change needs identically.
        self.regrid_group_buttons()
    def letters_for_new_group(self):
        """Letters already decided for this cvt that aren't a group on this page
        (sorted); [] on a letters page, tone, syllables, or with no letters yet."""
        if self.macrosort or self.cvt not in ('C','V'):
            return []
        try:
            glyphs=self.program.alphabet.glyphs()
        except Exception as e:
            log.info("no letters for a new group: %r",e)
            return []
        here=set(self.groups or ())|set(getattr(self,'groupvars',{}) or ())
        return sorted(g for g in glyphs
                      if g and not g.isdigit() and g!='NA' and g not in here)
    def addgroupbutton(self,group):
        # log.info("SortButtonFrame addgroupbutton for {group}".format(group=group))
        if self.exitFlag.istrue():
            return #just don't die
        if self.program.settings.lowverticalspace:
            # log.info("using lowverticalspace for addgroupbutton")
            scaledpady=0
        else:
            scaledpady=int(40*self.theme.scale)
        # log.info("This button at row={row}, col={col}".format(row=self.groupbuttons.row, col=self.groupbuttons.col))
        # Count OUR buttons, not the frame's children. winfo_children() also
        # drops by one whenever a button is destroyed — which never happened
        # until drag-join started removing the group it merged away (2026-08-24),
        # after which the next new group button was gridded onto an already
        # occupied row: two joins put "Other V1" two rows back, on top of the
        # penultimate group (Kent 2026-08-25). groupbuttonlist is the real
        # population, and removegroupbutton re-grids it so index == row stays true.
        nbuttons=len(self.groupbuttonlist)
        r,c=nbuttons//self.buttoncolumns,nbuttons%self.buttoncolumns
        kwargs={'group':group} #this may be glyph, item code, or sort group
        if self.macrosort and not self.remove_on_click:
            frame_class=SortGlyphGroupButtonFrame #this takes glyph, calls other
        else:
            frame_class=SortGroupButtonFrame #this takes item code or sort group
        if self.macrosort and self.remove_on_click:
            kwargs=self.program.alphabet.parse_verificationcode(group)
        # Right-click → reverify THIS sort group, where the frame was asked for it
        # (the macrosort verify page). Set after the parse above, which replaces
        # the kwargs dict wholesale. Left click there REMOVES the group from the
        # letter — "this group needs verifying again" had no expression at all
        # (Kent 2026-07-28).
        if self.reverifiable:
            kwargs['reverifiable']=True
        if self.joinable:
            kwargs['joinable']=True
        b=frame_class(self.groupbuttons, self.task,
                        showtonegroup=True,
                        alwaysrefreshable=True,
                        remove_on_click=self.remove_on_click,
                        show_check=self.show_check,
                        row=r,
                        column=c,
                        sticky='w',
                        **kwargs
                    )
        # log.info('group buttons made')
        if not b.hasexample:
            log.info('No example found for {group}'.format(group=group))
            b.destroy()
            return
        # log.info('group button example found')
        b.buttonframe=self #so a button can reach the frame that owns it
        self.groupvars[group]=b.var()
        self.groupbuttonlist.append(b)
        log.debug('Group added: {group}'.format(group=group)) # one line per page instead
    def reset_selected(self):
        for k in self.groupvars:
            self.groupvars[k].set(False)
    def get_selected(self):
        # log.info("{vars}".format(vars=[(i,self.groupvars[i].get()) for i in self.groupvars]))
        return [k for k in self.groupvars
                if self.groupvars[k] is not None #necessary?
                if self.groupvars[k].get() #only those marked True
                ]
    def set_canary(self,canary):
        for b in self.groupbuttons.winfo_children():
            # self.groupbuttonlist: #might be necessary
            b.setcanary(canary)
        self.sortitem=canary
    def reflow(self):
        """Recompute the scroll content's size SYNCHRONOUSLY (vs the debounced,
        <Configure>-driven reflow). Call once the full geometry is settled (after
        the run window's update()): the content is a canvas-embedded frame, so a
        reflow that runs mid-build can pin it to a partial height. With
        ``_hug_content`` set (in __init__), _do_configure_interior also sizes the
        scroll frame's own height to its content's reqheight, so the viewport hugs
        the buttons. Safe no-op if there's no scroll."""
        try:
            self._do_configure_interior()  # scrollregion + canvas size + hug height
        except Exception as e:
            log.info("SortButtonFrame.reflow failed: %s", e)
    def __init__(self, parent, task, groups, *args, **kwargs):
        self.macrosort=kwargs.pop('macrosort',False)
        self.remove_on_click=kwargs.pop('remove_on_click',False)
        self.show_check=kwargs.pop('show_check',False)
        # Hand a reverify context menu to each group button this frame makes
        # (addgroupbutton). Opt-in per page, not per frame class: the sort page's
        # group buttons are ANSWERS to 'which group?' and don't get one.
        self.reverifiable=kwargs.pop('reverifiable',False)
        # Drag one group button onto another to JOIN them. Opt-in per page like
        # reverifiable: the SORT page (macrosort or not) wants it; the macrosort
        # VERIFY page does not, since a row there is a group being checked
        # against a letter, not a group you'd merge.
        self.joinable=kwargs.pop('joinable',False)
        self.task=task
        self.program=self.task.program
        self.groups=groups
        super(SortButtonFrame, self).__init__(parent, *args, **kwargs)
        # The sort (item-at-a-time) page holds a small set of group buttons and
        # wants the scroll viewport to HUG them — so any later content growth (a
        # new group button created mid-sort, or a slow example image) re-sizes the
        # frame and never clips Other/Not-profile/Skip. The macrosort VERIFY page
        # (remove_on_click) can hold many items, so it keeps a fixed scrolling
        # viewport instead. See ScrollingFrame._do_configure_interior.
        self._hug_content = not self.remove_on_click
        """Children of self.runwindow.frame.scroll.content"""
        self.groupbuttons=self.content.groups=ui.Frame(self.content,sticky='ew')
        self.content.anotherskip=ui.Frame(self.content, row=1,column=0)
        """Children of self.runwindow.frame.scroll.content.groups"""
        self.groupbuttons.row=0 #rows for this frame
        self.groupbuttons.col=0 #columns for this frame
        self.groupvars={}
        self.groupbuttonlist=list()
        # entryview=ui.Frame(self.runwindow.frame)
        # """We need a few things from the task (which are needed still?)"""
        # self.task=self.program.status.task()
        """These two methods each take an item and a category, into which the
        item is sorted. This should be generalizable."""
        self.check=self.program.params.check()
        self.cvt=self.program.params.cvt()
        self.maybewrite=self.program.taskchooser.maybewrite
        # `_columns_from_setting` RECORDS WHICH BRANCH ANSWERED, so a later
        # settings change can refresh the frames that took the user's value
        # and leave the two that are pinned at 1 on purpose. Deriving it
        # afterwards would mean re-testing `macrosort`/`remove_on_click`
        # somewhere else and keeping the two tests in step. See
        # `relayout_all`.
        if self.macrosort and not self.remove_on_click:
            msg=[_("Gathering groups"),
                _("On the next screen, you will sort groups of words into letter groups")]
            self.buttoncolumns=1
            self._columns_from_setting=False
        elif self.macrosort:
            msg=[_("Verifying groups"),
                _("On the next screen, you will verify groups of words as belonging together")]
            self.buttoncolumns=1
            self._columns_from_setting=False
        else:
            # Pooled: the location's name (Sort.check_label), not the page
            # profile's check — the final-consonant wait said 'First/only
            # Consonant' (Kent 2026-12-01).
            try:
                by=self.task.check_label(self.check)[0]
            except Exception:
                by=self.program.params.cvcheckname()
            msg=[_("Sorting words"),
                _("On the next screen, you will sort words into groups "
                "by {cvt}").format(cvt=by)]
            self.buttoncolumns=self.task.buttoncolumns
            self._columns_from_setting=True
        # REGISTERED ONCE THE COLUMN COUNT IS SETTLED, so a refresh arriving
        # mid-build cannot find a frame whose `buttoncolumns` is not there yet.
        SortButtonFrame._live.append(self)
        with task.waiting('\n'.join(msg)):
            # Prefetch examples for all groups at once to avoid O(N^2) lookup
            self.program.examples.prefetch_examples(self.groups, **kwargs)

            for i, group in enumerate(self.groups):
                self.addgroupbutton(group)
                task.waitprogress(i * 100 // max(len(self.groups),1))
            log.info("group buttons built: %s", list(self.groupvars))
            if not self.remove_on_click:
                self.getanotherskip(self.content.anotherskip,self.groupvars)
        # Force one scroll reflow now that ALL group buttons + skip exist. The
        # content is a canvas-embedded frame: if a reflow ran MID-BUILD (the event
        # loop pumped during a slow example load for a later group — e.g. the 2 s
        # compound V1=V2 regex/image), it pinned the content window to the partial
        # height; further buttons then grow the REQUESTED height but not the pinned
        # actual height, so content's <Configure> never re-fires and the scrollregion
        # stays clamped to the first button (later buttons + skip clipped,
        # unscrollable). Re-arm a reflow (run window's update() flushes it with the
        # full reqheight) — the verify path does the equivalent via resume_configure.
        try:
            self.content.master.master._configure_interior()
        except Exception as e:
            log.info("SortButtonFrame scroll reflow re-arm failed: %s", e)
class _GroupButtonFrame(object):
    unbuttonargs=['renew','canary','labelizeonselect',
                        'label','playable','unsortable',
                        'alwaysrefreshable','wsoundfile',
                        'showtonegroup', 'remove_on_click',
                        'goback','all_for_cvt', 'on_select',
                        'show_check',
                        'reverifiable', #right-click → reverify THIS group
                        'joinable', #drag THIS group onto another to join them

                        'gridwait', #frame-only: must NOT reach child buttons,
                        #or they grid_remove themselves and never restore
                        #(macrosort glyph-member buttons rendered blank)
                        ]
    defaults={'sticky':'',
                'rowspan': 1,
                'columnspan': 1,
                'border':3, #frame boarder, thickness of black line
                'padx':2, #make this zero, or it will be 0/15... (below)
                'pady':1
            }
    frameargs=['row','column','sticky',
                'rowspan',
                'columnspan',
                'padx',
                'pady',
                'ipadx',
                'ipady',
                'border',
                ]
    # ── Drag one group's button onto another's to join them ─────────────
    # THE WHOLE BUTTON, BOTH ENDS (Kent, 2026-11-24): a drag used to start only
    # from the word button inside a group's frame, and to land only on another
    # one — a drag from, or a release on, the frame's border, picture, letter
    # or cycle button did nothing ("landed on nothing that takes a drop", with
    # the pointer inside the target's button). So every part is wired, each
    # naming the same group.
    @staticmethod
    def join_parts(frame, skip=()):
        """`frame`'s widgets, all the way down, except inside those in `skip`
        (a letter's word buttons, which wire themselves)."""
        out=[]
        try:
            kids=frame.winfo_children()
        except Exception:
            return out
        for w in kids:
            if any(w is s for s in skip):
                continue
            out.append(w)
            out+=_GroupButtonFrame.join_parts(w)
        return out
    def cycle_parts(self):
        """The cycle controls — the refresh button, and on a letter its cycle
        frame — which join_parts' callers leave out: they are not drag SOURCES
        (Kent, 2026-12-16: "the cycle button shouldn't be a drag target; drop
        target is fine"). Unwired, a drop on one still reaches the group frame
        around it."""
        out=[r for r in (getattr(self,'refreshbutton',None),
                         getattr(self,'refresh_frame',None))
             if r is not None]
        for r in out:
            try:
                r.no_drag() #the frame around it is draggable: block the walk up
            except Exception as e:
                log.info("cycle control left draggable (%s): %s",
                         type(r).__name__,e)
        return out
    def join_dnd_on(self, widgets):
        """Make each of `widgets` a drag source and a drop target for joining
        this group. `dragthreshold` keeps a click a click: these buttons sort a
        word on click, cycle on the refresh button, and may carry a right-click
        menu, and the dnd layer otherwise starts the drag on ButtonPress.
        Every one names THIS frame as its `dnd_owner`, so the drag look is the
        whole button's, whichever part was pressed (Kent, 2026-12-03: the word
        and the picture differed)."""
        for w in widgets:
            if getattr(w,'_join_wired',False):
                continue    # the frame survives a cycle to the next example; its
                            # handlers must not be bound twice
            try:
                w._join_wired=True
                w.draggable=w.droppable=True
                w.dnd_owner=self
                w.dragthreshold=8
                w.draggable_bindings()
                w.dnd_bindings()
                w.joingroup=self.group
                w.dnd_commit=lambda source,event,_self=self: \
                    _self.join_dropped(source)
            except Exception as e:
                log.info("join drag-and-drop not on a part of %s (%s): %s",
                         self.group,type(w).__name__,e)
    def join_dropped(self, source):
        """Something was dropped on this group's button: join its group into
        this one. Dropping A onto B keeps B (Kent 2026-08-24): a deliberate drop
        is the user's intent, which the segmental tiebreak only guesses at.
        Syllable PROFILES still get `choose_join_direction` (join_groups).

        DRAG-TO-SORT (Kent 2026-11-30): the word (or, macrosorting, the group)
        presented to sort dropped here chooses this group — exactly a click
        (selectnsortnext). The presented item closes AFTER the drop returns, as
        the source's dnd_end still runs on it."""
        board=getattr(self,'on_glyph_board',None)
        if board is not None and not getattr(source,'drag_to_sort',False):
            self._board_join(board,getattr(source,'joingroup',None))
            return
        if getattr(source,'drag_to_sort',False):
            if not self._word_waiting():
                log.info("drag-sort onto %s with no word waiting; ignored",self.group)
                return
            log.info("Drag-sort: presented item onto %s",self.group)
            self.select()
            self.after(10,self.sortnext)
            return
        other=getattr(source,'joingroup',None)
        if not other or other==self.group:
            return #dropped on itself, or on something that isn't a group
        log.info("Drag-join: %s onto %s",other,self.group)
        def repair():
            # A is gone and B has grown: drop A's button and refresh B, rather
            # than quitting the page (right for the join PAGE, whose job ends
            # with the join) or rebuilding the whole frame. Kent 2026-08-24.
            try:
                bf=getattr(self,'buttonframe',None)
                if isinstance(self,SortGlyphGroupButtonFrame):
                    # a letter lists its words as built: rebuilt in its place
                    self._rebuild_glyph_button(bf,self.group,other)
                    return
                exs=self.program.examples
                for g in (other,self.group):
                    exs.clear_cache(group=g) #both memberships changed
                kept=getattr(self.task,'_join_kept',self.group)
                if kept==other and bf is not None:
                    # The dragged group kept its name (it is a letter member;
                    # join_groups): THIS one is gone, the dragged one grew.
                    keeper=next((b for b in bf.groupbuttonlist
                                 if b.group==other),None)
                    bf.removegroupbutton(self.group)
                    if keeper is not None:
                        keeper.refresh()
                    return
                if bf is not None:
                    bf.removegroupbutton(other)
                self.refresh()
            except Exception as e:
                log.info("drag-join repair failed: %s",e)
        self.task.join_groups([other,self.group],
                              macrosort=self._page_macrosort(),
                              keep=self.group, on_done=repair)
    def _board_join(self, board, other):
        """Drag letter `other` onto this letter on the Consonant/Vowel Letters
        page: `other`'s groups join this letter (Kent 2026-12-02: "our best
        recovery for missing a join earlier"). No sort flow runs there, so this
        does what the letter page's join does — the membership move — plus what
        that flow would do next: this letter is unverified (it has new groups),
        and pairs naming `other` go, since `other` is no longer a letter. The
        groups keep their own names until the letter step next renames them to
        this letter (update annotations), as after any letter join."""
        if not other or other==self.group:
            return
        a=self.program.alphabet
        log.info("Letters page drag-join: %s onto %s",other,self.group)
        a.join_glyphs(other,self.group)
        if a.glyph_members().get(other):
            log.info("letters page join %s→%s refused (conflict); nothing changed",
                     other,self.group)
            return
        try:
            a.mark_glyph_not_done(self.group)
        except Exception as e:
            log.info("letters page join: couldn't unverify %s: %s",self.group,e)
        for c in ('C','V'):
            try:
                a.undistinguish_any_with(other,cvt=c)
            except Exception as e:
                log.info("letters page join: pairs with %s kept (%s): %s",other,c,e)
        a.save_settings()
        keep=self.group
        board.after(10,lambda: board.board_join_repair(keep,other))
    def _page_macrosort(self):
        """Is this group on a macrosort page? The page's SortButtonFrame knows;
        a word button's parent is only the inner frame that holds the buttons.
        Read from the parent alone, a drag-join on the macrosort page ran as an
        ordinary one and looked for the group under the current check only
        ('No senses for V2=ee'), so it moved nothing and both groups stayed
        (Kent, 2026-11-24). So: the page frame, else the first ancestor that
        says."""
        bf=getattr(self,'buttonframe',None)
        if bf is not None and hasattr(bf,'macrosort'):
            return bool(bf.macrosort)
        w=getattr(self,'parent',None)
        for _hop in range(8):
            if w is None:
                break
            if hasattr(w,'macrosort'):
                return bool(w.macrosort)
            w=getattr(w,'parent',None) or getattr(w,'master',None)
        return bool(getattr(self,'macrosort',False))
    @staticmethod
    def _rebuild_glyph_button(bf,keep,gone):
        """After a drag-join on the macrosort page: remove letter `gone`'s
        button, and rebuild letter `keep`'s where it was (its words now include
        `gone`'s), with the word being sorted handed to it again."""
        if bf is None:
            log.info("drag-join repair: no page frame to update")
            return
        if gone is not None:    # None: only `keep` changed (an item unsorted)
            bf.removegroupbutton(gone)
        at=next((i for i,b in enumerate(bf.groupbuttonlist) if b.group==keep),
                None)
        bf.removegroupbutton(keep)
        bf.addgroupbutton(keep)
        if at is not None and bf.groupbuttonlist and \
                bf.groupbuttonlist[-1].group==keep:
            bf.groupbuttonlist.insert(at,bf.groupbuttonlist.pop())
            bf.regrid_group_buttons()
        canary=getattr(bf,'sortitem',None)
        if canary is not None:
            try:
                bf.set_canary(canary)
            except Exception as e:
                log.info("drag-join repair: word to sort not handed on (%s)",e)
        log.info("drag-join repair: glyph %s removed, %s rebuilt",gone,keep)
    def check_segments_row(self,parent,check,profile,**gridkwargs):
        """The profile on ONE line with the check's own segment(s) bold+underlined
        — C**V**CC for V1 on CVCC, **C**V**C**V for C1=C2 on CVCV — or None when
        it doesn't apply (no profile, or a check that names no position).

        Shared by BOTH group-button frames: the sort page's own check display and
        the glyph frame's cycle label, which showed the bare check until Kent
        2026-08-25 ("we greatly improved CVCV|V1 display, but in only one of at
        least two places"). One renderer, so they cannot drift.

        A Tk Label carries a single font for its whole string, so each segment is
        its own Label; padding is zeroed on the grid AND on the widget (ui.Label
        routes constructor padx to the GRID, so the Label's own 1px-a-side default
        is only reachable after construction) because these are letters of one
        word, not separate items."""
        segs=hits=None
        if profile:
            try:
                segs,hits=self.program.params.check_segments(check,profile)
            except Exception as e:
                log.info("check_segments failed for %s/%s: %s",check,profile,e)
        if not (segs and hits):
            return None
        row=ui.Frame(parent,padx=0,pady=0,ipadx=0,ipady=0,**gridkwargs)
        for i,s in enumerate(segs):
            l=ui.Label(row,text=s,column=i,row=0,padx=0,pady=0,
                        ipadx=0,ipady=0,
                        font='boldunderline' if i in hits else 'default')
            try:
                l['padx']=0
                l['pady']=0
                l['borderwidth']=0
            except Exception as e:
                log.info("check label tightening skipped: %s", e)
        return row
    def select(self):
        self._var.set(True)
    def sortnext(self):
        self.canary.destroy()
    def _word_waiting(self):
        """Is a word presented, waiting for this click? Choosing a group IS
        moving on (Kent 2026-11-12), so a click with no word waiting — the
        second click of a double-click, landing before the next word is up —
        must do nothing. It used to set this group's flag, which the NEXT
        word then read as a second choice: "More than one group selected",
        and the page ended with "Not done!" (log 2026-11-12 12:15:55)."""
        c=getattr(self,'canary',None)
        try:
            return c is not None and bool(c.winfo_exists())
        except Exception:
            return False
    def selectnsortnext(self):
        if not self._word_waiting():
            log.info("group click with no word waiting (%s); ignored",
                     getattr(self,'group',None))
            return
        self.select()
        self.sortnext()
    def selectnlabelize(self):
        if not self._word_waiting():
            log.info("group click with no word waiting (%s); ignored",
                     getattr(self,'group',None))
            return
        self.select()
        self.labelize()
        # self.kwargs['label']=True
        # self.again()
        self.sortnext()
        # remove()
    def labelize(self):
        self.button_select.destroy()
        self.labelbutton()
    def var(self):
        return self._var
class SortGroupButtonFrame(ui.Frame,_GroupButtonFrame):
    def again(self):
        """Do I want this? something less drastic?"""
        for child in self.winfo_children():
            child.destroy()
        self.makebuttons()
        self.update_idletasks()
        if self.kwargs['playable'] and self._playable:
            self.player.play()
    def backup(self,event=None):
        # NOTHING TO BACK UP TO with one example, and the button says so by
        # being disabled — but `state='disabled'` only stops a button's
        # COMMAND. A `bind()` still fires, in Tk as in the browser, so
        # right-click went on cycling a group of one while the control was
        # greyed out (Kent, 2026-09-15: "it's active on back/right-click, not
        # left/forward"). The guard belongs here rather than in the binding:
        # it is the same answer for either backend, and for any other caller.
        if not self.cycleable():
            log.info("backup ignored: {} has {} example(s)"
                     "".format(self.group,self._n.get()))
            return
        self.kwargs['goback']=True
        self.kwargs['alwaysrefreshable']=True
        self.getexample(**self.kwargs)
        self.again()
        self._tell_glyph_frame()
        self.kwargs['goback']=False #don't keep going on next
    def cycleable(self):
        """Is there more than one example to cycle through?

        The single question behind the refresh button's state, its tooltip and
        both cycle directions — one method so those three cannot disagree,
        which is how a greyed-out button came to have a tooltip promising it
        would change the word."""
        try:
            return self._n.get() > 1
        except Exception:
            return True         # can't tell; don't block the user
    def remove(self):
        # self.task.groupbuttonlist.remove(self)
        self.destroy() # will this keep the variable around, if stored elsewhere?
        if len(self.parent.winfo_children()) == 1: #When removing one of two
            # for now, let''s leave the other alone; keep glyph names
            # which have already been decided.
            # self.task.groupbuttonlist[0].selectnremove() #remove the other, too
            # log.info("self={self} ({type})".format(self=self, type=type(self)))
            # log.info("self.task={task} ({type})".format(task=self.task, type=type(self.task)))
            # log.info("self.task.task={task} ({type})".format(task=self.task.task, type=type(self.task.task)))
            self.task.verifycanary.destroy()
    def selectnremove(self):
        self.select()
        self.remove()
    def unsort(self):
        self.task.removeitemfromgroup(self._sense,sorting=False)
        self.refresh()
    def unsort_item(self):
        """Right-click → "Unsort this item", on the sort page (Kent, 2026-11-24).
        The ITEM is what this button shows as a member of its group:
          - on the macrosort page, a sort group (this word stands for it) in a
            letter: it leaves the letter and is marked to macrosort again
            (alphabet.remove_item_from_glyph, as a click on the macrosort
            verify page does); the letter's button is rebuilt without it;
          - otherwise, the word itself: it leaves this group and is marked to
            sort again (removeitemfromgroup, with this button's own group and
            check — not the page's current ones, which it defaults to).
        It is presented AT ONCE (Kent, 2026-11-24: "keep attention on the one
        word"): put first on the sort loop's `sort_next`, and the item on show
        closed unsorted (`_resort_advance`, Sort.sortselected), so the loop
        presents it now; the one it replaced is still to sort."""
        glyph=self.parent if isinstance(self.parent,SortGlyphGroupButtonFrame) \
            else None
        def up_next(item):
            task=self.task
            try:
                task.sort_next=[item]+[i for i in
                        getattr(task,'sort_next',[]) if i!=item]
            except Exception as e:
                log.info("resorted item not put next (%s); it comes up in turn",
                         e)
                return
            shown=getattr(task,'sortitem',None)
            try:
                if shown is not None and shown.winfo_exists():
                    task._resort_advance=True
                    shown.destroy()   # ends the wait on it: the loop moves on
            except Exception as e:
                task._resort_advance=False
                log.info("couldn't present the resorted item now (%s); it "
                         "comes up next",e)
        if glyph is not None:
            code=getattr(self,'code',None)
            log.info("Unsort item %s from letter %s",code,glyph.group)
            self.program.alphabet.remove_item_from_glyph(code,glyph.group)
            self.program.alphabet.save_settings()
            bf=getattr(glyph,'buttonframe',None)
            self._rebuild_glyph_button(bf,glyph.group,None)
            up_next(code)   # last: it closes the item on show
            return
        if self._sense is None:
            return
        # the sort page's buttons carry no check of their own: the current one
        check=self.check or self.program.params.check()
        log.info("Unsort item %s from %s=%s",self._sense.id,check,self.group)
        self.task.removeitemfromgroup(self._sense,group=self.group,
                                      check=check,
                                      profile=self.kwargs.get('profile'),
                                      sorting=True)
        sense=self._sense
        self.program.examples.clear_cache(group=self.group,check=check)
        self.updatecount()
        if self._n.get()<1:
            bf=getattr(self,'buttonframe',None)
            if bf is not None:
                bf.removegroupbutton(self.group)
        else:
            self.kwargs['renew']=True   # show another member, as a cycle does
            self.getexample(**self.kwargs)
            self.again()
        up_next(sense)   # last: it closes the item on show
    def setcanary(self,canary):
        if canary.winfo_exists():
            self.canary=canary
        else:
            log.error("Not setting non-existant canary {canary}; ".format(canary=canary))
    def getexample(self,**kwargs):
        kwargs['showtonegroup']=self.kwargs.get('showtonegroup', False)
        data=self.exs.get_button_data(self.group, **kwargs)
        self.updatecount(data['count'])
        self.hasexample='text' in data
        if not self.hasexample:
            self._filenameURL=None
            log.error(_("SortGroupButtonFrame.getexample returned None for {group} {kwargs}").format(group=self.group, kwargs=kwargs))
            return
        self._filenameURL=data['audio_url']
        self._span=data.get('audio_span') #(start,end) of a longer recording
        self._sense=data['sense']
        self._text=data['text']
        self._illustration=None
        if self._sense is None:
            return 1
        self._illustration=self.program.sort_ui.set_sense_illustration(self._sense)
        return 1    
    def makebuttons(self):
        # log.info(f"Making buttons with {self.kwargs=}")
        self._playable=False
        if self.kwargs.get('on_select'):
            # An explicit click handler OUTRANKS label/playable. Only
            # selectbutton wires on_select, so a caller that passed both it and
            # label=True got a Label whose click did nothing — dead UI that still
            # looked like a button (the syllable join-direction chooser, Kent
            # 2026-07-28). Passing on_select means "this is an option to click".
            self.selectbutton()
        elif self.kwargs['label']:
            self.labelbutton()
        elif self.kwargs['playable'] and self._sense is not None and self._filenameURL:
                # _playable ONLY when a player was really made. It used to be set
                # unconditionally, so a playbutton() that fell back to a label
                # still claimed to be playable — and again() then reached for
                # self.player, which doesn't exist. Same shape as the crash below,
                # one step later.
                self._playable=bool(self.playbutton())
        else:
            self.selectbutton()
        if self.kwargs['unsortable']:
            self.unsortbutton()
        self.maybe_reverify_menu()
        self.makerefreshbutton()
        if (self.check and self.kwargs.get('show_check') and
            not isinstance(self.parent, SortGlyphGroupButtonFrame)):
            self.make_check_button()
        # ▶ / [▶] for the example word, and its place in play-all, on the
        # sort page (the presenter decides whether this button is on it)
        try:
            self.program.sort_ui.group_play_buttons(self)
        except Exception as e:
            log.info("group play buttons skipped for %s: %s",self.group,e)
        # LAST, so every part of the button is there to take the drag
        self.maybe_join_dnd()
    def maybe_reverify_menu(self):
        """Right-click → reverify THIS group. Only on the pages that show a group
        the user may need to fix BEFORE they can answer the page's question: the
        distinguish page (‘same or different?’ — unanswerable if one group is
        wrong) and the macrosort page (‘which letter?’ — pointless if the group
        shouldn't exist as it stands). Opt-in per call site via reverifiable=True;
        the sort page's group buttons deliberately don't get it, since there a
        group is the ANSWER rather than the subject. Kent 2026-07-28: previously
        only reachable through Advanced → Reverify current group, which acts on
        whatever group happens to be current."""
        # …AND "Unsort this item" on the sort page (Kent, 2026-11-24), the one
        # place a group's member couldn't be sent back. The sort page is where
        # group buttons are joinable and don't remove on click.
        unsortable=(self.kwargs.get('joinable')
                    and not self.kwargs.get('remove_on_click'))
        if not self.kwargs.get('reverifiable') and not unsortable:
            return
        w=getattr(self,'_display',None)
        if w is None:
            return
        def reverify():
            # ps/profile matter on the macrosort page: it spans slices, so the
            # group in front of the user often lives outside the current one.
            self.task.reverify_group(self.group,
                                    check=self.check,
                                    ps=self.kwargs.get('ps'),
                                    profile=self.kwargs.get('profile'))
        items=[]
        if self.kwargs.get('reverifiable'):
            items.append((_("Reverify this group (‘{group}’)").format(
                                                group=self.group), reverify))
        if unsortable:
            # SAYS WHICH (Kent, 2026-11-24): on the macrosort page the item is a
            # SORT GROUP (this word stands for it), elsewhere the WORD itself
            if isinstance(self.parent,SortGlyphGroupButtonFrame):
                label=_("Resort this group")
            else:
                label=_("Resort this word")
            items.append((label, self.unsort_item))
        praat=getattr(self,'_praat',None)
        if praat is not None and getattr(self,'_display',None) is w:
            # One right-click, one owner: Praat's binding on this play button
            # ends the event ('break'), so the menu would never post. Both go
            # in the menu instead.
            w.unbind('<Button-3>')
            items.append((_("Open in Praat"), praat))
        self.program.sort_ui.attach_context_menu(w, items)
    def maybe_join_dnd(self):
        """Drag one group button onto another to JOIN the two (Kent 2026-08-24).
        THE WHOLE BUTTON takes the drag, not just the word in it (Kent,
        2026-11-24: grabbing the inner word button "has been a hard thing"):
        every part of this frame, wired by _GroupButtonFrame.join_dnd_on. On the
        macrosort page the group is the LETTER whose button this word is in, so
        that is the owner (its own frame, letter and cycle button are wired when
        it is built: SortGlyphGroupButtonFrame.__init__)."""
        if not self.kwargs.get('joinable'):
            return
        glyph=self.parent if isinstance(self.parent,SortGlyphGroupButtonFrame) \
            else None
        (glyph if glyph is not None else self).join_dnd_on(
                        [self]+self.join_parts(self,skip=self.cycle_parts()))
    """buttons"""
    def labelbutton(self):
        # 'nsew', matching `playbutton` — the three ways of showing the word
        # differed only by accident, and the two 'ew' ones left the word
        # floating in a frame now stretched to the row's height.
        self.label=self._display=ui.Label(self, text=self._text,
                    column=1, row=0, sticky='nsew',
                    **self.buttonkwargs()
                    )
        if hasattr(self,'_illustration'):
            self.label['image']=self._illustration
            self.label['compound']='left'
    def _playback(self):
        """The ``(interface, settings)`` pair ``SoundFilePlayer`` takes, or
        ``(None,None)`` when this machine can't play.

        PLAYBACK IS A PROGRAM RESOURCE, NOT A TASK ONE (Kent 2026-07-29: "'SortV'
        object has no attribute 'pyaudio'" — that attribute is now ``.audio``,
        renamed 2026-09-09 — three times in one evening; and "we
        should have the button on that page playable, though"; 2026-07-31: the
        same miss one argument to the right, on `settings.soundsettings`). Both
        halves are made by ONE canonical accessor, ``SoundSettings.ensure``
        (backend/core/sound.py): it stores the singleton at
        ``program.settings.soundsettings`` AND ``program.soundsettings``, pulls
        the persisted device choices in from file, and — via ``confirm_audio``
        in its ``__init__`` — reuses or builds ``program.audio``. Only the Sound
        task mixin (tasks/sound.py:26) had ever run it, so a sort page, which
        PLAYS but never records, found neither attribute. Reading either raw is
        the bug; asking a second accessor for the second half (as the first fix
        did, re-implementing confirm_audio's three steps here) just moves it.

        Sound tasks stay different in the one way that matters, and that
        difference is why SortV/SortC must NOT become Sound subclasses: the Sound
        mixin's ``soundcheck`` opens the mic-check window when the device config
        doesn't validate. A sort board must never do that mid-sort, so an
        unusable OUTPUT config degrades to a label here instead.

        Never raises: no audio is a label, not a traceback.

        THE BODY MOVED to ``frontend.play_buttons.playback`` (2026-11-05), so
        the word/phrase play buttons (`|>` / `[|>]`) get their player by the
        same accessor and cannot drift from this one. The history of every
        fallback in it is kept there."""
        if sound is None:
            return None,None
        from frontend.play_buttons import playback
        return playback(self.program, self.task)
    def playbutton(self):
        """A play button, or a plain LABEL when this machine can't play at all.
        Returns True only when a player was made (makebuttons keys _playable on
        that, so nothing later reaches for self.player)."""
        audio,soundsettings=self._playback()
        if audio is None or soundsettings is None:
            # Genuinely no audio on this machine (import failed, 'nosound', no
            # device, or an unconfigured output): show the word rather than
            # crash, as a missing sound stack already did.
            log.info("No audio interface available for %s; showing %r as a plain "
                    "label instead of a play button.",
                    type(self.task).__name__, self._text)
            self.labelbutton()
            return
        # The span (if any) rides on the player, so `cmd=self.player.play`
        # and again()'s autoplay both play just this word.
        span=getattr(self,'_span',None)
        self.player=sound.SoundFilePlayer(self._filenameURL,audio,
                                            soundsettings,span=span)
        b=self._display=ui.Button(self, text=self._text,
                    cmd=self.player.play,
                    column=1, row=0,
                    sticky='nesw',
                    **self.buttonkwargs())
        if hasattr(self,'_illustration'):
            b['image']=self._illustration
            b['compound']='left'
        bttext=self.grouptip()+'\n'+_("Click to hear this utterance")
        if (self.program.praat
                and not str(self._filenameURL).lower().endswith('.m4a')):
            # praat can't read m4a: no bind, and no tooltip advertising it
            bttext+='; '+_("right click to open in praat")
            def praat(event=None):
                # A span opens the WHOLE recording (Praat isn't asked to
                # select it); the times go to the log.
                if span is not None:
                    log.info("opening the whole of {} in praat; this word is "
                             "{} to {} s of it".format(self._filenameURL,
                                                       *span))
                executables.praatopen(self.program, self._filenameURL)
                return 'break' # not the window's <<ContextMenu>> as well
            b.bind('<Button-3>',praat)
            self._praat=praat # maybe_reverify_menu folds it into its menu
        bt=ui.ToolTip(b,bttext)
        return True #a real player exists; see makebuttons' _playable
    def selectbutton(self):
        if self.kwargs.get('on_select'):
            cmd=self.kwargs['on_select']
        elif self.kwargs['labelizeonselect']:
            cmd=self.selectnlabelize
        elif self.kwargs['remove_on_click']:
            cmd=self.selectnremove
        else:
            cmd=self.selectnsortnext
        b=self.button_select=self._display=ui.Button(self, text=self._text,
                    cmd=cmd,
                    column=1, row=0, sticky='nsew',   # see labelbutton
                    **self.buttonkwargs())
        if hasattr(self,'_illustration'):
            b['image']=self._illustration
            b['compound']='left'
        bt=ui.ToolTip(b,_("Pick this one: {group}").format(group=self.grouptip()))
    def grouptip(self):
        """What the group IS, for its tooltip: on the syllable-profile sort a
        group is a profile, and the button face shows only an example word
        (Kent 2026-11-11: "tooltips giving the profile of each group")."""
        try:
            if self.program.params.cvt()=='σ':
                return _("syllable profile {profile}").format(profile=self.group)
        except Exception as e:
            log.info("group tooltip: no cvt (%s)",e)
        return _("group {group}").format(group=self.group)
    def refresh(self):
        # Same guard as `backup`, for the same reason: the command route is
        # blocked by the disabled state today, but nothing says it always
        # will be, and a group of one has no other example to show.
        if not self.cycleable():
            log.info("refresh ignored: {} has {} example(s)"
                     "".format(self.group,self._n.get()))
            return
        self.kwargs['renew']=True
        self.kwargs['alwaysrefreshable']=True
        self.getexample(**self.kwargs)
        self.again()
        self._tell_glyph_frame()
    def updatecount(self,n=None):
        # log.info(_("Updating count for group {group} (n={n})").format(group=self.group,n=n))
        if n is not None:
            self._n.set(n) #for cases where this is already calculated
        else:
            nodes=self.exs.getexamples(self.group,**self.kwargs)
            # log.info(_("Found {count} examples: {nodes}").format(count=len(nodes),nodes=nodes))
            self._n.set(len(nodes))
        if hasattr(self,'refreshbutton'):
            self.refresh_button_state()
    def refresh_button_state(self):
        if not self.refreshbutton.winfo_exists():
            return
        # AND SAY THE SAME THING THE STATE SAYS. The tooltip was written once,
        # at construction, and promised "Change example word; Right click to
        # back up" whether or not there was another word to change to — so a
        # greyed-out button still advertised a function it refused to perform
        # (Kent, 2026-09-15: "the tooltip is lying"). A disabled control that
        # explains WHY is more use than one that stays silent, which is why
        # this replaces the text rather than removing the tooltip.
        tip = getattr(self, 'refreshtip', None)
        if tip is not None:
            try:
                tip.settext(self.refreshtiptext())
            except Exception as e:
                log.info("couldn't update the refresh tooltip ({!r})".format(e))
        # `cycleable()`, not a second copy of `_n.get() < 2` — the state, the
        # tooltip and both cycle directions now ask one method.
        self.refreshbutton['state'] = ('normal' if self.cycleable()
                                       else 'disabled')
    def makerefreshbutton(self):
        tinyfontkwargs=self.buttonkwargs()
        del tinyfontkwargs['font'] #so it will fit in the circle
        tinyfontkwargs['borderwidth']=self.refresh_borderwidth
        # if isinstance(self.parent,SortGlyphGroupButtonFrame):
        #     tinyfontkwargs['column']=3 # for glyph groups
        self.refreshbutton=ui.Button(self, image=self.theme.photo['change'], #🔃 not in tck
                        cmd=self.refresh,
                        text=self._n,
                        compound='center',
                        # column=0,
                        row=0,
                        sticky='nsew',
                        **tinyfontkwargs)
        self.refreshbutton.bind('<ButtonRelease-3>',self.backup)
        # The press is the window's <<ContextMenu>>: without this its page menu
        # posts over the button whose release backs up.
        self.refreshbutton.bind('<Button-3>',lambda e:'break')
        # KEPT, so its text can follow the button's state (refresh_button_state).
        # It was a local named `bct` and dropped on return, which is part of why
        # the text could never be corrected.
        self.refreshtip=ui.ToolTip(self.refreshbutton,
                        text=self.refreshtiptext())
        self.refresh_button_state()
    def refreshtiptext(self):
        if not self.cycleable():
            # Names the reason, not just the refusal: the count is the thing
            # the user would otherwise have to work out from the button face.
            return _("Only one example word in this group")
        return _("Change example word; Right click to back up")
    def make_check_button(self):
        # ONE line, with the check's own segment(s) in bold — C**V**CC rather
        # than 'CVCC' stacked over 'V1', which made the user combine the two in
        # their head (Kent 2026-08-24). A Tk Label carries a single font for its
        # whole string, so each segment is its own Label in a row: that also
        # handles a check naming SEVERAL positions (C1=C2 → **C**V**C**V), which
        # inline markup would need anyway.
        profile,check=self.shown_profile_check()
        col=self.ncolumns()
        # THE POOL ON A SECOND LINE (Kent 2026-12-16), as its code for now
        # ('V1#C', 'V#', 'V1=V2'): the line above is the shown word's own profile,
        # which doesn't say the group spans a pool. Only these (letter) pages
        # show the check, and their rows come from different pools.
        pool=self.pool_code()
        holder=(ui.Frame(self,column=col,padx=0,pady=0,ipadx=0,ipady=0)
                if pool else self)
        gk={'column':0,'row':0} if pool else {'column':col}
        if self.check_segments_row(holder,check,profile,**gk) is None:
            # Not a positional check (or no profile): keep the two-line form
            # rather than show a profile with nothing marked, which would say
            # less than what it replaced.
            text=f"{profile}\n{check}" if profile else check
            ui.Label(holder, text=text, **gk)
        if pool:
            ui.Label(holder, text=pool, font='small', column=0, row=1)
    def pool_code(self):
        """The location code of this group's pool ('V1#C'), or None when not
        sorting pooled (or the check has no location)."""
        fn=getattr(self.task,'pooled_location',None)
        if fn is None:
            return None
        try:
            return fn(self.check,self.kwargs.get('profile'))
        except Exception as e:
            log.info("pool code not shown for %s: %r",self.group,e)
            return None
    def shown_profile_check(self):
        """(profile, check) of the example word now SHOWN. Pooled, the example can
        come from any profile of the pool, so the group's own (profile, check) —
        one pool member's — named another word's shape (Kent 2026-11-30: flowɪr
        'flour' under CCVCCCVC). Same location, the example's own profile."""
        profile,check=self.kwargs.get('profile'),self.check
        sense=getattr(self,'_sense',None)
        if sense is None or not profile or not check:
            return profile,check
        try:
            ftype=self.program.params.ftype()
            p=sense.cvprofilevalue(ftype) or sense.cvprofilemachinevalue(ftype)
            if p and p!=profile:
                loc=locations.check_location(profile,check)
                cs=[c for _p,c in locations.members(loc,[p])] if loc else []
                if cs:
                    return p,cs[0]
        except Exception as e:
            log.info("shown profile: kept %s %s (%r)",profile,check,e)
        return profile,check
    def _tell_glyph_frame(self):
        """A letter row shows its shown item's profile; keep it on this example."""
        if isinstance(getattr(self,'parent',None), SortGlyphGroupButtonFrame):
            try:
                self.parent._show_check(self)
            except Exception as e:
                log.info("glyph row check display not updated (%r)",e)
    def unsortbutton(self):
        t=_("<= resort *this* *word*")
        usbkwargs=self.buttonkwargs()
        usbkwargs['wraplength']=usbkwargs['wraplength']*2/3
        b_unsort=ui.Button(self,text = t,
                            cmd=self.unsort,
                            column=2,row=0,#padx=50,
                            **{**usbkwargs, 'font':'default'}
                            )
    def buttonkwargs(self):
        """This is a method to allow pulling these args after updating kwargs"""
        bkwargs=self.kwargs.copy()
        for arg in self.unbuttonargs+[i
                                    for i in ['ps', 'profile', 'ftype', 'check']
                                    if i in bkwargs]:
            del bkwargs[arg]
        bkwargs['relief']=self.button_relief
        bkwargs['borderwidth']=self.button_borderwidth
        return bkwargs #only the kwargs appropriate for buttons
    def __init__(self, parent, task, **kwargs):
        """this should take the ui parent and logical/backend parent (task)"""
        # log.info(_("Initializing buttons for group {group}").format(group=group))
        self.task=task #NOT the task/check OR the scrollingframe! use self.check.task
        self.program=self.task.program
        self.exs=self.program.examples
        try:
            self.code=self.program.alphabet.verificationcode(**kwargs)
        except Exception:
            pass #don't worry if that info isn't all there
        self.group=kwargs.pop('group') #must be here
        self.check=kwargs.get('check',None) #must be here for glyphs only
        # self,parent,group,row,column=0,label=False,canary=None,canary2=None,
        # alwaysrefreshable=False,playable=False,renew=False,unsortable=False,
        # **kwargs
        # From check, need
        # check=self.program.params.check()
        # setframe
        # self.getex
        # self.exs[group]
        # self.parent.photo (inherit?)
        self.parent=parent
        # inherit(self)
        # make sure these variables are there:
        kwargs['font']=kwargs.pop('font','read')
        kwargs['anchor']=kwargs.get('anchor','w')
        kwargs['showtonegroup']=kwargs.pop('showtonegroup',False)
        kwargs['wraplength']=kwargs.pop('wraplength',False)
        # self.canary=kwargs.pop('canary',None)
        # kwargs['borderwidth']=kwargs.pop('borderwidth',5)
        # kwargs['refreshcount']=kwargs.pop('refreshcount',-1)+1
        # kwargs['sticky']=kwargs.pop('sticky',"ew")
        frameargs={} #kwargs.copy()
        self.button_relief='raised' #groove,ridge,sunken,raised,flat
        # self.button_borderwidth=7 # width of relief
        self.button_borderwidth=15 # width of relief
        self.refresh_borderwidth=10 # width of relief
        frameargs={f:kwargs.pop(f,self.defaults.get(f,0))
                    for f in self.frameargs}
        for arg in self.unbuttonargs:
            kwargs[arg]=kwargs.pop(arg,False)
        if kwargs['playable']:
            kwargs['wsoundfile']=True
        #set this for buttons:
        if self.program.settings.lowverticalspace:
            # log.info(_("using lowverticalspace for SortGroupButtonFrame"))
            max=0
        else:
            max=15
        for k in ['ipady','ipadx','pady','padx']: #outer pad in defaults
            kwargs[k]=kwargs.pop('b'+k,self.defaults.get(k,max))
        self.kwargs=kwargs
        self._var=kwargs.pop('var',ui.BooleanVar())
        self._n=ui.IntVar()
        super().__init__(parent, **frameargs)
        if self.getexample(**kwargs):
            self.makebuttons()
class SortGlyphGroupButtonFrame(ui.Frame,_GroupButtonFrame):
    def make_sgbf(self, item, **kwargs):
        """kwargs[group] (group from item) is not self.group (macro name)."""
        kwargs.update(self.program.alphabet.parse_verificationcode(item))
        kwargs['column']=1 #specify other attributes shared with frame here
        kwargs['row']=0
        # FILL THE ROW'S HEIGHT. The row is as tall as its TALLEST column, and
        # that is the refresh column — the cycle circle with the profile:check
        # beneath it — so with no vertical sticky the word and its picture sat
        # centred in a box taller than they are, with slack above and below
        # (Kent, 2026-09-15: "the sgbf should probably have sticky NS").
        # Stretching costs nothing here: the frame's own children decide where
        # the words land inside it.
        kwargs['sticky']='nsew'
        kwargs['gridwait']=True
        kwargs['var']=self.var()
        # kwargs['playable']=True #This needs to apply with Sound...
        log.debug(_("Ready to build SortGroupButtonFrame with {kwargs}").format(kwargs=kwargs))
        self.items.append(SortGroupButtonFrame(self, self.task, **kwargs))
        log.debug(_("Built SGBF for {item} ({items})").format(item=item, items=self.items))
        if self.items[-1].hasexample:
            # log.info(_("Built {group} SortGroupButtonFrame with ex").format(group=kwargs['group']))
            self.hasexample=True
        else:
            # log.info(_("No {group} SortGroupButtonFrame ex; removing").format(group=kwargs['group']))
            self.items=self.items[:-1]
    def cycleable(self):
        """Is there more than one item to cycle through? See
        SortGroupButtonFrame.cycleable — same question, same three consumers
        (button state, tooltip, both directions)."""
        return len(self.items) > 1
    def next_item(self,event=None):
        # log.info(_("next_item ({index})").format(index=self.shown_index))
        # WITH ONE ITEM THIS IS NOT A NO-OP, which the binding below assumed
        # ("nothing on n=1", :1195): both directions land back on the item
        # already shown, and `show_one` rebuilds the check display every time
        # — so a disabled control still did work when right-clicked.
        if not self.cycleable():
            return
        if self.shown_index == len(self.items)-1: #loop back on last
            self.show_one()
        else:
            self.show_one(self.shown_index+1)
    def prev_item(self,event=None):
        # log.info(_("prev_item ({index})").format(index=self.shown_index))
        if not self.cycleable():
            return
        if self.shown_index == 0: #loop back on first
            self.show_one(len(self.items)-1)
        else:
            self.show_one(self.shown_index-1)
    def show_one(self,index=0):
        for item in [i for i in self.items if self.items.index(i) != index]:
            item.grid_remove()
        self.items[index].grid()
        log.info(_("Showing item with {code}").format(code=self.items[index].code))
        # "={self.items[index].group}")
        self._show_check(self.items[index])
        self.shown_index=index
    def _show_check(self,item):
        """The cycle button used to name the bare check ('V1'). Show the same
        profile-with-the-check-in-bold the sort page shows (Kent 2026-08-25) —
        the profile is what makes two otherwise identical checks tell apart, and
        it was left off here for space before the display got compact enough to
        afford it. Falls back to the bare check when the profile isn't there or
        the check names no position."""
        f=getattr(self,'check_segs',None)
        if f is not None:
            for w in f.winfo_children():
                w.destroy()
            profile,check=item.shown_profile_check()
            row=self.check_segments_row(f,check,profile,row=0,column=0,sticky='')
            # the shown item's POOL under it, as on the letter-verify rows
            # (make_check_button; Kent 2026-12-16)
            pool=item.pool_code()
            if pool:
                p=ui.Label(f,text=pool,font='small',row=1,column=0,sticky='')
                p.bind('<Button-1>', self.next_item, add='+')
                p.bind('<Button-3>', self._prev_item_only, add='+')
            if row is not None:
                self.check_label['text']=''
                # The segments sit ON the cycle control, so they must cycle too —
                # otherwise clicking the thing you are reading does nothing.
                for w in [row]+list(row.winfo_children()):
                    w.bind('<Button-1>', self.next_item, add='+')
                    w.bind('<Button-3>', self._prev_item_only, add='+')
                return
        self.check_label['text']=check if f is not None else item.check
    def make_refresh(self):
        self.refresh_frame=ui.Frame(self,col=2,border=True,sticky='nsew')
        # self.check_label=ui.Label(self.refresh_frame, text='', #to show check
        #                             anchor='s',col=0)
        self.check_label=ui.Button(self.refresh_frame, text='', #to show check
                                        # textvariable=self._n,
                                        cmd=self.next_item,
                                        image=self.theme.photo['change'],
                                        borderwidth=5,
                                        compound='top',
                                        col=1)
        # Container for the profile-with-check display, refilled per shown item
        # by _show_check. Its own frame so that rebuild destroys only these.
        self.check_segs=ui.Frame(self.refresh_frame,col=1,row=1,
                    padx=0,pady=0,ipadx=0,ipady=0)
        # Let column 0 take the whole width, so a row gridded sticky='' inside it
        # is CENTERED under the cycle button rather than hugging the left edge
        # (Kent 2026-08-25). Without the weight the column is exactly as wide as
        # the row, and there is nothing to centre within.
        self.check_segs.grid_columnconfigure(0, weight=1)
        # KEPT and TRANSLATED. Dropped on return, the text could never follow
        # the control's state, so a disabled cycle button went on inviting a
        # click (Kent, 2026-09-15: "the tooltip is lying"); and the string was
        # the one bare literal among these, so it stayed English everywhere.
        self.checktips=[]
        for w in [self.refresh_frame,self.check_label]:#,self.group_count]:
            self.checktips.append(ui.ToolTip(w,self.checktiptext()))
            # w.bind('<Button-1>', self.next_item)
            w.bind('<Button-3>', self._prev_item_only, add='+') #nothing on n=1
        self.check_button_state()
    def _prev_item_only(self,event=None):
        """Right-click → back one, and nothing else: 'break' keeps the window's
        <<ContextMenu>> (the same right-click) from posting the page menu too."""
        self.prev_item(event)
        return 'break'
    def checktiptext(self):
        if not self.cycleable():
            return _("Only one group here")
        return _("Click to change group; right click to go back")
    def check_button_state(self):
        """Keep the cycle control's state and its tooltip on the same story."""
        for tip in getattr(self, 'checktips', ()):
            try:
                tip.settext(self.checktiptext())
            except Exception as e:
                log.info("couldn't update a check tooltip ({!r})".format(e))
        # `updatecount` can run before `make_refresh` has built the button —
        # the old code tested `winfo_exists()` for that, which only works
        # once the ATTRIBUTE is there.
        b = getattr(self, 'check_label', None)
        if b is None or not b.winfo_exists():
            return
        # RE-ENABLED, not only disabled. `updatecount` set 'disabled' and had
        # no other branch, so a group that grew past one example kept a dead
        # cycle button for the rest of the session.
        b['state'] = 'normal' if self.cycleable() else 'disabled'
    def updatecount(self,n=None):
        # log.info(_("Updating count for group {group} (n={n})").format(group=self.group,n=n))
        if n is not None:
            self._n.set(n) #for cases where this is already calculated
        else:
            # nodes=self.exs.getexamples(self.group)
            # log.info(_("Found {count} examples: {nodes}").format(count=len(nodes),nodes=nodes))
            self._n.set(len(self.items))
        self.check_button_state()
    def setcanary(self,canary):
        """This is needed because these buttons are reused across all words
        being sorted. so each word to sort is the canary, in tern, and it is
        reset with each new presented word/group to sort.
        """
        if canary.winfo_exists():
            for i in self.items:
                i.canary=canary #select on group button select
            self.canary=canary #select on glyph button select
        else:
            log.error(_("Not setting non-existant canary {canary}; ").format(canary=canary))
    def __init__(self, parent, task, **kwargs):
        """this should take the ui parent and logical/backend parent (task)"""
        self.task=task #NOT the task/check OR the scrollingframe! use self.check.task
        self.program=self.task.program
        self.group=kwargs.pop('group')
        # self.check=kwargs.get('check')
        # Consumed HERE, not passed down: on a letter page the reverifiable group
        # is the LETTER (reverify_glyph), and leaving it in kwargs would also hang
        # a sort-group menu on every member word button below.
        self.reverifiable=kwargs.pop('reverifiable',False)
        log.info(_("Building SortGlyphGroupButtonFrame for {group}").format(group=self.group))
        # self.showtonegroup=kwargs.pop('showtonegroup',False)
        # self.alwaysrefreshable=kwargs.pop('alwaysrefreshable',False)
        # self.remove_on_click=kwargs.pop('remove_on_click',False) #compatability
        kwargs=promote_button_gridkwargs(**kwargs)
        # kwargs=ui.GridinGridded.remove_gridbkwargs(True,**kwargs)
        # for k in ['padx', 'pady']:
        #     frameargs[k]=kwargs.get(k,1)
        # kwargs['border']=10
        frameargs={f:kwargs.pop(f,self.defaults.get(f,0))
                    for f in self.frameargs}
        super().__init__(parent, **frameargs)
        if self.group not in self.program.alphabet.glyph_members():
            ui.Label(self,text=_("group ‘{group}’ isn’t in glyphs! "
                    "({members})").format(group=self.group, members=list(self.program.alphabet.glyph_members())),
                    c=0)
            self.hasexample=True #make this error visible
            return
        # FULL ROW HEIGHT (Kent, 2026-09-15: "glyph buttons should have NS
        # sticky"). The letter names the whole row, so a button sized to its
        # own text leaves the row looking like the letter belongs to the
        # first line of it rather than to all of it — and rows here vary in
        # height with their example image.
        #   THREE PARTS, and only the first is the sticky: `ns` on the frame
        # so it takes the row's height, `ns` on the button so it takes the
        # frame's, and WEIGHT on the frame's row so there is height to take.
        # sticky stretches a widget into space its row or column HAS, and a
        # row only has space beyond its content if weighted — which is why
        # the sticky alone did nothing when tried first (the webview
        # window-sizing item records the same rule biting the gallery).
        self.glyph_label_frame=ui.Frame(self, col=0, sticky='ns')
        self.glyph_label_frame.grid_rowconfigure(0, weight=1)
        if kwargs.get('on_select'):
            cmd=kwargs['on_select']
        else:
            cmd=self.selectnsortnext
        self.glyph_label=ui.Button(self.glyph_label_frame,
                                cmd=cmd,
                                text='?' if self.group.isdigit() else self.group,
                                font='readbig',
                                borderwidth=5,
                                width=5, col=0, sticky='ns')
        if self.reverifiable:
            # Same move as SortGroupButtonFrame.maybe_reverify_menu, one level up:
            # on the letter distinguish page the group in question is the letter.
            self.program.sort_ui.attach_context_menu(self.glyph_label,
                [(_("Reverify this letter (‘{glyph}’)").format(glyph=self.group),
                    lambda: self.task.reverify_glyph(glyph=self.group))])
        self.grid_columnconfigure(0, weight=1, uniform="label")
        self.items=list()
        self.hasexample=False #make sure at least one of these has an example
        self._var=ui.BooleanVar()
        self._n=ui.IntVar()
        self.make_refresh()
        # ONE ITEM PER POOL GROUP. Pooled, a letter holds a group once per pool
        # member (profile), but each shows examples from the whole pool, so
        # cycling members changed only the profile, never the word (Kent
        # 2026-11-30). The right button cycles POOLS (locations); the left one
        # cycles the pool's words, and the profile follows the word.
        seen=set()
        for item in sorted(self.program.alphabet.glyph_members()[self.group]):
            unit=tuple(self.program.alphabet.unit_items(item))
            if unit in seen:
                continue
            seen.add(unit)
            log.debug(_("Making Glyph member {item} button").format(item=item))
            self.make_sgbf(item, **kwargs)
        if self.items:
            self.updatecount()
            self.show_one()
        if kwargs.get('joinable'):
            # the letter's own parts (its frame, the letter, its cycle button);
            # its word buttons wire themselves to it (maybe_join_dnd)
            self.join_dnd_on([self]+self.join_parts(
                                self,skip=self.items+self.cycle_parts()))
        log.info(_("Built SortGlyphGroupButtonFrame for {group}").format(group=self.group))
