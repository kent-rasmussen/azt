# coding=UTF-8
"""UI presenter for Sort workflow operations.

Backend sorting_engine.py delegates all UI widget creation here, so it
has zero frontend imports.
"""
import re
import time
import threading
import queue
from frontend import ui
from frontend.presenter_base import PresenterBase
from frontend.sort_buttons import (SortButtonFrame, SortGroupButtonFrame,
                                   SortGlyphGroupButtonFrame)
from frontend import play_buttons
from utilities.i18n import _
from utilities import logsetup

log = logsetup.getlog(__name__)


def choose_shown_checks(checks_per_frame):
    """Pick the default member (check position) each glyph frame should show
    when a Review-Letter-Groups page is presented.

    Privilege FIRST the number of frames that can show the same position, THEN
    (on ties) the position nearest the front of the word — lowest first digit,
    so C1 beats C2, and a compound like C1=C2 counts as position 1; digitless
    checks (T, lc…) rank last. Frames that can't show the winning position get
    the same rule applied again among themselves, so each ends up on its best
    remaining shared position, or its own frontmost when nothing is shared.

    Takes one list of check codes per frame; returns the chosen check per
    frame (None for a frame with no checks). Pure — no widget access — so the
    caller maps checks back to member indexes."""
    def frontness(check):
        m=re.search(r'\d+',check or '')
        return int(m.group()) if m else float('inf')
    chosen=[None]*len(checks_per_frame)
    unassigned=[i for i,checks in enumerate(checks_per_frame) if checks]
    while unassigned:
        counts={}
        for i in unassigned:
            for c in set(checks_per_frame[i]):
                counts[c]=counts.get(c,0)+1
        best=min(counts,key=lambda c:(-counts[c],frontness(c),str(c)))
        covered=[i for i in unassigned if best in checks_per_frame[i]]
        for i in covered:
            chosen[i]=best
        unassigned=[i for i in unassigned if i not in covered]
    return chosen


def _rss_mb():
    """Resident memory of this process, in MB (-1 if psutil unavailable)."""
    try:
        import psutil, os
        return psutil.Process(os.getpid()).memory_info().rss/1e6
    except Exception:
        return -1.0


class SortPresenter(PresenterBase):
    """Handles all UI rendering for Sort, Verify, and Join workflows."""
    def __init__(self, theme):
        self.theme=theme
        # Background image preloader (syllable prep): one daemon worker decodes
        # and resizes upcoming slices' images off the Tk thread while the user
        # reads the current slice aloud. See preload_images().
        self._preload_q=None
        self._preload_lock=threading.Lock()
        self._preload_seen=set() # (iuri,key) already queued; never re-queue
        self._diag_reset() # per-build timers (see build_verify_layout)

    def _diag_reset(self):
        """Zero the per-verify-build diagnostic timers/counters (1.3.13)."""
        self._img_t=0.0      # total seconds in set_sense_illustration
        self._compile_t=0.0  # subset: img.compile() on preloader-fed images
        self._vb_t=0.0       # total per-item verifybutton_fn (backend + widget)
        self._wid_t=0.0      # Frame+Button creation in build_verify_button
        self._reflow_t=0.0   # ScrollingFrame.resume_configure() layout passes
        self._n_built=0      # image already compiled+cached (reused, ~free)
        self._n_compiled=0   # preloader prepared it → only pixmap upload here
        self._n_scaled=0     # full main-thread decode+resize+compile (not fed)

    # -- Background image preloader (off-thread PIL decode/resize) --

    def _ensure_preload_worker(self):
        if self._preload_q is not None:
            return
        self._preload_q=queue.Queue()
        threading.Thread(target=self._preload_worker,
                        name='img-preload', daemon=True).start()

    def _preload_worker(self):
        while True:
            iuri,key=self._preload_q.get()
            try:
                self._preload_one(iuri,key)
            except Exception as e: # a bad image must never kill the worker
                log.info("preload %s failed: %s", iuri, e)
            finally:
                self._preload_q.task_done()

    # A row picture is scaled to a fixed HEIGHT; a very wide one (a lance, a
    # horizon) then came out ~25× as wide, and the row's text wrapped to one
    # letter per line beside it (Kent 2026-12-01). Past this aspect ratio, scale
    # to a WIDTH of pixels×_MAX_ASPECT instead.
    _MAX_ASPECT=3
    def _fit_key(self, img, key):
        scale,pixels,scaleto=key
        try:
            w,h=img.base_img.width,img.base_img.height
        except Exception:
            return key
        if scaleto=='height' and h and w>h*self._MAX_ASPECT:
            return (scale,pixels*self._MAX_ASPECT,'width')
        return key

    def _preload_one(self, iuri, key):
        with self._preload_lock:
            img=self.theme.image_cache.get(iuri)
            if img is not None and getattr(img,'base_img',None) \
                    and getattr(img,'_scaled_key',None)==self._fit_key(img,key):
                return # already decoded+resized at this size
        # Decode + resize with NO Tk call (compile_now=False, then prepare()).
        img=ui.Image(iuri, compile_now=False)
        if not getattr(img,'base_img',None):
            return # failed to open; main thread will log if it retries
        key=self._fit_key(img,key)
        scale,pixels,scaleto=key
        img.prepare(scale, pixels=pixels, scaleto=scaleto)
        img._scaled_key=key
        with self._preload_lock:
            existing=self.theme.image_cache.get(iuri)
            # Don't clobber an image the main thread already fully built.
            if existing is None or getattr(existing,'scaled',None) is None:
                self.theme.image_cache[iuri]=img

    def preload_images(self, iuris):
        """Queue background decode+resize of these illustration URIs at the verify
        display size (65px height), so when their slice is built on the main
        thread set_sense_illustration() only has to compile() — the cheap Tk half.
        This is the fix for the I/O-bound per-slice build: decode the NEXT slices'
        images while the user reads the current slice aloud. No-op if iuris empty.
        """
        if not iuris:
            return
        self._ensure_preload_worker()
        key=(self.theme.scale,65,'height')
        for iuri in iuris:
            if not iuri:
                continue
            with self._preload_lock:
                if (iuri,key) in self._preload_seen:
                    continue
                img=self.theme.image_cache.get(iuri)
                if img is not None and getattr(img,'_scaled_key',None)==key:
                    continue # already prepared/built at this size
                self._preload_seen.add((iuri,key))
            self._preload_q.put((iuri,key))

    def check_button(self, parent, **kwargs):
        return ui.CheckButton(parent, **kwargs)

    def progressbar(self, parent, **kwargs):
        return ui.Progressbar(parent, **kwargs)

    def post_menu(self, widget, items, xy=None):
        """Post a small menu of [(label, cmd), …] now, at `xy` (screen x, y; the
        click) or under `widget` — for a LEFT click that offers choices (the
        sort page's 'Other …'), where attach_context_menu is right-click."""
        try:
            self.dismiss_context_menu()
            m=ui.Menu(widget, tearoff=0)
            for label, cmd in items:
                m.add_command(label=label, command=self._context_invoke(cmd))
            self._open_context_menu=m
            self._context_post_serial=None
            if xy is None:
                xy=(widget.winfo_rootx(),
                    widget.winfo_rooty()+widget.winfo_height())
            m.tk_popup(*xy)
        except Exception as e:
            log.info("menu failed (%s); first choice taken", e)
            items[-1][1]() # the old behaviour: 'Something else'

    def attach_context_menu(self, widget, items):
        """Right-click menu on ONE widget (a word on the verify page, a group on
        the distinguish/macrosort pages). ``items`` is [(label, cmd), …]; falsy
        entries are skipped so callers can assemble the list conditionally, and
        an empty list attaches nothing at all.

        The menu is built on FIRST popup, not here: these pages carry hundreds
        of widgets, and a Tk menu per word up front costs real widget memory for
        an affordance most words never use. Deliberately NOT ui.ContextMenu —
        that one binds the whole window through parent.setcontext(), while these
        menus are per-item and each needs its own sense/group."""
        items=[i for i in items if i]
        if not items:
            return
        held={}   # {'menu': the lazily-built ui.Menu}
        def popup(event=None):
            try:
                self.dismiss_context_menu() # never two posted at once
                m=held.get('menu')
                if m is None or not m.winfo_exists():
                    # Parented to the WIDGET, not widget._root(): under webview
                    # a menu draws in its parent's window, and _root() is the
                    # main window — hidden behind the run window — so the menu
                    # posted where nobody could see it (Kent 2026-11-11, GTK).
                    # Tk posts a menu as its own toplevel whatever its parent,
                    # so tkinter is unchanged; `gone` reaps it either way.
                    m=held['menu']=ui.Menu(widget, tearoff=0)
                    for label, cmd in items:
                        m.add_command(label=label,
                                      command=self._context_invoke(cmd))
                self._open_context_menu=m
                self._context_post_serial=getattr(event,'serial',None)
                m.tk_popup(event.x_root, event.y_root)
                # NO grab_release() here. The grab tk_popup takes IS what makes a
                # click anywhere — on the menu or off it — put the menu away;
                # releasing it immediately (as ui.ContextMenu does, "don't do Tk
                # redundant grab") leaves the menu posted until an item is picked
                # (Kent 2026-07-28: "these can't just stick around"). tk_popup
                # saves and restores any grab it displaces, so this doesn't
                # fight the app's modal waits.
            except Exception as e:
                # A context menu is a convenience: never take the page down
                # with it (a destroyed widget mid-list is the likely cause).
                log.info("context menu failed: %s", e)
            # The same right-click is the window's <<ContextMenu>> (bound on
            # the toplevel by ui.ContextMenu), whose do_popup then posted the
            # page menu over this one (Kent 2026-11-11: "just the page
            # defaults"). 'break' ends the event at this widget. webview
            # stops it in widgets.js instead.
            return 'break'
        def gone(event=None):
            """The word (or group) this menu belongs to was destroyed — the page
            advanced, or the action the menu itself offered removed the row — so
            the menu goes with it. A menu whose subject is gone would act on a
            dead sense, and it isn't parented to the widget (it hangs off the
            root, which is what lets it post over the page), so nothing else
            reaps it. Mostly redundant with the click dismissal above, per Kent
            2026-07-28 — but not when the row is destroyed by code."""
            m=held.pop('menu', None)
            if m is None:
                return
            if m is getattr(self, '_open_context_menu', None):
                self._open_context_menu=None
                self._context_post_serial=None
            try:
                if m.winfo_exists():
                    m.unpost()
                    m.grab_release()
                    m.destroy()
            except Exception as e:
                log.info("context menu teardown failed: %s", e)
        # add='+' so this never displaces a binding the widget already has
        # (the play button's praat open, the glyph frame's prev_item).
        widget.bind('<Button-3>', popup, add='+')
        widget.bind('<Destroy>', gone, add='+')
        try:
            if widget._root().tk.call('tk','windowingsystem')=='aqua':
                widget.bind('<Control-Button-1>', popup, add='+') # no Button-3
        except Exception as e:
            log.info("context menu aqua bind skipped: %s", e)
        # Fallback dismissal: if the grab above isn't honoured (this box's
        # XWayland does displace grabs), a click that reaches the WINDOW still
        # clears the menu. Bound once per toplevel — one binding per word would
        # be hundreds — and it dismisses whichever menu is open, not this one.
        try:
            top=widget.winfo_toplevel()
            if not getattr(top,'_azt_ctx_dismiss_bound',False):
                top.bind('<Button>', self.dismiss_context_menu, add='+')
                top._azt_ctx_dismiss_bound=True
        except Exception as e:
            log.info("context menu dismiss bind skipped: %s", e)

    def _context_invoke(self, cmd):
        """Wrap a menu command so choosing it also forgets the menu (Tk unposts
        it for us, but the handle must not outlive the click — the command may
        tear the whole page down)."""
        def run():
            self.dismiss_context_menu()
            cmd()
        return run

    def dismiss_context_menu(self, event=None):
        """Put away any posted per-item context menu. Safe to call when none is
        open (the toplevel <Button> fallback calls it on EVERY click)."""
        m=getattr(self, '_open_context_menu', None)
        if m is None:
            return
        # Widget bindings fire before the toplevel's, so the very right-click
        # that posted the menu would otherwise arrive here and unpost it again
        # immediately. Same event serial = same click; leave it alone.
        if (event is not None and getattr(event, 'serial', None) is not None
                and getattr(event, 'serial', None)
                    == getattr(self, '_context_post_serial', None)):
            return
        self._open_context_menu=None
        self._context_post_serial=None
        try:
            if m.winfo_exists():
                m.unpost()
                m.grab_release() # hand input back to the page
        except Exception as e:
            log.info("context menu dismiss failed: %s", e)

    def set_sense_illustration(self, sense):
        _t0=time.perf_counter() # DIAG (1.3.13): see build_verify_layout log
        try:
            if not sense.image or not sense.image.base_img:
                # don't reload images unnecessarily;
                # base_img is None if image failed to load.
                # local_only: sorting never fetches images (no GitHub
                # resolver) — show what's on disk, or move on.
                iuri=sense.illustrationURI(local_only=True)
                if iuri in self.theme.image_cache:
                    sense.image=self.theme.image_cache[iuri]
                elif iuri:
                    sense.image=ui.Image(iuri)
                    # Cache the loaded image by URI so senses that share an
                    # illustration share one base bitmap (and one scaled pixmap).
                    self.theme.image_cache[iuri]=sense.image
            img=sense.image
            if img and img.base_img:
                # CACHE the scaled PhotoImage: scale() re-runs PIL.resize() AND
                # allocates a NEW Tk PhotoImage (an X pixmap) every call. The same
                # word's 65px image is shown across all three prep checks, every
                # re-verify, the profile sort, and transcription — so build it ONCE
                # per (image, zoom) and hand the same object to every button. Keyed
                # by theme scale + this fixed 65px/height target; rebuilt only if
                # the zoom changes. (Tk shares one pixmap across many widgets.)
                key=self._fit_key(img,(self.theme.scale,65,'height'))
                prepared=getattr(img,'_scaled_key',None)==key
                if prepared and getattr(img,'scaled',None) is not None:
                    self._n_built+=1
                    return img.scaled # fully built already (compiled PhotoImage)
                if prepared and getattr(img,'scaled_img',None) is not None:
                    # The slow PIL open/decode/resize was done off-thread by the
                    # preloader (prepare()); only the cheap Tk PhotoImage compile is
                    # left, and it must run here on the main thread.
                    _c=time.perf_counter()
                    img.compile()
                    self._compile_t+=time.perf_counter()-_c
                    self._n_compiled+=1
                    return img.scaled
                img.scale(key[0], pixels=key[1], scaleto=key[2])
                img._scaled_key=key
                self._n_scaled+=1
                return img.scaled
        finally:
            self._img_t+=time.perf_counter()-_t0
    # -- Sort button frame factories --

    def sort_button_frame(self, parent, sort_obj, groups, **kwargs):
        return SortButtonFrame(parent, sort_obj, groups, **kwargs)

    def relayout_group_buttons(self, columns):
        """Re-lay the live sort button frames for a new column count.

        The seam the `buttoncolumns` setter reaches the page through, so the
        settings layer asks a presenter rather than importing a widget class
        — the same arrangement as every other backend→frontend call here.
        Returns the number of frames re-laid; 0 before `Sort!`, when there
        is no frame yet and the next one built will read the setting itself."""
        return SortButtonFrame.relayout_all(columns)

    def sort_group_button_frame(self, parent, sort_obj, **kwargs):
        return SortGroupButtonFrame(parent, sort_obj, **kwargs)

    def sort_glyph_group_button_frame(self, parent, sort_obj, **kwargs):
        return SortGlyphGroupButtonFrame(parent, sort_obj, **kwargs)

    def group_button_class(self, macrosort):
        """Return the appropriate button frame class for sort/macrosort."""
        if macrosort:
            return SortGlyphGroupButtonFrame
        return SortGroupButtonFrame

    # -- Composite UI builders --

    def offer_profile_setup(self, parent, note, scope=None):
        """No syllable-profile data yet for this ps: offer to affirm the machine
        analysis as profiles, or go sort syllable profiles first. `scope` (optional)
        spells out which words Trust would affect. Returns 'affirm'/'sort'/'cancel'."""
        result={'choice':'cancel'}
        # Build withdrawn, then deiconify — so it appears composed and placed,
        # rather than mapping empty and reflowing (the "took a bit / wrong spot").
        w=ui.Window(parent, title=_("Set up syllable profiles?"), exit=False,
                    withdrawn=True)
        n=ui.Label(w.frame, text=note, font='instructions',
                  row=0, column=0, columnspan=3, sticky='ew', padx=10, pady=6)
        n.wrap()
        brow=1
        if scope:
            # Show the SCOPE of the trust decision (which words, their primitives,
            # and the machine profile they'd get) so it isn't made blind.
            sl=ui.Label(w.frame, text=scope, font='small', anchor='w',
                    justify='left', row=1, column=0, columnspan=3, sticky='w',
                    padx=10, pady=4)
            sl.wrap() # a group line lists all its words (_affirm_scope_text)
            brow=2
        def choose(c):
            result['choice']=c
            w.destroy()
        ui.Button(w.frame, text=_("Trust machine analysis; \nmaybe correct later"),
                 cmd=lambda:choose('affirm'), font='instructions',
                 row=brow, column=0, sticky='ew', padx=4)
        ui.Button(w.frame, text=_("Sort syllable profiles manually; \ncome back here later"),
                 cmd=lambda:choose('sort'), font='instructions',
                 row=brow, column=1, sticky='ew', padx=4)
        # Says what it does: the sort goes on, without the unprofiled words
        # (Kent 2026-11-13).
        ui.Button(w.frame, text=_("Continue without these words"),
                 cmd=lambda:choose('cancel'),
                 font='small', row=brow, column=2, sticky='ew', padx=4)
        w.update_idletasks() #lay out widgets before showing
        w.deiconify()
        w.lift()
        parent.wait_window(w)
        return result['choice']
    @staticmethod
    def _hold_place(parent, sortitem, row=1):
        """Keep the presented item's row at its height after it is destroyed,
        until the next item is built: the page went word > empty > word and
        bounced up and down on every selection (Kent 2026-11-11, webview: "I
        just don't want to go A>0>B>0>C>0"). The next item resets the floor, so
        a smaller word may still shrink the row; only the empty step is gone.
        Wraps the instance's destroy, since several callers destroy it.

        The floor is NOT dropped as soon as the next item is created: that
        item draws in pieces (frame, then its label, image and buttons), and
        dropping the floor first still flashed an empty row (Kent 2026-11-11:
        "still a quick bounce to zero"). Instead, once the new item has drawn,
        the floor becomes the new item's own height."""
        def refloor(tries=5):
            try:
                if not sortitem.winfo_exists():
                    return  # already gone; held_destroy set the floor
                h = sortitem.winfo_height()
                if h > 1:
                    parent.rowconfigure(row, minsize=h)
                elif tries:
                    parent.after(100, lambda: refloor(tries - 1))
            except Exception as e:
                log.info("sort item place not reset: %s", e)
        try:
            parent.after(150, refloor)
        except Exception as e:
            log.info("sort item place not reset: %s", e)
        destroy = sortitem.destroy
        def held_destroy():
            try:
                h = sortitem.winfo_height()
                if h > 1:
                    parent.rowconfigure(row, minsize=h)
            except Exception as e:  # the page itself may be going
                log.info("sort item place not held: %s", e)
            destroy()
        sortitem.destroy = held_destroy

    def build_present_sense(self, runwindow_frame, buttonframe, text, sense):
        """Build the sort item display for a single sense. Returns the frame."""
        sortitem = ui.Frame(runwindow_frame, column=1, row=1,
                           sticky='nw', border=True)
        self._hold_place(runwindow_frame, sortitem)
        l = ui.Label(sortitem, text=text, font='readbig', sticky='w')
        # LOAD it here, as the group buttons and verify rows do: this used only a
        # sense.image something else had already loaded (the slice preloader),
        # and pooled sorting skips that preload, so most words came up with no
        # picture (Kent 2026-12-03, "presentation doesn't show images?").
        try:
            scaled = self.set_sense_illustration(sense)
        except Exception as e:
            log.info(f"Couldn't load/scale image for {sense.id}: {e}")
            scaled = None
        # A missing/corrupt file can load without raising but yield no
        # scaled bitmap: sorting just shows NO image (word collection
        # shows its 'no image' placeholder via ImageFrame instead).
        if scaled is not None:
            l['image'] = scaled
            l['compound'] = 'left'
        l.wrap()
        self._drag_to_sort([sortitem, l])
        # `|>` / `[|>]` beside the word being sorted (Kent 2026-11-05). A
        # verify page's play-all ends here: its page is gone.
        self._stop_playall()
        try:
            program = buttonframe.program
            play_buttons.play_buttons(sortitem, sense, program,
                        node=self._word_sound_node(program, sense),
                        task=getattr(buttonframe, 'task', None),
                        row=0, column=1, padx=4)
        except Exception as e:
            log.info("sort-page play buttons skipped: %s", e)
        buttonframe.sortitem = sortitem
        # The class escape was a button at the BOTTOM of the page until Kent
        # 2026-08-21 — now it is a right-click on the word, matching the verify
        # page. Same gate the button had (SortButtonFrame: 'S' sort, non-primitive
        # check); advancing still means what it meant there.
        try:
            params = buttonframe.program.params
            if (getattr(buttonframe, 'cvt', None) == 'σ'
                    and not params.is_syllable_primitive_check(
                        getattr(buttonframe, 'check', None))):
                def advance():
                    # The word is already out of the live to-sort list, so tell
                    # sortselected to ADVANCE rather than read the now-empty
                    # selection as Exit (which fired the spurious 'not done'
                    # warning). Mirrors 'Not {profile}'.
                    buttonframe.task._notprofile_advance = True
                    if getattr(buttonframe, 'sortitem', None):
                        buttonframe.sortitem.destroy()
                self.attach_context_menu(l, self.class_escape_items(
                            buttonframe.task, sense, on_applied=advance))
            elif (getattr(buttonframe, 'cvt', None) != 'σ'
                    and not getattr(buttonframe, 'macrosort', False)
                    and buttonframe.program.slices.profile()
                    and buttonframe.task.offers_not_profile()):
                # SEGMENTAL/TONE: 'Not {profile}' on the word (Kent 2026-08-31).
                # Same gesture the verify page already offers
                # (sorting_engine's `elif profile:` menu item) and the same
                # action as the sort page's own button, which STAYS below for
                # now — two affordances, one wording, deliberately identical.
                # macrosort is excluded because the thing presented there is a
                # GROUP, not a word, so "not this profile" has no referent.
                profile = buttonframe.program.slices.profile()
                def notprofile():
                    # Mirrors sort_buttons.getanotherskip's notprofile() — keep
                    # the two in step, and if that button is ever removed this
                    # becomes the only copy.
                    todo = buttonframe.task.itemstosort()
                    if todo:
                        buttonframe.task.unverify_profile(todo[0])
                    # Advance with NO group chosen → maybesort restarts without it.
                    if getattr(buttonframe, 'sortitem', None):
                        buttonframe.sortitem.destroy()
                self.attach_context_menu(l, [
                    (buttonframe.task.not_profile_label(), notprofile)])
        except Exception as e:
            log.info("sort-page class-escape menu skipped: %s", e)
        return sortitem

    @staticmethod
    def _drag_to_sort(widgets):
        """Make the presented item draggable onto a group button: the drop
        chooses that group, as a click on it does (Kent 2026-11-30;
        _GroupButtonFrame.join_dropped). A source only, never a drop target;
        `dragthreshold` keeps its clicks and right-click menu."""
        for w in widgets:
            try:
                w.draggable=True
                w.droppable=False
                w.dragthreshold=8
                w.drag_to_sort=True
                w.draggable_bindings()
                w.dnd_bindings()
            except Exception as e:
                log.info("drag-to-sort not on %s: %s",type(w).__name__,e)

    def build_present_group(self, runwindow_frame, buttonframe, sort_obj,
                           item, kwargs):
        """Build the sort item display for a group. Returns frame or None."""
        sortitem = ui.Frame(runwindow_frame, border=True,
                           column=1, row=1, sticky='nw')
        ui.Label(sortitem, text='', width=5, sticky='')
        # reverifiable: the group presented for macrosorting may be the wrong
        # group to be giving a letter to at all — right-click reverifies it
        # first (Kent 2026-07-28), instead of hunting the Advanced menu.
        tosort_frame = SortGroupButtonFrame(sortitem, sort_obj,
                                           show_check=True, label=True,
                                           reverifiable=True,
                                           sticky='', **kwargs)
        if tosort_frame.hasexample:
            self._hold_place(runwindow_frame, sortitem)
            buttonframe.sortitem = sortitem
            self._drag_to_sort([sortitem]
                               + SortGroupButtonFrame.join_parts(sortitem))
            return sortitem
        else:
            tosort_frame.destroy()
            return None

    def build_sort_layout(self, runwindow, img_mod, page_icon,
                         instructions, sort_obj, groups, macrosort):
        """Build the main sort window layout. Returns (groupsFrame, buttonframe)."""
        f = runwindow.frame
        ui.Label(f, image=f'sort{img_mod}',
                row=0, column=0, rowspan=3, sticky='new', anchor='center')
        ui.Label(f, image=page_icon, image_pixels=270,
                row=3, column=0, #rowspan=3, 
                sticky='nw')
        groupsFrame = ui.Frame(f, column=1, row=2,
                              rowspan=2, pady=0, sticky='nsew')
        f.rowconfigure(1, weight=0)
        f.rowconfigure(2, weight=1)
        f.columnconfigure(0, weight=0)
        f.columnconfigure(1, weight=1)
        ui.Label(groupsFrame, text=instructions, font='instructions',
                anchor='c', sticky='sew')
        # BEFORE the group buttons, which register with it as they are built
        # (group_play_buttons).
        self._start_sort_playall(runwindow, groupsFrame, sort_obj)
        buttonframe = SortButtonFrame(groupsFrame, sort_obj, groups,
                                     macrosort=macrosort,
                                     joinable=True,
                                     row=1, sticky='nsew', columnspan=2)
        # WRAP THESE ROWS TOO. The verify page got this on 2026-09-02 and this
        # page did not, because they are separate builders — so `midrib` still
        # ran off the right edge here, clipped mid-word at the scrollbar, while
        # the verify page had been fixed (Kent 2026-09-03, same session).
        #   groupsFrame, NOT the scroller: it is grid column 1 with weight 1, so
        # its width comes from the LAYOUT (the window minus the icon column),
        # where a ScrollingFrame's canvas/content are sized by what is inside
        # them and cannot be measured to size their own children.
        #   maxdepth=5: rows here are deeper than on the verify page —
        # buttonframe → SortGlyphGroupButtonFrame → row frame → the labelled
        # button — and the helper's default of 2 would not reach them.
        #   reserve is A STARTING GUESS, not a measurement: each row also holds
        # the group label, the play button and the profile tag as siblings of
        # the text, and I cannot read their widths from here. The helper logs
        # the width it used, so one run says whether this is right; over-wide is
        # visible and reportable, under-wide reads as a font bug.
        #   runwindow.frame, NOT groupsFrame — measured, not guessed (Kent's
        # DIAG, 2026-09-03): groupsFrame settles at 656-686px while its rows
        # render ~1200, so it is not the width the rows actually get, whereas
        # the verify page's runwindow.frame reports 1438 and lays out correctly.
        # Same container as the verify page, which is one less thing to differ.
        #   reserve=500 is now ARITHMETIC rather than an estimate: the row
        # carries a group label (~180), a play button (~100), the profile tag
        # (~90) and borders (~40) beside the text, ≈440, plus the scrollbar. On
        # a 1438px frame that leaves ~938, less the ~60px illustration the
        # helper subtracts per target, ≈878 — which is the ~870 the overflowing
        # rows needed.
        # reserve=120 now means only the RIGHT margin — profile tag + scrollbar.
        # Everything left of the text (group label, play button, illustration)
        # is measured from the target's own offset, so the labelled and
        # unlabelled variants of this page no longer need different numbers.
        #   THE WINDOW is the container — the AVAILABLE width, margins included.
        #
        # Not the box (`buttonframe`): the box hugs its content and the content
        # is what we are wrapping, so measuring it is circular — it wrapped too
        # early before a refresh and CLIPPED after (Kent 2026-09-04). Not
        # `runwindow.frame` either: that stops at the centred block's edge, and
        # the dead margins around it are DELIBERATE but are also space the
        # scroller may grow INTO rather than wrap ("those margins are space that
        # I would expect we increase the scrolling frame into, rather than
        # wrap").
        #
        # So the budget is the window minus what is actually to the row's left,
        # minus a right margin. The offset is MEASURED from the container's left
        # edge to each target, so it absorbs the left margin, the icon column
        # and the row's own chrome without any of them being estimated — which
        # is what stops the labelled and unlabelled variants needing different
        # numbers. `reserve` is only the right-hand allowance.
        self._sortplay_scroller = buttonframe
        ui.wrap_to_container(runwindow,cols=1,reserve=120,
                        targets_parent=buttonframe,maxdepth=5)
        return groupsFrame, buttonframe

    def attach_group_rename(self, widgets, parent, task, group,
                           on_renamed=None):
        """Right-click → "this group is misnamed" on every surface that shows the
        profile NAME: the verify page's title, instructions and last button
        (Kent 2026-08-24 — the same trio `syllable_group_name`'s docstring
        names). Deliberately NOT the group button beside "Reverify this group":
        reverify appears alone.

        No-op outside the syllable PROFILE check — the primitives' groups
        ('C'/'V', syllable counts) are not names anyone renames."""
        try:
            params=task.program.params
            if getattr(task,'cvt',None)!='σ':
                return
            if params.is_syllable_primitive_check(params.check()):
                return
            # The whole group's one-axis moves first (Kent 2026-11-11), then
            # the rename within the class.
            items=self.group_escape_items(task, group, on_applied=on_renamed)
            items.append((_("These words aren’t {group}…").format(group=group),
                    lambda: self.ask_group_rename(parent, task, group,
                                                on_renamed=on_renamed)))
            for w in widgets:
                if w is not None:
                    self.attach_context_menu(w, items)
        except Exception as e:
            log.info("group-rename menu skipped: %s", e)

    def attach_group_edge_escape(self, widgets, task, group, on_applied=None):
        """Pooled EDGE pages (initial/final consonant or vowel): right-click the
        title, instructions or OK → "All of these are vowel final" — the per-word
        item ('vowel final', Sort.not_profile_label) for the whole group: each word's
        edge value is flipped (back to unverified on the syllable page) and its
        profile cleared (Kent 2026-12-02: mark the whole group in the wrong
        category, rather than move it to another profile). Then the page ends."""
        try:
            if getattr(task,'cvt',None) not in ('C','V') or not task.pooled_edge():
                return
            what=task.not_profile_label()
            def apply():
                words=list(getattr(task,'currentsortitems',None) or [])
                log.info("group edge escape on %r: %d word(s) → %s",group,
                         len(words),what)
                task.unverify_profiles(words)
                if on_applied:
                    on_applied()
            items=[(_("All of these are {what}").format(what=what), apply)]
            for w in widgets:
                if w is not None:
                    self.attach_context_menu(w, items)
        except Exception as e:
            log.info("group edge escape menu skipped: %s", e)

    def ask_group_rename(self, parent, task, group, on_renamed=None):
        """'These words aren't {group}…' — page 1. The same chooser
        `pick_syllable_profile` uses for ONE word, with the verb changed: it
        renames the GROUP. Legal profiles for this class that aren't already in
        play, plus 'Other…' → by-hand entry."""
        params=task.program.params
        beg,syls,end=params.parse_profile_class(task.program.slices.profile())
        if beg is None:
            log.info("ask_group_rename: no profile class set; ignoring.")
            return
        options=[p for p in params.unused_profiles_for_class(beg,syls,end,
                                                    limit=12) if p!=group]
        w=ui.Window(parent, title=_("What is this group really?"), exit=False)
        ui.Label(w.frame, text=_("These words are all marked {group}. "
                    "What should they be?").format(group=group),
                    font='instructions', row=0, column=0, sticky='ew')
        def apply(new):
            w.destroy()
            task.rename_profile_group(group,new)
            if on_renamed:
                on_renamed()
        # THE OPTIONS SCROLL; THE ESCAPES DO NOT (Kent 2026-08-31, Windows:
        # "bottom options run off the page"). Everything used to be gridded
        # straight into w.frame — up to twelve profile buttons plus the two
        # escapes, fifteen rows at font 'normal' — so on a short or scaled
        # screen the page simply ran past the bottom edge. The rows that fell
        # off were the LAST two, i.e. 'Other…' and 'Cancel', and this window is
        # built exit=False, so a user who cannot reach Cancel has no button at
        # all. Put the variable-length list in a scroll frame and keep the
        # fixed escapes outside it, always on screen — the same shape Kent
        # asked for on the sibling entry page ("the OK|these groups line should
        # be just under the field").
        w.frame.grid_rowconfigure(1, weight=1)
        w.frame.grid_columnconfigure(0, weight=1)
        scroll=ui.ScrollingFrame(w.frame, row=1, column=0, sticky='nsew')
        r=0
        for prof in options:
            ui.Button(scroll.content, text=prof, cmd=lambda p=prof:apply(p),
                        anchor='w', font='normal', row=r, column=0,
                        sticky='ew'); r+=1
        if not options:
            ui.Label(scroll.content,
                        text=_("(every simple profile here is already used)"),
                        font='instructions', row=r, column=0, sticky='ew')
        ui.Button(w.frame, text=_("Other… (set a profile by hand)"),
                    cmd=lambda:self._group_rename_freeentry(w, parent, task,
                                                group, beg, syls, end, apply),
                    anchor='w', relief='flat', font='normal',
                    row=2, column=0, sticky='ew')
        ui.Button(w.frame, text=_("Cancel — go back"), cmd=w.destroy,
                    anchor='w', relief='flat', font='normal',
                    row=3, column=0, sticky='ew')
        # Reflow or the list is invisible (grid_propagate(0)) — but SCHEDULED
        # and only once the window is really mapped: reflow drains
        # synchronously, and XWayland deadlocks draining into an unmapped
        # window (ui_tkinter.py:1411-1415). Same rule as the boards.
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
                log.info("group-rename list reflow failed: %s", e)
        try:
            w.after_idle(_settle)
        except Exception as e:
            log.info("could not schedule group-rename reflow: %s", e)
        return w

    def _group_rename_freeentry(self, page1, parent, task, group,
                               beg, syls, end, apply):
        """Page 2: type the profile by hand, validated against the class
        primitives exactly as `_syllable_profile_freeentry` does for one word."""
        page1.destroy()
        params=task.program.params
        w=ui.Window(parent, title=_("Set a profile by hand"), exit=False)
        warn=ui.Label(w.frame, text='\n'.join([
            _("⚠ Setting a profile by hand is a linguist’s "
            "call — work with your language team."),
            _("This renames EVERY word marked {group}.").format(group=group),
            _("It must be {beg}-initial, {end}-final, and "
            "{n} syllable(s)").format(beg=beg,end=end,n=syls)]),
            font='instructions', row=0, column=0, columnspan=2, sticky='ew')
        warn.wrap()
        var=self.string_var(value='')
        self.entry_field(w.frame, text=var).grid(row=1, column=0, sticky='ew')
        msg=ui.Label(w.frame, text='', font='instructions', row=2, column=0,
                    columnspan=2, sticky='ew')
        def submit():
            prof=(var.get() or '').strip().upper()
            if not params.profile_fits_class(prof,beg,syls,end):
                msg['text']=_("‘{p}’ doesn’t fit this class.").format(p=prof)
                return
            w.destroy()
            apply(prof)
        ui.Button(w.frame, text=_("Use this profile"), cmd=submit,
                    anchor='c', font='instructions', row=3, column=0,
                    sticky='ew')
        ui.Button(w.frame, text=_("← Back"),
                    cmd=lambda:(w.destroy(),
                                self.ask_group_rename(parent,task,group)),
                    anchor='c', font='instructions', row=3, column=1,
                    sticky='ew')
        return w

    # -- Word/phrase play buttons and play-all (Kent 2026-11-05) --
    # A lexicon built from text recordings has no glosses or images: the user
    # knows a word only by hearing it and its phrase. See frontend/
    # play_buttons.py for the buttons and the PlayAll controller.

    def _stop_playall(self):
        """Stop (and forget) the current page's play-all, if any. Called when
        another page is built, so play-all never outlives its page."""
        pa=getattr(self,'_playall',None)
        self._playall=None
        if pa is not None:
            pa.stop()
        # the sort page's stops too (a new word, or another page), but stays:
        # its group buttons are still there
        sp=getattr(self,'_sortplayall',None)
        if sp is not None:
            sp.stop()

    def _start_verify_playall(self, runwindow, header, sort_obj, macrosort,
                              scroller, canary_alive):
        """A "Play all" for this verify page, put in `header` once the first
        row with a playable word registers (build_verify_button). Not on the
        macrosort page: its rows are groups, not words. `scroller` and
        `canary_alive` are functions because the page makes its scroller and
        canary after its header."""
        self._stop_playall()
        self._play_program=getattr(sort_obj,'program',None)
        self._play_task=sort_obj
        self._play_pair=None    # playback() result, asked once per page
        if macrosort:
            return
        def alive():
            if runwindow.exitFlag.istrue():
                return False
            return canary_alive()
        self._playall=play_buttons.PlayAll(header, scroller=scroller,
                                           alive=alive, row=0, column=2,
                                           sticky='w', padx=10)

    def _start_sort_playall(self, runwindow, groupsFrame, sort_obj):
        """The sort page's "Play all", over its group buttons' example words
        (Kent 2026-11-06: as the verify page's — the same PlayAll). Its button
        goes beside the instructions once the first group registers."""
        old = getattr(self, '_sortplayall', None)
        if old is not None:
            old.stop()
        self._sortplay_root = groupsFrame
        self._sortplay_scroller = None   # the group buttons' frame, once made
        self._sortplay_pair = None       # playback() result, asked once per page
        def alive():
            try:
                return (groupsFrame.winfo_exists()
                        and not runwindow.exitFlag.istrue())
            except Exception:
                return False
        self._sortplayall = play_buttons.PlayAll(
                        groupsFrame,
                        scroller=lambda: getattr(self, '_sortplay_scroller', None),
                        alive=alive, row=0, column=1, sticky='se', padx=10)

    def group_play_buttons(self, gbf):
        """`▶` / `[▶]` on a sort-page group button (SortGroupButtonFrame), for
        its example word, and its place in the page's play-all. Only under the
        sort page's group buttons; nothing when the button itself plays."""
        pa = getattr(self, '_sortplayall', None)
        root = getattr(self, '_sortplay_root', None)
        sense = getattr(gbf, '_sense', None)
        if pa is None or root is None or sense is None:
            return
        if getattr(gbf, '_playable', False):
            return
        def up(o):   # tkinter's `master`; `parent` where a backend lacks it
            return getattr(o, 'master', None) or getattr(o, 'parent', None)
        w = gbf
        while w is not None and w is not root:   # under this page's groups?
            w = up(w)
        if w is None:
            return
        program = gbf.program
        if self._sortplay_pair is None:
            self._sortplay_pair = play_buttons.playback(program, gbf.task)
        if self._sortplay_pair[0] is None:
            return
        pb = play_buttons.play_buttons(gbf, sense, program,
                        node=self._word_sound_node(program, sense),
                        row=0, column=11, pair=self._sortplay_pair, padx=2)
        if pb.frame is None or not pb.can_play_word:
            return
        marker = ui.Label(gbf, text=' ', column=10, row=0, sticky='w')
        # Reading order: the button's place in the group-button list (index ==
        # grid position; it re-grids as groups come and go), read at start.
        def key(b=gbf):
            groups = getattr(getattr(self, '_sortplay_scroller', None),
                             'groupbuttonlist', [])
            o = b
            while o is not None and not any(o is g for g in groups):
                o = up(o)
            return next((i for i, g in enumerate(groups) if g is o), len(groups))
        pa.add(key, gbf, pb.play_word, marker=marker,
               context=pb.play_phrase if pb.phrase_player else None)

    def _word_sound_node(self, program, sense):
        """The node whose sound IS the word on this page: the tone frame's
        example on a tone page, else the form being sorted."""
        try:
            params=program.params
            if params.cvt()=='T':
                return sense.examples.get(params.check())
            return sense.ftypes.get(params.ftype())
        except Exception:
            return play_buttons.word_node(sense)

    def _verify_play_column(self, bf, sense, row, column):
        """`|>` / `[|>]` inside a verify row, and the row's place in
        play-all. Columns 10/11 of the row frame, clear of whatever else the
        row carries (empty grid columns take no space)."""
        program=getattr(self,'_play_program',None)
        if program is None:
            return
        if getattr(self,'_play_pair',None) is None:
            self._play_pair=play_buttons.playback(
                                program,getattr(self,'_play_task',None))
        if self._play_pair[0] is None:
            return
        pb=play_buttons.play_buttons(bf, sense, program,
                        node=self._word_sound_node(program,sense),
                        row=0, column=11, pair=self._play_pair, padx=2)
        pa=getattr(self,'_playall',None)
        if pb.frame is None or not pb.can_play_word or pa is None:
            return
        # Where play-all shows, by SHAPE, which row is playing.
        marker=ui.Label(bf, text=' ', column=10, row=0, sticky='w')
        # A function, read at play: rows shift when a split inserts one.
        pa.add(lambda bf=bf,rc=(row,column):self._slot_key(bf,rc),
               bf, pb.play_word, marker=marker,
               context=pb.play_phrase if pb.phrase_player else None)

    def build_verify_layout(self, runwindow, title, page_icon, instructions,
                           prog_text, img_mod, group,
                           items, sort_obj, macrosort, oktext,
                           min_to_multicolumn, buttoncolumns,
                           verifybutton_fn, join_fn, prep=None):
        """Build the verify window layout.
        Returns (buttonframe, verifycanary)."""
        self._vpage=None # set below for a page of word rows
        f = runwindow.frame
        # Let the content area expand to fill the kiosk screen
        # Override the centering spacers (rows 0,2 weight=3 from Window.post_tk_init)
        f.grid_rowconfigure(1, weight=1)
        f.grid_columnconfigure(1, weight=1)
        titles = ui.Frame(f, column=1, row=0, columnspan=1, sticky='w')
        titlelabel = ui.Label(titles, text=' '.join(title), font='title',
                column=0, row=0, sticky='w')
        # Optional progress indicator beside the title (e.g. "(N remaining)" /
        # "(last group)"); supplied by the caller as prog_text, blank if None.
        ui.Label(titles, text=(prog_text or ''), anchor='w', padx=10,
                column=1, row=0, sticky='ew')
        self._start_verify_playall(runwindow, titles, sort_obj, macrosort,
                                   lambda: buttonframe,
                                   lambda: verifycanary.winfo_exists())
        ui.Label(f, image=page_icon, text='', row=0, column=0, sticky='nw')
        i = ui.Label(titles, text=instructions,
                    row=1, column=0, columnspan=2, sticky='wns')
        i.wrap()
        if group != 'NA':
            ui.Label(f, image=f'verify{img_mod}', text='',
                    row=1, column=0, sticky='nws')
        #If we ever generalize this, we need to add macrosort below.
        if not macrosort and False: #off for now
            def _join_now(x):
                join_fn(sortgroup=x)
                verifycanary.destroy()
            ui.Button(f, text=_("This is a duplicate group"),
                 cmd=lambda x=group:_join_now(x), anchor='w',
                 font='instructions', row=2, sticky='ew')
        # Canary holds the OK button; the user clicks it when the list is all
        # confirmed. Created now (so verify can wait on it) but gridded AFTER the
        # items (so it sits right below them and doesn't inflate the scrollregion
        # — gridding it at a huge sentinel row blew the scroll region up ~5x).
        if macrosort:
            # reverifiable: each row here is a VERIFIED sort group being checked
            # against a letter. Left click removes it from the letter; right click
            # sends it back to verify, for when the group itself is the problem
            # (Kent 2026-07-28).
            buttonframe = SortButtonFrame(f, sort_obj,
                                         list(items), macrosort=True,
                                         show_check=True, reverifiable=True,
                                         remove_on_click=True, column=1,
                                         row=1, sticky='nsew', columnspan=2)
            verifycanary = ui.Frame(buttonframe.content, sticky='ew')
            verifycanary.grid(row=buttonframe.content.nrows(),column=0,sticky='ew')
            ui.Button(verifycanary, text=oktext,
                     cmd=lambda: verifycanary.destroy(), # click-time lookup
                     anchor='w', font='instructions',
                     column=0, row=0, sticky='ew')
            # Reveal the kiosk run window. SortButtonFrame built itself behind its
            # own `with task.waiting()` wait, but that wait is opened on the
            # (withdrawn) TaskWindow, so its showafterwait is False and waitdone
            # reveals nothing — and by here that wait is already inactive, so this
            # waitdone() is a no-op. The run window was created withdrawn
            # (getrunwindow, no msg) and nothing else reveals it, so deiconify it
            # explicitly, exactly as the sort path does in presenttosort(). Without
            # this the macrosort verify window never appears.
            runwindow.waitdone() #built synchronously
            if not runwindow.exitFlag.istrue():
                runwindow.deiconify()
                runwindow.update_idletasks()
                # REFLOW WITH THE CANARY IN IT. Nothing did, and that is the
                # whole bug (field, OBT's Windows machine, 2026-09-01): the OK
                # button is gridded into the scroll content just above, but the
                # only reflow armed for this page was scheduled at the END of
                # SortButtonFrame.__init__ — BEFORE the canary existed — so the
                # FIFO idle queue could run _do_configure_interior on a stale
                # reqheight and set the scrollregion to end at the last group
                # button. The button was built and alive the whole time, simply
                # outside the scrollable area, with the scrollbar already at its
                # end: nothing to scroll to. Confirmed by test — removing one
                # group row mutated the content, re-fired <Configure>, and the
                # button appeared.
                #
                # WORSE THAN COSMETIC, which is why this is a small fix to a
                # serious bug: the page blocks on wait_window(verifycanary), so
                # with OK unreachable the page can only be QUIT, never finished.
                #
                # Placed HERE rather than beside the grid() call: reflow() reads
                # content.winfo_reqheight(), and grid() only queues that
                # recompute as an idle task — the update_idletasks() above is
                # what makes the measurement true. Exactly the trap
                # ScrollingFrame.reflow's own docstring documents, and the
                # non-macrosort branch's resume_configure() at the end of its
                # word list is the same move.
                buttonframe.reflow()
        else:
            buttonframe = ui.ScrollingFrame(f, row=1, column=1, rowspan=2,
                                            sticky='wsn')
            real_items=[it for it in items if it is not None]
            # Columns are the user's setting (like every other sort window).
            bc = max(buttoncolumns, 1)
            ntotal=len(real_items)
            # SINGLE PAGE, built behind a background-load WAIT (restored per Kent
            # 2026-06-17). The list is slice-bounded (one CV-profile in one ps for
            # segmental, ≤MAX_SLICE for syllable prep). Build the first screenful
            # behind a "loading" wait, reveal, then stream the rest in behind it —
            # the proven segmental path. (The real freeze is page SIZE / the next
            # window transition, handled by small slices + a reused window.)
            # Completion sentinel: off-screen (child of f, NOT the scroll content)
            # so wait_window(verifycanary) returns only on the final OK. The
            # visible OK button lives at the END of the word list.
            verifycanary=ui.Frame(f)
            # WHO ENDED THE PAGE. It closed with 14 words still on it, after
            # a drop that did not end it (Kent's log 2026-11-12 17:05): some
            # other caller destroyed the canary. Log the calling frames on
            # every ending until that caller is found.
            _end=verifycanary.destroy
            def _logged_end():
                import traceback
                where=' <- '.join('{}:{} {}'.format(
                            fs.filename.rsplit('/',1)[-1],fs.lineno,fs.name)
                            for fs in reversed(traceback.extract_stack()[-8:-1]))
                log.info("verify page ending: %s", where)
                _end()
            verifycanary.destroy=_logged_end
            reveal=min(24, ntotal) # first screenful shown before the rest streams
            nav_row=(ntotal+bc-1)//bc # row just past the last item
            # What a sameSort split needs to add a row after the build: the
            # slots (filled by _note_slot), and the OK row to move below
            # (_add_verify_row puts the new row right after its group).
            self._vpage={'scroller':buttonframe, 'bc':bc, 'nslots':ntotal,
                         'nav_row':nav_row, 'navframe':None,
                         'verifybutton_fn':verifybutton_fn, 'rows':[],
                         'runwindow':runwindow}
            # Instrumentation (to answer "what's limited at N items"): time the
            # build and log RSS before/after. Read these in the log as
            # "verify build: N items in Ts, RSS A→B MB".
            _t0=time.perf_counter(); _rss0=_rss_mb()
            self._diag_reset() # DIAG: partition this build's seconds
            # Breadcrumb BEFORE the build: a wedged build used to log
            # nothing at all — not even its size (2026-07-24, the
            # crippled V1=V2 NA page).
            log.info("verify build starting: %d items, %d cols", ntotal, bc)
            # DIAG (1.3.14): reset the run window's per-tick drive_work counters.
            runwindow._dw_work_t=runwindow._dw_prog_t=runwindow._dw_gap_t=0.0
            runwindow._dw_ticks=0; runwindow._dw_last_end=None
            def _place(slot):
                _v=time.perf_counter()
                verifybutton_fn(buttonframe.content, real_items[slot],
                               row=slot // bc, column=slot % bc, label=False)
                self._vb_t+=time.perf_counter()-_v
            def _grid_ok():
                # OK at the END of the word list (where OK belongs, as in every
                # other sort); clicking it ends the verify (destroys the canary).
                navframe=ui.Frame(buttonframe.content, sticky='ew')
                navframe.grid(row=nav_row, column=0, columnspan=bc, sticky='ew')
                self._vpage['navframe']=navframe
                # Looked up at CLICK time: the prep page (verify_slice) wraps
                # the canary's destroy after this is built, to finish the
                # slice on webview, which fires no <Destroy> (2026-11-13).
                okbutton=ui.Button(navframe, text=oktext, font='instructions',
                         cmd=lambda: verifycanary.destroy(),
                         column=0, row=0, sticky='ew', padx=4)
                # The profile name is shown in all three of these, so "this
                # group is misnamed" is available wherever the name is (Kent
                # 2026-08-24). Renaming ends the page: the group the user was
                # verifying no longer exists under that name.
                def _renamed():
                    # Not OK: verify() must not record the old name verified.
                    sort_obj._verify_ended_by='group renamed or moved'
                    verifycanary.destroy()
                self.attach_group_rename([titlelabel, i, okbutton], runwindow,
                            sort_obj, group, on_renamed=_renamed)
                self.attach_group_edge_escape([titlelabel, i, okbutton],
                            sort_obj, group, on_applied=_renamed)
                _r=time.perf_counter()
                ui.release_columns(buttonframe.content, bc) # one recalculation
                buttonframe.resume_configure() # one reflow now the list is whole
                self._reflow_t+=time.perf_counter()-_r
                # cached images ≈ live scaled pixmaps we're holding (a
                # client-side proxy for X pixmap pressure; cf. xrestop "Pixmaps").
                try:
                    ncached=len(self.theme.image_cache)
                except Exception:
                    ncached=-1
                _total=time.perf_counter()-_t0
                log.info("verify build: %d items in %.1fs, RSS %.0f→%.0f MB "
                         "(%d cols, %d cached imgs)", ntotal,
                         _total, _rss0, _rss_mb(), bc, ncached)
                # DIAG (1.3.14): full decomposition. per-item work = verifybutton_fn
                # (backend status/annotation lookups + widget build); drive = the
                # streaming pump — gap is after()+event-loop paint, the suspected
                # XWayland per-item cost. residual is whatever none of these caught.
                _dw_work=getattr(runwindow,'_dw_work_t',0.0)
                _dw_prog=getattr(runwindow,'_dw_prog_t',0.0)
                _dw_gap=getattr(runwindow,'_dw_gap_t',0.0)
                _dw_ticks=getattr(runwindow,'_dw_ticks',0)
                _backend=self._vb_t-self._wid_t-self._img_t
                _resid=(_total-self._vb_t-self._reflow_t-_dw_prog-_dw_gap)
                log.info("  per-item work %.1fs [verifybutton; image %.1fs "
                         "(built=%d compiled=%d[%.1fs pixmap] scaled=%d), widgets "
                         "%.1fs, backend %.1fs] | drive: genwork %.1fs, progressbar "
                         "%.1fs, eventloop/paint %.1fs over %d ticks | reflow %.1fs "
                         "| residual %.1fs", self._vb_t, self._img_t, self._n_built,
                         self._n_compiled, self._compile_t, self._n_scaled,
                         self._wid_t, _backend, _dw_work, _dw_prog, _dw_gap,
                         _dw_ticks, self._reflow_t, _resid)
            def _wrap_rows():
                # WRAP THE ROWS TO THE PAGE, before the reflow that sizes it.
                # Called once, after the first screenful (Kent 2026-12-01: the
                # rest streams in after the reveal); the helper watches the
                # target count, so later rows are wrapped as they arrive.
                # These rows carried NO wraplength at all, so each was as wide as
                # its string — a form plus two glosses ran ~1350px, off the right
                # edge, taking its profile tag with it, and with no horizontal
                # scrolling here the text was simply unreachable (Kent's 'midrib'
                # row, 2026-09-02). Bound to the CONTENT frame, so the number is
                # the page's real width rather than a prediction; re-applies as
                # drive_work streams more rows in (the helper watches the target
                # count as well as the width, for exactly that reason).
                #   reserve leaves room for the row frame's border/pad and the
                # profile tag to its right; the illustration is subtracted by the
                # helper, since compound='left' makes it cost text width.
                #   MEASURE THE CANVAS, WRAP THE CONTENT. Binding both to
                # `content` collapsed the rows to ~2 characters ("be/gg/a/—/'be
                # /gg/ar'", Kent 2026-09-03): content carries grid_propagate(0)
                # and is sized BY its children, so measuring it to size those
                # same children is circular and settles small. The canvas is the
                # fixed viewport and is the only honest width here.
                #   MEASURE THE RUN WINDOW'S FRAME. Settled by measurement
                # rather than by a third guess (DIAG-verify-wrap, Kent
                # 2026-09-03): content=831 canvas=1 scrollframe=1
                # runwindow.frame=1470 toplevel=1920 — and on a second page
                # every one of them was 1.
                #   So the canvas and the ScrollingFrame have NO WIDTH at build
                # time, which also corrects my previous reading: measuring the
                # canvas did not lose to a content↔canvas feedback loop, it
                # never ran, because wrap_to_container returns early on
                # width<=1. `content` has a width (831) but it is derived from
                # its children, so it is unusable by construction — never size a
                # child from a parent whose size comes from its children.
                # runwindow.frame is the shallowest widget whose width comes
                # from the LAYOUT, and the all-1s case is what the <Configure>
                # binding is for.
                #   KNOWN IMPRECISION (until 2026-11-24, when `less` began
                # taking it off): the frame also holds the group-button
                # column as a grid sibling (~200px), so this overestimated the
                # list's share by roughly that much. Deliberate — an over-wide
                # label is visible and reportable, an under-wide one looks like
                # a font bug and has cost days — and `reserve` is the dial.
                #   THE ROW'S OWN CONTROLS COUNT TOO, AND THE GROUP COLUMN IS
                # NOT THE LIST'S. Since the ▶/[▶] pair (2026-11-05) and the ×N
                # same-word mark (2026-11-06) joined the word in each row, the
                # content ran 2141px in a 1479px view with two columns (log
                # 2026-11-24 09:21) and the right column's ×2 was cut off, so a
                # set could neither be seen nor split (Kent, 2026-11-24). Both
                # are now MEASURED rather than reserved: wrap_to_container takes
                # each word's row-mates off its own budget (none on a page
                # without them), and `less` takes off the page icon and group
                # buttons beside the list (the "KNOWN IMPRECISION" below).
                ui.wrap_to_container(runwindow.frame,cols=bc,reserve=96,
                                targets_parent=buttonframe.content,
                                less=lambda: self._beside_px(runwindow.frame,
                                                             buttonframe))
                # DIAG verify_wrap_container: WHICH widget has an honest width?
                # Two guesses have now been wrong, and the second failed for a
                # structural reason worth writing down: ScrollingFrame sizes its
                # canvas FROM the content (`if contentrw > self.maxwidth …
                # width=self.maxwidth`, else it tracks contentrw), so
                # canvas ← content ← wraplength ← canvas is a CLOSED LOOP that
                # settles at whatever it started small at and cannot grow. Any
                # container whose width is derived from its children is
                # unusable here by construction.
                #   So print the whole chain once, after idle so the numbers are
                # real, and pick the widest thing whose width comes from the
                # LAYOUT rather than from what is inside it. after_idle, not
                # update_idletasks: no synchronous round-trip (Wayland).
                def _diag_widths():
                    try:
                        w=[]
                        for name,widget in (('content',buttonframe.content),
                                        ('canvas',buttonframe.canvas),
                                        ('scrollframe',buttonframe),
                                        ('runwindow.frame',runwindow.frame),
                                        ('toplevel',runwindow)):
                            try:
                                w.append('{}={}'.format(name,
                                            widget.winfo_width()))
                            except Exception as e:
                                w.append('{}=?({})'.format(name,e))
                        log.info("DIAG-verify-wrap widths: %s | bc=%s | "
                                "reserve=96",' '.join(w),bc)
                    except Exception as e:
                        log.info("DIAG-verify-wrap failed: %s",e)
                try:
                    runwindow.after_idle(_diag_widths)
                except Exception:
                    pass
            def _place_range(start,end):
                for slot in range(start,end):
                    if runwindow.exitFlag.istrue():
                        return False
                    _place(slot)
                    if slot % 50 == 49: # progress: how far, and is it images?
                        log.info("verify build progress: %d/%d (img %.1fs "
                                 "of %.1fs)", slot+1, ntotal, self._img_t,
                                 time.perf_counter()-_t0)
                return True
            def _page_alive():
                try:
                    return (not runwindow.exitFlag.istrue()
                            and verifycanary.winfo_exists())
                except Exception:
                    return False
            STREAM_CHUNK=25
            def _build_all():
                # FIRST SCREENFUL, REVEAL, THEN STREAM (Kent 2026-12-01: a 389-word
                # profile page took ~90s behind the wait). Batch (1.3.28) is kept
                # WITHIN each step — no per-item flush, which was the ~0.6s/item cost
                # and the large-slice deadlock — but the page is shown after the
                # first `reveal` words, and the rest are placed STREAM_CHUNK per
                # after() tick. The OK button is built only when the list is whole
                # (you can't confirm words you haven't seen); a line where it will be
                # says so meanwhile.
                if runwindow.exitFlag.istrue():
                    return
                # One window fit when the page is whole, not one per batch (webview;
                # no-op on tkinter). Resumed in _grid_ok's caller paths below.
                try:
                    ui.suspend_refit(runwindow)
                except Exception as e:
                    log.info("suspend_refit skipped: %s", e)
                # Columns fixed while words stream in, so a longer word doesn't
                # shove its neighbours sideways; sized to content once, in
                # _grid_ok (Kent 2026-12-02). webview only; no-op on tkinter.
                ui.hold_columns(buttonframe.content, bc)
                first=min(reveal,ntotal)
                if not _place_range(0,first):
                    _resume_fit()
                    return
                _wrap_rows()
                if first>=ntotal:
                    _grid_ok() # OK button + single resume_configure reflow + timing log
                    _resume_fit()
                    _reveal()
                    return
                # tk: let the scroll region cover what's placed so far (O(n), once per
                # chunk — the O(n²) was per ITEM); webview: no-ops.
                buttonframe.resume_configure(); buttonframe.suspend_configure()
                _reveal()
                loading=ui.Label(buttonframe.content, font='instructions',
                    text=_("Loading the rest of the words… OK appears below "
                           "when they are all here."))
                loading.grid(row=nav_row, column=0, columnspan=bc, sticky='w')
                log.info("verify page revealed after %d/%d items in %.1fs; "
                         "streaming the rest", first, ntotal,
                         time.perf_counter()-_t0)
                runwindow.after(1, lambda: _stream(first, loading))
            def _resume_fit():
                try:
                    ui.resume_refit(runwindow, 'verify page complete')
                except Exception as e:
                    log.info("resume_refit skipped: %s", e)
            def _stream(start, loading):
                # VIRTUALIZE (1.3.32, tk) is NOT run on a streamed page: it resets
                # the view to the top (yview_moveto(0)), which would yank a user who
                # has scrolled while the rest loaded; and the rows are already painted.
                if not _page_alive():
                    log.info("verify stream stopped at %d/%d (page ended)",
                             start, ntotal)
                    _resume_fit() # don't leave the (reused) window's fits held
                    return
                end=min(start+STREAM_CHUNK, ntotal)
                if not _place_range(start,end):
                    _resume_fit()
                    return
                if end<ntotal:
                    buttonframe.resume_configure(); buttonframe.suspend_configure()
                    runwindow.after(1, lambda: _stream(end, loading))
                    return
                try:
                    loading.destroy()
                except Exception:
                    pass
                _grid_ok()
                _resume_fit()
            def _reveal():
                if runwindow.iswaiting():
                    _wd=time.perf_counter() # DIAG (1.3.30): waitdone()'s full update()
                    log.info("DIAG-reveal waitdone starting") # renders the build backlog
                    runwindow.waitdone()    # while the window is hidden — the real gap
                    log.info("verify reveal (waitdone) %.1fs",
                             time.perf_counter()-_wd)
                else:
                    # ONE commit so the complete window paints (no per-item flush did
                    # it). ONLY when no wait covered the build: waitdone above already
                    # did parent.update()+deiconify, so repeating update() here was a
                    # redundant second synchronous drain right after deiconify — the
                    # known XWayland wedge shape (cf. Wait.activate's scoped guard).
                    # update() DRAINS the event queue while flushing, which avoids the
                    # XWayland write-deadlock a bare update_idletasks hits on a large
                    # backlog.
                    _c=time.perf_counter() # DIAG (1.3.29): measure the PAINT — the gap
                    log.info("DIAG-reveal commit update() starting") # between "verify
                    try:                    # build" and the window appearing
                        runwindow.update()
                    except Exception as e:
                        log.info("verify commit update() failed: %s", e)
                    log.info("verify commit (paint) %.1fs", time.perf_counter()-_c)
            # Suspend the per-item scrollregion reflow (each grid otherwise schedules
            # an O(n) winfo_reqheight reflow — a synchronous X round-trip — so a naive
            # build is O(n²) round-trips). One reflow at the end, in _grid_ok.
            buttonframe.suspend_configure()
            runwindow.wait(prep, thenshow=True) # "Loading…" while we batch-build
            runwindow.after(1, _build_all) # let the dialog paint, then build it all
        return buttonframe, verifycanary

    def _virtualize_verify(self, buttonframe, nrows, bc):
        """EXPERIMENTAL (1.3.32): render only the rows near the viewport; map the
        rest on scroll. Tk renders every *mapped* gridded child, so unmapping the
        off-screen rows cuts the waitdone() render from ~0.5s×N to ~0.5s×(visible).
        Each row's height is pinned (minsize) so the scrollbar still reflects the
        whole list while most rows are unmapped. Contained here — revert this
        version (or just the call site) to disable."""
        canvas=buttonframe.canvas; content=buttonframe.content
        # Capture row -> widgets while everything is still gridded (grid_remove
        # hides widgets from grid_slaves, so we couldn't rediscover them later).
        rowmap={}
        for w in content.winfo_children():
            try: r=int(w.grid_info().get('row',-1))
            except Exception: r=-1
            if r>=0: rowmap.setdefault(r,[]).append(w)
        if not rowmap: return
        # Row height: a real reqheight if Tk has computed it, else a safe estimate.
        # (Do NOT update_idletasks here — that would render all N before we unmap.)
        rowH=0
        _reqh={} # DIAG-virt: what rows 0/1 actually measured
        for _r in (0,1):
            for w in (rowmap.get(_r) or []):
                try:
                    _h=w.winfo_reqheight()
                    _reqh.setdefault(_r,[]).append(_h)
                    rowH=max(rowH,_h)
                except Exception: pass
        _measured=rowH
        if rowH<10: rowH=80
        for r in range(nrows):
            content.rowconfigure(r, minsize=rowH)
        # THE VIEWPORT ONLY WIDENS, while rows come and go. Unmapped rows don't
        # count toward the content's width, so it was the widest MAPPED row's
        # (including the buffer rows off screen): it changed as rows scrolled in
        # and out (925↔1141px in the log), the scroller resized its viewport to
        # it, and the centred page jumped left and right every few wheel clicks
        # (Kent 2026-11-11: "visually jarring"). ScrollingFrame._no_shrink holds
        # the viewport's width, NOT the content's: pinning the content's columns
        # (the first try) fed an unwrapped row's 1519px into wrap_to_container's
        # measurement, which then never saw anything fit and wrapped every row
        # at its 200px floor. Reset per page: the run window is reused.
        buttonframe._no_shrink=True
        buttonframe._width_floor=0
        buttonframe._box_floor=0
        # DIAG-virt (2026-07-27, grep to remove): the numbers that discriminate
        # the "big verify page shows only its title" failure. Two candidates,
        # both in this function: (a) rowH inflated by a tall UNSCALED image in
        # row 0/1 — every row then inherits it as minsize, and rows*rowH can
        # pass the X11 32767px scroll-region cap; (b) the mapped window is
        # computed from a STALE yview, since the run window is REUSED and the
        # user reaches the previous page's OK button by scrolling to its bottom.
        _pinned=nrows*rowH
        log.info("DIAG-virt setup: rows=%d rowH=%d (measured=%d%s; reqheights "
                 "%s) pinned=%dpx%s", nrows, rowH, _measured,
                 '' if _measured>=10 else ' → fallback 80', _reqh, _pinned,
                 ' OVER the 32767px X11 scroll cap!' if _pinned>32767 else '')
        # A NEW page starts at the top, and must NOT inherit the previous page's
        # scroll offset: the run window is REUSED, and the user reaches the last
        # page's OK button by scrolling to its bottom. yview is a fraction of the
        # CURRENT scrollregion, so a leftover offset against this page's
        # (shorter) region reads far past the end — field log 2026-07-27:
        # yview=(2.0,2.0) → first=98 of 49 rows → the mapped range came out
        # INVERTED, [92,49), so EVERY row was unmapped and the page showed only
        # its title.
        try: canvas.yview_moveto(0)
        except Exception: pass
        state={'win':None,'nrows':nrows} # nrows grows when a split adds a row
        pending={} # id(widget) -> (row, column) it moves to when next mapped
        def place(w, old_row, row, column):
            """Move `w` from `old_row` to (row, column): now if either row is
            in the mapped window, else when window() next maps it. A shift
            moved all 345 rows after a split one by one, ~26ms each on
            webview: 9s (log 2026-11-12 11:03:35). Returns True if deferred."""
            win=state['win']
            if win is None or win[0]<=old_row<win[1] or win[0]<=row<win[1]:
                pending.pop(id(w),None)
                w.grid(row=row, column=column)
                return False
            pending[id(w)]=(row,column)
            return True
        def window():
            if not canvas.winfo_exists(): return
            nrows=state['nrows']
            ch_raw=canvas.winfo_height()
            ch=ch_raw
            if ch<=1: ch=canvas.winfo_screenheight() # not mapped yet → estimate
            try: yv=canvas.yview()
            except Exception: yv=None
            top=yv[0] if yv else 0.0
            if not 0.0<=top<=1.0: top=0.0 # stale/unmapped canvas: distrust it
            first=int(top*nrows); visible=int(ch/rowH)+1; buf=6
            lo,hi=max(0,first-buf),min(nrows,first+visible+buf)
            if lo>=hi: # INVARIANT: never unmap every row (that blanks the page)
                lo,hi=0,min(nrows,visible+buf)
            if state['win']==(lo,hi): return
            state['win']=(lo,hi)
            # BEFORE the grid calls (DIAG-reveal discipline: a wedge must name
            # its step). Counts come from rowmap, so this needs no Tk call.
            log.info("DIAG-virt window: canvas h=%d%s yview=%s top=%.4f "
                     "first=%d visible=%d → mapping rows [%d,%d) of %d "
                     "(mapped=%d unmapped=%d)", ch_raw,
                     (' → screen estimate %d' % ch) if ch_raw<=1 else '',
                     yv, top, first, visible, lo, hi, nrows,
                     sum(1 for r in rowmap if lo<=r<hi),
                     sum(1 for r in rowmap if not lo<=r<hi))
            for r,ws in rowmap.items():
                vis=lo<=r<hi
                for w in ws:
                    try:
                        pos=pending.pop(id(w),None) if vis else None
                        if pos: w.grid(row=pos[0], column=pos[1])
                        elif vis: w.grid()
                        else: w.grid_remove()
                    except Exception: pass
        def poll():
            if not canvas.winfo_exists(): return
            window(); canvas.after(150, poll)
        def remap():
            """Rows moved (_add_verify_row put a split-off word right after its
            group and shifted the rest down a slot): re-read rows from the
            page's slots, since grid_info can't find the unmapped ones."""
            vp=getattr(self,'_vpage',None)
            if not vp: return
            slots=vp.get('slots') or []
            nav=vp.get('navframe')
            moved={id(w) for w in slots if w is not None}
            if nav is not None: moved.add(id(nav))
            kept={r:[w for w in ws if id(w) not in moved]
                    for r,ws in rowmap.items()}
            rowmap.clear()
            for r,ws in kept.items():
                if ws: rowmap[r]=ws
            for k,w in enumerate(slots):
                if w is not None: rowmap.setdefault(k//bc,[]).append(w)
            if nav is not None: rowmap.setdefault(vp['nav_row'],[]).append(nav)
            n=max(rowmap)+1
            for r in range(state['nrows'],n):
                content.rowconfigure(r, minsize=rowH)
            state['nrows']=n
            state['win']=None # force the grid()/grid_remove() pass
            window()
        vp=getattr(self,'_vpage',None)
        if vp is not None:
            vp['remap']=remap
            vp['place']=place
        window()              # initial unmap, BEFORE waitdone renders the slice
        canvas.after(150, poll)

    def ask_syllable_count(self, parent, n):
        """Modal ±1 chooser for a miscounted word during Task-1 count verify
        (the count check has no sort page, so a flag-out is fixed via
        Shorter/Longer). Returns the new count (int), or None if cancelled."""
        result={'value':None}
        # Use ui.Window (like every other dialog): it accepts `title`, themes,
        # builds the .frame to grid into, and surfaces over the kiosk-fullscreen
        # run window. (ui.Toplevel passes kwargs straight to tkinter, so a
        # `title=` kwarg becomes the invalid option `-title` and raises.)
        w=ui.Window(parent, title=_("How many syllables?"),exit=False,
                    withdrawn=True) # stay hidden until positioned (see below)
        # ui.Label(w.frame, text='\n'.join([
        #         # _("This word has a different number of syllables."),
        #         _("Is it shorter or longer than the rest of these words?")]), font='instructions',
        #         row=0, column=0, columnspan=3, sticky='ew')
        def choose(v):
            result['value']=v
            w.destroy()
        col=0
        shorter=None
        if n>1:
            shorter=ui.Button(w.frame, text=_("Shorter ({n})").format(n=n-1),
                     cmd=lambda:choose(n-1), font='instructions',
                     row=1, column=col, sticky='ew'); col+=1
        longer=ui.Button(w.frame, text=_("Longer ({n})").format(n=n+1),
                 cmd=lambda:choose(n+1), font='instructions',
                 row=1, column=col, sticky='ew'); col+=1
        ui.Button(w.frame, text=_("Cancel"), cmd=w.destroy, font='small',
                 row=1, column=col, sticky='sew')
        # Put the pointer BETWEEN Shorter and Longer (on their row), not at the
        # window's top-left — otherwise reaching 'Longer' is a longer travel than
        # 'Shorter', biasing the choice. Estimate the offset from the buttons'
        # REQUESTED sizes while still withdrawn (winfo_reqwidth is valid before
        # mapping, so we never draw it off-position first). Buttons are packed
        # left in adjacent columns, so Shorter spans [0,sw], Longer [sw,sw+lw];
        # their centre-midpoint is (3*sw+lw)/4. With only 'Longer' (n==1) it's
        # column 0, so aim at lw/2. (Ignores the few-px frame border — an
        # estimate, as discussed.) Best-effort: WM may ignore client positioning.
        px,py=parent.winfo_pointerxy()
        gx,gy=px,py # fallback: pointer at top-left, if measuring fails
        try:
            w.update_idletasks() # compute requested sizes (valid while withdrawn)
            lw=longer.winfo_reqwidth()
            tx=(3*shorter.winfo_reqwidth()+lw)//4 if shorter is not None else lw//2
            ty=w.winfo_reqheight()//2 # one button row → centre vertically on it
            gx,gy=max(px-tx,0),max(py-ty,0)
        except Exception as e:
            log.info("couldn't position syllable chooser: %s", e)
        w.geometry('+{}+{}'.format(gx,gy))
        w.deiconify() # first time it's shown, it's already in place
        w.lift()
        parent.wait_window(w)
        return result['value']

    def class_escape_items(self, task, sense, on_applied=None):
        """[(label, cmd), …] for attach_context_menu: the one-axis moves out of a
        syllable profile class — flip word-initial, flip word-final, Shorter,
        Longer. Three of them at one syllable, since nothing is shorter.

        Was a WINDOW (ask_class_escape) until Kent 2026-08-21 asked for the moves
        to be offered directly on the word, on both the sort page and the profile
        verify page — the verify page already had a context-menu entry whose only
        job was to open that window, and the sort page had a button at the bottom
        of the page.

        Lives here, not on the sort button frame, because BOTH pages offer it
        (Kent 2026-07-29 — the verify page is where a misfiled word actually gets
        noticed, and it had no escape). The data write is the task's
        (`escape_profile_class`); `on_applied` is how each page says what "the word
        is gone from here" means — the sort page destroys its sort item to advance,
        the verify page drops the row."""
        params=task.program.params
        ftype=params.ftype()
        analang=task.program.db.analang
        av=sense.annotationvaluebyftypelang
        beg=av(ftype,analang,sense.PRIMITIVE_INITIAL) # '#_' (Kent 2026-12-04:
        end=av(ftype,analang,sense.PRIMITIVE_FINAL)   # primitives renamed #C→#_, C#→_#)
        syls=av(ftype,analang,'syls')
        def apply(check,value):
            task.escape_profile_class(sense,check,value)
            if on_applied:
                on_applied()
        return self._class_moves(params,beg,end,syls,apply)

    def group_escape_items(self, task, group, on_applied=None):
        """The same one-axis moves for a whole profile GROUP, for the profile
        verify page's title/instructions/OK (Kent 2026-11-11): "These words
        aren't {group}…" renames within the class and so can't say that they
        ALL have a wrong primitive. Each word gets the primitive, exactly as the
        single-word move writes it; the class comes from the current slice."""
        params=task.program.params
        beg,syls,end=params.parse_profile_class(task.program.slices.profile())
        if beg is None:
            return []
        def apply(check,value):
            # (each move fans out to the word's sameSort set: a set's members
            # may be written twice here, which writes the same value)
            senses=list(task.getsensesingroup(params.check(),group))
            log.info("Moving all %d word(s) of %s: %s=%s",
                     len(senses),group,check,value)
            for s in senses:
                task.escape_profile_class(s,check,value)
            if on_applied:
                on_applied()
        return self._class_moves(params,beg,end,syls,apply)

    def _class_moves(self, params, beg, end, syls, apply):
        """[(label, cmd)] for the one-axis moves out of the class beg/syls/end:
        flip word-initial, flip word-final, Shorter (not from one syllable),
        Longer. apply(check, value) does the move."""
        try:
            n=int(syls)
        except (TypeError,ValueError):
            n=1
            syls=str(n) # unset syls: don't put '' into the destination prose
        flip=lambda v:'V' if v=='C' else 'C'
        # (button label, primitive check, value). Each label names ONLY the axis
        # it moves. Labelling every button with the whole destination class made
        # all four restate all three dimensions, so the one thing that differed
        # sat mid-string; the class is stated ONCE below instead (Kent 2026-08-21).
        # The per-axis renderers already existed next to begend_name.
        # (Kent 2026-12-04: primitives renamed #C→#_, C#→_#)
        moves=[(params.profile_class_initial_name(flip(beg)),'#_',flip(beg)),
                (params.profile_class_final_name(flip(end)),'_#',flip(end))]
        if n>1:
            moves.append((_("Shorter"),'syls',str(n-1)))
        moves.append((_("Longer"),'syls',str(n+1)))
        # No "this word is currently marked …" header any more: the menu is posted
        # on the word itself, so the context is the gesture. attach_context_menu
        # takes (label, cmd) pairs and has no disabled-header entry.
        return [(label,lambda c=check,v=value:apply(c,v))
                    for label,check,value in moves]

    # -- sameSort on the verify page (Kent 2026-08-25, 2026-11-06) --
    # A row may stand for a SET of senses that are one word for sorting
    # (backend/core/samesort.py). Its "×N" opens the members, each with
    # its play pair and a "Split off"; dragging one row onto another joins
    # them. `sameset` is the backend's (Sort.samesort_page): members, text,
    # join, split. Design: agenda/azt/verify_page_join_same_word.md.

    @staticmethod
    def _beside_px(frame, scroller):
        """Width of `frame`'s grid columns other than the one(s) `scroller`
        is in: what sits beside the list (page icon, group buttons). Their
        widths come from their own contents, not the list's, so reading them
        is not circular."""
        info=scroller.grid_info()
        first=int(info.get('column',0))
        span=int(info.get('columnspan',1) or 1)
        ncols,nrows=frame.grid_size()
        total=0
        for c in range(ncols):
            if first<=c<first+span:
                continue
            bbox=frame.grid_bbox(c,0,c,max(nrows-1,0))
            if bbox:
                total+=bbox[2]
        return total

    def _samesort_mark(self, entry):
        """Show, update or remove the row's ×N control: a button of its own,
        so a left click on the word still means "this one is different"."""
        n=len(entry['sameset']['members'](entry['sense']))
        m=entry.get('mark')
        if n<2:
            if m is not None and m.winfo_exists():
                m.destroy()
            entry['mark']=None
            return
        if m is not None and m.winfo_exists():
            m['text']=f"×{n}"
            return
        entry['mark']=m=ui.Button(entry['bf'], text=f"×{n}", font='read',
                    cmd=lambda e=entry:self._samesort_members(e),
                    column=9, row=0, sticky='nsw', padx=2)
        try:
            ui.ToolTip(m,_("The same word, {n} times: click to see each, "
                           "or to split one off").format(n=n))
        except Exception as e:
            log.info("×N tooltip skipped (%s)",e)

    def _samesort_refresh(self):
        """Drop rows whose widgets are gone; re-read every remaining ×N."""
        vp=getattr(self,'_vpage',None)
        if not vp:
            return
        vp['rows']=[e for e in vp['rows'] if e['bf'].winfo_exists()]
        for e in vp['rows']:
            self._samesort_mark(e)

    def _samesort_members(self, entry):
        """The members of a row's set, each with ▶ / [▶] and "Split off",
        and a "Play all" over them."""
        sameset=entry['sameset']
        program=getattr(self,'_play_program',None)
        vp=getattr(self,'_vpage',None) or {}
        w=ui.Window(vp.get('runwindow') or entry['bf'],
                    title=_("Same word"), exit=False)
        f=w.frame
        if getattr(self,'_play_pair',None) is None and program is not None:
            self._play_pair=play_buttons.playback(
                                program,getattr(self,'_play_task',None))
        def split(member, line):
            rest=[m for m in sameset['members'](member) if m is not member]
            new=sameset['split'](member)
            line.destroy()
            # Close BEFORE the page rows are rebuilt: on webview that took
            # ~7s (log 2026-11-12 10:55:55→10:56:02), with the dialog still
            # up and nothing left in it to do (Kent 2026-11-12). members() is
            # this slice's part of the set; other ps' members don't keep it open.
            #   Ask about what is LEFT, not the row's word: splitting off the
            # row's own word (first in the list) left it alone, so the dialog
            # closed with the rest still together (Kent 2026-11-13).
            if not rest or len(sameset['members'](rest[0]))<2:
                close()
            prev=entry['bf']
            for s in new: # each right after the last: group, then its splits
                prev=self._add_verify_row(s, after=prev) or prev
            self._samesort_refresh()
        # Its own "Play all", as the verify page's (Kent 2026-11-06); the
        # button goes in row 0, above the members, once one can play.
        def alive():
            try:
                return bool(f.winfo_exists())
            except Exception:
                return False
        pa=play_buttons.PlayAll(f, alive=alive, row=0, column=0, sticky='w')
        def close():
            pa.stop()
            w.destroy()
        for r,member in enumerate(sameset['members'](entry['sense']),start=1):
            line=ui.Frame(f, row=r, column=0, sticky='ew', border=True)
            ui.Label(line, text=(sameset['text'](member) or '').replace(
                                                                '\xa0',' '),
                     font='read', row=0, column=0, sticky='w')
            if program is not None and self._play_pair[0] is not None:
                try:
                    pb=play_buttons.play_buttons(line, member, program,
                            node=self._word_sound_node(program,member),
                            row=0, column=1, pair=self._play_pair, padx=2)
                    if pb.frame is not None and pb.can_play_word:
                        marker=ui.Label(line, text=' ', row=0, column=3,
                                        sticky='w')
                        pa.add(r, line, pb.play_word, marker=marker,
                               context=pb.play_phrase
                                       if pb.phrase_player else None)
                except Exception as e:
                    log.info("members list play buttons skipped: %s",e)
            b=ui.Button(line, text=_("Split off"), font='instructions',
                        cmd=lambda m=member,l=line:split(m,l),
                        row=0, column=2, sticky='e', padx=4)
            try:
                ui.ToolTip(b,_("Not the same word: sort this one on its own"))
            except Exception as e:
                log.info("split tooltip skipped (%s)",e)
        ui.Button(f, text=_("OK"), cmd=close, font='instructions',
                  row=r+1, column=0, sticky='ew')
        return w

    def _samesort_droppable(self, entry):
        """Drag this row's word onto another's: "the same word". Wired as the
        sort page's group join is (sort_buttons.maybe_join_dnd), on both
        backends: `dragthreshold` keeps the click (this one is different)
        and the right-click menu working; the target's `dnd_commit` acts."""
        w=entry['b']
        try:
            w.draggable=w.droppable=True
            w.dragthreshold=8
            w.draggable_bindings()
            w.dnd_bindings()
            w.samesort_entry=entry
            def dnd_commit(source,event,target=w):
                other=getattr(source,'samesort_entry',None)
                if other is None or other is target.samesort_entry:
                    return #dropped on itself, or on something that isn't a word
                log.info("sameSort drag-join: %s onto %s",
                         other['sense'].id,target.samesort_entry['sense'].id)
                gone=entry['sameset']['join'](other['sense'],
                                              target.samesort_entry['sense'])
                for e in list(getattr(self,'_vpage',None) and
                              self._vpage['rows'] or []):
                    if any(e['sense'] is g for g in gone or []):
                        self.vacate_verify_cell(e['bf'])
                        e['bf'].destroy()
                self._samesort_refresh()
            w.dnd_commit=dnd_commit
        except Exception as e:
            log.info("sameSort drag-join skipped for %s: %s",
                     entry['sense'].id,e)

    def _note_slot(self, row, column, cell):
        """Record which widget fills a verify-page slot (row*bc+column), so a
        split-off word can go in right after its group (_add_verify_row)."""
        vp=getattr(self,'_vpage',None)
        if not vp:
            return
        slots=vp.setdefault('slots',[])
        slot=row*vp['bc']+column
        if len(slots)<=slot:
            slots.extend([None]*(slot+1-len(slots)))
        slots[slot]=cell

    def vacate_verify_cell(self, cell):
        """`cell` (a verify-page card) is about to leave the page: put an empty
        box in its slot that takes a dropped card, so cards can be MOVED around
        the page, not only dropped on each other to join them (Kent 2026-12-03:
        "drop targets on all vacated spaces so we can move cards around").
        Layout only: no sort data changes. Call BEFORE destroying the cell."""
        vp=getattr(self,'_vpage',None)
        if not vp:
            return None
        slots=vp.get('slots') or []
        k=next((i for i,w in enumerate(slots) if w is cell),None)
        if k is None:
            return None
        bc=vp['bc']
        try:
            # No border (Kent 2026-12-16): the gap is plain; a drag over it
            # still shows the drop-target outline.
            ph=ui.Frame(vp['scroller'].content, row=k//bc, column=k%bc,
                        sticky='nsew')
            ui.Label(ph, text=' ', row=0, column=0) # a line's height, not 0
            ph.droppable=True
            ph.dnd_bindings()
            ph.dnd_commit=lambda source,event,_ph=ph: self._move_card_to(source,_ph)
        except Exception as e:
            log.info("verify page: no drop space left for slot %s (%s)",k,e)
            return None
        slots[k]=ph
        self._remap_verify_page()
        return ph

    def _move_card_to(self, source, space):
        """A card dropped on an empty space: it moves there, and the space it
        left takes its place (the two swap slots)."""
        entry=getattr(source,'samesort_entry',None)
        vp=getattr(self,'_vpage',None)
        if entry is None or not vp:
            return
        cell=entry['bf']
        slots=vp.get('slots') or []
        ks=next((i for i,w in enumerate(slots) if w is cell),None)
        kv=next((i for i,w in enumerate(slots) if w is space),None)
        if ks is None or kv is None:
            log.info("verify page move: card or space not found (%s, %s)",ks,kv)
            return
        bc=vp['bc']
        try:
            cell.grid(row=kv//bc, column=kv%bc)
            space.grid(row=ks//bc, column=ks%bc)
        except Exception as e:
            log.info("verify page move failed: %s",e)
            return
        slots[ks],slots[kv]=space,cell
        log.info("verify page: %s moved from slot %s to %s",
                 entry['sense'].id,ks,kv)
        self._remap_verify_page()

    def _remap_verify_page(self):
        """tkinter's virtualized page maps rows by slot: re-read them."""
        vp=getattr(self,'_vpage',None)
        remap=vp.get('remap') if vp else None
        if remap is not None:
            try:
                remap()
            except Exception as e:
                log.info("verify page remap skipped: %s",e)

    def _slot_key(self, cell, default):
        """(row, column) of `cell` now — rows shift when a split inserts one;
        play-all reads this so it keeps reading order."""
        vp=getattr(self,'_vpage',None)
        if vp:
            for k,w in enumerate(vp.get('slots') or []):
                if w is cell:
                    return (k//vp['bc'],k%vp['bc'])
        return default

    def _add_verify_row(self, sense, after=None):
        """A row for `sense` after the page is built (a split left it a set,
        or a lone word, of its own), with OK moved below. Goes in the slot
        right AFTER `after` (the group row it was split from), shifting later
        rows down one, so it doesn't look like the word vanished (Kent
        2026-11-11: it went to the bottom of the list). Without `after`, or if
        that row isn't found, the next free slot at the end. Returns the new
        row's widget."""
        vp=getattr(self,'_vpage',None)
        if not vp:
            return None
        # Timed: a split took ~9s in here on webview, with the log silent
        # (2026-11-12 10:58:31→10:58:39); each phase is logged below.
        t0=time.monotonic()
        deferred=0
        bc=vp['bc']
        slots=vp.setdefault('slots',[])
        if len(slots)<vp['nslots']:
            slots.extend([None]*(vp['nslots']-len(slots)))
        slot=None
        if after is not None:
            slot=next((k+1 for k,w in enumerate(slots) if w is after),None)
        if slot is None:
            slot=vp['nslots']
        else:
            # Shift everything from `slot` on down one, last first. On a
            # virtualized page (tk), place() moves only rows near the screen
            # now; the rest move when scrolled to. webview isn't virtualized
            # (no canvas), so there every move goes, but in ONE batch: one
            # round trip each was ~26ms, 9-12s for a 346-row page.
            place=vp.get('place')
            with ui.batched():
                for k in range(len(slots)-1,slot-1,-1):
                    w=slots[k]
                    if w is None:
                        continue
                    try:
                        if not w.winfo_exists():
                            continue
                        if place is not None:
                            if place(w, k//bc, (k+1)//bc, (k+1)%bc):
                                deferred+=1
                        else:
                            w.grid(row=(k+1)//bc, column=(k+1)%bc)
                    except Exception as e:
                        log.info("verify row shift skipped: %s",e)
            slots.insert(slot,None)
        t_shift=time.monotonic()
        vp['nslots']+=1
        lastrow=(vp['nslots']-1)//bc
        if lastrow>=vp['nav_row']:
            vp['nav_row']=lastrow+1
            if vp['navframe'] is not None and vp['navframe'].winfo_exists():
                vp['navframe'].grid(row=vp['nav_row'], column=0,
                                    columnspan=bc, sticky='ew')
        vp['verifybutton_fn'](vp['scroller'].content, sense,
                              row=slot//bc, column=slot % bc, label=False)
        t_build=time.monotonic()
        remap=vp.get('remap')
        if remap is not None:
            try:
                remap()
            except Exception as e:
                log.info("verify page remap after a new row skipped: %s",e)
        t_remap=time.monotonic()
        try:
            vp['scroller'].reflow()
        except Exception as e:
            log.info("verify page reflow after a new row skipped: %s",e)
        t_end=time.monotonic()
        log.info("verify row added at slot %s of %s: shift %.2fs (%s moved, "
                 "%s of them deferred until scrolled to), build %.2fs, remap "
                 "%.2fs, reflow %.2fs",slot,vp['nslots'],t_shift-t0,
                 max(0,len(slots)-1-slot),deferred,t_build-t_shift,
                 t_remap-t_build,t_end-t_remap)
        return slots[slot] if slot<len(slots) else None

    def build_verify_button(self, parent, text, sense, is_label,
                           notok_fn, row, column, ipady, menu_items=None,
                           sameset=None, **kwargs):
        """Build a single verify button or label. Returns (widget, frame_or_None).
        menu_items (see attach_context_menu) hangs a right-click menu on the
        word — the verify page's escape hatches, which the left click can't
        carry (it already means "this one is different"). sameset: the
        backend's sameSort handles for the row (×N, split, drag-join)."""
        # A non-breaking space (\xa0) in the text — e.g. an untranslated "?\xa0?"
        # gloss — can blank the WHOLE label on this Tk/font, leaving the row
        # showing only its illustration. Normalise it to a plain space for
        # display (data is untouched). Other non-ASCII in the row — the em-dash
        # separator and quote() curly quotes — render fine in every other row.
        text=(text or '').replace('\xa0',' ')
        _w=time.perf_counter() # DIAG (1.3.13): widget-creation time, vs image time
        if is_label:
            b = ui.Label(parent, text=text, column=column, row=row,
                        sticky='ew', ipady=ipady, **kwargs)
            bf = None
        else:
            bf = ui.Frame(parent, pady=1, padx=1, column=column, row=row,
                         sticky='w', border=True)
            b = ui.Button(bf, text=text, pady='0', cmd=notok_fn,
                         column=0, row=0, sticky='ew',
                         ipady=ipady, **kwargs)
        self._wid_t+=time.perf_counter()-_w
        # ZERO THE WIDGET'S OWN VERTICAL CHROME (Kent 2026-08-31: verify rows far
        # taller than their one line of text). The `pady='0'` above does NOT do
        # this: ui.Button routes a constructor pady to the GRID, so the widget's
        # own pady is still Tk's default — the same trap recorded at
        # sort_buttons.check_segments_row ("ui.Label routes constructor padx to
        # the GRID, so the Label's own 1px-a-side default is only reachable after
        # construction"), which is why that method sets l['padx'] AFTER building.
        # Tk's per-widget defaults are small individually but they stack with the
        # frame's border on every row of a whole slice. highlightthickness is the
        # focus ring, invisible here and pure height. borderwidth is deliberately
        # NOT touched: it draws the visible box these pages are designed around.
        for _k,_v in (('pady',0),('ipady',0),('highlightthickness',0)):
            try:
                b[_k]=_v
            except Exception:
                pass # not every widget/backend carries every option
        b['image'] = self.set_sense_illustration(sense)
        b['compound'] = 'left'
        # ONE-SHOT height breakdown (Kent 2026-08-31: verify rows far taller than
        # their one line of text, on Windows). Three candidates — font, image, or
        # padding — and inspection has not settled it: rows WITHOUT an
        # illustration are as tall as rows with one, which rules the image out,
        # and lowverticalspace=true already gives ipady=0/pady=1, which rules out
        # the padding I was asked to reduce. So measure instead of infer. Once per
        # page build, on the first row, and every field wrapped: a diagnostic must
        # never be what breaks the page.
        if not getattr(self,'_logged_row_height',False):
            self._logged_row_height=True
            try:
                import tkinter.font as _tkfont
                b.update_idletasks()
                f=_tkfont.Font(font=b['font'])
                img=b['image']
                log.info("DIAG-rowheight: button req=%s actual=%s | frame req=%s "
                         "| font %r linespace=%s | image h=%s | widget pady=%r "
                         "ipady(grid)=%r | scale=%s",
                         b.winfo_reqheight(), b.winfo_height(),
                         bf.winfo_reqheight() if bf is not None else 'n/a',
                         b['font'], f.metrics('linespace'),
                         (b.tk.call('image','height',img) if img else 0),
                         b['pady'], ipady, self.theme.scale)
            except Exception as e:
                log.info("DIAG-rowheight failed: %s", e)
        self._note_slot(row, column, bf if bf is not None else b)
        if menu_items:
            self.attach_context_menu(b, menu_items)
        # `|>` / `[|>]` beside the word, in the row's own frame. A LABEL row
        # (bf None) has no frame of its own to put them in — its cell is the
        # page grid's — so it gets none (no caller builds one today).
        if bf is not None:
            try:
                self._verify_play_column(bf, sense, row, column)
            except Exception as e:
                log.info("verify row play buttons skipped: %s", e)
        vp=getattr(self,'_vpage',None)
        if bf is not None and sameset is not None and vp is not None:
            entry={'sense':sense,'b':b,'bf':bf,'sameset':sameset,'mark':None}
            vp['rows'].append(entry)
            try:
                self._samesort_mark(entry)
                self._samesort_droppable(entry)
            except Exception as e:
                log.info("verify row sameSort controls skipped: %s", e)
        return b, bf

    def build_join_layout(self, runwindow, title, page_icon, img_mod):
        """Build the join window layout.
        Returns (titles_frame, progress, response_button_frame, pair_frame)."""
        f = runwindow.frame
        f.titles = ui.Frame(f, column=1, row=0, columnspan=1, sticky='ew')
        ui.Label(f.titles, text=title, font='title', anchor='w',
                column=0, row=0, sticky='ew')
        progress = ui.Progressbar(f.titles, row=1, sticky='ew')
        ui.Label(f, image=page_icon, text='', row=0, column=0, sticky='nw')
        ui.Label(f, image=f'join{img_mod}', image_pixels=300,
                image_scaleto='width', text='',
                row=1, column=0, rowspan=2, sticky='nw')
        response_button_frame = ui.Frame(f, column=1, row=2,
                                        pady=10, sticky='news')
        pair_frame = ui.Frame(f, column=1, row=1)
        return progress, response_button_frame, pair_frame

    def build_join_buttons(self, response_frame, img_mod,
                          join_fn, distinguish_fn):
        """Add Same/Different buttons to the join response frame."""
        ui.Button(response_frame, text=_("Same"), font='read',
                 image=f'join{img_mod}_same', compound="bottom",
                 image_pixels=200, image_scaleto='width',
                 cmd=join_fn, column=0, padx=10, ipadx=10, sticky='nsw')
        ui.Button(response_frame, text=_("Different"), font='read',
                 image=f'join{img_mod}_different', compound="bottom",
                 image_pixels=200, image_scaleto='width',
                 cmd=distinguish_fn, column=1, padx=10, ipadx=10, sticky='nes')

    def build_join_pair(self, pair_frame, buttonclass, sort_obj,
                       current_pair, buttons):
        """Build or show button frames for a pair of groups.
        Returns canary label."""
        r = 0
        for group in current_pair:
            if group in buttons:
                buttons[group].grid(row=r)
            else:
                # reverifiable: 'Same or different?' is unanswerable when one of
                # the two groups is itself wrong — right-click reverifies THAT
                # group (Kent 2026-07-28). Cached frames (the `if` above) keep
                # the menu they were built with.
                buttons[group] = buttonclass(pair_frame, sort_obj,
                                            group=group, showtonegroup=True,
                                            label=True, reverifiable=True,
                                            row=r, sticky='w')
            r = 1
        self.show_default_members([buttons[g] for g in current_pair])
        canary = ui.Label(pair_frame, text='', col=1)
        return canary

    def show_default_members(self, frames):
        """Coordinate which member each glyph frame shows when the page is
        presented (choose_shown_checks: same position across the pair when
        possible, else frontmost). Default only — the user can still cycle
        members and examples afterwards. No-op for sort-group frames (no
        member .items) and for cached frames already on the chosen check."""
        frames=[f for f in frames if getattr(f,'items',None)]
        if not frames:
            return
        member_checks=[[m.check for m in f.items] for f in frames]
        for f,checks,check in zip(frames,member_checks,
                                  choose_shown_checks(member_checks)):
            if check is not None and checks[f.shown_index]!=check:
                f.show_one(checks.index(check))

    def choose_join_direction(self, runwindow, buttonclass, sort_obj, pair,
                              counts, on_choose, on_back=None):
        """Chooser for the syllable-profile join DIRECTION: 'We are joining these
        profiles; which is correct?'. Each option is the group's SORT BUTTON (with
        its one example) + member count; clicking it picks that profile as the one
        KEPT — the other re-annotates to it. Back cancels (no join). There's no
        lexicographic/isdigit default here (both sides are real CV profiles), so
        this is the only way the direction is chosen. See ADR 0003 /
        the CV-group creation-and-merging item."""
        w = ui.Window(runwindow, title=_("Which profile is correct?"), exit=False)
        f = w.frame
        ui.Label(f, text=_("We are joining these profiles; which is correct?"),
                font='instructions', row=0, column=0, columnspan=2, sticky='ew')
        def pick(g):
            w.destroy()
            on_choose(g)
        for c, group in enumerate(pair):
            cell = ui.Frame(f, row=1, column=c, padx=12, sticky='n')
            # NAME THE PROFILE (Kent 2026-07-28). The question is which of two
            # profiles is correct, and the cells carried only an example word and
            # a count — so the user was asked to choose between two unlabelled
            # buttons. The group IS the profile here (both sides are real CV
            # profiles on this page), so show it as the heading of its option.
            ui.Label(cell, text=group, font='readbig',
                    row=0, column=0, sticky='n')
            # NO label=True: it makes SortGroupButtonFrame build a Label, and
            # on_select is wired only by selectbutton — so both options rendered
            # as click-dead labels that still looked like buttons.
            buttonclass(cell, sort_obj, group=group, showtonegroup=True,
                        on_select=lambda g=group: pick(g),
                        row=1, sticky='n')
            ui.Label(cell, text=_("{n} words").format(n=counts.get(group, 0)),
                    font='normal', row=2, column=0, sticky='n')
        ui.Button(f, text=_("← Back (don’t join these)"),
                cmd=lambda: (w.destroy(), on_back() if on_back else None),
                font='instructions', row=2, column=0, columnspan=2, sticky='ew')
        return w
